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

    # 调试：输出配置信息
    print("========== 配置信息 ==========")
    print(f"STORAGE_MODE: {config.storage_mode.value}")
    print(f"EMAIL_PROVIDER: {config.email_provider.value}")
    print(f"EMAIL_SENDER: {config.email_sender}")
    print(f"EMAIL_PASSWORD: {'*' * len(config.email_password) if config.email_password else '(空)'}")
    print(f"EMAIL_RECIPIENT: {config.email_recipient}")
    print("==============================")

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
