from .extra import *


def follow():
    jobs = {
        "assetList": (COM, "assetList()", [], "address"),
        "addresses": (P, "ADDRESSES_PROVIDER()", [], "address"),
    }
    info = vals("more")
    for f in (100, 500, 3000):
        abi(info[str(f)])
    for a, n in sorted(addresses().items()):
        if n == "ERC1967Proxy":
            impl = (
                "0x"
                + rpc(
                    "impl-" + a,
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
            abi(impl)
            for k in [
                "api3ServerV1",
                "api3ServerV1OevExtension",
                "dappId",
                "dapiName",
                "latestAnswer",
            ]:
                jobs[a + "/" + k] = (
                    a,
                    k + "()",
                    [],
                    "address" if k.startswith("api") else "uint256",
                )
        if n == "WstETHApi3ReaderProxyV1":
            jobs[a + "/WST_ETH"] = (a, "WST_ETH()", [], "address")
        if a.startswith("0x86392"):
            jobs[a + "/aggregator"] = (a, "aggregator()", [], "address")
            jobs[a + "/latestAnswer"] = (a, "latestAnswer()", [], "int256")
    for k in ["WETH", "WBTC", "wstETH"]:
        jobs[k + "supply"] = (
            COM,
            "totalsCollateral(address)",
            [TOK[k]],
            "(uint128,uint128)",
        )
    v = batch("follow", jobs)
    fetch(sorted({x for x in v.values() if isinstance(x, str) and x != ZERO}))
    jobs = {"aaveOracle": (v["addresses"], "getPriceOracle()", [], "address")}
    for k in ("WETH", "WBTC", "wstETH"):
        jobs[k] = (
            v["assetList"],
            "getAssetInfoByAddress(address)",
            [TOK[k]],
            "(uint8,address,address,uint64,uint64,uint64,uint64,uint128)",
        )
    for k, x in v.items():
        if k.endswith("/dapiName") and x:
            jobs[k] = (
                v[k[:42] + "/api3ServerV1"],
                "dapiNameHashToDataFeedId(bytes32)",
                [Web3.keccak(x.to_bytes(32, "big"))],
                "uint256",
            )
    batch("endpoints", jobs)
    for f in RAW.glob("code-*.json"):
        code = read(f)["response"]["result"]
        if code.startswith("0x363d3d373d3d3d363d73"):
            impl = "0x" + code[22:62]
            print(impl, abi(impl).get("name"))
            break


if __name__ == "__main__":
    follow()
