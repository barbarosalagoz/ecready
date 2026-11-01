"""Fictional bank feed for demos and the pilot walkthrough. All names are made up."""

from datetime import date
from decimal import Decimal

from app.services.ingest import BankTransaction

# (date, amount, description, counterparty)
_ROWS = [
    ("2026-07-01", "1250.00", "MEMBERSHIP SUBS JULY", None),
    ("2026-07-03", "-42.50", "BANK CHARGES", None),
    ("2026-07-07", "6000.00", "FP HARGREAVE HOLDINGS LTD", "Hargreave Holdings Ltd"),
    ("2026-07-10", "-860.00", "ROYAL MAIL DOOR TO DOOR", "Royal Mail"),
    ("2026-07-14", "250.00", "FP A OKAFOR", "A Okafor"),
    ("2026-07-15", "-1480.00", "CASTLEGATE PRINT LEAFLETS", "Castlegate Print"),
    ("2026-07-21", "750.00", "FP M PATEL", "M Patel"),
    ("2026-07-22", "-310.00", "FACEBOOK ADS META PLATFORMS", "Meta Platforms"),
    ("2026-07-28", "-650.00", "OFFICE RENT JULY", "Westbrook Lettings"),
    ("2026-08-01", "1190.00", "MEMBERSHIP SUBS AUG", None),
    ("2026-08-04", "-95.40", "TRAINLINE", "Trainline"),
    ("2026-08-08", "120.00", "FP J LINDQVIST", "J Lindqvist"),
    ("2026-08-12", "-420.00", "ST MARYS HALL HIRE", "St Marys Hall"),
    ("2026-08-15", "3000.00", "FP R DUNMORE", "R Dunmore"),
    ("2026-08-19", "-215.00", "YOUGOV SURVEY", "YouGov"),
    ("2026-08-25", "-650.00", "OFFICE RENT AUG", "Westbrook Lettings"),
    ("2026-08-28", "-1200.00", "PAYMENT 88213 KESTREL", "Kestrel Ventures"),
    ("2026-09-01", "1230.00", "MEMBERSHIP SUBS SEP", None),
    ("2026-09-05", "6000.00", "FP HARGREAVE HOLDINGS LTD", "Hargreave Holdings Ltd"),
    ("2026-09-09", "-540.00", "GOOGLE ADS", "Google"),
    ("2026-09-12", "600.00", "CASH DEPOSIT BRANCH", None),
    ("2026-09-18", "-180.00", "UBER TRIP", "Uber"),
    ("2026-09-24", "-650.00", "OFFICE RENT SEP", "Westbrook Lettings"),
    ("2026-09-29", "4.12", "INTEREST", None),
    ("2026-10-01", "1275.00", "MEMBERSHIP SUBS OCT", None),
    ("2026-10-06", "2500.00", "FP HARGREAVE HOLDINGS LTD", "Hargreave Holdings Ltd"),
    ("2026-10-09", "-2350.00", "CASTLEGATE PRINT MANIFESTO", "Castlegate Print"),
    ("2026-10-14", "9000.00", "FP R DUNMORE", "R Dunmore"),
    ("2026-10-20", "-75.00", "MICROSOFT 365", "Microsoft"),
    ("2026-10-26", "-650.00", "OFFICE RENT OCT", "Westbrook Lettings"),
]


def demo_transactions() -> list[BankTransaction]:
    return [
        BankTransaction(
            external_id=f"demo-{i}",
            amount=Decimal(amount),
            date=date.fromisoformat(day),
            description=description,
            counterparty=counterparty,
        )
        for i, (day, amount, description, counterparty) in enumerate(_ROWS)
    ]
