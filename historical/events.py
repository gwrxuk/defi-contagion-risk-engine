from collect import *

URLS[:] = [
    "https://ethereum-rpc.publicnode.com",
    "https://ethereum.public.blockpi.network/v1/rpc/public",
    "https://eth.drpc.org",
]


def topic(s):
    return "0x" + Web3.keccak(text=s).hex()


def addr(s):
    return "0x" + s[2:].lower().zfill(64)


events = {
    "aave": (
        P,
        [
            topic(
                "LiquidationCall(address,address,address,uint256,uint256,address,bool)"
            ),
            addr(S),
        ],
    ),
    "morpho": (
        M,
        [
            topic(
                "Liquidate(bytes32,address,address,uint256,uint256,uint256,uint256,uint256)"
            ),
            "0x" + ID.hex(),
        ],
    ),
    "swaps": (
        [X, Y, Z, TRI],
        [topic("TokenExchange(address,int128,uint256,int128,uint256)")],
    ),
    "other": (
        P,
        [
            topic(
                "LiquidationCall(address,address,address,uint256,uint256,address,bool)"
            )
        ],
    ),
}


def logs(name, start, end):
    path = ROOT / f"{name}-{start}-{end}.logs"
    if path.exists():
        return
    a, t = events[name]
    q = dict(address=a, topics=t, fromBlock=hex(start), toBlock=hex(end))
    try:
        url, r = rpc("eth_getLogs", [q])
    except Exception:
        if end - start < 500:
            raise
        mid = (start + end) // 2
        logs(name, start, mid)
        logs(name, mid + 1, end)
        return
    save(path, dict(url=url, query=q, result=r))
    print(name, start, end, len(r), flush=True)


if __name__ == "__main__":
    for k in events:
        try:
            for i in range(23543500, 23558000, 4000):
                logs(k, i, min(23557999, i + 3999))
        except Exception as e:
            print(k, e)
