from dataclasses import dataclass, replace
from decimal import Decimal as D


@dataclass(frozen=True)
class Position:
    name: str
    gross: D
    debt: D
    lt: D = D(".90")
    pool: str = "Joint"
    feed: str = "Feed1"
    asset: str = "sUSDe"
    borrowing: str = "USDC"
    backing: str = "Ethena hedge book"


@dataclass(frozen=True)
class Observation:
    chain: int
    block: int
    timestamp: str
    address: str
    url: str
    units: str
    value: object


@dataclass(frozen=True)
class Shock:
    depth: D = D(6000000)
    refill: D = D(0)
    discount: D = D(0)
    oracle: D = D(0)
    lag: int = 0
    debt_move: D = D(0)
    apr: D = D(".06")
    yield_rate: D = D(".05")
    fee: D = D(".001")
    penalty: D = D(".05")
    delay: int = 7
    steps: int = 10
    lot: D = D(500000)
    days: D = D(1)

    def mark(self, t):
        return 1 - self.oracle if t >= self.lag else D(1)

    @property
    def price(self):
        return 1 + self.debt_move


def read(snapshot):
    if snapshot["mode"] != "fixture":
        raise ValueError("Live configuration alone has no executable portfolio")
    return tuple(
        Position(p["name"], D(p["gross"]), D(p["debt"]), D(p["lt"]))
        for p in snapshot["positions"]
    ), D(snapshot["cash"])


def scenarios():
    n = Shock()
    m = replace(n, depth=D(3000000), refill=D(250000), discount=D(".05"))
    s = replace(
        m, depth=D(2000000), refill=D(100000), discount=D(".1"), oracle=D(".1"), lag=2
    )
    return {
        "Normal": n,
        "Stale5": replace(n, discount=D(".05")),
        "Stale10": replace(n, discount=D(".1")),
        "Moderate": m,
        "Severe": s,
        "Catchup": replace(s, lag=0),
        "Negative": replace(n, apr=D(".35"), yield_rate=D(".01")),
        "Extreme": replace(
            s,
            depth=D(1000000),
            refill=D(0),
            discount=D(".2"),
            oracle=D(".18"),
            lag=1,
            apr=D(".5"),
            yield_rate=D(0),
            debt_move=D(".02"),
        ),
    }
