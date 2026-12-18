from collect import *


def validate(log):
    b = int(log["blockNumber"], 16)
    user = "0x" + log["topics"][3][-40:]
    debt = "0x" + log["topics"][2][-40:]
    tx = log["transactionHash"]
    path = ROOT / f"{tx}.receipt"
    if not path.exists():
        url, r = rpc("eth_getTransactionReceipt", [tx])
        assert r["blockHash"] == log["blockHash"] and r["status"] == "0x1"
        save(path, dict(url=url, result=r))
    for n in [b - 1, b]:
        v = call(
            hex(n),
            user,
            dict(
                account=(
                    P,
                    "getUserAccountData(address)",
                    [user],
                    "(uint256,uint256,uint256,uint256,uint256,uint256)",
                ),
                mode=(P, "getUserEMode(address)", [user], "uint256"),
                stamp=(MC, "getCurrentBlockTimestamp()", [], "uint256"),
                share=(O, "getAssetPrice(address)", [S], "uint256"),
                debt=(O, "getAssetPrice(address)", [debt], "uint256"),
                unit=(debt, "decimals()", [], "uint8"),
                symbol=(debt, "symbol()", [], "string"),
            ),
        )
        print(n, v, flush=True)


if __name__ == "__main__":
    for p in ROOT.glob("aave-*.logs"):
        for log in json.loads(p.read_text())["result"]:
            validate(log)
