# Decisions of the owner's session on the batches after L2

PREREG.md, section 16 included, stays the plan. This file records how open places of its text are read, decided before a batch runs on real data, and what has to be disclosed. No reading is changed after a run.

## TF0 and MV0 (decided 2026-12-24, 10:45 UTC; before any kappa, lag, count or price of these entries was computed on real data)

The code was written on synthetic data only and then checked by a second, independent reader (verdict: pass, nine minor remarks, none of which changes the code). The author raised 27 open places. In all of them the reading taken in the code stands; it is the one closest to the text, or the stricter one. Those that could move a pass or a fail:

| Place | The reading that decides | Printed beside it |
|---|---|---|
| TF0.4, a kappa that is undefined because both venues agree in every candle | undefined is not >= 0.8, so the frame fails: label "proxy not validated", 5 bp trade-through. Expected for 1w, possible for 2d and 3d | the words "kappa undefined"; no reach rate |
| TF0.4, up-reach and down-reach | one kappa per frame over both | one per side |
| TF0.4, the lag of the first reach | the median of the absolute lag | the signed lag |
| TF0.4, windows | one verdict over 2024-09-30..2025-12-08 | fit and held apart |
| TF0.4, phases | offset 0, the stored candles | all phases pooled |
| TF0.4, a candle in which one venue lacks a minute | left out for both venues | the number of candles compared |
| TF0.4, minutes with a stale quote | they stay in the concordance; TF0.5 takes them out of execution endpoints only | |
| TF0.2, minutes without a trade | every minute of the calendar without a trade, missing minutes included | flag 1 alone |
| TF0.3 | frames from 5m up, stored candles, S1i and S2 each; above 10% in either window excludes the frame | |
| What stops later batches | only TF0.1 and TF0.6. TF0.2, TF0.3 and TF0.4 have their own branch (a year removed, a frame excluded, a haircut) | |
| MV0 when TF0 fails | MV0 runs after TF0 is complete, whatever its verdict (section 4 does not name MV0); MV1 does not | |
| MV0, share of decisions | the census counts days, with m = 2 as written | |
| MV1's five keys | MV0 registers and archives them when its gate is closed; the HV batch registers them when it is open | |
| Batch TF | only the seven arms of RUN-R are registered and archived | |

Deviations and disclosures:

- **D-V12-TF0-1.** Section 4 prints "kappa, median lag and pass/fail per frame only". The other readings of kappa and lag are written too, in their own file and under one counted key (`TF0.4-readings`), so TF0 has seven deterministic keys instead of six. The registered table alone decides.
- **D-V12-TF0-2.** Section 1's table says "no S3" for TF0. The full verify of TF0.1 compares every stored row, those from 2025-12-09 on included, so it reads S3 under a `vault_open` line of its own (as D-V12-L2-1 item 3 counts such a read). The access of the process ends after TF0.1; the line is marked as used when the batch is published. It stores counts and the total stored volume, no price.
- Section 2.9 plans three more F-VOL keys (max-t, offset 0, TFR-F) and three more F-DIST keys (two S1e readouts, TFB-F) for batch TF. RUN-R cancels the batch and names its seven arms, so the register holds six keys fewer than 2.9 planned. The bars are fixed in `out/power.csv` and do not move.
- While the author tested the tests, one deliberately broken harness let a test load the cached engine inputs of real data in memory, from a temporary copy that was then deleted. Nothing was printed or kept and no statistic was computed. The test now points at an empty folder.
- The author and the checker each ran two read-only git commands before they had read the brief, which forbids git.
- A stored day that cannot be unpacked makes TF0.1 stop with an error instead of a recorded failure. If that happens it is treated as a failed TF0.1.
- 1m is not in the tie census (its tie share is 100% by construction). A later batch that loops over frames has to leave 1m out of first-extreme and fill-then-reach endpoints itself.

## The shared run code after TF0 and MV0 (2026-12-24, 13:03 UTC)

`v12_run.py` was improved after the check of TF0 and MV0, checked again by another reader (pass, eight minor remarks) and installed for the later batches. TF0 and MV0 ran with the version before it, which stands in commit 625dcde (SHA-256 a3954b48...); their files name that version. What is new: a run whose results were already being written can only be completed with its own code; the vault line is closed right after the last step that reads S3, when the batch names its steps, and a repeated reading gets a counted line of its own; PREREG.md is part of the resume check; at most two processes; a start is refused when a code file was written while it was being loaded. The improved `b_tf0.py` was not installed, because the tree keeps the code of the published result.

## CM (decided 2026-12-24, 13:04 to 16:20 UTC; before any statistic of CM was computed on real data)

Written on synthetic data only, checked by a second reader, repaired and checked again by a third (pass; the last check rebuilt the statistics, the p-values and the verdicts of two synthetic worlds with code of its own and found the same outcomes). 26 open places; the readings that can move a pass or a fail:

| Place | The reading that decides | Printed beside it |
|---|---|---|
| CMR, the cost floor "2 x (2 bp + the measured half-spread)" | a pass has to hold under both floors: the half-spread measured from 2024-09-30 on (2.2 bp before) and 2.2 bp throughout. Stricter than the text (**D-V12-CM-2**) | both floors |
| CMQ and CMR, the engine close lies one minute inside a candle that opens at 00:00 (L10) | L10 as written; and a pass has to hold when T20 and sigma-hat come from the 00:00 closes too, on S1i and S2. Stricter than the text (**D-V12-CM-3**) | everything of CMQ and CMR on the 00:00 closes; S3 is not read a second time |
| CMQ and CMR, no value in S3 | "S3 kill not applicable"; an S3 mean of zero or of the other sign takes the pass away | a pass whose S3 mean lies within one standard error of zero is marked |
| CMR, the Holm family | the two 4h arms. CMR-1h is an estimate by L2's power gate | |
| CMQ, the Holm family | the two arms, 4h and 12h | |
| CMR, the t that meets the seen bar | the pooled fixed-b t; Holm's p comes from the joint block bootstrap | |
| CMQ and CMR, L2.C's size factors | they are 1.000 for the statistics that CM-b and CM-c fix, so nothing is applied | the factors |
| CMQ, a fail | the registered sentence is printed for every fail, with the parts that were not met before it | that Holm itself was passed, where only a floor, a hurdle or the S3 rule is missing |
| CMR, the shuffled-minute value | no verdict hangs on it. A value as large as the real one shows that the result is contained in the size of the candle's net move, not that it is an artefact | |
| CMR and CMQ, structural support (DX-PD, DX-ST) | "not yet known" until both have run | |
| The reading "entry one minute earlier" | the events that have such an entry of their own | |
| Seeds of the shuffled minutes | one set of orders per pair of frames, 20267233, 20267235 and 20267237; the bootstrap's family seed is 20267225 | |

- **D-V12-CM-1.** Three counted keys more than section 2.9 plans: the other readings of CMQ, those of CMR, and the check on Binance's minutes. They decide nothing.
- An event is skipped when no matched control exists yet; such events are counted for every CMR arm and both CMD-R1d arms. The readings beside CMR skip them too, without a count of their own.
- A level that a minute's low meets to the cent is sometimes missed, because the code compares logarithms. L2's kernel, on which the power was sized, does the same. In a synthetic world of the full length one 1h candle was affected and no 4h candle.
- The batch stops when the library's file of daily variances misses a day (`rv5_is_whole`). This was not asked for; it changes no number and is kept.
- After the last check one test was added by the owner's session (which inputs the 00:00 reading gets; two broken versions of the code passed the tests before, both are caught now). The code of the batch did not change.
- The author of the repair ran two read-only git commands before finishing the brief, which forbids git.

## HV (decided 2026-12-24, 16:19 and 17:53 UTC; before any number of HV was computed on real data)

Written on synthetic data only, checked by a second reader, repaired and checked again by a third (pass; the last check rebuilt the ladder, its twins, the gate and every interval of two synthetic worlds with code of its own, about 200 comparisons without a difference). HV1 and HV2 are ESTIMATES by L2's power gate: the batch prints a mean and its intervals, decides nothing and proposes nothing. MV1 is not run (MV0). 20 open places; those that can move a number:

| Place | What is done | Printed beside it |
|---|---|---|
| The sealed year (S3) | not read. S3 can only take a pass away, and no arm of HV can pass; a read would spend the year for numbers that decide nothing. No value with a time after the close of 2025-12-08 reaches a step. (The engine's cached input is one file: its later rows pass through memory while it is opened and are cut before anything uses them.) | one sentence in the results |
| Which interval is quoted | both on the first line: the nominal 90% interval, named so, and the size-corrected one from L2.C's own null quantiles (90% for HV1, 95% for HV2 and HV-a). The results document quotes the size-corrected one first | t against both ends of the zero-skill range |
| The bar stamped 00:00 (one in 288) | it uses the state of the close before, as the registration's element 3 says. The frozen backtest gives that bar the values that its own close completes | |
| Readings for which L2.C measured no zero-skill mean (the time-weighted exposure, the 'gated' ladder, the 0.25% fee) | shown uncentred, with the words "not centred" (**D-V12-HV-1**) | |
| HV2's expanding-gate readings, and its cost rule | they borrow the zero-skill mean of the primary construction (**D-V12-HV-2**). HV1's primary ladder borrows it too, as section 7 registers: L2.C's worlds have no yearly choice, no meta gate and no volume cap | |
| L2.C's size factors for HV2 | the extremes over imposed gate states: closed on 10%, 25% or 50% of the days | the real share of closed days per window, and whether it lies inside that grid |
| The R3 gate | one series per record window, from the reference ladder (trade-through 0.05%, 0.25% fee, 20 lots). The live function's arithmetic: 2.4 meets the unrounded t, -1.96 the rounded one | days closed, longest run |
| The reference ladder's budget | 1,000 USD, doubled until 20 lots fit at every close up to 2025-12-08 | the budget found |
| HV2 at the 0.25% fee | not computed: the cost rule belongs to a verdict, and an estimate has none | one sentence |
| The half-spread of a taker sale | the last quote at or before the close of the bar before, when it is fresh; else 2.2 bp. (CM uses the day's mean, because it needs a cost per event day) | share of bars with a measured value |
| Days on which not even one lot fits | they stay in the mean | their share |
| "1M" of the skipped buys | 30 days | |
| Days that matter | no floor for HV1 (none is registered); HV-a's 30 days for HV2 | the count for both |

- The first step rebuilds every 5-minute bar up to 2025-12-08 from the store's minutes and compares it with the engine's cached bars. One differing bar stops the run before any ladder. If that happens the owner's session decides; nothing is loosened in the code.
- The key of an arm that is not tested names the window that was read (to 2025-12-08).
- The per-episode table of the closed gate has no return of BTC in it: for an episode of one day that would be the return of a named day.
- Three remarks of the last check change no number, so the checked code stays as it is and the results document carries them: the size factors were measured at the 0.05% fill, from 2018 on and on the rolling record, and the other fills, the same-bar form, the runs from 2020 and the expanding record borrow them; the column t of arms.csv has no meaning for an HV2 mean that lies inside the zero-skill range (HV_estimates.csv shows 0 there); the registered label of an estimate is "descriptive-shadow".
- The last reader once used "git diff --no-index" on two files outside the repository, although the brief forbids git.

## DX-MD, DX-PD and DX-ST (decided 2026-12-24 and 2026-12-25; before any number of these batches was computed on real data)

Written on synthetic data only, checked by a second reader, repaired, checked again by a third and repaired once more (texts, one more yardstick, two tests). They are descriptive: no pass, no money, no S3. One thing hangs on them: the words "structural support" of batch CM (section 8). 22 decisions; those that can move a reading:

| Place | The reading that decides | Printed beside it |
|---|---|---|
| DX-MD, costs of a filled order | 2 bp a side, the half-spread only on a sale at the candle's end. A resting order pays 2 bp here by convention | |
| DX-MD, fills and targets | 1 bp through the price, live from the second minute of the candle; the reach of 0.5% needs no trade-through | 5 bp; one minute later; moves of 0.3% and 0.8% (**D-V12-DX-MD-1**, one counted key more) |
| DX-MD, B5.3's held-out ratio 1.070 | the fill rate since 2025-07-01 is DIVIDED by it: Bitstamp's trades show more fills than CEX.IO's quotes. The script multiplied until 2026-12-25; CM's column of the same kind is corrected in RESULTS.md | both numbers |
| DX-MD, times | Kaplan-Meier over all candles; "never" where fewer reach the level | |
| DX-PD, the null | the real path with random signs for its 5-minute steps (**D-V12-DX-PD-1**). The walk with sigma-hat and the arcsine law are rejected on worlds without any structure | both |
| DX-PD, "departs" | the strict rule of **D-V12-DX-PD-2**: the time of the high and of the low as one curve, the legs and "both made", beyond the family-wise 95% limit in S1i AND in S2, with steps of 5 minutes AND of an hour | every other form of the rule |
| DX-PD, an extreme printed twice at the same price | half at its first and half at its last print (**D-V12-DX-PD-3**) | first prints alone |
| DX-PD, what the rule cannot tell from structure | a larger bounce between bid and ask, and a volatility that rises after falls. No sentence calls either too small | Roll's estimate of the bounce; two yardsticks (the change and the level of the next hour's variance, **D-V12-DX-PD-5**); the counts of the synthetic worlds |
| DX-ST, "departs" | the wild-bootstrap p of the largest z at most 0.05 in S1i and in S2, from returns of 5 minutes and of an hour (**D-V12-DX-ST-1**) | the registered statistic alone, among others |
| The words for CM | "no structural support" only when neither departs; "by DX-PD alone, not confirmed by DX-ST" when only DX-PD does; a bare "yes" needs DX-ST. DX-ST runs after DX-PD and writes them (**D-V12-DX-ST-2**) | |

- **D-V12-DX-PD-4, D-V12-DX-ST-3.** One counted key more for the other readings of each batch.
- In a world without drift or structure DX-MD's line "earned x bp a fill" reads about -10 to -15 bp (cost, half-spread, one-minute data). Only the distance from that says something about the market.
  Correction (2026-12-25, 07:30 UTC, after the run, from the independent recomputation): that yardstick came from one kind of synthetic world. With the real size and clustering of the volatility the buy at the open reads -8.7 to -12.4 bp and the buys 0.25% and 0.5% below about -9 (-2.8 to -11.1 over all frames). RESULTS.md uses these.
- The synthetic worlds behind the counts are small samples: "0 of 30" for a bounce of 3 bp was 2 of 16 in a repeat.
- The correction of the ratio is a change of the owner's session after the last check: one function, one test, and a dry run whose other tables are byte-identical.

## DX-EX and DX-HV (decided 2026-12-25, 04:52 to 08:45 UTC; before any number of these batches was seen)

Written on synthetic data only, checked by a second reader (pass, 10 minor findings), repaired and checked again by a third (pass, 7 minor findings; the owner's session repaired them). Descriptive: no pass, no money, no S3. 23 decisions; those that can move a reading:

| Place | The reading that decides | Printed beside it |
|---|---|---|
| DX-EX, the expected cost of resting | the registered reading is the draft's formula as written, which is no mean per order; the paper twins may adopt the shortfall against the mid at the open of the hour, because it alone has one value per order and one reference for every policy (**D-V12-DX-EX-2**) | all three forms |
| DX-EX, when an order is priced | the registered table prices at the open of a minute and is live a minute later, as B5.2 and B5.3 did. The bot's own order is the row "live", priced at the open of its first live minute; a twin copies that row (**D-V12-DX-EX-4**) | both, side by side |
| DX-EX, B5.3 made again | when it is not 6 of 6 equal to V0.11's file, the table is not adopted until that is explained | same: yes or no |
| DX-EX, B5.3's held-out ratio 1.070 | Bitstamp's fill rate is divided by it | both numbers |
| DX-EX, the paired scatter of the policies | 960 pairs for each of the two prices, for the plan of the next programme; it chooses nothing (**D-V12-DX-EX-3**) | |
| DX-HV, how long the owner waits | from the first order after a purchase to the next purchase, counted once per purchase, is told first; the time from every start of a new wait stands beside it. The clocks "one price" and "next lot" are cut by what the price does and are no forecast (**D-V12-DX-HV-2**) | the number of waits that each cut ends |
| DX-HV, fills a day by the number of lots | N fixed from 1 to 20, open gate, 50 USD a lot | with the gate, and with the lot rule's own accounts of 1,000, 250 and 85 USD |
| DX-HV, share of lots closed within a day, a week, a month | of the lots that could be watched for so long; a month is 30 days | Kaplan-Meier over all lots |

- **D-V12-DX-EX-1, D-V12-DX-HV-1.** One counted key more for the other readings of each batch. **D-V12-DX-HV-3.** The worth of the fills at the end of their own day, for the next plan.
- The 90% intervals are too narrow where the windows are short: on synthetic series they covered 75% to 88% for DX-EX, 70% to 89% for the fills a day of DX-HV and 60% to 82% for its lots open. The results say so.
- The price step of a buy can lie one rounding step above the true price; on two synthetic worlds it moved up to 0.07 points of the fills of a cell (0.14 of its buys) and stays, because B5.3 has to be made again as it was.
- **Two slips against the blinding, neither with a number of these batches.** At about 06:47 and 07:00 UTC a test of the repair ran DX-EX's fill tables on the real minutes in memory; one true/false check came out ("a window without orders and one in which no order was passed read apart"), and no number was printed, stored or seen. The tests now stop when anything asks for the real store. After the last change of the code the repairer read one published line of DX-MD (1d). Arms, windows and readings had been fixed before, and the tables of the synthetic worlds are identical before and after the repair.
- **After the last check, before the run:** the rows of the clock "one price" by lot group now file an order under the lots held when it was placed (before: when it ended; no other number moves); the text says that every wait starts with the first order, so that the time in which no order may rest is in no clock (long for a small account), and that the 75% and 90% points of the first two clocks can hang on one fill. The label line of DX-ST says that "structural support: yes" means no random walk, not the pattern that CMR looks for.
- A run with the option --stop-after ends with exit code 0 also when a step failed. The real path refuses that option; the harness is changed with the next programme, because a change alters the hash of every batch.
