"""Verifies Supabase session JWTs (magic-link login happens in the frontend) and onboarding."""

import uuid
from dataclasses import dataclass
from functools import lru_cache

import jwt
from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Party, PartyUser
from app.db.session import get_db
from app.schemas.models import MeOut, PartyCreate, PartyOut

router = APIRouter()

DEMO_USER_ID = uuid.UUID("00000000-0000-4000-8000-000000000001")


@dataclass
class CurrentUser:
    id: uuid.UUID
    email: str | None


@lru_cache
def _jwks_client() -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{settings.supabase_url}/auth/v1/.well-known/jwks.json", cache_keys=True)


def decode_token(token: str) -> dict:
    if settings.supabase_jwt_secret:
        return jwt.decode(token, settings.supabase_jwt_secret, algorithms=["HS256"], audience="authenticated")
    if not settings.supabase_url:
        raise jwt.InvalidTokenError("Supabase is not configured")
    key = _jwks_client().get_signing_key_from_jwt(token)
    return jwt.decode(token, key, algorithms=["ES256", "RS256"], audience="authenticated")


def get_current_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    token = authorization.removeprefix("Bearer ").strip() if authorization else ""
    if settings.demo_auth and token in ("", "demo"):
        return CurrentUser(id=DEMO_USER_ID, email="treasurer@demo.local")
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not signed in")
    try:
        claims = decode_token(token)
        return CurrentUser(id=uuid.UUID(claims["sub"]), email=claims.get("email"))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired session")


def get_party(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)) -> Party:
    link = db.get(PartyUser, user.id)
    if link is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Create your party profile first")
    return db.get(Party, link.party_id)


@router.get("/me", response_model=MeOut)
def me(user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    link = db.get(PartyUser, user.id)
    party = db.get(Party, link.party_id) if link else None
    return MeOut(user_id=user.id, email=user.email, party=PartyOut.model_validate(party) if party else None)


@router.post("/party", response_model=PartyOut, status_code=status.HTTP_201_CREATED)
def create_party(body: PartyCreate, user: CurrentUser = Depends(get_current_user), db: Session = Depends(get_db)):
    if db.get(PartyUser, user.id):
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have a party profile")
    ec_ref = body.ec_ref.strip() or None if body.ec_ref else None
    if ec_ref and db.query(Party).filter(Party.ec_ref == ec_ref).first():
        raise HTTPException(status.HTTP_409_CONFLICT, "A party with that EC reference is already registered")
    party = Party(name=body.name.strip(), ec_ref=ec_ref, is_accounting_unit=body.is_accounting_unit)
    db.add(party)
    db.flush()
    db.add(PartyUser(id=user.id, party_id=party.id, full_name=body.full_name, email=user.email))
    db.commit()
    return party
