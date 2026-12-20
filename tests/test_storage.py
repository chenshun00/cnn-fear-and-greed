# tests/test_storage.py
import os
import tempfile
from datetime import datetime

from config import StorageMode
from models import MarketData, Signal
from storage import DataStorage


def test_memory_mode_no_persistence():
    """内存模式不持久化"""
    storage = DataStorage(StorageMode.MEMORY)
    data = MarketData(
        date=datetime(2026, 2, 14),
        fear_greed_index=30,
        vix=20.0,
        created_at=datetime(2026, 2, 14, 9, 10)
    )
    storage.save_market_data(data)
    result = storage.get_latest_data(1)
    assert len(result) == 0


def test_sqlite_mode_persistence():
    """SQLite模式持久化"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        storage = DataStorage(StorageMode.SQLITE, db_path)

        data = MarketData(
            date=datetime(2026, 2, 14),
            fear_greed_index=30,
            vix=20.0,
            created_at=datetime(2026, 2, 14, 9, 10)
        )
        storage.save_market_data(data)

        result = storage.get_latest_data(1)
        assert len(result) == 1
        assert result[0].fear_greed_index == 30


def test_sqlite_save_signal():
    """SQLite保存信号"""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        storage = DataStorage(StorageMode.SQLITE, db_path)

        signal = Signal(
            date=datetime(2026, 2, 14),
            fear_greed_index=30,
            vix=20.0,
            action="加仓",
            position_level=70,
            reason="测试",
            sent=False
        )
        storage.save_signal(signal)

        latest = storage.get_latest_signal()
        assert latest is not None
        assert latest.action == "加仓"
