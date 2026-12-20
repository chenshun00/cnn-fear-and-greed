# tests/test_models.py
from datetime import datetime

from models import MarketData, Signal


def test_market_data_creation():
    data = MarketData(
        date=datetime(2026, 2, 14),
        fear_greed_index=25,
        vix=22.5,
        created_at=datetime(2026, 2, 14, 9, 10)
    )
    assert data.fear_greed_index == 25
    assert data.vix == 22.5


def test_signal_creation():
    signal = Signal(
        date=datetime(2026, 2, 14),
        fear_greed_index=25,
        vix=22.5,
        action="加仓",
        position_level=70,
        reason="FG≤30且VIX≥20",
        sent=False
    )
    assert signal.action == "加仓"
    assert signal.position_level == 70
