import uuid
from datetime import date
from decimal import Decimal

import pytest

from app.db.models import Transaction
from app.services.categorizer import categorise
from app.services.ec_filing import CENTRAL_THRESHOLDS, reportable_donations


@pytest.mark.parametrize("description,amount,expected", [
    ("MEMBERSHIP SUBS JULY", "1200", "membership_fee"),
    ("FP J BLOGGS", "250", "donation"),
    ("INTEREST", "3.10", "other_income"),
    ("TFR TO SAVINGS", "-500", "transfer"),
    ("FACEBOOK ADS", "-100", "advertising"),
    ("ROYAL MAIL DOOR TO DOOR", "-800", "unsolicited_material"),
    ("CASTLEGATE PRINT MANIFESTO", "-900", "manifesto"),
    ("TRAINLINE", "-40", "transport"),
    ("ST MARYS HALL HIRE", "-300", "rallies_events"),
    ("OFFICE RENT JULY", "-650", "overheads"),
    ("ENTERPRISE CURRENT ACCOUNT", "-10", None),  # "rent" inside a word must not match
    ("PAYMENT 88213 KESTREL", "-1200", None),
])
def test_categorise(description, amount, expected):
    assert categorise(description, None, Decimal(amount)) == expected


def _d(donor: str | None, day: str, amount: str) -> Transaction:
    return Transaction(id=uuid.uuid4(), counterparty=donor, date=date.fromisoformat(day), amount=Decimal(amount))


def test_aggregation_first_report_includes_all_earlier_donations():
    a, b = _d("Acme Ltd", "2026-02-01", "6000"), _d("ACME  LTD", "2026-05-01", "6000")
    out = reportable_donations([a, b], *CENTRAL_THRESHOLDS)
    # Crosses £11,180 on the second donation; both become reportable on that date.
    assert [(t.id, when) for t, when, _ in out] == [(a.id, b.date), (b.id, b.date)]


def test_aggregation_subsequent_threshold_and_exact_threshold_not_reportable():
    first = _d("X", "2026-01-10", "11180")  # exactly the threshold: not "more than"
    assert reportable_donations([first], *CENTRAL_THRESHOLDS) == []

    a, b, c = _d("X", "2026-01-10", "11181"), _d("X", "2026-04-10", "2000"), _d("X", "2026-07-10", "300.01")
    out = reportable_donations([a, b, c], *CENTRAL_THRESHOLDS)
    assert [(t.id, when) for t, when, _ in out] == [(a.id, a.date), (b.id, c.date), (c.id, c.date)]


def test_unidentified_donations_are_not_aggregated_together():
    out = reportable_donations([_d(None, "2026-01-01", "6000"), _d(None, "2026-02-01", "6000")], *CENTRAL_THRESHOLDS)
    assert out == []
