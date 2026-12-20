import json
from datetime import date

import pytest

from analyzer import StrategyAnalyzer
from portfolio import Portfolio, allocation

TODAY = date(2026, 5, 4)


def snapshot(**overrides):
    state = {
        "as_of": "2026-05-01",
        "floor": 7500,
        "goal": 16000,
        "accounts": {
            "a": {"cash": 1000, "positions": {"QQQ": 2000, "TQQQ": 1500, "ABC": 600}},
            "b": {"cash": 300, "positions": {"ABC": 600, "BIL": 2000, "SPXL": 2000}},
        },
    }
    return json.dumps({**state, **overrides})


def test_accounts_aggregated_once():
    p = Portfolio.parse(snapshot(), TODAY)
    assert (p.nav, p.exposure, p.triple_value, p.largest_stock) == (10000, 13700, 3500, 1200)
    state, _, level, lines = p.review()
    assert level == 75
    assert "单股" in state and "敞口偏高" in state and "三倍 ETF" in state
    assert "QQQ $7,500.00" in "\n".join(lines)


@pytest.mark.parametrize(
    "nav,expected",
    [
        (7000, (0, 0, 7000)),
        (7500, (0, 0, 7500)),
        (10000, (7500, 0, 2500)),
        (11250, (11250, 0, 0)),
        (12000, (11250, 750, 0)),
        (12500, (11250, 1250, 0)),
        (14000, (12600, 1400, 0)),
    ],
)
def test_allocation_breakpoints(nav, expected):
    a = allocation(nav, 7500, 10)
    assert (a.qqq, a.tqqq, a.bil) == pytest.approx(expected)
    assert allocation(nav, 7500).tqqq == 0


@pytest.mark.parametrize("cap", [0, 2, 7.5, 10])
def test_allocation_invariants(cap):
    for nav in range(500, 20000, 37):
        a = allocation(nav, 7500, cap)
        assert min(a.qqq, a.tqqq, a.bil) >= 0
        assert a.tqqq <= nav * cap / 100 + 1e-8
        assert a.qqq + a.tqqq + a.bil == pytest.approx(nav)
        assert a.exposure <= min(max(0, 3 * (nav - 7500)), nav * (1 + cap / 50)) + 1e-8


@pytest.mark.parametrize(
    "changes",
    [
        {"as_of": "2026-04-29"},
        {"as_of": "2026-05-05"},
        {"as_of": None},
        {"max_tqqq_pct": 11},
        {"max_tqqq_pct": -0.1},
        {"floor": 0},
        {"goal": 7500},
        {"floor": float("nan")},
        {"goal": float("inf")},
        {"accounts": {}},
        {"accounts": {"a": {"cash": -1, "positions": {}}}},
        {"accounts": {"a": {"cash": 100}}},
        {"accounts": {"a": {"cash": 0, "positions": {"SPXL": -20}}}},
        {"accounts": {"a": {"cash": True, "positions": {}}}},
        {"unexpected": "x"},
    ],
)
def test_reject_unsafe_snapshots(changes):
    with pytest.raises(ValueError):
        Portfolio.parse(snapshot(**changes), TODAY)


def test_duplicate_keys_not_silently_dropped():
    with pytest.raises(ValueError, match="重复"):
        Portfolio.parse('{"a": 1, "a": 2}', TODAY)


@pytest.mark.parametrize("settings,word", [({"floor": 10000}, "警戒线"), ({"goal": 10000}, "目标")])
def test_bounds_have_priority_over_extreme_fear(settings, word):
    p = Portfolio.parse(snapshot(**settings), TODAY)
    signal = StrategyAnalyzer().monitor(10, 45, p)
    assert word in signal.action and signal.position_level == -1
    assert "QQQ $" not in signal.reason and "满仓" not in signal.action


def test_sentiment_never_overrides_account_budget():
    p = Portfolio.parse(snapshot(), TODAY)
    a = StrategyAnalyzer()
    for fg in (0, 25, 26, 30, 31, 35, 36, 50, 51, 55, 56, 60, 61, 70, 71, 100):
        for vix in (11.99, 12, 17.99, 18, 24.99, 25, 39.99, 40):
            s = a.monitor(fg, vix, p)
            assert s.position_level == 75
            assert "满仓" not in s.action and "减仓" not in s.action
            assert a.monitor(fg, vix).position_level == -1
