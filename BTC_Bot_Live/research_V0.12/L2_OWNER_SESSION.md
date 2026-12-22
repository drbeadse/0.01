# research_V0.12, batch L2: decisions of the owner's session (2026-12-22)

This file records what the owner's session decided while batch L2 was running. The fix round of sub-batch R1 and the adversarial checks of sub-batches R3 and R4 reported facts that PREREG-2 did not foresee. `PREREG.md` is unchanged (SHA-256 `c96414fbcd5e80742f25f6e00b1dd28468d2db52eac0b91b6249e66bf58f137c`).

- **Nothing here is an amendment.** PREREG 2.14 and the header allow an amendment only before the batch it affects runs, and L2 had started. Each item below is a deviation under 2.14, with an id `D-V12-L2-<n>`. Each is printed under "Deviations" in L2's report and in RESULTS-2.
- **No market outcome has been read** by any V0.12 step. L2 is outcome-free: its checks print booleans, counts and maximum differences only.
- **Other batches wait.** TF0, P0, MV, HV, CM, TF, DX and FW run only after the owner has accepted L2's acceptance record together with these deviations.
- **Later batches.** Two points concern section 7 and batch HV, which has not run. They are written as section-16 entries (two commits, as the header says) after L2 ends and before HV runs. Their proposed text is in the last section.

## D-V12-L2-1: L2's identity checks read S3, so L2 counts vault openings

**What PREREG-2 says.** Sections 2.3 and 2.9: any batch that reads S3 adds a `vault_open` line. Section 3 (L2.P): "so L2 reads no S3 minute and needs no `vault_open`". Section 3 also registers checks that cannot be made without S3 data:

- L2-2's equality with D3's printed counts (maximum 322 minutes; 0.89% of minutes stale for 15 minutes or more). D3 computed them on 2024-09-30..2026-12-09.
- The regression of V0.11's A10. V0.11 ran it on all 1,152,000 quote minutes of 2024-09-30..2026-12-09, and V0.11's batch L counted a vault opening ("batch L reads S3 outcomes ... one vault_open trial", `research_V0.11/out/L/RESULTS_L.md`).

The two statements cannot both hold. The sentence in L2.P was written about the power worlds; it is wrong for L2 as a whole.

**What happened** (times UTC, 2026-12-22; reported by the R1 fix round and by the R4 check). No `vault_open` line was in the register when these ran.

| when | what read S3 | what was printed |
|---|---|---|
| 07:42, 08:18, 08:19, 09:09, 10:00 | `tests_l2/test_r1.py`, check L2-1 (d): cached Binance daily kline files of months 2025-12..2026-11 (4,478 of 26,379 files) | booleans and counts |
| 09:34 | `l2_engine_inputs.py` built `cache/I.pkl`, `F.pkl` and `trips.pkl` from the whole minute store, minutes through 2026-12-09 included | nothing from S3; the files are byte-identical to V0.11's cache |
| 10:00 | the regression run of sub-batch R4: L2-2b and A10 read CEX.IO quotes 2024-09-30..2026-12-09 and Bitstamp minutes 2024-09-29..2026-12-09 | booleans and counts |

Nothing from these runs is quoted as a result.

**Decision.**

1. **The registered checks stand as written** (2.14: the entry is recorded under its registered rule). L2-2's equality with D3's printed counts on the full quote span, and the regression's A-checks on the windows V0.11 ran them on, are part of K1 and K2. They are not cut to the windows before S3.
2. **Vault openings** follow 2.9 and V0.11's practice: one line for the batch's run, and one more for each later round that reads S3 again.
   - `vault opened: research_V0.12 L2`: registered by the owner's session for the reads in the table above. The reads came before the line; that is part of this deviation.
   - `vault opened: research_V0.12 L2 acceptance`: registered by the acceptance step immediately before its first S3 check. The S3 checks run once, in the final acceptance run.
   - `vault opened: research_V0.12 L2 acceptance retry` and `vault opened: research_V0.12 L2 close`: only if that step reads S3 again. The close step reruns an S3 check only if a lib file the check imports has changed since the acceptance run recorded its hash.
3. **What counts as an S3 read.** A step reads S3 when its code computes on, compares or prints anything derived from a row dated 2025-12-09 or later. Loading a stored file that also holds such rows is not a read when the code cuts at 2025-12-08 before any computation and a test shows the cut. Copying a file byte for byte is not a read.
4. **Guards.** From now on, every real-data access in L2's tests, in `l2_accept.py` and in the lib loaders is in one of two states. Either it refuses any row after 2025-12-08 before it queries, or it names a batch and refuses unless the register holds that batch's `vault_open` line. A loader called without a window must not read S3 silently.
5. **The engine-input cache is not rebuilt again.** If it must be recreated, V0.11's hash-verified cache files are copied byte for byte.
6. **L2.C's contamination discount** prints the composition of its K. L2's own openings ran identity checks, not hypothesis tests. Each S3-reading identity check of L2 is still counted as one test in K, which can only raise the discount.

## D-V12-L2-2: L2-23's equality with `hvgate.step` does not hold as written

**What PREREG-2 says.** L2-23's acceptance test: with rest memory the port equals `hvgate.step(rest=...)` lot for lot on synthetic bars that never trigger four cases (the taker branch, the volume cap, a sell and a buy in the same bar, a re-price within the fill bar). Section 7, element 3 says that `hvgate.step` differs from the port in three places.

**What was found** (sub-batch R4 and its check). `hvgate.step` differs in two more places, both in its own code:

- **E1.** After a fill, `hvgate.step` places the next level only at its next step: the fill step clears its resting order and returns. That level can fill only from the second bar after the fill. The port's next level is set at the close of the fill bar and rests from the next bar, as element 3 writes.
- **E2.** `hvgate.step` sizes a lot (W / N) at the step's own close also when no sell happened in the step. With lots open and the close moved, its lot differs from the port's, which is sized at the close of bar b−1. On unconstrained synthetic bars E2 is the first difference on every path.

So the equality holds only on bars that also avoid E1 and E2, and no port that follows section 7 can pass the test as written.

**Decision.**

1. **The port is unchanged.** It follows section 7, element 3. No rule, window, arm or threshold changes.
2. **The as-written result is recorded and never replaced** (2.14). The acceptance record prints L2-23's equality as written (expected: it does not hold), with the number of paths tried and the cause of the first difference.
3. **The reading adopted**, printed beside it as a counted variant: the equality is required on synthetic bars that avoid six cases (the four of L2-23, E1 and E2). Each of the six cases has its own fixture with the expected values of elements 3, 5 and 6 of section 7. With rest memory off the port equals `lib_engine.harvest_engine` lot for lot. Time stamps and units are checked at four resolutions.
4. **K1's line for L2-23** passes only if every part of item 3 holds. The acceptance record lists L2-23 among the checks that do not hold as written.

## D-V12-L2-3: two infrastructure runs were registered after they ran

L2-16's snapshot build and L2-18's register copy were registered after they ran. Section 2.9 says every arm is registered before its run. The order could not be avoided: the register and the trials module did not exist before those two steps. Their `ran` lines say so.

## D-V12-L2-4: the regression's A4 cannot hold as V0.11 wrote it once L2-13 is in

**What PREREG-2 says.** Section 3, "Regression": V0.11's acceptance checks A1-A10 are rerun under the repaired library and must pass. L2-13 (same section) replaces the fixed-b polynomial by simulated critical values, with the polynomial printed beside.

**What was found** (the R2 fix round). V0.11's A4 holds a sub-check that `fixedb_t(...)['cv95']` equals `kv_cv(0.1, 0.95)`, the polynomial. After L2-13 `cv95` is the simulated value, so that equality is false by design. The two registered items cannot both hold as written.

**Decision.**

1. **The as-written result is recorded and never replaced**: A4's fixed-b sub-check as V0.11 wrote it (expected: false).
2. **The reading adopted**, printed beside it: `fixedb_t`'s `cv95` equals `fixedb_cv(0.95)`, the simulated primary table of L2-13, and its `cv95_kv` equals `kv_cv(0.1, 0.95)`, the polynomial printed beside. The polynomial's two-decimal check and the check that it lies within 0.03 of A4's own seed-11 simulation are unchanged, and A4 keeps its own seed-11 simulation. Every other part of A1-A10 and A10b runs as V0.11 wrote it.
3. **K2's line for A4** passes only if every part of item 2 holds. The acceptance record lists A4's fixed-b sub-check among the checks that do not hold as written.

## D-V12-L2-5: seeds of replays in L2's acceptance tests

Section 2.8's seed table governs "every random draw of this program". An L2 acceptance check whose purpose is to reproduce a value recorded before PREREG-2 replays that computation with the seeds it was recorded under: V0.11's seeds for V0.11's stored artefacts (D6's validation streams, the cached fixed-b tables, B6's stored stepm input, A4's input) and the design note's seeds for its printed synthetic examples (carry.md's all-worse SPA family of L2-5). New fixtures and every new draw use the seed table. Each test names the seed it uses and why.

## D-V12-L2-6: L2-4's "before" value 0.922 cannot be reproduced

L2-4's acceptance test says that the identically-0 member's adjusted p "goes from 0.922 to 1". The design note (carry.md 2.2) printed 0.922 for "a synthetic family (600 days, one member identically 0)" and did not record the family. No recorded construction reproduces it: the R2 check tried 432 settings and the fix round a finer scan (closest values 0.907 and 0.937).

**Decision.** The literal 0.922 is recorded as not reproducible. The mechanism is checked instead, on a seed-table family (600 days, three members, one planted, plus an identically-0 member): V0.11's `stepm` gives the zero member the running maximum; the fixed `stepm` gives 1; the other members' t and adjusted p are bit-identical to a run without it; B6.2-Q S2 gives 1. K1's line for L2-4 prints both facts.

## D-V12-L2-7: a second defect of `spa`, and the audit statement of section 3

**What PREREG-2 says.** Section 3, "Audit carried in": no V0.11 verdict rests on a defective function; every uncorrected SPA gate had T > 0.

**What was found** (the R2 check and fix round). `spa` had a second defect, present since V0.11: when a live member has no drawn day in a bootstrap draw, its bootstrap mean is NaN, the draw's maximum is NaN and the draw counts as T* < T, so p is understated. It is fixed in V0.12's lib (L2-5). The audit statement of section 3 was written without knowing it. A stored V0.11 SPA p could be affected only for a family with a member that has very few finite days relative to the block.

**Decision.** L2 runs a count-only audit: for every stored V0.11 SPA run whose inputs are stored, the number of bootstrap draws in which a live member had a NaN mean, with the run's own seed and block, on the run's own window cut at 2025-12-08. It prints counts only. No p-value of a V0.11 arm is recomputed or printed in L2. A run with a count above zero is named in L2's report; recomputing its p belongs to RESULTS-2 as a counted variant (2.14), and no V0.11 verdict changes (header). A run whose inputs are not stored is listed as "inputs not stored".

## Process notes

- An unscoped file search was started by mistake in sub-batch R4 and stopped within about two minutes. It printed nothing and opened no file.
- Sub-batch R4's acceptance lines were produced before the R1 fix round changed the same lib files. R4's fix round reruns them on the merged tree.
- The first run of this job handed each verifier's findings to its fix round cut at 9,000 characters. The fix rounds of R1 and R2 therefore missed their last findings (R1: issues 9 to 12, and issue 8 cut; R2: issue 8). The job was stopped after the R2 fix round and continued with the findings handed over as full files, a completion round for R1 and R2, and a re-check of the merged tree before acceptance.
- The owner's session imported `lib` once to test the register line on a temporary copy of the register (11:10 UTC). That left a byte-code file under `__pycache__`, which the session removed. Nothing else was written.

## Proposed section-16 entries for later batches (not yet written; they need the owner's approval before HV runs)

**A. Section 7, element 3, the sentence on `hvgate.step`.** Proposed text: "`hvgate.step` differs in four places (it re-prices, sizes and sets N with the step's own close, after that step's sells if any; it places the next level only at the step after a fill; it buys a taker level at the step's ask; it has no volume input), so the port equals it only on fixtures that avoid those cases (L2-23, D-V12-L2-2). The port, every rule, window, arm and threshold are unchanged; no outcome has been read."

**B. Section 7, the R3 reference record's cost level.** The text says "0.25% fee + 0.05% slippage, the cost level at which R3 was registered". In the frozen code that R3 ran (`research_8.1/r3.py`), the slippage applies to core trades only, so R3's lots carried the 0.25% fee alone. Proposed reading: the reference ladder's lots carry the 0.25% fee alone, as R3's own arithmetic did. The other reading (0.30% on every lot) would change the reference record of HV2 and of HV1's 'gated' reading. Until the entry is written, no L2 output may depend on this choice; an output that would depend on it is computed under both readings and both are printed.

## Entries added by L2 steps

A step that departs from PREREG-2 in any other way appends an entry here (next free id `D-V12-L2-<n>`: what, why, effect) and returns it in its result.
