# RESULTS_B10: multi-asset trend at matched risk (PREREG.md section 13)

PREREG.md SHA-256 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab at the start and 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab at the end (out/prereg.sha256: unchanged). lib*.py not edited. One registered run (181 s). Code SHA-256: b10_multi.py f058c3000c19, b10_data.py 77215140256d, b10_universe.py 0de44ce4e3d4. Fix round 1 (adversarial verification, 8 minor findings): one counted run of b10_fix1.py (175 s, SHA-256 eafa6c73c169; PREREG 2b8d6648194dc2bf before and 2b8d6648194dc2bf after); the registered files were asserted unchanged, every registered B10.2 / B10.3 cell was reproduced exactly (max abs diff 0.0e+00), and no verdict changed (sections 'Fix round 1' and 'Verification log').

## Verdicts

| arm | entry | family | verdict | label (out/power.csv) | power at delta* |
|---|---|---|---|---|---|
| B10.1 | multi_asset-H8 (deterministic gate) | deterministic | gate open: B10.2 runs | n/a | n/a |
| B10.2-D | multi_asset-H1V | F-MULTI | failed: own rule not met in 250|f0|S1, 250|f25|S1, 1000|f0|S1, 1000|f25|S1, 250|f0|S2, 250|f25|S2, 1000|f0|S2, 1000|f25|S2; F-MULTI gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000) | descriptive-shadow | 0.185 |
| B10.2-V | multi_asset-H1V | F-MULTI | failed: own rule not met in 250|f0|S1, 250|f25|S1, 1000|f0|S1, 1000|f25|S1, 250|f0|S2, 250|f25|S2, 1000|f0|S2, 1000|f25|S2; F-MULTI gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000); DSR < 0.95 | descriptive-shadow | 0.185 |
| B10.3 | multi_asset-H2V | F-MULTI | failed: own rule not met in U1|f0|S1, U1|f25|S1, U1|f0|S2, U1|f25|S2; F-MULTI gate not met (SPA p < 0.10 in S1 and S2: False; Holm max 1.000); DSR < 0.95; negative against V7ns in a stress subperiod; not testable in U2: the CEX.IO pair list could not be downloaded (2.1: recorded, no other source substituted); a pass needs both universes | descriptive-shadow | 0.040 |
| B10.4 | books_systematic-H8 (deterministic, conditional) | deterministic | not run (conditional) | n/a | n/a |

D6.4 program FDR printed beside every family verdict (out/D6/program_fdr.json): gate as written FDR 0.0, FWER 0.0, power 0.044; tighter gate applies: False; descriptive-only: False. Primary family test (D6.2): holm.
All three F-MULTI arms are labelled descriptive-shadow in the power table (power below 50% at delta*), so even a pass could create only a forward shadow family, never an owner proposal (2.12). B10 uses no event of the 2.7 crash registry, so the borderline set of L.1 does not apply here.

## Data, splits and joins (printed before any result)

- Candidates: 531 Binance USDT spot base assets from the fixed list in b10_universe.py (D-B10-1: the bucket listing host is not an allowed host), each probed on data.binance.vision; 529 symbols have daily klines up to 2025-12-08, giving 530 asset ids after splits and joins. Excluded before any download (D-B10-2): stablecoin (24); wrapped (6); fan_token (12); nft_token (1); leveraged_token (50).
- ETH: ETHUSDT#0 from 2017-08-17. Bitstamp ETH/USD first non-empty bar 2017-08-16; correlation of daily returns Binance vs Bitstamp 0.9967.
- CEX.IO pair list (U2): **the download failed on the run date (2026-12-17): RuntimeError('download failed: https://trade.cex.io/api/spot/rest-public/get_pairs_info: HTTP Error 403: Forbidden')**. lib.dl's request was refused by the site; per 2.1 the failure is recorded and no other source is substituted, so U2 is 'not run: data unavailable' and B10.3 cannot meet its pass rule (both universes are required).
- Universe panels: 530 asset ids; 0 in U2.
- Splits (B10 shared, corrected split rule D-B10-3): 9.

| symbol | old id | new id | old last | new first | gap days | move across | reason |
|---|---|---|---|---|---|---|---|
| BNXUSDT | BNXUSDT#0 | BNXUSDT#1 | 2023-02-16 | 2023-02-22 | 6 | -99.1% | move > 90% across a gap |
| COCOSUSDT | COCOSUSDT#0 | COCOSUSDT#1 | 2021-01-19 | 2021-01-23 | 4 | +129439.6% | move > 90% across a gap |
| CVCUSDT | CVCUSDT#0 | CVCUSDT#1 | 2022-12-09 | 2023-05-12 | 154 | -8.9% | gap >= 30 days |
| DREPUSDT | DREPUSDT#0 | DREPUSDT#1 | 2021-03-29 | 2021-04-02 | 4 | +10657.8% | move > 90% across a gap |
| FTTUSDT | FTTUSDT#0 | FTTUSDT#1 | 2022-11-15 | 2023-09-22 | 311 | -23.3% | gap >= 30 days |
| LUNAUSDT | LUNAUSDT#0 | LUNAUSDT#1 | 2022-05-13 | 2022-05-31 | 18 | +17739900.0% | move > 90% across a gap |
| QUICKUSDT | QUICKUSDT#0 | QUICKUSDT#1 | 2023-07-17 | 2023-07-21 | 4 | -99.9% | move > 90% across a gap |
| SUNUSDT | SUNUSDT#0 | SUNUSDT#1 | 2021-06-14 | 2021-06-18 | 4 | -99.9% | move > 90% across a gap |
| VIDTUSDT | VIDTUSDT#0 | VIDTUSDT#1 | 2022-10-31 | 2022-11-09 | 9 | -94.9% | move > 90% across a gap |

- Rename joins (known renames, joined only on continuous trading):

| old | new | old last | new first | gap days | move | joined | reason |
|---|---|---|---|---|---|---|---|
| BCHABC | BCH | 2019-11-28 | 2019-11-28 | 0 | +1.8% | yes | continuous trading (gap < 30 days, move <= 90%; 1-day handover overlap, the old symbol kept on it) |
| MATIC | POL | 2024-09-10 | 2024-09-13 | 3 | +8.3% | yes | continuous trading (gap < 30 days, move <= 90%) |
| RNDR | RENDER | 2024-07-22 | 2024-07-26 | 4 | -3.6% | yes | continuous trading (gap < 30 days, move <= 90%) |
| FTM | S | 2025-01-13 | 2025-01-16 | 3 | +11.8% | yes | continuous trading (gap < 30 days, move <= 90%) |
| EOS | A | 2025-05-26 | 2025-05-28 | 2 | -2.7% | yes | continuous trading (gap < 30 days, move <= 90%) |
| XZC | FIRO | 2021-01-25 | 2021-01-29 | 4 | -2.9% | yes | continuous trading (gap < 30 days, move <= 90%) |
| TOMO | VIC | 2023-11-20 | 2023-11-24 | 4 | -9.5% | yes | continuous trading (gap < 30 days, move <= 90%) |
| STRAT | STRAX | 2020-11-12 | 2020-11-18 | 6 | -11.8% | yes | continuous trading (gap < 30 days, move <= 90%) |

## B10.1 multi_asset-H8: correlation gate (deterministic)

Gross close-to-close R5 rule returns (D-B10-17), 2018-07-04 to 2025-12-08 (2715 days); R5 first defined: BTC 2012-07-03, ETH 2018-07-03.

| ETH source | rho | S_BTC | S_ETH | rho x S_BTC | lower co-exceed 5% | upper co-exceed 95% | rho down / up months | lower co-exc. down / up | upper co-exc. down / up | optimal-mix Sharpe gain | 50/50 Sharpe gain |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Binance ETHUSDT (decides) | 0.647 | 1.09 | 0.97 | 0.70 | 0.596 | 0.397 | 0.637 / 0.663 | 0.655 / 0.556 | 0.444 / 0.390 | +0.054 | +0.037 |
| Bitstamp ETH/USD (cross-check) | 0.652 | 1.08 | 0.98 | 0.71 | 0.603 | 0.397 | 0.639 / 0.669 | 0.636 / 0.580 | 0.389 / 0.398 | +0.059 | +0.044 |

rho on days both rules are invested (2030 days): 0.661; mean exposure BTC 0.44, ETH 0.40; equal-Sharpe factor sqrt(2/(1+rho)) 1.102. Co-exceedance under independence would be 0.05. BTC-tail days: lower 136, upper 136.

**Decision rule (pre-set):** rho >= 0.85: no; S_ETH < rho x S_BTC: no. **Gate open: B10.2 runs.**

## B10.2 multi_asset-H1V: two-coin trend core at matched volatility

Windows: S1: run from 2018-07-03, returns 2018-07-04..2021-12-31; S2: run from 2021-11-02, returns 2022-01-01..2025-12-08. Every number below is on the matched-volatility series (B10 shared, D-B10-9) unless marked unscaled.

| arm | USD | fee | window | n | arm CAGR | bench CAGR | dCAGR | arm MaxDD | bench MaxDD | dMaxDD [95% CI] | arm CVaR | bench CVaR | dCVaR (t, p) | dSharpe | k arm / bench | orders a year in the window: BTC half, ETH half / bench | own rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B10.2-D | 250 | f0 | S1 | 1277 | 76.7 | 62.4 | +14.3% | -34.4 | -32.9 | -1.5% [-9.3%, +19.1%] | -5.15 | -4.85 | -0.297% (-1.69, 0.955) | +0.20 | 0.85 / 0.95 | 51, 53 / 53 | no |
| B10.2-V | 250 | f0 | S1 | 1277 | 93.2 | 65.1 | +28.1% | -45.1 | -61.9 | +16.8% [-6.0%, +27.3%] | -6.17 | -6.23 | +0.055% (0.15, 0.408) | +0.35 | 0.97 / 0.82 | 49, 53 / 52 | no |
| B10.2-D | 250 | f25 | S1 | 1277 | 73.3 | 58.9 | +14.4% | -35.0 | -33.6 | -1.5% [-9.1%, +19.2%] | -5.16 | -4.86 | -0.303% (-1.71, 0.958) | +0.21 | 0.84 / 0.95 | 51, 53 / 53 | no |
| B10.2-V | 250 | f25 | S1 | 1277 | 88.8 | 70.6 | +18.2% | -43.3 | -50.7 | +7.4% [-8.2%, +18.0%] | -5.91 | -5.65 | -0.261% (-1.06, 0.873) | +0.23 | 0.96 / 0.83 | 40, 53 / 43 | no |
| B10.2-D | 1000 | f0 | S1 | 1277 | 76.7 | 62.2 | +14.5% | -34.3 | -32.9 | -1.4% [-9.2%, +18.5%] | -5.14 | -4.84 | -0.305% (-1.72, 0.959) | +0.20 | 0.85 / 0.95 | 53, 61 / 53 | no |
| B10.2-V | 1000 | f0 | S1 | 1277 | 93.3 | 65.6 | +27.7% | -45.4 | -61.7 | +16.3% [-6.0%, +26.7%] | -6.16 | -6.21 | +0.049% (0.14, 0.413) | +0.35 | 0.97 / 0.82 | 57, 61 / 58 | no |
| B10.2-D | 1000 | f25 | S1 | 1277 | 73.4 | 58.8 | +14.5% | -34.7 | -33.6 | -1.2% [-9.1%, +19.2%] | -5.15 | -4.84 | -0.312% (-1.76, 0.963) | +0.21 | 0.85 / 0.95 | 55, 61 / 55 | no |
| B10.2-V | 1000 | f25 | S1 | 1277 | 88.6 | 71.1 | +17.5% | -43.3 | -50.7 | +7.4% [-8.2%, +18.0%] | -5.91 | -5.64 | -0.271% (-1.13, 0.888) | +0.23 | 0.96 / 0.83 | 49, 61 / 50 | no |
| B10.2-D | 250 | f0 | S2 | 1438 | 14.5 | 10.1 | +4.4% | -27.0 | -27.4 | +0.4% [-9.2%, +13.6%] | -3.05 | -2.87 | -0.180% (-1.56, 0.949) | +0.15 | 0.93 / 0.92 | 53, 26 / 53 | no |
| B10.2-V | 250 | f0 | S2 | 1438 | 26.9 | 26.2 | +0.7% | -22.9 | -24.9 | +2.1% [-10.6%, +11.5%] | -3.51 | -3.52 | +0.007% (0.04, 0.476) | +0.03 | 0.97 / 0.80 | 45, 26 / 47 | no |
| B10.2-D | 250 | f25 | S2 | 1438 | 11.0 | 7.4 | +3.6% | -28.0 | -29.1 | +1.1% [-10.2%, +13.1%] | -3.09 | -2.88 | -0.209% (-1.78, 0.968) | +0.13 | 0.93 / 0.92 | 52, 26 / 53 | no |
| B10.2-V | 250 | f25 | S2 | 1438 | 23.6 | 25.5 | -1.8% | -24.0 | -24.9 | +0.8% [-13.4%, +8.4%] | -3.46 | -3.31 | -0.149% (-1.06, 0.867) | -0.06 | 0.97 / 0.81 | 32, 26 / 34 | no |
| B10.2-D | 1000 | f0 | S2 | 1438 | 13.6 | 10.8 | +2.8% | -26.9 | -27.1 | +0.2% [-10.8%, +11.8%] | -3.05 | -2.86 | -0.191% (-1.64, 0.956) | +0.09 | 0.93 / 0.91 | 53, 54 / 55 | no |
| B10.2-V | 1000 | f0 | S2 | 1438 | 26.3 | 26.6 | -0.3% | -23.9 | -24.4 | +0.4% [-11.6%, +10.4%] | -3.50 | -3.47 | -0.028% (-0.18, 0.554) | +0.00 | 0.97 / 0.79 | 52, 54 / 52 | no |
| B10.2-D | 1000 | f25 | S2 | 1438 | 10.9 | 8.1 | +2.8% | -28.2 | -28.8 | +0.7% [-10.7%, +12.6%] | -3.07 | -2.87 | -0.199% (-1.70, 0.961) | +0.10 | 0.93 / 0.91 | 53, 54 / 55 | no |
| B10.2-V | 1000 | f25 | S2 | 1438 | 23.6 | 26.0 | -2.4% | -25.6 | -24.3 | -1.3% [-13.9%, +8.5%] | -3.40 | -3.26 | -0.138% (-0.95, 0.835) | -0.07 | 0.97 / 0.80 | 40, 54 / 40 | no |

Percent units: CAGR, MaxDD and CVaR in % (CVaR = mean of the worst 5% of daily returns); d* = arm - benchmark (> 0 better for MaxDD and CVaR). Orders: every column counts orders inside [w0, w1] a year (the ETH half recounted in fix round 1, D-B10-26; the registered table printed its whole-run total, with S2's 60-day warm-up).

Own-rule conditions per cell (MaxDD >= 3 points better, its 95% CI above 0, dCVaR > 0 with p < 0.05 and t >= 3.8, CAGR >= benchmark - 1 point):

- B10.2-D: 250|f0|S1 not met, 250|f25|S1 not met, 1000|f0|S1 not met, 1000|f25|S1 not met, 250|f0|S2 not met, 250|f25|S2 not met, 1000|f0|S2 not met, 1000|f25|S2 not met
  - cells meeting each condition (of 8): maxdd_3pts 0, maxdd_ci 0, cvar_better 0, cvar_p 0, cvar_t 0, cagr_ni 8
- B10.2-V: 250|f0|S1 not met, 250|f25|S1 not met, 1000|f0|S1 not met, 1000|f25|S1 not met, 250|f0|S2 not met, 250|f25|S2 not met, 1000|f0|S2 not met, 1000|f25|S2 not met
  - cells meeting each condition (of 8): maxdd_3pts 4, maxdd_ci 0, cvar_better 3, cvar_p 0, cvar_t 0, cagr_ni 6

Feasibility at 85 USD (reported only; no bootstrap):

| arm | fee | window | arm CAGR | bench CAGR | dMaxDD | dCVaR | ETH-half orders in the window, a year (skipped by the minimum in the window) | ETH-half mean exposure |
|---|---|---|---|---|---|---|---|---|
| B10.2-D | f0 | S1 | 74.9 | 61.4 | -4.0% | -0.349% | 90, 26 (519) | 0.46 |
| B10.2-V | f0 | S1 | 88.9 | 63.6 | +11.0% | +0.016% | 90, 26 (519) | 0.46 |
| B10.2-D | f25 | S1 | 72.5 | 57.9 | -3.4% | -0.350% | 90, 26 (521) | 0.46 |
| B10.2-V | f25 | S1 | 87.0 | 70.3 | +3.5% | -0.307% | 90, 26 (521) | 0.46 |
| B10.2-D | f0 | S2 | 16.3 | 9.6 | +0.5% | -0.270% | 8, 2 (1054) | 0.35 |
| B10.2-V | f0 | S2 | 25.5 | 25.0 | +1.6% | +0.036% | 8, 2 (1054) | 0.35 |
| B10.2-D | f25 | S2 | 16.0 | 8.5 | +0.6% | -0.275% | 8, 2 (1054) | 0.35 |
| B10.2-V | f25 | S2 | 24.3 | 21.7 | +4.4% | -0.028% | 8, 2 (1054) | 0.35 |

Sensitivity (D-B10-5, descriptive): two never-rebalanced halves (sum of values) at 1,000 USD, 0% fee; and the Bitstamp ETH/USD cross-check (B10 shared, descriptive). The registered daily 50/50 rebalance is uncosted and favours the arm; fix round 1 charges it (D-B10-25, section Fix round 1):

| arm | window | no-rebalance dCVaR | dMaxDD | dCAGR | Bitstamp-ETH dCVaR | dMaxDD | dCAGR |
|---|---|---|---|---|---|---|---|
| B10.2-D | S1 | -0.361% | -1.1% | +14.1% | -0.299% | -1.1% | +14.9% |
| B10.2-V | S1 | +0.023% | +15.1% | +24.3% | +0.078% | +16.9% | +28.8% |
| B10.2-D | S2 | -0.195% | +0.6% | +2.1% | -0.177% | +0.4% | +2.9% |
| B10.2-V | S2 | -0.039% | +1.0% | -2.3% | -0.018% | +0.7% | -0.1% |

## B10.3 multi_asset-H2V: survivorship-free top-10 Combo basket vs V7ns at matched volatility

Windows: S1: run from 2018-11-02, returns 2019-01-01..2021-12-31; S2: run from 2021-11-02, returns 2022-01-01..2025-12-08. 1,000 USD; fees 0% / 0.25% plus the stressed 20 bp half-spread on the basket (V7ns at the engine's 2 bp); matched-volatility series.

| universe | fee | window | n | arm CAGR | V7ns CAGR | arm Calmar | V7ns Calmar | dCalmar | arm MaxDD | V7ns MaxDD | dMaxDD | arm CVaR | V7ns CVaR | dCVaR (t, p) | mean members / invested | orders a year in the window: basket (skips by the minimum a year) / V7ns | k arm / V7ns | own rule |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| U1 | f0 | S1 | 1096 | 76.2 | 41.5 | 3.08 | 0.80 | +2.27 | -24.8 | -51.6 | +26.8% | -4.99 | -5.58 | +0.592% (0.77, 0.216) | 9.3 / 0.36 | 979 (158) / 57 | 0.97 / 0.59 | no |
| U1 | f25 | S1 | 1096 | 70.3 | 54.4 | 2.70 | 1.47 | +1.23 | -26.1 | -37.1 | +11.0% | -4.95 | -4.87 | -0.079% (-0.16, 0.550) | 9.3 / 0.36 | 970 (182) / 48 | 0.96 / 0.60 | no |
| U1 | f0 | S2 | 1438 | 9.3 | 20.7 | 0.23 | 0.78 | -0.55 | -40.1 | -26.5 | -13.6% | -3.23 | -3.37 | +0.144% (0.50, 0.305) | 9.9 / 0.33 | 543 (1233) / 52 | 0.96 / 0.69 | no |
| U1 | f25 | S2 | 1438 | 5.6 | 22.4 | 0.13 | 1.01 | -0.88 | -43.0 | -22.1 | -20.9% | -3.27 | -3.21 | -0.060% (-0.23, 0.602) | 9.9 / 0.33 | 494 (1361) / 40 | 0.96 / 0.72 | no |

Own-rule conditions per cell (Calmar >= V7ns + 0.2, MaxDD no worse, dCVaR > 0 with p < 0.05 and t >= 3.8): U1|f0|S1 not met, U1|f25|S1 not met, U1|f0|S2 not met, U1|f25|S2 not met
Cells meeting each condition (of 4): calmar_02 2, maxdd_no_worse 2, cvar_better 2, cvar_p 0, cvar_t 0.
The basket starts thin: Binance listed most USDT pairs in 2018, so the 365-day listing rule leaves 2 to 6 eligible coins until May 2019 (the empty slots stay in cash; mean members over S1 9.3, out/B10/b10_3_membership.csv).

Stress subperiods (cut from the S2 run; D-B10-14: both dCVaR and the cumulative return difference must be >= 0):

| universe | fee | subperiod | n | dCVaR | cumulative return arm - V7ns | arm CAGR | V7ns CAGR | met |
|---|---|---|---|---|---|---|---|---|
| U1 | f0 | Y2022 | 365 | +0.712% | -22.1% | -28.0 | -5.9 | no |
| U1 | f0 | Y2025 | 342 | +0.436% | +9.0% | -8.1 | -17.6 | yes |
| U1 | f25 | Y2022 | 365 | +0.406% | -24.9% | -29.3 | -4.3 | no |
| U1 | f25 | Y2025 | 342 | +0.316% | +0.5% | -10.2 | -10.8 | yes |

Specification curve (2.11 d, replaces PBO, never selects; D-B10-18): sign of dCVaR at matched vol over N in {5, 10, 20} x monthly / weekly:

| universe | fee | window | specs | same sign as main | share | >= 70% |
|---|---|---|---|---|---|---|
| U1 | f0 | S1 | 6 | 6 | 1.00 | yes |
| U1 | f0 | S2 | 6 | 4 | 0.67 | no |
| U1 | f25 | S1 | 6 | 6 | 1.00 | yes |
| U1 | f25 | S2 | 6 | 6 | 1.00 | yes |

| universe | fee | window | spec | dCVaR | dCalmar |
|---|---|---|---|---|---|
| U1 | f0 | S1 | N5-monthly | +0.340% | +1.53 |
| U1 | f0 | S1 | N5-weekly | +0.322% | +1.43 |
| U1 | f0 | S1 | N10-monthly (main) | +0.592% | +2.27 |
| U1 | f0 | S1 | N10-weekly | +0.382% | +1.94 |
| U1 | f0 | S1 | N20-monthly | +0.227% | +2.09 |
| U1 | f0 | S1 | N20-weekly | +0.230% | +2.23 |
| U1 | f25 | S1 | N5-monthly | -0.361% | +0.53 |
| U1 | f25 | S1 | N5-weekly | -0.358% | +0.26 |
| U1 | f25 | S1 | N10-monthly (main) | -0.079% | +1.23 |
| U1 | f25 | S1 | N10-weekly | -0.302% | +0.94 |
| U1 | f25 | S1 | N20-monthly | -0.445% | +1.29 |
| U1 | f25 | S1 | N20-weekly | -0.418% | +1.45 |
| U1 | f0 | S2 | N5-monthly | +0.071% | -0.54 |
| U1 | f0 | S2 | N5-weekly | +0.009% | -0.58 |
| U1 | f0 | S2 | N10-monthly (main) | +0.144% | -0.55 |
| U1 | f0 | S2 | N10-weekly | +0.059% | -0.54 |
| U1 | f0 | S2 | N20-monthly | -0.041% | -0.99 |
| U1 | f0 | S2 | N20-weekly | -0.030% | -1.03 |
| U1 | f25 | S2 | N5-monthly | -0.144% | -0.71 |
| U1 | f25 | S2 | N5-weekly | -0.170% | -0.62 |
| U1 | f25 | S2 | N10-monthly (main) | -0.060% | -0.88 |
| U1 | f25 | S2 | N10-weekly | -0.099% | -0.70 |
| U1 | f25 | S2 | N20-monthly | -0.235% | -1.14 |
| U1 | f25 | S2 | N20-weekly | -0.242% | -1.20 |

Feasibility at 85 and 250 USD (reported only; no bootstrap):

| universe | USD | fee | window | arm CAGR | V7ns CAGR | V7ns CAGR unscaled | dMaxDD | dCVaR | dCalmar | basket orders, whole run (skipped by the 10 USD minimum) | mean invested |
|---|---|---|---|---|---|---|---|---|---|---|---|
| U1 | 85 | f0 | S1 | 0.0 | 0.0 | 120.7 | +0.0% | +0.000% | n/a | 0 (7807) | 0.00 |
| U1 | 250 | f0 | S1 | 71.4 | 41.0 | 121.3 | +22.0% | +0.371% | +1.58 | 980 (5627) | 0.38 |
| U1 | 85 | f25 | S1 | 0.0 | 0.0 | 124.7 | +0.0% | +0.000% | n/a | 0 (7807) | 0.00 |
| U1 | 250 | f25 | S1 | 68.2 | 54.4 | 124.3 | +7.3% | -0.281% | +0.80 | 952 (5696) | 0.38 |
| U1 | 85 | f0 | S2 | 0.0 | 0.0 | 43.4 | +0.0% | +0.000% | n/a | 0 (10826) | 0.00 |
| U1 | 250 | f0 | S2 | -2.6 | 25.0 | 43.7 | -21.0% | +0.077% | -1.06 | 114 (12547) | 0.37 |
| U1 | 85 | f25 | S2 | 0.0 | 0.0 | 41.0 | +0.0% | +0.000% | n/a | 0 (10826) | 0.00 |
| U1 | 250 | f25 | S2 | -2.0 | 25.9 | 41.2 | -18.6% | -0.143% | -1.02 | 112 (12553) | 0.36 |

At 85 USD the ten slots hold 8.5 USD each, below the 10 USD minimum, so the basket never trades; its sigma-hat is then 0, and the literal matched-volatility rule (D-B10-9) scales V7ns to zero as well, which is why both scaled CAGRs read 0.0: an artifact of the rule, not a measurement. The unscaled V7ns CAGR is printed beside (fix round 1, finding 8). The 85 USD rows show only that the basket is not feasible at that size; they decide nothing.

Membership at each monthly rebalance (main spec, 0% fee): out/B10/b10_3_membership.csv.

## Family F-MULTI (SPA gate, Holm primary, StepM cross-check, DSR)

| window | cells | days | span | SPA p (consistent) [lower, upper] |
|---|---|---|---|---|
| S1 | 10 | 1277 | 2018-07-04..2021-12-31 | 0.4258 [0.2736, 0.4258] |
| S2 | 10 | 1438 | 2022-01-01..2025-12-08 | 0.5398 [0.3864, 0.5398] |

| arm | p (max over cells) S1 / S2 | Holm-adjusted S1 / S2 | StepM max adj. p | SPA gate (< 0.10 both) | gate met | DSR (S2 cells) | DSR needed | label |
|---|---|---|---|---|---|---|---|---|
| B10.2-D | 0.9588 / 0.9150 | 1.0000 / 1.0000 | 0.9566 | no | no | 250|f0|S2: 0.037, 250|f25|S2: 0.020, 1000|f0|S2: 0.030, 1000|f25|S2: 0.027 | no | descriptive-shadow |
| B10.2-V | 0.6846 / 0.6497 | 1.0000 / 1.0000 | 0.8706 | no | no | 250|f0|S2: 0.380, 250|f25|S2: 0.091, 1000|f0|S2: 0.316, 1000|f25|S2: 0.090 | yes | descriptive-shadow |
| B10.3 | 0.4502 / 0.6448 | 1.0000 / 1.0000 | 0.8374 | no | no | U1|f0|S2: 0.371, U1|f25|S2: 0.100 | yes | descriptive-shadow |

DSR N = 3 (the register's F-MULTI count; no BACKFILL line maps to F-MULTI, 2.9). PBO not computed (fewer than 4 arms; B10.3 is one configuration, its specification curve replaces PBO). The S2 d_t of each cell: out/B10/b10_dt_daily.csv. D6.4 program FDR beside this verdict: 0.0 (tighter gate applies: False).

## S3 (kill-only, 2.3)

Not read: no arm met every S1 / S2 condition, so the S3 kill rule has no candidate (D-B10-16); no vault_open is counted for B10.

## B10.4 books_systematic-H8 (deterministic, conditional)

not run (conditional): runs only if B10.2 or B10.3 passes; neither passed, so no trial is registered

## Fix round 1 (adversarial verification: eight minor findings, no serious one)

The verifier found eight minor issues (the Verification log below lists each and its outcome). b10_fix1.py (one counted run on real data after a synthetic `dev` run, 2.13) recomputed every registered B10.2 cell at 250 and 1,000 USD and every B10.3 cell with b10_multi's own functions and reproduced them exactly (max abs diff 0.0e+00 over point estimates, bootstrap t, p and CIs; 36 runs of the order-recording simulator copy asserted equal to b10_multi.sim_book). It then printed three descriptive readings beside the registered cells (lag1, fixlot, rebalcost) and recounted the turnover inside the windows. No registered number changed and no verdict was re-chosen. It was stated before the run that no reading could change a verdict: every F-MULTI arm needs the family gate (SPA p < 0.10 in S1 and S2; the registered cells give 0.43 and 0.54), B10.2 also needs every 250 USD cell (all fail), and B10.3 also needs U2 (not run). Trials (2.9, 2.14): one infrastructure key (reproduction, timing input checks, turnover recount) and 8 counted F-MULTI variants (note "fix round 1"), each registered before it ran and marked "ran" (descriptive, no verdict of its own); they enter the F-MULTI count N from now on.

Variants (own-rule tallies are descriptive):

| variant | what | cells | own rule met | dCVaR > 0 | max dCVaR t |
|---|---|---|---|---|---|
| B10.2-D|rebalcost | the daily 50/50 rebalance of the two halves charged at the cell fee + 2 bp (finding 3) | 8 | 0 | 0 | -1.56 |
| B10.2-D|lag1 | ETH / basket signals, member schedule and exits acted on one day late (the arm acts on older information than the engine; finding 1) | 8 | 0 | 0 | -1.60 |
| B10.2-D|fixlot | PREREG 2.6 default at 1,000 USD: a fixed 10 USD minimum on every order of arm and benchmark (finding 2) | 4 | 0 | 0 | -1.63 |
| B10.2-V|rebalcost | the daily 50/50 rebalance of the two halves charged at the cell fee + 2 bp (finding 3) | 8 | 0 | 3 | 0.15 |
| B10.2-V|lag1 | ETH / basket signals, member schedule and exits acted on one day late (the arm acts on older information than the engine; finding 1) | 8 | 0 | 2 | 0.16 |
| B10.2-V|fixlot | PREREG 2.6 default at 1,000 USD: a fixed 10 USD minimum on every order of arm and benchmark (finding 2) | 4 | 0 | 1 | 0.14 |
| B10.3|lag1 | ETH / basket signals, member schedule and exits acted on one day late (the arm acts on older information than the engine; finding 1) | 4 | 0 | 2 | 0.66 |
| B10.3|fixlot | PREREG 2.6 default at 1,000 USD: a fixed 10 USD minimum on every order of arm and benchmark (finding 2) | 4 | 0 | 2 | 0.77 |

The register names the lag1 variants "benchmark-favourable timing bound" in the information-timing sense (a day against the engine's 5 minutes); as shown below, the realised effect of the delay is mixed.

### Finding 1: execution timing of the daily simulator (D-B10-23)

- The engine (the BTC half of both B10.2 arms, R5 and V7ns as benchmarks) rebalances its core only on the first 5-minute bar of a UTC day, at that bar's close, with the previous day's target (lib_engine.bar_of_day). Input check: an R5 engine run (1,000 USD, cex0, from 2021-11-02) made 284 trades, 284 of them core, at these minutes after 00:00 UTC (minute, count): [[5.0, 284]]. So the engine fills one 5-minute bar after the close that set its target.
- The daily simulator (the ETH half of B10.2, the B10.3 basket) fills at the same close that produced its signal (D-B10-6). The gap is one 5-minute bar, not a day, but it favours the arm side: a fill at the signal's own price, with no time to compute and send the order, cannot be realised. This asymmetry was not named in the registered RESULTS; it is named here and in D-B10-6.
- Size of the gap in the input klines, |Binance open of day t+1 / close of day t - 1|: ETH S1 median 0.53 bp, mean 1.19 bp, 99% 10.6 bp, n 1277; ETH S2 median 0.03 bp, mean 0.05 bp, 99% 0.9 bp, n 1438; the basket's coins 2019-2025 median 1.42 bp, mean 4.00 bp, 99% 38.2 bp, n 109960. Filling at the next day's Binance open (the first trade after midnight) is therefore within about 1 bp of the registered fill; the real cost of the asymmetry is the price move over the minutes a real order needs, which daily klines cannot measure.
- Reading from the other side (variant lag1): the ETH and basket signals, and the basket's member schedule and exit signals, acted on one whole day later (at the next close). The arm then uses older information than the engine benchmark (a day against 5 minutes). Between them, the registered cells and these bracket a timing-matched comparison in information timing; they need not bracket it in outcome, since a day's delay can help or hurt a trend rule in a given sample.

| arm | USD|fee|window | dCAGR | dMaxDD [95% CI] | dCVaR (t, p) | registered dCVaR | own rule |
|---|---|---|---|---|---|---|
| B10.2-D | 250|f0|S1 | +16.6% | -0.3% [-8.2%, +20.6%] | -0.327% (-1.85, 0.968) | -0.297% | no |
| B10.2-D | 250|f25|S1 | +16.8% | -0.3% [-8.0%, +21.3%] | -0.326% (-1.85, 0.968) | -0.303% | no |
| B10.2-D | 1000|f0|S1 | +17.2% | +0.0% [-8.1%, +20.6%] | -0.332% (-1.87, 0.972) | -0.305% | no |
| B10.2-D | 1000|f25|S1 | +17.1% | +0.2% [-8.1%, +21.3%] | -0.333% (-1.89, 0.973) | -0.312% | no |
| B10.2-D | 250|f0|S2 | +3.1% | -2.1% [-10.4%, +12.5%] | -0.207% (-1.78, 0.971) | -0.180% | no |
| B10.2-D | 250|f25|S2 | +4.8% | +1.4% [-9.0%, +14.8%] | -0.189% (-1.60, 0.950) | -0.209% | no |
| B10.2-D | 1000|f0|S2 | +3.0% | -0.5% [-10.8%, +11.9%] | -0.220% (-1.76, 0.968) | -0.191% | no |
| B10.2-D | 1000|f25|S2 | +3.0% | -0.0% [-10.8%, +12.8%] | -0.220% (-1.76, 0.967) | -0.199% | no |
| B10.2-V | 250|f0|S1 | +31.2% | +17.5% [-5.6%, +29.1%] | +0.059% (0.16, 0.408) | +0.055% | no |
| B10.2-V | 250|f25|S1 | +20.7% | +8.7% [-7.5%, +19.1%] | -0.251% (-0.99, 0.855) | -0.261% | no |
| B10.2-V | 1000|f0|S1 | +31.2% | +17.2% [-5.5%, +28.5%] | +0.057% (0.16, 0.411) | +0.049% | no |
| B10.2-V | 1000|f25|S1 | +20.2% | +8.9% [-7.5%, +19.0%] | -0.259% (-1.05, 0.872) | -0.271% | no |
| B10.2-V | 250|f0|S2 | -1.5% | -0.9% [-11.7%, +9.7%] | -0.061% (-0.44, 0.672) | +0.007% | no |
| B10.2-V | 250|f25|S2 | -1.1% | +0.4% [-12.4%, +9.0%] | -0.142% (-1.07, 0.867) | -0.149% | no |
| B10.2-V | 1000|f0|S2 | -0.9% | -0.4% [-11.3%, +9.4%] | -0.078% (-0.55, 0.708) | -0.028% | no |
| B10.2-V | 1000|f25|S2 | -2.7% | -2.0% [-13.7%, +8.1%] | -0.173% (-1.24, 0.895) | -0.138% | no |
| B10.3 | U1|f0|S1 | +35.5% | +25.4% [-10.2%, +43.6%] | +0.512% (0.66, 0.238) | +0.592% | no |
| B10.3 | U1|f25|S1 | +16.4% | +9.8% [-13.4%, +23.0%] | -0.154% (-0.30, 0.604) | -0.079% | no |
| B10.3 | U1|f0|S2 | -13.9% | -13.1% [-34.5%, +10.0%] | +0.080% (0.30, 0.374) | +0.144% | no |
| B10.3 | U1|f25|S2 | -17.8% | -19.7% [-38.6%, +6.1%] | -0.091% (-0.35, 0.642) | -0.060% | no |

- B10.3 lag1 U1|f0|S2 stress subperiod Y2022: dCVaR +0.520%, cumulative return arm - V7ns -25.3%, met no.
- B10.3 lag1 U1|f0|S2 stress subperiod Y2025: dCVaR +0.529%, cumulative return arm - V7ns +9.6%, met yes.
- B10.3 lag1 U1|f25|S2 stress subperiod Y2022: dCVaR +0.299%, cumulative return arm - V7ns -27.1%, met no.
- B10.3 lag1 U1|f25|S2 stress subperiod Y2025: dCVaR +0.398%, cumulative return arm - V7ns +1.3%, met yes.

Own-rule conditions that differ from the registered cell: B10.2-V|250|f0|S2 cvar_better, B10.2-V|250|f0|S2 cagr_ni. Largest differences: dCVaR 0.079 percentage points, dCAGR 3.5 points, dMaxDD 3.0 points.

No lagged cell meets its own rule (B10.2-D: dCVaR negative in all 8 cells; B10.2-V: largest dCVaR t 0.16; B10.3: largest t 0.66, and 2022 stays negative). The delay does not move every number against the arm (B10.2-D's S1 dCAGR rises from about +14 to about +17 points), so the sign of the timing effect is sample-dependent; every reading on either side of the timing fails by a wide margin (t needs 3.8). The verdicts stand. A future rerun should fill the ETH and basket signals on the next day's first 5-minute bar (Binance 5-minute klines), as the engine does.

### Finding 2: the 2.6 fixed lot at 1,000 USD (D-B10-24)

PREREG 2.6 makes the fixed lot the default at 1,000 USD and reports the price-dependent minimum (the hook) beside it; the registered run (D-B10-7) used the hook at every capital, reading B10 shared's "real per-coin minimum orders" as overriding 2.6, and did not report the 2.6 default. Reported here (variant fixlot): lib_engine's 'fixed' rule (a 10 USD minimum, no BTC-unit term; batch L's reading of 2.6 and A2) on every BTC engine run of the 1,000 USD account (B10.2's BTC half at 500 USD and its benchmark at 1,000 USD; B10.3's V7ns), and by the same rule a flat 10 USD minimum in the daily simulator (the ETH half; the basket's BTC and ETH).

| arm | USD|fee|window | dCAGR | dMaxDD [95% CI] | dCVaR (t, p) | registered (hook) dCVaR | orders a year: BTC half, ETH half / bench (B10.2); basket / V7ns (B10.3) | own rule |
|---|---|---|---|---|---|---|---|
| B10.2-D | 1000|f0|S1 | +14.5% | -1.4% [-9.2%, +18.5%] | -0.305% (-1.72, 0.959) | -0.305% | 53, 61 / 53 | no |
| B10.2-D | 1000|f25|S1 | +14.5% | -1.2% [-9.1%, +19.2%] | -0.312% (-1.76, 0.963) | -0.312% | 55, 61 / 55 | no |
| B10.2-D | 1000|f0|S2 | +2.8% | +0.2% [-10.9%, +11.8%] | -0.190% (-1.63, 0.954) | -0.191% | 54, 57 / 55 | no |
| B10.2-D | 1000|f25|S2 | +2.9% | +0.6% [-10.7%, +12.6%] | -0.198% (-1.69, 0.960) | -0.199% | 54, 57 / 55 | no |
| B10.2-V | 1000|f0|S1 | +27.7% | +16.3% [-6.0%, +26.7%] | +0.049% (0.14, 0.413) | +0.049% | 57, 61 / 58 | no |
| B10.2-V | 1000|f25|S1 | +17.5% | +7.4% [-8.2%, +18.0%] | -0.271% (-1.13, 0.888) | -0.271% | 49, 61 / 50 | no |
| B10.2-V | 1000|f0|S2 | -0.2% | +0.5% [-11.6%, +10.4%] | -0.028% (-0.18, 0.553) | -0.028% | 51, 57 / 52 | no |
| B10.2-V | 1000|f25|S2 | -2.3% | -1.3% [-13.8%, +8.5%] | -0.138% (-0.95, 0.836) | -0.138% | 40, 57 / 40 | no |
| B10.3 | U1|f0|S1 | +34.8% | +26.8% [-11.5%, +43.5%] | +0.592% (0.77, 0.216) | +0.592% | 981 / 57 | no |
| B10.3 | U1|f25|S1 | +16.0% | +11.0% [-14.5%, +22.2%] | -0.079% (-0.15, 0.549) | -0.079% | 972 / 48 | no |
| B10.3 | U1|f0|S2 | -11.9% | -14.2% [-33.4%, +10.5%] | +0.145% (0.50, 0.302) | +0.144% | 613 / 52 | no |
| B10.3 | U1|f25|S2 | -16.9% | -21.0% [-38.2%, +6.1%] | -0.052% (-0.20, 0.591) | -0.060% | 562 / 40 | no |

- B10.3 fixlot U1|f0|S2 stress subperiod Y2022: dCVaR +0.728%, cumulative return arm - V7ns -21.8%, met no.
- B10.3 fixlot U1|f0|S2 stress subperiod Y2025: dCVaR +0.406%, cumulative return arm - V7ns +7.5%, met yes.
- B10.3 fixlot U1|f25|S2 stress subperiod Y2022: dCVaR +0.416%, cumulative return arm - V7ns -24.9%, met no.
- B10.3 fixlot U1|f25|S2 stress subperiod Y2025: dCVaR +0.301%, cumulative return arm - V7ns -1.1%, met no.

For the BTC engine at 500 and 1,000 USD the minimum rarely binds (its 2% band is already 10 to 20 USD); in the basket only BTC's and ETH's minimum changes. The fixed-lot cells differ from the registered ones by at most 0.008 percentage points in dCVaR, 0.5 points in dCAGR and 0.6 points in dMaxDD; own-rule conditions that differ from the registered cell: none. None meets its own rule. The 2.6 default would not have changed any verdict.

### Finding 3: the daily 50/50 rebalance, costed (D-B10-25)

The registered two-coin book (D-B10-5) is rebalanced to 50/50 every day at no cost, an arm-favourable assumption. On one account a transfer T between the halves moves cash, but each half's target is its exposure x times its own value, so the giving half sells about x_give T and the receiving half buys about x_recv T. Charged here (variant rebalcost): T / V = |r_BTC-half - r_ETH-half| / 4 a day and cost = (fee + 2 bp) x (x_BTC-half + x_ETH-half) x T / V, with the halves' end-of-day exposures; the 2% band is ignored, so this overstates the extra trading. With the never-rebalanced sum (D-B10-5, uncosted, no rebalance) on the other side, the two bracket a real 50/50 book.

| arm | USD|fee|window | dCAGR | dMaxDD [95% CI] | dCVaR (t, p) | registered dCVaR | transfer / traded / cost a year (% of the book) | own rule |
|---|---|---|---|---|---|---|---|
| B10.2-D | 250|f0|S1 | +14.2% | -1.5% [-9.3%, +19.1%] | -0.298% (-1.69, 0.955) | -0.297% | 115% / 150% / 0.03% | no |
| B10.2-D | 250|f25|S1 | +13.8% | -1.5% [-9.2%, +19.2%] | -0.307% (-1.72, 0.960) | -0.303% | 116% / 151% / 0.41% | no |
| B10.2-D | 1000|f0|S1 | +14.5% | -1.4% [-9.3%, +18.5%] | -0.305% (-1.72, 0.959) | -0.305% | 115% / 150% / 0.03% | no |
| B10.2-D | 1000|f25|S1 | +13.9% | -1.2% [-9.3%, +19.2%] | -0.316% (-1.78, 0.965) | -0.312% | 115% / 150% / 0.40% | no |
| B10.2-D | 250|f0|S2 | +4.4% | +0.4% [-9.2%, +13.5%] | -0.180% (-1.56, 0.949) | -0.180% | 62% / 72% / 0.01% | no |
| B10.2-D | 250|f25|S2 | +3.4% | +1.1% [-10.3%, +12.9%] | -0.210% (-1.79, 0.969) | -0.209% | 63% / 73% / 0.20% | no |
| B10.2-D | 1000|f0|S2 | +2.8% | +0.2% [-10.8%, +11.8%] | -0.191% (-1.64, 0.957) | -0.191% | 62% / 73% / 0.01% | no |
| B10.2-D | 1000|f25|S2 | +2.6% | +0.6% [-10.9%, +12.4%] | -0.201% (-1.71, 0.962) | -0.199% | 62% / 73% / 0.20% | no |
| B10.2-V | 250|f0|S1 | +28.0% | +16.8% [-6.0%, +27.3%] | +0.055% (0.15, 0.408) | +0.055% | 151% / 205% / 0.04% | no |
| B10.2-V | 250|f25|S1 | +17.3% | +7.2% [-8.3%, +17.8%] | -0.266% (-1.08, 0.877) | -0.261% | 148% / 199% / 0.54% | no |
| B10.2-V | 1000|f0|S1 | +27.6% | +16.3% [-6.0%, +26.7%] | +0.049% (0.14, 0.414) | +0.049% | 151% / 204% / 0.04% | no |
| B10.2-V | 1000|f25|S1 | +16.5% | +7.3% [-8.3%, +17.9%] | -0.275% (-1.15, 0.892) | -0.271% | 148% / 199% / 0.54% | no |
| B10.2-V | 250|f0|S2 | +0.7% | +2.0% [-10.7%, +11.4%] | +0.007% (0.04, 0.476) | +0.007% | 88% / 106% / 0.02% | no |
| B10.2-V | 250|f25|S2 | -2.2% | +0.7% [-13.7%, +8.2%] | -0.151% (-1.08, 0.871) | -0.149% | 84% / 100% / 0.27% | no |
| B10.2-V | 1000|f0|S2 | -0.3% | +0.4% [-11.6%, +10.4%] | -0.028% (-0.18, 0.554) | -0.028% | 90% / 108% / 0.02% | no |
| B10.2-V | 1000|f25|S2 | -2.7% | -1.4% [-14.1%, +8.3%] | -0.140% (-0.96, 0.838) | -0.138% | 85% / 102% / 0.28% | no |

The cost is at most 0.54% of the book a year at the 0.25% fee and 0.04% at 0% + 2 bp. Against the registered cells it moves dCVaR by at most 0.005 percentage points, dCAGR by at most 0.9 points and dMaxDD by at most 0.1 points; own-rule conditions that differ from the registered cell: none. The verdicts stand.

### Finding 4: turnover inside the window (D-B10-26)

The registered B10.2 table printed the ETH half's whole-run order count (S2 includes the 60-day warm-up) beside per-year in-window counts for the BTC half and the benchmark; the B10.3 table printed the basket's whole-run count beside V7ns's per-year count. Recounted with the order days of the simulator copy: every orders column above is now orders inside [w0, w1] a year.

| cell | ETH half: orders in the window | a year | skipped by the minimum in the window | registered whole-run total |
|---|---|---|---|---|
| 250|f0|S1 | 186 | 53.2 | 100 | 187 |
| 250|f25|S1 | 184 | 52.6 | 107 | 185 |
| 1000|f0|S1 | 213 | 60.9 | 0 | 214 |
| 1000|f25|S1 | 214 | 61.2 | 0 | 215 |
| 85|f0|S1 | 90 | 25.7 | 519 | 90 |
| 85|f25|S1 | 90 | 25.7 | 521 | 90 |
| 250|f0|S2 | 104 | 26.4 | 560 | 107 |
| 250|f25|S2 | 101 | 25.6 | 552 | 104 |
| 1000|f0|S2 | 213 | 54.1 | 69 | 222 |
| 1000|f25|S2 | 213 | 54.1 | 69 | 222 |
| 85|f0|S2 | 8 | 2.0 | 1054 | 9 |
| 85|f25|S2 | 8 | 2.0 | 1054 | 9 |

| cell | basket: orders in the window | a year | skipped by the minimum in the window | registered whole-run total | V7ns a year |
|---|---|---|---|---|---|
| U1|f0|S1 | 2940 | 979 | 474 | 2965 | 57 |
| U1|f25|S1 | 2913 | 970 | 547 | 2938 | 48 |
| U1|f0|S2 | 2138 | 543 | 4859 | 2243 | 52 |
| U1|f25|S2 | 1946 | 494 | 5362 | 2050 | 40 |

The ETH half trades about as often as the BTC half and the benchmark (25 to 61 orders a year at 250 and 1,000 USD); the basket trades 10 to 25 times as often as V7ns. The pass already required both fee levels (2.6).

## Deviations and implementation choices (2.14)

Fixed before the registered run; the full text is in the docstrings of b10_multi.py, b10_data.py and b10_universe.py.

- D-B10-1 Universe enumeration: data.binance.vision's bucket listing is served from a host outside the allowed list, so "every USDT pair" is replaced by a fixed candidate list of Binance USDT spot base assets (listed and delisted, written before any download, b10_universe.py) probed on data.binance.vision. A coin missing from the list can never enter the universe; delisted coins on the list enter and leave as the data show.
- D-B10-2 Exclusion readings: stablecoins include fiat and pegged tokens (PAXG); wrapped tokens include staking receipts; NFT tokens = NFT or NFT-collection tokens (APENFT), not gaming or metaverse platform coins; Binance leveraged tokens excluded as non-coins (the note's hygiene rule R7).
- D-B10-3 lib.split_assets unit bug (the one B1 fixed as split_assets_b1): corrected copy split_assets_b10 in b10_data.py; lib.py not edited. BCC -> BCHABC is a fork (BCHSV was distributed beside it) and is not joined.
- D-B10-4 Prices: BTC sleeves through the engine on Bitstamp (V7ns; R5 as the whole engine target, B4.3's C4 construction); ETH and the basket coins on Binance 1d klines; Bitstamp ETH/USD cross-check only.
- D-B10-5 "50/50 risk budget" read as equal capital, two halves of C/2 rebalanced daily without cost; the never-rebalanced sum reported beside. The uncosted daily rebalance favours the arm (fix round 1, finding 3: costed reading D-B10-25).
- D-B10-6 Daily simulator: signal at close t traded at close t (+- 2 bp or the 20 bp stress), 2% band of the slot value, real per-coin minimums, no sells below the minimum (dust), buys capped by the slot's cash, signals rounded to 0.01. A basket coin whose Combo is not yet defined (fewer than 360 kline rows after gaps) is held in cash. This timing favours the arm: the engine sleeves (BTC half, R5 and V7ns benchmarks) fill one 5-minute bar after the close that sets their target (fix round 1, finding 1: D-B10-23).
- D-B10-7 Engine minimum: the price-dependent CEX.IO minimum at every capital (B10 shared's real per-coin minimums), arm and benchmark alike. PREREG 2.6 makes the fixed lot the default at 1,000 USD with the hook reported beside; the registered run did not report that default (fix round 1, finding 2: D-B10-24 reports it).
- D-B10-8 Fresh runs per window started 60 days early (trailing sigma-hat on the first window day); B10.2 S1 starts when ETH's R5 exists (no warm-up; sigma-hat over >= 20 available days, scale 1 before).
- D-B10-9 Matched volatility as written (B10 shared) on net daily returns; the scaling's own rebalancing is not costed; a zero-sigma side sets the target to 0.
- D-B10-10 B10.2 must pass at 250 and 1,000 USD (stricter reading of an entry that names both sizes but no size in its pass); 85 USD feasibility only.
- D-B10-11 MaxDD "CI excluding 0" = the 95% paired stationary-bootstrap percentile CI.
- D-B10-12 Universe mechanics (rebalance at month-end closes and the run's first close; exit floor applied at entry; no incumbent preference; daily exits; delisting exits at the last kline; slots float between rebalances).
- D-B10-13 U2 membership by any of an asset's names; today's CEX.IO list (look-ahead in membership, as the PREREG states).
- D-B10-14 Stress subperiods: both dCVaR and the cumulative return difference >= 0 (stricter reading).
- D-B10-15 F-MULTI on the matched-vol d_t: SPA per window over all run member cells, each arm's p the max over its cells, Holm primary (D6.2), StepM reported, DSR only binding for shadow-creating arms ((V), B10.3).
- D-B10-16 S3 computed only for an arm meeting every S1 / S2 condition and the family gate; vault_open only then.
- D-B10-17 B10.1 on gross close-to-close rule returns; co-exceedance at whole-span quantiles, split by BTC-down / BTC-up calendar months.
- D-B10-18 Specification curve: >= 70% of the 6 specs with the main spec's dCVaR sign in every universe x fee x window (kill-only, survivors).
- D-B10-19 Turnover reported per cell; the pass already needs both fee levels (2.6).
- D-B10-20 B10.4 construction (naive nearest-lot rounding vs Carver greedy on the trailing 60-day covariance), only if a pass.
- D-B10-21 The CEX.IO pair list (U2) is requested only through lib.dl (urllib's default client). If the site refuses it, the failure is recorded and U2 is not run (2.1: no other source and no other client is substituted); B10.3 then cannot meet its pass rule, which needs both universes.
- D-B10-22 Bitstamp ETH/USD: the downloaded daily bars are non-empty from 2017-08-16, not from 2018-07-02 as the parenthesis of B10 shared says (that date looks like the in-repo test's start after warm-up); the cross-check uses the data's first non-empty bar. Cross-check only, decides nothing.
- D-B10-23 (fix round 1, finding 1) Execution timing: the simulator's same-close fill is named as an arm-favourable timing difference (one 5-minute bar against the engine); a one-day-lag reading of every B10.2 and B10.3 cell is reported beside (counted variants, descriptive).
- D-B10-24 (fix round 1, finding 2) The 2.6 default at 1,000 USD (lib_engine's fixed 10 USD minimum on every BTC engine run of the account, and a flat 10 USD minimum in the simulator) reported for B10.2-D, B10.2-V and B10.3 (counted variants, descriptive).
- D-B10-25 (fix round 1, finding 3) The daily 50/50 rebalance charged at the cell fee + 2 bp on (x_BTC-half + x_ETH-half) x |r_BTC-half - r_ETH-half| / 4 a day (band ignored: an upper bound), every B10.2 cell (counted variants, descriptive).
- D-B10-26 (fix round 1, finding 4) Orders counted inside [w0, w1] a year for the ETH half and the B10.3 basket, like the BTC half and the benchmarks (a copy of sim_book that records order days, asserted equal to sim_book on every run).

## Process notes (disclosed for the record)

- Blinding (2.13): the pipeline was developed on synthetic klines and synthetic engine paths in throw-away registers (b10_multi.py dev, including forced open / closed gates and a forced pass to exercise S3 and B10.4). On real data, before the registered run, only inputs were looked at: the download counts, the split and join list, and a neutral engine check (the engine reproduces the L.5 V7ns benchmark at 1,000 USD exactly; the R5 replace-hook run completes). No arm outcome was computed or printed before the run; results were written once.
- Join rule fixed on input data before the run: the first join rule required a gap of at least one day, and the input check showed BCHABC and BCH both trading on 2019-11-28 (a one-day handover). Since B10 shared names BCHABC -> BCH as the example of a join, the rule was widened to allow a handover overlap of up to 7 days (the old symbol kept on the overlap days). No outcome existed at that point.
- U2 download: trade.cex.io refused lib.dl's request for the pair list (HTTP 403; the site's bot filter rejects urllib's default client). A copy of lib.dl with a different User-Agent (as B6 did for www.okx.com, D-B6-10) was considered; the session's permission system refused it, and it was not used. The failure is recorded and U2 is not run (2.1). The owner can supply the list (or allow the request) for a counted rerun of B10.3 U2 if wanted; B10.3 already fails in U1, so U2 cannot change its verdict.
- One read-only git command (git status, output discarded) was run by mistake during the final clean-up. The workflow forbids git commands; it changed nothing in the repository.
- Fix round 1: b10_fix1.py was first run on synthetic klines and synthetic engine paths in a throw-away register (`dev`), where its reproduction code matched b10_multi's own b102 / b103 exactly; then once on real data. The registered B10 files (b10_multi.py, b10_data.py, b10_universe.py) were asserted unchanged, and no git command was run.

## Trial records (2.9)

out/trials.jsonl (written through trials.Trials as research_V0.06/r_v006.py::count_vault). Batch B10 appended:

| kind | family | name | status | sr | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|
| research | infrastructure | batch B10: data build (Binance klines, splits and joins, uni | registered | n/a |  | 8fdb7422fc15abfc | infrastructure of batch B10 (D-L7 convention) |
| test | deterministic | B10.1 multi_asset-H8: batch B10 (multi-asset trend at matche | registered | n/a |  | 5f2c363301d3d6b8 |  |
| test | F-MULTI | B10.3 multi_asset-H2V: batch B10 (multi-asset trend at match | registered | n/a |  | 2ab32370615b46d0 |  |
| test | deterministic | B10.1 multi_asset-H8: batch B10 (multi-asset trend at matche | ran | n/a | 2715 | 5f2c363301d3d6b8 | rho 0.647; S_BTC 1.09; S_ETH 0.97 |
| test | deterministic | B10.1 multi_asset-H8: batch B10 (multi-asset trend at matche | passed | n/a | 2715 | 5f2c363301d3d6b8 | gate open: B10.2 runs |
| test | F-MULTI | B10.2-D multi_asset-H1V: batch B10 (multi-asset trend at mat | registered | n/a |  | 3945aaf66bc16848 |  |
| test | F-MULTI | B10.2-V multi_asset-H1V: batch B10 (multi-asset trend at mat | registered | n/a |  | 3d48ac6540e80ea4 |  |
| test | F-MULTI | B10.2-D multi_asset-H1V: batch B10 (multi-asset trend at mat | ran | -1.637 | 1438 | 3945aaf66bc16848 |  |
| test | F-MULTI | B10.2-D multi_asset-H1V: batch B10 (multi-asset trend at mat | failed | -1.637 | 1438 | 3945aaf66bc16848 | own rule not met in 250|f0|S1, 250|f25|S1, 1000|f0|S1, 1000|f25|S1, 250|f0|S2, 250|f25|S2, 1000|f0|S2, 1000|f25|S2; F-MU |
| test | F-MULTI | B10.2-V multi_asset-H1V: batch B10 (multi-asset trend at mat | ran | -0.176 | 1438 | 3d48ac6540e80ea4 |  |
| test | F-MULTI | B10.2-V multi_asset-H1V: batch B10 (multi-asset trend at mat | failed | -0.176 | 1438 | 3d48ac6540e80ea4 | own rule not met in 250|f0|S1, 250|f25|S1, 1000|f0|S1, 1000|f25|S1, 250|f0|S2, 250|f25|S2, 1000|f0|S2, 1000|f25|S2; F-MU |
| test | F-MULTI | B10.3 multi_asset-H2V: batch B10 (multi-asset trend at match | ran | 0.497 | 1438 | 2ab32370615b46d0 |  |
| test | F-MULTI | B10.3 multi_asset-H2V: batch B10 (multi-asset trend at match | failed | 0.497 | 1438 | 2ab32370615b46d0 | own rule not met in U1|f0|S1, U1|f25|S1, U1|f0|S2, U1|f25|S2; F-MULTI gate not met (SPA p < 0.10 in S1 and S2: False; Ho |
| research | infrastructure | batch B10 fix round 1: reproduction of the registered B10.2  | registered | n/a |  | 8b78a3c2765c51d8 | infrastructure of batch B10 fix round 1 (D-L7 convention): reproduction of the registered cells, timing input checks, in |
| variant | F-MULTI | B10.2-D-lag1-fix1 multi_asset-H1V: batch B10 (multi-asset tr | registered | n/a |  | f4e0bc3ccea4cb12 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands |
| variant | F-MULTI | B10.2-V-lag1-fix1 multi_asset-H1V: batch B10 (multi-asset tr | registered | n/a |  | 8e98a9bace8b55c5 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands |
| variant | F-MULTI | B10.3-lag1-fix1 multi_asset-H2V: batch B10 (multi-asset tren | registered | n/a |  | 6a6dd1d840d5cc2b | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands |
| variant | F-MULTI | B10.2-D-fixlot-fix1 multi_asset-H1V: batch B10 (multi-asset  | registered | n/a |  | c112ba31bfb5e96a | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands |
| variant | F-MULTI | B10.2-V-fixlot-fix1 multi_asset-H1V: batch B10 (multi-asset  | registered | n/a |  | bbe66ae8dfaa26cc | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands |
| variant | F-MULTI | B10.3-fixlot-fix1 multi_asset-H2V: batch B10 (multi-asset tr | registered | n/a |  | 88bcd4fa4cea1543 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands |
| variant | F-MULTI | B10.2-D-rebalcost-fix1 multi_asset-H1V: batch B10 (multi-ass | registered | n/a |  | d97f8a77558f0127 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands |
| variant | F-MULTI | B10.2-V-rebalcost-fix1 multi_asset-H1V: batch B10 (multi-ass | registered | n/a |  | 9e9838567f412023 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands |
| variant | F-MULTI | B10.2-D-lag1-fix1 multi_asset-H1V: batch B10 (multi-asset tr | ran | -1.758 | 1438 | f4e0bc3ccea4cb12 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands; own rule met in 0 of |
| variant | F-MULTI | B10.2-V-lag1-fix1 multi_asset-H1V: batch B10 (multi-asset tr | ran | -0.546 | 1438 | 8e98a9bace8b55c5 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands; own rule met in 0 of |
| variant | F-MULTI | B10.3-lag1-fix1 multi_asset-H2V: batch B10 (multi-asset tren | ran | 0.295 | 1438 | 6a6dd1d840d5cc2b | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands; own rule met in 0 of |
| variant | F-MULTI | B10.2-D-fixlot-fix1 multi_asset-H1V: batch B10 (multi-asset  | ran | -1.627 | 1438 | c112ba31bfb5e96a | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands; own rule met in 0 of |
| variant | F-MULTI | B10.2-V-fixlot-fix1 multi_asset-H1V: batch B10 (multi-asset  | ran | -0.175 | 1438 | bbe66ae8dfaa26cc | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands; own rule met in 0 of |
| variant | F-MULTI | B10.3-fixlot-fix1 multi_asset-H2V: batch B10 (multi-asset tr | ran | 0.503 | 1438 | 88bcd4fa4cea1543 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands; own rule met in 0 of |
| variant | F-MULTI | B10.2-D-rebalcost-fix1 multi_asset-H1V: batch B10 (multi-ass | ran | -1.638 | 1438 | d97f8a77558f0127 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands; own rule met in 0 of |
| variant | F-MULTI | B10.2-V-rebalcost-fix1 multi_asset-H1V: batch B10 (multi-ass | ran | -0.177 | 1438 | 9e9838567f412023 | fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands; own rule met in 0 of |
| research | infrastructure | batch B10 fix round 1: reproduction of the registered B10.2  | ran | n/a |  | 8b78a3c2765c51d8 | B10 fix round 1: reproduction max abs diff 0.00e+00; 36 simulator copies equal to sim_book |

## Verification log

Adversarial verification of the registered B10 run (eight findings, all minor) and the outcome of fix round 1:

| # | finding | severity | outcome |
|---|---|---|---|
| 1 | ETH sleeve and basket fill at the close that produces their signal; the engine sleeves act a bar later (arm-favourable, not named) | minor | Fixed: named as an arm-favourable timing difference (D-B10-6, D-B10-23). Measured: the engine fills at the close of the first 5-minute bar of the next day (every core trade of the check run), so the gap is one 5-minute bar; Binance next-open vs close is about 1 bp. A one-day-lag reading (8 + 8 + 4 cells, counted variants) meets no own rule. Verdicts unchanged. A future rerun should fill on the next day's first 5-minute bar. |
| 2 | The 2.6 fixed-lot default at 1,000 USD not reported | minor | Fixed: the 2.6 default (10 USD minimum on every order, arm and benchmark) reported for B10.2-D, B10.2-V and B10.3 at 1,000 USD, both fees, S1 and S2 (12 cells, counted variants; D-B10-24). Close to the registered cells (largest differences printed in Finding 2); none meets its own rule. |
| 3 | Daily 50/50 rebalance uncosted, arm-favourable | minor | Fixed: labelled arm-favourable (D-B10-5) and charged at the cell fee + 2 bp on an upper bound of the induced trading (16 cells, counted variants; D-B10-25). Cost at most about 0.5% of the book a year; dCVaR moves by at most 0.005 percentage points; no own-rule condition changes and no cell meets its own rule (Finding 3). |
| 4 | Turnover column mixes units (ETH half whole-run total) | minor | Fixed: ETH-half orders counted inside [w0, w1] and annualised like the other columns, at 85, 250 and 1,000 USD; the B10.3 basket column, which had the same mix, recounted the same way (D-B10-26). |
| 5 | One read-only git status run during the registered run's clean-up | minor | No change needed: already disclosed (Process notes). This fix round ran no git command. PREREG hash unchanged before and after the fix run. |
| 6 | B10.3 U2 not run (trade.cex.io HTTP 403) | minor | No change: recorded under 2.1 with no source substituted; the verdict "failed" stands because U1, a necessary condition, fails in all 4 cells (and in every fix-round reading). B10.3 was never tested in the universe the owner can trade; a re-test needs the pair list supplied and is counted. |
| 7 | Universe from a fixed hand-written list (D-B10-1), residual survivorship risk | minor | No change for this verdict: the risk is stated in D-B10-1 (a delisted coin missing from the list can never enter). No allowed host lists the bucket; a future rerun can enumerate symbols if an allowed source appears. |
| 8 | B10.3 85 USD rows: V7ns CAGR 0.0 is an artifact of the matched-volatility rule | minor | Fixed: V7ns unscaled CAGR printed beside those rows, and the paragraph names the 0.0 as an artifact of the rule; the rows decide nothing. |

Final verdicts after fix round 1 (unchanged): B10.1 gate open; B10.2-D failed; B10.2-V failed; B10.3 failed (U1 fails, U2 not run); B10.4 not run (conditional).

## Files

- research_V0.11/b10_multi.py (batch module), b10_data.py (downloads, corrected split rule, joins, CEX.IO pairs, Bitstamp), b10_universe.py (fixed symbol lists), b10_fix1.py (fix round 1), b10_report.py (this file)
- out/B10/B10.json (with a fix_round_1 summary key), B10_fix1.json (every fix-round number and check), RESULTS_B10.md, run_log.txt, run_log_fix1.txt, b10_dt_daily.csv (d_t per cell), b10_3_membership.csv
- cache/b10/ (not committed): files.json (monthly files per symbol), absent.json (404 list)
