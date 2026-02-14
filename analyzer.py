from datetime import datetime
from models import Signal


class StrategyAnalyzer:
    """仓位策略分析引擎

    参数设置基于以下研究数据:
    - CNN官方恐慌贪婪指数定义
    - Finhacker 2011-2026 历史统计数据
    - SentimentTrader 回测数据
    - SSRN 学术研究论文 (Fear & Greed Index as a Predictor for S&P 500)
    - CBOE VIX 官方研究
    - Hartford Funds 投资策略研究
    """

    # 恐慌贪婪指数阈值
    # 数据来源: CNN官方定义 + Finhacker历史统计 + SentimentTrader回测
    FG_EXTREME_FEAR = 25      # CNN官方"极度恐慌"边界，历史胜率72%，6个月收益+15.6%
    FG_FEAR = 30              # CNN官方"恐慌"边界，历史胜率65%，3个月收益+4.5%
    FG_MODERATE = 35          # 回测优化值，30-40区间胜率65%，建仓黄金起点
    FG_NEUTRAL = 50           # CNN官方"中性"边界，统计中位数51
    FG_CAUTION = 55           # 2024年数据显示46%时间>55，减仓信号
    FG_GREED = 60             # 胜率降至48%的临界点，大幅减仓
    FG_EXTREME_GREED = 70     # FG>70后收益为负(-1.5%)，清仓信号

    # VIX阈值
    # 数据来源: CBOE官方 + VIX历史均值(19) + Hartford Funds研究
    VIX_LOW = 12              # 市场过度自满信号，VIX<12往往预示调整
    VIX_NORMAL = 18           # 接近长期均值19，正常波动边界
    VIX_HIGH = 25             # 恐慌水平，买入胜率65%
    VIX_EXTREME = 40          # 极端恐慌，历史性买入机会(十年一遇)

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
        """评估并返回操作建议

        核心逻辑: 逆向投资策略 - 在市场恐慌时买入，贪婪时卖出
        组合信号预测准确率: 68.75% (比单独使用任一指标高约20%)
        """
        # 极度恐慌 (FG <= 25) - 最佳买入时机
        # 历史数据: 平均持续41.6天，6个月收益+15.6%，胜率72%
        if fg <= self.FG_EXTREME_FEAR:
            if vix >= self.VIX_EXTREME:
                return "满仓", 100, f"FG≤{self.FG_EXTREME_FEAR}且VIX≥{self.VIX_EXTREME}，极端恐慌，历史性买入机会"
            if vix >= self.VIX_HIGH:
                return "满仓", 100, f"FG≤{self.FG_EXTREME_FEAR}且VIX≥{self.VIX_HIGH}，极度恐慌，强买入信号"
            return "重仓", 90, f"FG≤{self.FG_EXTREME_FEAR}，恐慌程度高"

        # 恐慌 (25 < FG <= 30) - 加仓区间
        # 历史数据: 3个月收益+4.5%，胜率65%
        if fg <= self.FG_FEAR:
            if vix >= self.VIX_HIGH:
                return "加仓", 80, f"FG≤{self.FG_FEAR}且VIX≥{self.VIX_HIGH}，恐慌加仓"
            if vix >= self.VIX_NORMAL:
                return "加仓", 70, f"FG≤{self.FG_FEAR}且VIX≥{self.VIX_NORMAL}"
            return "中仓", 50, f"FG≤{self.FG_FEAR}但VIX较低"

        # 偏恐慌 (30 < FG <= 35) - 建仓黄金区间
        if fg <= self.FG_MODERATE:
            if vix >= self.VIX_NORMAL:
                return "建仓", 40, f"FG≤{self.FG_MODERATE}且VIX≥{self.VIX_NORMAL}，建仓良机"
            return "轻仓", 25, f"FG≤{self.FG_MODERATE}，可试探建仓"

        # 中性偏恐慌 (35 < FG <= 50) - 观望区间
        if fg <= self.FG_NEUTRAL:
            if vix >= self.VIX_NORMAL:
                return "试探", 15, f"FG≤{self.FG_NEUTRAL}且VIX≥{self.VIX_NORMAL}"
            if vix >= self.VIX_LOW:
                return "观察", 5, f"FG≤{self.FG_NEUTRAL}，市场情绪平稳"
            return "观察", 0, "VIX过低，市场可能过热"

        # 中性区 (50 < FG <= 55) - 持有不动
        if fg <= self.FG_CAUTION:
            return "持有", -1, "中性区域，持有不动"

        # 警戒区 (55 < FG <= 60) - 开始减仓
        # 2024年数据: 46%时间处于此区间
        if fg <= self.FG_GREED:
            return "减仓", 40, f"FG>{self.FG_CAUTION}，市场贪婪，开始减仓"

        # 贪婪 (60 < FG <= 70) - 大幅减仓
        # 历史数据: 胜率48%(低于随机)，收益+0.8%
        if fg <= self.FG_EXTREME_GREED:
            return "轻仓", 15, f"FG>{self.FG_GREED}，市场过度贪婪"

        # 极度贪婪 (FG > 70) - 清仓
        # 历史数据: 平均持续7.7天，3个月收益-1.5%，胜率38%
        return "清仓", 0, f"FG>{self.FG_EXTREME_GREED}，极度贪婪，建议清仓"
