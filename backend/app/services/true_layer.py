"""TrueLayer Data API: auth link, token exchange, and transaction fetch."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import quote, urlencode

import httpx

from app.config import settings
from app.services.ingest import BankTransaction

SCOPES = "info accounts balance transactions offline_access"


def _hosts() -> tuple[str, str]:
    if settings.truelayer_sandbox:
        return "https://auth.truelayer-sandbox.com", "https://api.truelayer-sandbox.com"
    return "https://auth.truelayer.com", "https://api.truelayer.com"


@dataclass
class TokenSet:
    access_token: str
    refresh_token: str | None
    expires_at: datetime


def redirect_uri() -> str:
    return f"{settings.api_url}/banks/callback"


def auth_link(state: str) -> str:
    auth_host, _ = _hosts()
    # uk-cs-mock is TrueLayer's sandbox "Mock" bank.
    providers = "uk-cs-mock uk-ob-all uk-oauth-all" if settings.truelayer_sandbox else "uk-ob-all uk-oauth-all"
    params = {
        "response_type": "code",
        "client_id": settings.truelayer_client_id,
        "redirect_uri": redirect_uri(),
        "scope": SCOPES,
        "state": state,
        "providers": providers,
    }
    return f"{auth_host}/?{urlencode(params, quote_via=quote)}"


def _token_request(data: dict) -> TokenSet:
    auth_host, _ = _hosts()
    payload = {
        "client_id": settings.truelayer_client_id,
        "client_secret": settings.truelayer_client_secret,
        **data,
    }
    resp = httpx.post(f"{auth_host}/connect/token", data=payload, timeout=20)
    resp.raise_for_status()
    body = resp.json()
    return TokenSet(
        access_token=body["access_token"],
        refresh_token=body.get("refresh_token"),
        expires_at=datetime.now(timezone.utc) + timedelta(seconds=int(body.get("expires_in", 3600))),
    )


def exchange_code(code: str) -> TokenSet:
    return _token_request(
        {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri()}
    )


def refresh(refresh_token: str) -> TokenSet:
    return _token_request({"grant_type": "refresh_token", "refresh_token": refresh_token})


def fetch_transactions(access_token: str, since: date) -> list[BankTransaction]:
    _, api_host = _hosts()
    headers = {"Authorization": f"Bearer {access_token}"}
    out: list[BankTransaction] = []
    with httpx.Client(base_url=api_host, headers=headers, timeout=30) as client:
        accounts = client.get("/data/v1/accounts")
        accounts.raise_for_status()
        for account in accounts.json().get("results", []):
            account_id = account["account_id"]
            resp = client.get(
                f"/data/v1/accounts/{account_id}/transactions",
                params={"from": since.isoformat(), "to": date.today().isoformat()},
            )
            resp.raise_for_status()
            for t in resp.json().get("results", []):
                out.append(_normalise(account_id, t))
    return out


def _normalise(account_id: str, t: dict) -> BankTransaction:
    amount = Decimal(str(t["amount"]))
    if t.get("transaction_type") == "DEBIT" and amount > 0:
        amount = -amount
    return BankTransaction(
        external_id=f"{account_id}:{t['transaction_id']}",
        amount=amount,
        date=date.fromisoformat(t["timestamp"][:10]),
        description=t.get("description"),
        counterparty=t.get("merchant_name"),
        currency=t.get("currency", "GBP"),
    )
