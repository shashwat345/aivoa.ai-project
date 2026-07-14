"""Application configuration loaded from environment variables / .env file."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://crm_user:crm_password@localhost:5432/crm_hcp"

    groq_api_key: str | None = None
    groq_primary_model: str = "gemma2-9b-it"
    groq_fallback_model: str = "llama-3.3-70b-versatile"

    frontend_origin: str = "http://localhost:5173"

    @property
    def mock_mode(self) -> bool:
        # Run the LangGraph agent with canned responses when no real API key is configured.
        # Treats missing/blank keys AND the untouched .env.example placeholder as "no key",
        # so simply copying .env.example -> .env without editing it doesn't try to call Groq
        # with a fake key and crash with a 500.
        key = (self.groq_api_key or "").strip()
        if not key or key == "your_groq_api_key_here":
            return True
        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()
