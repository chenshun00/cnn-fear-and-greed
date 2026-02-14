# 恐慌贪婪指数监控系统设计文档

## 概述

构建一个自动监控系统，追踪CNN恐慌贪婪指数和VIX恐慌指数，基于逆向投资策略生成仓位建议，并通过邮件发送通知。

## 需求

### 功能需求

1. **数据监控**
   - CNN恐慌贪婪指数（0-100）
   - VIX恐慌指数

2. **监控频率**
   - 每天北京时间 9:10 执行一次

3. **通知方式**
   - 邮件通知（支持 Gmail / QQ邮箱，默认QQ）

4. **数据存储**
   - 可选 SQLite 数据库存储
   - 可选内存模式（不存储，适合GitHub Actions）

5. **执行方式**
   - 本地手动执行
   - 本地 cron 定时任务
   - GitHub Actions 自动执行

### 仓位策略

基于逆向投资原则：市场恐慌时加仓，市场贪婪时减仓。

| Fear & Greed | VIX条件 | 操作 | 仓位 |
|--------------|---------|------|------|
| ≤ 25 | ≥ 25 | 满仓 | 100% |
| ≤ 25 | < 25 | 重仓 | 90% |
| 25-30 | ≥ 20 | 加仓 | 70% |
| 25-30 | < 20 | 中仓 | 50% |
| 30-40 | ≥ 20 | 建仓 | 30% |
| 30-40 | < 20 | 轻仓 | 20% |
| 40-50 | ≥ 15 | 试探 | 10-20% |
| 40-50 | < 15 | 观察 | 0% |
| 50-55 | - | 持有 | 不变 |
| 55-65 | - | 减仓 | 50% |
| 65-75 | - | 轻仓 | 20% |
| > 75 | - | 清仓 | 0% |

## 架构设计

### 技术栈

- **语言**: Python 3.11
- **数据获取**: requests
- **邮件通知**: smtplib（内置）
- **数据存储**: SQLite（可选）
- **定时执行**: GitHub Actions / cron
- **配置管理**: python-dotenv

### 项目结构

```
cnn-fear-and-greed/
├── main.py              # 主程序入口
├── config.py            # 配置管理
├── models.py            # 数据模型
├── data_fetcher.py      # 数据获取
├── analyzer.py          # 策略分析
├── notifier.py          # 邮件通知（Gmail/QQ）
├── storage.py           # 数据存储（SQLite/内存）
├── requirements.txt     # 依赖
├── .env.example         # 配置模板
├── .gitignore           # Git忽略文件
├── data/                # 数据目录
│   └── monitor.db       # SQLite数据库（可选）
├── .github/
│   └── workflows/
│       └── monitor.yml  # GitHub Actions配置
└── docs/
    └── plans/           # 设计文档
```

## 模块设计

### 1. 配置模块 (config.py)

```python
class EmailProvider(Enum):
    GMAIL = "gmail"
    QQ = "qq"

class StorageMode(Enum):
    SQLITE = "sqlite"
    MEMORY = "memory"

@dataclass
class Config:
    storage_mode: StorageMode = StorageMode.MEMORY
    db_path: str = "data/monitor.db"
    email_provider: EmailProvider = EmailProvider.QQ
    email_sender: str = ""
    email_password: str = ""
    email_recipient: str = ""
    schedule_time: str = "09:10"
    timezone: str = "Asia/Shanghai"
```

### 2. 数据模型 (models.py)

```python
@dataclass
class MarketData:
    date: datetime
    fear_greed_index: int
    vix: float
    created_at: datetime

@dataclass
class Signal:
    date: datetime
    fear_greed_index: int
    vix: float
    action: str           # 建仓/加仓/持有/减仓/清仓
    position_level: int   # 0-100
    reason: str
    sent: bool
```

### 3. 数据获取 (data_fetcher.py)

```python
class DataFetcher:
    def get_fear_greed_index(self) -> int:
        # CNN API: https://production.dataviz.cnn.io/index/fearandgreed/graphdata

    def get_vix(self) -> float:
        # Yahoo Finance API

    def fetch_all(self) -> MarketData:
        # 返回完整市场数据
```

### 4. 策略分析 (analyzer.py)

```python
class StrategyAnalyzer:
    # 阈值常量
    FG_EXTREME_FEAR = 25
    FG_FEAR = 30
    FG_MODERATE = 40
    FG_NEUTRAL = 50
    FG_CAUTION = 55
    FG_GREED = 65
    FG_EXTREME_GREED = 75

    VIX_LOW = 15
    VIX_NORMAL = 20
    VIX_HIGH = 25
    VIX_EXTREME = 30

    def analyze(self, fg_index: int, vix: float) -> Signal:
        # 生成交易信号
```

### 5. 邮件通知 (notifier.py)

```python
class EmailNotifier:
    SMTP_CONFIGS = {
        EmailProvider.GMAIL: {"host": "smtp.gmail.com", "port": 587},
        EmailProvider.QQ: {"host": "smtp.qq.com", "port": 587},
    }

    def send_signal(self, signal: Signal) -> bool:
        # 发送交易信号邮件

    def send_error(self, error_message: str) -> bool:
        # 发送错误告警
```

### 6. 数据存储 (storage.py)

```python
class DataStorage:
    def __init__(self, mode: StorageMode, db_path: str = None):
        # 支持 SQLite 和内存模式

    def save_market_data(self, data: MarketData):
        # 保存市场数据

    def save_signal(self, signal: Signal):
        # 保存交易信号

    def get_latest_data(self, days: int = 30) -> list[MarketData]:
        # 获取历史数据
```

### 7. 主程序 (main.py)

```python
def main():
    # 1. 加载配置
    # 2. 初始化模块
    # 3. 获取市场数据
    # 4. 保存数据（可选）
    # 5. 分析生成信号
    # 6. 发送通知
```

## GitHub Actions 配置

```yaml
name: Market Monitor

on:
  schedule:
    - cron: '10 1 * * *'  # UTC 1:10 = 北京时间 9:10
  workflow_dispatch:

jobs:
  monitor:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: python main.py
        env:
          STORAGE_MODE: ${{ secrets.STORAGE_MODE }}
          EMAIL_PROVIDER: ${{ secrets.EMAIL_PROVIDER }}
          EMAIL_SENDER: ${{ secrets.EMAIL_SENDER }}
          EMAIL_PASSWORD: ${{ secrets.EMAIL_PASSWORD }}
          EMAIL_RECIPIENT: ${{ secrets.EMAIL_RECIPIENT }}
```

## 配置说明

### 环境变量 (.env)

```bash
# 存储配置: sqlite 或 memory
STORAGE_MODE=memory

# 邮件配置: gmail 或 qq
EMAIL_PROVIDER=qq
EMAIL_SENDER=your_qq@qq.com
EMAIL_PASSWORD=xxxxxxxxxxxx    # QQ邮箱授权码
EMAIL_RECIPIENT=your_qq@qq.com
```

### GitHub Secrets

在仓库 Settings → Secrets and variables → Actions 中配置：

- `STORAGE_MODE`: memory
- `EMAIL_PROVIDER`: qq
- `EMAIL_SENDER`: 发件邮箱
- `EMAIL_PASSWORD`: 授权码/应用密码
- `EMAIL_RECIPIENT`: 收件邮箱

## 依赖

```
requests>=2.31.0
python-dotenv>=1.0.0
schedule>=1.2.0
```

## 参考资料

- [CNN Fear & Greed Index](https://www.cnn.com/markets/fear-and-greed)
- [Investopedia - Fear and Greed Index](https://www.investopedia.com/terms/f/fear-and-greed-index.asp)
- [AAII VIX Trading Strategies](https://www.aaii.com/investor-update/article/61391-vix-trading-strategies-in-case-stocks-become-more-volatile)
