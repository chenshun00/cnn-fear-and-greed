"""合并美元多头快照。只计算风险和月末情景，不接触券商或订单。"""

import json
from dataclasses import dataclass
from datetime import date
from math import isfinite


def number(value, field):
    if type(value) not in (int, float) or not isfinite(value) or value < 0:
        raise ValueError(f"{field} 必须为有限的非负数字")
    return float(value)


def unique_keys(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("账户快照中有重复字段")
        result[key] = value
    return result


@dataclass(frozen=True)
class Allocation:
    qqq: float
    tqqq: float
    bil: float

    @property
    def exposure(self):
        return self.qqq + 3 * self.tqqq


def allocation(nav, floor, max_tqqq_pct=0):
    """返回美元目标。风险乘数 3，最高名义敞口 100% 至 120%。"""
    nav = number(nav, "净值")
    floor = number(floor, "警戒线")
    cap = number(max_tqqq_pct, "TQQQ 比例上限")
    if not nav or not floor or cap > 10:
        raise ValueError("净值、警戒线须为正，TQQQ 比例上限须在 0 到 10 之间")
    exposure = min(nav * (1 + 2 * cap / 100), 3 * max(nav - floor, 0))
    triple = max(0, exposure - nav) / 2
    return Allocation(min(nav, exposure) - triple, triple, max(0, nav - exposure))


@dataclass(frozen=True)
class Portfolio:
    as_of: date
    nav: float
    floor: float
    goal: float
    exposure: float
    triple_value: float
    largest_stock: float
    max_tqqq_pct: float

    @classmethod
    def parse(cls, raw, today):
        data = json.loads(raw, object_pairs_hook=unique_keys)
        required = {"as_of", "floor", "goal", "accounts"}
        if (
            not isinstance(data, dict)
            or not required <= data.keys()
            or (data.keys() - required - {"max_tqqq_pct"})
        ):
            raise ValueError("快照字段不完整或不受支持，请对照示例")
        if not isinstance(data["as_of"], str) or len(data["as_of"]) != 10:
            raise ValueError("as_of 应为日期")
        as_of = date.fromisoformat(data["as_of"])
        if not 0 <= (today - as_of).days <= 4:
            raise ValueError("快照日期在未来或已超过 4 天，请更新账户市值")
        floor = number(data["floor"], "floor")
        goal = number(data["goal"], "goal")
        cap = number(data.get("max_tqqq_pct", 0), "max_tqqq_pct")
        if not 0 < floor < goal or cap > 10:
            raise ValueError("需要 0 < floor < goal，且 0 ≤ max_tqqq_pct ≤ 10")
        accounts = data["accounts"]
        if not accounts or not isinstance(accounts, dict):
            raise ValueError("请提供至少一个美元账户")
        nav = exposure = triple = 0.0
        stocks = {}
        for account in accounts.values():
            if not isinstance(account, dict) or set(account) != {"cash", "positions"}:
                raise ValueError("每个账户应包含 cash 和 positions")
            nav += number(account["cash"], "cash")
            if not isinstance(account["positions"], dict) or "" in account["positions"]:
                raise ValueError("positions 需按代码填写持仓市值")
            for symbol, amount in account["positions"].items():
                if symbol != symbol.upper().strip():
                    raise ValueError("持仓代码须为大写且无首尾空格")
                value = number(amount, "持仓市值")
                nav += value
                if symbol in ("BIL", "SGOV"):
                    continue
                if symbol in ("TQQQ", "SPXL"):
                    triple += value
                    exposure += 3 * value
                else:
                    exposure += value
                    if symbol not in ("QQQ", "SPY", "VOO", "VTI", "QQQM"):
                        stocks[symbol] = stocks.get(symbol, 0) + value
        if not nav or not isfinite(nav + exposure):
            raise ValueError("合计净值须为有限正数")
        return cls(as_of, nav, floor, goal, exposure, triple, max(stocks.values(), default=0), cap)

    def review(self):
        """状态、去重标识、参考敞口百分比、邮件明细。警戒线和目标优先。"""
        nav = self.nav
        lines = [
            f"账户快照 {self.as_of}，合计净值 ${nav:,.2f}",
            (
                f"当前单日名义股票敞口 {self.exposure / nav:.1%}，"
                f"三倍 ETF 市值占比 {self.triple_value / nav:.1%}"
            ),
            f"警戒线 ${self.floor:,.2f}，目标 ${self.goal:,.2f}",
        ]
        if self.largest_stock:
            lines.append(f"最大单股占合计净值 {self.largest_stock / nav:.1%}")
        if nav <= self.floor:
            return "已触及警戒线", "floor", -1, lines + ["暂停增加风险，人工复核持仓。"]
        if nav >= self.goal:
            return "已达目标", "goal", -1, lines + ["本次目标已达到，请重新评估风险预算。"]
        target = allocation(nav, self.floor, self.max_tqqq_pct)
        ratio = target.exposure / nav
        lines.extend(
            [
                f"距警戒线 ${nav - self.floor:,.2f}，距目标 ${self.goal - nav:,.2f}",
                f"若按此净值在月末复核，参考名义敞口 {ratio:.1%}",
                f"QQQ ${target.qqq:,.2f} · TQQQ ${target.tqqq:,.2f} · BIL ${target.bil:,.2f}",
            ]
        )
        flags = []
        if self.exposure > target.exposure + 0.01:
            flags.append("敞口偏高")
        if self.triple_value > target.tqqq + 0.01:
            flags.append("三倍 ETF 超出参考配置")
        if self.largest_stock > nav * 0.10:
            flags.append("单股占比超过 10%")
        state = "、".join(flags) or "月末配置参考"
        lines.append("以上为整个组合的替代配置，不能叠加到现仓。警戒线不能保证最大亏损。")
        return state, state, round(ratio * 100), lines
