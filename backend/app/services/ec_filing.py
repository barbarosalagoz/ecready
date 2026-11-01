"""Builds Electoral Commission return previews and PDFs from categorised transactions.

The EC has no public filing API: returns are submitted through PEF Online. For the
pilot, ECReady produces a pre-filled summary the treasurer checks and re-keys there.

Thresholds below were checked against EC guidance on 1 Nov 2026 (guidance pages last updated
June/July 2025). Confirm them before each filing season; they are uprated from time to time.

Not yet modelled: loans (they aggregate with donations), impermissible donations returned in
the quarter (always reportable), and the Q4 end-of-year sweep that groups accounting units'
unreported donations with the central party's.
"""

import io
import uuid
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Party, Transaction
from app.schemas.models import (
    PermissibilityCheck,
    ReportableDonation,
    ReturnPreview,
    ReturnTotals,
    SpendingLine,
)
from app.services.categorizer import CAMPAIGN_CATEGORIES, EC_CATEGORIES

# Donations of £500 or less are not "donations" under PPERA: no permissibility check, no aggregation.
PERMISSIBILITY_THRESHOLD = Decimal("500")
# (first report in a calendar year, each further report in that year)
CENTRAL_THRESHOLDS = (Decimal("11180"), Decimal("2230"))
ACCOUNTING_UNIT_THRESHOLDS = (Decimal("2230"), Decimal("2230"))

REPORT_DUE_DAYS = 30


def donor_key(name: str | None) -> str | None:
    if not name or not name.strip():
        return None
    return " ".join(name.upper().split())


def reportable_donations(
    donations: list[Transaction], initial: Decimal, subsequent: Decimal
) -> list[tuple[Transaction, date, str]]:
    """Apply the calendar-year aggregation rule.

    `donations` must be relevant donations (> £500) for one calendar year, sorted by date.
    Returns (donation, date it became reportable, reason) for every reportable donation.
    """
    by_donor: dict[str, list[Transaction]] = defaultdict(list)
    for d in donations:
        # A donation with no identified donor cannot be aggregated with anything else.
        by_donor[donor_key(d.counterparty) or f"unknown:{d.id}"].append(d)

    out: list[tuple[Transaction, date, str]] = []
    for items in by_donor.values():
        pending: list[Transaction] = []
        running = Decimal("0")
        reported_before = False
        for d in items:
            pending.append(d)
            running += d.amount
            threshold = subsequent if reported_before else initial
            if running > threshold:
                reason = (
                    f"Further donations from this source total £{running:,.2f} since the last report (over £{threshold:,.0f})"
                    if reported_before
                    else f"Donations from this source total £{running:,.2f} this year (over £{threshold:,.0f})"
                )
                out.extend((p, d.date, reason) for p in pending)
                pending, running, reported_before = [], Decimal("0"), True
    return out


def build_return(db: Session, party: Party, start: date, end: date) -> ReturnPreview:
    initial, subsequent = ACCOUNTING_UNIT_THRESHOLDS if party.is_accounting_unit else CENTRAL_THRESHOLDS

    def in_party(*conditions):
        return db.scalars(
            select(Transaction)
            .where(Transaction.party_id == party.id, *conditions)
            .order_by(Transaction.date, Transaction.created_at)
        ).all()

    # Aggregation runs per calendar year, from 1 January up to the end of the period.
    reportable: list[ReportableDonation] = []
    for year in range(start.year, end.year + 1):
        relevant = in_party(
            Transaction.ec_category == "donation",
            Transaction.amount > PERMISSIBILITY_THRESHOLD,
            Transaction.date >= date(year, 1, 1),
            Transaction.date <= min(end, date(year, 12, 31)),
        )
        for d, triggered_on, reason in reportable_donations(list(relevant), initial, subsequent):
            if start <= triggered_on <= end:
                reportable.append(
                    ReportableDonation(
                        transaction_id=d.id, donor=d.counterparty, date=d.date, amount=d.amount, reason=reason
                    )
                )
    reportable.sort(key=lambda r: (r.date, r.donor or ""))

    period_txns = in_party(Transaction.date >= start, Transaction.date <= end)

    checks = [
        PermissibilityCheck(
            transaction_id=t.id,
            donor=t.counterparty,
            date=t.date,
            amount=t.amount,
            issue=(
                "Donor not identified. Identify the donor, or return the money within 30 days."
                if donor_key(t.counterparty) is None
                else "Check the donor is permissible (electoral register, Companies House, etc.)."
            ),
        )
        for t in period_txns
        if t.ec_category == "donation" and t.amount > PERMISSIBILITY_THRESHOLD
    ]

    spend: dict[str | None, list[Decimal]] = defaultdict(list)
    income: dict[str, Decimal] = defaultdict(Decimal)
    for t in period_txns:
        if t.ec_category == "transfer":
            continue
        if t.amount > 0:
            income[t.ec_category or "other_income"] += t.amount
        else:
            spend[t.ec_category].append(-t.amount)

    spending = [
        SpendingLine(
            category=cat,
            label=EC_CATEGORIES.get(cat, "Needs review") if cat else "Needs review",
            is_campaign=cat in CAMPAIGN_CATEGORIES,
            amount=sum(amounts, Decimal("0")),
            count=len(amounts),
        )
        for cat, amounts in sorted(spend.items(), key=lambda kv: (kv[0] is None, kv[0] or ""))
    ]
    expenditure = sum((s.amount for s in spending), Decimal("0"))
    campaign = sum((s.amount for s in spending if s.is_campaign), Decimal("0"))

    return ReturnPreview(
        party_name=party.name,
        ec_ref=party.ec_ref,
        period_start=start,
        period_end=end,
        due_date=end + timedelta(days=REPORT_DUE_DAYS),
        is_nil_return=not reportable,
        reportable_donations=reportable,
        permissibility_checks=checks,
        spending=spending,
        totals=ReturnTotals(
            donations=income["donation"],
            membership_fees=income["membership_fee"],
            other_income=income["other_income"],
            expenditure=expenditure,
            campaign_expenditure=campaign,
        ),
        needs_review=sum(1 for t in period_txns if t.ec_category is None),
        initial_threshold=initial,
        subsequent_threshold=subsequent,
    )


def _money(v: Decimal) -> str:
    return f"£{v:,.2f}"


def render_pdf(preview: ReturnPreview, return_id: uuid.UUID | None = None) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=18 * mm,
                            bottomMargin=18 * mm, title="Electoral Commission return summary")
    styles = getSampleStyleSheet()
    h1, h2, body, small = styles["Title"], styles["Heading2"], styles["BodyText"], styles["Italic"]

    def table(rows: list[list[str]], widths: list[float]) -> Table:
        t = Table(rows, colWidths=[w * mm for w in widths], repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8edf3")),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b8c2cc")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (-1, 1), (-1, -1), "RIGHT"),
        ]))
        return t

    def wrap(text: str) -> Paragraph:
        return Paragraph(text, styles["BodyText"])

    p = preview
    story = [
        Paragraph("Quarterly donation report: summary", h1),
        Paragraph(f"<b>{p.party_name}</b>" + (f" &nbsp; EC ref {p.ec_ref}" if p.ec_ref else ""), body),
        Paragraph(f"Period {p.period_start:%d %b %Y} to {p.period_end:%d %b %Y}. "
                  f"Due by {p.due_date:%d %b %Y}.", body),
        Spacer(1, 6 * mm),
        Paragraph("1. Reportable donations", h2),
    ]
    if p.reportable_donations:
        rows = [["Date received", "Donor", "Why reportable", "Amount"]]
        rows += [[f"{r.date:%d/%m/%Y}", wrap(r.donor or "UNIDENTIFIED"), wrap(r.reason), _money(r.amount)]
                 for r in p.reportable_donations]
        story.append(table(rows, [25, 45, 75, 29]))
    else:
        story.append(Paragraph("None. Submit a nil report for this quarter, unless your last four quarterly "
                               "reports were all nil reports.", body))

    story += [Spacer(1, 4 * mm), Paragraph("2. Donations over £500 to check before accepting", h2)]
    if p.permissibility_checks:
        rows = [["Date", "Donor", "Action", "Amount"]]
        rows += [[f"{c.date:%d/%m/%Y}", wrap(c.donor or "UNIDENTIFIED"), wrap(c.issue), _money(c.amount)]
                 for c in p.permissibility_checks]
        story.append(table(rows, [25, 45, 75, 29]))
    else:
        story.append(Paragraph("None in this period.", body))

    story += [Spacer(1, 4 * mm), Paragraph("3. Spending by EC category (for your records)", h2)]
    rows = [["Category", "Campaign spend?", "Items", "Amount"]]
    rows += [[s.label, "Yes" if s.is_campaign else "No", str(s.count), _money(s.amount)] for s in p.spending]
    rows.append(["Total", "", "", _money(p.totals.expenditure)])
    story.append(table(rows, [80, 35, 20, 39]))

    story += [
        Spacer(1, 4 * mm),
        Paragraph("4. Income in period", h2),
        table([
            ["Type", "Amount"],
            ["Donations (all sizes)", _money(p.totals.donations)],
            ["Membership fees", _money(p.totals.membership_fees)],
            ["Other income", _money(p.totals.other_income)],
        ], [135, 39]),
        Spacer(1, 6 * mm),
    ]
    if p.needs_review:
        story.append(Paragraph(f"<b>{p.needs_review} transaction(s) in this period are uncategorised.</b> "
                               "Review them before filing.", body))
    story.append(Paragraph(
        "Prepared by ECReady to help you complete your return in PEF Online. It is not a submission to the "
        "Electoral Commission. The treasurer remains responsible for the accuracy of the return."
        + (f" Ref {return_id}." if return_id else ""), small))

    doc.build(story)
    return buf.getvalue()
