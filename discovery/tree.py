from .resolve import *

LINKS = "BASE_FEED_1 BASE_FEED_2 QUOTE_FEED_1 QUOTE_FEED_2 BASE_VAULT QUOTE_VAULT VAULT BASE_TO_USD_AGGREGATOR RATIO_PROVIDER ASSET_TO_USD_AGGREGATOR aggregator BTCToUSDPriceFeed WBTCToBTCPriceFeed ASSET_TO_PEG PEG_TO_BASE assetToBaseAggregator marketAggregator ratioProvider stETH asset primaryAggregator secondaryAggregator i_aggregator".split()
MARKS = [
    "price",
    "latestAnswer",
    "latestRoundData",
    "typeAndVersion",
    "description",
    "decimals",
    "getRatio",
    "isCapped",
    "getMaxRatioGrowthPerSecond",
    "getSnapshotRatio",
    "getSnapshotTimestamp",
    "BASE_VAULT_CONVERSION_SAMPLE",
    "SCALE_FACTOR",
    "customPrice",
]


def types(f):
    return (
        "(" + ",".join(x["type"] for x in f["outputs"]) + ")"
        if len(f["outputs"]) > 1
        else f["outputs"][0]["type"]
    )


def discover():
    v = vals("roots")
    jobs = {
        "implementation": (V2, "comptrollerImplementation()", [], "address"),
        "mode": (
            P,
            "getEModeCategoryCollateralConfig(uint8)",
            [2],
            "(uint16,uint16,uint16)",
        ),
        "coll": (P, "getEModeCategoryCollateralBitmap(uint8)", [2], "uint128"),
        "debt": (P, "getEModeCategoryBorrowableBitmap(uint8)", [2], "uint128"),
        "ltvzero": (P, "getEModeCategoryLtvzeroBitmap(uint8)", [2], "uint128"),
    }
    for a, s in vals("legacy").items():
        if s in ("cETH", "cUSDC", "cWBTC"):
            for fn, t in [
                ("borrowGuardianPaused", "bool"),
                ("mintGuardianPaused", "bool"),
                ("borrowCaps", "uint256"),
            ]:
                jobs[a + fn] = (V2, fn + "(address)", [a], t)
            jobs[a] = (
                v["oracle"],
                "getConfig(address)",
                [a],
                "(uint8,address,uint256)",
            )
            jobs[a + "underlying"] = (a, "underlying()", [], "address")
    for k, a in {**TOK, "USDC": C}.items():
        jobs[k + "data"] = (
            P,
            "getReserveData(address)",
            [a],
            "(uint256,uint128,uint128,uint128,uint128,uint128,uint40,uint16,address,address,address,address,uint128,uint128,uint128)",
        )
    for k in TOK:
        for fee in (100, 500, 3000, 10000):
            name = k + str(fee)
            if v[name] != ZERO:
                for f, t in [
                    ("token0", "address"),
                    ("token1", "address"),
                    ("liquidity", "uint128"),
                    ("factory", "address"),
                    ("fee", "uint24"),
                ]:
                    jobs[name + f] = (v[name], f + "()", [], t)
    info = batch("checks", jobs)
    for a in (P, COM, C):
        impl = (
            "0x"
            + rpc(
                "impl-" + a.lower(),
                "eth_getStorageAt",
                [
                    a,
                    hex(
                        int.from_bytes(
                            Web3.keccak(text="eip1967.proxy.implementation"), "big"
                        )
                        - 1
                    ),
                    hex(B),
                ],
            )[-40:]
        )
        if impl != ZERO:
            abi(impl)
    abi(info["implementation"])
    todo = set(seeds()) | {
        x[1] for k, x in info.items() if k.startswith("0x") and len(k) == 42
    }
    seen = set()
    for level in range(7):
        addresses = sorted(todo - seen - {ZERO})
        if not addresses:
            break
        seen.update(addresses)
        fetch(addresses)
        jobs = {}
        for a in addresses:
            fs = abi(a).get("abi", [])
            for f in fs:
                if (
                    f["type"] != "function"
                    or f["inputs"]
                    or f["name"] not in LINKS + MARKS
                ):
                    continue
                jobs[a + "/" + f["name"]] = (a, f["name"] + "()", [], types(f))
            if not fs:
                for k in LINKS[:7] + ["price", "aggregator"]:
                    jobs[a + "/" + k] = (
                        a,
                        k + "()",
                        [],
                        "uint256" if k == "price" else "address",
                    )
        for i in range(0, len(jobs), 70):
            values = batch(
                "layer%d-%d" % (level, i), dict(list(jobs.items())[i : i + 70])
            )
            todo.update(v for k, v in values.items() if k.split("/")[1] in LINKS and v)


if __name__ == "__main__":
    discover()
