import logging
import uuid
from datetime import date, datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import BankConnection, Party, Transaction
from app.db.session import get_db
from app.routers.auth import get_party
from app.schemas.models import BankStatus, ConnectOut
from app.services import true_layer
from app.services.demo_data import demo_transactions
from app.services.ingest import ingest
from app.services.secrets import decrypt, encrypt

log = logging.getLogger(__name__)
router = APIRouter()

HISTORY_DAYS = 400  # covers the current and previous calendar year's aggregation


def make_state(party_id: uuid.UUID) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=15)
    return jwt.encode({"party_id": str(party_id), "exp": exp, "purpose": "bank"}, settings.app_secret, "HS256")


def read_state(state: str) -> uuid.UUID:
    claims = jwt.decode(state, settings.app_secret, algorithms=["HS256"])
    if claims.get("purpose") != "bank":
        raise jwt.InvalidTokenError("wrong purpose")
    return uuid.UUID(claims["party_id"])


def _access_token(db: Session, conn: BankConnection) -> str:
    if conn.expires_at.replace(tzinfo=conn.expires_at.tzinfo or timezone.utc) > datetime.now(timezone.utc) + timedelta(minutes=2):
        return decrypt(conn.access_token)
    if not conn.refresh_token:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bank access expired. Reconnect your bank account.")
    tokens = true_layer.refresh(decrypt(conn.refresh_token))
    conn.access_token = encrypt(tokens.access_token)
    if tokens.refresh_token:
        conn.refresh_token = encrypt(tokens.refresh_token)
    conn.expires_at = tokens.expires_at
    db.commit()
    return tokens.access_token


def _sync(db: Session, party_id: uuid.UUID, conn: BankConnection) -> int:
    txns = true_layer.fetch_transactions(_access_token(db, conn), date.today() - timedelta(days=HISTORY_DAYS))
    added = ingest(db, party_id, txns)
    conn.last_synced_at = datetime.now(timezone.utc)
    db.commit()
    return added


@router.get("/status", response_model=BankStatus)
def bank_status(party: Party = Depends(get_party), db: Session = Depends(get_db)):
    conn = db.scalar(select(BankConnection).where(BankConnection.party_id == party.id))
    count = db.scalar(select(func.count()).select_from(Transaction).where(Transaction.party_id == party.id))
    return BankStatus(
        mode="truelayer" if settings.truelayer_enabled else "demo",
        connected=conn is not None or count > 0,
        last_synced_at=conn.last_synced_at if conn else None,
        transaction_count=count,
    )


@router.post("/connect", response_model=ConnectOut)
def connect(party: Party = Depends(get_party), db: Session = Depends(get_db)):
    if settings.truelayer_enabled:
        return ConnectOut(redirect_url=true_layer.auth_link(make_state(party.id)))
    # No TrueLayer credentials yet: load the fictional demo feed instead.
    return ConnectOut(imported=ingest(db, party.id, demo_transactions()))


@router.get("/callback", include_in_schema=False)
def callback(code: str | None = None, state: str | None = None, error: str | None = None,
             db: Session = Depends(get_db)):
    # Reached by browser redirect from TrueLayer, so there is no auth header: the signed
    # state is what ties this back to the party that started the connection.
    dashboard = f"{settings.frontend_url}/dashboard"
    if error or not code or not state:
        return RedirectResponse(f"{dashboard}?bank_error={error or 'cancelled'}")
    try:
        party_id = read_state(state)
    except (jwt.PyJWTError, ValueError, KeyError):
        return RedirectResponse(f"{dashboard}?bank_error=invalid_state")
    if db.get(Party, party_id) is None:
        return RedirectResponse(f"{dashboard}?bank_error=invalid_state")

    try:
        tokens = true_layer.exchange_code(code)
    except Exception:
        log.exception("TrueLayer code exchange failed")
        return RedirectResponse(f"{dashboard}?bank_error=exchange_failed")

    conn = db.scalar(select(BankConnection).where(BankConnection.party_id == party_id))
    if conn is None:
        conn = BankConnection(party_id=party_id, access_token="", expires_at=tokens.expires_at)
        db.add(conn)
    conn.access_token = encrypt(tokens.access_token)
    conn.refresh_token = encrypt(tokens.refresh_token) if tokens.refresh_token else None
    conn.expires_at = tokens.expires_at
    db.commit()

    try:
        _sync(db, party_id, conn)
    except Exception:
        log.exception("Initial transaction sync failed")
        return RedirectResponse(f"{dashboard}?bank_error=sync_failed")
    return RedirectResponse(f"{dashboard}?connected=1")


@router.post("/sync", response_model=ConnectOut)
def sync(party: Party = Depends(get_party), db: Session = Depends(get_db)):
    conn = db.scalar(select(BankConnection).where(BankConnection.party_id == party.id))
    if conn is None:
        if not settings.truelayer_enabled:
            return ConnectOut(imported=ingest(db, party.id, demo_transactions()))
        raise HTTPException(status.HTTP_409_CONFLICT, "Connect a bank account first")
    try:
        return ConnectOut(imported=_sync(db, party.id, conn))
    except HTTPException:
        raise
    except Exception:
        log.exception("Transaction sync failed")
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Could not reach your bank. Try again shortly.")
