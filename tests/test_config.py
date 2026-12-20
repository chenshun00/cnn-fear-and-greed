# tests/test_config.py
from config import Config, EmailProvider, StorageMode


def test_default_config():
    config = Config()
    assert config.storage_mode == StorageMode.MEMORY
    assert config.email_provider == EmailProvider.QQ

def test_email_provider_values():
    assert EmailProvider.GMAIL.value == "gmail"
    assert EmailProvider.QQ.value == "qq"

def test_storage_mode_values():
    assert StorageMode.SQLITE.value == "sqlite"
    assert StorageMode.MEMORY.value == "memory"
