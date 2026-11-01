from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Local default is SQLite so the app runs before Supabase exists.
    database_url: str = "sqlite:///./ecready.db"
    frontend_url: str = "http://localhost:3000"
    api_url: str = "http://localhost:8000"

    # Signs OAuth state and encrypts stored bank tokens. Must be set outside demo mode.
    app_secret: str = "dev-only-insecure-secret"

    # Supabase auth. New projects sign JWTs with asymmetric keys (verified via JWKS);
    # set SUPABASE_JWT_SECRET only if your project still uses the legacy HS256 secret.
    supabase_url: str = ""
    supabase_jwt_secret: str = ""

    # Accept "Bearer demo" as a fixed demo user. Never enable in production.
    demo_auth: bool = False

    truelayer_client_id: str = ""
    truelayer_client_secret: str = ""
    truelayer_sandbox: bool = True

    @property
    def truelayer_enabled(self) -> bool:
        return bool(self.truelayer_client_id and self.truelayer_client_secret)


settings = Settings()

if not settings.demo_auth and settings.app_secret == "dev-only-insecure-secret":
    raise RuntimeError("Set APP_SECRET (or DEMO_AUTH=true for local demo mode).")
