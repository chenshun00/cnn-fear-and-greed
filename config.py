# config.py
import os
from dataclasses import dataclass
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
    email_password: str = ""
    email_recipient: str = ""
    schedule_time: str = "09:10"
    timezone: str = "Asia/Shanghai"

    @classmethod
    def from_env(cls) -> "Config":
        """从环境变量加载配置"""
        storage_mode_str = os.getenv("STORAGE_MODE") or "memory"
        storage_mode = StorageMode.SQLITE if storage_mode_str == "sqlite" else StorageMode.MEMORY

        email_provider_str = os.getenv("EMAIL_PROVIDER") or "qq"
        email_provider = EmailProvider.QQ if email_provider_str.lower() == "qq" else EmailProvider.GMAIL

        return cls(
            storage_mode=storage_mode,
            email_provider=email_provider,
            email_sender=os.getenv("EMAIL_SENDER") or "",
            email_password=os.getenv("EMAIL_PASSWORD") or "",
            email_recipient=os.getenv("EMAIL_RECIPIENT") or "",
        )
