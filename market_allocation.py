"""Stateless CNN/VIX model allocation. No portfolio access or trade execution."""

from datetime import datetime

from analyzer import StrategyAnalyzer
from models import Signal


def recommend(fg: int, vix: float) -> Signal:
    analyzer = StrategyAnalyzer()
    legacy = analyzer.analyze(fg, vix)
    # The legacy neutral band means hold and has no stateless target.
    # Set a fixed 50% input there so every email contains a complete target.
    strength = 50 if legacy.position_level < 0 else legacy.position_level
    leveraged = strength / 10
    qqq, spy = 42.0, 28.0
    tqqq = round(leveraged * 0.6, 2)
    spxl = round(leveraged * 0.4, 2)
    cash = round(100 - qqq - spy - tqqq - spxl, 2)
    exposure = qqq + spy + 3 * (tqqq + spxl)
    band = "中性持有区采用固定输入50%" if legacy.position_level < 0 else f"原规则目标 {strength}%"
    reason = (
        f"QQQ {qqq:g}%\nTQQQ {tqqq:g}%\nSPY {spy:g}%\nSPXL {spxl:g}%\n"
        f"现金或短期美债 {cash:g}%\n"
        f"单日名义股票敞口 {exposure:g}%\n"
        f"{band}，三倍ETF目标合计为原规则目标的10%；"
        "普通ETF固定70%，两类均按纳指60%、标普40%分配。\n"
        "目标比例合计100%，仅供人工复核。请核对数据时间及风险，"
        "下一交易日考虑调仓，成交价格可能与回测不同。"
    )
    return Signal(
        datetime.now(),
        fg,
        vix,
        "模型参考配置",
        round(exposure),
        reason,
        False,
        f"allocation|{qqq}|{tqqq}|{spy}|{spxl}|{cash}",
    )
