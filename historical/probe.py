import requests, concurrent.futures, json
from pathlib import Path

urls = [
    "https://" + x
    for x in [
        "ethereum-rpc.publicnode.com",
        "eth.llamarpc.com",
        "eth.drpc.org",
        "ethereum.public.blockpi.network/v1/rpc/public",
        "eth.merkle.io",
        "ethereum.publicnode.com",
        "eth-mainnet.public.blastapi.io",
        "ethereum.rpc.subquery.network/public",
        "1rpc.io/eth",
        "eth.api.onfinality.io/public",
        "rpc.flashbots.net",
        "ethereum.blockpi.network/v1/rpc/public",
        "eth-mainnet.g.alchemy.com/v2/demo",
        "ethereum.public.curie.radiumblock.co/http/mainnet",
        "eth.rpc.blxrbdn.com",
    ]
]


def probe(url):
    try:
        r = requests.post(
            url,
            json=dict(
                jsonrpc="2.0",
                id=1,
                method="eth_call",
                params=[
                    {
                        "to": "0x9D39A5DE30e57443BfF2A8307A4256c8797A3497",
                        "data": "0x35269315",
                    },
                    hex(23550000),
                ],
            ),
            timeout=9,
        )
        return url, r.text[:250]
    except Exception as e:
        return url, type(e).__name__


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(6) as ex:
        results = dict(ex.map(probe, urls))
        print(results)
        Path("historical/probe.json").write_text(json.dumps(results, indent=2))
