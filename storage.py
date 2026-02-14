# storage.py
import sqlite3
import os
from datetime import datetime
from typing import Optional
from config import StorageMode
from models import MarketData, Signal


class DataStorage:
    """数据存储（支持SQLite和内存模式）"""

    def __init__(self, mode: StorageMode, db_path: str = None):
        self.mode = mode
        if mode == StorageMode.SQLITE:
            self.db_path = db_path or "data/monitor.db"
            self._init_db()

    def _init_db(self):
        """初始化数据库表"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS market_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE UNIQUE,
                    fear_greed_index INTEGER,
                    vix REAL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE,
                    fear_greed_index INTEGER,
                    vix REAL,
                    action TEXT,
                    position_level INTEGER,
                    reason TEXT,
                    sent BOOLEAN DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.commit()

    def save_market_data(self, data: MarketData):
        """保存市场数据"""
        if self.mode != StorageMode.SQLITE:
            return

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO market_data
                (date, fear_greed_index, vix, created_at)
                VALUES (?, ?, ?, ?)
            """, (data.date.date(), data.fear_greed_index, data.vix, data.created_at))
            conn.commit()

    def save_signal(self, signal: Signal):
        """保存交易信号"""
        if self.mode != StorageMode.SQLITE:
            return

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT INTO signals
                (date, fear_greed_index, vix, action, position_level, reason, sent)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (signal.date, signal.fear_greed_index, signal.vix,
                  signal.action, signal.position_level, signal.reason, signal.sent))
            conn.commit()

    def get_latest_data(self, days: int = 30) -> list[MarketData]:
        """获取最近N天的市场数据"""
        if self.mode != StorageMode.SQLITE:
            return []

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM market_data
                ORDER BY date DESC LIMIT ?
            """, (days,))
            rows = cursor.fetchall()

            return [MarketData(
                date=datetime.strptime(row["date"], "%Y-%m-%d"),
                fear_greed_index=row["fear_greed_index"],
                vix=row["vix"],
                created_at=datetime.fromisoformat(row["created_at"])
            ) for row in rows]

    def get_latest_signal(self) -> Optional[Signal]:
        """获取最近的交易信号"""
        if self.mode != StorageMode.SQLITE:
            return None

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM signals ORDER BY created_at DESC LIMIT 1
            """)
            row = cursor.fetchone()

            if row:
                return Signal(
                    date=datetime.fromisoformat(row["date"]),
                    fear_greed_index=row["fear_greed_index"],
                    vix=row["vix"],
                    action=row["action"],
                    position_level=row["position_level"],
                    reason=row["reason"],
                    sent=bool(row["sent"])
                )
            return None

    def mark_signal_sent(self, signal_id: int):
        """标记信号已发送"""
        if self.mode != StorageMode.SQLITE:
            return

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("UPDATE signals SET sent = 1 WHERE id = ?", (signal_id,))
            conn.commit()
