from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, UTC
from dataclasses import asdict
from functools import lru_cache
from ..models import Observation, D
from .dex import curve_requests, CURVE
from .ethena import S, U, requests

P = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
O = "0x54586bE62E3c3580375aE3723C145253060Ca0C2"
C = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48"
PUBLIC = "https://ethereum-rpc.publicnode.com"


def tokens(n, decimals):
    return D(n) / 10**decimals


def config(n):
    return dict(
        ltv_bp=n & 65535,
        lt_bp=n >> 16 & 65535,
        bonus_factor_bp=n >> 32 & 65535,
        decimals=n >> 48 & 255,
        active=bool(n >> 56 & 1),
        frozen=bool(n >> 57 & 1),
        borrow=bool(n >> 58 & 1),
        paused=bool(n >> 60 & 1),
        borrow_cap=n >> 80 & (2**36 - 1),
        supply_cap=n >> 116 & (2**36 - 1),
    )


class RPC:
    def __init__(self, url):
        from web3 import Web3

        self.w = Web3(
            Web3.HTTPProvider(
                url, request_kwargs={"timeout": 7}, exception_retry_configuration=None
            )
        )
        self.url = PUBLIC if url == PUBLIC else "https://etherscan.io"

    def head(self):
        b = self.w.eth.get_block("latest")
        return self.w.eth.chain_id, b.number, b.timestamp

    @lru_cache(maxsize=256)
    def call(self, chain, block, address, sig, args, out):
        w = self.w
        types = sig.split("(")[1][:-1]
        data = w.keccak(text=sig)[:4] + w.codec.encode(
            types.split(",") if types else [], args
        )
        for attempt in range(2):
            try:
                raw = w.eth.call(
                    {"to": w.to_checksum_address(address), "data": data},
                    block_identifier=block,
                )
                return w.codec.decode([out], raw)[0]
            except Exception:
                if attempt:
                    raise


def snapshot(url=None, rpc=None):
    warnings = ["No verified end-to-end sUSDe execution. Live allocation unavailable."]
    obs = {}
    result = dict(
        mode="live",
        warnings=warnings,
        observations=obs,
        quote=None,
        feasibility="unavailable",
        retrieved=datetime.now(UTC).isoformat(),
    )
    try:
        rpc = rpc or RPC(url)
        chain, b, ts = rpc.head()
        if chain != 1:
            raise ValueError()
        stamp = datetime.fromtimestamp(ts, UTC).isoformat()
        result.update(asof=stamp, block=b, chain=chain)
        age = datetime.now(UTC).timestamp() - ts
        if not 0 <= age <= 900:
            warnings.append("Stale or future block. Do not trade.")
    except Exception:
        warnings.append("Ethereum RPC or dependency unavailable")
        return result

    def batch(jobs):
        def fetch(job):
            k, a, f, args, out, units = job
            try:
                value = rpc.call(chain, b, a, f, tuple(args), out)
                source = (
                    rpc.url
                    if rpc.url == PUBLIC
                    else f"https://etherscan.io/address/{a}#readContract"
                )
                return k, dict(
                    asdict(Observation(chain, b, stamp, a, source, units, value)),
                    method=f,
                    args=args,
                )
            except Exception:
                return k, None

        with ThreadPoolExecutor(5) as pool:
            for k, v in pool.map(fetch, jobs):
                if v:
                    obs[k] = v
                else:
                    warnings.append(k + " unavailable")

    jobs = (
        requests()
        + curve_requests()
        + [
            ("base", O, "BASE_CURRENCY_UNIT()", [], "uint256", "units per USD"),
            ("label", P, "getEModeCategoryLabel(uint8)", [2], "string", "text"),
            (
                "emode",
                P,
                "getEModeCategoryCollateralConfig(uint8)",
                [2],
                "(uint16,uint16,uint16)",
                "LTV LT bonus factor bp",
            ),
        ]
    )
    for field in ["Collateral", "Borrowable", "Ltvzero"]:
        jobs.append(
            (
                field,
                P,
                "getEModeCategory" + field + "Bitmap(uint8)",
                [2],
                "uint128",
                "reserve bitmap",
            )
        )
    legacy = "(uint256,uint128,uint128,uint128,uint128,uint128,uint40,uint16,address,address,address,address,uint128,uint128,uint128)"
    for name, a in [("share", S), ("debt", C), ("USDe", U)]:
        jobs.extend(
            [
                (
                    name + "Price",
                    O,
                    "getAssetPrice(address)",
                    [a],
                    "uint256",
                    "oracle base units",
                ),
                (
                    name + "Source",
                    O,
                    "getSourceOfAsset(address)",
                    [a],
                    "address",
                    "address",
                ),
            ]
        )
        if a != U:
            jobs.append(
                (
                    name,
                    P,
                    "getReserveData(address)",
                    [a],
                    legacy,
                    "Aave ReserveDataLegacy raw",
                )
            )
    batch(jobs)

    def val(k):
        return obs[k]["value"]

    batch(
        [
            (
                k + "Description",
                val(k + "Source"),
                "description()",
                [],
                "string",
                "text",
            )
            for k in ["share", "debt", "USDe"]
            if k + "Source" in obs
        ]
    )
    if "share" in obs and "debt" in obs:
        batch(
            [
                (
                    "supplied",
                    val("share")[8],
                    "totalSupply()",
                    [],
                    "uint256",
                    "aToken wei",
                ),
                (
                    "borrowed",
                    val("debt")[10],
                    "totalSupply()",
                    [],
                    "uint256",
                    "variable debt micro USDC",
                ),
                (
                    "available",
                    C,
                    "balanceOf(address)",
                    [val("debt")[8]],
                    "uint256",
                    "micro USDC",
                ),
            ]
        )
    if (
        all(k in obs for k in ("coin0", "coin1"))
        and val("coin0").lower() == U.lower()
        and val("coin1").lower() == C.lower()
    ):
        result["quote"] = {
            "venue": CURVE,
            "leg": "USDe to USDC only, indicative",
            "points": {k[2:]: tokens(val(k), 6) for k in obs if k.startswith("dy")},
        }
        if not result["quote"]["points"]:
            result["quote"] = None
    if not result["quote"]:
        warnings.append("Curve leg unavailable")
    for k in ("share", "debt"):
        if k in obs:
            result[k] = config(val(k)[0])
    try:
        a, d = result["share"], result["debt"]
        i, j = val("share")[7], val("debt")[7]
        result["pair_enabled"] = bool(
            val("Collateral") >> i & 1
            and val("Borrowable") >> j & 1
            and not val("Ltvzero") >> i & 1
            and d["borrow"]
            and all(x["active"] and not x["paused"] and not x["frozen"] for x in [a, d])
        )
        ltv = val("emode")[0]
        ratio = D(8400) * val("debtPrice") / val("base")
        result["feasibility"] = (
            "hypothetical, headroom and route unverified"
            if result["pair_enabled"] and ratio <= ltv
            else "reject at assumed oracle gross"
        )
        if all(k in obs for k in ["supplied", "borrowed", "available", "sharePrice"]):
            need = D(5000000) * val("base") / val("sharePrice")
            room = a["supply_cap"] - tokens(val("supplied"), 18)
            borrow_room = d["borrow_cap"] - tokens(val("borrowed"), 6)
            result["screen"] = dict(
                shares_needed=need,
                share_room=room,
                borrow_room=borrow_room,
                USDC_cash=tokens(val("available"), 6),
            )
            if (
                (a["supply_cap"] and room < need)
                or (d["borrow_cap"] and borrow_room < 4000000)
                or tokens(val("available"), 6) < 4000000
            ):
                result["feasibility"] = "reject on capacity"
            elif result["feasibility"].startswith("hypothetical"):
                result["feasibility"] = "hypothetical, passes preliminary screen only"
        if not 0 <= age <= 900:
            result["feasibility"] = "stale, unavailable"
    except KeyError:
        warnings.append("Incomplete pair validation")
    return result
