"""Offline ABI audit using the same signature builders as collection."""

import json
import collect
from collect import ROOT, SLOTS, decode, encode
from rates import rate


def offline(method, params):
    assert method == "eth_call"
    key = (params[1], params[0]["data"])
    return "offline", responses[key]


responses = {}
for path in ROOT.iterdir():
    if path.suffix in {".state", ".middle", ".end", ".rate", ".tvl"}:
        v = json.loads(path.read_text())
        responses[(v["params"][1], v["params"][0]["data"])] = v["result"]


def check(b, tag, jobs):
    v = json.loads((ROOT / f"{int(b,16)}.{tag}").read_text())
    params = v["params"]
    assert params[0]["to"] == collect.MC and params[1] == b
    raw = bytes.fromhex(params[0]["data"][2:])
    assert raw[:4] == collect.sig("aggregate3((address,bool,bytes)[])")
    calls = decode(["(address,bool,bytes)[]"], raw[4:])[0]
    outputs = decode(["(bool,bytes)[]"], bytes.fromhex(v["result"][2:]))[0]
    for (key, (address, f, args, out)), (a, _, data), (ok, res) in zip(
        jobs.items(), calls, outputs, strict=True
    ):
        t = f.split("(", 1)[1][:-1]
        types = (
            [part + ")" for part in t[:-1].split("),")]
            if t.startswith("(")
            else t.split(",") if t else []
        )
        assert a == address.lower() and data == collect.sig(f) + encode(types, args)
        actual = decode([out], res)[0] if ok and res else None
        assert json.loads(json.dumps(actual)) == v["decoded"][key]
    return v["decoded"]


if __name__ == "__main__":
    import rates

    collect.rpc = offline
    collect.call = rates.call = check
    for t in SLOTS:
        collect.sample(t)
        rate(t)
        if t in (collect.E, collect.E - 604800, collect.E - 1209600):
            check(
                collect.block(t)["number"],
                "tvl",
                {
                    "crv": collect.quote(collect.Y, 1, 0, 10**18),
                    "sd": (collect.SD, "previewRedeem(uint256)", [10**18], "uint256"),
                },
            )
    print("Verified ABI inputs and decoded outputs for", len(responses), "multicalls")
