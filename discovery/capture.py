"""Read-only pinned mainnet research. Run as python -m discovery.capture."""

from pathlib import Path
import json, time, sys
from concurrent.futures import ThreadPoolExecutor
from web3 import Web3
from eth_abi import encode, decode
import requests

ROOT = Path(__file__).parent
RAW = ROOT / "raw"
ABI = ROOT / "abi"
B = 26653421
MC = "0xca11bde05977b3631167028862be2a173976ca11"
P = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
O = "0x54586bE62E3c3580375aE3723C145253060Ca0C2"
C = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
M = "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"
COM = "0xc3d688B66703497DAA19211EEdff47f25384cdc3"
V2 = "0x3d9819210A31b4961b30EF54bE2aeD79B9c9Cd3B"
F = "0x1F98431c8aD98523631AE4a59f267346ea31F984"
Q = "0x61fFE014bA17989E743c5F6cB21bF9697530B21e"
TOK = dict(
    WETH="0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2",
    WBTC="0x2260FAC5E5542a773Aa44fBCfeDf7C193bc2C599",
    wstETH="0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0",
    sUSDe="0x9D39A5DE30e57443BfF2A8307A4256c8797A3497",
)
ZERO = "0x" + "0" * 40
URLS = [
    "https://eth.drpc.org",
    "https://eth.merkle.io",
    "https://eth-mainnet.public.blastapi.io",
]


def save(p, d):
    p.write_text(json.dumps(d, indent=1) + "\n")


def read(p):
    return json.loads(p.read_text())


def rpc(tag, method, args, urls=URLS):
    p = RAW / (tag + ".json")
    req = dict(method=method, params=args, id=1, jsonrpc="2.0")
    if p.exists():
        obj = read(p)
        assert obj["request"] == req, tag
        return obj["response"]["result"]
    for url in urls:
        try:
            r = requests.post(url, json=req, timeout=20).json()
            if r.get("result") is not None:
                save(p, dict(url=url, request=req, response=r))
                return r["result"]
            print(tag, str(r)[:130], flush=True)
        except (requests.RequestException, ValueError):
            pass
    raise RuntimeError(tag)


def pack(sig, args):
    t = sig.split("(", 1)[1][:-1]
    types = ([t] if t.startswith("(") else t.split(",")) if t else []
    return Web3.keccak(text=sig)[:4] + encode(types, args)


def batch(tag, jobs, urls=URLS):
    calls = [(a, True, pack(f, args)) for a, f, args, out in jobs.values()]
    data = Web3.keccak(text="aggregate3((address,bool,bytes)[])")[:4] + encode(
        ["(address,bool,bytes)[]"], [calls]
    )
    res = rpc(tag, "eth_call", [dict(to=MC, data="0x" + data.hex()), hex(B)], urls)
    answers = decode(["(bool,bytes)[]"], bytes.fromhex(res[2:]))[0]
    result = {}
    for (k, (a, f, args, out)), (ok, raw) in zip(jobs.items(), answers, strict=True):
        try:
            val = decode([out], raw)[0] if ok and raw else None
        except Exception:
            val = None
        result[k] = val
    save(
        ROOT / "decoded" / (tag + ".json"),
        dict(
            zip(
                jobs,
                [
                    dict(
                        address=a.lower(),
                        function=f,
                        args=[
                            "0x" + x.hex() if isinstance(x, bytes) else x for x in args
                        ],
                        output=out,
                        value=result[k],
                    )
                    for k, (a, f, args, out) in jobs.items()
                ],
            )
        ),
    )
    return result


def lookup():
    if not (RAW / "markets.json").exists():
        query = (
            "{markets(first:100,where:{chainId_in:[1],collateralAssetAddress_in:"
            + json.dumps(list(TOK.values()))
            + ',loanAssetAddress_in:["'
            + C
            + '"]}){items{marketId creationBlockNumber}}}'
        )
        r = requests.post(
            "https://api.morpho.org/graphql", json={"query": query}, timeout=20
        ).json()
        assert "data" in r, r
        save(RAW / "markets.json", dict(query=query, response=r))
    return sorted(
        x["marketId"]
        for x in read(RAW / "markets.json")["response"]["data"]["markets"]["items"]
        if int(x["creationBlockNumber"]) <= B
    )


def initial():
    b = rpc("header", "eth_getBlockByNumber", [hex(B), False])
    print(b["hash"], int(b["timestamp"], 16), flush=True)
    ids = lookup()
    print(len(ids), flush=True)
    jobs = {}
    for a, n, t in [
        (MC, "getChainId", "uint256"),
        (V2, "oracle", "address"),
        (V2, "getAllMarkets", "address[]"),
        (COM, "baseToken", "address"),
        (COM, "baseTokenPriceFeed", "address"),
        (COM, "numAssets", "uint8"),
        (Q, "factory", "address"),
    ]:
        jobs[n] = (a, n + "()", [], t)
    for k, a in {**TOK, "USDC": C}.items():
        jobs[k] = (O, "getSourceOfAsset(address)", [a], "address")
        jobs[k + "Price"] = (O, "getAssetPrice(address)", [a], "uint256")
        jobs[k + "config"] = (P, "getConfiguration(address)", [a], "uint256")
        jobs[k + "com"] = (
            COM,
            "getAssetInfoByAddress(address)",
            [a],
            "(uint8,address,address,uint64,uint64,uint64,uint64,uint128)",
        )
        if a != C:
            for fee in [100, 500, 3000, 10000]:
                jobs[k + str(fee)] = (
                    F,
                    "getPool(address,address,uint24)",
                    [a, C, fee],
                    "address",
                )
    for mid in ids:
        jobs[mid] = (
            M,
            "idToMarketParams(bytes32)",
            [bytes.fromhex(mid[2:])],
            "(address,address,address,address,uint256)",
        )
        jobs[mid + "state"] = (
            M,
            "market(bytes32)",
            [bytes.fromhex(mid[2:])],
            "(uint128,uint128,uint128,uint128,uint128,uint128)",
        )
    v = batch("roots", jobs)
    print(v["oracle"], v["baseToken"], v["getChainId"])
    jobs = {}
    for a in v["getAllMarkets"]:
        jobs[a] = (a, "symbol()", [], "string")
        jobs[a + "listed"] = (V2, "markets(address)", [a], "(bool,uint256,bool)")
        jobs[a + "price"] = (v["oracle"], "getUnderlyingPrice(address)", [a], "uint256")
    batch("legacy", jobs)
    if not (RAW / "chainlink.json").exists():
        url = "https://reference-data-directory.vercel.app/feeds-mainnet.json"
        save(
            RAW / "chainlink.json",
            dict(
                url=url,
                entries=[
                    x
                    for x in requests.get(url, timeout=15).json()
                    if x["name"] == "ETH / USD"
                ],
            ),
        )


if __name__ == "__main__":
    initial()
