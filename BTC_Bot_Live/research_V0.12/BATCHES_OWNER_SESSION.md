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
