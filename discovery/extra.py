from .tree import *
from .quotes import quote
from historical.collect import X, Y, Z, SD, TRI


def addresses():
    return {f.stem: read(f)["name"] for f in ABI.glob("*.json")}


def more():
    v = vals("roots")
    # The same released collateral can enter a common pool. Use independent input sizes.
    jobs = {}
    for fee in (100, 500, 3000):
        jobs[str(fee)] = (
            F,
            "getPool(address,address,uint24)",
            [TOK["wstETH"], TOK["WETH"], fee],
            "address",
        )
    for a, n in addresses().items():
        if n == "WstETHPriceFeed":
            for f in ["stETHtoETHPriceFeed", "wstETH"]:
                jobs[a + "/" + f] = (a, f + "()", [], "address")
        if n == "ProductApi3ReaderProxyV1":
            for f in ["proxy1", "proxy2"]:
                jobs[a + "/" + f] = (a, f + "()", [], "address")
        if n == "AppProxyUpgradeable":
            jobs[a + "/implementation"] = (a, "implementation()", [], "address")
    for a in [X, Y, Z, TRI]:
        for i in [0, 1]:
            jobs[a + str(i)] = (a, "coins(uint256)", [i], "address")
    jobs["asset"] = (SD, "asset()", [], "address")
    jobs["conversion"] = (TOK["sUSDe"], "convertToAssets(uint256)", [10**18], "uint256")
    jobs["steth"] = (TOK["wstETH"], "stEthPerToken()", [], "uint256")
    for f in ["isSupplyPaused", "isWithdrawPaused", "isBorrowCollateralized"]:
        if f != "isBorrowCollateralized":
            jobs[f] = (COM, f + "()", [], "bool")
    for k in ["WETH", "WBTC", "wstETH", "USDC"]:
        a = v[k + "com"][2] if k != "USDC" else v["baseTokenPriceFeed"]
        jobs[k] = (COM, "getPrice(address)", [a], "uint256")
    info = batch("more", jobs)
    jobs = {}
    for a in [info["100"], info["500"], info["3000"]]:
        if a != ZERO:
            for f, t in [
                ("token0", "address"),
                ("token1", "address"),
                ("fee", "uint24"),
                ("factory", "address"),
            ]:
                jobs[a + f] = (a, f + "()", [], t)
    for dx in (10, 20, 100, 200):
        jobs["w" + str(dx)] = (
            Q,
            "quoteExactInputSingle((address,address,uint256,uint24,uint160))",
            [(TOK["wstETH"], TOK["WETH"], dx * 10**18, 100, 0)],
            "(uint256,uint160,uint32,uint256)",
        )
    for dx in (10000, 20000, 100000, 200000):
        for a, k in [(X, "x"), (Z, "z")]:
            jobs[k + str(dx)] = (
                a,
                "get_dy(int128,int128,uint256)",
                [1, 0, dx * 10**18],
                "uint256",
            )
    first = batch("first", jobs)
    jobs = {}
    for dx in (10, 20, 100, 200):
        if first["w" + str(dx)]:
            jobs["w" + str(dx)] = (
                Q,
                "quoteExactInputSingle((address,address,uint256,uint24,uint160))",
                [(TOK["WETH"], C, first["w" + str(dx)][0], 3000, 0)],
                "(uint256,uint160,uint32,uint256)",
            )
    for dx in (10000, 20000, 100000, 200000):
        jobs["x" + str(dx)] = (
            Y,
            "get_dy(int128,int128,uint256)",
            [1, 0, first["x" + str(dx)]],
            "uint256",
        )
        jobs["z" + str(dx)] = (
            SD,
            "previewRedeem(uint256)",
            [first["z" + str(dx)]],
            "uint256",
        )
    mid = batch("second", jobs)
    batch(
        "third",
        {
            "z"
            + str(dx): (
                TRI,
                "get_dy(int128,int128,uint256)",
                [0, 1, mid["z" + str(dx)]],
                "uint256",
            )
            for dx in (10000, 20000, 100000, 200000)
        },
    )
    ids = [
        k
        for k in v
        if k.startswith("0x") and len(k) == 66 and v[k][2].startswith("0x0f948")
    ]
    mid = ids[0]
    jobs = {
        "params": (
            M,
            "idToMarketParams(bytes32)",
            [bytes.fromhex(mid[2:])],
            "(address,address,address,address,uint256)",
        ),
        "com": (
            COM,
            "getAssetInfoByAddress(address)",
            [TOK["WETH"]],
            "(uint8,address,address,uint64,uint64,uint64,uint64,uint128)",
        ),
        "morpho": (v[mid][2], "BASE_FEED_1()", [], "address"),
        "price": (v[mid][2], "price()", [], "uint256"),
    }
    for a in seeds():
        if a.startswith(("0xc0053", "0xd8256", "0x5f4ec", "0x54243", "0x5147e")):
            jobs[a] = (a, "aggregator()", [], "address")
            jobs[a + "answer"] = (a, "latestAnswer()", [], "int256")
    for fee in (500, 3000):
        for dx in (100, 200):
            jobs[str(fee) + "-" + str(dx)] = quote("WETH", fee, dx)
    batch(
        "crosscheck",
        jobs,
        ["https://eth.merkle.io", "https://eth-mainnet.public.blastapi.io"],
    )
    fetch(
        [X, Y, Z, SD, TRI]
        + [x for k, x in info.items() if "/" in k and x != ZERO]
        + [
            v[k]
            for k in v
            if k[-1].isdigit()
            and k[0] != "0"
            and isinstance(v[k], str)
            and v[k] != ZERO
        ]
    )


if __name__ == "__main__":
    more()
