# Shared oracle discovery on Ethereum

Block [26,653,421](https://etherscan.io/block/26653421) · 2026-12-17T23:42:35+00:00 · chain 1

## Strongest pair · Compound III and Morpho Blue

Both markets use WETH against USDC. Compound’s configured collateral feed is the exact address returned by the Morpho adapter’s BASE_FEED_1. Their top-level pricing contracts differ. The shared input is Chainlink’s shared SVR secondary ETH/USD proxy. Both positions can route released WETH to the same Uniswap V3 pool. This is an available route, not observed borrower behavior.

* [Compound III](https://etherscan.io/address/0xc3d688b66703497daa19211eedff47f25384cdc3#readContract) uses [0xc0053f3fbccd593758258334dfce24c2a9a673ad](https://etherscan.io/address/0xc0053f3fbccd593758258334dfce24c2a9a673ad#readContract). Its separate USDC feed returned 0.99980645 USD.
* Morpho market `0x94b823e6bd8ea533b4e33fbc307faea0b307301bc48763acc4d4aa4def7636cd` uses [0x0f948cba8231db7898ef36a4212581ad7b1b4580](https://etherscan.io/address/0x0f948cba8231db7898ef36a4212581ad7b1b4580#readContract). Its implied USDC per WETH was 1430.71074643. Both quote feeds are zero, so USDC parity is embedded. Outstanding market debt was 9,435,997.22 USDC.

## ETH/USD paths

Registry | Primary or standard proxy | Secondary proxy | On-chain aggregator | USD per ETH | Cutoff seconds
---|---|---|---|---:|---:
eth-usd-svr | 0x5147ea642caef7bd9c1265aadca78f997abb9649 | 0x5424384b256154046e9667ddfaaa5e550145215e | 0x7c7fdfca295a787ded12bb5c1a49a8d2cc20e3f8 | 1429.47 | 30
eth-usd | 0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419 | — | 0x7d4e742018fb52e48b08be73d041c18b21de6fb5 | 1430.27786607 | —
eth-usd-shared-svr | 0xd82562bb17557231cd871e1b2525f3ab8d63d409 | 0xc0053f3fbccd593758258334dfce24c2a9a673ad | 0xad88fc1a810379ef4efbf2d97ede57e306178e5a | 1430.71074643 | 60

For each SVR pair, both aggregator() calls resolve to the same DualAggregator. The verified constructor confirms the secondary proxy and cutoff. Equal answers at this block do not prove identical round IDs, synchronized publications or which fallback branch supplied a report. Aave consumes its own SVR secondary. Compound V2 cETH references the canonical proxy and has paused USDC borrowing.

## Shared inputs by market

The table includes feed and conversion overlaps among screened pairs. The graph also includes pairs with just a common economic exposure. No two screened protocols returned the same top-level collateral adapter for the same asset.

Asset | Markets (prefixes) | Common feed proxies | Common aggregators | Conversion contracts
---|---|---|---|---
WETH | Comet:WETH + 0x94b823e6bd | 0xc0053f3fbccd593758258334dfce24c2a9a673ad | 0xad88fc1a810379ef4efbf2d97ede57e306178e5a | —
WBTC | Aave:WBTC + Comet:WBTC | 0xfdfd9c85ad200c506cf9e21f1fd8dd01932fbb23 | 0xa5e3a55cea42b86560a5215094981c300899199d | —
WBTC | Aave:WBTC + 0x3a85e61975 | 0xfdfd9c85ad200c506cf9e21f1fd8dd01932fbb23 | 0xa5e3a55cea42b86560a5215094981c300899199d | —
WBTC | Comet:WBTC + 0x09dc9e7eb5 | 0x91d32e6f01d6473b596f54c6e304e06d774f86b2 | 0x6f3f8d82694d52e6b6171a7b26a88c9554e7999b | —
WBTC | Comet:WBTC + 0x3a85e61975 | 0xfdfd9c85ad200c506cf9e21f1fd8dd01932fbb23 | 0xa5e3a55cea42b86560a5215094981c300899199d | —
WBTC | Comet:WBTC + 0x7c000eacd6 | 0x91d32e6f01d6473b596f54c6e304e06d774f86b2 | 0x6f3f8d82694d52e6b6171a7b26a88c9554e7999b | —
WBTC | Comet:WBTC + 0xc5452afcc3 | 0x91d32e6f01d6473b596f54c6e304e06d774f86b2 | 0x6f3f8d82694d52e6b6171a7b26a88c9554e7999b | —
wstETH | Aave:wstETH + Comet:wstETH | — | — | 0xae7ab96520de3a18e5e111b5eaab095312d7fe84
wstETH | Aave:wstETH + 0x6d2fba32b8 | — | — | 0xae7ab96520de3a18e5e111b5eaab095312d7fe84
wstETH | Aave:wstETH + 0x7e585a933f | — | — | 0xae7ab96520de3a18e5e111b5eaab095312d7fe84
wstETH | Aave:wstETH + 0xb323495f7e | — | — | 0xae7ab96520de3a18e5e111b5eaab095312d7fe84
wstETH | Comet:wstETH + 0x6d2fba32b8 | — | — | 0x7f39c581f595b53c5cb19bd0b3f8da6c935e2ca0, 0xae7ab96520de3a18e5e111b5eaab095312d7fe84
wstETH | Comet:wstETH + 0x7e585a933f | 0xc0053f3fbccd593758258334dfce24c2a9a673ad | 0xad88fc1a810379ef4efbf2d97ede57e306178e5a | 0x7f39c581f595b53c5cb19bd0b3f8da6c935e2ca0, 0xae7ab96520de3a18e5e111b5eaab095312d7fe84
wstETH | Comet:wstETH + 0xb323495f7e | — | — | 0x7f39c581f595b53c5cb19bd0b3f8da6c935e2ca0, 0xae7ab96520de3a18e5e111b5eaab095312d7fe84
sUSDe | Aave:sUSDe + 0x85c7f4374f | — | — | 0x9d39a5de30e57443bff2a8307a4256c8797a3497

WBTC has the broadest overlap. Aave, Compound III and Morpho market 0x3a85e619 share WBTC/BTC, while their remaining BTC/USD and debt paths differ. Compound III and Morpho 0x7e585a93 share ETH/USD for wstETH. Aave and Morpho sUSDe share the vault conversion contract, with no common external proxy on their collateral paths. Shared branding alone earns no match.

## Joint exit arithmetic

One same-block quote for double size consumes the combined depth once. The overstatement is twice the standalone output less the joint output. All proceeds are USDC before gas. Uni labels give fee units in millionths. Failed, zero, price-limit and non-increasing quote pairs are excluded. A technically positive quote can still be economically unacceptable.

Asset | Route | Each | Single | Naive | Joint | Overstatement | Contract sequence
---|---|---:|---:|---:|---:|---:|---
WETH | Uni 100 | 100 | 128,992.94 | 257,985.89 | 225,688.16 | 32,297.73 | 0xe0554a476a092703abdb3ef35c80e0d76d32939f
WETH | Uni 500 | 100 | 141,911.98 | 283,823.96 | 281,342.06 | 2,481.90 | 0x88e6a0c2ddd26feeb64f039a2c41296fcb3f5640
WETH | Uni 3000 | 100 | 142,917.02 | 285,834.05 | 285,614.77 | 219.28 | 0x8ad599c3a0ff1de082011efddc58f1908eb6e6d8
WETH | Uni 10000 | 100 | 94,957.09 | 189,914.19 | 94,961.49 | 94,952.70 | 0x7bea39867e4169dbe237d55c8242a8f2fcdcc387
WBTC | Uni 500 | 1 | 13,331.89 | 26,663.77 | 15,620.02 | 11,043.75 | 0x9a772018fbd77fcd2d25657e5c547baff3fd7d16
WBTC | Uni 3000 | 1 | 44,508.73 | 89,017.45 | 88,869.98 | 147.47 | 0x99ac8ca7087fa4a2a1fb6357269965a2014abc35
WBTC | Uni 10000 | 1 | 4,546.30 | 9,092.60 | 4,546.30 | 4,546.30 | 0xcbfb0745b8489973bf7b334d54fdbd573df7ef3c
wstETH | via WETH | 100 | 178,739.07 | 357,478.14 | 357,126.46 | 351.68 | 0x109830a1aaad605bbf02a9dfa7b0b92ec2fb7daa → 0x8ad599c3a0ff1de082011efddc58f1908eb6e6d8
sUSDe | via crvUSD | 100000 | 126,011.65 | 252,023.30 | 251,622.02 | 401.28 | 0x57064f49ad7123c92560882a45518374ad982e85 → 0x4dece678ceceb27446b35c672dc7d61f30bad69e
sUSDe | via sDAI | 100000 | 126,323.12 | 252,646.24 | 252,431.06 | 215.18 | 0x167478921b907422f8e88b43c4af2b8bea278d3a → 0x83f20f44975d03b1b09e64809b757c47f942beea → 0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7

### WETH size sensitivity

Each WETH | Combined | 0.05% overstatement | 0.30% overstatement
---:|---:|---:|---:
10 | 20 | 24.42 | 2.19
50 | 100 | 617.75 | 54.84
100 | 200 | 2,481.90 | 219.28
500 | 1000 | 70,815.33 | 5,314.83

Best of 41 splits in 5 WETH increments for 200 WETH: **20 WETH at 0.05% and 180 at 0.30%** returned 285,672.54 USDC. The advantage over the better single pool was only 57.77 USDC before incremental gas. This is a grid result, not a global routing optimum.

## Conditional risk decision

At 75% opening LTV, fixed USDC value and unchanged balances, the decline to the liquidation boundary is 14.77% for Compound III and 12.79% for Morpho. A common 15% ETH decline raises LTV to 88.24%, above both thresholds. A matching decline in market value on $1m of gross collateral against $750k debt consumes $150k of $250k equity before costs. The trigger is eligibility, not an assumed liquidation fill.

Aggregate ETH risk before allocating. A policy targeting at most 80% LTV after that shock permits at most 68% initially, before interest and basis buffers. At equal starting LTV fund Morpho repayment first because it has less room. Hold repayment cash separately and re-quote the joint sale after release. The 100 WETH lots illustrate execution separately from the $1m shock.

## Coverage and exclusions

Market | Collateral | Configured feed or adapter | Threshold | Screen | Morpho borrowed USDC
---|---|---|---:|---|---:
Aave V3 Aave:WETH | WETH | 0x5424384b256154046e9667ddfaaa5e550145215e | 84.00% | included | —
Compound III Comet:WETH | WETH | 0xc0053f3fbccd593758258334dfce24c2a9a673ad | 88.00% | included | —
Aave V3 Aave:WBTC | WBTC | 0xdaa4b74c6bac4e25188e64ebc68db5050b690cac | 85.00% | included | —
Compound III Comet:WBTC | WBTC | 0xc8e4c3f58d5fc4409522503927ecea057ebba1fc | 85.00% | included | —
Aave V3 Aave:wstETH | wstETH | 0xe1d97bf61901b075e9626c8a2340a7de385861ef | 82.00% | included | —
Compound III Comet:wstETH | wstETH | 0xa2699232b341881b1ed85d91592b7c259e029acf | 86.00% | included | —
Aave V3 Aave:sUSDe | sUSDe | 0x42bc86f2f08419280a99d8fbea4672e7c30a86ec | 92.00% | included | —
Compound V2 0x4ddc2d193948926d02f9b1fe9e1daa0718270ed5 | ETH | 0x5f4ec3df9cbd43714fe2740f5e3616155c5b8419 | 82.50% | paused | —
Compound V2 0xc11b1268c1a384e55c48c2391d8d480264a3a7f4 | WBTC | 0x45939657d1ca34a8fa39a924b71d28fe8431e581 | 60.00% | paused | —
Compound V2 0xccf4429db6322d5c611ee964527d42e5d685dd6a | WBTC | 0x45939657d1ca34a8fa39a924b71d28fe8431e581 | 69.00% | paused | —
Morpho Blue 0x09dc9e7eb5d8fc54b2bc41d1135fd4e99057a580f680321faeb90c7a21e631c1 | WBTC | 0xf1561bc4b3d1ba49053986fb9ee88d4fe22d0cf4 | 86.00% | included | 244,774.110832
Morpho Blue 0x2d60540b94a0a0cb3cc6dad6c7360cf8a4a32273da0b4da73aea9810dd2a2c1e | WETH | 0x7b872dca70d9abbcd175b20ad3d3a796a7250828 | 62.50% | excluded | 0.000000
Morpho Blue 0x3a85e619751152991742810df6ec69ce473daef99e28a64ab2340d7b7ccfee49 | WBTC | 0xdddd770badd886df3864029e4b377b5f6a2b6b83 | 86.00% | included | 71,428,202.998702
Morpho Blue 0x577ef4e9add200a2397c3eea1420584561c596d883b5361b18b0d35b62f3c724 | WETH | 0xae4750d0813b5e37a51f7629beedd72af1f9ca35 | 38.50% | unresolved or nonstandard | 0.000000
Morpho Blue 0x58fa2543a8e941ea9513ed2074977a3711567a87872e865d6c409ea33b999095 | WETH | 0x5ea7998188e9b9ea1b146067ef29d32d7a7fe70c | 77.00% | excluded | 0.000000
Morpho Blue 0x6d2fba32b8649d92432d036c16aa80779034b7469b63abc259b17678857f31c2 | wstETH | 0x167d283acac1b9ff39466a75aa82902f340f1f4d | 86.00% | included | 156,336.807543
Morpho Blue 0x704e020b95cbf452e7a30545d5f72a241c4238eebf9d1c67657fdd4a488581e0 | WBTC | 0x56c136fc58686c8409f46458056c3f960d3ef21d | 86.00% | included | 0.000413
Morpho Blue 0x7433095f2f0f3ecb00714f4b6528a7166918fe2330003bb1d1c0a2d6bc85431f | wstETH | 0x4dba941060e6aea542c07efb855e81cc34ffb1fc | 86.00% | unresolved or nonstandard | 0.000000
Morpho Blue 0x79cad5afdeffd68a722b33477f013a8541af0d974568f161b69481fb01b2b93e | WBTC | 0xa6d6950c9f177f1de7f7757fb33539e3ec60182a | 96.50% | included | 0.910000
Morpho Blue 0x7c000eacd6c13e1b0c7ea34a7fc5bed776ac2f80d29e28d74fac612c9c436400 | WBTC | 0xe2725383b79b810576fe7a31c91bb60d9a1d0fad | 86.00% | included | 0.910000
Morpho Blue 0x7dde86a1e94561d9690ec678db673c1a6396365f7d1d65e129c5fff0990ff758 | WETH | 0xdc6fd5831277c693b1054e19e94047cb37c77615 | 86.00% | included | 12,254.440928
Morpho Blue 0x7e585a933ffe8443c371b4f8cfeb4430f5f6a14c2f32a898c26662c67a1cb8b8 | wstETH | 0xe087ad7fe989cf63f8383579d160a20ee7e69f9f | 86.00% | included | 42,490,244.737940
Morpho Blue 0x7f8aa8ea57fd7d7fc2b7d807c81478eacf2f52919e5e0e0c72a2c375b8a5b42c | WETH | 0x727c2b72d9723a3cd053962d5bb2bffca2f9a54d | 94.50% | included | 0.910000
Morpho Blue 0x85c7f4374f3a403b36d54cc284983b2b02bbd8581ee0f3c36494447b87d9fcab | sUSDe | 0x873cd44b860dedfe139f93e12a4acca0926ffb87 | 91.50% | included | 8,623.634305
Morpho Blue 0x88d720d2c07060d3152b3a3d81e40fc36a00b11b5fb62d8968c7f97234491759 | WBTC | 0x2954ed04b5e1634dba3d9cabe5bd23273bcbf2bf | 86.00% | excluded | 0.000000
Morpho Blue 0x9463cebf7d0057d5647851045c9bce6200ddae4c7de553dd0731adb72b00ba57 | WETH | 0xa22851b7ef9e5432e3f0b9448a9b032cad7b4123 | 86.00% | unresolved or nonstandard | 0.000000
Morpho Blue 0x94b823e6bd8ea533b4e33fbc307faea0b307301bc48763acc4d4aa4def7636cd | WETH | 0x0f948cba8231db7898ef36a4212581ad7b1b4580 | 86.00% | included | 9,435,997.218309
Morpho Blue 0x9cd7e77c4da7cb0216f7525af26271a2281f5fca5f16f78b83f36043d6e0a194 | WETH | 0xdddd770badd886df3864029e4b377b5f6a2b6b83 | 86.00% | excluded | 0.000000
Morpho Blue 0x9fc79d4a7c4b0d51e41a7930e15b5187ec2c383215a28bb0b8576e658a6e89a1 | WETH | 0x5ea7998188e9b9ea1b146067ef29d32d7a7fe70c | 62.50% | included | 0.035491
Morpho Blue 0xb06f75b14cdfb5f518e6c4a2711a62bdf81dc7080a9491fe3a981339af14cb5c | WETH | 0xe37e2c0d6c28f67e999fc27d6c4c3955700f0b02 | 86.00% | unresolved or nonstandard | 1,000.000000
Morpho Blue 0xb323495f7e4148be5643a4ea4a8221eef163e4bccfdedc2a6f4696baacbc86cc | wstETH | 0x48f7e36eb6b826b2df4b2e630b62cd25e89e40e2 | 86.00% | included | 26,377,386.406434
Morpho Blue 0xb7681f7574630f038cea55e3c3bb53a0a6be12683bd94cb4555fdc1f55529dea | wstETH | 0xdddd770badd886df3864029e4b377b5f6a2b6b83 | 86.00% | excluded | 0.000000
Morpho Blue 0xc5452afcc3f0f2c1ba26bc948283348b244f865da4b6ec5689535975db901bc9 | WBTC | 0x8f6419e32c198789931d07910a1be1c75d8d09c1 | 86.00% | included | 0.910000
Morpho Blue 0xddac43c721a67ea9f19b1c57d2de12039c99f3f271c90123f7d8fc9edb591ee6 | WETH | 0x70e0b687b85a79aa8d936affc8ba6f9a1fb7befe | 91.50% | unresolved or nonstandard | 101,985,485.783584
Morpho Blue 0xe3446542f42bf0f08582bf5cfdc1d94f3873cc9a91fc6009ca629d9c84d08c65 | WETH | 0xe234cadd30ee0df63a093fe541bd1c4f48c99629 | 86.00% | unresolved or nonstandard | 0.000000
Morpho Blue 0xf9acc677910cc17f650416a22e2a14d5da7ccb9626db18f1bf94efe64f92b372 | WETH | 0xdc6fd5831277c693b1054e19e94047cb37c77615 | 91.50% | included | 0.015163

Compound V2 cETH is native ETH. Both WBTC listings and the USDC borrow pause are recorded. No V2 wstETH or sUSDe listing was found. Compound III’s USDC deployment had no sUSDe collateral entry. Aave sUSDe uses category 2 here. Other Aave rows use base configuration.

Of 26 indexed Morpho candidates, 20 exposed a recognized nonzero pricing input or an active meta-oracle. 15 also passed the debt and scale screens. Unresolved markets, including the large anomalous 0xddac43c market, remain in the graph. Reported debt is contract state and need not be economically recoverable. See [method, provenance and limitations](../../discovery/README.md) and [graph](graph.json).
