from decimal import Decimal as D


def quote(size, left, s, share=D(1)):
    """First half at touch, second half 4% worse. Depth in opening USD."""
    filled = min(left, size)
    impact = max(D(0), filled - max(D(0), left - s.depth / 2)) * D(".04")
    gross = (filled - impact) * share * (1 - s.discount)
    return filled, gross * (1 - s.fee), impact * share * (1 - s.discount), gross * s.fee


CURVE = "0x02950460E2b9529D0E00284A5fA2d7bDF3fA4d72"


def curve_requests():
    return [
        ("coin" + str(i), CURVE, "coins(uint256)", [i], "address", "address")
        for i in (0, 1)
    ] + [
        (
            "dy" + str(n),
            CURVE,
            "get_dy(int128,int128,uint256)",
            [0, 1, n * 10**18],
            "uint256",
            "USDC micro / " + str(n) + " USDe",
        )
        for n in (10000, 500000, 1000000, 5000000)
    ]
