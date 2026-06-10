"""Central settings. Everything overridable via environment / .env.

DATABASE_URL defaults to local SQLite; point it at Supabase/Postgres later
(models use portable SQLAlchemy types, no SQLite-only features).
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./relata.db"
    groq_api_key: str = ""          # empty -> MockProvider
    # Free-tier routing (per console.groq.com/docs/rate-limits, June 2026):
    #   extraction -> llama-3.1-8b-instant   (30 RPM, 14.4K req/day, 6K TPM: the big quota)
    #   drafting   -> llama-3.3-70b-versatile (30 RPM, 1K req/day: spend it where quality shows)
    groq_model: str = "llama-3.1-8b-instant"
    groq_draft_model: str = "llama-3.3-70b-versatile"
    #   voice     -> whisper-large-v3-turbo (~2K audio req/day, 25MB max upload)
    groq_stt_model: str = "whisper-large-v3-turbo"
    groq_base_url: str = "https://api.groq.com/openai/v1"
    cors_origins: str = "http://localhost:3000"
    # Confidence gating: below this band, no outbound draft is pre-generated.
    draft_min_band: str = "Medium"


settings = Settings()
