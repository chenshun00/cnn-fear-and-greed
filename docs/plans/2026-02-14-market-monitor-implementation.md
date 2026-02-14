# Market Monitor Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an automated market monitoring system that tracks CNN Fear & Greed Index and VIX, generates position recommendations, and sends email notifications.

**Architecture:** Python-based monitoring system with modular design. Data fetcher retrieves market indicators, analyzer applies strategy rules, notifier sends email alerts. Supports both SQLite persistence and memory-only mode for GitHub Actions compatibility.

**Tech Stack:** Python 3.11, requests, smtplib, SQLite, GitHub Actions

---

## Task 1: Project Setup

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `data/.gitkeep`

**Step 1: Create requirements.txt**

```txt
requests>=2.31.0
python-dotenv>=1.0.0
```

**Step 2: Create .env.example**

```bash
# Storage mode: sqlite or memory
STORAGE_MODE=memory

# Email provider: gmail or qq
EMAIL_PROVIDER=qq
EMAIL_SENDER=your_email@qq.com
EMAIL_PASSWORD=your_authorization_code
EMAIL_RECIPIENT=your_email@qq.com
```

**Step 3: Create .gitignore**

```gitignore
# Environment
.env
__pycache__/
*.py[cod]
*$py.class
.Python
venv/
.venv/

# Data
data/*.db

# IDE
.vscode/
.idea/
```

**Step 4: Create data directory placeholder**

```bash
mkdir -p data
touch data/.gitkeep
```

**Step 5: Commit**

```bash
git add requirements.txt .env.example .gitignore data/.gitkeep
git commit -m "chore: initial project setup"
```

---

## Task 2: Data Models

**Files:**
- Create: `models.py`
- Create: `tests/__init__.py`
- Create: `tests/test_models.py`

**Step 1: Write the failing test**

```python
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
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_models.py -v`
Expected: FAIL with "No module named 'models'"

**Step 3: Write minimal implementation**

```python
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
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_models.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add models.py tests/__init__.py tests/test_models.py
git commit -m "feat: add data models"
```

---

## Task 3: Configuration Module

**Files:**
- Create: `config.py`
- Create: `tests/test_config.py`

**Step 1: Write the failing test**

```python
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
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_config.py -v`
Expected: FAIL with "No module named 'config'"

**Step 3: Write minimal implementation**

```python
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
        storage_mode_str = os.getenv("STORAGE_MODE", "memory")
        storage_mode = StorageMode(storage_mode_str) if storage_mode_str == "sqlite" else StorageMode.MEMORY

        email_provider_str = os.getenv("EMAIL_PROVIDER", "qq")
        email_provider = EmailProvider.QQ if email_provider_str == "qq" else EmailProvider.GMAIL

        return cls(
            storage_mode=storage_mode,
            email_provider=email_provider,
            email_sender=os.getenv("EMAIL_SENDER", ""),
            email_password=os.getenv("EMAIL_PASSWORD", ""),
            email_recipient=os.getenv("EMAIL_RECIPIENT", ""),
        )
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_config.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add config.py tests/test_config.py
git commit -m "feat: add configuration module"
```

---

## Task 4: Data Fetcher - Fear & Greed Index

**Files:**
- Create: `data_fetcher.py`
- Create: `tests/test_data_fetcher.py`

**Step 1: Write the failing test**

```python
# tests/test_data_fetcher.py
import pytest
from unittest.mock import patch, Mock
from data_fetcher import DataFetcher

def test_parse_fear_greed_index():
    fetcher = DataFetcher()

    # 模拟CNN API响应
    mock_response = Mock()
    mock_response.json.return_value = {
        "fear_and_greed": {
            "score": 45
        }
    }

    with patch.object(fetcher, '_fetch_cnn_data', return_value=mock_response):
        result = fetcher.get_fear_greed_index()
        assert 0 <= result <= 100

def test_fear_greed_index_bounds():
    """测试指数在有效范围内"""
    fetcher = DataFetcher()
    # 直接测试解析逻辑
    mock_data = {"fear_and_greed": {"score": 75}}
    result = fetcher._parse_fear_greed_index(mock_data)
    assert result == 75
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_data_fetcher.py -v`
Expected: FAIL with "No module named 'data_fetcher'"

**Step 3: Write minimal implementation**

```python
# data_fetcher.py
import requests
from datetime import datetime
from models import MarketData

CNN_API_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"

class DataFetcher:
    """获取CNN恐慌贪婪指数和VIX数据"""

    def get_fear_greed_index(self) -> int:
        """从CNN获取恐慌贪婪指数 (0-100)"""
        response = self._fetch_cnn_data()
        data = response.json()
        return self._parse_fear_greed_index(data)

    def _fetch_cnn_data(self) -> requests.Response:
        """获取CNN原始数据"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(CNN_API_URL, headers=headers, timeout=30)
        response.raise_for_status()
        return response

    def _parse_fear_greed_index(self, data: dict) -> int:
        """解析恐慌贪婪指数"""
        score = data.get("fear_and_greed", {}).get("score", 50)
        return int(score)
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_data_fetcher.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add data_fetcher.py tests/test_data_fetcher.py
git commit -m "feat: add fear & greed index fetcher"
```

---

## Task 5: Data Fetcher - VIX Index

**Files:**
- Modify: `data_fetcher.py`
- Modify: `tests/test_data_fetcher.py`

**Step 1: Write the failing test**

```python
# tests/test_data_fetcher.py (追加)
def test_parse_vix_index():
    fetcher = DataFetcher()

    mock_data = {"chart": {"result": [{"meta": {"regularMarketPrice": 22.5}}]}}
    result = fetcher._parse_vix(mock_data)
    assert result == 22.5

def test_vix_positive():
    """VIX应该为正数"""
    fetcher = DataFetcher()
    mock_data = {"chart": {"result": [{"meta": {"regularMarketPrice": 15.0}}]}}
    result = fetcher._parse_vix(mock_data)
    assert result > 0
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_data_fetcher.py::test_parse_vix_index -v`
Expected: FAIL with "AttributeError: 'DataFetcher' object has no attribute '_parse_vix'"

**Step 3: Write minimal implementation**

```python
# data_fetcher.py (追加)
YAHOO_FINANCE_VIX_URL = "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX"

class DataFetcher:
    # ... 已有代码 ...

    def get_vix(self) -> float:
        """获取VIX恐慌指数"""
        response = self._fetch_vix_data()
        data = response.json()
        return self._parse_vix(data)

    def _fetch_vix_data(self) -> requests.Response:
        """获取VIX原始数据"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        params = {"interval": "1d", "range": "1d"}
        response = requests.get(YAHOO_FINANCE_VIX_URL, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        return response

    def _parse_vix(self, data: dict) -> float:
        """解析VIX指数"""
        try:
            result = data.get("chart", {}).get("result", [{}])[0]
            price = result.get("meta", {}).get("regularMarketPrice", 20.0)
            return float(price)
        except (KeyError, IndexError, TypeError):
            return 20.0  # 默认值

    def fetch_all(self) -> MarketData:
        """获取所有数据"""
        now = datetime.now()
        return MarketData(
            date=now,
            fear_greed_index=self.get_fear_greed_index(),
            vix=self.get_vix(),
            created_at=now
        )
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_data_fetcher.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add data_fetcher.py tests/test_data_fetcher.py
git commit -m "feat: add VIX index fetcher"
```

---

## Task 6: Strategy Analyzer

**Files:**
- Create: `analyzer.py`
- Create: `tests/test_analyzer.py`

**Step 1: Write the failing test**

```python
# tests/test_analyzer.py
from analyzer import StrategyAnalyzer

def test_extreme_fear_high_vix():
    """极度恐慌 + 高VIX = 满仓"""
    analyzer = StrategyAnalyzer()
    signal = analyzer.analyze(fg_index=20, vix=28)
    assert signal.action == "满仓"
    assert signal.position_level == 100

def test_extreme_fear_low_vix():
    """极度恐慌 + 低VIX = 重仓"""
    analyzer = StrategyAnalyzer()
    signal = analyzer.analyze(fg_index=20, vix=18)
    assert signal.action == "重仓"
    assert signal.position_level == 90

def test_fear_high_vix():
    """恐慌 + 高VIX = 加仓"""
    analyzer = StrategyAnalyzer()
    signal = analyzer.analyze(fg_index=28, vix=22)
    assert signal.action == "加仓"
    assert signal.position_level == 70

def test_fear_low_vix():
    """恐慌 + 低VIX = 中仓"""
    analyzer = StrategyAnalyzer()
    signal = analyzer.analyze(fg_index=28, vix=15)
    assert signal.action == "中仓"
    assert signal.position_level == 50

def test_extreme_greed():
    """极度贪婪 = 清仓"""
    analyzer = StrategyAnalyzer()
    signal = analyzer.analyze(fg_index=80, vix=12)
    assert signal.action == "清仓"
    assert signal.position_level == 0

def test_caution_zone():
    """警戒区 = 减仓"""
    analyzer = StrategyAnalyzer()
    signal = analyzer.analyze(fg_index=60, vix=15)
    assert signal.action == "减仓"
    assert signal.position_level == 50

def test_neutral_zone():
    """中性区 = 持有"""
    analyzer = StrategyAnalyzer()
    signal = analyzer.analyze(fg_index=52, vix=18)
    assert signal.action == "持有"
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_analyzer.py -v`
Expected: FAIL with "No module named 'analyzer'"

**Step 3: Write minimal implementation**

```python
# analyzer.py
from datetime import datetime
from models import Signal

class StrategyAnalyzer:
    """仓位策略分析引擎"""

    # 恐慌贪婪指数阈值
    FG_EXTREME_FEAR = 25
    FG_FEAR = 30
    FG_MODERATE = 40
    FG_NEUTRAL = 50
    FG_CAUTION = 55
    FG_GREED = 65
    FG_EXTREME_GREED = 75

    # VIX阈值
    VIX_LOW = 15
    VIX_NORMAL = 20
    VIX_HIGH = 25

    def analyze(self, fg_index: int, vix: float) -> Signal:
        """根据恐慌贪婪指数和VIX生成交易信号"""
        action, position, reason = self._evaluate(fg_index, vix)

        return Signal(
            date=datetime.now(),
            fear_greed_index=fg_index,
            vix=vix,
            action=action,
            position_level=position,
            reason=reason,
            sent=False
        )

    def _evaluate(self, fg: int, vix: float) -> tuple[str, int, str]:
        """评估并返回操作建议"""
        # 极度恐慌 (FG <= 25)
        if fg <= self.FG_EXTREME_FEAR:
            if vix >= self.VIX_HIGH:
                return "满仓", 100, f"FG≤{self.FG_EXTREME_FEAR}且VIX≥{self.VIX_HIGH}，极度恐慌"
            return "重仓", 90, f"FG≤{self.FG_EXTREME_FEAR}，恐慌程度高"

        # 恐慌 (25 < FG <= 30)
        if fg <= self.FG_FEAR:
            if vix >= self.VIX_NORMAL:
                return "加仓", 70, f"FG≤{self.FG_FEAR}且VIX≥{self.VIX_NORMAL}"
            return "中仓", 50, f"FG≤{self.FG_FEAR}但VIX较低"

        # 中度 (30 < FG <= 40)
        if fg <= self.FG_MODERATE:
            if vix >= self.VIX_NORMAL:
                return "建仓", 30, f"FG≤{self.FG_MODERATE}且VIX≥{self.VIX_NORMAL}"
            return "轻仓", 20, f"FG≤{self.FG_MODERATE}，可试探"

        # 中性偏恐慌 (40 < FG <= 50)
        if fg <= self.FG_NEUTRAL:
            if vix >= self.VIX_LOW:
                return "试探", 15, f"FG≤{self.FG_NEUTRAL}且VIX≥{self.VIX_LOW}"
            return "观察", 0, "市场情绪平稳，继续观察"

        # 中性区 (50 < FG <= 55)
        if fg <= self.FG_CAUTION:
            return "持有", -1, "中性区域，持有不动"

        # 警戒区 (55 < FG <= 65)
        if fg <= self.FG_GREED:
            return "减仓", 50, f"FG>{self.FG_CAUTION}，开始减仓"

        # 贪婪 (65 < FG <= 75)
        if fg <= self.FG_EXTREME_GREED:
            return "轻仓", 20, f"FG>{self.FG_GREED}，市场贪婪"

        # 极度贪婪 (FG > 75)
        return "清仓", 0, f"FG>{self.FG_EXTREME_GREED}，极度贪婪，建议清仓"
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_analyzer.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add analyzer.py tests/test_analyzer.py
git commit -m "feat: add strategy analyzer"
```

---

## Task 7: Email Notifier

**Files:**
- Create: `notifier.py`
- Create: `tests/test_notifier.py`

**Step 1: Write the failing test**

```python
# tests/test_notifier.py
from notifier import EmailNotifier
from config import EmailProvider

def test_smtp_config_gmail():
    """测试Gmail SMTP配置"""
    config = EmailNotifier._get_smtp_config(EmailProvider.GMAIL)
    assert config["host"] == "smtp.gmail.com"
    assert config["port"] == 587

def test_smtp_config_qq():
    """测试QQ邮箱SMTP配置"""
    config = EmailNotifier._get_smtp_config(EmailProvider.QQ)
    assert config["host"] == "smtp.qq.com"
    assert config["port"] == 587

def test_format_email_subject():
    """测试邮件主题格式"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")
    subject = notifier._format_subject("加仓", 70)
    assert "加仓" in subject
    assert "70" in subject
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_notifier.py -v`
Expected: FAIL with "No module named 'notifier'"

**Step 3: Write minimal implementation**

```python
# notifier.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from config import EmailProvider
from models import Signal

class EmailNotifier:
    """邮件通知服务"""

    SMTP_CONFIGS = {
        EmailProvider.GMAIL: {
            "host": "smtp.gmail.com",
            "port": 587,
        },
        EmailProvider.QQ: {
            "host": "smtp.qq.com",
            "port": 587,
        }
    }

    def __init__(self, provider: EmailProvider, sender: str,
                 password: str, recipient: str):
        self.provider = provider
        self.sender = sender
        self.password = password
        self.recipient = recipient
        self.config = self._get_smtp_config(provider)

    @classmethod
    def _get_smtp_config(cls, provider: EmailProvider) -> dict:
        """获取SMTP配置"""
        return cls.SMTP_CONFIGS.get(provider, cls.SMTP_CONFIGS[EmailProvider.QQ])

    def send_signal(self, signal: Signal) -> bool:
        """发送交易信号邮件"""
        msg = self._build_email(signal)
        return self._send_email(msg)

    def _format_subject(self, action: str, position: int) -> str:
        """格式化邮件主题"""
        if position >= 0:
            return f"【仓位提醒】建议{action}至{position}%"
        return f"【仓位提醒】建议{action}"

    def _build_email(self, signal: Signal) -> MIMEMultipart:
        """构建邮件内容"""
        msg = MIMEMultipart("alternative")
        msg["From"] = self.sender
        msg["To"] = self.recipient
        msg["Subject"] = self._format_subject(signal.action, signal.position_level)

        text = self._format_text_content(signal)
        html = self._format_html_content(signal)

        msg.attach(MIMEText(text, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))

        return msg

    def _format_text_content(self, signal: Signal) -> str:
        """格式化纯文本内容"""
        date_str = signal.date.strftime("%Y-%m-%d")
        position_str = f"{signal.position_level}%" if signal.position_level >= 0 else "保持当前"

        return f"""市场指标 ({date_str})
=====================================
恐慌贪婪指数: {signal.fear_greed_index}
VIX指数: {signal.vix:.2f}

操作建议
=====================================
操作: {signal.action}
建议仓位: {position_str}
依据: {signal.reason}

提示: 此为参考建议，请结合自身情况决策。
"""

    def _format_html_content(self, signal: Signal) -> str:
        """格式化HTML内容"""
        date_str = signal.date.strftime("%Y-%m-%d")
        position_str = f"{signal.position_level}%" if signal.position_level >= 0 else "保持当前"

        return f"""
<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif;">
    <h2>📊 市场指标 ({date_str})</h2>
    <hr>
    <p>• <strong>恐慌贪婪指数:</strong> {signal.fear_greed_index}</p>
    <p>• <strong>VIX指数:</strong> {signal.vix:.2f}</p>

    <h2>💡 操作建议</h2>
    <hr>
    <p>• <strong>操作:</strong> {signal.action}</p>
    <p>• <strong>建议仓位:</strong> {position_str}</p>
    <p>• <strong>依据:</strong> {signal.reason}</p>

    <hr>
    <p style="color: #666; font-size: 12px;">⚠️ 提示: 此为参考建议，请结合自身情况决策。</p>
</body>
</html>
"""

    def _send_email(self, msg: MIMEMultipart) -> bool:
        """发送邮件"""
        try:
            with smtplib.SMTP(self.config["host"], self.config["port"]) as server:
                server.starttls()
                server.login(self.sender, self.password)
                server.sendmail(self.sender, self.recipient, msg.as_string())
            return True
        except Exception as e:
            print(f"发送邮件失败: {e}")
            return False

    def send_error(self, error_message: str) -> bool:
        """发送错误告警邮件"""
        msg = MIMEMultipart()
        msg["From"] = self.sender
        msg["To"] = self.recipient
        msg["Subject"] = "【告警】市场监控系统异常"

        text = f"""市场监控系统异常

时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
错误信息: {error_message}

请及时检查系统状态。
"""
        msg.attach(MIMEText(text, "plain", "utf-8"))
        return self._send_email(msg)
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_notifier.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add notifier.py tests/test_notifier.py
git commit -m "feat: add email notifier"
```

---

## Task 8: Data Storage

**Files:**
- Create: `storage.py`
- Create: `tests/test_storage.py`

**Step 1: Write the failing test**

```python
# tests/test_storage.py
import os
import tempfile
from datetime import datetime
from storage import DataStorage
from config import StorageMode
from models import MarketData, Signal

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
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_storage.py -v`
Expected: FAIL with "No module named 'storage'"

**Step 3: Write minimal implementation**

```python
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
```

**Step 4: Run test to verify it passes**

Run: `python -m pytest tests/test_storage.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add storage.py tests/test_storage.py
git commit -m "feat: add data storage with SQLite support"
```

---

## Task 9: Main Program

**Files:**
- Create: `main.py`

**Step 1: Write minimal implementation**

```python
# main.py
from config import Config
from data_fetcher import DataFetcher
from analyzer import StrategyAnalyzer
from notifier import EmailNotifier
from storage import DataStorage

def should_notify(signal, storage: DataStorage) -> bool:
    """判断是否需要发送通知"""
    if storage.mode.value == "memory":
        return True

    latest = storage.get_latest_signal()
    if latest is None:
        return True

    # 仓位变化超过10%时发送
    if abs(signal.position_level - latest.position_level) >= 10:
        return True

    # 操作不同时发送
    if signal.action != latest.action:
        return True

    return False

def main():
    """主程序入口"""
    print("开始执行市场监控...")

    # 1. 加载配置
    config = Config.from_env()

    # 2. 初始化各模块
    fetcher = DataFetcher()
    analyzer = StrategyAnalyzer()
    storage = DataStorage(config.storage_mode, config.db_path)
    notifier = EmailNotifier(
        config.email_provider,
        config.email_sender,
        config.email_password,
        config.email_recipient
    )

    try:
        # 3. 获取市场数据
        print("获取市场数据...")
        market_data = fetcher.fetch_all()
        print(f"恐慌贪婪指数: {market_data.fear_greed_index}")
        print(f"VIX指数: {market_data.vix:.2f}")

        # 4. 保存数据（如果启用数据库）
        storage.save_market_data(market_data)

        # 5. 分析并生成信号
        print("分析市场信号...")
        signal = analyzer.analyze(market_data.fear_greed_index, market_data.vix)
        print(f"操作建议: {signal.action}")
        print(f"建议仓位: {signal.position_level}%")

        # 6. 检查是否需要发送通知
        if should_notify(signal, storage):
            print("发送通知邮件...")
            success = notifier.send_signal(signal)
            if success:
                signal.sent = True
                storage.save_signal(signal)
                print("通知发送成功!")
            else:
                print("通知发送失败!")
        else:
            print("信号未变化，不发送通知")

        print("监控完成!")

    except Exception as e:
        print(f"执行出错: {e}")
        # 发送错误通知
        notifier.send_error(str(e))
        raise

if __name__ == "__main__":
    main()
```

**Step 2: Create placeholder .env for testing**

```bash
cp .env.example .env
```

**Step 3: Run main program to verify structure**

Run: `python main.py`
Expected: Should run without import errors (may fail on network/email, but structure should work)

**Step 4: Commit**

```bash
git add main.py
git commit -m "feat: add main program"
```

---

## Task 10: GitHub Actions Workflow

**Files:**
- Create: `.github/workflows/monitor.yml`

**Step 1: Write the workflow file**

```yaml
# .github/workflows/monitor.yml
name: Market Monitor

on:
  schedule:
    # 每天UTC时间1:10执行（北京时间9:10）
    - cron: '10 1 * * *'
  workflow_dispatch:  # 支持手动触发

jobs:
  monitor:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: 'pip'

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run monitor
        env:
          STORAGE_MODE: ${{ secrets.STORAGE_MODE }}
          EMAIL_PROVIDER: ${{ secrets.EMAIL_PROVIDER }}
          EMAIL_SENDER: ${{ secrets.EMAIL_SENDER }}
          EMAIL_PASSWORD: ${{ secrets.EMAIL_PASSWORD }}
          EMAIL_RECIPIENT: ${{ secrets.EMAIL_RECIPIENT }}
        run: |
          python main.py
```

**Step 2: Create README with setup instructions**

```markdown
# CNN恐慌贪婪指数监控系统

自动监控CNN恐慌贪婪指数和VIX恐慌指数，基于逆向投资策略生成仓位建议，并通过邮件发送通知。

## 快速开始

### 1. 配置环境变量

复制配置模板：
```bash
cp .env.example .env
```

编辑 `.env` 文件，填入邮箱配置：
```bash
STORAGE_MODE=memory
EMAIL_PROVIDER=qq
EMAIL_SENDER=your_qq@qq.com
EMAIL_PASSWORD=xxxxxxxxxxxx  # QQ邮箱授权码
EMAIL_RECIPIENT=your_qq@qq.com
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 运行

```bash
python main.py
```

## GitHub Actions 部署

1. Fork 本仓库
2. 在仓库 Settings → Secrets and variables → Actions 中添加：
   - `STORAGE_MODE`: memory
   - `EMAIL_PROVIDER`: qq
   - `EMAIL_SENDER`: 发件邮箱
   - `EMAIL_PASSWORD`: 授权码
   - `EMAIL_RECIPIENT`: 收件邮箱
3. 每天北京时间9:10自动执行

## 策略说明

基于逆向投资原则，在市场恐慌时加仓，贪婪时减仓。

| Fear & Greed | VIX | 仓位 |
|--------------|-----|------|
| ≤ 25 | ≥ 25 | 100% |
| ≤ 25 | < 25 | 90% |
| 25-30 | ≥ 20 | 70% |
| ... | ... | ... |
```

**Step 3: Commit**

```bash
mkdir -p .github/workflows
git add .github/workflows/monitor.yml
git add README.md
git commit -m "feat: add GitHub Actions workflow and README"
```

---

## Task 11: Final Testing and Verification

**Step 1: Run all tests**

Run: `python -m pytest tests/ -v`
Expected: All tests pass

**Step 2: Run main program with test config**

Run: `python main.py`
Expected: Program runs, fetches data, generates signal (may fail on email if not configured)

**Step 3: Final commit**

```bash
git add -A
git commit -m "chore: final verification"
```

---

## Summary

| Task | Description | Files |
|------|-------------|-------|
| 1 | Project Setup | requirements.txt, .env.example, .gitignore |
| 2 | Data Models | models.py |
| 3 | Configuration | config.py |
| 4 | Data Fetcher - FG Index | data_fetcher.py |
| 5 | Data Fetcher - VIX | data_fetcher.py |
| 6 | Strategy Analyzer | analyzer.py |
| 7 | Email Notifier | notifier.py |
| 8 | Data Storage | storage.py |
| 9 | Main Program | main.py |
| 10 | GitHub Actions | .github/workflows/monitor.yml |
| 11 | Final Testing | All tests |
