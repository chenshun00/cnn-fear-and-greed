# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

CNN恐慌贪婪指数监控系统 - 自动获取市场情绪指标，默认按情绪分区提醒，可选合并账户风险复核，通过邮件发送通知。

## 常用命令

```bash
# 安装依赖
pip install -r requirements.txt

# 离线预览，不发信
python main.py --dry-run --fg 20 --vix 35

# 运行所有测试
python -m pytest tests/ -v

# 运行单个测试文件
python -m pytest tests/test_analyzer.py -v
```

## 架构

模块化设计，数据流：`DataFetcher` → `StrategyAnalyzer` → `EmailNotifier`，可选 `DataStorage` 持久化。

| 模块 | 职责 |
|------|------|
| `config.py` | 配置管理，支持环境变量加载 |
| `models.py` | `MarketData` 和 `Signal` 数据类 |
| `data_fetcher.py` | 获取 CNN 恐慌贪婪指数 + VIX 指数（网页抓取） |
| `analyzer.py` | guarded 监控和 legacy 历史对照 |
| `portfolio.py` | 美元账户快照验证、合并及风险评估 |
| `backtest.py` | 离线滚动回测 |
| `notifier.py` | 邮件通知，支持 Gmail/QQ |
| `storage.py` | 数据存储，支持 SQLite/内存模式 |
| `main.py` | 主程序入口，协调各模块 |

## 配置

通过 `.env` 文件或环境变量配置：

- `STORAGE_MODE`: `memory` 或 `sqlite`
- `EMAIL_PROVIDER`: `qq` 或 `gmail`
- `EMAIL_SENDER` / `EMAIL_PASSWORD` / `EMAIL_RECIPIENT`

- `STRATEGY_MODE`、`PORTFOLIO_JSON`、`DB_PATH` 见 README。不要提交私人快照、数据库或邮箱授权码。

默认 `allocation` 提供模型参考比例，`guarded` 可选账户快照复核。旧版规则在 `StrategyAnalyzer.analyze` 中保留。定时任务在 UTC 22:15 调度，测试工作流无需邮件密钥。
