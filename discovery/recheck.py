"""Optional independent verification. No writes to the frozen dataset."""

import argparse
from .capture import RAW, read, URLS, requests


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--all",
        action="store_true",
        help="Reissue every frozen read-only Ethereum RPC request",
    )
    parser.add_argument("--provider", choices=URLS, default=URLS[0])
    args = parser.parse_args()
    paths = (
        sorted(RAW.glob("*.json"))
        if args.all
        else [RAW / "header.json", RAW / "crosscheck.json"]
    )
    checked = 0
    for p in paths:
        obj = read(p)
        if "request" not in obj:
            continue
        req = obj["request"]
        if req["method"] not in {
            "eth_call",
            "eth_getBlockByNumber",
            "eth_getCode",
            "eth_getStorageAt",
        }:
            raise ValueError(req["method"])
        fresh = requests.post(args.provider, json=req, timeout=25).json()
        if "result" not in fresh:
            raise RuntimeError((p.name, fresh.get("error")))
        expected = obj["response"]["result"]
        actual = fresh["result"]
        if req["method"] == "eth_getBlockByNumber":
            expected, actual = expected["hash"], actual["hash"]
        if expected != actual:
            raise ValueError(
                f"{p.name} differs. Inspect provider and EVM gas accounting before use."
            )
        checked += 1
    print(checked, "matching responses")


if __name__ == "__main__":
    main()
