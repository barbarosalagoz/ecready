import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Transaction
from app.services.categorizer import categorise


@dataclass
class BankTransaction:
    external_id: str
    amount: Decimal
    date: date
    description: str | None
    counterparty: str | None = None
    currency: str = "GBP"


def ingest(db: Session, party_id: uuid.UUID, txns: list[BankTransaction]) -> int:
    """Store new transactions (skipping ones already seen) and auto-categorise them."""
    existing = set(
        db.scalars(select(Transaction.external_id).where(Transaction.party_id == party_id)).all()
    )
    added = 0
    for t in txns:
        if t.external_id in existing:
            continue
        category = categorise(t.description, t.counterparty, t.amount)
        db.add(
            Transaction(
                party_id=party_id,
                external_id=t.external_id,
                amount=t.amount,
                currency=t.currency,
                description=t.description,
                counterparty=t.counterparty,
                date=t.date,
                ec_category=category,
                category_source="rule" if category else None,
                is_categorised=category is not None,
            )
        )
        existing.add(t.external_id)
        added += 1
    db.commit()
    return added
