import os
import uuid
from datetime import datetime, timedelta, timezone

os.environ.update(
    DATABASE_URL="sqlite:///:memory:",
    DEMO_AUTH="true",
    SUPABASE_JWT_SECRET="test-jwt-secret-at-least-32-bytes-long",
    APP_SECRET="test-app-secret-at-least-32-bytes-long",
    TRUELAYER_CLIENT_ID="",
    TRUELAYER_CLIENT_SECRET="",
)

import jwt  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.session import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


def token_for(user_id: uuid.UUID, email: str = "t@example.com") -> dict:
    claims = {"sub": str(user_id), "email": email, "aud": "authenticated",
              "exp": datetime.now(timezone.utc) + timedelta(hours=1)}
    return {"Authorization": f"Bearer {jwt.encode(claims, os.environ['SUPABASE_JWT_SECRET'], 'HS256')}"}


DEMO = {"Authorization": "Bearer demo"}
