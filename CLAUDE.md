# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

CNN恐慌贪婪指数监控系统 - 自动获取市场情绪指标，基于逆向投资策略生成仓位建议，通过邮件发送通知。

## 常用命令

```bash
# 安装依赖
pip install -r requirements.txt

# 运行监控
python main.py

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
| `analyzer.py` | 策略分析，基于 FG 和 VIX 生成仓位建议 |
| `notifier.py` | 邮件通知，支持 Gmail/QQ |
| `storage.py` | 数据存储，支持 SQLite/内存模式 |
| `main.py` | 主程序入口，协调各模块 |

## 配置

通过 `.env` 文件或环境变量配置：

- `STORAGE_MODE`: `memory` 或 `sqlite`
- `EMAIL_PROVIDER`: `qq` 或 `gmail`
- `EMAIL_SENDER` / `EMAIL_PASSWORD` / `EMAIL_RECIPIENT`

## 策略规则

逆向投资策略：市场恐慌时加仓，贪婪时减仓。关键阈值在 `analyzer.py` 中定义：
- FG ≤ 25: 满仓/重仓
- FG 25-30: 加仓
- FG 50-55: 持有
- FG > 55: 减仓/清仓
VIX 作为辅助确认指标。

## GitHub Actions

每天北京时间 9:10 自动执行，配置在 `.github/workflows/monitor.yml`。需要在仓库 Secrets 中设置环境变量。
