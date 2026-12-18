from .extra import *

if __name__ == "__main__":
    code = rpc("code-" + Y.lower(), "eth_getCode", [Y, hex(B)])
    print(code[:120], flush=True)
    if code.startswith("0x363d3d373d3d3d363d73"):
        abi("0x" + code[22:62])
    for e in read(RAW / "chainlink.json")["entries"]:
        if not e.get("secondaryProxyAddress"):
            continue
        a = e["contractAddress"].lower()
        path = RAW / ("constructor-" + a + ".json")
        if not path.exists():
            d = requests.get(
                "https://eth.blockscout.com/api/v2/smart-contracts/" + a, timeout=15
            ).json()
            save(
                path,
                {
                    k: d[k]
                    for k in [
                        "is_verified",
                        "name",
                        "constructor_args",
                        "decoded_constructor_args",
                    ]
                },
            )
    fetch(vals("roots")["getAllMarkets"])
