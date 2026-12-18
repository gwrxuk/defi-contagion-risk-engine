from .capture import *


def vals(tag):
    return {k: v["value"] for k, v in read(ROOT / "decoded" / (tag + ".json")).items()}


def abi(a):
    a = a.lower()
    path = ABI / (a + ".json")
    if path.exists():
        return read(path)
    for url in [
        "https://eth.blockscout.com/api/v2/smart-contracts/" + a,
        "https://sourcify.dev/server/v2/contract/1/" + a + "?fields=abi",
    ]:
        try:
            r = requests.get(url, timeout=12).json()
            if r.get("abi") and (
                r.get("is_verified") or r.get("match") in ["match", "exact_match"]
            ):
                data = dict(
                    url=url,
                    name=r.get("name"),
                    abi=r["abi"],
                    match=r.get("match")
                    or ("verified" if r.get("is_verified") else None),
                )
                save(path, data)
                return data
        except (ValueError, requests.RequestException):
            pass
    return {}


def seeds():
    v = vals("roots")
    s = {v[k] for k in (*TOK, "USDC", "baseTokenPriceFeed", "oracle")}
    s.update(v[k + "com"][2] for k in TOK if v[k + "com"])
    s.update(val[2] for k, val in v.items() if k.startswith("0x") and len(k) == 66)
    for e in read(RAW / "chainlink.json")["entries"]:
        s.update(
            e.get(k, "").lower()
            for k in ["proxyAddress", "secondaryProxyAddress", "contractAddress"]
            if e.get(k)
        )
    return sorted(s - {ZERO})


def fetch(addrs):
    with ThreadPoolExecutor(5) as ex:
        for a, d in zip(addrs, ex.map(abi, addrs)):
            print(
                a[:9],
                d.get("name"),
                ",".join(
                    f["name"]
                    for f in d.get("abi", [])
                    if f["type"] == "function"
                    and f["outputs"]
                    and f["outputs"][0]["type"] == "address"
                ),
                flush=True,
            )


if __name__ == "__main__":
    fetch(
        seeds()
        + [MC, P, O, V2, COM, F, Q, M, *TOK.values(), C, vals("roots")["WETH500"]]
    )
