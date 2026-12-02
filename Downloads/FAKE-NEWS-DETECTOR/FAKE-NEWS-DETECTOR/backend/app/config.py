from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # repository root


class Settings(BaseSettings):
    app_name: str = "Fake News Detector API"
    app_version: str = "1.0.0"
    environment: str = "development"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    frontend_url: str = "http://localhost:5173"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "fake_news_detector"

    jwt_secret: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    admin_email: str = ""
    model_path: str = str(ROOT / "ml_model" / "models" / "model.joblib")
    confidence_threshold: float = 0.65
    google_factcheck_api_key: str = ""
    tesseract_cmd: str = ""
    max_upload_mb: int = 5

    rate_limit_enabled: bool = True
    rate_limit_default: int = 120   # requests / minute / IP
    rate_limit_auth: int = 15
    rate_limit_analyze: int = 30

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"


settings = Settings()
