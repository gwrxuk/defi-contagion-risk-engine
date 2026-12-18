from .resolve import *


def quote(k, fee, n):
    decimals = 8 if k == "WBTC" else 18
    return (
        Q,
        "quoteExactInputSingle((address,address,uint256,uint24,uint160))",
        [(TOK[k], C, n * 10**decimals, fee, 0)],
        "(uint256,uint160,uint32,uint256)",
    )


def collect():
    v = vals("roots")
    for k in TOK:
        for fee in (100, 500, 3000, 10000):
            if v[k + str(fee)] == ZERO:
                continue
            sizes = {
                "WETH": [10, 20, 50, 100, 200, 500, 1000],
                "WBTC": [1, 2, 5, 10],
                "wstETH": [10, 20, 100, 200],
                "sUSDe": [10000, 20000, 100000, 200000],
            }[k]
            if k == "WETH" and fee in (500, 3000):
                sizes = sorted(set(sizes + list(range(10, 201, 10))))
            for i in range(0, len(sizes), 5):
                name = k + str(fee) + "-" + str(i)
                try:
                    batch(
                        "dex-" + name,
                        {str(n): quote(k, fee, n) for n in sizes[i : i + 5]},
                    )
                except RuntimeError:
                    print("failed", name)


if __name__ == "__main__":
    collect()
