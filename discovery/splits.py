from .quotes import *

if __name__ == "__main__":
    for fee in [500, 3000]:
        for i in range(0, 20, 5):
            batch(
                "refine" + str(fee) + "-" + str(i),
                {
                    str(n): quote("WETH", fee, n)
                    for n in range(5 + 10 * i, 55 + 10 * i, 10)
                },
            )
