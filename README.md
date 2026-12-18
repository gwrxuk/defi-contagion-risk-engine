# When Diversification Fails

**Cross-protocol risk analysis and historical stress replay for leveraged DeFi portfolios.**

A Python research framework for studying shared oracle dependencies, collateral impairment, exit liquidity, liquidation risk and transaction costs across Ethereum lending markets.

## Research motivation

Positions on different lending protocols are not necessarily independent. They may rely on the same collateral valuation mechanism, compete for the same exit liquidity and depend on the same blockchain for execution.

This project investigates how these dependencies affect portfolio losses, position sizing and deleveraging decisions.

## Key findings

### Identical feeds and shared exit pools

At [Ethereum block 26,653,421](https://etherscan.io/block/26653421), Compound III and a Morpho Blue WETH/USDC market read the same [Chainlink ETH/USD secondary proxy](https://etherscan.io/address/0xc0053f3fbccd593758258334dfce24c2a9a673ad#readContract). Pricing two hypothetical 100 WETH exits separately overstated joint proceeds by 2,481.90 USDC in the Uniswap V3 0.05% pool and 219.28 USDC in the 0.30% pool. Shared exposure depends on route choice. These are contract quotes before gas.

[Read the cross-protocol study](outputs/discovery/report.md) · [Inspect the dependency graph](outputs/discovery/graph.json) · [Reproduce the experiment](discovery/README.md)

### Shared oracle dependencies

A block-pinned comparison at Ethereum [block 26,653,421](https://etherscan.io/block/26653421) identified a common pricing dependency in two sUSDe-backed USDC lending markets.

| | Aave V3 | Selected Morpho Blue market |
|---|---|---|
| Collateral | sUSDe | sUSDe |
| Debt | USDC | USDC |
| Pricing dependency | Ethena vault conversion rate | Ethena vault conversion rate |
| External reference | USDT/USD and USDC/USD | No external feeds configured |
| Liquidation threshold | 92% in relevant e-mode | 91.5% LLTV |
| Direct secondary-market pricing | No | No |

Contracts: [Aave sUSDe oracle](https://etherscan.io/address/0x42bc86f2f08419280a99d8fbEa4672e7c30a86ec#readContract), [Morpho oracle](https://etherscan.io/address/0x873CD44b860DEDFe139f93e12A4AcCa0926Ffb87#readContract), [shared Ethena vault](https://etherscan.io/address/0x9D39A5DE30e57443BfF2A8307A4256c8797A3497).

Different oracle contracts do not necessarily provide independent pricing exposure. If USDe trades below parity while the vault conversion rate and other oracle inputs remain unchanged, reported collateralization may remain healthy even as executable equity deteriorates. The Morpho finding applies only to the selected isolated market.

For an illustrative 5x leveraged position with $5 million in collateral and $4 million in USDC debt:

| Executable collateral impairment | Economic equity loss before additional costs |
|---:|---:|
| 5% | $250,000 (25%) |
| 10% | $500,000 (50%) |
| 20% | $1,000,000 (100%) |

These are hypothetical static stress calculations, not observed losses or forecasts. They assume unchanged debt value and exclude financing, liquidation and additional execution costs. The December 2026 oracle comparison has its own [block-pinned evidence](discovery/raw/), separate from the October 2025 frozen replay.

### Historical stress replay: October 10–11, 2025

The replay uses archived Ethereum states, reconstructed Curve exit routes and hypothetical leveraged accounts on Aave V3 and Morpho Blue. September 26 and October 3 serve as control periods.

Ethereum base fees rose from 1.77 to 465.91 gwei within 30 minutes. For a hypothetical portfolio with approximately $240,346 gross exposure and $48,069 deployed equity, the modeled results were:

| Period | Modeled loss | Gas component | Exit time |
|---|---:|---:|---:|
| September 26 | $928 | $29 | 120 min |
| October 3 | $320 | $36 | 120 min |
| October 10 | $4,075 | $3,572 | 135 min |

Gas accounted for approximately 88% of the modeled event loss, equivalent to a total loss of 8.5% of deployed equity. The portfolio remained above its modeled liquidation thresholds. This result is conditional on portfolio size, transaction gas assumptions and execution policy; it does not establish that gas is the dominant risk for larger portfolios or other events.

Shared exit routes were present, but duplicated liquidity overstated opening proceeds by only $14.45 in this experiment. Joint optimization did not materially outperform liquidation-urgency-first. These results provide limited support for the original shared-liquidity hypothesis rather than a general proof of optimizer superiority.

## Features

- Block-pinned, read-only Ethereum data collection and historical replay.
- Portfolio exposure aggregation and shared-dependency analysis.
- Oracle and executable collateral valuation, carry and leverage stress tests.
- Constrained unwind simulation with shared liquidity consumption.
- Comparison of exit policies, gas ceilings, exposure limits and exit duration.
- Interactive Streamlit dashboard and machine-readable reports.
- Decimal-based financial calculations, archived evidence and automated tests.

## Quick start

Python 3.12 is required. From the repository root, run the frozen historical replay without network access:

```bash
./replay.sh
```

For the dashboard, tests and optional Web3 audit:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock -e '.[dev,live]'
python historical/verify.py
pytest -q
streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open the local URL printed by Streamlit. The dashboard starts on Historical Replay. Change the Friday selection to compare event and control periods, inspect decision and fill blocks in the orders tab, and examine incomplete exits under different gas ceilings in the sizing tab.

The lock file records a Python 3.12 macOS arm64 environment. On other platforms, use the pinned direct dependencies in `pyproject.toml` if the lock is incompatible.

## Reproduce the research

The frozen study contains 63 historical snapshots, 350 archived files, 255 ABI-verified multicalls and six validated historical swaps. The original reported run passed 19 automated tests. The replay checks the archive and regenerates numerical results.

- [Quantitative report](outputs/replay/report.md)
- [Methodology and sources](outputs/replay/method.md)
- [Machine-readable results](outputs/replay/results.json)
- [Archive SHA-256 manifest](historical/sha256.json)
- [Recorded test output](outputs/replay/tests.txt)

### Collect historical data again (optional)

Use a separate working copy to preserve the frozen evidence. Move `historical/raw` aside and create an empty directory at that path before collecting. With the virtual environment active, run:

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

Public archive RPC availability varies. Missing calls may require retries. Calls are cached by block and stage. ABI verification requires the complete panel. The original SHA manifest intentionally rejects changed response bytes; compare decoded observations before establishing a new manifest. Historical Morpho market state is queried directly by market ID.

### Synthetic scenarios and current snapshots

The separate synthetic engine uses two hypothetical Aave-style accounts sharing an sUSDe exit route. Run it offline with:

```bash
./demo.sh
```

To regenerate fixture-based results manually:

```bash
python -m defi_risk.cli snapshot --mode fixture --out outputs/snapshot.json
python -m defi_risk.cli stress --snapshot outputs/snapshot.json --out outputs/
```

Optional read-only network mode:

```bash
ETH_RPC_URL=https://ethereum-rpc.publicnode.com \
  python -m defi_risk.cli snapshot --mode live --out outputs/latest.json
```

A single live Curve quote is insufficient to value an entire pledged portfolio. The live stress path reports unavailable results when evidence is insufficient; it does not substitute synthetic fixtures for missing observations. The saved dashboard snapshot is `outputs/live.json`.

No wallet, private key or transaction signing is required.

## Methodology and limitations

The research separates three types of evidence:

- **Observed:** archived contract states, oracle outputs, swaps, liquidation records and Ethereum base fees.
- **Reconstructed:** historical executable quotes and protocol accounting derived from archived states.
- **Counterfactual:** hypothetical portfolios, transaction timing, gas units, execution policies and resulting P&L.

The historical replay uses 15-minute sampling and persistent modeled liquidity consumption. It does not reconstruct every intervening transaction or simulate strategic responses by arbitrageurs. Two control periods are insufficient for statistical generalization. Block-pinned observations align observation times but do not guarantee equal freshness of underlying feeds.

The synthetic engine uses specified shocks and simplified execution and liquidation mechanics, not a calibrated probability model. The historical and synthetic studies are separate experiments. Neither establishes a universally safe allocation or guarantees executable fills. Incomplete exits retain marked residual positions and may exclude future execution costs.

An internal executable health factor is a proposed monitoring metric, not a protocol liquidation rule. Any use in portfolio management requires independent validation of market configuration, feed freshness, redemption access, account permissions, borrowing capacity and executable routes.

## Repository layout

```text
src/defi_risk/   Risk engine, adapters and CLI
discovery/       Cross-protocol oracle and exit pool investigation
historical/      Archive collection, verification and replay
fixtures/        Offline scenario inputs and saved observations
outputs/         Research reports and numerical results
tests/           Automated tests
app.py           Streamlit dashboard
demo.sh          Synthetic scenario runner
replay.sh        Historical replay runner
```

## Author

Jung-Hua Liu — [GitHub](https://github.com/gwrxuk)

Research and educational software. Not investment advice or a production trading system.
