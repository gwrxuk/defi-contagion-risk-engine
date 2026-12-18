import argparse, json, os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("snapshot")
    p.add_argument("--mode", choices=["fixture", "live"], required=True)
    q = sub.add_parser("stress")
    q.add_argument("--snapshot", type=Path, required=True)
    for x in [p, q]:
        x.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    if a.cmd == "stress":
        from .report import write

        write(json.loads(a.snapshot.read_text()), a.out)
        return
    if a.mode == "fixture":
        data = json.loads(Path("fixtures/snapshot.json").read_text())
    else:
        from .adapters.aave import snapshot, PUBLIC

        data = snapshot(os.getenv("ETH_RPC_URL", PUBLIC))
    a.out.parent.mkdir(exist_ok=True, parents=True)
    a.out.write_text(json.dumps(data, indent=2, default=str) + "\n")


if __name__ == "__main__":
    main()
