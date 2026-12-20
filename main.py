"""市场监控入口。试运行不连接邮件、写数据库或提交订单。"""

import argparse
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from analyzer import StrategyAnalyzer
from config import Config, StorageMode
from data_fetcher import DataFetcher
from market_allocation import recommend
from models import MarketData, Signal
from notifier import EmailNotifier
from portfolio import Portfolio
from storage import DataStorage


def should_notify(signal: Signal, storage: DataStorage) -> bool:
    if storage.mode == StorageMode.MEMORY:
        return True
    latest = storage.get_latest_signal(sent_only=True)
    if latest is None or signal.alert_key != latest.alert_key or signal.action != latest.action:
        return True
    if (signal.position_level < 0) != (latest.position_level < 0):
        return True
    return abs(signal.position_level - latest.position_level) >= 10


def build_signal(config: Config, data: MarketData, today):
    analyzer = StrategyAnalyzer()
    if config.strategy_mode == "allocation":
        return recommend(data.fear_greed_index, data.vix)
    if config.strategy_mode == "legacy":
        if config.portfolio_json:
            raise ValueError("legacy 模式无法使用账户快照，请切换为 guarded")
        return analyzer.analyze(data.fear_greed_index, data.vix)
    if config.strategy_mode != "guarded":
        raise ValueError("STRATEGY_MODE 只支持 allocation、guarded 或 legacy")
    portfolio = Portfolio.parse(config.portfolio_json, today) if config.portfolio_json else None
    return analyzer.monitor(data.fear_greed_index, data.vix, portfolio)


def main(argv=None):
    parser = argparse.ArgumentParser(description="CNN / VIX 监控与组合风险复核")
    parser.add_argument("--dry-run", action="store_true", help="只预览，不发邮件、不写数据库")
    parser.add_argument("--fg", type=int, help="离线预览的 CNN 整数读数")
    parser.add_argument("--vix", type=float, help="离线预览的 VIX 读数")
    parser.add_argument("--portfolio", type=Path, help="读取本地账户快照 JSON")
    parser.add_argument("--mode", choices=["allocation", "guarded", "legacy"])
    args = parser.parse_args(argv)
    if (args.fg is None) != (args.vix is None) or (args.fg is not None and not args.dry_run):
        parser.error("--fg 与 --vix 只能成对用于 --dry-run")
    config = Config.from_env()
    if args.mode:
        config.strategy_mode = args.mode
    notifier = EmailNotifier(
        config.email_provider, config.email_sender, config.email_password, config.email_recipient
    )
    if not args.dry_run and not all(
        (config.email_sender, config.email_recipient, config.email_password)
    ):
        parser.error("邮件配置不完整，可使用 --dry-run 本地预览")
    try:
        if args.portfolio:
            config.portfolio_json = args.portfolio.read_text(encoding="utf-8")
            if not config.portfolio_json.strip():
                raise ValueError("账户快照为空")
        now = datetime.now(ZoneInfo("America/New_York"))
        if args.fg is None:
            data = DataFetcher().fetch_all()
        else:
            data = MarketData(now, args.fg, args.vix, now)
        signal = build_signal(config, data, now.date())
        if args.dry_run:
            print(notifier._format_text_content(signal))
            return
        storage = DataStorage(config.storage_mode, config.db_path)
        storage.save_market_data(data)
        # 公开 Actions 日志不输出个人仓位、净值或邮件正文。
        print(f"CNN {data.fear_greed_index} · VIX {data.vix:.2f} · {config.strategy_mode}")
        if not should_notify(signal, storage):
            print("信号未变化，跳过通知")
            return
    except Exception as exc:
        if args.dry_run:
            raise
        message = f"本次监控未生成通知，请检查行情或配置（{type(exc).__name__}）。"
        notifier.send_error(message)
        # 不能把来自私有配置的原始异常内容写进公开日志。
        raise RuntimeError(message) from None
    if not notifier.send_signal(signal):
        raise RuntimeError("邮件未发送成功，未记录为已通知")
    signal.sent = True
    storage.save_signal(signal)
    print("通知发送成功")


if __name__ == "__main__":
    main()
