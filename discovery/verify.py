"""Replay encoded ABI calls against frozen response bytes without network access."""

import json
from .capture import ABI, ROOT, RAW, B, MC, pack, read, decode, encode, Web3


def audit():
    total = successful = 0
    for p in sorted((ROOT / "decoded").glob("*.json")):
        saved = read(RAW / p.name)
        tx, b = saved["request"]["params"]
        assert (
            saved["request"]["method"] == "eth_call" and b == hex(B) and tx["to"] == MC
        )
        data = bytes.fromhex(tx["data"][2:])
        assert data[:4] == Web3.keccak(text="aggregate3((address,bool,bytes)[])")[:4]
        calls = decode(["(address,bool,bytes)[]"], data[4:])[0]
        out = decode(
            ["(bool,bytes)[]"], bytes.fromhex(saved["response"]["result"][2:])
        )[0]
        for row, (a, allow, raw), (ok, result) in zip(
            read(p).values(), calls, out, strict=True
        ):
            total += 1
            args = [
                (
                    bytes.fromhex(x[2:])
                    if isinstance(x, str) and x.startswith("0x") and len(x) == 66
                    else x
                )
                for x in row["args"]
            ]
            assert (
                a == row["address"] and allow and pack(row["function"], args) == raw
            ), (p, a)
            val = decode([row["output"]], result)[0] if ok and result else None
            assert json.loads(json.dumps(val)) == row["value"], (p, a)
            successful += int(val is not None)
    for p in RAW.glob("constructor-*"):
        meta = read(p)
        params = meta["decoded_constructor_args"]
        assert meta["is_verified"]
        raw = bytes.fromhex(meta["constructor_args"].removeprefix("0x"))
        values = decode([d["type"] for v, d in params], raw)
        assert all(
            str(x).lower() == str(v).lower()
            for x, (v, d) in zip(values, params, strict=True)
        )
    print(
        f"{successful}/{total} decoded calls, including repeat reads. All calldata and results match."
    )


if __name__ == "__main__":
    audit()
