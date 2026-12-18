from .extra import *


def collect():
    jobs = {}
    for p in sorted(RAW.glob("code-*.json")):
        code = read(p)["response"]["result"]
        if code.startswith("0x363d3d373d3d3d363d73"):
            a = p.stem[5:]
            for k in (
                "primaryOracle",
                "backupOracle",
                "currentOracle",
                "isPrimary",
                "isBackup",
            ):
                jobs[a + "/" + k] = (
                    a,
                    k + "()",
                    [],
                    "address" if k.endswith("Oracle") else "bool",
                )
    for k in ["WETH", "WBTC", "wstETH"]:
        jobs[k] = (
            vals("follow")["assetList"],
            "getAssetInfo(uint8)",
            [vals("roots")[k + "com"][0]],
            "(uint8,address,address,uint64,uint64,uint64,uint64,uint128)",
        )
    v = batch("clones", jobs)
    adds = sorted({x for x in v.values() if isinstance(x, str) and x != ZERO})
    fetch(adds)
    for depth in range(4):
        jobs = {}
        for a in adds:
            for f in abi(a).get("abi", []):
                if (
                    f["type"] == "function"
                    and f["stateMutability"] == "view"
                    and not f["inputs"]
                    and (f["outputs"][0]["type"] == "address" or f["name"] in MARKS)
                ):
                    if f["name"] in [
                        "owner",
                        "accessController",
                        "manager",
                        "proposedAggregator",
                        "getLinkToken",
                        "getBillingAccessController",
                        "getRequesterAccessController",
                        "getValidatorConfig",
                    ]:
                        continue
                    jobs[a + "/" + f["name"]] = (a, f["name"] + "()", [], types(f))
        if not jobs:
            break
        v = batch("nested" + str(depth), jobs)
        adds = sorted(
            {
                x
                for x in v.values()
                if isinstance(x, str) and x.startswith("0x") and x != ZERO
            }
        )
        fetch(adds)


if __name__ == "__main__":
    collect()
