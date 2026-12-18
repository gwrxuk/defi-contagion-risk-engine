from .models import D
from .adapters.dex import quote


def hf(collateral, debt):
    return (
        sum(v * lt for v, lt in collateral) / sum(debt) if sum(debt) else D("Infinity")
    )


def uniform(gross, debt, discount):
    return gross * (1 - discount) - debt


def rates(L, y, r):
    return L * y - (L - 1) * r, L * y / (L - 1) if L > 1 else None


def hold(ps, s, days=30, switch=None, budget=100000, buffer=D("1.03")):
    first = None
    interest = D(0)
    g = sum(p.gross for p in ps)
    d = sum(p.debt for p in ps) * s.price
    for day in range(days + 1):
        if day:
            rate = switch[1] if switch and day > switch[0] else s.apr
            interest += rate / 365
        share = 1 + s.yield_rate * day / 365
        carry = g * (share - 1) - d * interest
        low = min(
            hf(
                [(p.gross * share * s.mark(D(day) / s.days), p.lt)],
                [p.debt * s.price * (1 + interest)],
            )
            for p in ps
        )
        if first is None and (-carry >= budget or low < buffer):
            first = day
    return dict(days=days, carry=carry, min_account_end=low, first_trigger_day=first)


def assess(ps, s, cash, naive=False):
    g = sum(p.gross for p in ps)
    d = sum(p.debt for p in ps)
    left = {}
    capacity = out = D(0)
    for p in ps:
        x, v, *_ = quote(p.gross, s.depth if naive else left.get(p.pool, s.depth), s)
        left[p.pool] = left.get(p.pool, s.depth) - x
        capacity += x
        out += v
    debt = d * s.price
    mark = s.mark(0)
    return dict(
        pool_depth=s.depth * len(left),
        gross=g,
        debt=debt,
        net=g - debt,
        equity=g - d + cash,
        fundamental=g + cash - debt,
        oracle_nav=g * mark + cash - debt,
        oracle=mark,
        exit_price=out / capacity if capacity else None,
        hf=min(hf([(p.gross * mark, p.lt)], [p.debt * s.price]) for p in ps),
        capacity=capacity,
        unquoted=g - capacity,
        executable_nav=out + cash - debt,
        loss=g - out + debt - d,
        shortfall=max(0, debt - out - cash),
    )
