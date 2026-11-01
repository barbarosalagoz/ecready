from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import models  # noqa: F401  (registers tables on Base.metadata)
from app.db.session import Base, engine
from app.routers import auth, banks, returns, transactions


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Local SQLite gets tables created automatically; Postgres uses supabase/migrations.
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(engine)
    yield


app = FastAPI(title="ECReady API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(banks.router, prefix="/banks", tags=["banks"])
app.include_router(transactions.router, prefix="/transactions", tags=["transactions"])
app.include_router(returns.router, prefix="/returns", tags=["returns"])


@app.get("/health")
def health():
    return {"status": "ok"}
