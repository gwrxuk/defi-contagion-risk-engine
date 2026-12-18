# When Diversification Fails
## Historical stress replay and dependency-aware unwind optimization in leveraged DeFi portfolios

**Decision.** For an existing hypothetical Aave and Morpho sUSDe book, start with Aave, keep repayment cash unencumbered and budget network fees explicitly. The biggest cost in this replay was congestion. The data give little support to the idea that smarter sequencing alone protects this book. A different order saved less than one USDC in every window. This study gives no live entry clearance.

### What happened on Ethereum

At 20:59:59 UTC on October 10, 2025, the [opening block](https://etherscan.io/block/23549869) had a base fee of 1.77 gwei. At [21:29:59](https://etherscan.io/block/23550018) it was 465.91 gwei. An independent RPC returned the same block hash and fee. These are sampled values. The high fee makes the economics of small repeated sales materially different from an immediate pool quote.

[Ethena's event review](https://gov.ethenafoundation.com/t/usde-analysis-during-the-oct-10th-11th-volatility-event/706) distinguishes centralized exchange prints from Ethereum liquidity. This replay uses historical Ethereum contract calls throughout. No centralized venue price was imported into a lending oracle.

### Matched windows

Each Friday has 13 quarter-hour observations from 21:00 through 00:00 UTC and eight additional pre-event and recovery points, including minus 24 hours and plus 48 hours. Sampling selects a block within 12 seconds before each target. The October 10–11 event includes post-midnight checkpoints. Execution starts at a fixed time chosen for this retrospective case study. There is no claim that a trader could have predicted the event. October 3 and September 26 match day of week and time of day. They are quieter on the sampled ETH oracle range and gas metric. September 26 is an imperfect control for basis risk.

| Friday | ETH high / low minus one | Joint loss, USDC | Gas component | Full exit | Peak Aave gap |
|---|---:|---:|---:|---:|---:|
| Sep 26 | 0.54% | 928.03 | 28.93 | 120 min | 47.67 bp |
| Oct 3 | 0.35% | 319.60 | 36.15 | 120 min | 20.40 bp |
| Oct 10 | 10.84% | 4,074.51 | 3,571.52 | 135 min | 66.52 bp |

Opening book on the event date is 200,000 shares worth 240,345.90 USDC at the par conversion benchmark. Against 192,276.72 USDC debt, deployed equity is 48,069.18 USDC. An additional 30,000 USDC is held outside. Loss is 8.48% of deployed equity or 5.22% including reserves. In the joint policy, execution relative to opening conversion contributes about 501.52 USDC, interest 1.47 and modeled gas 3,571.52. The 15-minute grid and eight lots create a two-hour mechanical minimum. These are simulated costs and times, never actual account returns.

### H1 · Shared liquidity exists, but the measured duplication cost was small

Aave V3 Ethereum and Morpho Blue accepted the same collateral and USDC debt in the selected markets. The oracle addresses differed. Both hypothetical borrowers can direct released shares into either verified route. No evidence establishes which route any actual borrower would choose.

At the first event block, valuing each 100,000-share account against a fresh best split yielded 239,849.11 USDC in total. Splitting 200,000 shares jointly over the two curves yielded 239,834.66, just **14.45 USDC less**. Forcing disjoint exits, one account per route, yielded 239,760.23. Shared routing can help when the pools have unequal depth. The single-route dynamic stress checks cost 6,190.08 via crvUSD and 4,504.09 via sDAI, versus 4,074.51 with both available. Differences include timing, gas and failed orders.

### H2 · HF missed execution costs

The simulated minimum HF was 1.1225. For a fresh 25,000-share sale, the best pre-gas quote fell as much as 66.52 bp below Aave's relative oracle price and 36.08 bp below Morpho's. Using left-endpoint classification across twelve intervals, Aave exceeded a 40 bp gap for an estimated 105 minutes, Morpho for zero. September 26 showed 180 minutes above the same threshold for Aave. A gap alarm alone is a poor event classifier.

Aave's implied USDC per share moved from 1.202285 at opening to 1.207246 around 22:30 while Morpho remained near 1.2017. At 24 hours the Aave gap was 35.36 bp and at 48 hours 30.10 bp. These are sampled oracle outputs, not exact feed update times. Crossing times between samples and maximum intrablock divergence are unknown.

### H3 · No material sequencing advantage

| Event policy | Successful account sequence | Loss, USDC |
|---|---|---:|
| Lowest HF | AAAAMMMM | 4,074.51 |
| Best marginal quote per oracle dollar | MMMMAAAA | 4,074.62 |
| Largest remaining shares | AMAMAMAM | 4,074.55 |
| Joint routes and funding priority | AAAAMMMM | 4,074.51 |

A is Aave, M is Morpho. Initial debt ratios of 82% and 78% are measured against the same conversion benchmark. Aave has less HF cushion and more initial dollar funding cost per lot. All four policies consumed three crvUSD and five sDAI segments. One slippage rejection delayed completion by 15 minutes. Joint tied urgency on event day and tied liquidity-first on both controls. There is no statistically defensible ranking.

### H4 · A pre-gas liquidity rule did not consistently beat TVL

Compare the largest even number of lots up to eight satisfying each rule at the opening block. Rule one allows 1% of the two first-leg pools' combined marked balances. Rule two allows a best split no more than 25 bp below conversion before gas. Both are illustrative. The rules differ in risk appetite and are not matched for expected return.

| Friday | TVL shares / loss USDC | Quote rule shares / loss USDC |
|---|---:|---:|
| Sep 26 | 150,000 / 684.08 | 0 / no allocation |
| Oct 3 | 100,000 / 155.67 | 200,000 / 319.60 |
| Oct 10 | 100,000 / 2,749.58 | 200,000 / 4,074.51 |

On October 10 the quote rule lost more dollars but less relative to gross, 169.53 versus 228.80 bp. The opening 200,000-share haircut was only 21.27 bp. Neither rule anticipated the later gas spike. At an illustrative fixed 2,000 USDC loss budget the largest event replay passing the four-point grid was 50,000 shares, losing 1,211.06 USDC. **This is an ex-post diagnostic**, not a size selected by an agent using future information. No current allocation follows from three historical windows.

### Gas versus urgency

| Maximum total fee | Simulated loss, USDC | Completion | Remaining shares at 3 hours |
|---|---:|---|---:|
| 600 gwei | 4,074.51 | 135 minutes | 0 |
| 250 gwei | 2,629.40 | 150 minutes | 0 |
| 100 gwei | 1,783.15 | Incomplete | 25,000 |
| 50 gwei | 1,208.16 | Incomplete | 100,000 |

Incomplete outcomes include a pre-gas mark for residual collateral and understate future costs. Re-running decisions at half and 1.5 times modeled gas units gave 2,277.77 and 5,848.97 USDC. Network cost dominates at both levels. The 250 gwei outcome is a sensitivity, not a tuned recommendation. For a real desk, require a cash-backed repayment plan and compare the projected transaction fee with remaining loss budget. Escalate to repayment before waiting on gas if the account cannot survive the next oracle stress. Do not rely on the sample's absence of a modeled liquidation.

### Liquidation and swap validation

Across blocks 23,543,500–23,557,999 (October 9 23:36:59 to October 12 00:15:47 UTC), 902 Aave liquidation logs included two with sUSDe as collateral. The selected Morpho market returned zero matching logs. The two Aave receipts were successful.

| Debt covered | Parent HF reconstructed / contract | End-block HF | Evidence |
|---|---:|---:|---|
| 19,845.98 USDC | 0.84843 / 0.84846 | 0.86145 | [Transaction](https://etherscan.io/tx/0xe590ff96f5b9920110c59381afa4834be6302b9c8257b6b137f47d69d2aebeac) |
| 8,104.54 EURC | 0.98737 / 0.98738 | 1.03156 | [Transaction](https://etherscan.io/tx/0x830ebb386df0e3a1e5aee0ea285847e5706229da5ce6255dfe2e39698ed5270c) |

HF reconstructed from account-wide collateral × reported weighted LT / debt differs slightly because the reported LT is rounded. Both were standard-mode accounts. Neither establishes causation by an sUSDe depeg. Parent and end-block states include other activity and are not transaction traces. The simulated book never breached HF 1.

For each first-leg pool the first three logged sUSDe sales in the replay window were compared with get_dy at the preceding block using actual input amounts. All six differed by less than 0.001 bp. This checks direction, units and first-leg pricing. It does not validate simulated release, gas, latency, redemption, second legs or market response.

See the accompanying methodology, machine-readable results and raw archive for the audit trail.
