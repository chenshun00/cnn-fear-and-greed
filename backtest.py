"""给定日频总回报序列，比较先达目标或先触及风险线的次数。无网络、无邮件。"""

import argparse
import csv
from dataclasses import dataclass
from datetime import date
from math import isfinite
from pathlib import Path

from analyzer import StrategyAnalyzer
from portfolio import allocation


@dataclass(frozen=True)
class Day:
    day: date
    prices: tuple[float, ...]
    legacy: float | None


def load_days(path):
    rows = []
    analyzer = StrategyAnalyzer()
    with Path(path).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        assets = ("qqq", "tqqq", "spxl", "bil")
        if not {"date", "fg", "vix", *assets} <= set(reader.fieldnames or ()):
            raise ValueError("需要 date,fg,vix,qqq,tqqq,spxl,bil")
        for item in reader:
            d = date.fromisoformat(item["date"])
            if rows and d <= rows[-1].day:
                raise ValueError("交易日需严格递增")
            prices = tuple(float(item[a]) for a in assets)
            if not all(isfinite(x) and x > 0 for x in prices):
                raise ValueError(f"{d} 含无效总回报序列")
            previous = rows[-1].legacy if rows else None
            if item["fg"] and item["vix"]:
                fg = float(item["fg"])
                if not 0 <= fg <= 100:
                    raise ValueError(f"{d} CNN 越界")
                level = analyzer.analyze(int(fg), float(item["vix"])).position_level
                if level >= 0:
                    previous = level / 100
            rows.append(Day(d, prices, previous))
    return rows


def rebalance(holdings, weights, fee):
    """按扣除双向交易成本后的净值配置，初始资金为现金。"""
    gross = net = sum(holdings)
    for _ in range(8):
        traded = sum(abs(net * w - old) for old, w in zip(holdings, weights))
        net = gross - fee * traded
    return [net * w for w in weights]


def simulate(rows, start, until, mode, args):
    positions = [0.0, 0.0, 0.0, 0.0]
    peak = nav = args.initial
    max_dd = 0.0
    for i in range(start, len(rows)):
        record, prev = rows[i], rows[i - 1]
        if record.day > until:
            break
        # 先按前一交易日的净值定比例，再用当日收盘价换仓。
        weights = None
        if mode == "legacy" and (i == start or prev.legacy != rows[i - 2].legacy):
            if prev.legacy is None:
                raise ValueError("旧策略缺少初始信号，请增加预热数据")
            stock = prev.legacy
            tqqq = stock * args.legacy_tqqq_pct / 100
            weights = (0, tqqq, stock - tqqq, 1 - stock)
        elif mode == "guarded" and record.day.month != prev.day.month:
            a = allocation(nav, args.floor, args.max_tqqq_pct)
            weights = (a.qqq / nav, a.tqqq / nav, 0, a.bil / nav)
        elif mode == "qqq" and i == start:
            weights = (1, 0, 0, 0)

        positions = [
            amt * close / last for amt, close, last in zip(positions, record.prices, prev.prices)
        ]
        if i == start:
            # 初始买入前持有零息现金，不收现金卖出费。
            positions = [args.initial * w / (1 + args.fee_bps / 10000) for w in weights]
        elif weights is not None:
            positions = rebalance(positions, weights, args.fee_bps / 10000)
        nav = sum(positions)
        peak = max(peak, nav)
        max_dd = max(max_dd, 1 - nav / peak)
        if nav >= args.goal:
            return "goal", max_dd
        if nav <= args.floor:
            return "floor", max_dd
    return "neither", max_dd


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--start", required=True, help="首个起点月份 YYYY-MM")
    p.add_argument("--end", required=True, help="最后起点月份 YYYY-MM")
    p.add_argument("--years", type=int, default=3)
    for flag in ("initial", "floor", "goal"):
        p.add_argument("--" + flag, required=True, type=float)
    p.add_argument("--max-tqqq-pct", type=float, default=0)
    p.add_argument("--legacy-tqqq-pct", type=float, default=50)
    p.add_argument("--fee-bps", type=float, default=5)
    args = p.parse_args(argv)
    if not (
        0 < args.floor < args.initial < args.goal < float("inf")
        and 0 <= args.max_tqqq_pct <= 10
        and 0 <= args.legacy_tqqq_pct <= 100
        and 0 <= args.fee_bps <= 100
        and 1 <= args.years <= 50
    ):
        p.error("资金、敞口上限、费用或期限参数无效")
    rows = load_days(args.csv)
    start = date.fromisoformat(args.start + "-01")
    end = date.fromisoformat(args.end + "-01")
    if not rows or start > end or rows[0].day >= start:
        p.error("起点区间无效或缺少上月预热数据")
    windows = []
    for i, row in enumerate(rows[1:], 1):
        if start <= row.day.replace(day=1) <= end and row.day.month != rows[i - 1].day.month:
            until = row.day.replace(year=row.day.year + args.years)
            if until > rows[-1].day:
                p.error(f"{row.day} 起的观察窗口不完整")
            windows.append((i, until))
    if len(windows) != (end.year - start.year) * 12 + end.month - start.month + 1:
        p.error("输入缺少起点月份")
    print("策略,起点数,先达目标,先触风险线,均未达到,首次触线或到期前最差高点回撤")
    for mode in ("legacy", "qqq", "guarded"):
        outcomes, drawdowns = zip(*(simulate(rows, i, until, mode, args) for i, until in windows))
        print(
            mode,
            len(windows),
            outcomes.count("goal"),
            outcomes.count("floor"),
            outcomes.count("neither"),
            f"{max(drawdowns):.2%}",
            sep=",",
        )


if __name__ == "__main__":
    main()
