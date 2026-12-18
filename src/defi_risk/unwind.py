from .models import D, replace
from .stress import hf
from .adapters.dex import quote

POLICIES = ("Risk", "Liquid", "Gross", "Search")


def run(ps, s, cash, policy="Search"):
    """Enumerate work-conserving orders. Debt balances in opening token units."""
    initial = sum(p.gross - p.debt for p in ps) + cash
    depth = {p.pool: s.depth for p in ps}
    leaves = 0
    best = None
    maximum = before = D(0)

    def visit(t, book, money, left, trace, low, carry, exited, pre, hit, eta):
        nonlocal leaves, best, maximum, before
        share = 1 + s.yield_rate * s.days * t / 365
        cost = s.price * (1 + s.apr * s.days * t / 365)
        mark = s.mark(t) * share
        if t:
            left = {k: min(s.depth, v + s.refill) for k, v in left.items()}
            carry += (
                sum(p.gross * s.yield_rate - p.debt * s.price * s.apr for p in book)
                * s.days
                / 365
            )

        def health(p):
            return hf([(p.gross * mark, p.lt)], [p.debt * cost])

        book = list(book)
        for i, p in enumerate(book):
            h = health(p)
            low = min(low, h)
            if h < 1 and p.gross:
                hit = True
                seized = min(p.gross, p.debt * cost * (1 + s.penalty) / mark)
                paid = min(p.debt * cost, seized * mark / (1 + s.penalty))
                book[i] = replace(
                    p,
                    gross=max(D(0), p.gross - seized),
                    debt=D(0) if seized < p.gross else max(D(0), p.debt - paid / cost),
                )
                trace = trace + [
                    dict(
                        t=t,
                        event="liquidation",
                        account=p.name,
                        seized=seized,
                        paid=paid,
                        penalty=paid * s.penalty,
                        hf=h,
                    )
                ]
        if t == s.steps or not any(p.gross or p.debt for p in book):
            leaves += 1
            maximum = max(maximum, exited)
            before = max(before, pre)
            debt = sum(p.debt for p in book) * cost
            residual = sum(p.gross for p in book)
            value = sum(
                quote(sum(p.gross for p in book if p.pool == k), v, s, share)[1]
                for k, v in left.items()
            )
            equity = money + value - debt
            sales = [a for a in trace if a["event"] == "sale"]
            order = "".join(a["account"] for a in sales)
            score = (equity, exited, -(eta or s.steps + 1))
            if best is None or score > best[0]:
                best = score, dict(
                    policy=policy,
                    equity=equity,
                    loss=initial - equity,
                    cash=money,
                    penalty=sum(a.get("penalty", 0) for a in trace),
                    carry=carry,
                    execution=sum(a["size"] * a["share"] - a["out"] for a in sales),
                    impact=sum(a["impact"] for a in sales),
                    fees=sum(a["fee"] for a in sales),
                    debt=debt,
                    residual=residual,
                    residual_quote=value,
                    exited=exited,
                    pre_liquidation=pre,
                    min_hf=low,
                    order=order,
                    exit_days=eta,
                    status=(
                        "complete"
                        if eta
                        else ("partial" if sales else "no feasible unwind")
                    ),
                    trace=trace,
                )
            return
        choices = []
        for i, p in enumerate(book):
            x = min(s.lot, p.gross, left[p.pool])
            if not x:
                continue
            repay = p.debt if x == p.gross else p.debt * x / p.gross
            pay = repay * cost
            q = replace(p, gross=p.gross - x, debt=p.debt - repay)
            if pay > money or health(q) < 1:
                continue
            _, out, impact, fee = quote(x, left[p.pool], s, share)
            marginal = quote(min(x, D(1)), left[p.pool], s, share)[1] / min(x, D(1))
            rank = {
                "Risk": health(p),
                "Liquid": -marginal,
                "Gross": -p.gross,
                "Search": 0,
            }[policy]
            event = dict(
                t=t,
                event="sale",
                account=p.name,
                hf=health(p),
                after_hf=health(q),
                cash_before=money,
                repay=pay,
                debt_before=p.debt * cost,
                debt_after=q.debt * cost,
                size=x,
                share=share,
                out=out,
                impact=impact,
                fee=fee,
                cash_after=money - pay + out,
                left=left[p.pool] - x,
                oracle=mark,
            )
            choices.append((rank, p.name, i, q, event))
        if not choices:
            visit(
                t + 1,
                book,
                money,
                left,
                trace + [dict(t=t, event="wait")],
                low,
                carry,
                exited,
                pre,
                hit,
                eta,
            )
        for _, _, i, q, a in sorted(choices):
            new = book.copy()
            new[i] = q
            done = not hit and not any(b.gross or b.debt for b in new)
            visit(
                t + 1,
                new,
                a["cash_after"],
                {**left, q.pool: a["left"]},
                trace + [a],
                low,
                carry,
                exited + a["size"],
                pre if hit else pre + a["size"],
                hit,
                (t + 1) * s.days if done else None,
            )
            if policy != "Search":
                break

    visit(0, ps, cash, depth, [], D("Infinity"), D(0), D(0), D(0), False, None)
    return dict(best[1], leaves=leaves, max_exit=maximum, max_before_liquidation=before)


def redeem(ps, s, cash):
    # Single sequential cooldown queue. No yield on shares in cooldown.
    t = 0
    sold = D(0)
    money = cash
    for p in sorted(ps, key=lambda p: -p.debt / p.gross):
        remaining = p.gross
        while remaining:
            x = min(s.lot, remaining)
            pay = p.debt * x / p.gross * s.price * (1 + s.apr * t / 365)
            if pay > money or t + s.delay + 1 > s.steps * s.days:
                return dict(settled=sold, days=None, reason="cash or horizon")
            for day in range(t, t + s.delay + 2):
                for b in ps:
                    if b is not p and b.debt / b.gross > p.debt / p.gross:
                        continue
                    if b is p and x == remaining and day > t:
                        continue
                    if b.gross * (1 + s.yield_rate * day / 365) * s.mark(
                        D(day) / s.days
                    ) * b.lt < b.debt * s.price * (1 + s.apr * day / 365):
                        return dict(settled=sold, days=None, reason="HF")
            money += x * (1 + s.yield_rate * t / 365) - pay
            sold += x
            remaining -= x
            t += s.delay + 1
    return dict(
        settled=sold,
        days=t,
        equity=money,
        loss=cash + sum(p.gross - p.debt for p in ps) - money,
    )


def trim_plan(ps, s, cash, target):
    """Sell the excess pro rata, retaining each account's opening leverage.
    Abort on any eligibility event, including on the retained book.
    """
    gross = sum(p.gross for p in ps)
    if target >= gross:
        return dict(status="within ceiling", trace=[])
    fraction = 1 - D(target) / gross
    excess = tuple(
        replace(p, gross=p.gross * fraction, debt=p.debt * fraction) for p in ps
    )
    r = run(excess, s, cash, "Risk")
    if not r["exit_days"]:
        return dict(status="no verified trim in horizon", trace=[])
    for t in range(int(r["exit_days"] / s.days) + 1):
        for p in ps:
            if p.gross * (1 + s.yield_rate * t * s.days / 365) * s.mark(
                t
            ) * p.lt < p.debt * s.price * (1 + s.apr * t * s.days / 365):
                return dict(status="retained book at liquidation risk", trace=[])
    return dict(
        status="conditional",
        days=r["exit_days"],
        order=r["order"],
        trace=r["trace"],
        sold=r["exited"],
        excess_loss=r["loss"],
        remaining_opening_gross=target,
    )
