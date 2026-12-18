"""Archive-only capture. Run from project root. No transaction submission."""

import json, sys, time, requests
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from web3 import Web3
from eth_abi import encode, decode
from defi_risk.adapters.aave import P, O, C, S

ROOT = Path("historical/raw")
URLS = [
    "https://eth.drpc.org",
    "https://eth.merkle.io",
    "https://eth-mainnet.public.blastapi.io",
]
MC = "0xcA11bde05977b3631167028862bE2a173976CA11"
M = "0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb"
ID = bytes.fromhex("85c7f4374f3a403b36d54cc284983b2b02bbd8581ee0f3c36494447b87d9fcab")
MO = "0x873CD44b860DEDFe139f93e12A4AcCa0926Ffb87"
X = "0x57064F49Ad7123C92560882a45518374ad982e85"
Y = "0x4DEcE678ceceb27446b35C672dC7d61F30bAD69E"
Z = "0x167478921b907422F8E88B43C4Af2B8BEa278d3A"
SD = "0x83F20F44975D03b1b09e64809B757c47f942BEeA"
TRI = "0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7"
LOT = 25000
E = 1760130000
OFFSETS = [-1440, -60, -15, *range(0, 181, 15), 240, 720, 1440, 1620, 2880]
SLOTS = [E + 60 * i - 86400 * d for d in (0, 7, 14) for i in OFFSETS]


def rpc(method, params):
    for url in URLS:
        try:
            r = requests.post(
                url,
                json=dict(jsonrpc="2.0", id=1, method=method, params=params),
                timeout=14,
            ).json()
            if r.get("result") is not None:
                return url, r["result"]
            err = str(r)[:160]
        except Exception as e:
            err = type(e).__name__
    raise RuntimeError((method, err))


def save(path, obj):
    path.write_text(json.dumps(obj, separators=(",", ":")))


def block(ts):
    path = ROOT / f"{ts}.block"
    if path.exists():
        return json.loads(path.read_text())
    guess = 23549869 + int((ts - E) / 12.07)
    for _ in range(7):
        url, h = rpc("eth_getBlockByNumber", [hex(guess), False])
        diff = ts - int(h["timestamp"], 16)
        if 0 <= diff < 12:
            obj = {
                "url": url,
                **{
                    k: h[k]
                    for k in [
                        "number",
                        "hash",
                        "timestamp",
                        "baseFeePerGas",
                        "stateRoot",
                    ]
                },
            }
            save(path, obj)
            return obj
        guess += diff // 12
    raise ValueError(ts)


def sig(f):
    return Web3.keccak(text=f)[:4]


def call(b, tag, jobs):
    path = ROOT / f"{int(b,16)}.{tag}"
    if path.exists():
        return json.loads(path.read_text())["decoded"]
    calls = []
    for name, (a, f, args, out) in jobs.items():
        t = f.split("(", 1)[1][:-1]
        calls.append(
            (
                a,
                True,
                sig(f)
                + encode(
                    (
                        [part + ")" for part in t[:-1].split("),")]
                        if t.startswith("(")
                        else t.split(",") if t else []
                    ),
                    args,
                ),
            )
        )
    data = sig("aggregate3((address,bool,bytes)[])") + encode(
        ["(address,bool,bytes)[]"], [calls]
    )
    params = [{"to": MC, "data": "0x" + data.hex()}, b]
    url, res = rpc("eth_call", params)
    values = decode(["(bool,bytes)[]"], bytes.fromhex(res[2:]))[0]
    decoded = {
        k: decode([jobs[k][3]], raw)[0] if ok and raw else None
        for k, (ok, raw) in zip(jobs, values)
    }
    save(path, dict(url=url, params=params, result=res, decoded=decoded))
    return decoded


def quote(a, i, j, n):
    return a, "get_dy(int128,int128,uint256)", [i, j, n], "uint256"


def sample(ts):
    h = block(ts)
    b = h["number"]
    legacy = "(uint256,uint128,uint128,uint128,uint128,uint128,uint40,uint16,address,address,address,address,uint128,uint128,uint128)"
    jobs = dict(
        chain=(MC, "getChainId()", [], "uint256"),
        clock=(MC, "getCurrentBlockTimestamp()", [], "uint256"),
        emode=(
            P,
            "getEModeCategoryCollateralConfig(uint8)",
            [2],
            "(uint16,uint16,uint16)",
        ),
        params=(
            M,
            "idToMarketParams(bytes32)",
            [ID],
            "(address,address,address,address,uint256)",
        ),
        market=(
            M,
            "market(bytes32)",
            [ID],
            "(uint128,uint128,uint128,uint128,uint128,uint128)",
        ),
        morph=(MO, "price()", [], "uint256"),
        conversion=(S, "convertToAssets(uint256)", [10**18], "uint256"),
        cooldown=(S, "cooldownDuration()", [], "uint24"),
        asset=(SD, "asset()", [], "address"),
        debtIndex=(P, "getReserveNormalizedVariableDebt(address)", [C], "uint256"),
        shareCash=(
            S,
            "balanceOf(address)",
            ["0x4579a27aF00A62C0EB156349f31B345c08386419"],
            "uint256",
        ),
        supply=(
            "0x4579a27aF00A62C0EB156349f31B345c08386419",
            "totalSupply()",
            [],
            "uint256",
        ),
    )
    for k in ["Collateral", "Borrowable", "Ltvzero"]:
        jobs[k] = (P, "getEModeCategory" + k + "Bitmap(uint8)", [2], "uint128")
    for k, a in [("share", S), ("usd", C)]:
        jobs[k] = (P, "getReserveData(address)", [a], legacy)
        jobs[k + "Price"] = (O, "getAssetPrice(address)", [a], "uint256")
        jobs[k + "Source"] = (O, "getSourceOfAsset(address)", [a], "address")
    for k, a in [("x", X), ("y", Y), ("z", Z), ("tri", TRI)]:
        for i in range(2):
            jobs[k + str(i)] = (a, "coins(uint256)", [i], "address")
            jobs[k + "bal" + str(i)] = (a, "balances(uint256)", [i], "uint256")
    for i in range(1, 9):
        for k, a in [("x", X), ("z", Z)]:
            jobs[k + str(i) + "q"] = quote(a, 1, 0, i * LOT * 10**18)
    v = call(b, "state", jobs)
    if ts == E:
        print(v, flush=True)
    assert v["clock"] == int(h["timestamp"], 16) and v["chain"] == 1
    jobs = {}
    for i in range(1, 9):
        jobs["y" + str(i)] = quote(Y, 1, 0, v[f"x{i}q"])
        jobs["d" + str(i)] = (SD, "previewRedeem(uint256)", [v[f"z{i}q"]], "uint256")
    w = call(b, "middle", jobs)
    u = call(
        b,
        "end",
        {"tri" + str(i): quote(TRI, 0, 1, w["d" + str(i)]) for i in range(1, 9)},
    )
    print(ts, b, w["y1"], u["tri1"], flush=True)


def safe(ts):
    try:
        sample(ts)
    except Exception as e:
        print(ts, repr(e)[:250], flush=True)


if __name__ == "__main__":
    with ThreadPoolExecutor(1) as ex:
        list(ex.map(safe, SLOTS if "all" in sys.argv else [E]))
