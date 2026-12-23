"""Application configuration, driven by environment variables."""
import os
from dataclasses import dataclass, field
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_CORS_ORIGINS = [
    "http://localhost:3000",   # React (Create React App / Next.js)
    "http://127.0.0.1:3000",
    "http://localhost:5173",   # Vite
    "http://127.0.0.1:5173",
]


def _cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "").strip()
    if not raw:
        return list(DEFAULT_CORS_ORIGINS)
    if raw == "*":
        return ["*"]
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "House Price Prediction API")
    app_version: str = os.getenv("APP_VERSION", "1.0.0")
    environment: str = os.getenv("ENVIRONMENT", "development")
    model_path: Path = Path(
        os.getenv("MODEL_PATH", str(BACKEND_ROOT / "models" / "house_price_model.joblib"))
    )
    metadata_path: Path = Path(
        os.getenv("MODEL_METADATA_PATH", str(BACKEND_ROOT / "models" / "model_metadata.json"))
    )
    cors_origins: list[str] = field(default_factory=_cors_origins)
    port: int = int(os.getenv("PORT", "8000"))


settings = Settings()
