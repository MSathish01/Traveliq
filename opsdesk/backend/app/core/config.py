import os
import re
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_DB_PATH = (BACKEND_DIR.parent / "opsdesk.db").resolve()


class Settings(BaseSettings):
    APP_NAME: str = "OpsDesk"
    VERSION: str = "0.1.0"
    DEBUG: bool = False
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = "opsdesk-demo-insecure-secret-key-change-in-prod"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day
    ALGORITHM: str = "HS256"
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://opsdesk-traveli.vercel.app",
    ]
    
    # Domain Configurations (Defaults from Section 3.5 & 4)
    TBOH_REGEX: str = r"^TBOH-\d{6}$"
    
    # Taxonomy
    INTENTS: List[str] = [
        "refund",
        "cancellation",
        "amendment",
        "voucher_confirmation",
        "payment_issue",
        "inventory_sync",
        "supplier_issue",
        "check_in_issue",
        "special_request",
        "other",
    ]
    
    THEMES: List[str] = [
        "refund delay",
        "inventory sync",
        "special request",
        "payment failure",
        "voucher issue",
        "cancellation policy",
        "supplier no response",
        "other",
    ]
    
    PRIORITIES: List[str] = [
        "urgent",
        "high",
        "normal",
        "low",
    ]
    
    STATUSES: List[str] = [
        "new",
        "open",
        "pending",
        "escalated",
        "resolved",
        "closed",
    ]
    
    ROLES: List[str] = [
        "requester",
        "agent",
        "escalation_manager",
        "lead",
        "admin",
    ]
    
    ARCHIVE_RETENTION_DAYS: int = 90

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    def validate_tboh(self, tboh: str) -> bool:
        return bool(re.match(self.TBOH_REGEX, tboh.strip()))


settings = Settings()
