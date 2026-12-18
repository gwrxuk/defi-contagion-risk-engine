from collect import *

WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"


def rate(ts):
    h = block(ts)
    b = h["number"]
    v = json.loads((ROOT / f"{int(b,16)}.state").read_text())["decoded"]
    f = "borrowRateView((address,address,address,address,uint256),(uint128,uint128,uint128,uint128,uint128,uint128))"
    jobs = dict(
        rate=(v["params"][3], f, [v["params"], v["market"]], "uint256"),
        eth=(O, "getAssetPrice(address)", [WETH], "uint256"),
        debtCash=(C, "balanceOf(address)", [v["usd"][8]], "uint256"),
        base=(O, "BASE_CURRENCY_UNIT()", [], "uint256"),
    )
    for k in [
        "BASE_VAULT",
        "QUOTE_VAULT",
        "BASE_FEED_1",
        "BASE_FEED_2",
        "QUOTE_FEED_1",
        "QUOTE_FEED_2",
    ]:
        jobs[k] = (MO, k + "()", [], "address")
    r = call(b, "rate", jobs)
    if ts == E:
        print(r, flush=True)
    assert r["rate"] and r["eth"]


if __name__ == "__main__":
    for t in [E] + SLOTS:
        try:
            rate(t)
        except Exception as e:
            print(t, repr(e)[:120], flush=True)
        time.sleep(0.35)
