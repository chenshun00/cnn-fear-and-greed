# models.py
from dataclasses import dataclass
from datetime import datetime


@dataclass
class MarketData:
    """每日市场数据"""
    date: datetime
    fear_greed_index: int
    vix: float
    created_at: datetime


@dataclass
class Signal:
    """交易信号"""
    date: datetime
    fear_greed_index: int
    vix: float
    action: str
    position_level: int
    reason: str
    sent: bool
    # 非空表示监控提醒。position_level 此时为名义敞口百分比，-1 表示不适用。
    alert_key: str = ""
