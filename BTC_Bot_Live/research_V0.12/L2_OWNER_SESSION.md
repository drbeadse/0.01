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
