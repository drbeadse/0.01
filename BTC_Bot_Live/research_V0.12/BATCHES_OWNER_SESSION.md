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
