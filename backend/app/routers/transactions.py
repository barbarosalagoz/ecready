import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Party, Transaction
from app.db.session import get_db
from app.routers.auth import get_party
from app.schemas.models import TransactionOut, TransactionUpdate
from app.services.categorizer import CAMPAIGN_CATEGORIES, EC_CATEGORIES, INCOME_CATEGORIES

router = APIRouter()


@router.get("/categories")
def categories():
    def group(key: str) -> str:
        if key in INCOME_CATEGORIES:
            return "income"
        return "campaign" if key in CAMPAIGN_CATEGORIES else "other"

    return [{"key": k, "label": v, "group": group(k)} for k, v in EC_CATEGORIES.items()]


@router.get("", response_model=list[TransactionOut])
def list_transactions(needs_review: bool = False, party: Party = Depends(get_party), db: Session = Depends(get_db)):
    q = select(Transaction).where(Transaction.party_id == party.id)
    if needs_review:
        q = q.where(Transaction.ec_category.is_(None))
    return db.scalars(q.order_by(Transaction.date.desc(), Transaction.created_at.desc())).all()


@router.patch("/{transaction_id}", response_model=TransactionOut)
def update_transaction(transaction_id: uuid.UUID, body: TransactionUpdate, party: Party = Depends(get_party),
                       db: Session = Depends(get_db)):
    txn = db.get(Transaction, transaction_id)
    if txn is None or txn.party_id != party.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    fields = body.model_dump(exclude_unset=True)
    if "ec_category" in fields:
        category = fields["ec_category"]
        if category is not None and category not in EC_CATEGORIES:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Unknown category")
        txn.ec_category = category
        txn.category_source = "manual" if category else None
        txn.is_categorised = category is not None
    if "counterparty" in fields:
        txn.counterparty = (fields["counterparty"] or "").strip() or None
    db.commit()
    return txn
