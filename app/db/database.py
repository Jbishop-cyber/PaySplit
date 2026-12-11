from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    PAYSTACK_SECRET_KEY: str | None = None
    HEPAID_SECRET_KEY: str | None = None
    HEPAID_BASE_URL: str | None = None
    HEPAID_WEBHOOK_SECRET: str | None = None

    BREVO_API_KEY: str
    BREVO_SENDER_EMAIL: str
    BREVO_SENDER_NAME: str = "PaySplit"
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = https://paysplit-9q6r.onrender.com/docs

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

settings = Settings()

engine = create_engine(
    settings.DATABASE_URL,
    echo=True
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

Base = declarative_base()
