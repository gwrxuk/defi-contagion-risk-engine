from collect import *

if __name__ == "__main__":
    for a in [X, Z]:
        logs = [
            x
            for f in ROOT.glob("swaps-*.logs")
            for x in json.loads(f.read_text())["result"]
            if x["address"] == a.lower()
            and E <= int(x["blockTimestamp"], 16) <= E + 10800
            and int(x["data"][2:66], 16) == 1
        ]
        print(a, len(logs))
        for x in sorted(logs, key=lambda x: int(x["blockNumber"], 16))[:3]:
            n = int(x["blockNumber"], 16)
            dx = int(x["data"][66:130], 16)
            dy = int(x["data"][194:258], 16)
            q = call(hex(n - 1), "swap" + x["logIndex"], dict(out=quote(a, 1, 0, dx)))[
                "out"
            ]
            print(n, dx, dy, q, 10000 * (dy / q - 1))
    URLS[:] = [
        "https://ethereum-rpc.publicnode.com",
        "https://ethereum.public.blockpi.network/v1/rpc/public",
    ]
    h = block(E + 1800)
    url, v = rpc("eth_getBlockByNumber", [h["number"], False])
    assert v["baseFeePerGas"] == h["baseFeePerGas"] and v["hash"] == h["hash"]
    save(
        ROOT / "peak.check",
        dict(
            url=url,
            block={k: v[k] for k in ["hash", "timestamp", "number", "baseFeePerGas"]},
        ),
    )
