from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # App
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_KEY: str = "demo-api-key-change-in-prod"
    BASE_URL: str = "http://localhost:8000"

    # Database (Supabase session pooler — uses NullPool, no prepared statements)
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@db.xxx.supabase.co:5432/postgres"

    # Twilio
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""

    # Deepgram
    DEEPGRAM_API_KEY: str = ""

    # Cartesia
    CARTESIA_API_KEY: str = ""
    CARTESIA_VOICE_ID: str = "a0e99841-438c-4a64-b679-ae501e7d6091"
    CARTESIA_MODEL_ID: str = "sonic-2"

    # Groq (replaces Anthropic — free tier)
    GROQ_API_KEY: str = ""
    LLM_MODEL: str = "llama-3.1-8b-instant"   # fast free model on Groq

    # Clinic defaults (seeded on first run)
    DEFAULT_CLINIC_NAME: str = "Sunshine Dental"
    DEFAULT_CLINIC_PHONE: str = "+10000000000"
    DEFAULT_BUSINESS_HOURS: str = "Monday-Friday 8am-6pm, Saturday 9am-2pm"
    DEFAULT_ADDRESS: str = "123 Main Street, Austin TX 78701"
    DEFAULT_ACCEPTED_INSURANCE: str = "Delta Dental, Cigna, Aetna, BlueCross BlueShield, MetLife, United Concordia"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()