# DeFi Contagion Risk Engine

This Python project traces shared price feeds across Ethereum lending markets and estimates how much a portfolio could raise by selling collateral through shared liquidity pools.

At [Ethereum block 26,653,421](https://etherscan.io/block/26653421), Compound III and one Morpho Blue WETH/USDC market used the **same Chainlink ETH/USD feed**. If both loans start at 75% loan-to-value (LTV) and USDC holds steady, a 15% drop in the feed makes both eligible for liquidation.

The same two accounts could also compete for exit liquidity. At that block, adding two separate 100 WETH quotes overstated combined proceeds by **2,481.90 USDC** in Uniswap V3’s 0.05% pool and **219.28 USDC** in its 0.30% pool.

[Read the findings](outputs/discovery/report.md) · [Inspect the dependency graph](outputs/discovery/graph.json) · [Reproduce the study](discovery/README.md)

## Two USDC loans backed by WETH

[Compound III](https://etherscan.io/address/0xc3d688b66703497daa19211eedff47f25384cdc3#readProxyContract) used a WETH price feed that matched the address returned by `BASE_FEED_1()` on the [Morpho adapter](https://etherscan.io/address/0x0f948cba8231db7898ef36a4212581ad7b1b4580#readContract). Both paths lead to the [Chainlink ETH/USD shared SVR secondary proxy](https://etherscan.io/address/0xc0053f3fbccd593758258334dfce24c2a9a673ad#readContract). The markets value USDC differently, so their final collateral-to-debt prices can still differ.

| WETH collateral, USDC debt | Compound III | Selected Morpho Blue market |
|---|---:|---:|
| USDC valuation at the snapshot | $0.99980645 | $1 assumed |
| Liquidation threshold | 88% | 86% |
| ETH decline to the liquidation boundary from 75% LTV | 14.77% | 12.79% |

### What a 15% decline would cost

Take two hypothetical loans, each backed by 100 WETH at 75% LTV. At the shared feed’s ETH/USD price of $1,430.71, combined collateral is worth about $286,142 and equity is about $71,536. For this example, assume USDC stays at par and the borrower cannot repay before both the market price and the feed drop 15%.

**The two positions lose about $42,921, or 60% of equity**, before penalties and trading costs. LTV rises to `75% / 0.85 = 88.24%` on both loans. A single feed update could make both loans eligible for liquidation. The ETH price decline causes that loss even if neither loan is liquidated.

If the desk wants LTV at or below 80% after that shock, each loan must start at or below `80% × 0.85 = 68%`. At the opening price, that requires repaying about **10,015 USDC per loan** (20,030 USDC total) before the shock. If repayments must be sequential, prioritize Morpho because it has less headroom. Allow a further buffer for interest.

The [full report](outputs/discovery/report.md) applies the same shock to $1 million of collateral and $750,000 of debt. The percentage loss is unchanged. Dollar losses scale with exposure, while pool price impact varies with trade size.

### How much could the released collateral sell for?

The quotes below use the original block’s liquidity and prices, before the hypothetical shock. They assume the borrower has already released all 200 WETH. Adding two standalone quotes counts the same pool depth twice. The table shows gross USDC sale proceeds before gas. It does not deduct the cash needed to repay debt and release the collateral.

| Uniswap V3 pool | Two standalone quotes | Combined quote | Proceeds overstated by |
|---|---:|---:|---:|
| 0.05% | 283,823.96 | 281,342.06 | 2,481.90 |
| 0.30% | 285,834.05 | 285,614.77 | 219.28 |

Of 41 allocations tested in 5 WETH steps, the best quoted split allocated 20 WETH through the 0.05% pool and 180 through the 0.30% pool. The combined quote was 285,672.54 USDC, just **57.77 USDC more** than the better single pool. Extra routing costs above that amount would erase the gain.

The quotes include pool fees and price impact. They describe possible routes and exclude changes in liquidity between orders. The study does not establish which route any borrower used.

### Other dependencies

| Collateral against USDC | Markets examined | Shared input |
|---|---|---|
| WBTC | Aave V3, Compound III and one Morpho Blue market | WBTC/BTC feed. The BTC/USD paths differ. |
| wstETH | Compound III and one Morpho Blue market | ETH/USD feed. Staking conversions also affect valuation. |
| sUSDe | Aave V3 and one Morpho Blue market | Ethena vault conversion rate. The collateral paths use different oracle contracts. |

The study covers Aave V3, Compound V2 and III, and Morpho Blue, with 36 market entries and 32 cross-protocol comparisons. Compound V2 had paused USDC borrowing, so its listings are excluded from the comparisons. Of 26 Morpho candidates, 20 exposed a recognized pricing input and 15 passed the additional debt and price checks. Six unresolved or nonstandard markets remain visible in the graph. A missing input leaves the dependency unknown.

## Historical replay of the October 2025 sell-off

A separate experiment replays two hypothetical sUSDe positions on Aave V3 and Morpho Blue using archived Ethereum data and Curve quotes. The event portfolio had 48,069 USDC of deployed equity and another 30,000 USDC available for repayments.

| Window starting at 21:00 UTC | Modeled loss (USDC) | Of which gas (USDC) | Time to exit |
|---|---:|---:|---:|
| Sep 26, 2025 | 928.03 | 28.93 | 120 min |
| Oct 3, 2025 | 319.60 | 36.15 | 120 min |
| Oct 10, 2025 | 4,074.51 | 3,571.52 | 135 min |

The sampled Ethereum base fee rose from 1.77 to 465.91 gwei in 30 minutes. Gas accounted for 88% of the modeled event loss. Total loss was **8.48% of deployed equity**, or 5.22% including reserves. At the opening block, pricing the two exits independently overstated proceeds by only 14.45 USDC. The joint policy and the policy that repaid the account closest to liquidation first had the same modeled loss.

Historical base fees are observed. Gas units, account balances, timing and fills are simulated. Eight sale lots on a 15-minute schedule impose a two-hour minimum. The replay uses 63 snapshots across three windows. It cannot capture every transaction or how other traders would have responded to the simulated sales.

[Replay report](outputs/replay/report.md) · [Method and limitations](outputs/replay/method.md) · [Results](outputs/replay/results.json) · [Archive checksums](historical/sha256.json)

## Run the studies offline

From the repository root, use Python 3.12. The three commands below use the standard library and bundled evidence. No wallet, API key or network connection is required.

```bash
python3.12 -m discovery.analyze  # Rebuild the discovery report and graph
sh replay.sh                   # Rebuild the historical results
sh demo.sh                     # Regenerate the synthetic sUSDe scenarios
```

These commands rewrite generated files under `outputs/`. The first two check their respective evidence archives. The synthetic demo uses two illustrative Aave-style accounts sharing a single exit route.

## Dashboard, tests and verification

Install the optional dependencies with network access. The lock file records a macOS arm64 environment. If it is incompatible with your platform, use `python -m pip install -e '.[dev,live]'` in a fresh Python 3.12 environment.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock -e '.[dev,live]'
python -m discovery.verify
python historical/verify.py
python -m pytest -q
streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

The dashboard opens on the sUSDe replay. Select a Friday to compare windows, or switch to synthetic inputs or a saved snapshot. The WETH study is available in the [discovery report](outputs/discovery/report.md).

[Recorded test run](outputs/discovery/tests.txt) · [Discovery evidence and verification](discovery/README.md) · [Historical validation](outputs/replay/tests.txt)

<details>
<summary>Optional network reads and archive collection</summary>

With the virtual environment active, repeat selected discovery calls or fetch a new read-only Ethereum snapshot.

```bash
python -m discovery.recheck
ETH_RPC_URL=https://ethereum-rpc.publicnode.com \
  python -m defi_risk.cli snapshot --mode live --out outputs/latest.json
```

The dashboard reads `outputs/live.json`. Saving to `outputs/latest.json` preserves that snapshot. A single Curve quote cannot establish what the entire pledged portfolio could realize. The live analysis reports missing evidence when a valuation is unavailable.

To collect historical data again, use a separate working copy. Move `historical/raw` aside in that copy and create an empty directory at the same path. From the repository root, run the following commands in order.

```bash
python historical/probe.py
python historical/collect.py all
python historical/rates.py
python historical/tvl.py
python historical/events.py
python historical/validate.py
python historical/swaps.py
python historical/verify.py
```

Archive access and rate limits vary. Calls are cached by block and stage. The original manifest checks exact response bytes, which can change with the provider. Compare decoded observations before creating a new manifest.

</details>

---

[Jung-Hua Liu](https://github.com/gwrxuk) · Read-only research software. Portfolio positions and risk limits are illustrative. No trades are executed.
