S = "0x9D39A5DE30e57443BfF2A8307A4256c8797A3497"
U = "0x4c9EDD5852cd905f086C759E8383e09bff1E68B3"


def requests():
    return [
        (
            "conversion",
            S,
            "convertToAssets(uint256)",
            [10**18],
            "uint256",
            "USDe wei / share",
        ),
        ("cooldown", S, "cooldownDuration()", [], "uint24", "seconds"),
        ("underlying", S, "asset()", [], "address", "address"),
    ]
