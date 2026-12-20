from datetime import datetime
from math import isfinite

from models import Signal


class StrategyAnalyzer:
    """旧版策略供对照。日常提醒使用 monitor，将市场情绪与账户风险分开。"""

    FG_EXTREME_FEAR = 25
    FG_FEAR = 30
    FG_MODERATE = 35
    FG_NEUTRAL = 50
    FG_CAUTION = 55
    FG_GREED = 60
    FG_EXTREME_GREED = 70

    VIX_LOW = 12
    VIX_NORMAL = 18
    VIX_HIGH = 25
    VIX_EXTREME = 40

    @staticmethod
    def validate(fg_index, vix):
        if type(fg_index) is not int or not 0 <= fg_index <= 100:
            raise ValueError("CNN 指数应为 0 到 100 的整数")
        if type(vix) not in (float, int) or not isfinite(vix) or vix <= 0:
            raise ValueError("VIX 应为有限正数")

    def monitor(self, fg_index, vix, portfolio=None):
        """情绪变化只触发提醒，不根据恐慌程度放大风险预算。"""
        self.validate(fg_index, vix)
        bands = (
            (self.FG_EXTREME_FEAR, "极度恐慌"),
            (self.FG_FEAR, "恐慌"),
            (self.FG_MODERATE, "偏恐慌"),
            (self.FG_NEUTRAL, "中性偏恐慌"),
            (self.FG_CAUTION, "中性"),
            (self.FG_GREED, "警戒"),
            (self.FG_EXTREME_GREED, "贪婪"),
            (100, "极度贪婪"),
        )
        mood = next(label for limit, label in bands if fg_index <= limit)
        levels = (
            (self.VIX_EXTREME, "极高"),
            (self.VIX_HIGH, "高"),
            (self.VIX_NORMAL, "常规"),
            (self.VIX_LOW, "低"),
            (0, "极低"),
        )
        volatility = next(label for minimum, label in levels if vix >= minimum)
        label = f"{mood} · VIX {volatility}"
        lines = ["情绪指标仅用于提醒，不触发买卖。"]
        if fg_index <= self.FG_EXTREME_FEAR and vix >= self.VIX_HIGH:
            lines.append("市场压力偏大，请复核风险敞口，避免仅凭恐慌读数加杠杆。")
        if portfolio is None:
            action, key, level = label, "market", -1
        else:
            status, key, level, details = portfolio.review()
            action = f"{status} · {label}"
            lines.extend(details)
        return Signal(
            datetime.now(), fg_index, vix, action, level, "\n".join(lines), False, f"{key}|{label}"
        )

    def analyze(self, fg_index: int, vix: float) -> Signal:
        """根据恐慌贪婪指数和VIX生成交易信号"""
        self.validate(fg_index, vix)
        action, position, reason = self._evaluate(fg_index, vix)

        return Signal(
            date=datetime.now(),
            fear_greed_index=fg_index,
            vix=vix,
            action=action,
            position_level=position,
            reason=reason,
            sent=False,
        )

    def _evaluate(self, fg: int, vix: float) -> tuple[str, int, str]:
        """旧版目标百分比，仅供复现。-1 表示不改变仓位。"""
        if fg <= self.FG_EXTREME_FEAR:
            if vix >= self.VIX_EXTREME:
                return (
                    "满仓",
                    100,
                    f"FG≤{self.FG_EXTREME_FEAR}且VIX≥{self.VIX_EXTREME}，极端恐慌，历史性买入机会",
                )
            if vix >= self.VIX_HIGH:
                return (
                    "满仓",
                    100,
                    f"FG≤{self.FG_EXTREME_FEAR}且VIX≥{self.VIX_HIGH}，极度恐慌，强买入信号",
                )
            return "重仓", 90, f"FG≤{self.FG_EXTREME_FEAR}，恐慌程度高"

        if fg <= self.FG_FEAR:
            if vix >= self.VIX_HIGH:
                return "加仓", 80, f"FG≤{self.FG_FEAR}且VIX≥{self.VIX_HIGH}，恐慌加仓"
            if vix >= self.VIX_NORMAL:
                return "加仓", 70, f"FG≤{self.FG_FEAR}且VIX≥{self.VIX_NORMAL}"
            return "中仓", 50, f"FG≤{self.FG_FEAR}但VIX较低"

        if fg <= self.FG_MODERATE:
            if vix >= self.VIX_NORMAL:
                return "建仓", 40, f"FG≤{self.FG_MODERATE}且VIX≥{self.VIX_NORMAL}，建仓良机"
            return "轻仓", 25, f"FG≤{self.FG_MODERATE}，可试探建仓"

        if fg <= self.FG_NEUTRAL:
            if vix >= self.VIX_NORMAL:
                return "试探", 15, f"FG≤{self.FG_NEUTRAL}且VIX≥{self.VIX_NORMAL}"
            if vix >= self.VIX_LOW:
                return "观察", 5, f"FG≤{self.FG_NEUTRAL}，市场情绪平稳"
            return "观察", 0, "VIX过低，市场可能过热"

        if fg <= self.FG_CAUTION:
            return "持有", -1, "中性区域，持有不动"

        if fg <= self.FG_GREED:
            return "减仓", 40, f"FG>{self.FG_CAUTION}，市场贪婪，开始减仓"

        if fg <= self.FG_EXTREME_GREED:
            return "轻仓", 15, f"FG>{self.FG_GREED}，市场过度贪婪"

        return "清仓", 0, f"FG>{self.FG_EXTREME_GREED}，极度贪婪，建议清仓"
