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
