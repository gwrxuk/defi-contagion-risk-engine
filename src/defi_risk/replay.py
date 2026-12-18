"""Offline replay using only the frozen archive extracts."""

from decimal import Decimal as D
from datetime import datetime, UTC
from pathlib import Path
import hashlib, json
from .adapters.aave import config, C, S

ROOT = Path("historical/raw")
OUT = Path("outputs/replay")
LOT = D(25000)
E = 1760130000
ROUTES = ("crvUSD", "sDAI")
POLICIES = ("Urgency", "Liquidity", "Gross", "Joint")
ZERO = D(0)
YEAR = 31536000


def utc(t):
    return datetime.fromtimestamp(t, UTC).isoformat()


def load(p):
    return json.loads(p.read_text())


def get(n, tag):
    raw = load(ROOT / f"{n}.{tag}")
    if int(raw["params"][1], 16) != n:
        raise ValueError("block mismatch")
    return raw["decoded"]


def snapshot(t):
    h = load(ROOT / f"{t}.block")
    n = int(h["number"], 16)
    v, r, m, z = [get(n, k) for k in ["state", "rate", "middle", "end"]]
    a, d, o, _, ll = v["params"]
    checks = [
        v["chain"] == 1,
        0 <= t - v["clock"] < 12,
        v["clock"] == int(h["timestamp"], 16),
        r["base"] == 10**8,
        a == C.lower() == v["y0"] == v["tri1"],
        d == S.lower() == v["x1"] == v["z1"] == r["BASE_VAULT"],
        v["x0"] == v["y1"] == "0xf939e0a03fb07f59a73314e73794be0e57ac1b4e",
        v["z0"] == "0x83f20f44975d03b1b09e64809b757c47f942beeA".lower(),
        v["asset"] == v["tri0"] == "0x6b175474e89094c44da98b954eedeac495271d0f",
        o == "0x873cd44b860dedfe139f93e12a4acca0926ffb87",
        v["shareSource"] != o,
        v["Collateral"] >> v["share"][7] & 1,
        v["Borrowable"] >> v["usd"][7] & 1,
        v["share"][8] == "0x4579a27af00a62c0eb156349f31b345c08386419",
        v["market"][2] > 0,
    ]
    if not all(checks):
        raise ValueError((n, checks))
    curves = [
        [ZERO] + [D(src[key + str(i)]) / 10**6 for i in range(1, 9)]
        for src, key in [(m, "y"), (z, "tri")]
    ]
    if any(any(b <= a for a, b in zip(q, q[1:])) for q in curves):
        raise ValueError("non-increasing quote")
    ca, cd = config(v["share"][0]), config(v["usd"][0])
    prices = [D(v["sharePrice"]) / v["usdPrice"], D(v["morph"]) / 10**24]
    conv = D(v["conversion"]) / 10**18
    row = dict(
        ts=v["clock"],
        utc=utc(v["clock"]),
        slot=t,
        block=n,
        hash=h["hash"],
        curves=curves,
        prices=prices,
        conversion=conv,
        lt=[D(v["emode"][1]) / 10000, D(ll) / 10**18],
        ltv=D(v["emode"][0]) / 10000,
        cooldown=v["cooldown"],
        emode=v["emode"],
        aave=ca,
        usdc=cd,
        sources=[v["shareSource"], o],
        debtSource=v["usdSource"],
        index=D(v["debtIndex"]) / 10**27,
        apr=[D(v["usd"][4]) / 10**27, D(r["rate"]) * YEAR / 10**18],
        cash=D(v["shareCash"]) / 10**18,
        marketDebt=D(v["market"][2]) / 10**6,
        base_gwei=D(int(h["baseFeePerGas"], 16)) / 10**9,
        gas=D(int(h["baseFeePerGas"], 16) + 10**9) / 10**18 * r["eth"] / v["usdPrice"],
        eth=D(r["eth"]) / 10**8,
        usdPrice=D(v["usdPrice"]) / 10**8,
        gap_bp=[10000 * (1 - max(q[1] for q in curves) / (LOT * p)) for p in prices],
    )
    if (ROOT / f"{n}.tvl").exists():
        w = get(n, "tvl")
        row["tvl"] = (
            D(v["xbal1"] + v["zbal1"]) * conv
            + D(v["xbal0"]) * w["crv"] / 10**6
            + D(v["zbal0"]) * w["sd"] / 10**18
        ) / 10**18
    return row


def split(row, count, used=(0, 0)):
    """Static, executable grid of marginal route segments, no reset."""
    q = row["curves"]
    return max(
        (
            sum(
                q[j][used[j] + k] - q[j][used[j]] for j, k in enumerate((i, count - i))
            ),
            i,
        )
        for i in range(count + 1)
        if i + used[0] <= 8 and count - i + used[1] <= 8
    )


def margin(row, used, j):
    k = used[j]
    q = row["curves"][j]
    return q[k + 1] - q[k]


def gas(row, j):
    return row["gas"] * (650000 if j == 0 else 800000)


def hf(row, i, debt):
    return LOT * row["prices"][i] * row["lt"][i] / debt


def decide(row, counts, debt, used, cash, policy):
    # Pure one-snapshot function. No next row, future returns or event label.
    feasible = [
        i
        for i in range(2)
        if counts[i]
        and debt[i] <= cash
        and hf(row, i, debt[i]) >= 1
        and (i or row["cash"] >= LOT)
    ]
    if not feasible:
        return None
    ranks = {
        "Urgency": lambda i: -hf(row, i, debt[i]),
        "Gross": lambda i: counts[i],
        "Liquidity": lambda i: 1 / row["prices"][i],
        "Joint": lambda i: debt[i] * row["apr"][i],
    }
    i = max(feasible, key=ranks[policy])
    routes = [j for j in range(2) if used[j] < 8]
    if policy == "Joint":
        # Price all remaining splits at current depth, including indicative gas.
        n = sum(counts)

        def net(k):
            return sum(
                row["curves"][j][used[j] + x]
                - row["curves"][j][used[j]]
                - gas(row, j) * x
                for j, x in enumerate((k, n - k))
            )

        k = max(
            (k for k in range(n + 1) if used[0] + k <= 8 and used[1] + n - k <= 8),
            key=net,
        )
        routes = [j for j in routes if (k, n - k)[j]]
    j = max(routes, key=lambda j: margin(row, used, j) - gas(row, j))
    return i, j, margin(row, used, j) * D(".995")


def simulate(rows, policy, lots=8, cash=D(30000), only=None, max_gwei=600):
    first = rows[0]
    counts = [lots // 2, lots // 2]
    debt = [LOT * first["conversion"] * x for x in (D(".82"), D(".78"))]
    if lots % 2 or lots > 8 or not lots:
        raise ValueError("use 2,4,6 or 8 lots")
    if (
        not first["aave"]["active"]
        or not first["usdc"]["borrow"]
        or any(
            first[k][field] for k in ("aave", "usdc") for field in ("paused", "frozen")
        )
    ):
        raise ValueError("market status")
    if (
        debt[0] > LOT * first["prices"][0] * first["ltv"]
        or counts[1] * debt[1] > first["marketDebt"]
    ):
        raise ValueError("opening screen")
    start = cash + sum(
        counts[i] * (LOT * first["conversion"] - debt[i]) for i in (0, 1)
    )
    used = [0, 0]
    fees = interest = ZERO
    trace = []
    low = D("Infinity")
    elapsed = None
    for r, nxt in zip(rows, rows[1:]):
        low = min(low, *(hf(r, i, debt[i]) for i in (0, 1) if counts[i]))
        if low < 1:
            raise ValueError("liquidation eligible, no simulated proceeds")
        action = decide(r, counts, debt, used, cash, policy)
        # Advance only after the order is committed.
        updated = [
            debt[0] * nxt["index"] / r["index"],
            debt[1] * (1 + r["apr"][1] * (nxt["ts"] - r["ts"]) / YEAR),
        ]
        interest += sum(counts[i] * (updated[i] - debt[i]) for i in (0, 1))
        debt = updated
        low = min(low, *(hf(nxt, i, debt[i]) for i in (0, 1) if counts[i]))
        if low < 1:
            raise ValueError("liquidation eligible before confirmation")
        if not action:
            continue
        i, j, floor = action
        if only is not None:
            j = only
            floor = margin(r, used, j) * D(".995")
        out = margin(nxt, used, j)
        cost = gas(nxt, j)
        if nxt["base_gwei"] + 1 > max_gwei:
            trace.append(
                dict(
                    decide=r["block"],
                    fill=nxt["block"],
                    account=("Aave", "Morpho")[i],
                    route=ROUTES[j],
                    success=False,
                    reason="gas ceiling",
                    gas=0,
                )
            )
            continue
        if cost > cash:
            raise ValueError("gas unavailable")
        ok = (
            out >= floor
            and cash >= debt[i] + cost
            and (
                i
                or (
                    nxt["cash"] >= LOT
                    and not nxt["aave"]["paused"]
                    and not nxt["usdc"]["paused"]
                )
            )
        )
        event = dict(
            decide=r["block"],
            fill=nxt["block"],
            account=("Aave", "Morpho")[i],
            route=ROUTES[j],
            segment=used[j] + 1,
            minimum=floor,
            bid=out,
            gas=cost,
            success=bool(ok),
            cash_before=cash,
            repay=debt[i] if ok else ZERO,
            hf=hf(nxt, i, debt[i]),
        )
        fees += cost
        cash -= cost
        if ok:
            cash += out - debt[i]
            counts[i] -= 1
            used[j] += 1
        trace.append(dict(event, cash_after=cash))
        if not sum(counts):
            elapsed = nxt["ts"] - first["ts"]
            break
    remaining = sum(counts)
    terminal = (
        cash
        + split(rows[-1], remaining, used)[0]
        - sum(x * y for x, y in zip(debt, counts))
    )
    loss = start - terminal
    return dict(
        policy=policy,
        lots=lots,
        shares=LOT * lots,
        loss=loss,
        bp=10000 * loss / (LOT * lots * first["conversion"]),
        gas=fees,
        interest=interest,
        min_hf=low,
        seconds=elapsed,
        remaining=remaining * LOT,
        used=used,
        trace=trace,
        order="".join(a["account"][0] for a in trace if a["success"]),
    )


def experiment(rows):
    window = [r for r in rows if 0 <= r["offset"] <= 180]
    r = window[0]
    joint, k = split(r, 8)
    naive = 2 * split(r, 4)[0]
    value = LOT * r["conversion"]
    tvl = max([n for n in (2, 4, 6, 8) if n * value <= r["tvl"] / 100] or [0])
    liquid = max(
        [n for n in (2, 4, 6, 8) if split(r, n)[0] >= n * value * D(".9975")] or [0]
    )
    sizes = {
        name: simulate(window, "Joint", n) if n else None
        for name, n in [("TVL", tvl), ("Liquidity", liquid)]
    }
    gaps = []
    for i in (0, 1):
        gaps.append(
            dict(
                peak=max(x["gap_bp"][i] for x in window),
                seconds=sum(
                    b["ts"] - a["ts"]
                    for a, b in zip(window, window[1:])
                    if a["gap_bp"][i] > 40
                ),
            )
        )
    sensitivity = {
        str(scale): simulate(
            [dict(row, gas=row["gas"] * D(scale)) for row in window], "Joint"
        )
        for scale in ("0", "0.5", "1", "1.5")
    }
    sensitivity.update(
        {
            str(cap) + " gwei": simulate(window, "Joint", max_gwei=cap)
            for cap in (50, 100, 250)
        }
    )
    return dict(
        sensitivity=sensitivity,
        single_routes=[simulate(window, "Joint", only=j) for j in range(2)],
        date=utc(r["slot"])[:10],
        block=r["block"],
        samples=rows,
        naive=naive,
        joint=joint,
        overstatement=naive - joint,
        crv_lots=k,
        independent_routes=sum(q[4] for q in r["curves"]),
        gaps=gaps,
        eth_range_bp=10000
        * (max(x["eth"] for x in window) / min(x["eth"] for x in window) - 1),
        policies=[simulate(window, p) for p in POLICIES],
        sizes=sizes,
        grid=[
            dict(
                lots=n,
                replay_loss=simulate(window, "Joint", n)["loss"],
                cost_bp=10000 * (1 - split(r, n)[0] / (n * value)),
            )
            for n in (2, 4, 6, 8)
        ],
    )


def logs(name):
    out = []
    start = 23543500
    for p in sorted(ROOT.glob(name + "-*.logs")):
        raw = load(p)
        q = raw["query"]
        if int(q["fromBlock"], 16) != start:
            raise ValueError("log gap")
        start = int(q["toBlock"], 16) + 1
        out.extend(raw["result"])
    if start != 23558000 or len(
        {(x["transactionHash"], x["logIndex"]) for x in out}
    ) != len(out):
        raise ValueError("coverage")
    return out


def evidence():
    a = logs("aave")
    all_a = logs("other")
    rows = []
    for x in a:
        n = int(x["blockNumber"], 16)
        user = "0x" + x["topics"][3][-40:]
        tx = x["transactionHash"]
        receipt = load(ROOT / f"{tx}.receipt")["result"]
        if receipt["status"] != "0x1" or not any(
            y["logIndex"] == x["logIndex"] and y["data"] == x["data"]
            for y in receipt["logs"]
        ):
            raise ValueError(tx)
        pre, post = get(n - 1, user), get(n, user)
        coll, debt, _, lt, _, health = pre["account"]
        rows.append(
            dict(
                block=n,
                utc=utc(post["stamp"]),
                tx=tx,
                user=user,
                token=pre["symbol"],
                mode=pre["mode"],
                covered=D(int(x["data"][2:66], 16)) / 10 ** pre["unit"],
                shares=D(int(x["data"][66:130], 16)) / 10**18,
                reconstructed=D(coll) * lt / 10000 / debt,
                pre=D(health) / 10**18,
                post=D(post["account"][5]) / 10**18,
            )
        )
    swaps = []
    for x in logs("swaps"):
        n = int(x["blockNumber"], 16)
        tag = "swap" + x["logIndex"]
        if not (ROOT / f"{n-1}.{tag}").exists():
            continue
        actual = int(x["data"][194:258], 16)
        estimate = get(n - 1, tag)["out"]
        swaps.append(
            dict(
                pool=x["address"],
                tx=x["transactionHash"],
                block=n,
                shares=D(int(x["data"][66:130], 16)) / 10**18,
                observed=D(actual) / 10**18,
                estimated=D(estimate) / 10**18,
                error_bp=10000 * (D(actual) / estimate - 1),
            )
        )
    return dict(
        liquidations=rows, all_aave=len(all_a), morpho=len(logs("morpho")), swaps=swaps
    )


def build():
    cases = []
    for d in [14, 7, 0]:
        slots = [-1440, -60, -15, *range(0, 181, 15), 240, 720, 1440, 1620, 2880]
        rows = [dict(snapshot(E - d * 86400 + t * 60), offset=t) for t in slots]
        cases.append(experiment(rows))
    return dict(chain=1, cases=cases, evidence=evidence())


def main():
    manifest = load(Path("historical/sha256.json"))
    for k, expected in manifest.items():
        if hashlib.sha256((ROOT / k).read_bytes()).hexdigest() != expected:
            raise ValueError("checksum " + k)
    data = build()
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "results.json").write_text(json.dumps(data, default=str, indent=2) + "\n")
    for x in data["cases"]:
        p = x["policies"][-1]
        print(
            x["date"],
            "joint loss",
            round(p["loss"], 2),
            "gas",
            round(p["gas"], 2),
            "seconds",
            p["seconds"],
        )
    print("Validated", len(manifest), "archive files")


if __name__ == "__main__":
    main()
