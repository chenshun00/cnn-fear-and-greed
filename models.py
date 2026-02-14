# models.py
from datetime import datetime
from dataclasses import dataclass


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
