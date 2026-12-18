from collect import *

for ts in [E, E - 7 * 86400, E - 14 * 86400]:
    print(
        call(
            block(ts)["number"],
            "tvl",
            {
                "crv": quote(Y, 1, 0, 10**18),
                "sd": (SD, "previewRedeem(uint256)", [10**18], "uint256"),
            },
        )
    )
for n in (23543500, 23557999):
    url, h = rpc("eth_getBlockByNumber", [hex(n), False])
    save(
        ROOT / f"{n}.boundary",
        {"url": url, **{k: h[k] for k in ["number", "hash", "timestamp"]}},
    )
