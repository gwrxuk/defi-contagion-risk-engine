from .extra import *


def proxies():
    jobs = {}
    for a, n in list(addresses().items()):
        if n == "ERC1967Proxy":
            impl = (
                "0x"
                + rpc(
                    "impl-" + a,
                    "eth_getStorageAt",
                    [
                        a,
                        hex(
                            int.from_bytes(
                                Web3.keccak(text="eip1967.proxy.implementation"), "big"
                            )
                            - 1
                        ),
                        hex(B),
                    ],
                )[-40:]
            )
            print(a, impl, abi(impl).get("name"))
    for a in seeds():
        if not (ABI / (a + ".json")).exists():
            code = rpc("code-" + a, "eth_getCode", [a, hex(B)])
            print(a, len(code), code[:115], flush=True)


if __name__ == "__main__":
    proxies()
