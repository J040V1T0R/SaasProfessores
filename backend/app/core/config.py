from pydantic_settings import BaseSettings
from functools import lru_cache
from pathlib import Path

# .env fica na raiz do projeto (SaasProfessores/.env)
_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    # App
    app_env: str = "development"
    app_secret_key: str = "dev-secret-key"
    app_port: int = 8000

    # Google Gemini API
    google_api_key: str

    # Evolution API (WhatsApp) — opcional em desenvolvimento
    evolution_api_url: str = "http://evolution-api:8080"
    evolution_api_key: str = "dev-key"
    evolution_instance_name: str = "saas-professores"

    # Supabase
    supabase_url: str
    supabase_service_key: str

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # MercadoPago
    mercadopago_access_token: str = ""
    mercadopago_public_key: str = ""

    # Webhook
    webhook_base_url: str = "http://localhost:8000"

    # Limites
    free_plan_monthly_limit: int = 5

    class Config:
        env_file = str(_ENV_FILE)
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
