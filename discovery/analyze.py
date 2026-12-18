"""Offline, deterministic oracle traversal and joint quote comparison. Standard library only."""

from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal as D
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import json

BASE = Path(__file__).resolve().parent
OUT = BASE.parent / "outputs/discovery"
ZERO = "0x" + "0" * 40
ASSETS = ("WETH", "WBTC", "wstETH", "sUSDe")
SIZES = {"WETH": 100, "WBTC": 1, "wstETH": 100, "sUSDe": 100000}


def read(p):
    return json.loads(p.read_text())


def load(tag):
    return read(BASE / "decoded" / f"{tag}.json")


def values(tag):
    return {k: v["value"] for k, v in load(tag).items()}


def files():
    return sorted(
        p
        for folder in ("raw", "abi", "decoded")
        for p in (BASE / folder).glob("*.json")
    )


def hashes():
    return {
        str(p.relative_to(BASE)): sha256(p.read_bytes()).hexdigest() for p in files()
    }


def require(test, message):
    if not test:
        raise ValueError(message)


def write(p, d):
    p.write_text(json.dumps(d, indent=2, default=str) + "\n")


def to_usdc(micro):
    return D(micro) / 10**6


def usable(q):
    # QuoterV2 may traverse to its default price limit without taking the full input.
    return (
        q is not None
        and q[0] > 0
        and 4295128740 < q[1] < 1461446703485210103287273052203988822378723970341
    )


def exits(r, c, tokens):
    routes = []

    def add(k, name, pools, bids):
        n = SIZES[k]
        valid = bids.get(n) and bids.get(2 * n) and bids[n] < bids[2 * n]
        row = dict(
            asset=k, route=name, pools=pools, size=n, quotes=bids, accepted=bool(valid)
        )
        if valid:
            single, joint = bids[n], bids[2 * n]
            row.update(
                single=single,
                naive=2 * single,
                joint=joint,
                second=joint - single,
                overstatement=2 * single - joint,
            )
        routes.append(row)

    for k in ASSETS:
        for fee in [100, 500, 3000, 10000]:
            label = k + str(fee)
            pool = r[label]
            if pool == ZERO:
                continue
            require(
                {c[label + "token0"], c[label + "token1"]}
                == {tokens[k], tokens["USDC"]}
                and c[label + "fee"] == fee
                and c[label + "factory"] == r["factory"],
                "pool mismatch",
            )
            bids = {0: D(0)}
            for p in sorted(
                (BASE / "decoded").glob("dex-" + label + "-*.json")
            ) + sorted(
                (BASE / "decoded").glob("refine" + str(fee) + "-*.json")
                if k == "WETH"
                else []
            ):
                for n, v in read(p).items():
                    a, b, qty, tier, _ = v["args"][0]
                    require(
                        (a.lower(), b.lower(), tier, qty)
                        == (
                            tokens[k],
                            tokens["USDC"],
                            fee,
                            int(n) * 10 ** (8 if k == "WBTC" else 18),
                        ),
                        "quote mismatch",
                    )
                    bids[int(n)] = (
                        to_usdc(v["value"][0]) if usable(v["value"]) else None
                    )
            add(k, f"Uni {fee}", [pool], bids)
    m = {k.lower(): v for k, v in values("more").items()}
    first = values("first")
    second = values("second")
    third = values("third")
    pool = m["100"]
    require(
        first[pool + "fee"] == 100
        and first[pool + "factory"] == r["factory"]
        and {first[pool + "token0"], first[pool + "token1"]}
        == {tokens["WETH"], tokens["wstETH"]},
        "wstETH pool",
    )
    bids = {}
    for n in (10, 20, 100, 200):
        key = "w" + str(n)
        require(
            load("second")[key]["args"][0][2] == first[key][0], "intermediate amount"
        )
        if usable(first[key]) and usable(second[key]):
            bids[n] = to_usdc(second[key][0])
    add("wstETH", "via WETH", [pool, r["WETH3000"]], bids)
    for prefix, name in [("x", "via crvUSD"), ("z", "via sDAI")]:
        key = prefix + "10000"
        a, b = load("first")[key]["address"], load("second")[key]["address"]
        require(m[a + "1"] == tokens["sUSDe"], "Curve token")
        pools = [a, b]
        if prefix == "x":
            require(
                m[a + "0"] == m[b + "1"] and m[b + "0"] == tokens["USDC"], "crvUSD leg"
            )
        else:
            tri = load("third")[key]["address"]
            require(
                m[a + "0"] == b
                and m["asset"] == m[tri + "0"]
                and m[tri + "1"] == tokens["USDC"],
                "sDAI leg",
            )
            pools.append(tri)
        bids = {}
        for n in [10000, 20000, 100000, 200000]:
            key = prefix + str(n)
            require(load("second")[key]["args"][-1] == first[key], "Curve amount")
            if prefix == "z":
                require(load("third")[key]["args"][-1] == second[key], "DAI amount")
            bids[n] = to_usdc((second if prefix == "x" else third)[key])
        add("sUSDe", name, pools, bids)
    x, y = [
        v["quotes"]
        for v in routes
        if v["asset"] == "WETH" and v["route"] in ["Uni 500", "Uni 3000"]
    ]
    grid = [
        dict(low_fee=n, high_fee=200 - n, out=x[n] + y[200 - n])
        for n in range(0, 201, 5)
    ]
    return routes, grid


def compare():
    rows = load("crosscheck")
    matches = {}
    for tag in [
        "roots",
        "layer0-0",
        "layer0-70",
        "layer0-140",
        "dex-WETH500-5",
        "dex-WETH500-15",
        "dex-WETH3000-5",
        "dex-WETH3000-15",
    ]:
        require(
            read(BASE / "raw" / (tag + ".json"))["url"]
            != read(BASE / "raw/crosscheck.json")["url"],
            "same RPC",
        )
        for v in load(tag).values():
            for k, x in rows.items():
                if all(v[y] == x[y] for y in ["address", "function", "args"]):
                    require(
                        v["value"] is not None
                        and (
                            v["value"][:3] == x["value"][:3]
                            if k[0].isdigit() and "-" in k
                            else v["value"] == x["value"]
                        ),
                        "RPC disagreement",
                    )
                    matches[k] = tag
    require(set(matches) == set(rows), "cross-check incomplete")
    return matches


def analyze():
    header = read(BASE / "raw/header.json")["response"]["result"]
    r, c, legacy, more, follow, end = [
        values(k) for k in ("roots", "checks", "legacy", "more", "follow", "endpoints")
    ]
    tokens = {k: load("roots")[k]["args"][0].lower() for k in ASSETS + ("USDC",)}
    require(
        r["getChainId"] == 1
        and int(header["number"], 16) == 26653421
        and end["aaveOracle"] == load("roots")["WETH"]["address"]
        and r["baseToken"] == tokens["USDC"],
        "pin or token mismatch",
    )
    for p in (BASE / "raw").glob("*.json"):
        req = read(p).get("request")
        if req and req["method"] != "eth_getBlockByNumber":
            require(req["params"][-1] == header["number"], p.name)
    names = {p.stem: read(p)["name"] for p in (BASE / "abi").glob("*.json")}
    attrs = defaultdict(dict)
    edges = []

    def link(a, b, role, kind="price", active=True):
        if b and b != ZERO:
            edges.append(dict(source=a, target=b, role=role, kind=kind, active=active))

    for p in sorted((BASE / "decoded").glob("*.json")):
        if not p.stem.startswith(("layer", "nested", "more", "clones", "follow")):
            continue
        for k, row in read(p).items():
            if "/" not in k:
                continue
            a, f = k.split("/")
            v = row["value"]
            if v is None:
                continue
            attrs[a][f] = v
            if row["output"] == "address":
                kind = "price"
                if f in ("primaryOracle", "backupOracle"):
                    kind = "candidate"
                if f == "implementation":
                    kind = "implementation"
                if f in ("api3ServerV1", "api3ServerV1OevExtension"):
                    kind = "infrastructure"
                if f == "asset":
                    kind = "underlying"
                link(a, v, f, kind, kind == "price")
    for p in sorted((BASE / "raw").glob("impl-*")):
        link(
            p.stem[5:],
            "0x" + read(p)["response"]["result"][-40:],
            "EIP-1967",
            "implementation",
            False,
        )
    for p in sorted((BASE / "raw").glob("code-*")):
        code = read(p)["response"]["result"]
        if code.startswith("0x363d3d373d3d3d363d73"):
            link(p.stem[5:], "0x" + code[22:62], "EIP-1167", "implementation", False)
    for k, v in end.items():
        if "/" in k and v:
            attrs[k[:42]]["dataFeedId"] = f"0x{v:064x}"
    link(
        load("roots")["oracle"]["address"],
        c["implementation"],
        "comptrollerImplementation",
        "implementation",
        False,
    )
    edges = [dict(t) for t in sorted({tuple(e.items()) for e in edges})]

    def reachable(a):
        seen = set()
        pending = [a]
        while pending:
            x = pending.pop()
            if x in seen:
                continue
            seen.add(x)
            pending.extend(
                e["target"] for e in edges if e["source"] == x and e["active"]
            )
        return sorted(seen)

    routes, grid = exits(r, c, tokens)
    markets = []

    def market(protocol, k, mid, oracle, debt, threshold, enabled=True, **extra):
        path = reachable(oracle)
        quote_path = sorted(
            {
                x
                for key, target in attrs[oracle].items()
                if key.startswith("QUOTE_") and target != ZERO
                for x in reachable(target)
            }
        )
        entry = dict(
            id=mid,
            protocol=protocol,
            symbol=k,
            collateral=tokens.get(k),
            loan=tokens["USDC"],
            oracle=oracle,
            debtOracle=debt,
            threshold=threshold,
            screened=enabled,
            pricing=path,
            debtPricing=reachable(debt) if debt else quote_path,
            exits=[x["route"] for x in routes if x["asset"] == k and x["accepted"]],
            **extra,
        )
        markets.append(entry)
        link(mid, oracle, "configured collateral oracle", "market")
        link(mid, debt, "debt oracle", "market")
        for route in routes:
            if route["asset"] == k and route["accepted"]:
                for i, pool in enumerate(route["pools"]):
                    link(
                        mid,
                        pool,
                        route["route"] + " leg " + str(i + 1),
                        "potential exit",
                        False,
                    )

    def open_reserve(k):
        return (r[k + "config"] >> 56 & 19) == 1

    require(open_reserve("USDC") and r["USDCconfig"] >> 58 & 1, "Aave debt unavailable")
    for k in ASSETS:
        cfg = r[k + "config"]
        lt = D(cfg >> 16 & 65535) / 10000
        active = open_reserve(k) and bool(cfg & 65535)
        if k == "sUSDe":
            i = c[k + "data"][7]
            active = open_reserve(k) and bool(
                c["coll"] >> i & 1
                and c["debt"] >> c["USDCdata"][7] & 1
                and not c["ltvzero"] >> i & 1
            )
            lt = D(c["mode"][1]) / 10000
        market(
            "Aave V3",
            k,
            "Aave:" + k,
            r[k],
            r["USDC"],
            lt,
            active,
            mode=2 if k == "sUSDe" else 0,
        )
        item = r[k + "com"]
        if item:
            require(
                item[1] == tokens[k] and item == values("clones")[k] and more[k] > 0,
                "Comet asset",
            )
            market(
                "Compound III",
                k,
                "Comet:" + k,
                item[2],
                r["baseTokenPriceFeed"],
                D(item[5]) / 10**18,
                not more["isSupplyPaused"]
                and not more["isWithdrawPaused"]
                and item[4] > 0,
                borrowFactor=D(item[4]) / 10**18,
                collateralUnits=D(follow[k + "supply"][0]) / item[3],
            )
    usdc = next(a for a, s in legacy.items() if s == "cUSDC")
    for a, s in legacy.items():
        if s in ("cETH", "cWBTC"):
            market(
                "Compound V2",
                "ETH" if s == "cETH" else "WBTC",
                a,
                c[a][1],
                c[usdc][1],
                D(legacy[a + "listed"][1]) / 10**18,
                False,
                borrowPaused=c[usdc + "borrowGuardianPaused"],
                mintPaused=c[a + "mintGuardianPaused"],
            )
    for mid, val in r.items():
        if len(mid) != 66:
            continue
        loan, token, oracle, irm, lltv = val
        k = next(k for k, v in tokens.items() if v == token)
        require(loan == tokens["USDC"], "Morpho loan")
        price = D(attrs[oracle].get("price", 0)) / 10 ** (
            36 + 6 - (8 if k == "WBTC" else 18)
        )
        benchmark = D(r[k + "Price"]) / r["USDCPrice"]
        debt = to_usdc(r[mid + "state"][2])
        resolved = any(
            x in attrs[oracle] and attrs[oracle][x] != ZERO
            for x in ["BASE_FEED_1", "BASE_VAULT", "QUOTE_FEED_1", "currentOracle"]
        )
        market(
            "Morpho Blue",
            k,
            mid,
            oracle,
            None,
            D(lltv) / 10**18,
            resolved and debt > 0 and D(".5") < price / benchmark < 2,
            debtUSDC=debt,
            mark=price,
            resolved=resolved,
            irm=irm,
        )
    pairs = []
    for a, b in combinations(markets, 2):
        if (
            not (a["screened"] and b["screened"])
            or a["symbol"] != b["symbol"]
            or a["protocol"] == b["protocol"]
        ):
            continue
        common = sorted(set(a["pricing"]) & set(b["pricing"]))
        debt_common = sorted(set(a["debtPricing"]) & set(b["debtPricing"]))
        feeds = [x for x in common if attrs[x].get("aggregator")]
        aggs = [
            x for x in common if "Aggregator" in names.get(x, "") and x not in feeds
        ]
        pairs.append(
            dict(
                left=a["id"],
                right=b["id"],
                asset=a["symbol"],
                sameOracle=a["oracle"] == b["oracle"],
                sharedDebtInputs=debt_common,
                commonEconomicExposure=a["symbol"] + "/USDC",
                identicalContracts=common,
                feedProxies=feeds,
                aggregators=aggs,
                conversion=[
                    x
                    for x in common
                    if x in [tokens["wstETH"], tokens["sUSDe"]]
                    or names.get(x) == "AppProxyUpgradeable"
                ],
                commonRoutes=sorted(set(a["exits"]) & set(b["exits"])),
            )
        )
    proxies = []
    for e in read(BASE / "raw/chainlink.json")["entries"]:
        a = e["proxyAddress"].lower()
        b = (e.get("secondaryProxyAddress") or "").lower()
        target = attrs[a]["aggregator"]
        row = dict(
            name=e["path"],
            primary=a,
            aggregator=target,
            answer=attrs[a]["latestAnswer"],
        )
        if b:
            args = {
                d["name"]: v
                for v, d in read(BASE / f"raw/constructor-{target}.json")[
                    "decoded_constructor_args"
                ]
            }
            require(
                args["secondaryProxy_"].lower() == b
                and target == attrs[b]["aggregator"],
                "dual mismatch",
            )
            row.update(
                secondary=b,
                secondaryAnswer=attrs[b]["latestAnswer"],
                cutoffSeconds=int(args["cutoffTime_"]),
            )
        proxies.append(row)
    nodes = {
        a: dict(contract=names.get(a), reads=attrs.get(a, {}))
        for a in sorted(
            set(attrs)
            | set(names)
            | {e[k] for e in edges for k in ["source", "target"]}
        )
    }
    for m in markets:
        nodes[m["id"]]["market"] = m["protocol"]
    check = compare()
    for m in markets:
        if m["protocol"] == "Morpho Blue":
            m["marketContract"] = load("roots")[m["id"]]["address"]
        elif m["protocol"] == "Aave V3":
            m["marketContract"] = load("roots")[m["symbol"] + "config"]["address"]
        else:
            m["marketContract"] = load("roots")[
                "baseToken" if m["protocol"] == "Compound III" else "oracle"
            ]["address"]
    return dict(
        crossCheck=check,
        chain=1,
        block=int(header["number"], 16),
        hash=header["hash"],
        utc=datetime.fromtimestamp(
            int(header["timestamp"], 16), timezone.utc
        ).isoformat(),
        markets=markets,
        nodes=nodes,
        edges=edges,
        pairs=pairs,
        ethUSD=proxies,
        routes=routes,
        splits=grid,
        best=max(grid, key=lambda x: x["out"]),
    )


def render(d):
    lines = [
        "# Shared oracle discovery on Ethereum",
        "",
        f"Block [{d['block']:,}](https://etherscan.io/block/{d['block']}) · {d['utc']} · chain 1",
        "",
        "## Strongest pair · Compound III and Morpho Blue",
        "",
        "Both markets use WETH against USDC. Compound’s configured collateral feed is the exact address returned by the Morpho adapter’s BASE_FEED_1. Their top-level pricing contracts differ. The shared input is Chainlink’s shared SVR secondary ETH/USD proxy. Both positions can route released WETH to the same Uniswap V3 pool. This is an available route, not observed borrower behavior.",
        "",
    ]
    markets = d["markets"]
    focus = next(m for m in markets if m["id"].startswith("0x94b823e6"))
    comet = next(m for m in markets if m["id"] == "Comet:WETH")
    feed = comet["oracle"]
    require(
        d["nodes"][focus["oracle"]]["reads"]["BASE_FEED_1"] == feed, "feed mismatch"
    )
    lines += [
        f"* [Compound III]({explorer(comet['marketContract'])}) uses [{feed}]({explorer(feed)}). Its separate USDC feed returned {D(values('more')['USDC'])/10**8} USD.",
        f"* Morpho market `{focus['id']}` uses [{focus['oracle']}]({explorer(focus['oracle'])}). Its implied USDC per WETH was {focus['mark']}. Both quote feeds are zero, so USDC parity is embedded. Outstanding market debt was {focus['debtUSDC']:,.2f} USDC.",
        "",
        "## ETH/USD paths",
        "",
        "Registry | Primary or standard proxy | Secondary proxy | On-chain aggregator | USD per ETH | Cutoff seconds",
        "---|---|---|---|---:|---:",
    ]
    for e in d["ethUSD"]:
        lines.append(
            f"{e['name']} | {e['primary']} | {e.get('secondary','—')} | {e['aggregator']} | {D(e['answer'])/10**8} | {e.get('cutoffSeconds','—')}"
        )
    lines += [
        "",
        "For each SVR pair, both aggregator() calls resolve to the same DualAggregator. The verified constructor confirms the secondary proxy and cutoff. Equal answers at this block do not prove identical round IDs, synchronized publications or which fallback branch supplied a report. Aave consumes its own SVR secondary. Compound V2 cETH references the canonical proxy and has paused USDC borrowing.",
        "",
        "## Shared inputs by market",
        "",
        "The table includes feed and conversion overlaps among screened pairs. The graph also includes pairs with just a common economic exposure. No two screened protocols returned the same top-level collateral adapter for the same asset.",
        "",
        "Asset | Markets (prefixes) | Common feed proxies | Common aggregators | Conversion contracts",
        "---|---|---|---|---",
    ]
    for p in d["pairs"]:
        if not p["identicalContracts"]:
            continue
        cells = [p["asset"], p["left"][:12] + " + " + p["right"][:12]]
        for kind in ("feedProxies", "aggregators", "conversion"):
            cells.append(", ".join(p[kind]) or "—")
        lines.append(" | ".join(cells))
    lines += [
        "",
        "WBTC has the broadest overlap. Aave, Compound III and Morpho market 0x3a85e619 share WBTC/BTC, while their remaining BTC/USD and debt paths differ. Compound III and Morpho 0x7e585a93 share ETH/USD for wstETH. Aave and Morpho sUSDe share the vault conversion contract, with no common external proxy on their collateral paths. Shared branding alone earns no match.",
        "",
        "## Joint exit arithmetic",
        "",
        "One same-block quote for double size consumes the combined depth once. The overstatement is twice the standalone output less the joint output. All proceeds are USDC before gas. Uni labels give fee units in millionths. Failed, zero, price-limit and non-increasing quote pairs are excluded. A technically positive quote can still be economically unacceptable.",
        "",
        "Asset | Route | Each | Single | Naive | Joint | Overstatement | Contract sequence",
        "---|---|---:|---:|---:|---:|---:|---",
    ]
    for x in d["routes"]:
        if x["accepted"]:
            lines.append(
                " | ".join(
                    [x["asset"], x["route"], str(x["size"])]
                    + [
                        f"{x[k]:,.2f}"
                        for k in ("single", "naive", "joint", "overstatement")
                    ]
                    + [" → ".join(x["pools"])]
                )
            )
    lines += [
        "",
        "### WETH size sensitivity",
        "",
        "Each WETH | Combined | 0.05% overstatement | 0.30% overstatement",
        "---:|---:|---:|---:",
    ]
    low, high = [
        v["quotes"]
        for v in d["routes"]
        if v["asset"] == "WETH" and v["route"] in ("Uni 500", "Uni 3000")
    ]
    for n in [10, 50, 100, 500]:
        lines.append(
            f"{n} | {n*2} | {2*low[n]-low[2*n]:,.2f} | {2*high[n]-high[2*n]:,.2f}"
        )
    b = d["best"]
    lines += [
        "",
        f"Best of {len(d['splits'])} splits in 5 WETH increments for 200 WETH: **{b['low_fee']} WETH at 0.05% and {b['high_fee']} at 0.30%** returned {b['out']:,.2f} USDC. The advantage over the better single pool was only {b['out']-max(low[200],high[200]):,.2f} USDC before incremental gas. This is a grid result, not a global routing optimum.",
        "",
        "## Conditional risk decision",
        "",
    ]
    ltvs = [comet["threshold"], focus["threshold"]]
    lines += [
        f"At 75% opening LTV, fixed USDC value and unchanged balances, the decline to the liquidation boundary is {1-D('.75')/ltvs[0]:.2%} for Compound III and {1-D('.75')/ltvs[1]:.2%} for Morpho. A common 15% ETH decline raises LTV to {D('.75')/D('.85'):.2%}, above both thresholds. A matching decline in market value on $1m of gross collateral against $750k debt consumes $150k of $250k equity before costs. The trigger is eligibility, not an assumed liquidation fill.",
        "",
        "Aggregate ETH risk before allocating. A policy targeting at most 80% LTV after that shock permits at most 68% initially, before interest and basis buffers. At equal starting LTV fund Morpho repayment first because it has less room. Hold repayment cash separately and re-quote the joint sale after release. The 100 WETH lots illustrate execution separately from the $1m shock.",
        "",
        "## Coverage and exclusions",
        "",
        "Market | Collateral | Configured feed or adapter | Threshold | Screen | Morpho borrowed USDC",
        "---|---|---|---:|---|---:",
    ]
    for x in markets:
        status = "included" if x["screened"] else "excluded"
        if x.get("resolved") is False:
            status = "unresolved or nonstandard"
        if x.get("borrowPaused"):
            status = "paused"
        lines.append(
            f"{x['protocol']} {x['id']} | {x['symbol']} | {x['oracle']} | {x['threshold']:.2%} | {status} | "
            + (f"{x['debtUSDC']:,.6f}" if "debtUSDC" in x else "—")
        )
    lines += [
        "",
        "Compound V2 cETH is native ETH. Both WBTC listings and the USDC borrow pause are recorded. No V2 wstETH or sUSDe listing was found. Compound III’s USDC deployment had no sUSDe collateral entry. Aave sUSDe uses category 2 here. Other Aave rows use base configuration.",
        "",
        f"Of 26 indexed Morpho candidates, {sum(m.get('resolved',False) for m in markets)} exposed a recognized nonzero pricing input or an active meta-oracle. {sum(m['screened'] for m in markets if m['protocol']=='Morpho Blue')} also passed the debt and scale screens. Unresolved markets, including the large anomalous 0xddac43c market, remain in the graph. Reported debt is contract state and need not be economically recoverable. See [method, provenance and limitations](../../discovery/README.md) and [graph](graph.json).",
    ]
    return "\n".join(lines) + "\n"


def explorer(a):
    return "https://etherscan.io/address/" + a + "#readContract"


def main():
    require(hashes() == read(BASE / "sha256.json"), "evidence checksum mismatch")
    d = analyze()
    OUT.mkdir(exist_ok=True, parents=True)
    write(OUT / "graph.json", d)
    (OUT / "report.md").write_text(render(d))
    print(
        len(d["markets"]),
        "markets,",
        len(d["pairs"]),
        "cross-protocol comparisons,",
        len(d["splits"]),
        "splits",
    )


if __name__ == "__main__":
    main()
