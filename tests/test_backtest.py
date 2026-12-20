from datetime import date
from types import SimpleNamespace

import pytest

from backtest import Day, load_days, main, rebalance, simulate


def market(tmp_path, lines):
    path = tmp_path / "sample.csv"
    path.write_text("date,fg,vix,qqq,tqqq,spxl,bil\n" + lines, encoding="utf-8")
    return path


def params():
    return SimpleNamespace(
        initial=10000, goal=15000, floor=7500, legacy_tqqq_pct=50, max_tqqq_pct=0, fee_bps=0
    )


def test_legacy_cannot_profit_from_pre_signal_jump(tmp_path):
    days = load_days(
        market(
            tmp_path,
            """2020-01-31,90,14,100,100,100,100
2020-02-03,10,30,100,100,100,100
2020-02-04,52,19,100,200,200,100
2020-02-05,,,100,300,300,100
""",
        )
    )
    assert [r.legacy for r in days] == [0, 1, 1, 1]
    assert simulate(days, 1, days[2].day, "legacy", params())[0] == "neither"
    assert simulate(days, 1, days[3].day, "legacy", params())[0] == "goal"


def test_floor_hit_before_rebound():
    days = [
        Day(date(2025, month, day), (qqq, 1, 1, 1), 0.0)
        for month, day, qqq in [(1, 31, 1), (2, 3, 1), (2, 4, 0.6), (2, 5, 3)]
    ]
    result, dd = simulate(days, 1, days[-1].day, "guarded", params())
    assert result == "floor"
    assert dd == pytest.approx(0.30)


def test_monthly_reference_precedes_trade():
    # 10000 -> 8500，下一月首日收盘反弹回 10000。此时按 8500 确定比例。
    days = [
        Day(date(2025, month, day), (qqq, 1, 1, 1), 0.0)
        for month, day, qqq in [(1, 31, 1), (2, 3, 1), (2, 28, 0.8), (3, 3, 1), (3, 4, 2)]
    ]
    result, _ = simulate(days, 1, days[-1].day, "guarded", params())
    assert result == "neither"


def test_both_sides_are_charged():
    net = rebalance([100, 0], (0, 1), 0.001)
    assert net == pytest.approx([0, 100 * 0.999 / 1.001])


def test_reject_unsorted_and_missing(tmp_path):
    line = "2020-01-31,20,20,100,100,100,100\n"
    with pytest.raises(ValueError):
        load_days(market(tmp_path, line + line))
    with pytest.raises(ValueError):
        load_days(market(tmp_path, line.replace("100", "nan")))


def test_roll_end_to_end(tmp_path, capsys):
    path = market(
        tmp_path,
        """2020-01-31,20,30,100,100,100,100
2020-02-03,20,30,100,100,100,100
2020-02-04,20,30,200,200,200,100
2021-02-03,20,30,200,200,200,100
""",
    )
    args = [
        str(path),
        "--start",
        "2020-02",
        "--end",
        "2020-02",
        "--initial",
        "10000",
        "--floor",
        "7500",
        "--goal",
        "15000",
    ]
    main(args + ["--years", "1"])
    assert "guarded,1,1,0,0" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        main(args + ["--years", "3"])
