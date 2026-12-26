# RESULTS_D4: batch D4, short-leg cost screens and venue data (research_V0.11)

PREREG.md SHA-256 before the run 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab and after it 2b8d6648194dc2bf426b6c7e5560f0d8142e74295a259796afcba876a28014ab (out/prereg.sha256; unchanged, never edited). Code (SHA-256, first 12): lib.py 1bd103fe755d, lib_stats.py 369b25b70471, lib_engine.py 0c0075eeccf5, b6_short.py 034168ff7760, b_D4.py 2cc08ec7ca08, magnitude.py 39e7e98387e3, histstore.py a256edc9792b, trials.py 617a975b72f5, reverse_bot_v7.py 33ca476ec094. lib*.py not edited; b6_short.py imported unchanged (its engine patterns, X20, helpers). 420 engine runs, at most 2 worker processes, run 2026-12-17T12:57:00Z to 2026-12-17T13:05:55Z UTC. No git command; downloads during the run: 0 (out/downloads.jsonl lines stamped inside the run interval). Results written once from one registered run; this file is rendered from out/D4/D4.json by b_D4_report.py.

**Fix round 1** (2026-12-22T01:07:03Z to 2026-12-22T01:08:25Z UTC; adversarial verifier: 1 serious and 5 minor findings, see the Verification log at the end): b_D4_fix1.py (SHA-256 first 12 9a1c19172d73) imported b_D4.py unchanged (hash 2cc08ec7ca08, as registered), registered 4 variant trials and one infrastructure key before any run, and made 95 engine runs (at most 2 worker processes); PREREG.md hash unchanged before and after (2b8d6648194dc2bf). Its numbers are in out/D4/D4_fix1.json; every registered number it recomputed was reproduced (D4.3 arm (a) under the registered reading, all of arm (b), the D4.1 tracking table; maximum absolute difference 0). The verdict of **D4.3-a changes from PASSED to FAILED** under the reading of the 2023-03-11 mark adopted in this fix round (D-D4-R1; the coordinator / architect may overrule it, below); every other verdict is unchanged; some labels were corrected (D-D4-R5). Downloads during the fix round: 0; no git command. This file was re-rendered by b_D4_report.py (edited in fix round 1 to add the fix-round text).

## Verdict

- **D4.1 instruments_venues-H13V, the inverse-ETF short leg (deterministic): output only (no decision rule); status `ran`.** The share of the S1 short's gain kept is **not decidable on S1**: the S1-venue reference short loses in 2020-21 (gain -15.88 CAGR points at 85 USD; -16.10 at 250, -16.03 at 1,000). Per roll cell at 85 USD, the ETF short's gain vs V7ns (CAGR points; S1 / S2 / 2018-19 / IS) and the share of the reference gain kept where that gain is positive: c -5%/yr: -16.42 / +3.17 (kept 0.66) / +20.55 (kept 0.88 vs stress (i), 0.93 vs (ii)) / +6.44 (kept 0.77); c +0%/yr: -15.95 / +3.95 (kept 0.82) / +21.25 (kept 0.92 vs stress (i), 0.96 vs (ii)) / +7.17 (kept 0.86); c +5%/yr: -15.48 / +4.72 (kept 0.98) / +21.96 (kept 0.95 vs stress (i), 1.00 vs (ii)) / +7.89 (kept 0.95); c +10%/yr: -15.01 / +5.54 (kept 1.15) / +22.66 (kept 0.98 vs stress (i), 1.03 vs (ii)) / +8.62 (kept 1.03). Worst ETF episode at 85 USD (c 0, S1 / S2): -13.51% / -5.94% of equity. Requirement flagged: a broker with US ETF access and fractional shares (whether the owner has one is not assumed).

- **D4.2-HAR instruments_venues-H5, ATM puts (decision cell 1,000 USD, 0.01 BTC lots, VRP 25%):** **not decidable on S1** (S1 reference gain -16.03 CAGR points at 1,000 USD; the put arm's S1 gain -24.56); nothing listed. Readings that decide nothing: ratio of the two S1 gains 1.53; B6.2's convention (gain_arm >= gain_ref - 0.5 |gain_ref|) not met; S2 share kept -0.48; S12 share n/a; 2018-19 shares 0.23 / 0.24; S3 share 0.00.
- **D4.2-HAR instruments_venues-H5, 10% OTM puts (decision cell 1,000 USD, 0.01 BTC lots, VRP 25%):** **not decidable on S1** (S1 reference gain -16.03 CAGR points at 1,000 USD; the put arm's S1 gain -20.48); nothing listed. Readings that decide nothing: ratio of the two S1 gains 1.28; B6.2's convention (gain_arm >= gain_ref - 0.5 |gain_ref|) met; S2 share kept -0.47; S12 share n/a; 2018-19 shares 0.16 / 0.16; S3 share 0.00.
  D4.2-HAR register status `ran` (not decidable on S1 (no gain to keep); nothing listed).
  Under the alternative conventions (D-D4-R6) the outcome is the same, nothing listed: read literally (gain_arm >= 0.5 x gain_ref = -8.02) both put types fail (ATM -24.56, OTM -20.48), which would make the register status `failed` instead of `ran`; under B6.2's convention the OTM put meets the S1 bar, but S1 and S2 are both pass windows (B6 shared) and its S2 share is -0.47 (S2 reference gain positive), and its S3 estimate is 0 (no put is bought at S3 prices: a zero S3 estimate kills, 2.3).

- **D4.2-DVOL (descriptive arm, IV = DVOL, from 2021-03-24): ran.** Gain vs V7ns at 1,000 USD with lots (S1d / S2 / S12d): ATM -12.41 / +1.57 / -2.94, OTM -8.74 / +0.64 / -1.94 CAGR points; reference gains -15.23 / +4.81 / -0.11.

- **D4.3-a short_leg_small_venue-H5, OKX lending on idle cash: FAILED (fix round 1; the registered run recorded PASSED).** The verdict turns on how PREREG D4.3's "plus a -12% one-day mark on cash on 2023-03-11" is read (verifier finding 1). **Read as a realized loss** (12% of the cash held at the end of 2023-03-11 is lost and stays lost; the reading this fix round adopts, D-D4-R1): net Delta CAGR at hazard 2% (2022-01..2025-12-08) 85 USD -0.99 points (bar +0.5); 250 USD -1.08 points (bar +0.5) (1,000 USD -1.09); gross -0.61 / -0.70 / -0.71; the mark costs 6.2% of the account at 85 and 250 USD (cash share 0.52 that day). **Read as a valuation that recovers the next day** (the registered D-D4-8): 85 USD +1.10; 250 USD +1.10, a pass only "conditional on the 2023-03-11 mark being temporary". S3 has no mark day: +0.41 / +0.40 under both readings. Which reading the text binds is the coordinator's / architect's decision under 2.14; the batch adopts the realized one because the PREREG lists the mark as a term of net Delta CAGR, the entry's only output, the merged hypothesis asks for a yield "net of ... a depeg stress", and arm (b) of the same entry uses the same phrase as a realized loss that enters its decision cell. Under either reading the yield does not cover the single-venue design's own costs, which the registered arm does not charge (D-D4-R2): with the core at a 0.10% spot fee the net is -1.49 (85) / -1.61 (250 USD) even with the temporary mark, and a one-time move of the account at 3.6 USD + 0.10% alone gives -0.52 (85) / +0.53 (250 USD). No row in the venue decision table under the adopted reading; if the coordinator / architect keeps the temporary reading, the row is the conditional one drafted under the owner notes. Printed beside the V0.05 cash-and-carry result (`trials.BACKFILL` carry: 'cash and carry (V0.05)', status failed, note '3-5% in 2025-26, as the interest'); the bot earns no interest on idle cash (`no_rf`), so the yield is compared with 0.

- **D4.3-b Hyperliquid carry on idle cash: FAILED.** Net Delta CAGR in the decision cell (hazard 2%, peg mark -5% at peg hazard 2%, 3.6 USD transfer, 0.10% conversion; 2023-05-12..2025-12-08): 85 USD -48.58 points (peg hazard 1%: -48.57; S3 -42.99); 250 USD -17.42 points (peg hazard 1%: -17.42; S3 -13.14); sizes meeting the rule: none. No row. Compared with 0 (no_rf), beside the same BACKFILL carry line.

- **D4.4 forward_data_plan-H7, Binance funding as the proxy: FAILED.** Hyperliquid (2023-05-12..2025-12-08): mean difference +8.17 points a year (bar |.| <= 2), daily correlation 0.721, funding P&L difference -0.039 points a year against a short-leg gain of -3.13 (ratio n/a, bar 0.10) -> Hyperliquid funding is used where it exists (from 2023-05-12) and the gap is reported; its S3 part: rule not met in S3 (same direction as WHL): mean difference +2.16 points a year against +8.17 on WHL (label corrected in fix round 1; the registered text said 'contradicted in S3 (kill-only)'). Kraken PF (S3 only, 2025-12-11..2026-11-30): mean difference +0.15, P&L difference -0.125 vs gain 17.73 -> not contradicted in S3 (S3-only evidence cannot support the proxy, 2.3). The verdict is the same if the short's gain is taken as a CAGR gain instead of the arithmetic short-leg P&L (D-D4-R6): Hyperliquid fails the mean-difference condition on its own (+8.17 > 2), so no gain convention can make it pass.

- **D4.5 goal_feasibility-H5, V7short_HL: FAILED.** Improvement in P(cliff at 52 USD within 3 years) / in the worst-10% 3-year MaxDD, points, bars 3 / 2: S1 source -5.8 / -4.5, S2 source -8.1 / -6.3; both windows met: False; stress improvements (cliff / MaxDD) +0.1 / -3.8 under stress (i) and -0.5 / -4.1 under (ii): a stress improvement is negative (True), i.e. mostly the same sign as the negative S1 and S2 effects, not a reversal of them; S3 improvements +2.6 / +10.6: both positive (True), i.e. opposite in sign to the S1 and S2 effects. Both kill rules apply only to a variant that passed S1 and S2 (B6 shared, 2.3), so they are moot here (labels corrected in fix round 1; the registered text said 'reversed under a 2018-19 stress: True; S3 of the same sign: True'). TWR drawdown instead of the account drawdown (D-D4-R6): S1 -0.2, S2 +1.1 (bar 2): fails too, and the cliff condition fails in both windows; same verdict. Pooled S12 source (decides nothing): -8.6 / -4.6.
- **D4.5 goal_feasibility-H5, V7short_KRapp: FAILED.** Improvement in P(cliff at 52 USD within 3 years) / in the worst-10% 3-year MaxDD, points, bars 3 / 2: S1 source -6.0 / -4.7, S2 source -8.7 / -6.8; both windows met: False; stress improvements (cliff / MaxDD) -0.2 / -4.0 under stress (i) and -0.9 / -4.4 under (ii): a stress improvement is negative (True), i.e. mostly the same sign as the negative S1 and S2 effects, not a reversal of them; S3 improvements +2.2 / +9.6: both positive (True), i.e. opposite in sign to the S1 and S2 effects. Both kill rules apply only to a variant that passed S1 and S2 (B6 shared, 2.3), so they are moot here (labels corrected in fix round 1; the registered text said 'reversed under a 2018-19 stress: True; S3 of the same sign: True'). TWR drawdown instead of the account drawdown (D-D4-R6): S1 -0.3, S2 +0.7 (bar 2): fails too, and the cliff condition fails in both windows; same verdict. Pooled S12 source (decides nothing): -9.0 / -4.9.
  D4.5 register status `failed`; no risk value is stated in the goal card.

- **Vault:** counted (S3 outcomes read, kill-only and reported; Kraken funding lies inside S3); one `vault_open` trial (vault_2025). S3 numbers below are kill-only and sit beside the contamination discount of D6.3 (an S3 annualized SR or t below 2.59 is consistent with selection noise).

- **Borderline (coordinator decision on A5):** D4 uses no 2.7 crash-registry event and no crash-day definition, so there is no borderline set to print.

- **Consequences (2.12):** nothing in D4 changes a live parameter. D4.2 can only list a forward item, D4.3 only adds a row to the venue decision table (moving cash is the owner's decision), D4.4 only fixes which funding series later backtests use, D4.5 only states a risk value in the owner's goal card. After fix round 1 no D4 entry adds anything: D4.3-a's row exists only if the coordinator / architect keeps the temporary reading of the 2023-03-11 mark, and then only as the conditional row drafted under the owner notes.

## Notes for the owner / architect

- **The S1 definition (same root cause as B6's finding 6).** B6 shared fixes "S1's gain" to 2020-21, when V7's short lost money (reference gain -15.88 CAGR points at 85 USD). D4.1's share and D4.2's decision rule therefore cannot be read on S1; the S2, 2018-19 and IS shares are printed. A dated amendment would be needed to decide these rules on another span.
- **D4.1:** in S2 the inverse ETF keeps 0.66-1.15 of the perp short's gain across the roll cells (85 USD), 0.88-1.03 in 2018-19 and 0.77-1.03 over IS, with a shallower worst episode in S2 (-5.94% vs -12.32%). No broker transfer cost or delay is charged (as the PREREG states); B6.5 shows that such costs dominate at these sizes.
- **D4.2:** puts lose where the perp short earns (S2 share -0.48 ATM, -0.47 OTM at 1,000 USD) and lose more than the perp where it loses (S1); the premium bill at VRP 25% is 23.6% (ATM) / 15.6% (OTM) of the mean account a year in S1. With 0.01 BTC lots nothing is bought at 85 or 250 USD, nor at 1,000 USD in S3 (V7's short notional is below one lot at S3 prices).
- **D4.3-a** (fix round 1) rests on how the 2023-03-11 mark is read. As a temporary valuation (registered) it meets its bar at 85 and 250 USD (+1.10 points net at hazard 2%, gross +1.48, mean cash share 0.38); as a realized loss (adopted, D-D4-R1) the same cash loses 6.93 USD at 85 USD (6.2% of the account; the marked day returns -5.37%), which costs about 2.09 CAGR points a year over the 3.9-year window, more than the yield earns: net -0.99. S3 is smaller (+0.41) and turns negative at hazard 5%. The arm presumes the cash sits at OKX (the note's design B, the whole bot at one venue) while the core keeps CEX.IO's 0% fee and pays no transfer, as the PREREG text has it; with the core at a 0.10% spot fee the net is -1.49 / -1.61 / -1.63 (85 / 250 / 1,000 USD, temporary mark), so the yield is smaller than the fee a single-venue design would pay (D-D4-R2).
- **Venue decision table row for D4.3-a (only if the coordinator / architect keeps the temporary reading; draft):** "OKX USDT lending x 0.9 on the idle cash, design B (the whole bot at OKX), 2022-01..2025-12-08: net +1.10 (85 USD) / +1.10 (250 USD) points a year at hazard 2%, **conditional on the 2023-03-11 mark being temporary** (realized: -0.99 / -1.08). Not charged in that number: OKX's spot fee for the core (at 0.10%: -1.49 / -1.61) and the move of the account (one-time 1 USD + 0% / 3.6 USD + 0.10% / 7 USD + 0.25%: +0.66 / -0.52 / -2.12 at 85 USD, +0.95 / +0.53 / -0.10 at 250 USD); fee and a 3.6 USD + 0.10% move together: -3.08 / -2.16. Moving cash is the owner's decision."
- **D4.3-b** fails at every transfer cell: even at 1 USD and 0% conversion the net is -11.55 (85 USD) / -4.56 (250 USD) points a year. The carry earns about +0.66 points a year (about 10% of the account short), while about 9.7 moves a year (month starts plus 5.0 cash calls) cost 34.9 USD a year at 3.6 USD; the range bid also loses its cash.
- **D4.4:** Hyperliquid's funding averaged about twice Binance's over 2023-05-12..2025-12-08 (16.7 vs 8.5 points a year; the short-leg note's independent table gives 14.1 vs 7.2 on 2023-06-08..2026-11-30), so the proxy understates the carry a Hyperliquid short receives. V7's short is on mostly when funding is low, so its modelled funding P&L moves little (-0.039 points a year); the P&L part cannot pass because the short lost in that window (-3.13). Later backtests use Hyperliquid's own funding from 2023-05-12 (B6 already did for its Hyperliquid arms). Kraken's year agrees with Binance (mean difference +0.15), which is S3-only evidence and cannot support the proxy (2.3).
- **D4.5:** with the S1, S2 and pooled sources the short raises the cliff probability and deepens the worst-10% drawdown at 85 USD. Likely drivers (an inference; no decomposition was computed): the PREREG's 2 x 1 USD per episode (about 2.9 episodes a year, roughly 4-7% of an 85-140 USD account a year) and the larger timing haircut on the short variants (their in-sample excess over a constant-exposure twin is larger). Without drag and costs (the TWR column) the short's worst-10% drawdown improvement is small and positive except in S1 (+1.1 in S2, +2.8 over IS). The goal card states no risk value.

## Inputs from earlier batches

- Batch L: lib accepted (coordinator decision on A5: the L.1 fail branch applies; the crash registry stays on the engine close). D4 reads no registry event.
- B6 (out/B6): the S1-venue reference design (D-B6-6) and its engine (b6_short.ENG_B6_PATTERNS, imported); its registered S1 short-leg gain was negative at every size, which is why D-D4-3 fixes the non-positive-gain convention of B6's fix round (D-B6-15) before this run; Hyperliquid funding and OKX lending caches.
- D6.3 contamination discount (2.11 e) is printed beside S3 numbers; D6.4: verdicts stand, no descriptive-only label. B5: no fill haircut, flat 2 bp; D4 trades only at engine bars.

Input spans: {"funding": {"hl_first": "2023-05-12 00:00:00.048000+00:00", "hl_last": "2026-12-09 23:00:00.030000+00:00", "hl_prints": 30822, "kr_first": "2025-12-10 09:00:00+00:00", "kr_last": "2026-12-16 16:00:00+00:00", "kr_prints": 8908, "bn_first": "2020-01-01 00:00:00+00:00", "bn_last": "2026-11-30 16:00:00+00:00", "bn_prints": 7578}, "okx": {"first": "2021-12-14 09:00:00+00:00", "last": "2026-12-16 16:00:00+00:00", "rows": 43871}, "etf": {"closes": 2269, "first": "2017-12-01 21:00:00+00:00", "last": "2026-12-09 21:00:00+00:00", "rf_last": "2025-12-19", "missing_exact": 1, "dropped_repeat_bar": 1}, "dvol": {"first": "2021-03-24 00:00:00+00:00", "last": "2026-12-09 00:00:00+00:00", "rows": 50064}, "switch_date": "2017-12-31"}

## Engine checks (D-D4-1; differences and residuals only, run before the arms)

| check | value |
|---|---|
| neutral_v7ns_85_vs_run_b6 | 0.0 |
| neutral_ref_85_vs_run_b6 | 0.0 |
| neutral_v7ns_1000_vs_run_b6 | 0.0 |
| neutral_ref_1000_vs_run_b6 | 0.0 |
| instrument_as_short_85 | 4.440892098500626e-16 |
| instrument_as_short_250 | 1.1102230246251565e-15 |
| carry_off_vs_v7ns | 0.0 |
| carry_conservation_resid_usd | 3.126388037344441e-13 |
| carry_zero_cost_moves | 68 |
| carry_zero_cost_calls | 25 |
| ok | True |

## D4.1 instruments_venues-H13V: inverse-ETF short leg (deterministic, output only)

Gain = CAGR(V7ns + ETF short) - CAGR(V7ns), same window and size; reference = the S1-venue perp short (D-D4-3); kept = gain / reference gain when that is positive. Windows are fresh runs (D-D4-2); stress0 / stress10 = 2018-19 with the reference under funding stress (i) / (ii) (the ETF has no perp funding). Leg = the ETF leg's arithmetic P&L in points a year; worst episode in % of the account before it.

**85 USD**

| roll c | window | CAGR ETF arm | CAGR V7ns | CAGR ref | gain arm | gain ref | kept | ratio | B6.2 conv. (0.7) | ETF leg pts/yr | ref leg pts/yr | worst ETF episode % | worst ref episode % | episodes | MaxDD arm / V7ns / ref |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| -5% | stress0 | 19.64 | -0.91 | 22.31 | +20.55 | +23.23 | 0.88 | 0.88 | True | +16.62 | +16.86 | -4.04 | -4.88 | 6 | -48.66 / -56.81 / -48.66 |
| -5% | stress10 | 19.64 | -0.91 | 21.11 | +20.55 | +22.02 | 0.93 | 0.93 | True | +16.62 | +15.87 | -4.04 | -4.95 | 6 | -48.66 / -56.81 / -48.66 |
| -5% | S1 | 131.25 | 147.67 | 131.79 | -16.42 | -15.88 | n/a | 1.03 | True | -5.27 | -6.10 | -13.58 | -12.92 | 4 | -46.81 / -46.81 / -46.81 |
| -5% | S2 | 46.04 | 42.86 | 47.66 | +3.17 | +4.80 | 0.66 | 0.66 | False | +6.09 | +5.68 | -6.00 | -12.32 | 9 | -25.73 / -25.73 / -30.97 |
| -5% | S3 | 24.21 | -3.43 | 31.48 | +27.64 | +34.92 | 0.79 | 0.79 | True | +22.84 | +27.67 | -3.67 | -1.23 | 5 | -18.28 / -29.97 / -19.00 |
| -5% | S12 | 71.08 | 72.58 | 72.52 | -1.50 | -0.06 | n/a | 24.98 | False | +2.26 | +1.72 | -13.58 | -12.92 | 13 | -46.81 / -46.81 / -46.81 |
| -5% | IS | 56.40 | 49.95 | 58.29 | +6.44 | +8.33 | 0.77 | 0.77 | True | +5.87 | +5.54 | -13.58 | -12.93 | 19 | -65.58 / -65.58 / -65.58 |
| +0% | stress0 | 20.34 | -0.91 | 22.31 | +21.25 | +23.23 | 0.92 | 0.92 | True | +17.22 | +16.86 | -3.95 | -4.88 | 6 | -48.66 / -56.81 / -48.66 |
| +0% | stress10 | 20.34 | -0.91 | 21.11 | +21.25 | +22.02 | 0.96 | 0.96 | True | +17.22 | +15.87 | -3.95 | -4.95 | 6 | -48.66 / -56.81 / -48.66 |
| +0% | S1 | 131.72 | 147.67 | 131.79 | -15.95 | -15.88 | n/a | 1.00 | True | -5.07 | -6.10 | -13.51 | -12.92 | 4 | -46.81 / -46.81 / -46.81 |
| +0% | S2 | 46.81 | 42.86 | 47.66 | +3.95 | +4.80 | 0.82 | 0.82 | True | +6.63 | +5.68 | -5.94 | -12.32 | 9 | -25.73 / -25.73 / -30.97 |
| +0% | S3 | 25.57 | -3.43 | 31.48 | +29.00 | +34.92 | 0.83 | 0.83 | True | +23.96 | +27.67 | -3.55 | -1.23 | 5 | -18.28 / -29.97 / -19.00 |
| +0% | S12 | 71.80 | 72.58 | 72.52 | -0.78 | -0.06 | n/a | 12.97 | False | +2.68 | +1.72 | -13.51 | -12.92 | 13 | -46.81 / -46.81 / -46.81 |
| +0% | IS | 57.12 | 49.95 | 58.29 | +7.17 | +8.33 | 0.86 | 0.86 | True | +6.34 | +5.54 | -13.51 | -12.93 | 19 | -65.58 / -65.58 / -65.58 |
| +5% | stress0 | 21.04 | -0.91 | 22.31 | +21.96 | +23.23 | 0.95 | 0.95 | True | +17.82 | +16.86 | -3.86 | -4.88 | 6 | -48.66 / -56.81 / -48.66 |
| +5% | stress10 | 21.04 | -0.91 | 21.11 | +21.96 | +22.02 | 1.00 | 1.00 | True | +17.82 | +15.87 | -3.86 | -4.95 | 6 | -48.66 / -56.81 / -48.66 |
| +5% | S1 | 132.19 | 147.67 | 131.79 | -15.48 | -15.88 | n/a | 0.98 | True | -4.86 | -6.10 | -13.44 | -12.92 | 4 | -46.81 / -46.81 / -46.81 |
| +5% | S2 | 47.59 | 42.86 | 47.66 | +4.72 | +4.80 | 0.98 | 0.98 | True | +7.17 | +5.68 | -5.89 | -12.32 | 9 | -25.73 / -25.73 / -30.97 |
| +5% | S3 | 26.96 | -3.43 | 31.48 | +30.39 | +34.92 | 0.87 | 0.87 | True | +25.10 | +27.67 | -3.43 | -1.23 | 5 | -18.28 / -29.97 / -19.00 |
| +5% | S12 | 72.53 | 72.58 | 72.52 | -0.05 | -0.06 | n/a | 0.90 | True | +3.11 | +1.72 | -13.44 | -12.92 | 13 | -46.81 / -46.81 / -46.81 |
| +5% | IS | 57.85 | 49.95 | 58.29 | +7.89 | +8.33 | 0.95 | 0.95 | True | +6.81 | +5.54 | -13.44 | -12.93 | 19 | -65.58 / -65.58 / -65.58 |
| +10% | stress0 | 21.75 | -0.91 | 22.31 | +22.66 | +23.23 | 0.98 | 0.98 | True | +18.42 | +16.86 | -3.78 | -4.88 | 6 | -48.66 / -56.81 / -48.66 |
| +10% | stress10 | 21.75 | -0.91 | 21.11 | +22.66 | +22.02 | 1.03 | 1.03 | True | +18.42 | +15.87 | -3.78 | -4.95 | 6 | -48.66 / -56.81 / -48.66 |
| +10% | S1 | 132.66 | 147.67 | 131.79 | -15.01 | -15.88 | n/a | 0.95 | True | -4.66 | -6.10 | -13.36 | -12.92 | 4 | -46.81 / -46.81 / -46.81 |
| +10% | S2 | 48.40 | 42.86 | 47.66 | +5.54 | +4.80 | 1.15 | 1.15 | True | +7.71 | +5.68 | -5.83 | -12.32 | 9 | -25.73 / -25.73 / -30.97 |
| +10% | S3 | 28.36 | -3.43 | 31.48 | +31.79 | +34.92 | 0.91 | 0.91 | True | +26.23 | +27.67 | -3.32 | -1.23 | 5 | -18.28 / -29.97 / -19.00 |
| +10% | S12 | 73.26 | 72.58 | 72.52 | +0.68 | -0.06 | n/a | -11.26 | True | +3.54 | +1.72 | -13.36 | -12.92 | 13 | -46.81 / -46.81 / -46.81 |
| +10% | IS | 58.58 | 49.95 | 58.29 | +8.62 | +8.33 | 1.03 | 1.03 | True | +7.28 | +5.54 | -13.36 | -12.93 | 19 | -65.58 / -65.58 / -65.58 |

**250 USD**

| roll c | window | CAGR ETF arm | CAGR V7ns | CAGR ref | gain arm | gain ref | kept | ratio | B6.2 conv. (0.7) | ETF leg pts/yr | ref leg pts/yr | worst ETF episode % | worst ref episode % | episodes | MaxDD arm / V7ns / ref |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| -5% | stress0 | 23.48 | 0.74 | 25.40 | +22.74 | +24.66 | 0.92 | 0.92 | True | +16.62 | +16.87 | -4.04 | -4.88 | 6 | -48.62 / -55.66 / -48.64 |
| -5% | stress10 | 23.48 | 0.74 | 24.17 | +22.74 | +23.42 | 0.97 | 0.97 | True | +16.62 | +15.88 | -4.04 | -4.95 | 6 | -48.62 / -55.66 / -48.62 |
| -5% | S1 | 131.34 | 148.02 | 131.92 | -16.67 | -16.10 | n/a | 1.04 | True | -5.27 | -6.11 | -13.58 | -12.93 | 4 | -46.86 / -46.86 / -46.86 |
| -5% | S2 | 45.83 | 42.99 | 47.61 | +2.85 | +4.62 | 0.62 | 0.62 | False | +6.08 | +5.69 | -6.00 | -12.33 | 9 | -25.73 / -25.73 / -31.05 |
| -5% | S3 | 22.75 | -3.97 | 30.72 | +26.72 | +34.69 | 0.77 | 0.77 | True | +22.84 | +27.91 | -3.67 | -1.23 | 5 | -18.61 / -30.36 / -19.63 |
| -5% | S12 | 71.06 | 72.65 | 72.54 | -1.59 | -0.12 | n/a | 13.48 | False | +2.26 | +1.73 | -13.58 | -12.93 | 13 | -46.86 / -46.86 / -46.86 |
| -5% | IS | 57.45 | 50.75 | 59.17 | +6.70 | +8.42 | 0.80 | 0.80 | True | +5.87 | +5.54 | -13.58 | -12.93 | 19 | -65.53 / -65.45 / -65.54 |
| +0% | stress0 | 24.20 | 0.74 | 25.40 | +23.46 | +24.66 | 0.95 | 0.95 | True | +17.22 | +16.87 | -3.95 | -4.88 | 6 | -48.64 / -55.66 / -48.64 |
| +0% | stress10 | 24.20 | 0.74 | 24.17 | +23.46 | +23.42 | 1.00 | 1.00 | True | +17.22 | +15.88 | -3.95 | -4.95 | 6 | -48.64 / -55.66 / -48.62 |
| +0% | S1 | 131.81 | 148.02 | 131.92 | -16.21 | -16.10 | n/a | 1.01 | True | -5.07 | -6.11 | -13.51 | -12.93 | 4 | -46.86 / -46.86 / -46.86 |
| +0% | S2 | 46.61 | 42.99 | 47.61 | +3.62 | +4.62 | 0.78 | 0.78 | True | +6.62 | +5.69 | -5.94 | -12.33 | 9 | -25.73 / -25.73 / -31.05 |
| +0% | S3 | 24.09 | -3.97 | 30.72 | +28.06 | +34.69 | 0.81 | 0.81 | True | +23.96 | +27.91 | -3.55 | -1.23 | 5 | -18.61 / -30.36 / -19.63 |
| +0% | S12 | 71.78 | 72.65 | 72.54 | -0.87 | -0.12 | n/a | 7.39 | False | +2.68 | +1.73 | -13.51 | -12.93 | 13 | -46.86 / -46.86 / -46.86 |
| +0% | IS | 58.27 | 50.75 | 59.17 | +7.53 | +8.42 | 0.89 | 0.89 | True | +6.34 | +5.54 | -13.51 | -12.93 | 19 | -65.54 / -65.45 / -65.54 |
| +5% | stress0 | 24.93 | 0.74 | 25.40 | +24.19 | +24.66 | 0.98 | 0.98 | True | +17.82 | +16.87 | -3.86 | -4.88 | 6 | -48.64 / -55.66 / -48.64 |
| +5% | stress10 | 24.93 | 0.74 | 24.17 | +24.19 | +23.42 | 1.03 | 1.03 | True | +17.82 | +15.88 | -3.86 | -4.95 | 6 | -48.64 / -55.66 / -48.62 |
| +5% | S1 | 132.28 | 148.02 | 131.92 | -15.74 | -16.10 | n/a | 0.98 | True | -4.86 | -6.11 | -13.44 | -12.93 | 4 | -46.86 / -46.86 / -46.86 |
| +5% | S2 | 47.39 | 42.99 | 47.61 | +4.41 | +4.62 | 0.95 | 0.95 | True | +7.17 | +5.69 | -5.89 | -12.33 | 9 | -25.73 / -25.73 / -31.05 |
| +5% | S3 | 25.46 | -3.97 | 30.72 | +29.43 | +34.69 | 0.85 | 0.85 | True | +25.10 | +27.91 | -3.43 | -1.23 | 5 | -18.61 / -30.36 / -19.63 |
| +5% | S12 | 72.50 | 72.65 | 72.54 | -0.15 | -0.12 | n/a | 1.27 | True | +3.11 | +1.73 | -13.44 | -12.93 | 13 | -46.86 / -46.86 / -46.86 |
| +5% | IS | 59.00 | 50.75 | 59.17 | +8.25 | +8.42 | 0.98 | 0.98 | True | +6.81 | +5.54 | -13.44 | -12.93 | 19 | -65.54 / -65.45 / -65.54 |
| +10% | stress0 | 26.70 | 0.74 | 25.40 | +25.96 | +24.66 | 1.05 | 1.05 | True | +18.77 | +16.87 | -3.78 | -4.88 | 6 | -48.65 / -55.66 / -48.64 |
| +10% | stress10 | 26.70 | 0.74 | 24.17 | +25.96 | +23.42 | 1.11 | 1.11 | True | +18.77 | +15.88 | -3.78 | -4.95 | 6 | -48.65 / -55.66 / -48.62 |
| +10% | S1 | 132.75 | 148.02 | 131.92 | -15.27 | -16.10 | n/a | 0.95 | True | -4.66 | -6.11 | -13.36 | -12.93 | 4 | -46.86 / -46.86 / -46.86 |
| +10% | S2 | 48.18 | 42.99 | 47.61 | +5.19 | +4.62 | 1.12 | 1.12 | True | +7.71 | +5.69 | -5.83 | -12.33 | 9 | -25.73 / -25.73 / -31.05 |
| +10% | S3 | 26.84 | -3.97 | 30.72 | +30.81 | +34.69 | 0.89 | 0.89 | True | +26.23 | +27.91 | -3.32 | -1.23 | 5 | -18.61 / -30.36 / -19.63 |
| +10% | S12 | 73.23 | 72.65 | 72.54 | +0.58 | -0.12 | n/a | -4.90 | True | +3.54 | +1.73 | -13.36 | -12.93 | 13 | -46.86 / -46.86 / -46.86 |
| +10% | IS | 60.06 | 50.75 | 59.17 | +9.32 | +8.42 | 1.11 | 1.11 | True | +7.37 | +5.54 | -13.36 | -12.93 | 19 | -65.55 / -65.45 / -65.54 |

**1000 USD**

| roll c | window | CAGR ETF arm | CAGR V7ns | CAGR ref | gain arm | gain ref | kept | ratio | B6.2 conv. (0.7) | ETF leg pts/yr | ref leg pts/yr | worst ETF episode % | worst ref episode % | episodes | MaxDD arm / V7ns / ref |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| -5% | stress0 | 22.98 | 0.23 | 24.57 | +22.75 | +24.34 | 0.93 | 0.93 | True | +16.89 | +16.85 | -4.04 | -4.88 | 6 | -48.65 / -56.16 / -48.65 |
| -5% | stress10 | 22.98 | 0.23 | 23.34 | +22.75 | +23.11 | 0.98 | 0.98 | True | +16.89 | +15.86 | -4.04 | -4.95 | 6 | -48.65 / -56.16 / -48.65 |
| -5% | S1 | 130.37 | 146.97 | 130.94 | -16.60 | -16.03 | n/a | 1.04 | True | -5.27 | -6.11 | -13.58 | -12.93 | 4 | -46.93 / -46.93 / -46.93 |
| -5% | S2 | 46.24 | 43.15 | 47.96 | +3.09 | +4.81 | 0.64 | 0.64 | False | +6.08 | +5.71 | -6.00 | -12.33 | 9 | -25.73 / -25.73 / -31.05 |
| -5% | S3 | 22.43 | -4.82 | 29.97 | +27.25 | +34.79 | 0.78 | 0.78 | True | +22.84 | +28.00 | -3.67 | -1.24 | 5 | -19.15 / -30.82 / -19.99 |
| -5% | S12 | 70.82 | 72.41 | 72.29 | -1.59 | -0.12 | n/a | 13.67 | False | +2.26 | +1.73 | -13.58 | -12.93 | 13 | -46.93 / -46.93 / -46.93 |
| -5% | IS | 57.23 | 50.39 | 58.76 | +6.85 | +8.37 | 0.82 | 0.82 | True | +5.94 | +5.53 | -13.58 | -12.93 | 19 | -65.51 / -65.51 / -65.51 |
| +0% | stress0 | 23.78 | 0.23 | 24.57 | +23.55 | +24.34 | 0.97 | 0.97 | True | +17.52 | +16.85 | -3.95 | -4.88 | 6 | -48.65 / -56.16 / -48.65 |
| +0% | stress10 | 23.78 | 0.23 | 23.34 | +23.55 | +23.11 | 1.02 | 1.02 | True | +17.52 | +15.86 | -3.95 | -4.95 | 6 | -48.65 / -56.16 / -48.65 |
| +0% | S1 | 130.83 | 146.97 | 130.94 | -16.14 | -16.03 | n/a | 1.01 | True | -5.07 | -6.11 | -13.51 | -12.93 | 4 | -46.93 / -46.93 / -46.93 |
| +0% | S2 | 47.01 | 43.15 | 47.96 | +3.87 | +4.81 | 0.80 | 0.80 | True | +6.62 | +5.71 | -5.94 | -12.33 | 9 | -25.73 / -25.73 / -31.05 |
| +0% | S3 | 23.81 | -4.82 | 29.97 | +28.63 | +34.79 | 0.82 | 0.82 | True | +23.96 | +28.00 | -3.55 | -1.24 | 5 | -19.15 / -30.82 / -19.99 |
| +0% | S12 | 71.54 | 72.41 | 72.29 | -0.87 | -0.12 | n/a | 7.50 | False | +2.68 | +1.73 | -13.51 | -12.93 | 13 | -46.93 / -46.93 / -46.93 |
| +0% | IS | 57.99 | 50.39 | 58.76 | +7.60 | +8.37 | 0.91 | 0.91 | True | +6.42 | +5.53 | -13.51 | -12.93 | 19 | -65.51 / -65.51 / -65.51 |
| +5% | stress0 | 24.58 | 0.23 | 24.57 | +24.35 | +24.34 | 1.00 | 1.00 | True | +18.15 | +16.85 | -3.86 | -4.88 | 6 | -48.65 / -56.16 / -48.65 |
| +5% | stress10 | 24.58 | 0.23 | 23.34 | +24.35 | +23.11 | 1.05 | 1.05 | True | +18.15 | +15.86 | -3.86 | -4.95 | 6 | -48.65 / -56.16 / -48.65 |
| +5% | S1 | 131.30 | 146.97 | 130.94 | -15.67 | -16.03 | n/a | 0.98 | True | -4.86 | -6.11 | -13.44 | -12.93 | 4 | -46.93 / -46.93 / -46.93 |
| +5% | S2 | 47.80 | 43.15 | 47.96 | +4.65 | +4.81 | 0.97 | 0.97 | True | +7.17 | +5.71 | -5.89 | -12.33 | 9 | -25.73 / -25.73 / -31.05 |
| +5% | S3 | 25.21 | -4.82 | 29.97 | +30.03 | +34.79 | 0.86 | 0.86 | True | +25.10 | +28.00 | -3.43 | -1.24 | 5 | -19.15 / -30.82 / -19.99 |
| +5% | S12 | 72.26 | 72.41 | 72.29 | -0.15 | -0.12 | n/a | 1.29 | True | +3.11 | +1.73 | -13.44 | -12.93 | 13 | -46.93 / -46.93 / -46.93 |
| +5% | IS | 58.74 | 50.39 | 58.76 | +8.36 | +8.37 | 1.00 | 1.00 | True | +6.89 | +5.53 | -13.44 | -12.93 | 19 | -65.51 / -65.51 / -65.51 |
| +10% | stress0 | 25.39 | 0.23 | 24.57 | +25.17 | +24.34 | 1.03 | 1.03 | True | +18.79 | +16.85 | -3.78 | -4.88 | 6 | -48.65 / -56.16 / -48.65 |
| +10% | stress10 | 25.39 | 0.23 | 23.34 | +25.17 | +23.11 | 1.09 | 1.09 | True | +18.79 | +15.86 | -3.78 | -4.95 | 6 | -48.65 / -56.16 / -48.65 |
| +10% | S1 | 131.77 | 146.97 | 130.94 | -15.20 | -16.03 | n/a | 0.95 | True | -4.66 | -6.11 | -13.36 | -12.93 | 4 | -46.93 / -46.93 / -46.93 |
| +10% | S2 | 48.59 | 43.15 | 47.96 | +5.44 | +4.81 | 1.13 | 1.13 | True | +7.71 | +5.71 | -5.83 | -12.33 | 9 | -25.73 / -25.73 / -31.05 |
| +10% | S3 | 26.67 | -4.82 | 29.97 | +31.49 | +34.79 | 0.91 | 0.91 | True | +26.23 | +28.00 | -3.32 | -1.24 | 5 | -19.15 / -30.82 / -19.99 |
| +10% | S12 | 72.99 | 72.41 | 72.29 | +0.58 | -0.12 | n/a | -4.97 | True | +3.54 | +1.73 | -13.36 | -12.93 | 13 | -46.93 / -46.93 / -46.93 |
| +10% | IS | 59.50 | 50.39 | 58.76 | +9.12 | +8.37 | 1.09 | 1.09 | True | +7.37 | +5.53 | -13.36 | -12.93 | 19 | -65.51 / -65.51 / -65.51 |

**Tracking gap vs a constant -1x**, per ETF episode, ETF return minus -1 x the index return, % points (daily reset, fee, rf and roll included). Fix round 1 (D-D4-R4): the registered table was labelled IS 2018-01-01..2025-12-08 but its episodes ran on the NYSE closes to 2026-12-10, so it held S3's episodes too; it is re-cut here from the same NAV arrays. IS = episodes opened from 2018-01-01 and closed by 2025-12-08 (one episode still open on 2025-12-08 is left out); S3 (kill-only, descriptive) = a fresh start on 2025-12-09, episodes closed by 2026-12-08 (one still open then is left out); the third row is the registered table, relabelled. Descriptive: no verdict reads it.

| roll c | span | episodes | mean | median | 5th pct | 95th pct | left out (open at the span end) |
|---|---|---|---|---|---|---|---|
| -5% | IS 2018-01-01..2025-12-08 | 21 | +0.76 | -0.33 | -4.12 | +6.56 | 1 |
| -5% | S3 2025-12-09..2026-12-08 | 4 | -1.45 | -0.79 | -3.64 | -0.19 | 1 |
| -5% | registered: 2018-01-01..2026-12-10 (IS + S3) | 26 | +0.48 | -0.40 | -4.11 | +6.49 | 0 |
| +0% | IS 2018-01-01..2025-12-08 | 21 | +1.18 | -0.07 | -3.84 | +6.79 | 1 |
| +0% | S3 2025-12-09..2026-12-08 | 4 | -0.92 | -0.28 | -2.95 | +0.20 | 1 |
| +0% | registered: 2018-01-01..2026-12-10 (IS + S3) | 26 | +0.94 | -0.02 | -3.72 | +6.70 | 0 |
| +5% | IS 2018-01-01..2025-12-08 | 21 | +1.61 | +0.12 | -3.56 | +7.02 | 1 |
| +5% | S3 2025-12-09..2026-12-08 | 4 | -0.39 | +0.07 | -2.26 | +0.83 | 1 |
| +5% | registered: 2018-01-01..2026-12-10 (IS + S3) | 26 | +1.40 | +0.16 | -3.33 | +6.91 | 0 |
| +10% | IS 2018-01-01..2025-12-08 | 21 | +2.04 | +0.31 | -3.28 | +7.25 | 1 |
| +10% | S3 2025-12-09..2026-12-08 | 4 | +0.14 | +0.41 | -1.57 | +1.46 | 1 |
| +10% | registered: 2018-01-01..2026-12-10 (IS + S3) | 26 | +1.87 | +0.40 | -2.93 | +7.12 | 0 |

## D4.2 instruments_venues-H5: long puts as the short leg (deterministic, synthetic Black-Scholes screen)

Gain and kept as in D4.1. Premium = USD a year paid for puts (and % of the mean account value); received = sale and settlement proceeds a year; fees a year. Lots: 0.01 BTC (85 and 250 USD buy nothing: a lot exceeds V7's short notional), div: no rounding. The decision cell is marked **bold**.

**1,000 USD, 0.01 BTC lots (the decision size)**

| put | IV | lots | window | size | gain arm | gain ref | kept | ratio | B6.2 conv. (0.5) | premium USD/yr | premium %/yr | received USD/yr | fees USD/yr | leg pts/yr | worst episode % | episodes | skipped (lot) | MaxDD arm / V7ns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atm | VRP 10% | lot | stress0 | 1000 | +8.78 | +24.34 | 0.36 | 0.36 | False | 113.00 | 11.04 | 158.78 | 0.77 | +7.08 | -4.34 | 6 | 0 | -48.65 / -56.16 |
| atm | VRP 10% | lot | stress10 | 1000 | +8.78 | +23.11 | 0.38 | 0.38 | False | 113.00 | 11.04 | 158.78 | 0.77 | +7.08 | -4.34 | 6 | 0 | -48.65 / -56.16 |
| atm | VRP 10% | lot | S1 | 1000 | -21.52 | -16.03 | n/a | 1.34 | True | 711.26 | 20.69 | 241.22 | 3.18 | -9.15 | -9.36 | 4 | 0 | -46.93 / -46.93 |
| atm | VRP 10% | lot | S2 | 1000 | -0.78 | +4.81 | -0.16 | -0.16 | False | 191.74 | 7.43 | 144.04 | 1.91 | -0.02 | -3.89 | 12 | 0 | -27.00 / -25.73 |
| atm | VRP 10% | lot | S3 | 1000 | +0.00 | +34.79 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.82 / -30.82 |
| atm | VRP 10% | lot | S12 | 1000 | -5.36 | -0.12 | n/a | 46.07 | False | 1026.68 | 10.34 | 717.81 | 8.96 | -2.82 | -9.36 | 16 | 0 | -46.93 / -46.93 |
| atm | VRP 10% | lot | IS | 1000 | -0.49 | +8.37 | -0.06 | -0.06 | False | 959.19 | 10.57 | 686.37 | 8.23 | -0.36 | -10.51 | 22 | 0 | -65.51 / -65.51 |
| atm | VRP 25% | lot | stress0 | 1000 | +5.50 | +24.34 | 0.23 | 0.23 | False | 126.48 | 12.91 | 149.18 | 0.76 | +4.25 | -4.87 | 6 | 0 | -51.22 / -56.16 |
| atm | VRP 25% | lot | stress10 | 1000 | +5.50 | +23.11 | 0.24 | 0.24 | False | 126.48 | 12.91 | 149.18 | 0.76 | +4.25 | -4.87 | 6 | 0 | -51.22 / -56.16 |
| **atm** | VRP 25% | lot | S1 | 1000 | **-24.56** | -16.03 | **n/a** | 1.53 | False | 806.11 | 23.63 | 273.11 | 3.18 | -10.44 | -10.46 | 4 | 0 | -46.93 / -46.93 |
| atm | VRP 25% | lot | S2 | 1000 | -2.29 | +4.81 | -0.48 | -0.48 | False | 216.69 | 8.67 | 146.52 | 1.88 | -1.09 | -4.62 | 12 | 0 | -27.55 / -25.73 |
| atm | VRP 25% | lot | S3 | 1000 | +0.00 | +34.79 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.82 / -30.82 |
| atm | VRP 25% | lot | S12 | 1000 | -7.60 | -0.12 | n/a | 65.27 | False | 1130.08 | 12.03 | 702.01 | 8.59 | -4.12 | -10.46 | 16 | 0 | -46.93 / -46.93 |
| atm | VRP 25% | lot | IS | 1000 | -2.87 | +8.37 | -0.34 | -0.34 | False | 971.90 | 11.92 | 626.37 | 7.37 | -1.89 | -10.92 | 22 | 0 | -65.51 / -65.51 |
| atm | VRP 40% | lot | stress0 | 1000 | +3.88 | +24.34 | 0.16 | 0.16 | False | 141.92 | 14.86 | 151.30 | 0.76 | +2.76 | -5.41 | 6 | 0 | -52.71 / -56.16 |
| atm | VRP 40% | lot | stress10 | 1000 | +3.88 | +23.11 | 0.17 | 0.17 | False | 141.92 | 14.86 | 151.30 | 0.76 | +2.76 | -5.41 | 6 | 0 | -52.71 / -56.16 |
| atm | VRP 40% | lot | S1 | 1000 | -27.00 | -16.03 | n/a | 1.68 | False | 872.80 | 25.76 | 287.30 | 3.04 | -11.56 | -11.52 | 4 | 0 | -46.93 / -46.93 |
| atm | VRP 40% | lot | S2 | 1000 | -3.98 | +4.81 | -0.83 | -0.83 | False | 240.87 | 9.99 | 147.26 | 1.85 | -2.27 | -5.41 | 12 | 0 | -28.16 / -25.73 |
| atm | VRP 40% | lot | S3 | 1000 | +0.00 | +34.79 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.82 / -30.82 |
| atm | VRP 40% | lot | S12 | 1000 | -9.54 | -0.12 | n/a | 81.96 | False | 1195.04 | 13.37 | 679.45 | 8.06 | -5.29 | -11.52 | 16 | 0 | -46.93 / -46.93 |
| atm | VRP 40% | lot | IS | 1000 | -4.95 | +8.37 | -0.59 | -0.59 | False | 1019.94 | 13.68 | 603.24 | 6.82 | -3.27 | -12.41 | 22 | 0 | -65.51 / -65.51 |
| otm | VRP 10% | lot | stress0 | 1000 | +6.69 | +24.34 | 0.27 | 0.27 | False | 63.30 | 6.37 | 96.93 | 0.70 | +5.46 | -3.05 | 6 | 0 | -50.12 / -56.16 |
| otm | VRP 10% | lot | stress10 | 1000 | +6.69 | +23.11 | 0.29 | 0.29 | False | 63.30 | 6.37 | 96.93 | 0.70 | +5.46 | -3.05 | 6 | 0 | -50.12 / -56.16 |
| otm | VRP 10% | lot | S1 | 1000 | -17.50 | -16.03 | n/a | 1.09 | True | 453.66 | 13.05 | 69.54 | 2.87 | -7.39 | -8.11 | 4 | 0 | -46.93 / -46.93 |
| otm | VRP 10% | lot | S2 | 1000 | -0.10 | +4.81 | -0.02 | -0.02 | False | 89.56 | 3.48 | 70.68 | 1.72 | +0.21 | -3.85 | 12 | 0 | -25.98 / -25.73 |
| otm | VRP 10% | lot | S3 | 1000 | +0.00 | +34.79 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.82 / -30.82 |
| otm | VRP 10% | lot | S12 | 1000 | -4.26 | -0.12 | n/a | 36.60 | False | 511.24 | 4.94 | 298.47 | 7.76 | -2.28 | -8.11 | 16 | 0 | -46.93 / -46.93 |
| otm | VRP 10% | lot | IS | 1000 | -0.42 | +8.37 | -0.05 | -0.05 | False | 460.91 | 5.08 | 285.84 | 6.96 | -0.36 | -8.28 | 22 | 0 | -65.51 / -65.51 |
| otm | VRP 25% | lot | stress0 | 1000 | +3.78 | +24.34 | 0.16 | 0.16 | False | 76.43 | 8.01 | 89.77 | 0.69 | +2.92 | -3.65 | 6 | 0 | -52.80 / -56.16 |
| otm | VRP 25% | lot | stress10 | 1000 | +3.78 | +23.11 | 0.16 | 0.16 | False | 76.43 | 8.01 | 89.77 | 0.69 | +2.92 | -3.65 | 6 | 0 | -52.80 / -56.16 |
| **otm** | VRP 25% | lot | S1 | 1000 | **-20.48** | -16.03 | **n/a** | 1.28 | True | 539.49 | 15.64 | 92.51 | 3.08 | -8.65 | -9.23 | 4 | 0 | -46.93 / -46.93 |
| otm | VRP 25% | lot | S2 | 1000 | -2.28 | +4.81 | -0.47 | -0.47 | False | 107.71 | 4.34 | 57.06 | 1.57 | -1.27 | -4.74 | 12 | 0 | -26.67 / -25.73 |
| otm | VRP 25% | lot | S3 | 1000 | +0.00 | +34.79 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.82 / -30.82 |
| otm | VRP 25% | lot | S12 | 1000 | -6.55 | -0.12 | n/a | 56.23 | False | 608.67 | 6.26 | 283.36 | 7.61 | -3.64 | -9.23 | 16 | 0 | -46.93 / -46.93 |
| otm | VRP 25% | lot | IS | 1000 | -2.91 | +8.37 | -0.35 | -0.35 | False | 514.01 | 6.33 | 254.61 | 6.29 | -1.95 | -9.96 | 22 | 0 | -65.51 / -65.51 |
| otm | VRP 40% | lot | stress0 | 1000 | +2.27 | +24.34 | 0.09 | 0.09 | False | 90.27 | 9.69 | 91.32 | 0.69 | +1.52 | -4.25 | 6 | 0 | -54.16 / -56.16 |
| otm | VRP 40% | lot | stress10 | 1000 | +2.27 | +23.11 | 0.10 | 0.10 | False | 90.27 | 9.69 | 91.32 | 0.69 | +1.52 | -4.25 | 6 | 0 | -54.16 / -56.16 |
| otm | VRP 40% | lot | S1 | 1000 | -23.41 | -16.03 | n/a | 1.46 | True | 625.45 | 18.27 | 117.43 | 3.18 | -9.90 | -10.32 | 4 | 0 | -46.93 / -46.93 |
| otm | VRP 40% | lot | S2 | 1000 | -3.98 | +4.81 | -0.83 | -0.83 | False | 131.50 | 5.49 | 58.14 | 1.61 | -2.45 | -5.65 | 12 | 0 | -27.54 / -25.73 |
| otm | VRP 40% | lot | S3 | 1000 | +0.00 | +34.79 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.82 / -30.82 |
| otm | VRP 40% | lot | S12 | 1000 | -8.62 | -0.12 | n/a | 74.00 | False | 704.11 | 7.65 | 278.88 | 7.46 | -4.85 | -10.32 | 16 | 0 | -46.93 / -46.93 |
| otm | VRP 40% | lot | IS | 1000 | -5.10 | +8.37 | -0.61 | -0.61 | False | 577.68 | 7.82 | 235.87 | 5.92 | -3.43 | -11.46 | 22 | 0 | -65.51 / -65.51 |

**Divisible (no lot), 85 and 1,000 USD**

| put | IV | lots | window | size | gain arm | gain ref | kept | ratio | B6.2 conv. (0.5) | premium USD/yr | premium %/yr | received USD/yr | fees USD/yr | leg pts/yr | worst episode % | episodes | skipped (lot) | MaxDD arm / V7ns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atm | VRP 10% | div | stress0 | 85 | +8.62 | +23.23 | 0.37 | 0.37 | False | 10.35 | 12.07 | 14.07 | 0.07 | +7.02 | -4.81 | 6 | 0 | -48.97 / -56.81 |
| atm | VRP 10% | div | stress10 | 85 | +8.62 | +22.02 | 0.39 | 0.39 | False | 10.35 | 12.07 | 14.07 | 0.07 | +7.02 | -4.81 | 6 | 0 | -48.97 / -56.81 |
| atm | VRP 10% | div | S1 | 85 | -23.25 | -15.88 | n/a | 1.46 | True | 64.94 | 22.25 | 21.61 | 0.29 | -9.97 | -10.53 | 4 | 0 | -46.81 / -46.81 |
| atm | VRP 10% | div | S2 | 85 | +0.28 | +4.80 | 0.06 | 0.06 | False | 20.60 | 9.38 | 16.91 | 0.21 | +0.80 | -4.54 | 12 | 0 | -27.35 / -25.73 |
| atm | VRP 10% | div | S3 | 85 | +15.32 | +34.92 | 0.44 | 0.44 | False | 15.58 | 16.43 | 18.23 | 0.16 | +13.60 | -2.97 | 5 | 0 | -21.13 / -29.97 |
| atm | VRP 10% | div | S12 | 85 | -5.44 | -0.06 | n/a | 90.78 | False | 92.14 | 10.86 | 64.93 | 0.80 | -2.83 | -10.53 | 16 | 0 | -46.81 / -46.81 |
| atm | VRP 10% | div | IS | 85 | -0.58 | +8.33 | -0.07 | -0.07 | False | 81.54 | 10.90 | 59.15 | 0.70 | -0.35 | -10.53 | 22 | 0 | -65.58 / -65.58 |
| atm | VRP 25% | div | stress0 | 85 | +6.60 | +23.23 | 0.28 | 0.28 | False | 11.56 | 13.90 | 13.93 | 0.07 | +5.24 | -5.28 | 6 | 0 | -50.87 / -56.81 |
| atm | VRP 25% | div | stress10 | 85 | +6.60 | +22.02 | 0.30 | 0.30 | False | 11.56 | 13.90 | 13.93 | 0.07 | +5.24 | -5.28 | 6 | 0 | -50.87 / -56.81 |
| atm | VRP 25% | div | S1 | 85 | -26.04 | -15.88 | n/a | 1.64 | False | 72.95 | 25.20 | 24.18 | 0.28 | -11.30 | -11.76 | 4 | 0 | -46.81 / -46.81 |
| atm | VRP 25% | div | S2 | 85 | -1.80 | +4.80 | -0.37 | -0.37 | False | 22.77 | 10.81 | 16.50 | 0.20 | -0.64 | -5.21 | 12 | 0 | -27.87 / -25.73 |
| atm | VRP 25% | div | S3 | 85 | +13.11 | +34.92 | 0.38 | 0.38 | False | 17.64 | 18.87 | 18.14 | 0.16 | +11.68 | -3.50 | 5 | 0 | -21.23 / -29.97 |
| atm | VRP 25% | div | S12 | 85 | -7.72 | -0.06 | n/a | 128.81 | False | 100.37 | 12.55 | 63.06 | 0.76 | -4.23 | -11.76 | 16 | 0 | -46.81 / -46.81 |
| atm | VRP 25% | div | IS | 85 | -2.83 | +8.33 | -0.34 | -0.34 | False | 85.66 | 12.60 | 55.47 | 0.64 | -1.84 | -11.76 | 22 | 0 | -65.58 / -65.58 |
| atm | VRP 40% | div | stress0 | 85 | +4.66 | +23.23 | 0.20 | 0.20 | False | 12.77 | 15.81 | 13.87 | 0.07 | +3.50 | -5.73 | 6 | 0 | -52.65 / -56.81 |
| atm | VRP 40% | div | stress10 | 85 | +4.66 | +22.02 | 0.21 | 0.21 | False | 12.77 | 15.81 | 13.87 | 0.07 | +3.50 | -5.73 | 6 | 0 | -52.65 / -56.81 |
| atm | VRP 40% | div | S1 | 85 | -29.26 | -15.88 | n/a | 1.84 | False | 80.57 | 28.08 | 26.76 | 0.28 | -12.59 | -12.96 | 4 | 0 | -46.81 / -46.81 |
| atm | VRP 40% | div | S2 | 85 | -3.83 | +4.80 | -0.80 | -0.80 | False | 24.88 | 12.31 | 16.27 | 0.19 | -2.06 | -5.88 | 12 | 0 | -28.37 / -25.73 |
| atm | VRP 40% | div | S3 | 85 | +10.99 | +34.92 | 0.31 | 0.31 | False | 19.66 | 21.34 | 18.05 | 0.16 | +9.80 | -4.03 | 5 | 0 | -21.29 / -29.97 |
| atm | VRP 40% | div | S12 | 85 | -10.12 | -0.06 | n/a | 168.88 | False | 107.56 | 14.34 | 61.58 | 0.72 | -5.60 | -12.96 | 16 | 0 | -46.81 / -46.81 |
| atm | VRP 40% | div | IS | 85 | -5.07 | +8.33 | -0.61 | -0.61 | False | 88.84 | 14.39 | 52.49 | 0.59 | -3.31 | -12.96 | 22 | 0 | -65.58 / -65.58 |
| otm | VRP 10% | div | stress0 | 85 | +6.26 | +23.23 | 0.27 | 0.27 | False | 5.70 | 6.88 | 8.48 | 0.06 | +5.47 | -3.29 | 6 | 0 | -51.18 / -56.81 |
| otm | VRP 10% | div | stress10 | 85 | +6.26 | +22.02 | 0.28 | 0.28 | False | 5.70 | 6.88 | 8.48 | 0.06 | +5.47 | -3.29 | 6 | 0 | -51.18 / -56.81 |
| otm | VRP 10% | div | S1 | 85 | -19.17 | -15.88 | n/a | 1.21 | True | 42.25 | 14.30 | 6.33 | 0.26 | -8.15 | -9.12 | 4 | 0 | -46.81 / -46.81 |
| otm | VRP 10% | div | S2 | 85 | -0.04 | +4.80 | -0.01 | -0.01 | False | 9.00 | 4.12 | 6.94 | 0.17 | +0.35 | -4.03 | 12 | 0 | -26.37 / -25.73 |
| otm | VRP 10% | div | S3 | 85 | +11.29 | +34.92 | 0.32 | 0.32 | False | 5.83 | 6.21 | 9.04 | 0.15 | +10.23 | -1.69 | 5 | 0 | -23.22 / -29.97 |
| otm | VRP 10% | div | S12 | 85 | -4.64 | -0.06 | n/a | 77.39 | False | 46.09 | 5.27 | 26.68 | 0.70 | -2.51 | -9.12 | 16 | 0 | -46.81 / -46.81 |
| otm | VRP 10% | div | IS | 85 | -0.79 | +8.33 | -0.09 | -0.09 | False | 39.38 | 5.32 | 24.10 | 0.59 | -0.50 | -9.12 | 22 | 0 | -65.58 / -65.58 |
| otm | VRP 25% | div | stress0 | 85 | +4.46 | +23.23 | 0.19 | 0.19 | False | 6.86 | 8.50 | 8.42 | 0.06 | +3.83 | -3.85 | 6 | 0 | -52.84 / -56.81 |
| otm | VRP 25% | div | stress10 | 85 | +4.46 | +22.02 | 0.20 | 0.20 | False | 6.86 | 8.50 | 8.42 | 0.06 | +3.83 | -3.85 | 6 | 0 | -52.84 / -56.81 |
| otm | VRP 25% | div | S1 | 85 | -22.28 | -15.88 | n/a | 1.40 | True | 49.75 | 16.99 | 8.33 | 0.28 | -9.47 | -10.38 | 4 | 0 | -46.81 / -46.81 |
| otm | VRP 25% | div | S2 | 85 | -1.92 | +4.80 | -0.40 | -0.40 | False | 11.11 | 5.28 | 6.70 | 0.17 | -0.94 | -4.89 | 12 | 0 | -27.18 / -25.73 |
| otm | VRP 25% | div | S3 | 85 | +9.48 | +34.92 | 0.27 | 0.27 | False | 7.48 | 8.08 | 8.72 | 0.15 | +8.59 | -2.13 | 5 | 0 | -23.17 / -29.97 |
| otm | VRP 25% | div | S12 | 85 | -6.88 | -0.06 | n/a | 114.70 | False | 55.01 | 6.68 | 25.84 | 0.68 | -3.82 | -10.38 | 16 | 0 | -46.81 / -46.81 |
| otm | VRP 25% | div | IS | 85 | -2.90 | +8.33 | -0.35 | -0.35 | False | 45.50 | 6.73 | 22.68 | 0.56 | -1.89 | -10.38 | 22 | 0 | -65.58 / -65.58 |
| otm | VRP 40% | div | stress0 | 85 | +2.71 | +23.23 | 0.12 | 0.12 | False | 8.00 | 10.19 | 8.41 | 0.06 | +2.23 | -4.39 | 6 | 0 | -54.42 / -56.81 |
| otm | VRP 40% | div | stress10 | 85 | +2.71 | +22.02 | 0.12 | 0.12 | False | 8.00 | 10.19 | 8.41 | 0.06 | +2.23 | -4.39 | 6 | 0 | -54.42 / -56.81 |
| otm | VRP 40% | div | S1 | 85 | -25.01 | -15.88 | n/a | 1.58 | False | 57.19 | 19.68 | 10.47 | 0.28 | -10.76 | -11.60 | 4 | 0 | -46.81 / -46.81 |
| otm | VRP 40% | div | S2 | 85 | -3.81 | +4.80 | -0.79 | -0.79 | False | 13.15 | 6.50 | 6.50 | 0.17 | -2.26 | -5.76 | 12 | 0 | -28.00 / -25.73 |
| otm | VRP 40% | div | S3 | 85 | +7.67 | +34.92 | 0.22 | 0.22 | False | 9.17 | 10.04 | 8.45 | 0.15 | +6.93 | -2.58 | 5 | 0 | -23.10 / -29.97 |
| otm | VRP 40% | div | S12 | 85 | -9.00 | -0.06 | n/a | 150.19 | False | 63.48 | 8.15 | 25.38 | 0.66 | -5.12 | -11.60 | 16 | 0 | -46.81 / -46.81 |
| otm | VRP 40% | div | IS | 85 | -4.97 | +8.33 | -0.60 | -0.60 | False | 50.80 | 8.22 | 21.61 | 0.53 | -3.27 | -11.60 | 22 | 0 | -65.58 / -65.58 |
| atm | VRP 10% | div | stress0 | 1000 | +8.63 | +24.34 | 0.35 | 0.35 | False | 122.86 | 12.03 | 167.07 | 0.85 | +6.99 | -4.81 | 6 | 0 | -48.65 / -56.16 |
| atm | VRP 10% | div | stress10 | 1000 | +8.63 | +23.11 | 0.37 | 0.37 | False | 122.86 | 12.03 | 167.07 | 0.85 | +6.99 | -4.81 | 6 | 0 | -48.65 / -56.16 |
| atm | VRP 10% | div | S1 | 1000 | -23.44 | -16.03 | n/a | 1.46 | True | 759.63 | 22.24 | 252.57 | 3.34 | -9.97 | -10.53 | 4 | 0 | -46.93 / -46.93 |
| atm | VRP 10% | div | S2 | 1000 | +0.25 | +4.81 | 0.05 | 0.05 | False | 243.89 | 9.37 | 200.09 | 2.44 | +0.80 | -4.54 | 12 | 0 | -27.49 / -25.73 |
| atm | VRP 10% | div | S3 | 1000 | +15.11 | +34.79 | 0.43 | 0.43 | False | 182.83 | 16.40 | 214.63 | 1.90 | +13.61 | -2.97 | 5 | 0 | -22.08 / -30.82 |
| atm | VRP 10% | div | S12 | 1000 | -5.50 | -0.12 | n/a | 47.24 | False | 1075.67 | 10.87 | 757.68 | 9.33 | -2.83 | -10.53 | 16 | 0 | -46.93 / -46.93 |
| atm | VRP 10% | div | IS | 1000 | -0.52 | +8.37 | -0.06 | -0.06 | False | 984.13 | 10.90 | 713.46 | 8.48 | -0.35 | -10.53 | 22 | 0 | -65.51 / -65.51 |
| atm | VRP 25% | div | stress0 | 1000 | +6.68 | +24.34 | 0.27 | 0.27 | False | 137.40 | 13.84 | 165.62 | 0.83 | +5.20 | -5.28 | 6 | 0 | -50.14 / -56.16 |
| atm | VRP 25% | div | stress10 | 1000 | +6.68 | +23.11 | 0.29 | 0.29 | False | 137.40 | 13.84 | 165.62 | 0.83 | +5.20 | -5.28 | 6 | 0 | -50.14 / -56.16 |
| atm | VRP 25% | div | S1 | 1000 | -26.55 | -16.03 | n/a | 1.66 | False | 852.29 | 25.17 | 282.29 | 3.29 | -11.30 | -11.76 | 4 | 0 | -46.93 / -46.93 |
| atm | VRP 25% | div | S2 | 1000 | -1.82 | +4.81 | -0.38 | -0.38 | False | 269.50 | 10.80 | 195.26 | 2.37 | -0.64 | -5.21 | 12 | 0 | -28.00 / -25.73 |
| atm | VRP 25% | div | S3 | 1000 | +12.94 | +34.79 | 0.37 | 0.37 | False | 206.96 | 18.84 | 213.46 | 1.89 | +11.69 | -3.50 | 5 | 0 | -22.17 / -30.82 |
| atm | VRP 25% | div | S12 | 1000 | -7.88 | -0.12 | n/a | 67.70 | False | 1167.95 | 12.56 | 733.33 | 8.84 | -4.23 | -11.76 | 16 | 0 | -46.93 / -46.93 |
| atm | VRP 25% | div | IS | 1000 | -2.80 | +8.37 | -0.33 | -0.33 | False | 1032.77 | 12.60 | 668.41 | 7.77 | -1.85 | -11.76 | 22 | 0 | -65.51 / -65.51 |
| atm | VRP 40% | div | stress0 | 1000 | +4.72 | +24.34 | 0.19 | 0.19 | False | 151.81 | 15.75 | 164.91 | 0.82 | +3.47 | -5.73 | 6 | 0 | -51.94 / -56.16 |
| atm | VRP 40% | div | stress10 | 1000 | +4.72 | +23.11 | 0.20 | 0.20 | False | 151.81 | 15.75 | 164.91 | 0.82 | +3.47 | -5.73 | 6 | 0 | -51.94 / -56.16 |
| atm | VRP 40% | div | S1 | 1000 | -29.37 | -16.03 | n/a | 1.83 | False | 942.34 | 28.05 | 312.82 | 3.25 | -12.58 | -12.96 | 4 | 0 | -46.93 / -46.93 |
| atm | VRP 40% | div | S2 | 1000 | -3.88 | +4.81 | -0.81 | -0.81 | False | 294.49 | 12.31 | 192.47 | 2.30 | -2.06 | -5.88 | 12 | 0 | -28.51 / -25.73 |
| atm | VRP 40% | div | S3 | 1000 | +10.84 | +34.79 | 0.31 | 0.31 | False | 230.64 | 21.31 | 212.48 | 1.87 | +9.81 | -4.03 | 5 | 0 | -22.24 / -30.82 |
| atm | VRP 40% | div | S12 | 1000 | -10.18 | -0.12 | n/a | 87.40 | False | 1255.45 | 14.34 | 718.47 | 8.43 | -5.60 | -12.96 | 16 | 0 | -46.93 / -46.93 |
| atm | VRP 40% | div | IS | 1000 | -5.02 | +8.37 | -0.60 | -0.60 | False | 1072.26 | 14.38 | 633.27 | 7.15 | -3.32 | -12.96 | 22 | 0 | -65.51 / -65.51 |
| otm | VRP 10% | div | stress0 | 1000 | +6.65 | +24.34 | 0.27 | 0.27 | False | 67.79 | 6.83 | 100.80 | 0.75 | +5.44 | -3.29 | 6 | 0 | -50.16 / -56.16 |
| otm | VRP 10% | div | stress10 | 1000 | +6.65 | +23.11 | 0.29 | 0.29 | False | 67.79 | 6.83 | 100.80 | 0.75 | +5.44 | -3.29 | 6 | 0 | -50.16 / -56.16 |
| otm | VRP 10% | div | S1 | 1000 | -19.31 | -16.03 | n/a | 1.20 | True | 494.42 | 14.30 | 74.06 | 3.07 | -8.16 | -9.12 | 4 | 0 | -46.93 / -46.93 |
| otm | VRP 10% | div | S2 | 1000 | -0.05 | +4.81 | -0.01 | -0.01 | False | 106.64 | 4.12 | 82.15 | 2.03 | +0.35 | -4.03 | 12 | 0 | -26.32 / -25.73 |
| otm | VRP 10% | div | S3 | 1000 | +11.14 | +34.79 | 0.32 | 0.32 | False | 68.37 | 6.20 | 106.45 | 1.72 | +10.24 | -1.69 | 5 | 0 | -24.14 / -30.82 |
| otm | VRP 10% | div | S12 | 1000 | -4.70 | -0.12 | n/a | 40.34 | False | 538.37 | 5.28 | 311.43 | 8.13 | -2.51 | -9.12 | 16 | 0 | -46.93 / -46.93 |
| otm | VRP 10% | div | IS | 1000 | -0.68 | +8.37 | -0.08 | -0.08 | False | 476.93 | 5.32 | 291.38 | 7.14 | -0.51 | -9.12 | 22 | 0 | -65.51 / -65.51 |
| otm | VRP 25% | div | stress0 | 1000 | +4.83 | +24.34 | 0.20 | 0.20 | False | 81.51 | 8.44 | 100.10 | 0.74 | +3.80 | -3.85 | 6 | 0 | -51.85 / -56.16 |
| otm | VRP 25% | div | stress10 | 1000 | +4.83 | +23.11 | 0.21 | 0.21 | False | 81.51 | 8.44 | 100.10 | 0.74 | +3.80 | -3.85 | 6 | 0 | -51.85 / -56.16 |
| otm | VRP 25% | div | S1 | 1000 | -22.42 | -16.03 | n/a | 1.40 | True | 582.26 | 16.99 | 97.41 | 3.25 | -9.48 | -10.38 | 4 | 0 | -46.93 / -46.93 |
| otm | VRP 25% | div | S2 | 1000 | -1.93 | +4.81 | -0.40 | -0.40 | False | 131.57 | 5.28 | 79.24 | 2.02 | -0.94 | -4.89 | 12 | 0 | -26.85 / -25.73 |
| otm | VRP 25% | div | S3 | 1000 | +9.36 | +34.79 | 0.27 | 0.27 | False | 87.72 | 8.06 | 102.65 | 1.75 | +8.60 | -2.13 | 5 | 0 | -24.09 / -30.82 |
| otm | VRP 25% | div | S12 | 1000 | -6.93 | -0.12 | n/a | 59.52 | False | 642.45 | 6.68 | 301.63 | 7.95 | -3.82 | -10.38 | 16 | 0 | -46.93 / -46.93 |
| otm | VRP 25% | div | IS | 1000 | -2.81 | +8.37 | -0.34 | -0.34 | False | 550.74 | 6.73 | 274.13 | 6.75 | -1.90 | -10.38 | 22 | 0 | -65.51 / -65.51 |
| otm | VRP 40% | div | stress0 | 1000 | +3.14 | +24.34 | 0.13 | 0.13 | False | 95.19 | 10.11 | 100.05 | 0.73 | +2.20 | -4.39 | 6 | 0 | -53.38 / -56.16 |
| otm | VRP 40% | div | stress10 | 1000 | +3.14 | +23.11 | 0.14 | 0.14 | False | 95.19 | 10.11 | 100.05 | 0.73 | +2.20 | -4.39 | 6 | 0 | -53.38 / -56.16 |
| otm | VRP 40% | div | S1 | 1000 | -25.25 | -16.03 | n/a | 1.58 | False | 668.54 | 19.66 | 122.29 | 3.31 | -10.76 | -11.60 | 4 | 0 | -46.93 / -46.93 |
| otm | VRP 40% | div | S2 | 1000 | -3.83 | +4.81 | -0.80 | -0.80 | False | 155.70 | 6.50 | 76.94 | 2.00 | -2.26 | -5.76 | 12 | 0 | -27.67 / -25.73 |
| otm | VRP 40% | div | S3 | 1000 | +7.57 | +34.79 | 0.22 | 0.22 | False | 107.61 | 10.02 | 99.46 | 1.80 | +6.94 | -2.58 | 5 | 0 | -24.02 / -30.82 |
| otm | VRP 40% | div | S12 | 1000 | -9.11 | -0.12 | n/a | 78.23 | False | 740.14 | 8.16 | 295.69 | 7.74 | -5.12 | -11.60 | 16 | 0 | -46.93 / -46.93 |
| otm | VRP 40% | div | IS | 1000 | -4.86 | +8.37 | -0.58 | -0.58 | False | 615.40 | 8.22 | 261.45 | 6.37 | -3.28 | -11.60 | 22 | 0 | -65.51 / -65.51 |

**Lots at 85 and 250 USD (VRP 25%)**

| put | IV | lots | window | size | gain arm | gain ref | kept | ratio | B6.2 conv. (0.5) | premium USD/yr | premium %/yr | received USD/yr | fees USD/yr | leg pts/yr | worst episode % | episodes | skipped (lot) | MaxDD arm / V7ns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atm | VRP 25% | lot | stress0 | 85 | +0.00 | +23.23 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 6 | -56.81 / -56.81 |
| atm | VRP 25% | lot | S1 | 85 | +0.00 | -15.88 | n/a | -0.00 | True | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 4 | -46.81 / -46.81 |
| atm | VRP 25% | lot | S2 | 85 | +0.00 | +4.80 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 12 | -25.73 / -25.73 |
| atm | VRP 25% | lot | S3 | 85 | +0.00 | +34.92 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -29.97 / -29.97 |
| atm | VRP 25% | lot | IS | 85 | -3.55 | +8.33 | -0.43 | -0.43 | False | 40.39 | 5.92 | 13.23 | 0.32 | -2.35 | -4.89 | 9 | 13 | -65.58 / -65.58 |
| otm | VRP 25% | lot | stress0 | 85 | +0.00 | +23.23 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 6 | -56.81 / -56.81 |
| otm | VRP 25% | lot | S1 | 85 | +0.00 | -15.88 | n/a | -0.00 | True | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 4 | -46.81 / -46.81 |
| otm | VRP 25% | lot | S2 | 85 | +0.00 | +4.80 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 12 | -25.73 / -25.73 |
| otm | VRP 25% | lot | S3 | 85 | +0.00 | +34.92 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -29.97 / -29.97 |
| otm | VRP 25% | lot | IS | 85 | -2.28 | +8.33 | -0.27 | -0.27 | False | 20.42 | 2.89 | 2.98 | 0.27 | -1.52 | -3.25 | 9 | 13 | -65.58 / -65.58 |
| atm | VRP 25% | lot | stress0 | 250 | +4.97 | +24.66 | 0.20 | 0.20 | False | 25.80 | 10.44 | 31.72 | 0.15 | +3.94 | -3.17 | 6 | 0 | -51.19 / -55.66 |
| atm | VRP 25% | lot | S1 | 250 | -16.29 | -16.10 | n/a | 1.01 | True | 139.39 | 15.82 | 48.67 | 0.56 | -6.84 | -6.91 | 4 | 0 | -46.86 / -46.86 |
| atm | VRP 25% | lot | S2 | 250 | +0.00 | +4.62 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 12 | -25.73 / -25.73 |
| atm | VRP 25% | lot | S3 | 250 | +0.00 | +34.69 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.36 / -30.36 |
| atm | VRP 25% | lot | IS | 250 | -1.52 | +8.42 | -0.18 | -0.18 | False | 216.48 | 9.71 | 142.22 | 1.70 | -0.99 | -6.19 | 22 | 0 | -65.45 / -65.45 |
| otm | VRP 25% | lot | stress0 | 250 | +3.36 | +24.66 | 0.14 | 0.14 | False | 15.89 | 6.59 | 19.32 | 0.13 | +2.63 | -2.37 | 6 | 0 | -52.66 / -55.66 |
| otm | VRP 25% | lot | S1 | 250 | -13.49 | -16.10 | n/a | 0.84 | True | 92.79 | 10.45 | 16.11 | 0.54 | -5.72 | -6.10 | 4 | 0 | -46.86 / -46.86 |
| otm | VRP 25% | lot | S2 | 250 | +0.00 | +4.62 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 12 | -25.73 / -25.73 |
| otm | VRP 25% | lot | S3 | 250 | +0.00 | +34.69 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.36 / -30.36 |
| otm | VRP 25% | lot | IS | 250 | -1.38 | +8.42 | -0.16 | -0.16 | False | 115.32 | 5.21 | 64.93 | 1.53 | -0.96 | -5.63 | 22 | 0 | -65.45 / -65.45 |

**DVOL arm (descriptive)**

| put | IV | lots | window | size | gain arm | gain ref | kept | ratio | B6.2 conv. (0.5) | premium USD/yr | premium %/yr | received USD/yr | fees USD/yr | leg pts/yr | worst episode % | episodes | skipped (lot) | MaxDD arm / V7ns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atm | DVOL | lot | S1d | 85 | +0.00 | -15.16 | n/a | -0.00 | True | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 4 | -36.54 / -36.54 |
| atm | DVOL | lot | S2 | 85 | +0.00 | +4.80 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 12 | -25.73 / -25.73 |
| atm | DVOL | lot | S3 | 85 | +0.00 | +34.92 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -29.97 / -29.97 |
| atm | DVOL | lot | S12d | 85 | +0.00 | +0.01 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 16 | -36.54 / -36.54 |
| otm | DVOL | lot | S1d | 85 | +0.00 | -15.16 | n/a | -0.00 | True | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 4 | -36.54 / -36.54 |
| otm | DVOL | lot | S2 | 85 | +0.00 | +4.80 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 12 | -25.73 / -25.73 |
| otm | DVOL | lot | S3 | 85 | +0.00 | +34.92 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -29.97 / -29.97 |
| otm | DVOL | lot | S12d | 85 | +0.00 | +0.01 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 16 | -36.54 / -36.54 |
| atm | DVOL | lot | S1d | 250 | +0.00 | -15.39 | n/a | -0.00 | True | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 4 | -36.78 / -36.78 |
| atm | DVOL | lot | S2 | 250 | +0.00 | +4.62 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 12 | -25.73 / -25.73 |
| atm | DVOL | lot | S3 | 250 | +0.00 | +34.69 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.36 / -30.36 |
| atm | DVOL | lot | S12d | 250 | +0.00 | -0.14 | n/a | -0.00 | True | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 16 | -36.78 / -36.78 |
| otm | DVOL | lot | S1d | 250 | +0.00 | -15.39 | n/a | -0.00 | True | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 4 | -36.78 / -36.78 |
| otm | DVOL | lot | S2 | 250 | +0.00 | +4.62 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 12 | -25.73 / -25.73 |
| otm | DVOL | lot | S3 | 250 | +0.00 | +34.69 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.36 / -30.36 |
| otm | DVOL | lot | S12d | 250 | +0.00 | -0.14 | n/a | -0.00 | True | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 16 | -36.78 / -36.78 |
| atm | DVOL | lot | S1d | 1000 | -12.41 | -15.23 | n/a | 0.81 | True | 194.43 | 21.31 | 77.05 | 1.04 | -14.20 | -5.67 | 3 | 1 | -40.02 / -36.52 |
| atm | DVOL | lot | S2 | 1000 | +1.57 | +4.81 | 0.33 | 0.33 | False | 192.51 | 7.33 | 194.77 | 2.09 | +1.48 | -2.67 | 12 | 0 | -25.86 / -25.73 |
| atm | DVOL | lot | S3 | 1000 | +0.00 | +34.79 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.82 / -30.82 |
| atm | DVOL | lot | S12d | 1000 | -2.94 | -0.11 | n/a | 26.37 | False | 162.58 | 7.88 | 124.93 | 1.56 | -2.09 | -5.67 | 14 | 2 | -40.02 / -36.52 |
| otm | DVOL | lot | S1d | 1000 | -8.74 | -15.23 | n/a | 0.57 | True | 114.41 | 12.33 | 32.40 | 1.01 | -10.02 | -4.49 | 3 | 1 | -39.25 / -36.52 |
| otm | DVOL | lot | S2 | 1000 | +0.64 | +4.81 | 0.13 | 0.13 | False | 75.23 | 2.90 | 80.70 | 1.77 | +0.69 | -3.24 | 12 | 0 | -26.12 / -25.73 |
| otm | DVOL | lot | S3 | 1000 | +0.00 | +34.79 | 0.00 | 0.00 | False | -0.00 | -0.00 | 0.00 | -0.00 | +0.00 | 0.00 | 0 | 5 | -30.82 / -30.82 |
| otm | DVOL | lot | S12d | 1000 | -1.94 | -0.11 | n/a | 17.43 | False | 71.02 | 3.33 | 51.53 | 1.36 | -1.42 | -4.49 | 14 | 2 | -39.25 / -36.52 |
| atm | DVOL | div | S1d | 85 | -14.29 | -15.16 | n/a | 0.94 | True | 22.21 | 28.69 | 10.68 | 0.12 | -16.52 | -6.05 | 4 | 0 | -40.43 / -36.54 |
| atm | DVOL | div | S2 | 85 | +1.76 | +4.80 | 0.37 | 0.37 | False | 19.40 | 8.64 | 19.02 | 0.21 | +1.75 | -3.23 | 12 | 0 | -26.12 / -25.73 |
| atm | DVOL | div | S3 | 85 | +19.91 | +34.92 | 0.57 | 0.57 | True | 12.94 | 13.20 | 20.18 | 0.16 | +17.25 | -1.89 | 5 | 0 | -20.91 / -29.97 |
| atm | DVOL | div | S12d | 85 | -2.16 | +0.01 | -161.28 | -161.28 | False | 17.71 | 10.09 | 15.54 | 0.17 | -1.25 | -6.05 | 16 | 0 | -40.43 / -36.54 |
| otm | DVOL | div | S1d | 85 | -11.12 | -15.16 | n/a | 0.73 | True | 12.92 | 16.42 | 3.99 | 0.12 | -12.75 | -4.80 | 4 | 0 | -39.59 / -36.54 |
| otm | DVOL | div | S2 | 85 | +0.89 | +4.80 | 0.19 | 0.19 | False | 7.62 | 3.44 | 7.96 | 0.18 | +0.93 | -3.42 | 12 | 0 | -26.75 / -25.73 |
| otm | DVOL | div | S3 | 85 | +13.86 | +34.92 | 0.40 | 0.40 | False | 3.79 | 3.94 | 10.56 | 0.15 | +12.16 | -0.89 | 5 | 0 | -23.26 / -29.97 |
| otm | DVOL | div | S12d | 85 | -2.00 | +0.01 | -149.40 | -149.40 | False | 7.81 | 4.38 | 6.60 | 0.15 | -1.31 | -4.80 | 16 | 0 | -39.59 / -36.54 |
| atm | DVOL | div | S1d | 1000 | -14.14 | -15.23 | n/a | 0.93 | True | 261.23 | 28.70 | 125.60 | 1.43 | -16.52 | -6.05 | 4 | 0 | -40.26 / -36.52 |
| atm | DVOL | div | S2 | 1000 | +1.75 | +4.81 | 0.36 | 0.36 | False | 229.66 | 8.64 | 225.13 | 2.48 | +1.75 | -3.23 | 12 | 0 | -26.20 / -25.73 |
| atm | DVOL | div | S3 | 1000 | +19.64 | +34.79 | 0.56 | 0.56 | True | 151.79 | 13.18 | 237.55 | 1.94 | +17.26 | -1.89 | 5 | 0 | -21.86 / -30.82 |
| atm | DVOL | div | S12d | 1000 | -2.15 | -0.11 | n/a | 19.28 | False | 208.99 | 10.08 | 183.47 | 2.03 | -1.25 | -6.05 | 16 | 0 | -40.26 / -36.52 |
| otm | DVOL | div | S1d | 1000 | -10.96 | -15.23 | n/a | 0.72 | True | 151.92 | 16.42 | 46.98 | 1.42 | -12.75 | -4.80 | 4 | 0 | -39.44 / -36.52 |
| otm | DVOL | div | S2 | 1000 | +0.89 | +4.81 | 0.19 | 0.19 | False | 90.28 | 3.44 | 94.19 | 2.12 | +0.93 | -3.42 | 12 | 0 | -26.41 / -25.73 |
| otm | DVOL | div | S3 | 1000 | +13.67 | +34.79 | 0.39 | 0.39 | False | 44.46 | 3.94 | 124.25 | 1.73 | +12.17 | -0.89 | 5 | 0 | -24.18 / -30.82 |
| otm | DVOL | div | S12d | 1000 | -1.97 | -0.11 | n/a | 17.69 | False | 92.18 | 4.37 | 77.90 | 1.81 | -1.31 | -4.80 | 16 | 0 | -39.44 / -36.52 |

## D4.3 short_leg_small_venue-H5: yield on idle quote cash (deterministic)

**Arm (a), OKX USDT lending x 0.9 on V7ns cash** (gross = CAGR with yield - CAGR without; net = gross - h x 50% x mean cash share; the -12% mark on 2023-03-11 lowers that day's value by 12% of its cash)

| window | size | CAGR arm | CAGR V7ns | gross | mean cash share | net h 1% | net h 2% | net h 5% | interest USD | MaxDD | MaxDD with mark | worst day % | worst day with mark % | MaxDD V7ns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S2 | 85 | 44.34 | 42.86 | +1.48 | 0.379 | +1.29 | +1.10 | +0.53 | 10.26 | -25.66 | -25.66 | -13.23 | -13.23 | -25.73 |
| S2 | 250 | 44.46 | 42.99 | +1.48 | 0.380 | +1.29 | +1.10 | +0.53 | 30.22 | -25.66 | -25.66 | -13.23 | -13.23 | -25.73 |
| S2 | 1000 | 44.63 | 43.15 | +1.49 | 0.379 | +1.30 | +1.11 | +0.54 | 121.54 | -25.66 | -25.66 | -13.29 | -13.29 | -25.73 |
| S3 | 85 | -2.48 | -3.43 | +0.95 | 0.539 | +0.68 | +0.41 | -0.40 | 0.87 | -29.76 | -29.76 | -13.80 | -13.80 | -29.97 |
| S3 | 250 | -3.03 | -3.97 | +0.94 | 0.539 | +0.67 | +0.40 | -0.41 | 2.57 | -30.16 | -30.16 | -13.80 | -13.80 | -30.36 |
| S3 | 1000 | -3.90 | -4.82 | +0.92 | 0.540 | +0.65 | +0.38 | -0.43 | 10.25 | -30.63 | -30.63 | -13.80 | -13.80 | -30.82 |

**Arm (a) under the two readings of the 2023-03-11 mark (fix round 1, D-D4-R1).** PREREG D4.3: "... minus hazard {1, 2, 5}% a year x LGD 50% x the mean cash share, plus a -12% one-day mark on cash on 2023-03-11. ... Output: net Delta CAGR". The registered run (D-D4-8) read the mark as a valuation that recovers the next day: it then cannot move net Delta CAGR, the output and decision metric (the table above). Read as a realized loss, 12% of the cash held at the end of 2023-03-11 UTC is lost and stays lost (applied at the day's last engine bar, the 5-minute bar labelled 2023-03-12 00:00:00+00:00 by its end; that day's value equals the registered marked value, relative difference 1.1e-16, and every earlier day is unchanged, 0). The PREREG attaches no hazard to this mark (unlike arm (b)'s peg mark), so it is applied with certainty. Fresh engine runs (registered as D4.3-a-fix1), S2 2022-01-01..2025-12-08:

| size | reading | CAGR arm | CAGR V7ns | gross | mean cash share | net h 1% | net h 2% | net h 5% | cash share on 2023-03-11 | mark USD | mark % of account | marked day return % | MaxDD | worst day % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 85 | temporary (registered) | 44.34 | 42.86 | +1.48 | 0.379 | +1.29 | **+1.10** | +0.53 | 0.519 | 6.93 (recovered next day) | 6.23 | -5.37 | -25.66 | -13.23 |
| 85 | realized (adopted) | 42.25 | 42.86 | -0.61 | 0.379 | -0.80 | **-0.99** | -1.56 | 0.519 | 6.93 (lost) | 6.23 | -5.37 | -25.66 | -13.23 |
| 250 | temporary (registered) | 44.46 | 42.99 | +1.48 | 0.380 | +1.29 | **+1.10** | +0.53 | 0.519 | 20.41 (recovered next day) | 6.23 | -5.37 | -25.66 | -13.23 |
| 250 | realized (adopted) | 42.28 | 42.99 | -0.70 | 0.379 | -0.89 | **-1.08** | -1.65 | 0.519 | 20.41 (lost) | 6.23 | -5.37 | -25.66 | -13.23 |
| 1000 | temporary (registered) | 44.63 | 43.15 | +1.49 | 0.379 | +1.30 | **+1.11** | +0.54 | 0.497 | 78.61 (recovered next day) | 5.96 | -5.06 | -25.66 | -13.29 |
| 1000 | realized (adopted) | 42.44 | 43.15 | -0.71 | 0.379 | -0.90 | **-1.09** | -1.65 | 0.497 | 78.61 (lost) | 5.96 | -5.06 | -25.66 | -13.29 |

| decision (h 2%, bar +0.5; S3 kill-only, no mark day in S3) | 85 USD | 250 USD | S3 85 / 250 | status | venue-table row |
|---|---|---|---|---|---|
| temporary mark (registered D-D4-8) | +1.10 | +1.10 | +0.41 / +0.40 | passed | conditional on the 2023-03-11 mark being temporary |
| realized mark (adopted, D-D4-R1) | -0.99 | -1.08 | +0.41 / +0.40 | failed | none |

**Why arm (a) and arm (b) read "one-day mark" differently in the registered run.** D-D4-8 and D-D4-9 were written separately before the run. Arm (b)'s mark comes with a hazard ("a one-day mark of {0, -5, -20}% on the UBTC leg at hazard {1, 2}% a year") and sits in the decision cell ("at a -5% peg mark"), so D-D4-9 read it as an expected realized loss (an unwind at the mark when the peg breaks). Arm (a)'s mark has a fixed date and no hazard, and D-D4-8 read it as a replay of the 2023 USDC price path, which recovered within days; that reading was not checked against D-D4-9 or against the entry's output before the run. The same phrase in one entry should have one meaning, and only the realized meaning lets the term do what the text says it does (enter net Delta CAGR). The fix round therefore reads both arms' marks as realized losses (arm (a) with certainty on its date, arm (b) at its hazard), records the change as a deviation (2.14) and prints both readings. This is a reading decision, not a new estimate: the binding reading is for the coordinator / architect to confirm.

**Arm (a) sensitivity: venue fee and transfer (fix round 1, D-D4-R2; reported, decides nothing; registered as D4.3-a-sens-fix1).** The registered arm earns OKX lending while the core keeps CEX.IO's 0% fee (cex0) and nothing is paid to move the account to OKX, as the PREREG text states. Here: the core at a 0.10% spot fee (the engine's cex10, the single-venue design at OKX; the source note lists OKX spot at 0.08/0.10%, unverified) and a one-time move of the whole account to OKX on the window's first day at B6.5's costs (the run starts with capital x (1 - c) - F and that loss is charged once). Gross and net Delta CAGR (hazard 2%) against V7ns at cex0 without yield, S2, points a year:

| size | core fee | transfer F + c | gross (temporary) | net h 2% (temporary) | gross (realized) | net h 2% (realized) | mean cash share | MaxDD |
|---|---|---|---|---|---|---|---|---|
| 85 | 0% | none | +1.48 | +1.10 | -0.61 | -0.99 | 0.379 | -25.66 |
| 85 | 0% | 1.0 USD + 0.00% | +1.04 | +0.66 | -1.04 | -1.42 | 0.379 | -25.66 |
| 85 | 0% | 3.6 USD + 0.10% | -0.14 | -0.52 | -2.21 | -2.59 | 0.379 | -25.66 |
| 85 | 0% | 7.0 USD + 0.25% | -1.74 | -2.12 | -3.78 | -4.16 | 0.379 | -25.66 |
| 85 | 0.10% | none | -1.10 | -1.49 | -3.05 | -3.44 | 0.386 | -27.12 |
| 85 | 0.10% | 1.0 USD + 0.00% | -1.53 | -1.91 | -3.47 | -3.86 | 0.386 | -27.12 |
| 85 | 0.10% | 3.6 USD + 0.10% | -2.69 | -3.08 | -4.62 | -5.00 | 0.386 | -27.12 |
| 85 | 0.10% | 7.0 USD + 0.25% | -4.26 | -4.65 | -6.17 | -6.56 | 0.386 | -27.12 |
| 250 | 0% | none | +1.48 | +1.10 | -0.70 | -1.08 | 0.380 | -25.66 |
| 250 | 0% | 1.0 USD + 0.00% | +1.33 | +0.95 | -0.85 | -1.23 | 0.380 | -25.66 |
| 250 | 0% | 3.6 USD + 0.10% | +0.91 | +0.53 | -1.26 | -1.64 | 0.380 | -25.66 |
| 250 | 0% | 7.0 USD + 0.25% | +0.28 | -0.10 | -1.88 | -2.26 | 0.380 | -25.66 |
| 250 | 0.10% | none | -1.23 | -1.61 | -3.44 | -3.82 | 0.386 | -27.17 |
| 250 | 0.10% | 1.0 USD + 0.00% | -1.37 | -1.76 | -3.58 | -3.97 | 0.386 | -27.17 |
| 250 | 0.10% | 3.6 USD + 0.10% | -1.78 | -2.16 | -3.96 | -4.34 | 0.386 | -27.17 |
| 250 | 0.10% | 7.0 USD + 0.25% | -2.25 | -2.63 | -4.50 | -4.89 | 0.386 | -27.17 |
| 1000 | 0% | none | +1.49 | +1.11 | -0.71 | -1.09 | 0.379 | -25.66 |
| 1000 | 0% | 1.0 USD + 0.00% | +1.45 | +1.07 | -0.74 | -1.12 | 0.379 | -25.66 |
| 1000 | 0% | 3.6 USD + 0.10% | +1.32 | +0.94 | -0.87 | -1.25 | 0.379 | -25.66 |
| 1000 | 0% | 7.0 USD + 0.25% | +1.14 | +0.76 | -1.05 | -1.43 | 0.379 | -25.66 |
| 1000 | 0.10% | none | -1.24 | -1.63 | -3.39 | -3.78 | 0.386 | -27.23 |
| 1000 | 0.10% | 1.0 USD + 0.00% | -1.28 | -1.66 | -3.43 | -3.81 | 0.386 | -27.23 |
| 1000 | 0.10% | 3.6 USD + 0.10% | -1.41 | -1.79 | -3.56 | -3.94 | 0.386 | -27.23 |
| 1000 | 0.10% | 7.0 USD + 0.25% | -1.58 | -1.97 | -3.73 | -4.12 | 0.386 | -27.23 |

**Arm (b), Hyperliquid carry: every transfer cell at the decision hazard and peg (h 2%, peg -5% at peg hazard 2%)** (gross = CAGR with carry - CAGR of V7ns; shares = mean share of the account; costs and funding in USD a year)

| window | size | F USD | conv. | CAGR arm | CAGR V7ns | gross | net (decision h/peg) | HL share | UBTC share | transit share | moves/yr | cash calls/yr | transfer USD/yr | conversion USD/yr | HL fees USD/yr | funding USD/yr | funding pts | costs pts | MaxDD arm / V7ns |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WHL | 85 | 1.0 | 0.00% | 34.99 | 46.32 | -11.33 | -11.55 | 0.209 | 0.103 | 0.0136 | 10.5 | 5.8 | 10.47 | -0.00 | 0.51 | 1.17 | +0.68 | -8.74 | -31.27 / -25.73 |
| WHL | 85 | 1.0 | 0.10% | 34.25 | 46.32 | -12.07 | -12.28 | 0.209 | 0.102 | 0.0136 | 10.5 | 5.8 | 10.47 | 0.73 | 0.51 | 1.16 | +0.68 | -9.29 | -31.42 / -25.73 |
| WHL | 85 | 1.0 | 0.25% | 33.16 | 46.32 | -13.16 | -13.38 | 0.208 | 0.102 | 0.0135 | 10.5 | 5.8 | 10.47 | 1.80 | 0.50 | 1.14 | +0.68 | -10.10 | -31.64 / -25.73 |
| WHL | 85 | 3.6 | 0.00% | -2.99 | 46.32 | -49.30 | -49.52 | 0.204 | 0.100 | 0.0131 | 10.1 | 5.4 | 36.31 | -0.00 | 0.31 | 0.68 | +0.66 | -41.12 | -38.54 / -25.73 |
| WHL | 85 | **3.6** | **0.10%** | -2.04 | 46.32 | -48.36 | **-48.58** | 0.205 | 0.101 | 0.0131 | 9.7 | 5.0 | 34.91 | 0.46 | 0.31 | 0.68 | +0.66 | -40.11 | -38.73 / -25.73 |
| WHL | 85 | 3.6 | 0.25% | -3.31 | 46.32 | -49.63 | -49.84 | 0.205 | 0.101 | 0.0131 | 9.7 | 5.0 | 34.91 | 1.14 | 0.31 | 0.67 | +0.66 | -41.36 | -39.00 / -25.73 |
| WHL | 85 | 7.0 | 0.00% | -37.28 | 46.32 | -83.60 | -83.76 | 0.156 | 0.077 | 0.0098 | 6.2 | 3.1 | 43.44 | -0.00 | 0.13 | 0.26 | +0.43 | -78.83 | -70.43 / -25.73 |
| WHL | 85 | 7.0 | 0.10% | -37.08 | 46.32 | -83.40 | -83.57 | 0.156 | 0.077 | 0.0098 | 6.2 | 3.1 | 43.44 | 0.22 | 0.13 | 0.26 | +0.43 | -79.26 | -70.19 / -25.73 |
| WHL | 85 | 7.0 | 0.25% | -37.95 | 46.32 | -84.27 | -84.44 | 0.159 | 0.078 | 0.0098 | 6.2 | 3.1 | 43.44 | 0.54 | 0.13 | 0.26 | +0.44 | -80.62 | -71.24 / -25.73 |
| WHL | 250 | 1.0 | 0.00% | 42.14 | 46.48 | -4.34 | -4.56 | 0.210 | 0.104 | 0.0136 | 11.6 | 7.0 | 11.64 | -0.00 | 1.65 | 3.81 | +0.70 | -3.37 | -29.20 / -25.73 |
| WHL | 250 | 1.0 | 0.10% | 41.41 | 46.48 | -5.07 | -5.29 | 0.210 | 0.104 | 0.0136 | 11.6 | 7.0 | 11.64 | 2.34 | 1.63 | 3.78 | +0.70 | -3.89 | -29.35 / -25.73 |
| WHL | 250 | 1.0 | 0.25% | 40.32 | 46.48 | -6.15 | -6.37 | 0.210 | 0.104 | 0.0136 | 11.6 | 7.0 | 11.64 | 5.78 | 1.61 | 3.73 | +0.70 | -4.66 | -29.58 / -25.73 |
| WHL | 250 | 3.6 | 0.00% | 30.04 | 46.48 | -16.44 | -16.66 | 0.213 | 0.105 | 0.0135 | 10.9 | 6.2 | 39.10 | -0.00 | 1.40 | 3.23 | +0.71 | -11.72 | -31.84 / -25.73 |
| WHL | 250 | **3.6** | **0.10%** | 29.28 | 46.48 | -17.20 | **-17.42** | 0.213 | 0.105 | 0.0135 | 10.9 | 6.2 | 39.10 | 2.00 | 1.39 | 3.20 | +0.71 | -12.29 | -31.99 / -25.73 |
| WHL | 250 | 3.6 | 0.25% | 28.19 | 46.48 | -18.29 | -18.51 | 0.212 | 0.104 | 0.0135 | 10.9 | 6.2 | 39.10 | 4.95 | 1.37 | 3.15 | +0.70 | -13.13 | -32.22 / -25.73 |
| WHL | 250 | 7.0 | 0.00% | 14.41 | 46.48 | -32.06 | -32.28 | 0.211 | 0.104 | 0.0133 | 10.5 | 5.8 | 73.31 | -0.00 | 1.14 | 2.58 | +0.70 | -24.44 | -34.83 / -25.73 |
| WHL | 250 | 7.0 | 0.10% | 13.65 | 46.48 | -32.83 | -33.05 | 0.211 | 0.104 | 0.0133 | 10.5 | 5.8 | 73.31 | 1.65 | 1.13 | 2.56 | +0.70 | -25.10 | -35.00 / -25.73 |
| WHL | 250 | 7.0 | 0.25% | 12.50 | 46.48 | -33.97 | -34.19 | 0.211 | 0.104 | 0.0133 | 10.5 | 5.8 | 73.31 | 4.07 | 1.12 | 2.52 | +0.70 | -26.10 | -35.24 / -25.73 |
| S3 | 85 | 1.0 | 0.00% | -12.91 | -3.43 | -9.48 | -10.00 | 0.499 | 0.235 | 0.0167 | 12.0 | 6.0 | 12.03 | -0.00 | 0.35 | 0.89 | +1.09 | -14.94 | -24.28 / -29.97 |
| S3 | 85 | 1.0 | 0.10% | -13.63 | -3.43 | -10.20 | -10.70 | 0.483 | 0.228 | 0.0180 | 12.0 | 6.0 | 12.03 | 0.55 | 0.37 | 0.84 | +1.04 | -15.70 | -24.33 / -29.97 |
| S3 | 85 | 1.0 | 0.25% | -14.58 | -3.43 | -11.15 | -11.66 | 0.483 | 0.228 | 0.0180 | 12.0 | 6.0 | 12.03 | 1.37 | 0.37 | 0.84 | +1.04 | -16.79 | -24.42 / -29.97 |
| S3 | 85 | 3.6 | 0.00% | -45.37 | -3.43 | -41.94 | -42.42 | 0.453 | 0.213 | 0.0180 | 11.0 | 6.0 | 39.71 | -0.00 | 0.32 | 0.56 | +0.93 | -59.31 | -48.23 / -29.97 |
| S3 | 85 | **3.6** | **0.10%** | -45.95 | -3.43 | -42.52 | **-42.99** | 0.452 | 0.213 | 0.0180 | 11.0 | 6.0 | 39.71 | 0.49 | 0.32 | 0.56 | +0.93 | -60.29 | -48.77 / -29.97 |
| S3 | 85 | 3.6 | 0.25% | -46.80 | -3.43 | -43.37 | -43.84 | 0.452 | 0.213 | 0.0180 | 11.0 | 6.0 | 39.71 | 1.22 | 0.32 | 0.55 | +0.93 | -61.77 | -49.58 / -29.97 |
| S3 | 85 | 7.0 | 0.00% | -82.91 | -3.43 | -79.48 | -79.84 | 0.347 | 0.164 | 0.0250 | 10.0 | 5.0 | 70.19 | -0.00 | 0.31 | 0.31 | +0.76 | -154.63 | -84.47 / -29.97 |
| S3 | 85 | 7.0 | 0.10% | -83.47 | -3.43 | -80.04 | -80.40 | 0.347 | 0.164 | 0.0250 | 10.0 | 5.0 | 70.19 | 0.49 | 0.31 | 0.30 | +0.76 | -157.13 | -84.98 / -29.97 |
| S3 | 85 | 7.0 | 0.25% | -85.32 | -3.43 | -81.89 | -82.25 | 0.347 | 0.164 | 0.0250 | 10.0 | 5.0 | 70.19 | 1.22 | 0.31 | 0.30 | +0.76 | -160.96 | -85.64 / -29.97 |
| S3 | 250 | 1.0 | 0.00% | -7.56 | -3.97 | -3.59 | -4.10 | 0.485 | 0.233 | 0.0173 | 15.0 | 9.0 | 15.04 | -0.00 | 1.07 | 2.75 | +1.08 | -6.35 | -27.08 / -30.36 |
| S3 | 250 | 1.0 | 0.10% | -8.17 | -3.97 | -4.20 | -4.71 | 0.485 | 0.233 | 0.0173 | 15.0 | 9.0 | 15.04 | 1.60 | 1.07 | 2.74 | +1.08 | -7.01 | -27.14 / -30.36 |
| S3 | 250 | 1.0 | 0.25% | -9.08 | -3.97 | -5.11 | -5.62 | 0.485 | 0.233 | 0.0173 | 15.0 | 9.0 | 15.04 | 3.99 | 1.06 | 2.72 | +1.08 | -8.00 | -27.23 / -30.36 |
| S3 | 250 | 3.6 | 0.00% | -16.00 | -3.97 | -12.03 | -12.55 | 0.498 | 0.235 | 0.0167 | 12.0 | 6.0 | 43.32 | -0.00 | 1.00 | 2.55 | +1.09 | -18.47 | -24.77 / -30.36 |
| S3 | 250 | **3.6** | **0.10%** | -16.59 | -3.97 | -12.62 | **-13.14** | 0.497 | 0.235 | 0.0167 | 12.0 | 6.0 | 43.32 | 1.49 | 1.00 | 2.54 | +1.09 | -19.16 | -24.83 / -30.36 |
| S3 | 250 | 3.6 | 0.25% | -17.47 | -3.97 | -13.50 | -14.02 | 0.497 | 0.235 | 0.0167 | 12.0 | 6.0 | 43.32 | 3.71 | 0.99 | 2.52 | +1.09 | -20.19 | -24.92 / -30.36 |
| S3 | 250 | 7.0 | 0.00% | -31.96 | -3.97 | -27.99 | -28.51 | 0.492 | 0.232 | 0.0167 | 12.0 | 6.0 | 84.23 | -0.00 | 0.94 | 2.22 | +1.07 | -38.83 | -35.49 / -30.36 |
| S3 | 250 | 7.0 | 0.10% | -32.52 | -3.97 | -28.56 | -29.07 | 0.492 | 0.232 | 0.0167 | 12.0 | 6.0 | 84.23 | 1.42 | 0.94 | 2.20 | +1.07 | -39.62 | -36.02 / -30.36 |
| S3 | 250 | 7.0 | 0.25% | -33.36 | -3.97 | -29.39 | -29.91 | 0.491 | 0.232 | 0.0167 | 12.0 | 6.0 | 84.23 | 3.53 | 0.93 | 2.19 | +1.07 | -40.82 | -36.81 / -30.36 |

Fix round 1 (D-D4-R3): arm (b) was rerun with b_D4's unchanged engine and analysis (registered as D4.3-b-fix1, 36 engine runs); every number in the two arm (b) tables is reproduced (maximum absolute difference 0); its verdict is unchanged (failed).

**Arm (b): hazard and peg grid in the decision transfer cell (3.6 USD, 0.10%)**, net Delta CAGR in points a year

| window | size | h 1% / peg 1% x 0% | h 1% / peg 1% x -5% | h 1% / peg 1% x -20% | h 1% / peg 2% x 0% | h 1% / peg 2% x -5% | h 1% / peg 2% x -20% | h 2% / peg 1% x 0% | h 2% / peg 1% x -5% | h 2% / peg 1% x -20% | h 2% / peg 2% x 0% | h 2% / peg 2% x -5% | h 2% / peg 2% x -20% | h 5% / peg 1% x 0% | h 5% / peg 1% x -5% | h 5% / peg 1% x -20% | h 5% / peg 2% x 0% | h 5% / peg 2% x -5% | h 5% / peg 2% x -20% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| WHL | 85 | -48.47 | -48.47 | -48.49 | -48.47 | -48.48 | -48.51 | -48.57 | -48.57 | -48.59 | -48.57 | -48.58 | -48.61 | -48.88 | -48.88 | -48.90 | -48.88 | -48.89 | -48.92 |
| WHL | 250 | -17.30 | -17.31 | -17.33 | -17.30 | -17.31 | -17.35 | -17.41 | -17.42 | -17.43 | -17.41 | -17.42 | -17.45 | -17.73 | -17.73 | -17.75 | -17.73 | -17.74 | -17.77 |
| S3 | 85 | -42.74 | -42.75 | -42.78 | -42.74 | -42.76 | -42.83 | -42.97 | -42.98 | -43.01 | -42.97 | -42.99 | -43.05 | -43.65 | -43.66 | -43.69 | -43.65 | -43.67 | -43.73 |
| S3 | 250 | -12.87 | -12.88 | -12.92 | -12.87 | -12.89 | -12.96 | -13.12 | -13.13 | -13.16 | -13.12 | -13.14 | -13.21 | -13.86 | -13.88 | -13.91 | -13.86 | -13.89 | -13.96 |

## D4.4 forward_data_plan-H7: Binance funding as the proxy for the fine-lot venues (deterministic)

Annualized carry in points a year (positive = longs pay shorts, which a short receives). Difference = venue - Binance.

| venue / window | days | first | last | mean venue | mean Binance | mean diff | SD diff | 95th pct abs diff (daily) | 2.5 / 97.5 pct diff | 8h buckets | mean diff 8h | 95th pct abs diff 8h | corr daily | Spearman daily | corr 8h |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HL|WHL | 942 | 2023-05-12 | 2025-12-08 | +16.67 | +8.51 | +8.17 | 15.89 | 37.70 | -18.64 / +45.95 | 2826 | +8.19 | 41.73 | 0.721 | 0.610 | 0.646 |
| HL|HL3 | 357 | 2025-12-09 | 2026-11-30 | +5.70 | +3.54 | +2.16 | 5.13 | 11.06 | -10.25 / +11.63 | 1070 | +2.16 | 13.83 | 0.518 | 0.514 | 0.419 |
| KR|KR3 | 355 | 2025-12-11 | 2026-11-30 | +3.69 | +3.54 | +0.15 | 4.92 | 10.04 | -8.78 / +11.07 | 1064 | +0.14 | 12.37 | 0.593 | 0.600 | 0.541 |

Short-leg funding P&L (reference design, D-D4-3, fresh runs per window), points a year of equity; the short's gain = the Binance run's arithmetic short-leg P&L:

| venue / window / size | funding Binance run | funding venue run | difference | short gain (Binance run) | difference / gain (bar 0.10) |
|---|---|---|---|---|---|
| HL|WHL|85 | +0.469 | +0.430 | -0.039 | -3.13 | n/a |
| HL|WHL|250 | +0.470 | +0.433 | -0.037 | -3.15 | n/a |
| HL|WHL|1000 | +0.471 | +0.433 | -0.038 | -3.15 | n/a |
| HL|HL3|85 | +0.482 | +0.820 | +0.338 | +17.93 | +0.019 |
| HL|HL3|250 | +0.486 | +0.829 | +0.343 | +18.14 | +0.019 |
| HL|HL3|1000 | +0.489 | +0.832 | +0.344 | +18.21 | +0.019 |
| KR|KR3|85 | +0.486 | +0.360 | -0.125 | +17.73 | -0.007 |
| KR|KR3|250 | +0.487 | +0.360 | -0.127 | +17.93 | -0.007 |
| KR|KR3|1000 | +0.488 | +0.362 | -0.127 | +17.93 | -0.007 |

| decision | mean ok | P&L ok | gain positive | met |
|---|---|---|---|---|
| HL|WHL | False | False | False | False |
| HL|HL3 | False | True | True | False |
| KR|KR3 | True | True | True | True |

Verdict: Hyperliquid: Hyperliquid funding is used where it exists (from 2023-05-12) and the gap is reported; Hyperliquid S3: rule not met in S3 (same direction as WHL): mean difference +2.16 points a year against +8.17 on WHL (label corrected in fix round 1; the registered text said 'contradicted in S3 (kill-only)'); Kraken: not contradicted in S3 (S3-only evidence cannot support the proxy, 2.3).

## D4.5 goal_feasibility-H5: the short leg's risk value (deterministic Monte Carlo)

Central scenario (BTC forward median 15%/yr by drift shift, 50% timing haircut), stationary bootstrap L = 60, 10,000 paths, 1,096 days, seed 7, 85 USD, no deposits, cliff drag, 1 USD per short opening or closing. Each row's source = that window's own days (fresh 85 USD runs). Improvements: P(cliff) lower = positive; worst-10% MaxDD shallower = positive.

| source | days | BTC src CAGR | drift shift bp/day | timing pts/yr V7ns / HL / KR | P(cliff) BTC / V7ns / HL / KR | worst-10% MaxDD V7ns / HL / KR | improvement HL cliff / MaxDD | improvement KR cliff / MaxDD | TWR worst-10% improvement HL / KR | median end USD V7ns / HL / KR | episodes/yr HL / KR |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stress0 | 729 | -27.2 | -12.51 | +17.6 / +36.6 / +35.9 | 67.1 / 52.3 / 52.3 / 52.6 | -80.0 / -83.8 / -84.0 | +0.1 / -3.8 | -0.2 / -4.0 | +2.4 / +2.3 | 138 / 136 / 134 | 3.0 / 3.0 |
| stress10 | 729 | -27.2 | -12.51 | +17.6 / +35.6 / +34.9 | 67.1 / 52.3 / 52.8 / 53.2 | -80.0 / -84.1 / -84.4 | -0.5 / -4.1 | -0.9 / -4.4 | +2.2 / +2.1 | 138 / 133 / 132 | 3.0 / 3.0 |
| S1 | 730 | 153.8 | +21.70 | +20.4 / +19.8 / +19.4 | 65.6 / 54.0 / 59.8 / 60.1 | -82.1 / -86.6 / -86.7 | -5.8 / -4.5 | -6.0 / -4.7 | -0.2 / -0.3 | 160 / 130 / 129 | 2.0 / 2.0 |
| S2 | 1437 | 17.7 | +0.63 | +23.9 / +31.1 / +30.3 | 44.0 / 8.9 / 17.1 / 17.6 | -50.0 / -56.3 / -56.8 | -8.1 / -6.3 | -8.7 / -6.8 | +1.1 / +0.7 | 163 / 138 / 137 | 2.9 / 2.9 |
| S3 | 364 | -49.0 | -22.26 | +28.7 / +42.7 / +40.3 | 49.4 / 5.1 / 2.5 / 2.9 | -45.3 / -34.7 / -35.7 | +2.6 / +10.6 | +2.2 / +9.6 | +18.9 / +18.8 | 154 / 136 / 132 | 4.5 / 4.5 |
| S12 | 2168 | 53.3 | +7.87 | +25.1 / +31.7 / +31.1 | 55.5 / 30.2 / 38.8 / 39.3 | -67.0 / -71.6 / -71.9 | -8.6 / -4.6 | -9.0 / -4.9 | +1.4 / +1.2 | 161 / 136 / 135 | 2.6 / 2.6 |
| IS | 2898 | 27.1 | +2.74 | +23.4 / +33.5 / +32.9 | 59.0 / 38.8 / 43.8 / 44.1 | -73.7 / -76.6 / -76.8 | -4.9 / -2.9 | -5.3 / -3.1 | +2.8 / +2.6 | 156 / 136 / 135 | 2.7 / 2.7 |

Reading the stress and S3 rows (fix round 1, D-D4-R5): the S1 and S2 improvements are negative for both variants (the short adds cliff risk and deepens the worst-10% drawdown), so neither variant passes S1 and S2, and the 2018-19 stress and S3 kill rules (which apply to a variant that passed) are moot. The stress improvements are mostly negative too (the same sign as S1 and S2) and the S3 improvements are positive (the opposite sign); the registered labels 'reversed under a 2018-19 stress: True' and 'S3 of the same sign: True' compared with 0 and are corrected in the verdict lines. With the TWR drawdown (the column 'TWR worst-10% improvement') the verdict is the same: S1 negative, S2 below the 2-point bar.

## Deviations and choices (2.14)

Choices fixed in b_D4.py before the registered run (the PREREG text leaves them open), verbatim:

- D-D4-1 ENGINE. The B6 engine (b6_short: the frozen engine, lib_engine.SHORT_PATTERNS, then b6_short.ENG_B6_PATTERNS, all imported, not  copied: CEX.IO's price-dependent core minimum hook (ii), the short leg with venue lot rules, collateral reserve, basis) plus two D4 hooks,  each a counted pattern (exactly one match), neutral by default:  (1) an INSTRUMENT LEG for D4.1 and D4.2: a long position in an instrument with a per-bar mark price IP (ETF NAV, or the Black-Scholes value    of the put held), opened (1), rolled (2: settle the old unit at ISL, buy the new at IBY) or closed (3) at pre-computed event bars (V7's    short signal SH is an input, not path-dependent, so the event bars are fixed in advance; the units are sized in the engine at the open:    0.5 x the account value / IUB (IUB = NAV for the ETF, the BTC price for puts, i.e. the put notional equals V7's short), rounded down to    the lot (0.01 BTC for lots, none for the ETF), capped at the CEX.IO cash available); bought with CEX.IO cash, marked at IP in the account    value and in the core's target base, never resized within an episode (as V7's short is sized once at entry); per-unit fees IFB / IFS.    Order within a bar: an event on a decision bar is processed after the core's decision of that bar (V7 sells core BTC and then buys    the puts; the core's decision sees the old unit at its sale value), an event on any other bar (the ETF's 16:00 New York bars, a put    expiring after a data gap) before it; the check mode IA[3] = 1 processes it before the core's decision with no cash cap, the order    of V7's own perp short.  (2) an IDLE-CASH CARRY for D4.3 (b) (below).  Checks (registered run, `check`): with both hooks off the D4 engine equals b6_short.run_b6 (V7ns and the reference; max relative difference of  the daily value < 1e-9); the instrument leg with IP = 2 x S_open - S (a linear short as a long instrument), zero fees, equals the reference  perp short with zero perp cost, zero funding and no basis (< 1e-9: this pins the leg's cash, reserve, target-base and valuation arithmetic);  the carry with no month-start flag equals V7ns exactly; with every carry cost, funding and minimum at 0 the Hyperliquid balance plus cash in  transit equals the net amount moved on every day (residual < 1e-6 USD).
- D-D4-2 WINDOWS (B6 shared, D-B6-2). Every series is a fresh engine run from its window's first day at the stated capital, cut at the window's  end: stress 2018-01-01..2019-12-31 (the reference perp under funding stress (i) zero and (ii) the short pays 10%/yr; the ETF, the puts and  V7ns carry no perp funding and run once), S1 2020-01-01..2021-12-31, S2 2022-01-01..2025-12-08, S3 2025-12-09..2026-12-08 (kill-only,  reported). Reported spans beside them (decide nothing): IS 2018-01-01..2025-12-08 (the span D4.1 names; reference under stress (i)), S12  2020-01-01..2025-12-08; for the DVOL arm S1d 2021-03-24..2021-12-31 and S12d 2021-03-24..2025-12-08 (DVOL starts 2021-03-24); for D4.3 (b)  WHL 2023-05-12..2025-12-08 (Hyperliquid funding, no proxy before); for D4.4 HL3 2025-12-09..2026-11-30 and KR3 2025-12-10..2026-11-30 (the  local Binance funding cache ends 2026-11-30, D-B6-11).
- D-D4-3 "S1's GAIN" AND A NON-POSITIVE GAIN. "S1's gain" = CAGR(reference) - CAGR(V7ns) on 2020-2021 (B6 shared), the reference being B6's  S1-venue reference (D-B6-6): V7ns core at CEX.IO cex0 + V7's 50% short at Hyperliquid (perp 0.045% + 1 bp, step 0.00001 BTC, 10 USD floor,  Hyperliquid funding with Binance before 2023-05-12, basis, collateral reserved); "gain" of an arm = CAGR(arm) - CAGR(V7ns), same window and  size (B6.4's convention). B6's registered results (out/B6) show this S1 gain negative at every size; that was known before D4 ran, and the  convention B6's fix round kept (D-B6-15) is used: the share kept = gain_arm / gain_ref only when gain_ref > 0, otherwise "not decidable on S1  (no gain to keep)"; a decision rule stated as a share (D4.2) is then not met and nothing is listed (status `ran`). Printed beside it, deciding  nothing: (b) the ratio of two losses; (c) B6.2's convention, gain_arm >= gain_ref - (1 - bar) |gain_ref|; (d) the S2 share; (e) the S12 share.
- D-D4-4 MINIMUM ORDERS (2.6). Core: lib_engine.min_rule_X(capital) (85, 250 USD: max(10 USD, 0.00026 BTC x price); 1,000 USD: the fixed 10).
- D-D4-5 D4.1 ETF. NYSE trading days 2017-12-01..2026-12-10: weekdays minus the full-day holidays by rule (b8_addons.nyse_closures_by_rule,  copied: New Year (observed; not when it falls on a Saturday), MLK, Presidents', Good Friday, Memorial, Juneteenth from 2022, Independence,  Labor, Thanksgiving, Christmas, observed rules); the unscheduled closures 2018-12-05 and 2025-01-09 are not holidays by rule and stay trading  days; early 13:00 closes are not modelled. Close time 16:00 America/New_York (zoneinfo, DST-aware) in UTC; the index level S_k = the engine's  5-minute close C of the bar labelled at that time (its last minute; the last bar at or before it if missing). NAV_0 = 100 at the first close,  NAV_k = NAV_{k-1} x (1 - (S_k / S_{k-1} - 1) + (rf_{k-1} + c - 1.02%) x days_k / 365), days_k = calendar days between the two closes,  rf = frozen rf_daily (annual, decimal) on the previous close's UTC date (carried forward after 2025-12-19), c in {-5, 0, +5, +10}%/yr.  V7's decision (00:05 UTC) is acted on at the first close after it: the position wanted at a close is V7's SH at the latest decision bar  before it; open / close only when that differs from the position held. Fractional shares (whether a broker offers them is not assumed);  2 bp per side (the engine's slippage; no commission); no transfer between CEX.IO and the broker is charged or delayed (PREREG charges none;  B6.5 gives that cost's scale). The core is V7ns (share 1, cex0); the engine's own short is off. Between closes the leg is marked at the last  NAV (stale over weekends and holidays). Tracking gap per episode = ETF return - (-1 x the index return over the episode).
- D-D4-6 D4.2 PUTS. Black-Scholes with r = 0 and forward = spot (the engine's 5-minute close), put on 1 BTC notional; ATM K = S, 10% OTM K =  0.9 S, 30 calendar days. Bought at V7's decision bar on which its short opens, notional = V7's short quantity (0.5 x account / S) rounded down  to 0.01 BTC lots (divisible variant: no rounding), held while V7 stays short, settled at intrinsic value at expiry (decision bar 30 days  later) and, if V7 is still short, replaced at once by a new 30-day put of the same quantity; sold at its Black-Scholes value at the decision  bar on which V7's short ends. IV: HAR arm sigma_HAR x sqrt(365) x (1 + VRP), VRP in {10, 25, 40}%, sigma_HAR = lib.sigma_hat (EWMA before  the 2017-12-31 switch date, har5_cal_bc after), the forecast for the bar's day made at the end of the previous day (lib_engine.bar_of_day);  DVOL arm IV = Deribit DVOL / 100 (no VRP: DVOL already prices it), the close of the last complete hour before the bar, from 2021-03-24.  Fees (Deribit's published option schedule, not re-verified this session): trade 0.03% of the underlying capped at 12.5% of the option price,  settlement 0.015% capped at 12.5% of the payoff; no bid-ask beyond the VRP cells. No transfer costs (as D4.1).
- D-D4-7 D4.2 SIZE AND DECISION CELL. At 85 and 250 USD a 0.01 BTC lot exceeds V7's short notional at every price since 2018, so the lot arms  buy nothing there; the rule's own note names about 500-1,000 USD, so the decision cell is 1,000 USD with 0.01 BTC lots, VRP 25%, S1, one  decision per put type (ATM, 10% OTM): kept >= 0.50 -> that type is listed as a forward item. Reported beside it: lots at 85 and 250 USD,  divisible at 85 and 1,000 USD, VRP 10% and 40%, the DVOL arm (descriptive: the PREREG sets no decision cell for it). A listed type is still  killed by a negative kept share under either 2018-19 stress or by a non-positive S3 kept share (2.3, B6 shared).
- D-D4-8 D4.3 (a) OKX LENDING. V7ns (cex0) with the OKX USDT lendingRate (daily mean of the hourly history, cache/b6_okx_lending.csv, B6) x 0.9  as its cash yield, paid on all cash at each day's decision with the previous day's rate (the frozen engine's rf path with haircut 0), against  V7ns without yield; 2022-01-01..2025-12-08 (S3 reported). Net Delta CAGR = gross Delta CAGR - hazard h x 0.5 x the mean cash share (cash /  account value over the window), h in {1, 2, 5}%. The -12% one-day mark on cash on 2023-03-11: that day's account value is lowered by 12%  of its cash (a valuation that recovers the next day: CAGR unchanged; MaxDD and worst day printed with it). Decision at h = 2%: net >= +0.5  point a year, judged at 85 and at 250 USD (2.6 money sizes; 1,000 USD reported); the row in the venue decision table states the sizes that  meet it; S3 kill-only: a non-positive S3 net at h = 2% kills.
- D-D4-9 D4.3 (b) HYPERLIQUID CARRY. The core is V7ns at CEX.IO; the account's value (and the core's target base) is CEX.IO cash + BTC + the  Hyperliquid balance + cash in transit. On the first decision bar of each calendar month (from the window's first full month) all CEX.IO cash  is moved to Hyperliquid ("the month-start idle cash"; V7ns has no other idle cash), paying the transfer fee F in {1, 3.6, 7} USD and the  conversion c in {0, 0.10, 0.25}% of the amount, arriving at the next decision bar (1-day delay; earns nothing, usable nowhere); a move whose  net amount would leave a leg under Hyperliquid's 10 USD minimum is not made. On arrival the Hyperliquid balance is re-split into UBTC spot  worth half and a 1x BTC perp short of the same quantity (collateral the other half), trading only the change (both legs skipped when the  change is under 10 USD), at spot 0.07% and perp 0.045% per side plus 1 bp slippage on each traded notional. The perp receives Hyperliquid  funding (daily sums, credited at the next day's decision as the engine does; from 2023-05-12, no proxy before). Cash call: when the core's  buy at a decision (after its 2% band, liquidity cap and minimum) exceeds the CEX.IO cash, the shortfall (plus F, grossed up for c and the  unwind fees) is unwound pro rata from both legs, moved with F and c, and lands at the next decision bar; the core buys what CEX.IO cash allows  now and the rest at the next decision if its target still asks for it (the missed core return is thereby charged). Range bids use CEX.IO cash  only. Cash released by a target cut stays at CEX.IO until the next month start. UBTC = the Bitstamp price (no basis). Post-hoc deductions in  points a year: venue hazard h x 0.5 x the mean share of the account at Hyperliquid, h in {1, 2, 5}%; UBTC peg risk as an expected loss  hp x |m| x the mean UBTC share, m in {0, -5, -20}%, hp in {1, 2}% (the "one-day mark" read as realized when the peg breaks: an unwind at the  mark). Benchmark V7ns (no carry), same window and size. Decision cell: h 2%, m -5% at hp 2% (hp 1% beside it), F 3.6 USD, c 0.10%: net >=  +0.5 point a year, judged at 85 and at 250 USD (row states the sizes that meet it); window WHL 2023-05-12..2025-12-08; S3 kill-only.
- D-D4-10 D4.4 FUNDING PROXY. Series: Binance BTCUSDT (lib.funding, to 2026-11-30), Hyperliquid (cache/b6_hl_funding.csv from lib.hl_funding;  8-hourly prints of the 8-hour rate until 2023-06-07, hourly prints of the hourly rate after: daily sums are on one scale), Kraken PF  (lib.kraken_funding, relativeFundingRate per hour, 2025-12-10 09:00 onward). Positive = longs pay shorts. Annualized carry = daily sum x 365  (8-hour bucket sum x 1,095), in points. 8-hour buckets end at 00, 08, 16 UTC (an hourly print at hh:00 belongs to the bucket ending at the  next boundary at or after hh:00). Metrics per venue and window: mean of (venue - Binance) daily, its SD, the 95th percentile of |difference|  (daily and 8-hourly), the 2.5 / 97.5 percentiles of the signed difference, Pearson and Spearman correlation of daily funding. P&L: the  reference design (D-D4-3) run with fund = Binance and fund = the venue's series (Binance before the venue's first day), same window, sizes  85 (decision), 250, 1,000 USD; funding P&L in points a year = sum(daily funding / previous day's value) / years; the short's gain = the  Binance run's arithmetic short-leg P&L in points a year (B6 split_pts total). Decision (per venue): |mean difference| <= 2 points a year and  |funding P&L(venue) - funding P&L(Binance)| <= 0.10 x the short's gain (> 0 needed) -> Binance stays the proxy for that venue; otherwise  venue funding is used where it exists and the gap is reported. Hyperliquid is decided on WHL (2023-05-12..2025-12-08), its S3 part (HL3) is  kill-only. Kraken's history lies entirely inside S3 (KR3): reported, kill-only; it can contradict the proxy (label "contradicted in S3") but  cannot support it (2.3). Register status: passed only if Hyperliquid meets the rule on WHL, is not contradicted on HL3 and Kraken is not  contradicted on KR3; failed otherwise (the verdict states which venue's own funding is then used).
- D-D4-11 D4.5 MONTE CARLO (port of goal_feasibility code/mc.py and mc2.py, scratch, read once). Series at 85 USD, fresh per window, hook (ii):  V7ns; V7short_HL (goal_feasibility build_series: step 0.00001 BTC, 10 USD floor, basis, reserve, perp 0.045% + 2 bp, Hyperliquid funding,  Binance before 2023-05-12); V7short_KRapp (step and minimum 0.0001 BTC, basis, reserve, 0.25% + 2 bp, Kraken funding from 2025-12-11,  Binance before); BTC = the engine's daily close. Central scenario (mc2 'H1 central'): BTC forward median CAGR 15% by a drift shift d applied  through each strategy's previous-day net exposure (long share - short share), timing haircut 50% (timing_k = mean r_k - mean e_k x mean  r_BTC, subtracted x 0.5 daily); stationary bootstrap of joint days, mean block L = 60, 10,000 paths, 1,096 days (3 years), seed 7, start  85 USD, no deposits; cliff drag 3.5 points a year while an account is under 52 USD (not for BTC); a fixed 1 USD on each resampled day on  which the source day opened or closed the short (2 x 1 USD per episode), subtracted from the account. P(cliff) = share of paths whose  account touches < 52 USD within the 3 years; worst-10% MaxDD = the 10th percentile of the 3-year peak-to-trough drawdown of the account  value (no deposits; the TWR MaxDD of goal_feasibility, without drag or costs, printed beside it). Sources: each window's own days (the  drift shift and the haircut computed on that source). Decision per short variant (B6 shared: the windows for any pass are S1 and S2):  P(cliff) lower by >= 3 points AND worst-10% MaxDD shallower by >= 2 points with the S1 source and with the S2 source; neither improvement  negative with either 2018-19 stress source (a reversal kills); both improvements > 0 with the S3 source (kill-only). The pooled S12  source and IS are printed beside it (decide nothing). Pass for a variant -> its risk value is stated in the owner's goal card.
- D-D4-12 DATA. Downloads none expected: Hyperliquid funding and OKX lending come from B6's caches (fetched through lib.hl_funding and B6's  logged client); Kraken (lib.kraken_funding) and DVOL hourly (lib.deribit_dvol, the call B9 made) are in the scratch r2data cache; lib.dl  logs any new request in out/downloads.jsonl.
- D-D4-13 BORDERLINE (coordinator decision on A5). D4 uses no 2.7 registry event and no crash-day definition, so there is no borderline set to  print (stated in RESULTS_D4.md).
- D-D4-14 TRIALS. One registered trial per entry and listed arm: D4.1, D4.2-HAR, D4.2-DVOL, D4.3-a, D4.3-b, D4.4, D4.5 (family deterministic),  each updated `ran` and then, where a decision rule exists and is decidable, `passed` or `failed`; one infrastructure key; one vault_open.  sr is empty (no t), n = the number of engine runs of the arm.
- D-D4-15 ABORTED ATTEMPT 1 (logged after it happened, 2.14). The first registered run (12:52-12:55 UTC) crashed in the D4.2 put-array  construction (the array Black-Scholes function was called with scalars; the synthetic development pipeline did not build put arrays).  100 of 420 engine runs had finished inside the worker processes; nothing was analysed, printed or inspected (the run log holds only  run counts). Its 7 arm keys and its infrastructure key were marked `archived` with this note (the D5 / D6 precedent), the scalar case  was fixed (bs_put1), the array builders were exercised on real inputs printing only event counts and NaN checks, and the batch was  run again under new keys (the code hash changed). Nothing else changed.

Departures from the PREREG text and their reasons (2.14):

- Aborted attempt 1 (D-D4-15): crashed in the put-array construction before any analysis; its 8 keys archived; the batch rerun once under new keys (counted in the register).
- "lib-built" short-leg series (D4.5) and every D4 engine run use the B6 engine (lib_engine.SHORT_PATTERNS plus b6_short's hooks), not lib_engine.run_short directly: run_short has no price-dependent core minimum, which 2.6 makes the default at 85 and 250 USD. With neutral hooks the two are identical (D-B6-1, and this batch's neutral check).
- D4.4's Kraken series exists only inside S3 (Kraken keeps about one year of history), so its comparison is kill-only and cannot support the proxy; Hyperliquid is decided on 2023-05-12..2025-12-08.
- D4.5 resamples each window's own days (B6 shared: the windows for any pass are S1 and S2) instead of goal_feasibility's 2014-2026 history; its note's H1x reading (excluding the HO year) is replaced by the PREREG's central scenario and the S3 kill-only rule.
- Sizes: the PREREG names none for D4.1, D4.2 and D4.3 (a); 2.6's 85 USD is primary, 250 and 1,000 USD are reported; D4.2 is decided at 1,000 USD because 0.01 BTC lots buy nothing below it (D-D4-7); D4.3 is judged at 85 and at 250 USD and the venue-table row states the sizes that meet it.

Choices and departures of fix round 1 (logged after the registered run, 2.14; verbatim from b_D4_fix1.py):

- D-D4-R1 D4.3 (a) THE 2023-03-11 MARK IS READ AS A REALIZED LOSS (verifier finding 1, serious). D-D4-8 read PREREG D4.3's "plus a -12% one-day mark on cash on 2023-03-11" as a valuation that recovers the next day. Under that reading the term cannot change net Delta CAGR, which is the entry's only output and its decision metric, although the PREREG lists the mark as a term of that computation ("... minus hazard ... plus a -12% one-day mark on cash ... Output: net Delta CAGR"), and the merged hypothesis (instruments_venues-H8) asks for a yield "net of an expected counterparty loss and a depeg stress". Arm (b) of the same entry reads the same phrase ("a one-day mark ... on the UBTC leg") as a realized loss (D-D4-9), and there the PREREG puts the mark into the decision cell ("at a -5% peg mark"), which only a realized reading can make matter. So the two arms read one phrase two ways; D-D4-8 was written separately from D-D4-9 and was not checked against it before the run. This fix round reads the arm (a) mark as the text's only operative reading: 12% of the cash held at the end of 2023-03-11 (UTC) is lost on that day and stays lost (applied at the day's last engine bar, so that day's value equals the registered marked value exactly; nothing changes before it). The PREREG attaches no hazard to arm (a)'s mark (unlike arm (b)'s), so it is applied with certainty. Both readings are printed beside each other; the temporary reading's numbers are the registered ones (reproduced). Decision as registered: net >= +0.5 point a year at hazard 2% at 85 and at 250 USD; S3 (no 2023-03-11 in it) kill-only. The reading is adopted by the batch under 2.14 and is open to confirmation by the coordinator / architect; if the temporary reading is kept instead, the registered pass stands, labelled "conditional on the 2023-03-11 mark being temporary", and that label goes into the venue-decision-table row with the sensitivity of D-D4-R2.
- D-D4-R2 D4.3 (a) VENUE FEE AND TRANSFER SENSITIVITY (verifier finding 5; reported, decides nothing). The registered arm earns OKX lending on the cash while the core still trades at CEX.IO's 0% fee (cex0) and pays no transfer (as the PREREG text states). Beside it, in S2 at 85, 250 and 1,000 USD: the core at a 0.10% spot fee (the engine's cex10 level: the single-venue design at OKX, whose spot fee the source note lists as 0.08/0.10% unverified) and a one-time move of the whole account to OKX at the window's first day at B6.5's transfer costs (none; 1 USD + 0%; 3.6 USD + 0.10%; 7 USD + 0.25%): the run starts with capital x (1 - c) - F (core minimum rule of the nominal size) and the first counted return is scaled by that start over the nominal capital, so the one-time cost is charged once. Each cell under both mark readings, against V7ns at cex0 with no yield (the live venue). Net = gross - h x 50% x the run's mean cash share.
- D-D4-R3 D4.3 (b) RERUN (2.14: a fix that changes an entry's results reruns all its arms). Arm (b)'s code is unchanged; it is rerun through b_D4's own engine and analysis and every stored number is compared with the registered D4.json (the verdict cannot change).
- D-D4-R4 D4.1 TRACKING-GAP TABLE BY WINDOW (verifier finding 2). The registered table was labelled "IS 2018-01-01..2025-12-08" but its episodes ran on the NYSE closes to 2026-12-10, so it held the S3 episodes too. It is re-cut from the same NAV arrays: IS = ETF episodes opened on or after 2018-01-01 and closed on or before 2025-12-08 (an episode still open on 2025-12-08 is counted as open, not as an episode); S3 = the same from a fresh start on 2025-12-09, closed on or before 2026-12-08; the registered table is kept and relabelled 2018-01-01..2026-12-10 (IS + S3). Descriptive; no verdict reads it.
- D-D4-R5 LABELS (verifier findings 3 and 4; numbers unchanged). D4.5: the registered flags compared the stress and S3 improvements with 0 (improvement claimed > 0), not with the observed S1 and S2 effects, which are negative; they are relabelled "stress improvement negative" and "S3 improvements both positive (opposite in sign to the S1 and S2 effects)", and both kill rules (B6 shared, 2.3) apply only to a variant that passed S1 and S2, so they are moot. D4.4: Hyperliquid's S3 part (HL3) is not "contradicted in S3" (2.3 keeps that label for an S3 effect of opposite sign more than 1 SE from zero; HL3's mean difference has the same sign as WHL's); relabelled "rule not met in S3 (same direction as WHL)".
- D-D4-R6 CONVENTIONS (verifier finding 6; no rerun). Each verdict is stated under the alternative convention the verifier names: D4.2-HAR's literal share rule, D4.5's TWR drawdown, D4.4's CAGR-based short gain.
- D-D4-R7 TRIALS. Registered before any run (family deterministic, kind variant): D4.3-a-fix1 (arm (a) rerun, both readings), D4.3-a-sens-fix1 (D-D4-R2), D4.3-b-fix1 (D-D4-R3), D4.1-track-fix1 (D-D4-R4, no engine run); one infrastructure key (inputs, identity checks). The original D4.3-a key gets one status line `failed` that points to D4.3-a-fix1 (append-only; counted once). At most 2 worker processes.

Departure from the registered run's own choice (2.14): D-D4-R1 replaces D-D4-8's reading of the arm (a) mark after the run was seen. It goes in the stricter direction (the registered pass becomes a fail), it is motivated by the PREREG text and by arm (b)'s reading of the same phrase (verifier finding 1), not by the outcome, and both readings are printed. The coordinator / architect may confirm it or keep the registered reading; under the registered reading the pass is labelled "conditional on the 2023-03-11 mark being temporary".

## Verification log

Fix round 1 (2026-12-22; b_D4_fix1.py, 95 counted engine runs). Findings of the adversarial verifier on the first D4 report and their outcomes.

| # | severity | finding | outcome |
|---|---|---|---|
| 1 | serious | D4.3-a, the batch's only PASS, holds only because PREREG D4.3's "-12% one-day mark on cash on 2023-03-11" was read as a valuation that recovers the next day (D-D4-8), under which the term cannot change net Delta CAGR, the entry's only output; arm (b) reads the same phrase as a realized loss (D-D4-9); RESULTS did not say the pass depends on this. | **Fixed; verdict changed to FAILED (D-D4-R1).** Both readings computed with fresh registered engine runs rather than by rescaling (D4.3-a-fix1): temporary +1.10 / +1.10 (85 / 250 USD, registered numbers reproduced, max abs difference 0); realized -0.99 / -1.08 (1,000 USD -1.09, gross -0.71). The verifier's estimates (1,000 USD gross -0.75, net -1.13; 85 USD about -1.24) match a pure rescale of the registered path after the mark; the engine path is not a pure rescale (end value 0.9442 of the temporary run's at 85 USD against 0.9377 for a rescale; 0.9416 against 0.9404 at 1,000 USD; likely because the loss raises the BTC share until V7ns's next rebalance and BTC rose after 2023-03-11, an inference not decomposed), so the exact figures are a little less negative; the cash share that day and the marked day's return match the verifier's (0.497 and -5.06% at 1,000 USD). Every reading fails the +0.5 bar except the temporary one. The batch adopts the realized reading (the mark is a term of net Delta CAGR; the merged hypothesis asks for a yield net of a depeg stress; arm (b) uses the same phrase as a realized loss in its decision cell) and records it as a 2.14 departure from D-D4-8; the coordinator / architect may confirm it or keep the registered reading, in which case the pass is labelled "conditional on the 2023-03-11 mark being temporary" and the venue-table row (drafted in the owner notes) carries that label and the fee and transfer sensitivity. Why the two arms read the phrase differently is explained in the D4.3 section. Register: D4.3-a-fix1 `failed`; one `failed` line appended to the original D4.3-a key. |
| 2 | minor | The D4.1 tracking-gap table was labelled IS 2018-01-01..2025-12-08 but held the S3 episodes too (closes to 2026-12-10). | **Fixed (D-D4-R4).** Re-cut from the same NAV arrays (D4.1-track-fix1, no engine run): IS (c 0) 21 episodes, mean +1.18, median -0.07, 5th / 95th pct -3.84 / +6.79 (the verifier's own 21, +1.18, -0.07, -3.84, +6.79); S3 printed separately (4 closed episodes); the registered table is kept, relabelled 2018-01-01..2026-12-10 (IS + S3), and reproduced (max abs difference 0). Descriptive; no verdict changes. |
| 3 | minor | Two D4.5 labels said the opposite of the numbers: 'reversed under a 2018-19 stress: True' and 'S3 of the same sign: True' compared the stress and S3 improvements with 0, not with the observed (negative) S1 and S2 effects. | **Fixed (D-D4-R5), wording only.** The verdict lines now print the stress and S3 improvements and say that the stress improvements are mostly of the same sign as the negative S1 and S2 effects (not a reversal) and that the S3 improvements are positive (opposite in sign), and that both kill rules apply only to a variant that passed S1 and S2, so they are moot. The registered D4.json keeps its field names (stress_reversed = any stress improvement < 0; s3_same_sign = both S3 improvements > 0). Verdict unchanged (FAILED for both variants). |
| 4 | minor | D4.4 labelled Hyperliquid's S3 part 'contradicted in S3' although its S3 gap has the same sign as the decision window's (2.3 keeps the label for an opposite-sign S3 effect more than 1 SE from zero). | **Fixed (D-D4-R5), wording only.** Relabelled "rule not met in S3 (same direction as WHL)" (HL3 mean difference +2.16 against +8.17 on WHL). The register note never carried the label. Verdict unchanged (FAILED: Hyperliquid's own funding is used where it exists). |
| 5 | minor | The D4.3-a venue-table row lacked the scale of the caveat that the arm earns OKX lending while the core keeps CEX.IO's 0% fee and pays no transfer. | **Fixed (D-D4-R2).** A sensitivity table (D4.3-a-sens-fix1, 42 engine runs; decides nothing): core at a 0.10% spot fee, net at hazard 2% -1.49 / -1.61 / -1.63 (85 / 250 / 1,000 USD, temporary mark; the verifier's 1,000 USD -1.63 reproduced); a one-time 3.6 USD + 0.10% move alone -0.52 / +0.53 / +0.94; both readings and all four transfer cells printed. The draft venue-table row carries these numbers next to the +1.10. |
| 6 | minor | Conventions disclosed but affecting readability: D4.2-HAR registered `ran` although the literal share rule fails for both put types; D4.5's worst-10% MaxDD is the account drawdown (with drag and costs) while goal_feasibility's is a TWR drawdown; D4.4's short gain is arithmetic while D4.1 and D4.2 use CAGR gains. | **Fixed (D-D4-R6), one sentence each, no rerun.** D4.2-HAR: under the literal rule both types fail (status would be `failed`, not `ran`); under B6.2's convention OTM meets S1 but its S2 share is negative and its S3 estimate 0; nothing is listed under any reading. D4.5: the TWR improvement fails too (S1 negative, S2 below 2), and the cliff condition fails in both windows. D4.4: Hyperliquid fails the mean-difference condition on its own (+8.17 > 2), so no gain convention changes it. The register status of D4.2-HAR stays `ran` (B6's D-B6-15 precedent). |

Fix round 1 checks (differences only): mark engine with no mark vs b_D4's engine, max relative difference of the daily value 0 (85 and 1,000 USD at cex0, 85 USD at cex10); days before 2023-03-11 identical in the realized runs (0); arm (b) and the registered arm (a) cells reproduced as above.

## Trial records (2.9)

out/trials.jsonl lines of this batch: 7 trials in family `deterministic` (D4.1, D4.2-HAR, D4.2-DVOL, D4.3-a, D4.3-b, D4.4, D4.5), each registered before the run and updated to `ran` and, where a decision rule exists and is decidable, to `passed` or `failed` (sr empty: no t; n = engine runs of the arm); one infrastructure key; one `vault_open` (vault_2025). Before them, the 7 arm keys and the infrastructure key of aborted attempt 1 (D-D4-15), each `registered` then `archived` with the abort note. Fix round 1 (D-D4-R7) added 4 variant trials in family `deterministic` (D4.3-a-fix1 9 engine runs, D4.3-a-sens-fix1 42, D4.3-b-fix1 36, D4.1-track-fix1 none) and one infrastructure key (8 V7ns benchmark runs plus 6 identity-check runs), each registered before any run; the original D4.3-a key got one more status line, `failed`, pointing to D4.3-a-fix1 (append-only; a key is counted once). No second `vault_open` (one per batch that reads S3, 2.9).

| t | kind | family | name | status | n | key (first 16) | note |
|---|---|---|---|---|---|---|---|
| 2026-12-17 12:52:31 | research | infrastructure | batch D4: engine checks (neutral hooks, instrument-as-short, carry conservation), V7ns and | registered |  | 14d26eb8fb9adf2d | infrastructure of batch D4 (D-L7 convention) |
| 2026-12-17 12:53:11 | test | deterministic | D4.1 instruments_venues-H13V: batch D4 (short-leg cost screens and venue data) | registered |  | 364734747f67130c |  |
| 2026-12-17 12:53:11 | test | deterministic | D4.2-HAR instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | registered |  | 5e084542357671f4 |  |
| 2026-12-17 12:53:11 | test | deterministic | D4.2-DVOL instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | registered |  | 42c2cedcfafadc3a |  |
| 2026-12-17 12:53:11 | test | deterministic | D4.3-a short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | registered |  | dd86e8c20e842e10 |  |
| 2026-12-17 12:53:11 | test | deterministic | D4.3-b short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | registered |  | 4fc4522f98e12f41 |  |
| 2026-12-17 12:53:11 | test | deterministic | D4.4 forward_data_plan-H7: batch D4 (short-leg cost screens and venue data) | registered |  | 22f4c49a271de4bd |  |
| 2026-12-17 12:53:11 | test | deterministic | D4.5 goal_feasibility-H5: batch D4 (short-leg cost screens and venue data) | registered |  | 37888cad1494dcd9 |  |
| 2026-12-17 12:56:18 | research | infrastructure | batch D4: engine checks (neutral hooks, instrument-as-short, carry conservation), V7ns and | archived |  | 14d26eb8fb9adf2d | aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with scalars, TypeError) after 100 of  |
| 2026-12-17 12:56:18 | test | deterministic | D4.1 instruments_venues-H13V: batch D4 (short-leg cost screens and venue data) | archived |  | 364734747f67130c | aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with scalars, TypeError) after 100 of  |
| 2026-12-17 12:56:18 | test | deterministic | D4.2-HAR instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | archived |  | 5e084542357671f4 | aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with scalars, TypeError) after 100 of  |
| 2026-12-17 12:56:18 | test | deterministic | D4.2-DVOL instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | archived |  | 42c2cedcfafadc3a | aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with scalars, TypeError) after 100 of  |
| 2026-12-17 12:56:18 | test | deterministic | D4.3-a short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | archived |  | dd86e8c20e842e10 | aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with scalars, TypeError) after 100 of  |
| 2026-12-17 12:56:18 | test | deterministic | D4.3-b short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | archived |  | 4fc4522f98e12f41 | aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with scalars, TypeError) after 100 of  |
| 2026-12-17 12:56:18 | test | deterministic | D4.4 forward_data_plan-H7: batch D4 (short-leg cost screens and venue data) | archived |  | 22f4c49a271de4bd | aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with scalars, TypeError) after 100 of  |
| 2026-12-17 12:56:18 | test | deterministic | D4.5 goal_feasibility-H5: batch D4 (short-leg cost screens and venue data) | archived |  | 37888cad1494dcd9 | aborted attempt 1 (2026-12-17 12:52-12:55 UTC): the worker pool crashed in the D4.2 put-array construction (bs_put called with scalars, TypeError) after 100 of  |
| 2026-12-17 12:57:00 | research | infrastructure | batch D4: engine checks (neutral hooks, instrument-as-short, carry conservation), V7ns and | registered |  | 5d22a4eb751e9c93 | infrastructure of batch D4 (D-L7 convention) |
| 2026-12-17 12:57:41 | test | deterministic | D4.1 instruments_venues-H13V: batch D4 (short-leg cost screens and venue data) | registered |  | 3b475531203f9bc3 |  |
| 2026-12-17 12:57:41 | test | deterministic | D4.2-HAR instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | registered |  | 1df05719277b0170 |  |
| 2026-12-17 12:57:41 | test | deterministic | D4.2-DVOL instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | registered |  | faa4c73cb261f12d |  |
| 2026-12-17 12:57:41 | test | deterministic | D4.3-a short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | registered |  | 8d60cff863cab5ba |  |
| 2026-12-17 12:57:41 | test | deterministic | D4.3-b short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | registered |  | 2132564e3d077d68 |  |
| 2026-12-17 12:57:41 | test | deterministic | D4.4 forward_data_plan-H7: batch D4 (short-leg cost screens and venue data) | registered |  | 47e2b46144bbe175 |  |
| 2026-12-17 12:57:41 | test | deterministic | D4.5 goal_feasibility-H5: batch D4 (short-leg cost screens and venue data) | registered |  | 793318d7187d335f |  |
| 2026-12-17 13:05:55 | vault_open | vault_2025 | vault opened: research_V0.11 D4 | ran |  | vault_open|resea |  |
| 2026-12-17 13:05:55 | research | infrastructure | batch D4: engine checks (neutral hooks, instrument-as-short, carry conservation), V7ns and | ran |  | 5d22a4eb751e9c93 | engine checks and reference runs of batch D4 |
| 2026-12-17 13:05:55 | test | deterministic | D4.1 instruments_venues-H13V: batch D4 (short-leg cost screens and venue data) | ran | 72 | 3b475531203f9bc3 | output only (no decision rule) |
| 2026-12-17 13:05:55 | test | deterministic | D4.2-HAR instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | ran | 180 | 1df05719277b0170 | not decidable on S1 (no gain to keep); nothing listed |
| 2026-12-17 13:05:55 | test | deterministic | D4.2-DVOL instruments_venues-H5: batch D4 (short-leg cost screens and venue data) | ran | 40 | faa4c73cb261f12d | descriptive arm: no decision cell |
| 2026-12-17 13:05:55 | test | deterministic | D4.3-a short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | ran | 6 | 8d60cff863cab5ba |  |
| 2026-12-17 13:05:55 | test | deterministic | D4.3-a short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | passed | 6 | 8d60cff863cab5ba | sizes meeting the rule: [85, 250] |
| 2026-12-17 13:05:55 | test | deterministic | D4.3-b short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | ran | 36 | 2132564e3d077d68 |  |
| 2026-12-17 13:05:55 | test | deterministic | D4.3-b short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | failed | 36 | 2132564e3d077d68 | sizes meeting the rule: [] |
| 2026-12-17 13:05:55 | test | deterministic | D4.4 forward_data_plan-H7: batch D4 (short-leg cost screens and venue data) | ran | 18 | 47e2b46144bbe175 |  |
| 2026-12-17 13:05:55 | test | deterministic | D4.4 forward_data_plan-H7: batch D4 (short-leg cost screens and venue data) | failed | 18 | 47e2b46144bbe175 | Hyperliquid funding is used where it exists (from 2023-05-12) and the gap is reported; Kraken: not contradicted in S3 (S3-only evidence cannot support the proxy |
| 2026-12-17 13:05:55 | test | deterministic | D4.5 goal_feasibility-H5: batch D4 (short-leg cost screens and venue data) | ran | 14 | 793318d7187d335f |  |
| 2026-12-17 13:05:55 | test | deterministic | D4.5 goal_feasibility-H5: batch D4 (short-leg cost screens and venue data) | failed | 14 | 793318d7187d335f | V7short_HL: failed; V7short_KRapp: failed |
| 2026-12-22 01:07:03 | research | infrastructure | batch D4 fix round 1: inputs, mark-engine identity checks, V7ns benchmark reruns (not a hy | registered |  | 6c0288c7200b567a | infrastructure of D4 fix round 1 (D-L7 convention) |
| 2026-12-22 01:07:03 | variant | deterministic | D4.3-a-fix1 short_leg_small_venue-H5: arm (a) OKX lending rerun: the 2023-03-11 -12% mark  | registered |  | d79811460e1313d6 | fix round 1 (2.14): arm (a) OKX lending rerun: the 2023-03-11 -12% mark read as a realized loss (D-D4-R1), the registered temporary reading reproduced beside it |
| 2026-12-22 01:07:03 | variant | deterministic | D4.3-a-sens-fix1 short_leg_small_venue-H5: arm (a) sensitivity: core at a 0.10% spot fee a | registered |  | cd2e59fa3d6f3e9e | fix round 1 (2.14): arm (a) sensitivity: core at a 0.10% spot fee and a one-time transfer to OKX (D-D4-R2), reported, decides nothing; counted (2.9) |
| 2026-12-22 01:07:03 | variant | deterministic | D4.3-b-fix1 short_leg_small_venue-H5: arm (b) Hyperliquid carry rerun, code unchanged (D-D | registered |  | 15ab7e4880e84487 | fix round 1 (2.14): arm (b) Hyperliquid carry rerun, code unchanged (D-D4-R3, 2.14: every arm of the affected entry); counted (2.9) |
| 2026-12-22 01:07:03 | variant | deterministic | D4.1-track-fix1 instruments_venues-H13V: tracking-gap table re-cut by window, IS and S3 se | registered |  | e121904ac205bd5f | fix round 1 (2.14): tracking-gap table re-cut by window, IS and S3 separately (D-D4-R4), descriptive, no engine run; counted (2.9) |
| 2026-12-22 01:08:25 | variant | deterministic | D4.3-a-fix1 short_leg_small_venue-H5: arm (a) OKX lending rerun: the 2023-03-11 -12% mark  | ran | 9 | d79811460e1313d6 |  |
| 2026-12-22 01:08:25 | variant | deterministic | D4.3-a-fix1 short_leg_small_venue-H5: arm (a) OKX lending rerun: the 2023-03-11 -12% mark  | failed | 9 | d79811460e1313d6 | realized-mark reading (D-D4-R1): net at hazard 2% 85 USD -0.99, 250 USD -1.08 (bar +0.5); registered temporary reading 85 USD +1.10, 250 USD +1.10 (conditional  |
| 2026-12-22 01:08:25 | test | deterministic | D4.3-a short_leg_small_venue-H5: batch D4 (short-leg cost screens and venue data) | failed |  | 8d60cff863cab5ba | fix round 1: superseded by D4.3-a-fix1 (d79811460e1313d6); the registered pass rested on reading the 2023-03-11 mark as temporary (D-D4-8); under the realized r |
| 2026-12-22 01:08:25 | variant | deterministic | D4.3-a-sens-fix1 short_leg_small_venue-H5: arm (a) sensitivity: core at a 0.10% spot fee a | ran | 42 | cd2e59fa3d6f3e9e | sensitivity, reported, decides nothing |
| 2026-12-22 01:08:25 | variant | deterministic | D4.3-b-fix1 short_leg_small_venue-H5: arm (b) Hyperliquid carry rerun, code unchanged (D-D | ran | 36 | 15ab7e4880e84487 |  |
| 2026-12-22 01:08:25 | variant | deterministic | D4.3-b-fix1 short_leg_small_venue-H5: arm (b) Hyperliquid carry rerun, code unchanged (D-D | failed | 36 | 15ab7e4880e84487 | reproduces the registered arm (b): max abs difference 0; sizes meeting the rule: [] |
| 2026-12-22 01:08:25 | variant | deterministic | D4.1-track-fix1 instruments_venues-H13V: tracking-gap table re-cut by window, IS and S3 se | ran | 0 | e121904ac205bd5f | descriptive re-cut: IS episodes 21 (c 0), S3 4 |
| 2026-12-22 01:08:25 | research | infrastructure | batch D4 fix round 1: inputs, mark-engine identity checks, V7ns benchmark reruns (not a hy | ran |  | 6c0288c7200b567a | inputs, identity checks and V7ns reruns of D4 fix round 1 |

## Files

- out/D4/D4.json (every number above), out/D4/RESULTS_D4.md (this file), out/D4/d4_daily_85usd.csv (daily account values of the main 85 USD runs), out/D4/run_log.txt.
- research_V0.11/b_D4.py (the run: engine hooks, inputs, arms, checks), research_V0.11/b_D4_report.py (this file's renderer). Inputs read: cache/b6_hl_funding.csv, cache/b6_okx_lending.csv, the r2data scratch cache (Kraken funding, Deribit DVOL), frozen/rf_daily.csv, the lib caches.
- Fix round 1: research_V0.11/b_D4_fix1.py (the fix run: the mark engine, the reruns, the D4.1 re-cut, the register updates), out/D4/D4_fix1.json (its numbers), out/D4/run_log_fix1.txt; b_D4_report.py edited to render the fix-round text. b_D4.py, lib*.py and b6_short.py unchanged.
