"""Shared backend configuration loaded from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    """Application settings for FastAPI, CORS, and MongoDB."""

    app_name: str = os.getenv("APP_NAME", "RADAR AI API")
    app_env: str = os.getenv("APP_ENV", "development")
    api_prefix: str = os.getenv("API_PREFIX", "/api")
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip()
    )
    mongodb_uri: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    mongodb_db_name: str = os.getenv("MONGODB_DB_NAME", "radar_ai")
    mongodb_timeout_ms: int = int(os.getenv("MONGODB_TIMEOUT_MS", "3000"))

    # Scrapingdog API credentials (endpoints & params intentionally unconfigured until Phase 2+)
    scrapingdog_api_key: str = os.getenv("SCRAPINGDOG_API_KEY", "")

    # Configurable opportunity scoring weights & sufficiency threshold
    scoring_weight_demand: float = float(os.getenv("SCORING_WEIGHT_DEMAND", "0.30"))
    scoring_weight_competition: float = float(
        os.getenv("SCORING_WEIGHT_COMPETITION", "0.25")
    )
    scoring_weight_product_availability: float = float(
        os.getenv("SCORING_WEIGHT_PRODUCT_AVAILABILITY", "0.20")
    )
    scoring_weight_customer_pain: float = float(
        os.getenv("SCORING_WEIGHT_CUSTOMER_PAIN", "0.25")
    )
    scoring_min_required_dimensions: int = int(
        os.getenv("SCORING_MIN_REQUIRED_DIMENSIONS", "2")
    )


settings = Settings()
