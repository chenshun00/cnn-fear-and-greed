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
    assert signal.position_level == 40


def test_neutral_zone():
    """中性区 = 持有"""
    analyzer = StrategyAnalyzer()
    signal = analyzer.analyze(fg_index=52, vix=18)
    assert signal.action == "持有"
