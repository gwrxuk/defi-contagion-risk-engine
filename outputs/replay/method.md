# Data and method

Data collected and documentation accessed 17 December 2026. All blockchain evidence is Ethereum chain 1. The study is retrospective and exploratory. The date, lots, routes, sampling cadence, risk limits and sensitivities are researcher choices. No claim of preregistration, out-of-sample generalization, optimal order size or reliable tail probabilities.

## Observation, reconstruction, counterfactual

* **Observed** public contract state, block headers, base fees, token order, event logs and receipts. Aave and Morpho real accounts were not substituted for the hypothetical accounts.
* **Reconstructed** multi-leg outputs from sequential same-block calls, oracle cross-rates, HF cross-checks, sampled divergence and first-leg balance valuations.
* **Counterfactual** opening balances, release and execution, gas units, tip, priority, order timing, slippage guard, funding accrual between samples and residual depth. No signed trades or wallet access.

## Archive coverage and audit

Archive capability was tested at block 23,550,000 using cooldownDuration() before collecting the panel. PublicNode denied historical state calls, while dRPC, Merkle and Blast returned 604,800 seconds. See historical/probe.json. Some public requests were rate-limited. Cached successes were retained and missing calls retried. The frozen set contains 63 header extracts and 255 raw state multicalls including three opening TVL marks. Full receipts and program-specific filtered log results cover the liquidation checks. Block headers retain selected fields, including state root and hash, not entire transaction lists. Data were queried by height, without state proofs. The base fee at block 23,550,018 was checked against a second endpoint. This is not independent verification of every response.

Files in historical/raw use target Unix time for .block and decimal height for .state, .middle, .end, .rate and .tvl. The JSON contains the public URL, raw eth_call parameters, response bytes and decoded fields. Method signatures and units are in historical/collect.py and rates.py. The slot-to-block map is in results.json. Event files preserve filter ranges, topic arrays, hashes, indices and data. Receipt filenames are transaction hashes. Parent swap calls use block number and event log index. The frozen manifest checks every archived file before the CLI runs. The optional ABI audit rebuilds and checks the request and response fields for the 255 panel multicalls.

Sampling offsets in minutes relative to Friday 21:00 UTC are −1,440, −60, −15, every 15 from 0 through 180, then 240, 720, 1,440, 1,620 and 2,880. These are sparse checkpoints outside the decision period. Logs span the entire October 10–11 UTC interval. Controls have state samples but no exhaustive log scan. Choosing two preceding Fridays avoids post-event controls. It does not eliminate other confounding events, changes in liquidity or selection bias.

## Markets and routes

| Dependency | Contract or identifier |
|---|---|
| Aave V3 Pool | 0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2 |
| Aave oracle | 0x54586bE62E3c3580375aE3723C145253060Ca0C2 |
| Aave sUSDe source at event open | 0x42bc86f2f08419280a99d8fbEa4672e7c30a86ec |
| Morpho Blue | 0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb |
| Selected market ID | 0x85c7f4374f3a403b36d54cc284983b2b02bbd8581ee0f3c36494447b87d9fcab |
| Morpho oracle | 0x873CD44b860DEDFe139f93e12A4AcCa0926Ffb87 |
| sUSDe | 0x9D39A5DE30e57443BfF2A8307A4256c8797A3497 |
| USDC | 0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48 |
| sUSDe to crvUSD, then USDC | 0x57064F49Ad7123C92560882a45518374ad982e85 then 0x4DEcE678ceceb27446b35C672dC7d61F30bAD69E |
| sUSDe to sDAI, DAI, USDC | 0x167478921b907422F8E88B43C4Af2B8BEa278d3A then 0x83F20F44975D03b1b09e64809B757c47f942BEeA then 0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7 |

At opening block 23,549,869, Aave category 2 included reserve 32 as collateral and reserve 3 as borrowable. Configuration was 90% LTV, 92% LT and 4% bonus, versus 72%, 75%, 8.5% base sUSDe. Supply cap was 1.7bn shares. USDC borrow cap was 7bn. A later-version Ltvzero bitmap getter returned unavailable historically. Historical mode and caps are checked for context. The simulator assumes existing holdings and does not certify that fresh borrowing, user approvals or an atomic bundle could be completed.

The Morpho registry response in historical/markets.json identifies creation block 21,213,874. Each sample checks idToMarketParams, the loan and collateral addresses, market state and oracle. LLTV was 91.5%. Outstanding debt at event open was only 229,960.70 USDC. A hypothetical Morpho sleeve of about 93,735 USDC debt is large relative to that book. The study treats it as a slice of outstanding exposure, with rates exogenous even after repayment. No position ownership is inferred.

Aave price divides its sUSDe USD oracle by its USDC USD oracle. Morpho price divides raw price by 10^24, from 36 + 6 − 18 decimal places. The Morpho adapter returned sUSDe as BASE_VAULT and zero feed addresses. Its sampled price equals convertToAssets(1 share). This is a common vault dependency with distinct pricing paths. The benchmark assumes converted USDe at USDC parity. It does not imply par redemption. Historical cooldown was seven days. Neither fast route unstakes sUSDe. The historical values supersede the later live configuration for this experiment only.

For each route and sample use 25,000 through 200,000 shares in eight increments. Call get_dy(1,0,input) at both crvUSD pools. On the other route call get_dy(1,0,input), previewRedeem on the resulting sDAI and get_dy(0,1,DAI) on 3pool. Token identities and order are checked at every height. Quotes are fee inclusive. The two routes have disjoint pool contracts but both accounts can access both. Raw units are 18 decimals except USDC at six. A preview cannot prove redeemability. No router, allowance or wallet-specific dry run was executed.

The TVL comparison values just the two entrance pools. It marks aggregate sUSDe using conversion, crvUSD via a one-unit USDC quote and sDAI via one-unit redemption with DAI at par. No downstream balances are added. It is a pool inventory proxy, not protocol-wide TVL.

## Non-anticipating decisions

Each sleeve starts with four equal lots. Aave borrows 82% and Morpho 78% of opening benchmark value. The consolidated 30,000 USDC reserve covers the first proportional repayment. Each policy sees the same opening balances and same sequence. A decision uses the latest sampled state, remaining lots, used segments, debt and cash. It commits an account, route and 99.5% minimum output before advancing one sample. No policy asks for future returns, best subsequent blocks or observed liquidations. The replay is a latency experiment, not tick-accurate order simulation.

* Urgency ranks lowest HF, liquidity ranks best next marginal proceeds divided by oracle value and gross ranks remaining shares. Since route access is identical the liquidity account ranking reduces to inverse oracle price. Ties favor Aave. These policies choose the current best net marginal route.
* Joint ranks highest current annual dollar funding cost per lot. It enumerates feasible remaining route splits at the current snapshot net of estimated gas and takes the best available next segment from the winning split. This is exact for the static split only. Account order is a heuristic. All policies observe the same depth ledger.

At confirmation accrue Aave debt by the ratio of normalized variable debt indexes. Morpho uses left-sampled borrowRateView per second times elapsed seconds with interval compounding. Initial annualized rates were 5.638% and 5.165%. Conversion gains are already embedded in historical quotes. No extra yield credit. Check HF at decision and confirmation. An eligibility event aborts rather than projecting a fictitious liquidation. Otherwise repay one lot from free cash before release. Proportional repayment leaves the remaining ratio unchanged. Check Aave's sUSDe cash and reserve pause flags. Morpho collateral is assumed releasable once solvent. Repayment, withdrawal and sale are modeled as one conditional bundle. Actual contract integration is unverified.

At time t, Q(t,k) is output for k lots on a route. After k successful prior fills only Q(t,k+1) − Q(t,k) is available. Both sleeves increment the same route counter. Failed orders consume no segment. Later historical states can change marginal prices but never reset the counter. This persistent impact approximation does not rerun invariant dynamics, arbitrage, competing trades, rate feedback or MEV. The actual book never contained our hypothetical trades. Avoid interpreting the result as an executable backtest with known fills.

Gas uses 650k units on crvUSD and 800k on sDAI, plus 1 gwei priority on the observed confirmation block base fee, translated with contemporaneous ETH/USD and USDC/USD oracles. Those unit counts and tip are assumptions. ETH funding is treated as cash equivalent. The model charges full gas on a slippage revert, none on a fee-cap rejection and retries next step. The 600 gwei base-case ceiling and alternative ceilings are fixed within each run. No mempool path, replacement costs, builder guarantees or actual priority auction is reconstructed. The model uses sampled block-end output for the fill and the corresponding block fee as a proxy. It cannot know what a transaction inserted inside that block would have received.

Loss equals initial benchmark equity including cash less terminal cash and remaining joint pre-gas quote net of accrued debt. No unsettled lot is recorded as sold. Idle cash earns zero. Failed confirmations delay the exit. Results below the three-hour horizon do not extrapolate an ETA. No statistical probabilities, expected shortfall or causal inference from three windows.

## References

[Deployment address book](https://github.com/bgd-labs/aave-address-book/blob/main/src/AaveV3Ethereum.sol), [Aave Pool interface](https://github.com/aave-dao/aave-v3-origin/blob/main/src/contracts/interfaces/IPool.sol), [Morpho markets](https://api.morpho.org/graphql), [oracle scaling](https://docs.morpho.org/developers/contracts/oracles/), [Morpho liquidation ABI](https://github.com/morpho-org/morpho-blue/blob/main/src/libraries/EventsLib.sol), [Curve StableSwap NG registry](https://api.curve.finance/v1/getPools/ethereum/factory-stable-ng), [crvUSD pool registry](https://api.curve.finance/v1/getPools/ethereum/factory-crvusd), [Curve StableSwap NG code](https://github.com/curvefi/stableswap-ng/blob/main/contracts/main/CurveStableSwapNG.vy), [sDAI vault](https://etherscan.io/address/0x83F20F44975D03b1b09e64809B757c47f942BEeA#code), [3pool](https://etherscan.io/address/0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7#code). Current registries identify candidates only. Archived calls determine historical relationships.
