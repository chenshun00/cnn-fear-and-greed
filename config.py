# config.py
import os
from dataclasses import dataclass, field
from enum import Enum

from dotenv import load_dotenv

load_dotenv()


class EmailProvider(Enum):
    GMAIL = "gmail"
    QQ = "qq"


class StorageMode(Enum):
    SQLITE = "sqlite"
    MEMORY = "memory"


@dataclass
class Config:
    """全局配置"""
    storage_mode: StorageMode = StorageMode.MEMORY
    db_path: str = "data/monitor.db"
    email_provider: EmailProvider = EmailProvider.QQ
    email_sender: str = ""
    email_password: str = field(default="", repr=False)
    email_recipient: str = ""
    schedule_time: str = "06:15"
    timezone: str = "Asia/Shanghai"
    strategy_mode: str = "allocation"
    portfolio_json: str = field(default="", repr=False)

    @classmethod
    def from_env(cls) -> "Config":
        """从环境变量加载配置"""
        storage_mode_str = os.getenv("STORAGE_MODE") or "memory"
        storage_mode = StorageMode(storage_mode_str.lower())

        email_provider_str = os.getenv("EMAIL_PROVIDER") or "qq"
        email_provider = EmailProvider(email_provider_str.lower())

        return cls(
            storage_mode=storage_mode,
            db_path=os.getenv("DB_PATH") or "data/monitor.db",
            strategy_mode=os.getenv("STRATEGY_MODE") or "allocation",
            portfolio_json=os.getenv("PORTFOLIO_JSON") or "",
            email_provider=email_provider,
            email_sender=os.getenv("EMAIL_SENDER") or "",
            email_password=os.getenv("EMAIL_PASSWORD") or "",
            email_recipient=os.getenv("EMAIL_RECIPIENT") or "",
        )
