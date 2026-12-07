import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv(
        "APP_NAME",
        "Delivery Express API",
    )
    environment: str = os.getenv(
        "ENVIRONMENT",
        "development",
    )
    frontend_origin: str = os.getenv(
        "FRONTEND_ORIGIN",
        "http://localhost:5173",
    )
    database_url: str = os.getenv("DATABASE_URL", "")

    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "")
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = int(
        os.getenv("JWT_EXPIRATION_MINUTES", "30")
    )


settings = Settings()
