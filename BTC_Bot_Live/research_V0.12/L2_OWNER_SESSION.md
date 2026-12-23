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

## Owner's session, second sitting (2026-12-22, about 13:25 UTC): answers to the entries that L2 steps added below

These answers are the owner's session's; like every decision in this file they are part of the record that the owner accepts or rejects when L2 ends. They change no number and no code.

**On D-V12-L2-9 (the S3 boundary on the engine's daily clock): confirmed.** Section 2.3 gives S2 as 2022-01-01..2025-12-08, which is 1,438 days, and the engine's day D closes with the bar stamped D+1 00:00 (P 2.2). The registered day count therefore needs that one row; the stricter reading would end S2 on 2025-12-07 and contradict the registered text. Minute and quote requests keep the UTC-stamp rule (nothing stamped 2025-12-09 00:00 or later without a vault opening), and the engine-clock exception stays limited to the one minute close and the one 5-minute bar that the entry names.

**On D-V12-L2-10 (second runs after fixes): noted, nothing to decide.** The time-stamp reads of the store's last day block up to 10:42 UTC that the entry discloses belong to the repair-phase reads of D-V12-L2-1 and are covered by the `L2` vault line of 11:28 UTC.

**On D-V12-L2-8 (the venue's general Terms of Use): the open part is closed by the owner's session's own reading.**

- **What was read.** The page `https://cex.io/legal/terms` (`/terms` redirects to it), fetched once by the owner's session on 2026-12-22 at 13:07 UTC with a plain page request: 3,288,783 bytes, about 973,000 characters of text. The saved copy is not a research input and is not kept in the repository. The host is on the session's network allow-list. lib's allow-list is unchanged, lib sent nothing, and `out/downloads.jsonl` is unchanged. The first reading stopped inside 8.2 because the page reader cut the text, not because the site withheld it.
- **What the page holds.** Five separate documents, one per legal entity, each with its own date. The page says that the entity that applies to a user depends on the user's residency and account type. Nothing in this record says or assumes which one applies to the owner. Four of the five have clauses on the API, automation and market data; the fifth is a payment-services text without them.
- **The clauses that matter here**, read in full in all four:
  - The API and automated trading through it are provided for and allowed. Two documents say so in a dedicated section (24.1: API access is personal, non-transferable and subject to the technical documentation, rate limits and security requirements; 25.7 (g) and 26.7: bots, scripts and other automated means only through an approved API). The other two have a shorter API section (use of the API must not be illegal or damage the service; the venue may throttle or deny access).
  - Load and conduct (24.2, 24.3 in the two longer documents): no excessive load, unnecessary polling or duplicate calls; no wash trading, spoofing, layering, quote stuffing, abusive latency strategies, or arbitrage designed to exploit technical faults.
  - Market data: in the two longer documents it is for the user's internal use in connection with the services (25.5); it may not be published, disclosed or otherwise made available to a third party without written approval (25.7 (e)); it may be extracted or stored only as permitted through an approved API (25.7 (f)); it may not serve a product that competes with the venue (25.7 (i)) or the benefit of another person (25.7 (k)). In the two shorter documents the site's content, which is said to include data, prices and trades, may not be copied, scraped, collected or distributed, by hand or automatically (30.2 in one, 9.2 in the other).
- **Effect on this research. Binding on every later batch until the owner says otherwise:**
  1. Venue data is requested only through the documented public API, inside its documented limits, with the registered research identity, and only for the owner's own bot and research.
  2. No raw venue market data enters the repository: no quote, trade print, order-book row or per-timestamp venue price, in any file under `out/` or elsewhere. Outputs hold aggregates only (counts, rates, medians, quantiles, test statistics). A table that carries a venue price per row stays under `cache/`, which is not committed.
  3. No entry may earn from a venue's stale, frozen or faulty quote. Detecting such a quote in order not to trade on it, as the collar and the venue ladder do, is the allowed use.
  4. A batch that downloads CEX.IO trade prints may run as far as these terms are concerned; rule 2 applies to what it writes.
- **One published file is flagged for the owner.** `research_V0.11/out/B5/B5_2_orders.csv.gz` (committed on the public branch with the V0.11 research) holds 191,960 rows: for 19,196 hourly times from 2024-09-30 to 2026-12-09 the price of a simulated order placed at, inside or behind the venue's best quote, with the spread in ticks. That is close to an hourly series of the venue's quotes. It is not changed now, because L2's regression reads V0.11's outputs and V0.11's record is closed; what to do with it (and with the repository's visibility) is the owner's decision. No other file under `research_V0.11/out` or `research_V0.12/out` was found to carry venue prices per row: the others hold simulated account paths, daily returns, flags and aggregates.
- **Still open, unchanged:** OKX's documentation section for the lending-rate-history endpoint, and whether FRED accepts the research identity (both in the fix round's report).

**On D-V12-L2-11 (the stored R3 row), answered about 14:05 UTC: confirmed as the step read it; item 3 of D-V12-L2-1 is made precise.** The registration itself classes this check: L2-22's test is written "on the stored row of `research_8.1/r3.json` at `R3_REF_PX` ... (a stored artefact: booleans and the difference printed, no market statistic)", and the same section says that L2 reads no S3 minute. The row is the bot's own shipped record (in the repository since its first import, read by the live gate at every price), not a row of a data store. Item 3 therefore reads: an S3 read is a computation on rows of the data stores (minutes, bars, quotes, klines, funding, daily series) dated 2025-12-09 or later, or on anything this research derives from such rows; a stored artefact that the registration names as the input of an identity check is not an S3 read while the check prints booleans and differences only. L2-22a and L2-22g stay as they are, run in every test run and are not counted in K. Nothing here loosens section 7: what batch HV does with the R3 gate is governed by section 7, by S3's harvest-informed label (2.3) and by HV's own vault line.

**For the acceptance step, from the reports of the fix rounds** (they are not repeated elsewhere in the tree):

- R4's one S3 check as written is `L2-14c-S3` (A2's correlation on A2's own 4,724 days). It runs only with `python3 -I tests_l2/test_r4.py --s3-batch='L2 acceptance'`, after the vault line; an unregistered batch is refused before anything is read. It is the same computation as K2's A2: count it once in K and say so.
- R1's two S3 checks (`L2-2b-D3counts`, `A10-S3`) are acceptance-run checks; the completion round of R1 and R2 restores them as written.
- `test_r4.py`'s summary line can end with "RECORDED" entries (an as-written result that is neither a pass nor a fail and does not change the exit code); K1's line for L2-23 is `L2-23-K1`.
- lib's S3 guard is closed by default. It opens through `lib.register().vault_open('<batch>')` followed by `lib.s3_open('<batch>')` or `with lib.s3_reads('<batch>'):`, and it refuses a throw-away register, so a dry run cannot open S3.
- A clean checkout has no `cache/`: the engine checks then print DEFERRED. With the engine inputs present and `cache/ref` missing, L2-14c fails by design.

## Owner's session, third sitting (2026-12-23)

- **The owner's decision on the repository (asked in the second sitting under D-V12-L2-8).** On 2026-12-23 the owner decided to make the repository private and does it with their own click on GitHub. `research_V0.11/out/B5/B5_2_orders.csv.gz` therefore stays where it is and the history is not rewritten. The rule for later batches is unchanged and does not depend on the repository's visibility: no raw venue data under version control.
- **On D-V12-L2-12 (two runs registered after they ran): noted, nothing to decide.** The runs came before the register existed; no number changed.
- **An interruption.** The job stopped on 2026-12-22 at 15:01 UTC, when the account's usage limit was reached, at the very end of the completion round of R1 and R2: its work, its final test run (14:51 to 14:57 UTC) and its archive were done, only its report was missing. The steps after it (the audit of the stored SPA runs, the re-check, the acceptance) were started by the script and ended at once without doing anything; nothing of them is in the tree, and no S3 check ran. The job's own last message, "acceptance failed", describes that stop, not an acceptance result. The owner's session compared the tree with the archive (one later edit: the acceptance switch of `tests_l2/test_r1.py` ignores quotes around the batch name), reran `test_r1.py`, `test_l2_19.py` and `s3_registry.py` (37, 9 and all classified; 0 failed), and wrote the missing report from the logs. The job continues with the audit step.

**Decisions after the re-check of the merged tree (2026-12-23, about 07:15 UTC). The next free id for L2's steps is D-V12-L2-17.** The re-check's results are `recheck_A.json` (8 minor findings) and `recheck_B.json` (1 serious, 11 minor); the last fix round handles the code. Four findings ask for a decision, not for code:

**D-V12-L2-13 (K2: how V0.11's A1 to A10 run on the repaired library).**

- **What.** K2 asks for A1-A10 and A10b under the repaired library. V0.11's own test code cannot start there: V0.12's register refuses a registration without a PREREG id, two paths belong to V0.11 (`lib.SCRATCH`, `b_L.py`), and two registered repairs changed what A6 compares. D-V12-L2-4 item 2 ("every other part of A1-A10 runs as V0.11 wrote it") did not say how.
- **The reading adopted.**
  1. The check functions are V0.11's own, loaded from `research_V0.11/test_lib.py` with their source unchanged. Only the harness around them is adapted: each check is registered once, before it runs, as one of L2's deterministic keys (section 3, K2; the pinned-hash check, like every other L2 run); `lib.SCRATCH` is a throw-away folder; `b_L.py` is V0.11's script, read where it is.
  2. **A6.** Two of its conditions are false by design after registered repairs: a rerun returns the base key (L2-17 returns `<key>|rerun1`), and the guarded entry points are exactly V0.11's 32 (L2-23 added `lib_engine.harvest_port`). Both as-written results are recorded (expected: false), are listed in `as_written_failures`, and are never replaced. Beside them: the rerun's key is the base key with `|rerun1` and is in the register as a rerun; the guarded entry points are V0.11's 32 and `lib_engine.harvest_port`, and nothing else. Every other part of A6 holds as V0.11 wrote it.
  3. **A9.** Its power-table part runs on the table it was written for, V0.11's stored `out/power.csv` (read only), with V0.12's `lib_power`. V0.12's own table is K9's matter.
  4. **A5** is V0.11's L.1 study, not a threshold. In K2 it is an identity: recomputed under the repaired library, its numbers equal the stored record (`research_V0.11/out/L/L1.json`, `L1_rerun.json`). The output is booleans, counts and maximum differences; no capture, return or episode statistic is printed. It reads crash episodes through 2026-12-08, so it is an S3 check.
  5. The checks that V0.11 ran into S3 (A1, A2, A2b, A3, A3b, A3c, A5, A10) run once, in the acceptance run, under the `L2 acceptance` line, and each counts as one test in K (D-V12-L2-1 items 1, 2 and 6). `L2-14c-S3` is the same computation as A2's and is counted with it.
- **Effect.** No threshold of V0.11 changes, and nothing is dropped.

**D-V12-L2-14 (L2-1 (d): the months of the klines).** The registered text is "ids equal `split_assets_b1` / `_b10` on cached klines (booleans)". It names no span, and the identity says nothing about a market value. The check opens the monthly files of months up to 2025-11 (21,901 of 26,379 files; the file of 2025-12 holds S3 days), so it reads no S3 row, and it is within the registered text. The files of the S3 months were compared too, in the repair phase (07:42 to 10:00 UTC on 2026-12-22, equal); those reads belong to the `L2` line. Where the klines are not on the machine the check prints DEFERRED, not a failure.

**D-V12-L2-15 (L2-5: the equality with `b8_addons.spa_fixed`).** The table asks for equality with `b4_core.spa_p` and `b8_addons.spa_fixed`. `spa_fixed` corrected p only, so on a family whose members are all worse its lower and upper p differ from the repaired function's. The as-written result (equal in all three values with both functions: false) is recorded and never replaced. Beside it: equal in all three values with `b4_core.spa_p`, and equal in p with `b8_addons.spa_fixed`. The library is right and does not change.

**D-V12-L2-16 (L2-7: "B6's OKX lending parses identically").** The registered check covers every row that B6 stored (43,871), and the stored pages run into S3. A fix round cut it to the rows up to 2025-12-08 (34,926) without saying so in its report. It is not cut: `tests_l2/test_r3.py` gets the same switch as `test_r4.py` (`--s3-batch`, with one shared list of allowed batches), and the check runs once on every row in the acceptance run and counts as one test in K. The shorter comparison stays as an additional check outside that run. The stored pages it reads are copied under `cache/ref` with their hashes; that folder is not under version control, as raw venue data must not be. The six earlier runs of the repair phase (09:05 to 10:42 UTC) compared all rows and belong to the `L2` line.

**The S3 guard, for the last fix round (findings A-3, B-1 and B-4).** A vault line opens S3 for the reads it was written for, and for nothing else. `L2` was written for the repair-phase reads: it is closed, and `lib.s3_open` refuses it. A batch whose run has ended is marked as used and is refused afterwards; a later round that reads S3 again needs its own line. A synthetic opening (a throw-away register) reaches synthetic data only: no loader of real files accepts it. One list of allowed batches serves every test file.

**How many of L2's checks count in L2.C's K (after the acceptance run of 2026-12-23).** Item 6 of D-V12-L2-1 counts every identity check of L2 that reads S3 once. `out/L2_accept.json` counts the ten of the acceptance run (`s3.count_in_k`). One more belongs to them: L2-1 (d), which read the S3 months of the cached klines in the repair phase, under the line `vault opened: research_V0.12 L2`, and which since D-V12-L2-14 opens no such file. L2.C adds it, so L2 contributes 11, and prints both parts. The other reads of the repair phase (L2-2b, A10 and the engine inputs) are the computations that the acceptance run repeated under L2-2b, A10 and A1, and are not counted a second time. This applies an existing decision; it is not a new deviation.

## Entries added by L2 steps

A step that departs from PREREG-2 in any other way appends an entry here (next free id `D-V12-L2-<n>`: what, why, effect) and returns it in its result.

**D-V12-L2-8 (L2-7; added by the fix round of sub-batch R3, 2026-12-22): part of the venues' terms was read from a host outside the allow-list, and CEX.IO's general Terms of Use only in part.**

- **What.** The job's rule for L2-7 reads the venues' API terms "from the venue's own documentation pages on the allowed hosts", before any request. Before the two smoke requests (2026-12-22 09:07 UTC) the L2 step read CEX.IO's general Terms of Use from `cex.io`: three URLs, one of them HTTP 404, and only sections 1 to 8.2 were served. `cex.io` is not on lib's allow-list and is not one of the two smoke hosts. OKX's documentation section for the lending-rate-history endpoint was not in the served text of the documentation page; the fix round read two portions of that page again (it is on `www.okx.com`, an allowed host) and the section is still not served. The first record wrote `terms_read: true` for both hosts by hand.
- **What the two send decisions rest on.** CEX.IO: the API documentation on `trade.cex.io`, read in full (public calls need no key and are limited to 100 points a minute by IP). OKX: the API Agreement on `www.okx.com`, read in full (3.2(a) and 9.4), and the documentation's rule that public unauthenticated limits are by IP.
- **Why it cannot be fixed.** The requests were sent. The rest of CEX.IO's general Terms of Use is on a host that the rule does not allow, so the fix round did not read it.
- **Effect.** None on any number: both pages are byte-identical to V0.11's cached copies, and only status, bytes, hashes, counts and booleans were recorded from them. The fix round sent no request. `out/venue_api_terms.json` is unchanged; `out/venue_api_terms_fix1.json` lists every page with its host, what was read in full on the allowed hosts and what stayed unread, and `tests_l2/test_r3.py` (L2-7-terms) recomputes those values from the page URLs.
- **For the owner.** Before a later batch downloads CEX.IO trade prints, the rest of CEX.IO's general Terms of Use (from section 8.2 on) should be read: either `cex.io` is added to the allowed hosts, or the owner reads it. OKX market data may not be published or redistributed (API Agreement 9.4), as the first record already says.

**D-V12-L2-9 (the S3 guard; added by the fix round of sub-batch R3, 2026-12-22): the S3 boundary on the engine's daily clock. A reading of D-V12-L2-1 item 3, for the owner to confirm.**

- **What.** D-V12-L2-1 item 3 counts as an S3 read anything derived from "a row dated 2025-12-09 or later". The frozen engine's 5-minute bars are right-closed and right-labelled (P 2.2): the minutes stamped D 00:01 to D+1 00:00 belong to engine day D. So the minute and the 5-minute bar stamped 2025-12-09 00:00 close engine day 2025-12-08, the last day of S2. The guard that this fix round put into lib dates a row by the clock it lives on. Minute and quote rows are dated by their UTC stamp: the first S3 minute is 2025-12-09 00:00, and a minute or quote request must end before it. Rows on the engine's daily clock are dated by the engine day they close: `lib.daily_close('engine')` and the engine inputs (`lib_engine.cut_inputs`) keep the one minute and the one bar stamped 2025-12-09 00:00, as the close of 2025-12-08, and nothing later.
- **Why.** Without that row S2's last engine day has no close. S2 would have 1,437 days instead of the 1,438 of section 2.3, and V0.11's values that end on 2025-12-08 (A2's CAGR 71.44% and MaxDD −65.51%, the stored benchmark paths) could not be reproduced, because V0.11 computed them with that bar. Sub-batch R4's engine checks already ran this way (the engine's end hook stops after that bar).
- **Effect.** One minute close and one 5-minute bar stamped 2025-12-09 00:00 are read as the close of 2025-12-08, with no vault opening. Under the stricter reading (no row stamped 2025-12-09 at all) every daily series on the engine clock would end on 2025-12-07 and the regression's A2 could not hold on 2014-01-01..2025-12-08. The reading is implemented in `lib.py` ("the S3 guard"), tested in `tests_l2/test_r3.py` (S3-series, S3-engine), and can be changed in one place if the owner decides otherwise.

**D-V12-L2-10 (L2-16, K5, K8; added by the fix round of sub-batch R3, 2026-12-22): three registered runs were made a second time after fixes; the first records stay.**

- **What.**
  - **L2-16.** The snapshot was amended in a registered fix run (`l2_snapshot.py --fix1`). `guard_curve.json`, the data file that the snapshot's `livebot` module loads from its own folder, was added as a byte copy from the same source tree (commit fac90a9). Without it `livebot.load_curve` returns nothing and a LiveBot built from the snapshot runs without its expectation-floor guard and raises no error; P0-F1 replays the shipped bot from the snapshot. No module file changed. `PROVENANCE.json` gained the data files, the module-folder reads that are not copied with their reasons (`engine.py`, read by `policy.engine_switches`), the names of the source tree's modules (so that K5 can be checked from a clean checkout, where the source tree is gitignored) and an `amendments` entry. `out/app_snapshot.sha256` now lists 30 files; the first build's list of 29 is kept as `out/app_snapshot_build1.sha256`.
  - **K5** was run again on the amended snapshot (`out/app_snapshot_k5_fix1.json`), with and without the source tree. The first K5 record stays.
  - **K8** was run again (`l2_frame28.py --fix1`, `out/frame28_k8_fix1.json`) on the repaired frame loader, behind the S3 guard, and with one more comparison: `lib.frame28` against the bar table itself for the 27 frames that have one. The first record compared `lib.frame28` with `Store.frame` only, which for the 14 frames built from minutes is the same code on the same minutes. The first K8 record stays.
  - **A correction to the first K8 record's note.** It says "S3 and later never read". Its `Store.frame` calls, and each earlier run of check L2-20c in `tests_l2/test_r3.py`, unpacked the store's last day block (2026-12-09) and used the time stamp of its last minute; no price and no S3 minute was used. The logs under `cache/logs` show the last such run at 10:42 UTC, before the `vault_open` line of 11:28 UTC; these reads belong to the ones that D-V12-L2-1 covers. The fix-round run records every request that reached the store: none ends after 2025-12-08, and the store's last minute is not asked for.
- **Why.** Section 2.14: a fix made after a run reruns the affected entry, the reruns are counted, and the first result is never replaced. The job's rule that only the single final run of a component writes to `out/` is kept by writing each second run beside the first, under another file name.
- **Effect.** Four more keys in the register, none in a test family: two infrastructure keys (the snapshot fix, the terms addendum of D-V12-L2-8) and two deterministic keys (K5 and K8 again). No result changed: every comparison is equal in both runs.

**D-V12-L2-11 (L2-22; added by the fix round of sub-batch R4, 2026-12-22): the stored R3 row is read as a fixture, not as an S3 read. A reading of D-V12-L2-1 items 3 and 4, for the owner to confirm.**

- **What.** PREREG-2's test of L2-22 is an identity on "the stored row of `research_8.1/r3.json` at `R3_REF_PX`". Two checks of `tests_l2/test_r4.py` compute on that row: L2-22a (`lib.r3_stat` against `registry.r3_remark`) and L2-22g, which the fix round added (`lib.r3_gate`, end to end, on a record rebuilt from the row). The row is an aggregate of the bot's R3 record over 2022-01-01..2026-11-08: 246 closed lots, 20 open lots marked at `R3_REF_PX`, five yearly returns. That span holds 335 days of S3. The row has no dated rows and cannot be cut at 2025-12-08, and no vault line names these checks. D-V12-L2-1 item 4 puts every real-data access of the tests in one of two states (cut before the query, or under a named vault opening); these two checks are in neither.
- **Why it is read as a fixture.** The row is the bot's own published record, not a row of market data: the live gate re-marks it at every price, and its numbers are printed in `app/harvest.py`'s docstring and in PREREG-2 (2.6, section 7). PREREG-2 registers this check as an identity on "a stored artefact" and counts it among L2's outcome-free checks; section 2.3 already treats S3 as harvest-informed because of this record. D-V12-L2-1's table of S3 reads does not list L2-22a, which ran at the same times.
- **Effect.** Both checks print booleans and differences only. They run in every test run, with no vault opening, and are not counted in K. If the owner reads item 3 strictly (an aggregate over S3 days is derived from S3 rows), one line changes: `R3_ROW_BATCH = 'L2 acceptance'` in `tests_l2/test_r4.py`. Both checks then print DEFERRED outside the acceptance run, run only when the acceptance run names that batch (`--s3-batch='L2 acceptance'`) and the register holds its vault line, and each counts as one test in K (item 6).

**D-V12-L2-12 (the start step and K6; added by the completion round of the R1 and R2 fix rounds, 2026-12-22): two more infrastructure runs were registered after they ran.**

- **What.** Two runs of sub-batch R1 wrote to `out/` and were not in the register: `l2_start.py` (07:19 UTC: the byte copies of V0.11's four library files and `out/lib_provenance.csv`) and `l2_env.py` (07:24 UTC: `out/env.json`). The R1 check reported it (its finding 10). The R1 fix round never saw that finding, because the findings were cut at 9,000 characters. The completion round registered both as infrastructure keys at 14:27 UTC with `l2_register_r1.py`, through `lib.begin_run` with the pinned-hash check (no git).
- **Why it cannot be fixed.** Section 2.9 says every arm is registered before its run. Both runs came before the register existed: L2-18 made it at 08:47 UTC, and the trials module that every registration uses is part of L2-16's snapshot. This is the case of D-V12-L2-3, for two more runs. In addition, they stayed unregistered for about five and a half hours after the register existed.
- **Effect.** Two more infrastructure keys (no test family, no α) and four lines appended to `out/trials.jsonl`. No number changed. Each key's config holds the SHA-256 of the file the run wrote. Each `ran` line says that the run was registered after it ran and ends with the first hex digits of that hash: 10 digits for the library copies, where the trials module cut the note at its limit of 300 characters, and 16 for `env.json`. `tests_l2/test_r1.py` (check R1-registered) compares the lines with the files and rebuilds the key of the library copies from `out/lib_provenance.csv`.

**D-V12-L2-17 (C0, section 2.8; added by calibration component C0, 2026-12-23): how the sample behind var_sr is read. Readings of 2.8, fixed before any value was looked at, for the owner to confirm.**

- **What.** 2.8 takes the variance "across the family's arms that have a daily test series, of their per-day Sharpe ratios: each series' mean / SD, or t_i / √n_i where the register holds the arm's t and its n". Five things are not said there. C0 (`l2_c0_var_sr.py`) reads them so:
  1. **One value per arm**, from its last registration that was not archived. Seven F-SLEEVE arms (B3.3 ×4, B4.2 ×3) and two F-DIST arms (B7.6) hold a t under more than one key, because fix rounds ran them again under new keys. The replaced records count in N, as every key does, and give no second value.
  2. **t_i / √n_i comes first**, wherever the register holds the arm's t and n (42 of 43 arms). The stored daily series is used only where it holds none: B3.4-cooldown, whose stop never fired; its series equals its benchmark's, and a constant series has Sharpe 0 (L2-11).
  3. **n_i is in days.** For B7.5-1h and B7.5-4h the register's n counts candles (34,512 and 8,628). Their n_i is 34,512 / 24 and 8,628 / 6, both 1,438. This departs from the letter "its n": with the literal n the ratio is one per candle, and 2.8 asks for per-day ratios.
  4. **Report-only arms are arms.** B3.1-rangebid-report and B4.2-b have a t, an n and a daily series, so they enter.
  5. **An sr counts as a t** only when it equals, to the register's 4 decimals and with the same n, the t that V0.11 stored where its register writer read it. All 42 do; the number of lines whose sr is not identified is 0 in both families.
- **Why.** Without a fixed reading, the bar of the seen arms could be chosen after its value is known. All five were fixed while the values were masked: the development runs printed counts and booleans, and the smoke run replaced every value by a normal quantile, so no var_sr and no t_DSR of V0.11's values has been computed yet.
- **Effect.** var_sr has 15 values in F-SLEEVE and 28 in F-DIST. The final run prints three other readings beside the binding one, and none of them moves the bar (G8): every key that holds a t; the register's own n for B7.5-1h and -4h; V0.11's stored mean / SD where it stored one. The bar N does not depend on any of this: 129 (HV1), 1,482 (CMR), 109 (TFB), as in 2.9.
- **A consequence of 2.8 as written, no departure.** V0.11's arms were measured on S2 only (1,438 days), while the seen arms of this file have n = 2,899. If V0.11's arms had no skill at all, their per-day Sharpe ratios would still have a variance of about 1/1,438, twice the floor of 1/2,899. The expected bars under pure noise are therefore about 5.37 (HV1), 6.43 (CMR) and 5.29 (TFB), not the floor values 4.27, 5.01 and 4.21 (arithmetic, no V0.11 value). 2.8 already says that the measured variance can only raise the bar.

**Owner's session on D-V12-L2-17 (2026-12-23, 11:39:00 UTC; at that moment no result file of C0 existed).** All five readings stand. (1) One value per arm: a rerun is the same arm, and its last record is the one V0.11 reported. (2) and (5) are 2.8's own text. (3) 2.8 asks for per-day ratios, so days are right; the per-candle ratio would be smaller by a factor of up to about 4.9, so this reading does not lower the bar. (4) A report-only arm was run and seen, so it enters. The rule itself also stays as registered, whatever the value turns out to be: the bar of a seen arm is not lowered after var_sr is known, neither here nor by a later section 16 entry. If the bars put an arm below 50% power, 2.10's power gate applies and the arm is estimated, not tested. The report at the close of L2 names the consequence in plain words.

**D-V12-L2-18 (C1, L2.C; added by calibration component C1, 2026-12-23): how L2.C's studies are built where the text leaves a choice, and four consequences of the text as written. For the owner to confirm before the full run.**

The code is `l2_c1_*.py`; nothing of it has run at full counts. Everything below was fixed on synthetic worlds only. Where a consequence is named, it comes from development and smoke worlds, so it is described without numbers; the full run prints them.

- **Worlds and seeds.**
  1. Seeds are 2.8's: 20261222 + 1000 + a + 100 × world type (a = 1 program and discount, 2 frame studies, 3 matched twin). 2.8 gives the discount no number of its own; it uses a = 1 with a separate spawn key. Each world's stream is SeedSequence(table seed, spawn key (purpose, cell, world)), so no number depends on the order of work.
  2. PW: in a minute without a trade the price is carried and the latent return shows at the next trade; the cosine profile peaks at 15 UTC; ln σ starts from its stationary law. The S3 segment uses σ̄ 2.5% in even worlds and 4.0% in odd worlds; both are printed and the lower power binds.
  3. HW: the cascade is on the log of the day's realized variance, long-run level 3% a day. The coherent optimal base forecasts are the hourly forecasts given the latent variance of the day already begun and the cascade's expectation for the next day. For power, each node gets independent lognormal noise with the SD at which the oracle gain is 4.5%. HW's S3 segment uses PW with its optimal forecasts.
- **Matched twin.**
  4. The harvest worlds run 2014-01-01..2025-12-08 and are scored on S1i ∪ S2. The exchange minimum per day is max(10 USD, 0.00026 × the previous engine close): real daily close levels only, as "N per day taken from the window's daily closes by the `cexmin` lot rule" says.
  5. HV2's critical values and both extremes of its μ₀ run over L2.P's six imposed gate states (closed share 0.10, 0.25, 0.50 × mean episode 14 and 60 days); the most extreme binds. κ is computed for the primary fill at 1,000 USD, and each side has its own κ.
  6. A world whose arm has no test counts among the 2,000 with t = 0, because it cannot reject: its series has no variance (L2-11's convention), or, for HV2, the gate never closes in a window (section 7, 'Not applicable'). Their number is printed per cell.
- **Frame families.**
  7. Counts: PW 2,004 worlds (12 cells × 167), W0 2,000, HW 2,000; L2.C names no PW cell for this check. Every arm is centred per cell (the S3 mean per cell and σ̄).
  8. A joint procedure is accepted only if both the bare family FWER and the full-gate FWER are ≤ 0.05 in every world type of the family, at complete counts; else Holm. The family tests use the closed-form variance of the stationary bootstrap and one warp-speed resample per world.
  9. TFB's δ\* is the PID as good as R53, seen from the 1.01 × margin; B7.5's own conditions are applied at the null and taken as met under a plant.
  10. CMR: σ_rem is the HAR σ̂ × √(remaining minutes / 1,440), without the profile. The control is the expanding mean of the days up to d − 2 by state, frame and elapsed decile. A candle that crosses the end of a window is dropped.
- **Program screen.**
  11. It is run at arm level: 17 arms as daily series, PW's volatility path in common, correlated t(4) shocks, correlations measured in the studies above. Phases, hurdles, coverage conditions, the specification curve and the 0.25% cost rule cannot be carried by such a series and are left out; each can only remove passes, so FWER and FDR are upper bounds, and power is an upper bound too. Planted per world: 3 volatility arms, 3 distribution arms, 2 sleeve arms (V0.11's D6.4; its risk arm has no counterpart).
- **Contamination discount.**
  12. K = 651 = 145 (openings before V0.11) + 478 (V0.11's trials) + 11 (L2's S3-reading identity checks, `out/L2_accept.json` and L2-1 (d)) + 17 (V0.12's in-sample arms). 145, 202 (V0.11's 29 openings counted once each) and 1,000 are printed beside it.

**Four consequences of the text as written. No rule was changed; the registered reading binds everywhere, and a reading that shows the cause is printed beside it.**

- **(a) HV2 can hardly be tested.** The registered quantile centres every cell on the extremes of the driftless cells. In many worlds the variant and 'gated' differ on only a few days (a ladder that stays fully invested, a gate that seldom closes). Their variance is then tiny while the centre is not zero, so t is huge, and at the 2.5% level such worlds decide the quantile. κ becomes so large that no real effect can pass, and the power gate will label HV2 an estimate. HV1's drag side is not affected in this way. The run also prints κ over the worlds with at least 1, 10, 30 and 60 differing days in each window.
- **(b) The centring of CMQ inflates its size.** Without centring, the conditional forecast loses a little to the blind one (it estimates from fewer data), and the bare test rejects less often than 5%. The cell mean that is subtracted is too large for worlds with little estimation error, which are also the worlds with a small standard error, so the centred test rejects far more often than 5%. 2.7 then falls back to Holm, but Holm is not safe here either, because the single tests are the problem. The full gate still holds, through the 2% hurdle. The uncentred statistic, which is what the in-sample run computes, is printed beside.
- **(c) CMR's registered statistic is not zero on worlds without an effect.** Averaging the events within a day gives each event of a busy day less weight, and days on which the move goes on have more events. On driftless worlds the daily average therefore leans towards the predicted direction, although the average over events is zero. The bare family test rejects in almost every null world. The seen bar still stops a pass, but the reported estimate and its interval would be shifted in favour of the hypothesis. The centred statistic is printed beside, and the null means are in `out/L2C_null_means.csv`.
- **(d) MV1's difference is zero in every PW world.** The target is entry × (1 + max(2 × vol, floor)), and at 2.5% and 4.0% daily volatility 2 × vol is always above both floors. Its zero-skill mean is 0, and PW says nothing about its power or its tracking error.

**What would settle (a) to (c)** needs a section 16 entry before the batch concerned (HV, CM) runs; the proposed texts are in C1's result. They do not block the full run: it prints both readings, so an entry needs no rerun.

**Owner's session on D-V12-L2-18 (2026-12-23, 12:44:17 UTC; the full run has not started and no L2.C value exists).**

- **Readings 1 to 4 and 7 to 12 stand** as written, subject to the independent check of C1. Reading 8 (both the bare and the full-gate FWER) is stricter than the text and stays. K = 651 stays, with the three other values printed beside it: a larger K only raises the discount. The program screen's power is quoted as an upper bound wherever it is used.
- **Readings 5 and 6, one change.** A world without a test counted as t = 0 thins out the tail of the null distribution, while a real arm that is tested always has a test. So the critical value that binds is the more extreme of two: the quantile over all 2,000 worlds with t = 0 for those without a test, and the quantile over the worlds that have a test (at least one differing day in each window). Both are printed, with the number of worlds behind each. This can only make a pass harder.
- **Consequence (d), MV1: a reading, no section 16 entry.** A PW cell in which MV1's difference is zero in every world holds no information about its power. Such cells are printed as "no difference" and do not enter the minimum; SR binds.
- **Consequences (a), (b) and (c)** need the owner's approval in a section 16 entry before batch HV or CM. The run does not wait for them. What the owner's session will propose is fixed here, before any value is known:
  - (a) HV2's critical values over the worlds, and its real arm only, with at least **30** differing days in S1i and at least 30 in S2. The threshold is 30, whatever the values for 1, 10 and 60 show.
  - (b) CMQ is not centred, because the in-sample run computes the uncentred statistic, and a size study has to study the statistic that is used.
  - (c) CMR's estimate weights every event equally (the ratio of the day sums, with the same day blocks), if its null mean on every driftless world type is within 0.005 σ_rem of zero; otherwise the registered daily average is centred on its zero-skill mean. The other form is printed beside. For this, the run also prints the null mean of the event-weighted estimate per arm and world type (a reading; nothing else depends on it).

**Owner's session on the check of C1 (2026-12-23, 13:04:33 UTC; still before the full run).** The check found two serious and eleven minor points. Both serious ones are the two changes that the entry above asks for. Six points need a reading:

- **Costs of the harvest worlds.** The registered primary cost binds here too: 0% fee and 2 bp a side (2.6, section 7 element 11), on every fill, maker fills included, at every fill rule and size. The code had run them without cost. A zero-skill mean without the cost would have moved HV1 towards the drag side as soon as batch HV charged it. The cost-free zero-skill mean at the primary fill rule is printed beside.
- **When the tighter screen applies.** The stricter reading: also when a frame family's full-gate FWER, under the procedure that will be used for it, exceeds 0.05.
- **Consequence (e), TFR and TFB.** On worlds without an effect their arms really forecast better than their benchmarks, so centring is needed there, and the reason given under (b) holds for CMQ alone. TFR's centred single test is oversized on PW, so Holm is not a safe fallback for it. The run prints the size of each single test and the factor κ that would correct it. What will be proposed for the section 16 entry before batch TF: Holm on tests whose critical values are scaled by that κ (the worst world type, never below 1), as the matched statistics already are.
- **Contamination discount.** D6.3 drew its null years from published pairs; section 3 allows only parametric worlds, so PW is used. The value at K = 145 is printed beside V0.11's 2.594, so that the change of series and the larger K can be read apart.
- **Driftless.** L2.P's formula binds: the drift of the log return is zero. 'Martingale' in L2.C describes it loosely; the price itself then drifts up by half the variance.
- **The day of an event (CMR).** The UTC day of the event's decision (2.7 F3), not the day on which its candle starts. L2.P and batch CM use the same rule.

The program screen tests MV1 against zero and leaves out its margin of 1 point a year; this belongs to the list in reading 11.

**D-V12-L2-19 (C1, L2.C; added by C1's fix round after its check, 2026-12-23; before the full run, no L2.C value exists): eight readings that building the owner's session's answers needed. For the owner's session to confirm; reading 1 before the full run starts.**

1. **The matched twin pays no cost.** Every ladder pays 2 bp a side on every fill, HV2's 'gated' and MV1's stage 0 included. The daily and the bar-level matched twin are the return e(previous) x r_BTC of section 7 and `lib.sleeve_returns`, a formula without a fill, so they pay nothing. In the written check the decision speaks of "ladders and matched twins that pay 2 bp on the notional of every fill"; a twin that paid for its own daily rebalancing would change the registered endpoint x_d. HV1's zero-skill mean under that other reading is printed beside (daily match), but no critical value under it. If the other reading is wanted, the code has to change before the run.
2. **The day of a CMR event** is the UTC day of minute t0 + tau + 1, the open at which the order is decided (the move is confirmed at the close of minute tau; the order executes from tau + 2). The state, the volatility and the matched control stay those known at the candle's start. L2.P and batch CM have to use the same day.
3. **The critical value that binds** (readings 5 and 6 of D-V12-L2-18, as answered). A world with a variance but without a differing day in one of the windows keeps its t in the set of all worlds and is not in the set of worlds with a test. The more extreme quantile is taken per cell and gate state, then over them, with no floor on the number of worlds. For HV2 single worlds with very few differing days then set kappa (consequence (a)).
4. **The third condition of the tighter screen** uses the full gate of L2.C's size study, without the seen bar (stricter), on every world type of the family's null, under the registered reading of its statistic. The other reading of CMQ and of CMR is printed beside.
5. **The kappa of a single test** is the 95th percentile of the centred T over the worlds divided by that of the pooled resampled statistic, the worst world type, never below 1. At Holm's first step (5% divided by the number of members) and for the fixed-b t it is printed beside, for all four frame families. For TFR and TFB these are the numbers that the entry before batch TF needs.
6. **CMR's event-weighted null mean** is the sum of the events' values less their controls over S1i and S2 divided by the number of events, per world; its mean over the driftless cells is compared with 0.005 for each arm and each of the two world types.
7. **MV1's centre** is 0 where the two ladders are identical in every driftless world ('no difference' is printed for the mean and the tracking error).
8. **The harvest's target floor stays 0.3%** under the 2 bp a side (2 x fee + 0.3% at the 0% fee; slippage is not a fee). `lib_engine.harvest_port` called with `fee_m=2e-4` uses 0.34% by default, so batch HV has to pass `floor=.003`.

**Owner's session on D-V12-L2-19 (2026-12-23, 13:43:10 UTC; the full run has not started and no L2.C value exists).** All eight readings stand.

- **Reading 1: the registered endpoint binds.** Section 7 defines x_d = r_sleeve,d − e_(d−1) × r_BTC,d, and lib.sleeve_returns computes it: the matched twin is a formula without a fill and pays nothing. The words "and matched twins" in the owner's session's decision on finding 4 of the check were wrong. What a ladder without skill loses to the 2 bp a side is in its zero-skill mean, because the ladders pay it there as they will in batch HV. The mean under a paying twin stays a printed reading.
- **Reading 3.** That single worlds set HV2's κ is the registered rule's own consequence, already recorded under (a); nothing is softened before the owner decides on the section 16 entry.
- **Reading 8.** Batch HV calls `lib_engine.harvest_port` with `floor=.003`. L2's close step lists this among the instructions for batch HV.

**Owner's session on the second check of C1 (2026-12-23, 14:11:00 UTC; the full run has not started and no L2.C value exists).** The check passed: nothing serious, four minor points. Decisions:

- **Lot count N at 85 and 250 USD.** The file has two texts: section 7's element 9 (N from the sleeve's own value, the construction of batch HV) and L2.C's "N per day taken from the window's daily closes" (N by price alone). In the synthetic worlds they differ on most days. Both are computed for HV1 and HV2, because the run cannot be repeated: element 9 is the construction that batch HV uses, the path by price is printed beside. HV1's owner-proposal condition at 85 USD has to hold against the zero-skill mean of both paths (the stricter reading). Days with N = 0 stay in the mean, as in batch HV, and their share is printed.
- **Consequence (a), HV2.** The cause written above is incomplete. Large t values also come from worlds with many differing days, when both ladders make the same trades and their BTC shares differ by an amount without meaning (one development world: a standard deviation of 1e-9 a day). What will be proposed for the section 16 entry is therefore changed here, before any value exists: HV2's critical values and its real arm need at least 30 days in S1i and in S2 **on which the difference is at least 2e-5 of the sleeve, one cent on the 500 USD sleeve that decides**. The run prints κ under this reading and under 60 such days beside the registered κ, which binds until the owner decides.
- **HV2's cost rule at the 0.25% fee** is centred on the zero-skill mean at the primary cost (0% and 2 bp a side). A centre computed at 0.25% would take the additional cost back out of the statistic, and the rule asks whether the arm survives that cost.
- **A missing unit stops the final step** with an error, for every kind of unit.

**D-V12-L2-20 (C1, L2.C; added by C1's second repair round, 2026-12-23; before the full run, no L2.C value exists): five readings that building the owner's session's decisions on the second check needed. For the owner's session to confirm.**

1. **N by price, and what "by price alone" covers.** On this path (n_rule `price`) the whole lot arithmetic is that of the starting sleeve, 42.5 or 125 USD, at the day's price level: the lot count N, and for 'soft' the share of a full lot (a quarter, raised to the minimum x 1.02, never above the full lot). This is the arithmetic of HV2's merge rule, which L2.C's text names ("price levels only, as HV2's merge rule does"), and it equals the table of review-power RI. The lot itself is W / N of the simulated sleeve. An order is not compared with the exchange minimum a second time: in a drawdown the simulated sleeve would fall below it, and N would depend on the sleeve's own value again. In development worlds the other reading (such an order is refused) changes HV1's zero-skill mean by no more than twice its Monte Carlo error, so HV1's condition does not depend on this choice.
2. **The day's price** is the last real close before the day begins, which sets the minimum in force on that day on both paths (section 7, element 3: N uses the state before the bar) and in L2.P's lot table. No order of a day uses that day's own close.
3. **The critical values at 85 and 250 USD** are computed for both lot-count rules, although the decision asks for them on the path by price: the drift cells had no ladders at these sizes, and a kappa needs all 12 cells. Each is centred on its own zero-skill mean. They stand apart from the binding ones (`matched_statistics_at_85_and_250_usd` in `L2C.json`; columns `n_rule` and `size_usd` in the tables). The values that bind stay those at 1,000 USD with N by element 9.
4. **A day with N = 0** is a day on which the lot rule gives no lot at the day's first decision (the sleeve's value at the close before, the day's minimum). The share is printed for the statistic's own ladder and, for HV2 and MV1, for its comparator too.
5. **Days that matter.** A day counts when the difference series that the test uses is at least 2e-5 in absolute value, at every account size (2e-5 is relative to the sleeve; it is one cent at 500 USD). The readings of kappa over the worlds with at least 30 and 60 such days in S1i and in S2 keep the registered centres and use only worlds that have a test (a variance, a gate that closes in both windows).

**Owner's session on D-V12-L2-20 (2026-12-23, 14:59:50 UTC; the full run has not started and no L2.C value exists).** All five readings stand.

- **Reading 1.** The path by price is the arithmetic that L2.C's text names (HV2's merge rule, review-power RI); it is printed beside the construction that batch HV uses and binds only in HV1's owner-proposal condition, which has to hold on both paths.
- **Reading 3.** The values at 85 and 250 USD are readouts under both rules. The values at 1,000 USD with N by element 9 bind.
- **Reading 5.** The threshold of 2e-5 is relative to the sleeve at every size; it will be written that way in the section 16 entry for HV2.

**D-V12-L2-21 (C2, L2.P; added by calibration component C2, 2026-12-23): how the power table is built where the text leaves a choice, and five consequences of the text as written. Fixed before the full run; no L2.P value exists (the smoke run's numbers are in cache/dev/C2/ and are not results). For the owner's session to confirm before the full run.**

*Readings.*

1. **Seeds.** 2.8's table names "arm indices a = the arm's position in its batch" and one seed per family test, but no item number for L2.P. Each arm's worlds therefore use the seed of its own batch: HV (b 5) HV1 a 1, HV2-buy 2, HV2-soft 3, MV1 4; CM (b 6) CMQ 1, CMR 3; TF (b 7) TFR 1, TFB 6; FW (b 9) TWF 3; plus 100 x the world type (PW 1, SR 2, W0 3, HW 4; HW's member noise 9). None of these streams is one of L2.C's. All planted effects of an arm use the same worlds.
2. **S3.** Every power world ends with two synthetic S3 segments of 365 days, one at each σ̄ (which comes first alternates with the world number). "Both computed, the lower power binding" is thus read on the same worlds.
3. **World counts.** 400 per cell for every statistic that needs a minute-level replay (HV1, HV2, MV1, CMQ and CMR on all their world types; TFR and TFB on PW), 1,000 for TFR on HW and TFB on W0. "400 more while the binding power is within 2 SE of 0.5" goes to the arm's cells whose own power is within 2 SE of 0.5, because only these can still bind on the other side of the gate; the rule is applied again after each round, up to 2,000.
4. **SR.** |r| is taken against the last traded price; a minute counts as traded when its volume is above 0; a minute's high and low are the larger and the smaller of its open and its close; the days before 2014 (the volatility's start) are a PW path and are never scored. No rate at effect 0 is computed or printed.
5. **Centring on SR.** Section 3 names PW, W0 and HW cells only. CMQ's differential is therefore not centred on SR (a centre there would be a statistic at δ = 0). CMR is not centred at all, as written. The other forms are readings.
6. **Harvest arms.** μ₀ and κ are L2.C's at 1,000 USD, 0% fee and 2 bp a side, N by element 9. HV2's rule at the 0.25% fee is centred on the zero-skill mean at the primary cost (owner's session, second check of C1). HV2's S3 rule is not applicable in a world without a differing S3 day. A world without a test (no variance, or a gate that stays open in a window) is no pass and stays in the count.
7. **The family at the power gate.** The gate is computed with the whole family in, because nobody has left it yet. For F-SLEEVE it is computed with and without MV1 (MV0 decides later), and the lower power binds. The power in the family that stays after the gate is printed beside and changes no label.
8. **MV1** claims equivalence (δ\* 0), so its row is the power of 'different' at ±2 points a year (section 6); the power of the equivalence claim at small true differences is a reading. Cells in which its two ladders never differ hold no information and are left out; if they never differ in any cell, its power cannot be measured and its label is 'estimate'.
9. **HW.** At δ\* the registered noise construction binds (independent noise per frame, scaled so that the oracle gain is 4.5%). The MDE80 needs a grid of effects and uses the multiplicative plant; the power under that plant at δ\* is printed beside.
10. **Resampling.** 8 resamples per world, pooled over the worlds of a world type (warp speed), as in L2.C with fewer worlds per cell.
11. **TWF** (synthetic until P0-C1): 0.28 fills a day, dispersions 1, 1.25 and 1.5 of the Brier differential, normal and heavy-tailed draws, information by calendar time; the lowest power of the three dispersions under normal draws binds. It decides the label 'forward-descriptive' only.
12. **MDE80** is read from a piecewise linear curve over a fixed grid, each point the smallest power over the arm's cells. Its IR is that of the cell that binds there.

*Consequences of the text as written. Nothing is changed.*

- **(a) HV2 inherits D-V12-L2-18 (a).** Its registered κ comes from worlds in which the two ladders hardly differ. The table prints its power beside with at least 30 and 60 days that matter in each window (at least 2e-5 of the sleeve), for the statistic and κ together.
- **(b) The seen bars of TFB and HV1.** For TFB δ\* is planted as a multiplicative gain, so the pooled t has a ceiling: the mean loss divided by its own standard error. The table prints the ceiling and the median pooled t at δ\* per cell beside the seen bar of 14.57. If the bar is out of reach at δ\*, that is the registered bar's doing, and the arm becomes an estimate. HV1's bar is t_DSR 8.22 raised by its κ; in world cells with a large tracking error, 2 points a year may not reach it either.
- **(c) CMR's hurdle in bp.** δ\* is 0.15 σ_rem, so its size in bp grows with σ̄. The hurdle in bp can bind in the cells at 2.5% a day alone. The table prints δ\* and the MDE80 in bp per event.
- **(d) MV1.** With 2 bp a side and the 0.3% floor its two ladders were identical in every smoke world. If this holds in the full run too, MV1 is an estimate whatever MV0 says.
- **(e) TFR inherits D-V12-L2-18 (e).** Its per-frame mean gain varies more between PW worlds than its own standard error says, so a part of its passes in PW are false ones. The rate at effect 0 is printed for each PW cell and for HW, and the power under Holm with κ beside.

**Owner's session on D-V12-L2-21 (2026-12-23, 15:54:22 UTC; C1's full run has started and has no output yet, no L2.P value exists).** The twelve readings stand, unless the independent check of C2 finds one against the text; then the text binds and the reading is corrected before the run.

- **Reading 3.** More worlds only for cells whose own power is within 2 SE of 0.5: a cell far below 0.5 already decides the label, a cell far above cannot. The table prints the world count of every cell.
- **Reading 7.** With and without MV1, the lower power binding, is the stricter reading.
- **Reading 8.** Leaving out cells in which MV1's two ladders never differ follows the answer to D-V12-L2-18 (d). Those cells are named in the table, so that nobody reads their absence as power.
- **Consequences (a) to (e)** are recorded as they are. An arm that falls below the power gate because of its registered bar or κ becomes an estimate; no bar and no κ is changed for it afterwards.

**Owner's session on the check of C2 (2026-12-23, 16:23:12 UTC; C1's full run is under way without an output, no L2.P value exists).** The check found two serious and seven minor points. Both serious ones are faults of the code against the text (CMR was centred on two world types; a cut of the minimum pass could not finish) and are repaired. Decisions:

- **HV2's two sides.** Each side has its own corrected critical value, as L2.C and section 7 say (the 2.5th and the 97.5th null percentile); the factor of the estimate's side is used, also in batch HV. The larger factor on both sides is a reading. L2.C's program screen uses the larger one, which is stricter there; it stays as it runs.
- **SR** gives the power at δ\* only, as L2.P says. The grid of effects and the MDE80 come from the other world types; this corrects reading 12.
- **A world whose statistic cannot be formed** (a variance of 0, a phase or window without an event) is no pass, stays in the count and is named in the table. Any other value that is not finite stops the run.
- **Consequence (f), CMQ.** On the synthetic worlds the state hardly moves the quantiles, so the differential has almost no noise and the measured power is close to 1. PREREG planned with a dispersion of 0.3 to 0.8 and a power of 0.11 to 1.00. The label follows the registered rule; beside it the table prints the power at dispersions of 0.3, 0.55 and 0.8 and the dispersion that would bring it to 0.5. The label is quoted only together with these readings, and batch CM prints the dispersion of the real data beside its result.

**D-V12-L2-22 (C2, L2.P; added by C2's repair round after its check, 2026-12-23): how the owner's session's decisions on the check are built, the details they leave open, and two more consequences of the text as written. Fixed before the full run; no L2.P value exists (the smoke run's numbers are in cache/dev/C2/ and are not results). For the owner's session to confirm before the full run.**

*Corrections to D-V12-L2-21.*

1. **CMR** (reading 5). The code had centred CMR on PW and W0. Its registered cells, the hurdle in bp, the phase means, the power after the gate and the rule for added worlds now use the statistic as it is. The centred daily average is the reading beside, on PW and W0.
2. **SR** (reading 12). SR is evaluated at δ\* and at no other effect. The grid of effects and the MDE80 come from the arm's other world types, and the arm's row names them. A cell of SR says that no MDE80 is printed. MV1's equivalence reading (effects near 0) is not computed on SR either.
3. **HV2's IR** (reading 12) divides by the tracking error in the gate state that binds, no longer by the mean over the six states.
4. **HV2's κ** (reading 6). The factor of the estimate's side is used, for the arm itself and where it is a companion in the family's Holm test. The larger factor on both sides is a reading beside.

*Details that the decisions leave open.*

5. **Worlds without a test.**
   - A frame world in which one member has a variance of 0 or a phase without an event is no pass for every member of the family, because the family's test needs all members jointly. It is left out of the pooled critical values and stays in every count.
   - A window (S1i, S2 or an S3 segment) without an event concerns CMR alone, the only family without a value on every day. Only that member does not pass; for an S3 segment, only at its σ̄.
   - HV2 has no test in a gate state whose gate never closes in S1i or S2.
   - The table names these worlds by number per arm, cell and gate state, and the arm's row names every cell in which they are more than 1%.
   - Any other value that is not finite stops the run at the unit that holds it, not at the end.
6. **After a cut of the minimum pass** (L2.B, rule (b)).
   - No added worlds start for any arm.
   - An arm short of its minimum is judged on PW alone. Its distance from 0.5 is measured with the SE that a rate of 0.5 has, because a rate of 0 or 1 over a few worlds shows no error.
   - If a PW cell has no world at all, the arm is an estimate, because the smallest power over the grid is not known. An arm without any world is an estimate too; TWF stays 'forward-descriptive'.
   - Every arm and cell that a cut left out has a row that says so. K9 accepts such a row only beside the recorded cut.
7. **Budget.** The runner writes the CPU time that each start has really used, its running workers included, to `spent.json` every ten seconds. The 30 core-hours are compared with the sum over all starts. This replaces the estimated cost of a lost unit by its measured one; at most the last ten seconds before a kill are missing.
8. **CMQ at the planning dispersions** (consequence (f)). The noise of the differential is multiplied by one factor per cell, so that the cell's mean dispersion is the target. Rule, worlds and n stay the same. The readings use PW and W0 (PW alone after a cut), whose cells are centred. SR is left out: it has no centre, and the factor would also scale a mean that nobody may look at. The dispersion with power 0.5 is read on the line through 24 dispersions from 0.025 to 4.

*Consequences of the text as written. Nothing is changed.*

- **(g) CMR's power contains its lean.** On PW and W0 the daily average that the in-sample run computes leans towards the predicted side at effect 0 (consequence (c) of D-V12-L2-18). Without centring, this lean helps to pass, so CMR's power is higher and its MDE80 smaller than those of the centred reading. The table prints the mean and the pass rate at effect 0 for every cell of PW and W0. CMR's label should be quoted together with the centred reading.
- **(h) HV1's and HV2's power has a ceiling.** In a falling market a ladder often stays fully invested and never differs from its matched twin. Such a world has no test and is no pass at any effect, so the power of a cell can never exceed the share of its worlds that have a test. In the smoke worlds this share was below one half in the PW cells with a drift of -40% a year. If the full run shows the same, HV1 and HV2 are estimates for this reason alone, whatever their bars and κ are, and their MDE80 is 'not reached on the grid'. The table prints the share for every cell; for HV1, power divided by that share is the power among the worlds with a test.

**Owner's session on D-V12-L2-22 (2026-12-23, 17:35:13 UTC; C1's full run is under way without an output, no L2.P value exists).** The four corrections and the four details stand, unless the second check of C2 finds one against the text.

- **Detail 6.** An arm with a PW cell without a world is an estimate: the smallest power over the grid is then not known.
- **Detail 7.** Measured CPU time replaces the estimated cost that the decision asked for; it is the better count.
- **(g) CMR.** The label follows the registered statistic. Wherever it is quoted, the power of the centred reading stands beside it, and the text says that a part of the registered power is the statistic's own lean.
- **(h) HV1 and HV2.** The rule is not changed: a world in which ladder and twin never differ is no pass, and the minimum over the listed worlds binds. This is known before the run, so it is no ground for a different world set, a different label or a lower bar afterwards. If the two arms become estimates for this reason, L2's report says so in one sentence, with the share of worlds that have a test and the power among them. An estimate is still run once and printed with its interval; it cannot be called a pass.

**Owner's session on the second check of C2 (2026-12-23, 18:19:16 UTC; C1's full run is under way without an output, no L2.P value exists).** The check passed, with six minor points, all settled before the run:

- A frame world without a test is named for every member of its family (detail 5), and the acceptance check of the table accepts it.
- Rounds of added worlds go on until no cell asks for more; only the cap of 2,000 and the budget rules end them.
- The IR of a harvest cell uses the tracking error over its worlds that have a test; the mean over all worlds is printed beside it. No label uses either.
- **Reading, HV2's cost rule.** The rule at the 0.25% fee is written for buy and soft only. In Holm's family the two HV2 arms therefore stand at 0.25%, HV1 and MV1 at their primary cost. Batch HV does the same.
- **Consequence (i), TFR on HW.** The registered noise is scaled so that the oracle gain over the five frames together is 4.5%. Per frame, and against benchmark (a)'s loss, much less than δ\* is planted, at 1h almost nothing, so TFR's power on HW will be low and will probably bind. World set, noise and label rule stay as registered; the table prints the realised gain per frame beside the power.

**D-V12-L2-23 (C3, L2.N and L2.F; added by calibration component C3, 2026-12-23): how the null, the boundaries and the forward-plan machinery are built where the text leaves a choice, and five consequences of the text as written. Fixed before the full run; no L2.N or L2.F value exists (the smoke run's numbers are in cache/dev/C3/ and are not results). For the owner's session to confirm before the full run.**

*Readings, L2.N.*

1. **World types.** Ten zero-inflated types decide: the block sign-flip of the paired days on D5's three pairs (blocks of the stationary bootstrap at D5's block lengths, one random sign per block); D5's synthetic correlated worlds at correlation 0.3, 0.6 and 0.9; four parametric on/off worlds (57% or 70% zero days, episodes of 10 or 42 days). D5's four dense worlds (iid, t(3), GARCH, AR(1)) are printed beside and never decide, because the text says "zero-inflated worlds".
2. **Which worlds decide.** The first 2,000 worlds of each type decide the size and the factor. The next 8,000 serve the re-tests at D5's 10,000 runs, and show how the boundaries do on worlds that did not set them. L2.F uses its own seeds.
3. **One common factor per alpha.** The levels are the slots' 0.05 and 0.0125, HVG's 0.025, and 0.0375, 0.05/3 and 0.01875, which recycling in the sources pool needs. The factor multiplies all 26 boundaries, is rounded up to six decimals, and is raised where needed so that a smaller alpha never has a lower boundary.
4. **The re-tests keep D5's own rules**: its Monte Carlo band around 0.05 at the number of runs, its simultaneous bands per look, its paired standard errors. Only the null is new: D5's three bootstraps are replaced by the three sign-flip and the three correlated worlds. D5.1 and D5.4 are read at L2.N's final boundaries. The verdicts at the nominal boundaries and by point estimates stand beside.
5. **D5.5's rule also fails a boundary that is too conservative**, because its band per look has a lower side. "Size alone" and "no look above its band" are printed beside its verdict.
6. **When another method is better.** "Keeps size better in every world" means less excess over alpha in every zero-inflated type, over all worlds. If no type has an excess, nothing can be better. Methods that are nowhere worse and somewhere better are printed, without a switch.
7. **The volatility day of the calendar floor.** Section 3's input list holds no real volatility series for L2.N. The first top-decile volatility day therefore comes from the parametric volatility cascade of L2.P's world HW, on the same worlds.

*Readings, L2.F.*

8. **Two scales of the IR.** The text's planned IR is half the in-sample effect "on the long-run scale". That is the mean over the planted series' own long-run SD, as in D5b. A proportional effect also raises that SD, so the simulation runs on a grid of the mean over the null's long-run SD, and both scales are printed.
9. **e-LOND.** Initial wealth 0.05. The weights are constant and proportional to the slots' alphas: 0.45 for HV1-M, 0.1125 for each source slot, and 0.10 together for the slot-holding records of later files. The e-value is the record's Wang-Ramdas e-process at the look itself, never its running maximum. A promotion needs the boundary and e-LOND's bar at the same look. With no earlier promotion the bar is e >= 44.4 for HV1-M and e >= 177.8 for a source.
10. **Recycling.** After r promotions in a pool with m made records, each of the others tests at slot alpha x m / (m - r) from that look on. Every made record counts in m, whatever its label. The share of a slot that no record holds stays unspent.
11. **Look 3.** Planned IR x planned sigma / measured sigma is compared with the slot's threshold; sigma^2 is the mean of d^2 over days 1 to 84. With fewer than 28 non-zero days the label stays. TWF's power is computed again at the measured dispersion and order rate.
12. **The return harm bound** applies to money records only, because "1 point a year" has no meaning for a loss differential. Its critical value is the simulated fixed-b value of L2-13 (about 1.842); V0.11's polynomial value 1.8663 is printed beside.
13. **TWF's test** is the fixed-b t over its orders against the final 0.0125 boundaries at the calendar looks, with at least 20 orders.
14. **A start between two grid dates.** The record gets D5's boundaries for its own look days, times L2.N's factor. A look before day 14 is left out; no promotion is possible before day 196 in any case.
15. **Order of the runs.** C3 reads no output of C1 or C2. The limit of 3 worker processes is the only reason to wait for them.

*Consequences of the text as written. Nothing is changed.*

- **(a) The thresholds are out of reach in several world types.** Because c must stay below 1, a proportional effect has a largest IR on the long-run scale. In the smoke run it was about 1.6 to 2.2 in eight of the ten types and up to 3.5 with short episodes. A planned IR of 1.84 or 2.35 cannot be simulated above that. The table says "not reachable" there and prints the power at the same effect in null SDs beside. A real record is not bound by this ceiling, but a zero-inflated one whose effect is proportional will rarely reach a planned IR of 2.35.
- **(b) e-LOND costs much power that the thresholds do not contain.** The registered thresholds are the MDE80 of the test without e-LOND. In the smoke run e-LOND took about half of a source's power at a mean of 3 null SDs on the resampled worlds, and less on the parametric ones. The tables print every power both ways. The label follows the threshold, as 2.10 says.
- **(c) TWF will practically never be promoted.** At the planned effects its power was below 0.8 even without e-LOND, so it is forward-descriptive, as 2.10 expects.
- **(d) Look 3 is noisy.** In the zero-inflated types about a fifth to seven tenths of the smoke worlds had fewer than 28 non-zero days by day 84, and the measured sigma of the others spread widely. A record near its threshold can change its label by chance. The size does not change, because every slot's alpha is reserved.
- **(e) The V7 pair has days with differences of dust size and one sign** (interest alone). After a sign-flip they give a very high early t and false harm kills near 5%, the highest of the zero-inflated types. The type stays in the null, because it is one of D5's pairs; it may set the factor.

**Owner's session on D-V12-L2-23 (2026-12-23, 18:46:59 UTC; no value of L2.N or L2.F exists).** The fifteen readings stand, unless the independent check of C3 finds one against the text; then the text binds and the reading is corrected before the run.

- **Reading 1.** The four parametric on/off types are an addition to the two nulls that the text names. Letting them decide can only raise the common factor, so it is the stricter side. The dense types stay beside: if one of them passes too often at the final boundaries, L2N.json says so in a sentence of its own, because a record whose series is dense (a loss differential of a forecast) resembles them more than a zero-inflated type.
- **Reading 9.** The weight of the j-th slot-holding record of a later file is 0.10 / (j (j + 1)), as the code has it; the weights never sum above 1. The count R in e-LOND's bar holds promotions made before that look in calendar time, whichever pool they are in.
- **Reading 10** is allowed because the levels of a pool never sum above its alpha: (m - r) records at slot alpha x m / (m - r).
- **Reading 15.** C3 may run beside another component if at most the machine's four cores are asked for; it reads nothing of theirs.
- **Consequences (a) to (e)** are recorded as they are. The label follows the registered threshold. Where a plan is quoted, its power with e-LOND stands beside it, because that is the power of the rule that will be used.

**Owner's session on the check of C3 (2026-12-23, 19:04:03 UTC; no value of L2.N or L2.F exists).** Two serious and five minor points. Both serious ones are my answers to D-V12-L2-23 that the finished code did not follow yet (the sentence on dense types; R counted before the look), and are repaired before the run. Decisions:

- **Departure from sections 2.10 and 12: the return harm bound.** The text gives every record "the harm e-process (O1) and the return harm bound, never split". The bound is written as -1 point a year. A source record scores a loss differential, which has no points a year, so the bound cannot be formed for it and applies to money records only. The harm e-process with its kill at 20 applies to every record. The upper 95% bound of a source's loss differential is printed at each look, without a consequence.
- **Look 3** reads the mean of d^2 and the number of non-zero days, never the mean of d or its sign.
- **TWF.** Its label comes only from the power of the full rule on its orders, with the volatility-day floor and the harm kill in it; the planned-IR thresholds refuse it.
- **e-LOND's bound** on false discoveries holds when every record's e-process is valid in the joint filtration of all records, because the look at which a record stops depends on the others. L2F.json says so.

**D-V12-L2-24 (C3, L2.N and L2.F; added by C3's fix round after its check, 2026-12-23): how the owner's session's decisions on the check are built, and the details they leave open. Fixed before the full run; no L2.N or L2.F value exists (the smoke run's numbers are in cache/dev/C3/ and are not results). For the owner's session to confirm before the full run.**

1. **The sentence on dense types** (reading 1). It is always written, in `L2N.json`, `L2F.json` and `DONE.json`: also when no dense type passes too often, and when a cut leaves one without worlds. "Too often" is the text's own rule for a type, a point estimate above α at the final boundaries, here over every world of the run (10,000 per type), at each of the six levels. Whether the rate is more than 2 SE above α stands beside. The common factor that the dense types would have needed is printed and never used.
2. **R in e-LOND's bar** (reading 9) is taken once before a look and stays fixed while that look is read again after a promotion. The level freed by recycling (reading 10) still counts at the same look.
3. **The return harm bound** is in the rule of every record that is scored on a return difference. That is HV1-M and also the money records without a slot (HVG, HV1-F, SL-F, GB-F, CML-F, MV1-F, CP-F), because the reason for the departure, a loss without points a year, does not hold for them. The plan code had left it out for records without a slot. A plan made without the record's tracking SD in points a year says that the bound is not in it. `L2F.json` prints the power with the bound at six tracking SDs for HV1-M and HVG.
4. **TWF.** The volatility day of its floor comes from the parametric cascade that the other world types use (reading 7). The harm e-process counts orders (one order is one observation, prior constant 100 as for the days) and is read every day from day 28 on. A look with fewer than 20 orders has no test. The power without the volatility day and the kill is printed beside; in development worlds the two differed by little at the planned effects.
5. **Worker processes.** `C3_WORKERS=1` or `2` in front of the start command asks for fewer than 3 workers, so that C3 can run beside another component within four cores (reading 15). No output depends on it.

**One point for batch FW, before the first record is hashed; no output of C3 depends on it.** The decision of 19:04:03 UTC prints the upper 95% bound of a source's loss differential at each look. Section 2.10's output discipline shows only pass, fail or futile and a coarse bin on each date, and the bound together with the bin gives the mean away, also at look 3, whose rule must not know it. `L2F.json` therefore repeats the decision and adds that when anybody sees the bound follows 2.10. If it may be shown only after the verdict, FW stores it and prints it then.

**Owner's session on D-V12-L2-24 (2026-12-23, 19:22:39 UTC; no value of L2.N or L2.F exists).** The five points stand, unless the second check of C3 finds one against the text.

- **Point 3** goes beyond my decision and is right: the bound applies to every record that is scored in money, with or without a slot.
- **Correction of my own decision on the upper 95% bound of a source record.** I wrote that it is printed at each look. Together with the coarse bin it would give away the mean, which section 2.10 keeps closed. The bound is stored at each look and shown to nobody before the record has its verdict. L2F.json's sentence, that 2.10 decides when anybody sees it, says the same.
