# Oracle and pool discovery

[Findings](../outputs/discovery/report.md) · [Graph and quotes](../outputs/discovery/graph.json) · [Evidence checksums](sha256.json)

This is a cross-section at Ethereum block 26,653,421. It is separate from the October 2025 time series. The question is whether two independently governed lending markets read the same deployed contract and can sell through the same pool. Two integrations using the same vendor are insufficient evidence.

## Reproduce

From the repository root, Python 3.12 alone can check the archived file hashes and regenerate the graph and report.

~~~bash
python3.12 -m discovery.analyze
# In the project's environment with the dev and live extras installed
python -m discovery.verify
python -m pytest -q tests/test_discovery.py
# Optional network check against dRPC
python -m discovery.recheck
~~~

The ABI audit encodes the saved function arguments, matches target addresses, selectors and calldata to the Multicall3 payload, decodes the original bytes and checks each stored result. It also checks the verified DualAggregator constructor arguments. Checksums detect changes relative to the committed manifest. No independent state proof or audit of contract source is implied.

The optional recheck requests a block header and the focused cross-check batch. Use --all for all frozen RPC payloads. Archive access, gas accounting and provider limits vary. Never sign a transaction or provide a private key. Capture scripts are research provenance, with block, token scope, addresses and batch sizes fixed for this study. To reproduce the exact RPC requests against a different provider use recheck, since indexer results, verification coverage and even ABI ordering may change. Original collection modules were capture, resolve, tree, quotes, extra, proxies, follow, clones, splits and metadata, in that order. Use a scratch copy for collection.

## Evidence and graph semantics

* [raw](raw/) stores request and response JSON, including unsuccessful subcalls, provider URLs, the block header, EIP-1967 storage reads and code for candidate minimal proxies. [decoded](decoded/) files with matching names map each ordered subcall to target, method, arguments, return type and value. Null means no decoded result. A zero address is distinct from missing data. All price and quote calls use the same block tag.
* [abi](abi/) stores public verified ABI records by address with source URLs. Static ABIs came from Blockscout or Sourcify, independent of block height. Proxy implementation selection is checked through storage, EIP-1167 runtime bytecode or protocol getters where applicable. An adapter with no verified interface is not treated as a verified feed based on a guessed selector. The attempted LTV and feed getters, including unsuccessful exploratory probes, are retained. ABI verification checks encoded calls, not code equivalence between a later explorer listing and historical bytecode.
* [Morpho candidate query](raw/markets.json) uses an indexer to identify contracts only. Each ID is queried through idToMarketParams and market. This is a bounded discovery set, not an exhaustive historical scan of all permissionless deployments. The Morpho screen requires a nonzero feed, vault or current meta-oracle input, positive reported borrow assets and a normalized price between half and twice the Aave cross-rate. This loose scale check filters gross unit errors. It cannot establish safety, manipulability, liquidity or address ownership. Dust is kept. Price is divided by 10^(36 + loan decimals − collateral decimals). No price is imputed to unverified dependencies.
* Market nodes identify USDC borrowing. Aave resolves the Pool provider and central oracle to individual reserve sources. The selected sUSDe e-mode uses the historical category bitmap. Compound III resolves the USDC Comet and verifies the feed and liquidation factor against the indexed asset list. Borrow factor and liquidation factor serve different purposes. Compound V2 resolves the Comptroller oracle and cToken configuration. Native ETH is kept separate. Supply/borrow flags are screens and do not certify capacity or user eligibility. No lending position was opened.
* Edges carry the getter or role. Traverse active pricing edges from the configured collateral feed or Morpho adapter. For meta-oracles only currentOracle enters the intersection. Implementations, candidate backups, token identities and API3 infrastructure are recorded separately. For API3 readers the graph includes data feed IDs and OEV service addresses where retrieved. It does not attribute an individual signer or fallback selection. A shared implementation, operator, quote currency or off-chain network alone is not an active feed match.
* In pairs, sameOracle compares configured collateral pricing roots. identicalContracts lists the active address intersection. feedProxies are common Chainlink proxies exposing aggregator(). aggregators lists common underlying aggregators. conversion identifies shared token or vault conversions. commonEconomicExposure is an asset-pair label, not proof of contract sharing. sharedDebtInputs tracks USDC valuation separately. A Morpho adapter can include a quote feed in its pricing path. Some adapters instead assume parity. The graph keeps excluded markets even when no dependency match can be established.
* The canonical ETH/USD proxy and both SVR pairs start from the [Chainlink directory](raw/chainlink.json). Registry labels are checked against the observed proxy pointers and both DualAggregator constructors. The secondary proxy identifies an SVR route. The currently selected report within a DualAggregator is not inferred from matching answers.
* The focused repeat batch in raw/crosscheck.json uses Blast versus dRPC. All 18 comparisons check the relevant outputs. QuoterV2 comparisons use amount out, final square-root price and ticks crossed. Its fourth return is gas, which changed for two quotes under a different multicall order. Warm storage and routing can affect gas. This comparison does not validate the entire archive independently.

## Exit interpretation

The router can use the same pools once the same ERC-20 collateral has been released. This conditional access does not mean a borrower or liquidator historically used those contracts. No wallet simulation, collateral withdrawal, MEV, bridge, gas, financing, sandwich, slippage guard or transaction ordering is modeled here.

The QuoterV2 factory, token order and fee tier are verified. Fee tiers 100, 500, 3000 and 10000 correspond to 0.01%, 0.05%, 0.30% and 1%. WBTC uses eight decimals, USDC six and other collateral eighteen. Direct pool quotes are rejected when they fail, return no proceeds or hit either default square-root price boundary. Joint output must exceed the standalone amount. Thin-pool quotes can still be uneconomic. Multi-hop estimates use actual intermediate output at the same block through distinct contracts. wstETH uses WETH before USDC. sUSDe uses crvUSD or sDAI redemption to DAI before USDC. An ERC-4626 preview is not proof of redeemability. Observed pool costs are included once. The second lot's incremental output is the joint quote less the first quote. It is not a second independent fill. Alternative routes are not additive. The WETH split grid explicitly uses two disjoint pools.

## References

[Chainlink SVR mechanics](https://docs.chain.link/data-feeds/svr-feeds) · [Chainlink directory](https://reference-data-directory.vercel.app/feeds-mainnet.json) · [Aave addresses](https://github.com/bgd-labs/aave-address-book/blob/main/src/AaveV3Ethereum.sol) · [Compound III](https://docs.compound.finance/) · [Compound V2](https://docs.compound.finance/v2/) · [Morpho feeds](https://docs.morpho.org/developers/contracts/oracles/) · [Uniswap V3 quoting](https://docs.uniswap.org/sdk/v3/guides/swaps/quoting) · [Curve](https://github.com/curvefi/stableswap-ng). Retrieved contract addresses and verified ABI links are in the evidence directories.
