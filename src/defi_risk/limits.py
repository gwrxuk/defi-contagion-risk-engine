from dataclasses import dataclass
from .models import D, replace, scenarios
from .stress import assess, hold
from .unwind import run, redeem


@dataclass(frozen=True)
class Limits:
    capital: D = D(1000000)
    fraction: D = D(".1")
    floor: D = D("1.03")
    utilization: D = D(".85")
    gap: D = D(".04")
    reserve: D = D(400000)
    stale: int = 900


def alerts(a, cash, age, l=Limits()):
    checks = [
        ("loss", a["loss"], l.capital * l.fraction, "cut joint gross", False),
        ("HF", a["hf"], l.floor, "repay lowest HF first", True),
        (
            "utilization",
            a["gross"] / a["pool_depth"] if a["pool_depth"] else D("Infinity"),
            l.utilization,
            "reduce or secure alternative depth",
            False,
        ),
        (
            "gap",
            (
                abs(a["oracle"] - a["exit_price"])
                if a["exit_price"] is not None
                else D("Infinity")
            ),
            l.gap,
            "stop adding and re-quote",
            False,
        ),
        ("cash", cash, l.reserve, "top up outside reserves", True),
        ("age seconds", age, l.stale, "freeze sizing and refresh", False),
    ]
    return [
        dict(trigger=k, observed=x, threshold=y, action=z, age_seconds=age)
        for k, x, y, z, below in checks
        if x is None or (x < y if below else x > y)
    ]


def cap(ps, cash, shock, l=Limits()):
    g = sum(p.gross for p in ps)
    grid = []
    for amount in range(100000, int(l.capital * 5) + 1, 100000):
        mix = tuple(
            replace(p, gross=p.gross * amount / g, debt=p.debt * amount / g) for p in ps
        )
        reasons = set()
        worst = D("-Infinity")
        for s in (scenarios()["Normal"], shock):
            result = run(mix, s, cash)
            worst = max(worst, result["loss"])
            if worst > l.capital * l.fraction:
                reasons.add("loss")
            if result["min_hf"] < l.floor:
                reasons.add("HF")
            if cash < l.reserve:
                reasons.add("cash")
            if amount > s.depth * l.utilization:
                reasons.add("depth")
            if not result["exit_days"]:
                reasons.add("exit")
        grid.append(dict(gross=amount, worst=worst, fail=sorted(reasons)))
    size = max((r["gross"] for r in grid if not r["fail"]), default=0)
    return dict(
        cap=size,
        reduce=max(0, g - size),
        binding=next((r["fail"] for r in grid if r["gross"] > size), ["capital"]),
        grid=grid,
    )


def sensitivities(ps, cash, l=Limits()):
    m = scenarios()["Moderate"]
    rows = []
    for name, changes in [
        ("Base", {}),
        ("No refill", dict(refill=D(0))),
        ("Depth 80% cut", dict(depth=D(1200000))),
        ("Depeg 10%", dict(discount=D(".1"))),
        ("Oracle now", dict(oracle=D(".1"))),
        ("Lag 5", dict(oracle=D(".1"), lag=5)),
        ("APR 50%", dict(apr=D(".5"))),
        ("Penalty 12%", dict(oracle=D(".1"), penalty=D(".12"))),
        ("Cash 390k", {}),
        ("Delay 0", dict(delay=0)),
        ("Delay 14", dict(delay=14)),
    ]:
        s = replace(m, **changes)
        c = D(390000) if name == "Cash 390k" else cash
        r = run(ps, s, c)
        b = cap(ps, c, s, l)
        rows.append(
            dict(
                case=name,
                cap=b["cap"],
                binding=", ".join(b["binding"]),
                first=r["order"][:1] or "none",
                loss=r["loss"],
                penalty=r["penalty"],
                sold=r["exited"],
                redeemed=redeem(ps, s, c)["settled"],
                trigger_day=hold(ps, s, buffer=l.floor, budget=l.capital * l.fraction)[
                    "first_trigger_day"
                ],
            )
        )
    return rows
