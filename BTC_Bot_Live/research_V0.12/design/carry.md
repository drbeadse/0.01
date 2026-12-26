# research_V0.12 design note: what PREREG-2 must repair or settle before any new test runs (carry-over from V0.11)

Written 2026-12-22, **after the V0.11 results were seen** (research_V0.11/RESULTS.md, assembled 2026-12-22 01:39 UTC, read in full in sections 1 and 4-7 and per batch in section 2; batch files under research_V0.11/out/). This is a design input for PREREG-2 (V0.12), not a pre-registration: it registers no trial, selects no arm and changes no V0.11 file.

What was computed for this note (all light, all outside any market outcome):
- arithmetic on numbers printed or stored in V0.11 files (marked **computed here**);
- a synthetic reproduction of three lib_stats defects and of the pandas index unit (synthetic series only; script kept in the session scratchpad, not in the repository);
- the stored SPA statistics T of the three batches that used `lib_stats.spa` uncorrected (out/B3/B3.json, out/B6/B6.json, out/B10/B10.json; numbers already written there);
- data spans of the store tables (first and last day, row counts) and `tf28.n_eff` from window lengths (dates only).
No return, score or statistic was computed on market data; no S3 or forward-vault day was read.

Citations: "R" = research_V0.11/RESULTS.md, "P" = research_V0.11/PREREG.md, "out/X" = research_V0.11/out/X/RESULTS_X.md; section numbers as in those files.

---

## 0. The recommendations in brief

1. **Run a library repair batch "L2" before any V0.12 batch** (section 2): seven fixes named in R 6.3, thirteen further items (nine found in the batch deviations, four that V0.12 needs: a fresh `app/` snapshot, a git-free PREREG check, register seeding, a tf28 frame loader), and four systemic fixes (one time-unit helper with a lint, a dust and zero-variance convention, acceptance tests that check units and time stamps, a download cache inside research_V0.12/). Each fix has an acceptance test; L2 also seeds the V0.12 register with a byte copy of the V0.11 register so that every re-test counts in the same register.
2. **Audit result (computed here): no V0.11 verdict rests on a defective library function.** The one stored SPA gate computed on the defective branch (B3's internal F-RISK gate in S1, T = 0, printed p 0.5372, correct p 1) was superseded by B4's corrected family run; every other uncorrected SPA gate had T > 0, where the defect is immaterial.
3. **Fix every reading in advance** (section 3): eight global conventions (sidedness, fee level, span, reference, phase, construction, non-positive baselines, exhaustive outcome branches) and an item-by-item reading for R 6.1 items 1-7. A reading adopted after a V0.11 outcome never changes a V0.11 verdict; it binds only new trials and new data.
4. **Four items need an owner or architect decision before any vault record is hashed**: the harm e-process (recommend Wang-Ramdas, 2.10's pre-registered fallback), the B7.5-4h source endpoint (recommend the pooled four-phase interval score), the D10.4 band-2 reference (recommend the three-source median), and the D4.3-a mark reading (recommend "realized"; the arm fails under either reading).
5. **Replace "share of S1's gain"** (B6.3-B6.5, D4.1, D4.2) by a well-posed two-step rule (section 4): a gate on a positive reference gain over the whole pre-S3 short-leg span 2020-01-01..2025-12-08, then absolute friction in CAGR points with the charter's 1-point margin; when the gate fails the outcome is the defined "not applicable: no gain to keep", not "undecidable".
6. **Data access** (section 5): the CEX.IO 403 is the site's filter refusing the research client's default identity, not a missing host (fix in `lib.dl`, needs the owner's approval); request `arxiv.org` and `export.arxiv.org` for papers; replace the recollected Kiefer-Vogelsang polynomial by simulated critical values; start forward collection of OKX funding now (92-day window, alarm at 45 days) and identify the host of OKX's historical files; settle the Coin Metrics gap (feed empty since 2026-05-24) on the owner's machine before any on-chain or full-V7ns work.
7. **Most V0.11 fails are final** (section 6): every powered fail, every fail whose point estimates contradict the claim in both windows, every non-replication, every significantly harmful result and every redundancy drop. A short list may be **retried with a redesign** (D14.4 (b), D3.2, the short-leg friction rules, the D5 boundary machinery); a longer list is **forward-only** (crash flags, the holiday term, the fast-vs-slow trend decay, B7.5-4h, fill models). B3.3 (uptrend dip-buys) is final as stated: gating lowered the sleeves' excess at the measured fee in both windows in all four arms.
8. **Every re-test is a new trial in the same family** of the same register, keyed as in P 2.9, labelled `retest_of`, carrying the "seen" bar t >= 3.8 of P 2.8, and its family's DSR N includes all V0.11 keys (F-RISK 77, F-SLEEVE 37, F-VOL 58, F-DIST 65, ...; R 1.6). A 28-frame search is also a re-test of the BACKFILL line `frames28` (n = 28).
9. **Re-testing under V0.11's gate stack is pointless** (computed here, normal approximation): an effect whose expected pooled t is 5 passes "t >= 3.8 in each of S1 and S2" with probability 0.109, against 0.885 for one pooled test at 3.8. D6.4 measured the stack's power at IR 1.0 as 0.089 (R 1.1). The redesigned gate belongs to PREREG-2's method sections, but no re-test should run before it exists.
10. **Attach to the forward vault without touching it** (section 7): PREREG-2 never re-makes `vault_2026` or `vault_2026_B7_5-4h`; its own records are new names with their own hash, start day, D5b-type plan and e-LOND control at the program level (P 2.10); bot-side forward comparisons (the harvest gate trio, the move-policy shadow log, the planned twins) are never read for in-sample selection.

---

## 1. Text PREREG-2's header must carry

Suggested wording (to be adapted, not weakened):

> **This pre-registration was designed after the results of research_V0.11 were seen** (research_V0.11/RESULTS.md, assembled 2026-12-22). Its authors know every V0.11 verdict, effect size and reading-dependent flag, and the windows S1 (2014-01-01..2021-12-31) and S2 (2022-01-01..2025-12-08) have now been used by V0.06, the core-shape gate, V0.11 and this program; S3 (2025-12-09..2026-12-08) has been opened 33 times (4 BACKFILL openings + 29 by V0.11). Nothing in this file is confirmatory on those windows. **Every test here of a hypothesis that V0.11 tested (same hypothesis id, a merged id, or the same mechanism with any parameter, span, reading or construction changed) is a new trial**, registered before it runs in research_V0.12/out/trials.jsonl, which starts as a byte copy of research_V0.11/out/trials.jsonl (SHA-256 pinned), under the V0.11 family of the original arm, with `retest_of` naming the V0.11 arm; it counts once more in that family's N, and the V0.11 trial stays counted (`app/trials.py` count() semantics: one count per distinct key; a rerun under the same key is registered again as a variant). No V0.11 verdict changes because of any reading or result in this file. Only the forward vault (L3) and an approved real ramp (L4) confirm.

PREREG-2 should also state, per entry, which V0.11 arms it re-tests and the family N it inherits (Appendix B).

---

## 2. Batch L2: repair the shared library before any V0.12 batch

### 2.1 Rules for L2

- **Outcome-free.** L2 runs unit tests on synthetic series and fixtures, and identity checks between two code paths on stored V0.11 artefacts (cached downloads, corrected copies, stored JSON). Identity checks print booleans, counts and maximum differences only, never a return, score or test statistic of market data (the same discipline as V0.11's A1-A10, R 2.1).
- **Where.** `research_V0.12/lib.py`, `lib_stats.py`, `lib_engine.py`, `lib_power.py` start as copies of the V0.11 files (hashes recorded in `research_V0.12/out/lib_provenance.csv`); research_V0.11/ is never edited. Every fix carries a comment naming the V0.11 deviation that found it.
- **Snapshot.** A fresh `app/` snapshot under `research_V0.12/cache/app_snapshot/` with hashes in `research_V0.12/out/app_snapshot.sha256` (A8 analogue). **Computed here:** `app/trials.py` has changed since V0.11's snapshot (SHA-256 prefix 617a975b72f5b565 in research_V0.11/out/app_snapshot.sha256, 972b85328e97cd22 now: it gained `begin_run`, `check_prereg` and `prereg_id`); `histstore.py`, `tf28.py`, `magnitude.py`, `execlearn.py` and `replayvenue.py` are unchanged. Add `minmove.py` and `hvgate.py` to the snapshot if any V0.12 entry simulates the move policy or the harvest gate.
- **No git.** Research scripts run no git command (P 2.13). `app/trials.begin_run` calls `check_prereg`, whose default `_git_committed` spawns `git ls-files` and `git status`; V0.12 scripts must pass `committed=` a function that checks the pinned hash `research_V0.12/out/prereg.sha256` only (the `_pinned_ok` logic of `app/trials.py`).
- **Versions.** Write the package versions to `research_V0.12/out/env.json` (observed here: pandas 3.0.5, numpy 2.5.3, scipy 1.18.1, scikit-learn 1.9.1). Every V0.12 batch asserts them or reruns L2.
- **Regression.** L2 reruns V0.11's acceptance checks A1-A10 under the fixed library; all must still pass.
- **Counting.** L2's runs are infrastructure keys (no family); a fix that later changes a result reruns every affected arm as counted variants (P 2.14).

### 2.2 The seven defects of R 6.3

| id | defect and where it was found | V0.11 users and effect | fix | acceptance test |
|---|---|---|---|---|
| L2-1 | `lib.split_assets` takes the median step as median(diff(index.asi8)) / 86400e9 (nanoseconds assumed); under pandas 3 the kline index is in milliseconds, the step is 1e-06 days, every row counts as a gap, and any daily move above 90% starts a new asset id (TRXUSDT, 2024-12-03, +96%) (out/B1 D-B1-16; out/B10 D-B10-3) | B1 (fixed by `split_assets_b1`, B1.1 and B1.4 rerun, counted), B10 (`split_assets_b10`), B2 (checked: no effect, D-B2-15), B4 (`b4_core.b43_checks`, a kill-only check for a B4.3 survivor; B4.3 failed, so no verdict depends on it) | step = median gap in days from Timedelta seconds (as `split_assets_b1`) | (a) a synthetic daily frame with one +96% day and no gap, built with index units s, ms, us and ns: one asset id in all four; (b) a 30-day gap starts a new id; (c) a 2-day gap with a +95% move starts a new id; (d) on the cached klines of B1's alts and B10's universe, the asset ids of the fixed `lib.split_assets` equal those of `split_assets_b1` and `split_assets_b10` (booleans only) |
| L2-2 | `lib.cex_quotes` computes `stale_min` from index.asi8 // 60e9; the quote index is datetime64[s] under pandas 3, so staleness is 0 on every row (out/D3 D-D3-9); it also raises on a range with no quotes (iloc on an empty frame; out/D9 D-D9-10) | D3.4 only (fixed by `b_D3_fix1.stale_minutes`, rerun, counted, verdicts unchanged); B5 computed its own staleness; D10 used its own stale rule | staleness = (index − index at the last change of either side) / 1 minute, from Timedelta; an empty range returns an empty frame with the columns | (a) synthetic quotes with known change times at s, ms and ns units give the exact staleness; (b) on the stored quotes, row-by-row equality with `b_D3_fix1.stale_minutes`, and the counts D3 printed: maximum 322 minutes, 0.89% of minutes stale for >= 15 minutes (out/D3, fix round 1); (c) a range before 2024-09-30 returns an empty frame without an exception |
| L2-3 | `lib.replay_book` stamps t = index.asi8 // 10**9 + 60; with a seconds index every row gets t = 61 (out/D9 D-D9-10; out/D10 D-D10-12) | D9 and D10 (corrected copies `replay_book_d9`, `replay_book_d10`); D8 used the index directly (`b_D8.Minutes` converts with `as_unit('s')`), unaffected; batch L's A10 passed because it compared prices only | t = index.as_unit('s').asi8 + 60 for book and trade rows; quote-less days fall back to the Bitstamp pad without raising | (a) t strictly increasing and t − 60 equal to the minute's epoch second on every row; (b) rows equal to `replay_book_d9` and `replay_book_d10` on a pinned day; (c) the same output with the minute index cast to s, ms, us, ns; (d) A10 kept, plus A10b: on the pinned day the replay venue's fill times differ from the send times by whole minutes (not all at t = 61) |
| L2-4 | `lib_stats.stepm` gives a member whose d_t is identically 0 the t-value 0/0 = NaN; its column is skipped by nanmax, its step gives pk = 0 and it inherits the running maximum as its adjusted p (out/B6 D-B6-16: B6.2-Q in S2 printed 0.0938) | B6 (fixed in the report; Holm, the primary, already 1.000) | members with zero bootstrap SE, or with every abs(d_t) below the dust level (2.4), are marked `constant`: t undefined, adjusted p = 1, and they leave every step-down maximum | (a) **computed here** on a synthetic family (600 days, one member identically 0): before the fix its adjusted p is 0.922, the running maximum; after the fix it must be 1, and the other members' adjusted p must equal a run without it, bit for bit, at the same seed; (b) B6 regression: B6.2-Q S2 gives p = 1 and the other cells equal `b6_fix1.stepm_fix` |
| L2-5 | `lib_stats.spa` returns P*(T* > T) with T floored at 0; when no member beats its benchmark (T = 0) the p-value is arbitrary and can be 0, which reads as a passed gate (out/B4 D-B4-8; out/B8 D-B8-16) | B4 (`spa_p`) and B8 (`spa_fixed`) corrected locally; B3, B6 and B10 used lib's function (see the audit in 2.5) | p = P*(T* >= T); if T <= 0, then p = p_lower = p_upper = 1 | (a) **computed here** on a synthetic all-worse family (3 members, 600 days): before the fix p 0.0, p_lower 0.0, p_upper 0.881; after the fix 1, 1, 1; (b) on a family with a planted positive member, p equals the old function's (ties have probability 0 when T > 0); (c) `b4_core.spa_p` and `b8_addons.spa_fixed` equal the fixed function on synthetic input |
| L2-6 | `lib_stats.DDM` starts its checks at n >= 30; river checks only for n > 30 (out/D6 D-D6-8) | D6.6 only (river transcription in `b_D6.py`) | no check while n <= warm_start | (a) on D6's six validation streams the alarm counts are [1, 3, 0, 1, 1, 3], equal to the river transcription (lib gave [0, 3, 0, 1, 1, 3]; out/D6 validation line); (b) a constructed stream whose drift condition first holds at n = 30 raises no alarm there |
| L2-7 | `lib.dl` sends urllib's default client identity; www.okx.com refused it (HTTP 403) for the lending history and trade.cex.io's filter refused it for the trade prints and the pair list (out/B6 D-B6-10; out/B5 D-B5-1; out/B10 U2) | B6 (corrected copy `dl_b6` with a generic identity); B5 (prints not run); B10 (U2 not run: a corrected copy was refused by the session's permission system) | per-host request profile: a fixed generic research-client User-Agent (no personal or account detail), `Accept: application/json`, the same allow-list, cache, budget and log line (with the profile id); on 403 or 429 one backoff retry, then "refused" is recorded and nothing is substituted (P 2.1) | (a) a local fixture server on 127.0.0.1 records the headers: the generic identity, no cookie, a JSON content type only on POST; (b) a disallowed host raises before any socket opens; (c) a cached file triggers no request; (d) `okx_lending` parses B6's stored history identically (equality with `cache/b6_okx_lending.csv`); (e) after the owner's approval, one logged smoke page per allowed host (bytes and SHA-256 only). **Needs the owner's approval**: it changes how the research client presents itself to outside hosts |

### 2.3 Further items: defects found in the batch deviations (not listed in R 6.3) and what V0.12 needs

| id | defect (source) | fix | acceptance test |
|---|---|---|---|
| L2-8 | `lib_stats.corp` runs PAV in sorted order without pooling ties, so the recalibrated forecast is not a function of p (out/B7 D-B7-3) | pool ties before PAV (Dimitriadis-Gneiting-Jordan 2021), as `b7_forecasts.corp_pooled` | equal forecasts get equal recalibrated values; equality with `corp_pooled` on synthetic three-valued forecasts |
| L2-9 | `lib_stats.logistic_fit` is an unsafeguarded Newton iteration; B7.6's walk-forward logistic diverged on a nearly collinear design (coefficients of order 1e11) (out/B7 D-B7-12) | minimum-norm step, likelihood line search, cold-start fallback (B7's fix) | a synthetic collinear design converges with finite coefficients and a non-decreasing log-likelihood; on a well-conditioned design the result equals the old fit within 1e-8 (`calib_slope` depends on it) |
| L2-10 | `lib_stats.ledoit_wolf_sharpe` floors its block at 5 days; P 2.8 floors the mean block at 10 (out/B4 D-B4-15) | floor 10 | block = max(10, Politis-White) on synthetic iid input |
| L2-11 | zero-variance and dust conventions differ by batch: `lib_stats.sharpe` returns NaN for a constant series (b_D12's copy did the same, D-D12-7, counted rerun); `lib.fixedb_t` divides by 1e-300 (out/D5 D-D5-4); float-noise differences of 1e-16 to 1e-21 produce t-values from rounding (out/D5 D-D5-3; B3 finding 5) | one convention in lib: abs(d) < 1e-12 is 0 in every loss differential; a constant series has Sharpe 0 and a difference of two identical series is `constant` (t undefined, p = 1); a variance estimate <= 1e-18 gives t = 0, flagged | synthetic constant, near-constant and identical series |
| L2-12 | `lib.T` raises on a tz-aware Timestamp (out/D2 D-D2-10, aborted attempt); `lib_engine.monthly_deposits` raised on a tz-aware end date (out/D10 D-D10-15) | accept both, normalize to UTC | tz-naive and tz-aware inputs give the same Timestamp and the same deposit dates |
| L2-13 | the Kiefer-Vogelsang Bartlett polynomial was written from recollection (the 99% row was wrong once); the paper could not be read (out/L D-L4; R 6.2) | primary critical values = simulated fixed-b limits (`lib_stats.fixedb_cv_sim`, cached with seed and repetitions); the polynomial printed beside | the cached 95% value at b = 0.1 reproduced within its Monte Carlo SE; the known maximum difference to the polynomial (0.023, out/L A4) printed |
| L2-14 | the minimum-order rule is ambiguous: P 2.6 says the "fixed 0.00026 BTC lot with a 10 USD floor" is the default at 1,000 USD, while `lib_engine`'s 'fixed' rule is a flat 10 USD minimum (out/B10 D-B10-24) | two named rules, `min10` (the frozen engine's flat 10 USD) and `cexmin` (max(10 USD, 0.00026 BTC x price)); PREREG-2 names one per account size | A2 with `min10` reproduces CAGR 71.44% and MaxDD -65.51% (out/L A2); `cexmin` reproduces A2's 85 USD correlation 1.000000 |
| L2-15 | benchmark paths at 85 and 250 USD start in 2014, so in S2 they describe a grown account and the price-dependent minimum hardly binds (out/L D-L18); D14.4 (b)'s books compound from 2014 and never meet today's minimum (R 2.26 flag) | `bench(capital, start)` with a fresh start per window, and a capped-account construction (capital reset to the stated size at each window or year start, the excess set aside) | the window-start benchmark equals a fresh engine run (A1-type identity); the capped account equals the uncapped one while it is below the cap |
| L2-16 | `app/trials.py` changed after V0.11's snapshot (computed here, 2.1) | fresh snapshot | A8 analogue on the new snapshot |
| L2-17 | `begin_run`'s default PREREG check runs git (2.1) | V0.12 scripts pass `committed=` the pinned-hash check | a unit test that patches `subprocess.run` to raise and shows that `begin_run` with the pinned check never calls it |
| L2-18 | the V0.12 register must count V0.11's trials (task requirement; P 2.9) | `research_V0.12/out/trials.jsonl` starts as a byte copy of `research_V0.11/out/trials.jsonl`, SHA-256 in `research_V0.12/out/v011_register.sha256`; V0.12 only appends | `Trials.count()` over the copy gives 678 distinct keys on 1,493 lines, and the per-family keys of R 1.6 (F-CRASH 31, F-SLEEVE 36, F-RISK 75, F-FALLBACK 68, F-CORECLAIM 12, F-EXEC 17, F-SHORT 2, F-VOL 49, F-DIST 63, F-MULTI 11, descriptive 6, deterministic 250, vault_2025 29, infrastructure 29) |
| L2-19 | V0.11's acceptance check A10 passed with every replay row stamped t = 61 because it compared prices only (test_lib.A10) | every acceptance test of a time-indexed function checks time stamps and units, not only values | A10b (L2-3); a meta-check that each time-indexed lib function has a unit test at four index resolutions |
| L2-20 | the 28-frame candles: P 2.1 lists `Store.frame(name)` for the 27 derived frames, but no lib loader builds frames through `tf28.resample` and checks the merge identity | `lib.frame28(name, day0, day1)` from `Store.m1` through the snapshot's `tf28.resample`, with `tf28.n_eff` and `sample_verdict` printed for each window | bit equality with `Store.frame` on the stored frames and `merge(resample(m, child), parent) == resample(m, parent)` for every nesting pair on a synthetic minute series (the identity `tf28` itself documents) |

### 2.4 Systemic fixes

- **One time-unit helper.** Every conversion of a DatetimeIndex to integers goes through one function (`epoch_s(idx) = idx.as_unit('s').asi8`, and epoch minutes from it). A lint test fails if any lib file contains `.asi8`, `// 10 **`, `60_000_000_000`, `86400e9` or `86_400_000_000_000` outside that helper. **Computed here:** under pandas 3.0.5, `pd.to_datetime(..., unit='s', utc=True)` gives `datetime64[s, UTC]`, so asi8 holds seconds and asi8 // 60e9 is 0 for every timestamp in the data (60e9 seconds is about 1,900 years); this single unit assumption is behind L2-1, L2-2 and L2-3.
- **Dust and zero-variance convention** (L2-11), applied in every guarded statistic.
- **Units in acceptance tests** (L2-19).
- **Downloads cache under `research_V0.12/cache/`** (gitignored), not under a session scratch folder (V0.11 deviated, out/L D-L1); a cleanup cannot then delete a cached input.

### 2.5 Audit: did any V0.11 verdict rest on a defective function? (computed here)

| function | users without a corrected copy | effect on a verdict |
|---|---|---|
| `split_assets` | B4's survivor-only cross-asset check; B9 (BTCUSDT only) | none: B4.3 failed before any survivor check; B9's BTC series not audited here, covered by L2-1 (d) |
| `cex_quotes` staleness | none after D3's fix round | none |
| `replay_book` t | batch L's A10 | none (A10 is a check, not a verdict) |
| `stepm` | B6 (fixed in the report), B3's rounding-noise members (Holm primary decided, R 2.4 finding 5) | none |
| `spa` | B3, B6, B10. Stored T (out/B3/B3.json, out/B6/B6.json, out/B10/B10.json): B3 F-SLEEVE S1 3.98, S2 3.93; **B3 F-RISK S1 T = 0.0, printed p 0.5372 (lower 0.1986, upper 0.5372), correct p 1**; B3 F-RISK S2 2.24; B6 1.52 / 1.37; B10 0.87 / 0.55 | none: with T > 0 the strict and weak inequalities agree; B3's F-RISK gate was superseded by B4's family run with the corrected `spa_p` (F-RISK SPA S1 0.0002, S2 0.0000, R 1.2); the defect can only understate p, so it could never turn a met gate into a failed one |
| `DDM` | none after D6's copy | none |
| `dl` | B5 prints, B10 U2 (not run) | recorded "not run"; B10.3 fails in U1 anyway (out/B10 verification 6) |

---

## 3. Readings and open decisions: what PREREG-2 fixes in advance

### 3.1 Principle

A reading chosen after a V0.11 outcome was seen **never changes that V0.11 verdict**. It binds only (a) new trials registered under PREREG-2 and (b) data that did not exist when the reading was written (the forward vault after each record's hash). Where an alternative reading is computed on stored V0.11 outputs, it is a counted variant (kind `variant`, note `reading`) and is printed beside the registered verdict, as V0.11 did.

### 3.2 Global reading conventions for every PREREG-2 entry

- **G1 Sidedness.** Every rule is written as a test with its side and level ("one-sided in the claimed direction at 5%"), never as "a CI that excludes 0". Claims with a stated direction are one-sided at 5%; presence or absence diagnostics (D13.1-type) are two-sided at 5%; where a CI is printed, its level is the one implied (a 90% two-sided CI for a one-sided 5% test). This removes the D12.1 and D13.1 ambiguity (R 6.1 item 7).
- **G2 Fee level and decision threshold.** The primary cost is the measured 0% fee plus 2 bp a side; the 0.25% taker stress binds only arms that trade more than their benchmark (P 2.6) and is otherwise printed beside. The owner's move policy (`app/minmove.py`; config key `move_policy`, default mode `shadow`, `min_move_pct` 0.5) replaces fee-built **decision thresholds** of the harvest, the swing sleeve, the missed report and the board's cost gate; it does not change the cost model, the frozen core or the research fee levels. So a sleeve simulated with the 0.5% minimum move is a different parameterization of the V0.11 sleeve (the stage-0 harvest floor at 0% fee is 2 x 0% + 0.3% = 0.3%): its test is a new arm in F-SLEEVE, not a transfer of a V0.11 result.
- **G3 Spans.** "Pass" spans are named per window (each of S1 and S2, or the pooled S1 ∪ S2) in the entry; S3 is kill-only; for Coin Metrics inputs S3 ends 2026-05-23 (P 2.3, applied in D-D12-11); every short-leg span follows P 9 (B6 shared).
- **G4 Reference.** Every rule names its benchmark and, where the benchmark's own gain can be zero or negative, the rule of section 4.
- **G5 Phase and clock.** Intraday sources are scored on every phase of their grid; the pooled score is primary, each phase is printed (the B7.5-4h lesson, out/B7 D-B7-14). Daily rules state the decision hour (the live 00:00 UTC clock ranks 2 of 24 in-sample, R 2.26 D14.4 (a)); the cross-hour median and spread are printed beside.
- **G6 Construction.** Portfolio constructions are written in the entry, not left to the implementer (one account, sub-accounts, re-sizing at each decision; the D14.4 (b) lesson).
- **G7 Exhaustive outcomes.** Each decision table partitions every outcome in advance into pass, fail, "not applicable" (with its condition) and "inconclusive" (with its condition). B5.4 "matched no pre-set branch" (R 5), B6.5-delay "not decidable" and D11.1 "inconclusive, mechanical fail" (R 2.23) must not recur.
- **G8 Pre-listed alternatives.** Each entry lists the alternative readings the verifier is likely to raise; the run computes and prints them as counted variants; the verdict follows the registered reading.

### 3.3 The open decisions of R 6.1 items 1-6

| R 6.1 item | state (cited) | what PREREG-2 should fix or recommend | decision needed first, and by whom |
|---|---|---|---|
| 1. D5 review flags and D-D5b-2 | the betting e-process was adopted under a null construction chosen after D5's run 1 was read; run 1's and P 19's literal constructions select Wang-Ramdas; under those two no harm e-process is valid in the V7 world (false kill 0.24-0.47); D5.2's iid ban holds under two of three constructions; open point A2 (no clean null for a zero-inflated paired difference) (R 2.16, out/D5/D5_choices.json review); D-D5b-2: the B7.5-4h record's endpoint and rule are an interpretation (R 2.17) | (a) **harm and kill e-process for vault_2026: Wang-Ramdas**, 2.10's pre-registered fallback, because "bet" rests on a post-hoc construction; the only vault_2026 record (B7.5-4h) moves no money, so the conservative choice costs nothing now. Under P 2.10 this switch must be a dated amendment in research_V0.11/PREREG.md section 28 before the first record is hashed (the owner's session writes it; this research does not edit V0.11). (b) keep iid variance banned in research (it only removes a tool); the loop ban stays an owner proposal. (c) for every PREREG-2 family or source, a construction-free null: a block sign-flip (exchangeability) null on the paired days plus D5's synthetic correlated worlds; plants scaled by each world's own SD, proportional plants kept at c < 1 (out/D5 A2, D-D5-18); its size validated on synthetic zero-inflated worlds before any PREREG-2 record. (d) B7.5-4h: endpoint the interval score against R53 **pooled over the four 4-hour phases** (primary), each phase printed, P(miss after miss) pooled printed as a descriptive line with no alpha; rule 2.10 (b); label forward-descriptive (power 0.027-0.124 pooled, R 1.5) | **yes: owner or architect**, before any vault_2026 record is hashed (R 7 precondition) |
| 2. D9.1 and D9.4-fix2 sign-off | D9.1 passed after a bug fix; D9.4 failed for the registered GuardStore and its corrected GuardStoreFix2 is pending (R 4, R 6.1) | no re-test; PREREG-2 cites neither as a shadow default or acceptance-test model before sign-off | **yes: architect** (a code review, not a test) |
| 3. D4.3-a mark of 2023-03-11 | realized reading (adopted): net ΔCAGR at hazard 2% -0.99 (85 USD) / -1.08 (250 USD) against a +0.5 bar; temporary reading: +1.10 / +1.10; with the core at a 0.10% spot fee the net is -1.49 / -1.61 even with the temporary mark (R 2.15) | confirm the realized reading (the mark is a term of net ΔCAGR in the entry; arm (b) of the same entry reads the same phrase as realized). **Final either way**: the venue's own costs outweigh the yield; no retry | coordinator or architect may confirm; moving cash to another venue remains the owner's decision in any case |
| 4. D-B1-3 open-interest flush | daily flush rule fixed on synthetic data before the run, approval pending; the arm fails either way (killed in S3, one scored cluster; power 0.000 at δ*) (R 2.2) | approve the daily rule as the definition used; B1.4-oiflush is final in-sample and its in-window "CI below 1" is never cited; an OI-flush input may only enter the crash monitor at weight 0, forward | coordinator (methodological reading) |
| 5. D10.4 band-2 reference | arm C meets its bars on every reference on the main window; Bitstamp alone false-blocks most clean orders when the Bitstamp feed spikes or freezes, the three-source median does not; the composite without the CEX.IO quote was not adopted (R 2.22) | recommend the **three-source median** as band 2 of the shadow collar, a quote-staleness check beside it (L2-2 makes staleness measurable), Bitstamp alone logged as a shadow variant; the live 2% price pause stays | **yes: owner** (design choice for a shadow guard; any live use needs approval and the 24-hour wait) |
| 6. "S1's gain" in B6 and D4 | see section 4 | the replacement rule of section 4 | owner confirms whether these friction rules are re-decided now (counted re-tests) or left until the forward short-leg shadow shows a gain |

### 3.4 The reading-dependent results of R 6.1 item 7

| result | registered reading and verdict (cited) | the alternative that would differ | reading PREREG-2 fixes for any future test | re-test? |
|---|---|---|---|---|
| D12.1 fast vs slow trend decay | both fees, two-sided 95% Ledoit-Wolf studentized CI; rule not met at 0% (G 0.706, CI -0.111..1.523), met at 0.25% (0.012..1.694); equal weights stay (R 2.24) | one-sided 5% (90% CI at 0%: 0.015..1.398) or 0.25% alone would propose the slow tilt | one-sided 5% in the claimed direction (G1), primary at the measured 0% fee (G2: a slow tilt trades less, so the 0.25% stress does not bind) | **no in-sample re-test** (the idea is now seen on S1 and S2); forward only: log the fast and slow components' Sharpe gap after the record's hash, decide at the end of a 730-day box |
| D12.4 edge labels | whole pre-S3 span, gross of costs; 7 sources keep "edge"; 5 of the 7 rest on S1 (S2 CIs include 0); p9_dir0 and p9_dir0e negative net of 2 bp per unit of turnover in S2; p9_dir0e's label depends on the S3 window (R 2.24) | per-window, net-of-cost reading leaves V7ns and the crash-buy | an "edge" label used as an input in PREREG-2 requires each of S1 and S2 above 0 (one-sided 5%) **net of 2 bp per unit of one-way turnover**, and at the 0.25% stress for sources that trade more than the core | no re-test; PREREG-2 uses the stricter label set (V7ns, crash-buy) wherever a label feeds a rule |
| D13.1 inverted return-volatility asymmetry | two-sided 5%: absent (R 2.25) | one-sided: present in 2023; point signs: present in 6 years | two-sided 5% for this presence diagnostic (G1); books_systematic-H3 stays closed either way | no |
| D14.2 VWAP155 proxy | larger of the two agreements: 89.6% with trend_100, redundant; rho 0.930 (R 2.26) | agreement with trend_200 alone 79.0% < 80% | redundancy if agreement >= 80% with any one trend feature **or** rank correlation >= 0.9 with any one; both hold | no: onchain_valuation-H12 and books_crypto-H8 stay dropped |
| D14.4 (b) tranching | one account with tranches re-sized to 1/4: not met (cex0 SD ratios 0.484 / 0.320 but median CAGR 0.69 points lower; cex25 CAGR SD ratio 0.521) (R 2.26) | the never-rebalanced sub-accounts (the superseded construction) pass | the one-account construction (P 26's wording), dispersion over rolling start dates (more than 6 draws), a capped account so the minimum binds as today (L2-15) | **retry allowed** (redesign, counted in `deterministic`; relevant only at >= 1,000 USD, low priority) |
| B8.3-holiday | sign of the DM-tested QLIKE gain before 2021-11: negative under every start and factor; failed own rule; F-VOL Holm 0.0499 (R 2.9) | the matched-date contrast reading would have met the sign condition | the registered reading (the sign of the tested loss differential) | **no in-sample re-test**: the effect exists only after 2021-11 (seen); forward only, weight 0, scored on RV5 QLIKE |
| B7.5-4h phase | passes only at the pre-set 00 UTC phase; fails at 01, 02, 03 UTC and pooled (R 2.8) | pooled reading fails | pooled over phases primary (G5) | no in-sample re-test; forward record as in 3.3 item 1 (d) |

---

## 4. "S1's gain": a well-posed replacement for B6 and D4

### 4.1 The problem

P 9 (B6 shared) fixes S1 for short-leg runs as 2020-01-01..2021-12-31 and says that in the deterministic entries "S1's gain" means the 2020-2021 gain. In that window V7's short lost money: -6.10 points a year arithmetic and about -16 CAGR points against V7ns (out/B6, R 2.7; D4.1: -15.88 at 85 USD, R 2.15). A rule "keeps >= k of the gain" is then undefined or inverted: a variant that loses less than a losing reference "keeps more than 100%". B6.4's smallest-account output, B6.5-delay and D4.2 could not be decided as written; B6.2 used gain_arm >= gain_u - 0.1 x abs(gain_u) and B6.3-B6.5 "not decidable", both fixed before the run, so the conventions disagree (out/B6 D-B6-15). In the source notes "S1" meant the gap study's scenario S1, a perp-venue short in-sample 2018-2025 (+8.81 points a year), not the 2020-21 window (R 2.7, verifier finding 6). The span 2018-2019 has no funding series and is kill-only under two stresses (P 9).

### 4.2 The replacement rule

Definitions, all on the same account size, costs and funding as the entry:
- reference R = the V7ns core plus V7's 50% short at the reference venue (B6's S1-venue reference, out/B6 D-B6-6); variant A = the same with the entry's friction (lot rule, split venue, delay, ETF, puts);
- G_R(w) = CAGR(R) − CAGR(V7ns), G_A(w) = CAGR(A) − CAGR(V7ns), friction F_A(w) = CAGR(R) − CAGR(A), in CAGR points a year, with paired stationary-bootstrap 90% CIs of the daily return differences (P 2.8 block rule);
- the **decision span** D = 2020-01-01..2025-12-08, the whole pre-S3 span on which the reference's funding exists (the union of B6 shared's S1 and S2). It is fixed by the data's existence, not by which span gives a decision; S1, S2, the 2018-2019 stresses and S3 are printed beside.

Rule:
1. **Gate.** The short leg must show a gain to keep: G_R(D) > 0 with a one-sided 5% test (its 90% CI above 0). If the gate fails, every share rule of the entry records **"not applicable: no gain to keep on D"**, a defined outcome (G7) with its own register status (`ran`, note `not applicable`), and nothing is listed in the venue decision table on the basis of a share.
2. **Share rule, only if the gate passes.** "Keeps >= k of the gain" becomes: G_A(D) >= k x G_R(D) (point estimate) **and** F_A(w) <= (1 − k) x max(G_R(w), 0) + 1 point in each of S1 and S2 (consistency, with the charter's 1-point margin "CAGR >= V7ns − 1 point" as the absolute tolerance).
3. **Absolute friction, always.** F_A(D) and its CI are the primary output whatever the gate says; "friction tolerable" means F_A(D) <= 1 point a year (point estimate), "tolerable, established" means its upper 90% bound <= 1 point. Worst-episode conditions of the entry stay as written (B6.5: no worse by more than 2% of equity).
4. **Fidelity rules** (lot rounding, B6.4) are two-sided: abs(F_A(D)) <= 1 point and the tracking error of daily returns printed; the smallest account size at which this holds replaces "the smallest account keeping >= 80% of S1's gain".

### 4.3 Per entry

| entry | V0.11 outcome (cited) | under the replacement |
|---|---|---|
| B6.3 ADL robustness | ADL-exposed under every reading (R 2.7) | unchanged; it was decided by its otherwise branch; no re-test needed |
| B6.4 lot rules | smallest-account output undefined (R 2.7) | fidelity rule 4 per venue and size; re-test counted in `deterministic` (retest_of B6.4) |
| B6.5-split | break-even sizes reported; matched-core sizes superseded the registered ones (R 2.7) | absolute friction (rule 3) and the break-even size, both well defined; re-test counted |
| B6.5-delay | not decidable on S1; S2 keeps 0.088 at 85 USD (R 2.7) | gate, then rule 2; absolute friction always |
| D4.1 inverse ETF | output only; share not decidable on S1 (R 2.15) | absolute friction per roll cell; output only |
| D4.2 puts | not decidable on S1; nothing listed (R 2.15) | gate; if it passes, k = 0.5 at VRP 25% **and** G_A(D) > 0; otherwise "not applicable" |
| D4.5 risk value | not a share rule; failed (R 2.15) | unaffected |

### 4.4 Counting and priority

Each re-decision is a counted re-test in family `deterministic` with `retest_of`, registered before its run; no V0.11 status changes. The short leg itself has no passed test: F-SHORT's gate was not met (SPA S1 0.1688, R 1.2), and the unscaled short stays a forward shadow only. The friction rules inform the venue decision table and nothing else, so their priority is low; the owner may instead leave them until the forward short-leg shadow (R 7 item 4) shows a gain.

### 4.5 The same defect elsewhere

Any rule written as a ratio to a quantity that can be zero or negative (a share of a gain, a ratio of two losses, "recovery" of a gap) gets the same treatment in PREREG-2: a sign gate on the denominator, then the ratio; otherwise an absolute rule with a fixed margin. The V0.11 examples: B6.2's convention, B6.5-delay's three disagreeing readings, D4.2's literal and B6.2-convention readings (R 2.15 D-D4-R6), B4.4's S2 "recovery 0.90" that measured the removal of Mayer's override rather than the signal (R 2.5).

---

## 5. Data access gaps: what is needed, what to collect forward, which hosts to request

Data spans in this checkout (computed here, shapes only): Bitstamp minutes 2011-08-18..2026-12-09 (5,593 days); Binance minutes 2017-08-17..2026-11-30 (3,393 days); CEX.IO best bid and ask 2024-09-30..2026-12-09 (801 days); Binance funding files to 2026-11, metrics to 2026-12-09; `frozen/cm_btc.csv` has no values after 2026-05-23 (its last row, 2026-05-24, is empty but for its last column). These are the same as in V0.11: no forward data exists in this checkout; forward days live on the owner's machine and reach research only through the vault's output discipline.

| gap (cited) | what it blocked in V0.11 | what is needed | collect forward | host request |
|---|---|---|---|---|
| trade.cex.io answered HTTP 403 to the research client (R 6.2; out/B5 D-B5-1; out/B10 U2) | B5.1's upper print bound, B5.3 (b'), patents_formal-H14V's prints-per-hour liquidity, B10.3's CEX.IO universe (U2) | the site's filter refuses urllib's default identity; the host is already allowed (P 2.1). Fix L2-7 with the owner's approval; then one logged smoke page | the bot's recorder on the owner's machine writes CEX.IO book and trade files (`data/record/cex/*_book10s.csv.gz`, `*_trades1s.csv.gz`, P 3 L.12); an aggregated, account-free daily export of prints (counts, sizes, signed volume per minute) to the research store would replace the synthetic replay book in guard tests and give a real liquidity measure; probe the public history's oldest record weekly (retention unknown) | none new (trade.cex.io is allowed); the change is the client identity |
| arxiv.org not an allowed host (R 6.2; out/D5 D-D5-6) | D5.6's r* could not be checked against Johari et al. eq. (12); method formulas rest on recollection | read papers (text only, no data) | n/a | **request `arxiv.org` and `export.arxiv.org`** (read-only, papers). The Kiefer-Vogelsang (2005) table is a journal paper, not on arXiv: replace it by simulated critical values (L2-13) instead of requesting a journal host |
| OKX public funding history covers about 3 months (P 2.1; R 6.2) | B6.1's OKX arm and every OKX short-leg run used the Binance-funding proxy; D4.4 rejected Binance funding as a proxy for Hyperliquid (mean difference +8.17 points a year against a 2-point bar, R 2.15) | a historical OKX funding series (the gap study used OKX's monthly funding files from 2021-09, P B6.1, which lib's loader could not fetch) | **start now**: pull `funding-rate-history` (already allowed on www.okx.com) at least every 45 days, append with a first-seen log (recommendations.md X5: OKX funding about 92 days kept, alarm after 45; Kraken funding about 371 days, alarm after 180; DVOL 1-minute about 186 days, alarm after 90). A D4.4-type proxy check for OKX needs >= 365 days of overlap, so not before 2027-12 | identify the host that serves OKX's historical funding files and request it by its exact name (not guessed here) |
| Coin Metrics community feed empty since 2026-05-24 (P 2.1; `research_notes/.../forward_data_plan.md`: the GitHub mirror ends 2026-05-24) | full V7ns cannot be computed after 2026-05-23; the live core runs reduced (C9b-Mayer) and is the vault twin (P 2.10); on-chain S3 ends 2026-05-23; B4.4 sought a price-only replacement and failed | first read, on the owner's machine, the status of the bot's Coin Metrics job (`coinmetrics.refused`, `age_days`, forward_data_plan.md); if the community API still serves the seven core metrics, research may read it | route every Coin Metrics pull through a first-seen log (X5 `pit_append`) | `community-api.coinmetrics.io` (the bot's own host) **only if** the owner's status page shows the metrics are still served; otherwise on-chain families stay closed for forward use and no request is made |
| Binance funding, premium and metrics caches end 2026-11-30 / 2026-12-09 (out/B6 D-B6-11) | the last 8 days of S3 in Binance-funded designs | refresh from data.binance.vision (allowed) in L2; data only, no outcome read | n/a | none |
| outage lengths, own fills, non-fills (R 2.23 D11.1; R 5 B5.1 D_nf, B5.2) | D11.1 inconclusive (depends on the outage-length distribution); D_nf model arms not testable (0 held-out non-fills) | the bot's own logs (outage durations, every order's send, fill and cancel times) | export account-free aggregates from the owner's machine | none |

---

## 6. Which V0.11 failures are final and which may be retried

### 6.1 How a re-test is counted (P 2.9, 2.12; `app/trials.py`)

- The V0.12 register starts as a byte copy of the V0.11 register (L2-18). A re-test is registered before it runs with `begin_run` under the **V0.11 family of the arm it re-tests** (F-SLEEVE, F-RISK, F-VOL, ...; deterministic re-tests under `deterministic`), kind `test`, a new key (SHA-256 of config + data window + code hashes), and the fields `retest_of` (the V0.11 arm id), `prereg` (`research_V0.12/PREREG.md#<block>@<sha16>`, P-block ids as `app/trials.prereg_blocks` defines them; give each PREREG-2 entry a unique first heading word, for example "C3.3", so block ids never collide) and `label` (confirmatory only with a valid PREREG id). `Trials.add` stores extra fields but `begin_run` passes none, so V0.12's lib registers through a thin copy of `begin_run` (same `check_prereg`, `run_key` and rerun logic) that adds `retest_of` to the registration line; a unit test shows its lines equal `begin_run`'s except for that field. `count()` reads only family, kind, key and status, so the field changes no count.
- `count()` then counts it once more in that family; the V0.11 key stays counted. The family's DSR N = its keys in the merged register + the BACKFILL lines mapped to it (P 2.9 table) + PREREG-2's own earlier or choice trials. A rerun under the same key is registered again (variant, note `rerun`). An alternative reading computed on stored outputs is a variant with note `reading`.
- **Seen bar.** Every re-test is a "seen" arm (P 2.8): its primary statistic must reach t >= 3.8 in addition to the entry's own bar, whatever its metric.
- **New mechanism.** P 2.12: "Reopening needs a new mechanism and a new PREREG." PREREG-2 is the new PREREG; each re-test must also state in one line what is new (mechanism, data source, or a design that raises its power at δ* to >= 50%). A re-test that changes only a threshold, lookback, span or reading is not a new mechanism and is not allowed, unless the V0.11 fail rested on exactly that construction, reading or data defect (class R in 6.2).
- **Searches across frames or directions** also count against the BACKFILL lines `frames28` (n = 28, 9.9.24: "28 frames x sizes x grids: no realizable percent") and `direction` (n = 30 + 1), which enter no V0.11 family (P 2.9) but enter the N of any PREREG-2 family that searches frames or direction rules.
- **S3.** Any PREREG-2 batch that reads S3 adds a `vault_open` (vault_2025); openings so far 33 (4 + 29, R 1.6). The contamination discount of D6.3 (null 95th percentile of the best S3 t 2.59 at K = 145, R 1.1) must be recomputed with PREREG-2's K.

### 6.2 The classification rule

- **F, final** (never retried; reopening only with a new mechanism, which is then a new hypothesis that still counts in the same family): (i) a powered fail (power >= 0.5 at δ*, research_V0.11/out/power.csv); (ii) point estimates on the wrong side of zero or of the claim in both windows; (iii) a significantly harmful result; (iv) a non-replication; (v) a deterministic fail by a wide margin or of the wrong sign; (vi) a redundancy drop or counting rule (D14.1, D14.2, D14.3).
- **R, retry allowed with a redesign**: the fail rests on a construction, reading or data defect, or on a design that could not have passed, **and** the redesigned arm reaches >= 50% power at δ* on synthetic worlds before any outcome is seen; counted and "seen" (6.1).
- **V, forward-only**: S1 and S2 cannot answer the question at any feasible power (rare events, a regime that starts in 2021 or later, data that start in 2023 or later), or the idea is now seen; it may only be scored at weight 0 or as a forward shadow after its own record's hash.
- **N, not run for want of data**: rerun when the data exist (section 5); counted as a new trial.

### 6.3 The table

Power labels and δ* from research_V0.11/out/power.csv; outcomes from R 2 and R 5.

| V0.11 entry | outcome (cited) | class | note |
|---|---|---|---|
| L.1 registry robustness | failed (E30 capture 0.039 > 0.03) | F | registry stays on the engine close; borderline set printed beside crash results |
| B1.1-F4b | worsened the log score (F-CRASH Holm 0.0092, harmful direction) | F (iii) | |
| B1.1-F3F4, B1.2, B2.1 (F1 seen), B2.4 | power 0-0.378 at β = 0.4 per flag | V | already at weight 0 in the crash monitor and its flags on the vault dates (R 7 item 4) |
| B1.3 calibration under regime shift | failed; monitor labelled uncalibrated | V | calibration checked on every third vault date (R 7 item 4) |
| B1.4-drop3sd-E30 | powered (0.617), failed | F (i) | |
| B1.4-oiflush-E7/E30, -drop3sd-E7 | power 0-0.376; E30 killed in S3 | F in-sample, V at weight 0 | D-B1-3 reading, 3.3 item 4 |
| B2.2 Crypto Carry Table 8 | does not replicate post-publication | F (iv) | |
| B2.3 valuation as a tail predictor | failed against the base rate (power 0.010) | F | Puell, S2F, NUPL also dropped by D14.1 |
| B3.1 Amber/Red gate on sleeve buys | power 0.305; ΔCVaR positive in both windows (S1 t 3.25, S2 t 1.79), CAGR below V7ns in both | V | an in-sample retry would need t >= 3.8 with S2 at 1.79; a forward shadow would be forward-descriptive (a risk family needs in-sample IR on d_t above about 8, R 1.5) |
| B3.2-M0 core partial cut | power 0.095; one Red origin in S2 | F in-sample, V | |
| **B3.3 uptrend dip-buys** | power 0.000; sleeve excess **lower** than ungated at the measured fee in both windows in all four arms (computed here from R 2.4: crash-buy A 24.78 vs 27.64 and 1.91 vs 2.97; crash-buy B 21.53 vs 27.64 and 2.79 vs 2.97; ladder A -0.60 vs 0.79 and -0.18 vs 0.52; ladder B -0.06 vs 0.79 and -0.75 vs 0.52 %/yr) | **F (ii)** as stated | the owner's "rises within falls and falls within rises" is a new mechanism only if it is not "gate the existing sleeves by trend": for example counter-move entries defined on the tf28 candle-structure fields (ih, il, lbh, hbl, dd_in, ru_in) of a nesting frame pair. It counts in F-SLEEVE (N 37 + new) and, if it searches frames, against `frames28` (n = 28); it is labelled seen if it gates by V7ns's state or the 200-day average |
| B3.4 sleeve risk controls | delayed stop wrong-signed in S1; drawdown stop cuts CVaR by 57-99% (t 2.05-9.83) by stopping the sleeve, P&L non-inferiority impossible (margin narrower than the sampling error, out/L D-L15); cooldown gated out | F | a stop that removes the sleeve is an exposure choice, not a free risk control |
| B4.1 shrunk-Kelly cap | A: ΔCVaR t 8.75 but CAGR 38.4 vs 43.7 in S2 (outside the 1-point margin); B, C: no S2 effect | F | A is a de-risking trade-off; the size of the core is an owner risk preference |
| B4.2-e, B4.2-off | risk claims fail; "off" raises CVaR (S1 t -6.15) | F | B4.2-off's account CAGR is higher in both windows (122.9 vs 102.3; 43.7 vs 42.0, R 2.5): "does the harvest sleeve cost return?" is a different claim (a return claim on F-SLEEVE), a new hypothesis if PREREG-2 asks it |
| B4.3 50/50 trend blend | blend-family PBO 0.643 | F | the blend family failed twice (C6 in the core-shape gate, B4.3) |
| B4.4 price-only value inputs | S1 negative (-1.72, -2.53 points); S2 uninformative (no percentile entered a band, R 2.5) | F in-sample | the fallback question is better answered by restoring on-chain data (section 5) |
| B5.1 policy | held-out events go the other way | F | D_nf arms: N (0 held-out non-fills) |
| B5.2 fill survival | power 0.48; failed | V/N | needs the bot's own fill logs |
| B5.4 delay-cost curve | matched no pre-set branch (+27 bp at 4 h, CI excludes 0) | V | write exhaustive branches (G7); score forward on own fills |
| B5.5 candle spread estimators | powered (0.989), failed | F (i) | |
| B5.6-guard / -basis_window | not testable before S3 / failed (S3-informed thresholds) | N / F | |
| B6.2-S, -Q | gate not met; S equal to the unscaled short on every S3 day; stresses reversed (ΔCVaR about 0) | F | |
| B6.3-B6.5 | ADL-exposed; outputs undecidable | R (section 4) | low priority |
| B7.1 horse race | power 0 (δ* 4.5% QLIKE, MDE80 about 19%) | V | a candidate forecaster can be scored at weight 0; in-sample power cannot be reached |
| B7.2 tail models | power 0 | V | the interim loss budget stays |
| B7.3 recalibration | Holm 0.0018-0.18 but every arm fails its MCB-band and DSC conditions; power 0.496 (1-day) | V | |
| B7.4-iii | powered (1.0), failed | F (i) | other B7.4 arms low value |
| B7.5-1h | powered (0.902), failed | F (i) | |
| B7.5-4h | passed at the pre-set phase only | forward record (section 7) | |
| B7.6 touch probabilities | powered (0.786, 0.867), failed | F (i) | reflection rule stays |
| B8.1-B8.4 (with B8.4-tail) | 13 of 15 arms powered (0.748-0.979), all 15 failed; B8.1-txtfr (seen) and B8.4-tail unpowered | F (i); txtfr F (seen twice: V0.06 test 6 and B8.1) | |
| B8.3-holiday | powered, failed its own pre-2021-11 sign condition (near miss) | V | 3.4 |
| B9.1, B9.2 | power 0-0.417; B9.1 stage 2 gated | F | DVOL stays a crash-monitor input |
| B9.3 | arm 1 seen twice (C11, B9.3), arm 3 powered (0.995) | F | |
| B10.2-D, -V, B10.3 | F-MULTI SPA 0.43 / 0.54, far from 0.10 | F as designed | B10.3 U2: N (pair list), cannot change the verdict |
| D1.1-D1.3 | 0 of 11 cells (Holm 1.0); lump-vs-DCA and drift absorption failed | F (v) | |
| D2.4, D2.5 | failed; D2.5 negative even as an upper bound | F (v) | |
| D3.1, D3.4 | failed | F | |
| D3.2 slow solvency alarm | detection 99.97% vs a 100% bar; both misses are S3-placed injections masked by a real episode | R | redesign: an injection-placement rule fixed in advance that avoids known episodes; thresholds stay labelled S3-informed |
| D4.2-D4.5 | see 3.3 item 3 and section 4 | F (D4.3-a, -b, D4.4, D4.5); R (D4.2 via section 4) | |
| D5.1, D5.4, D5.5, D5.6 | machinery rules not met; no boundary valid in every D5.5 world | R (machinery) | on the construction-free null of 3.3 item 1 (c), before any PREREG-2 record |
| D6.1, D6.5, D6.6 | not met | F | |
| D7.1 multi-stream e-BH | far over the alarm budgets | F | |
| D8.5, D9.4 (registered), D10.2, D10.3 | not met | F | D10.3: balance-level reconciliation is the primary ledger check |
| D11.1 GTD dead-man's switch | inconclusive (outage distribution) | N | own outage logs |
| D11.3, D11.4, D11.6 | not met / not run | F | today's lot rule (b) stays |
| D12.1 | not met at 0% (reading-dependent) | V | 3.4 |
| D12.5 | skew budget applies to no module | F | |
| D13.1 | absent (two-sided) | F | books_systematic-H3 stays closed |
| D14.1, D14.2, D14.3 | drops and a counting rule | F (vi), binding on PREREG-2 | Puell, S2F, NUPL dropped from all future families; valuation momentum must be counted if used; every MVRV-Z sigma window is a separate trial |
| D14.4 (b) | not met after the construction fix | R | 3.4 |

### 6.4 Why a re-test under V0.11's gate is pointless (computed here)

Normal approximation, S1 = 2,922 days and S2 = 1,438 days, an effect whose t over the pooled 4,360 days has expectation m:

| m | P(t >= 3.8 in S1 and in S2) | P(pooled t >= 3.8) | P(pooled t >= 3.0) |
|---|---|---|---|
| 3 | 0.002 | 0.212 | 0.500 |
| 4 | 0.020 | 0.579 | 0.841 |
| 5 | 0.109 | 0.885 | 0.977 |
| 6 | 0.313 | 0.986 | 0.999 |
| 7 | 0.571 | 0.999 | 1.000 |

Bonferroni-type (Harvey-Liu) two-sided 5% t bar as N grows: N 37 (F-SLEEVE) 3.21; N 58 (F-VOL) 3.33; N 77 (F-RISK) 3.41; N 100: 3.48; N 200: 3.66. The bar rises slowly with re-tests, so the count is not what blocks a real effect; the two-window 3.8 conjunction and the other conditions are (R 1.1: power 0.089 at IR 1.0 for the whole stack). PREREG-2's method sections must redesign the gate and recalibrate it (a D6.4-type run on PREREG-2's own family structure) before any re-test runs.

### 6.5 The 28 frames (sample sizes, computed here with `tf28.n_eff`)

`tf28.sample_verdict` (written before any result, research_9.9.24) calls a sample "measured" at n >= 30 non-overlapping windows and "report only" at n >= 10. With S1 = 2,922 days, S2 = 1,438 days and a 730-day vault box: frames up to 1M are measurable in S2 (1M: 47.2 windows), 2M is report-only in S2 (23.6) and 4M (11.8); 6M and longer cannot be judged in S2 (6M 7.9, 1Y 3.9); pooled S1 ∪ S2 measures up to 4M (35.8) and reports 6M (23.9) and 1Y (11.9); **a 730-day forward box measures only frames up to 3w (34.8) and reports 1M (24.0) and 2M (12.0)**. Any PREREG-2 test on the 28 frames must state its frames' n_eff per window in advance, and no rule on a frame longer than 3w can be confirmed in one vault box. Full table in Appendix A.

---

## 7. The forward vault: how PREREG-2 attaches without changing the V0.11 records

V0.11 plans (R 7): the umbrella `vault_2026` (start 2026-12-13, 28-day grid from 2027-01-10, alpha / m Bonferroni with Maurer-Bretz recycling, e-BH cross-check, shadow families none, weight-0 source B7.5-4h); `vault_2026_B7_5-4h` (interval score against R53 at all four 4-hour phases, 2.10 (b) rule, forward-descriptive); items scored without a promotable record (the crash monitor, its F1 and F2 flags, the unscaled short-leg shadow, v7z, v7q); shadow logs beside live values (the passed reference guards, the R4 sentinel z > 11.50, the shadow decision feed). Preconditions: the decisions of R 6.1 item 1 first.

Attachment rules for PREREG-2:

1. **No re-make.** PREREG-2 never calls `make_vault` for `vault_2026` or `vault_2026_B7_5-4h` (a second call returns the stored record unchanged anyway, `app/trials.Trials.make_vault`) and never re-splits the umbrella's alpha. Its records do not take alpha from vault_2026's sources.
2. **New names, own hash, own start.** Each PREREG-2 family or source gets `vault_2026_v012_<entry id>`, made once on the owner's machine; start = the UTC day after its record is made and hashed; first_eval = the first grid date after the start (grid 2027-01-10 + 28k days); a 730-day box with its final look on the last grid date inside it (P 2.10).
3. **Program-level control for a later PREREG.** P 2.10: "A family or source added by a later PREREG also needs e-LOND (Xu-Ramdas) rejection on its e-process at the program level." PREREG-2 fixes the e-LOND gamma sequence and initial wealth before its first record, and lists its records' alpha shares among themselves (alpha / m_v012 with Maurer-Bretz recycling).
4. **D5b-type plan before each hash.** Power of the full rule at half the in-sample effect, MDE80, false harm stop, label; on the construction-free null of 3.3 item 1 (c); a record whose 80%-power horizon exceeds its box is forward-descriptive.
5. **Twin.** As P 2.10: the live core as the bot logs it (C9b-Mayer while the Coin Metrics feed is empty); full V7ns beside it when its inputs exist.
6. **No forward day before the hash.** Days from 2026-12-13 to a record's hash never count for it, and PREREG-2's designers do not read forward-vault data: only pass, fail, futile and a coarse z or e bin are reported on each date (P 2.10 output discipline). PREREG-2's header should declare that no forward-day outcome informed its design (public prices after 2026-12-13 exist; the declaration is what the reader can check against the register's vault openings).
7. **Promoting an unrecorded item.** Making the crash monitor, F1, F2, the unscaled short shadow, v7z or v7q promotable needs a new record of its own with a D5b-type plan (R 7 item 4); their forward data before that hash do not count.
8. **Shadow logs are code evidence, not outcomes.** The guard logs (D8-D10), the sentinel and the shadow decision feed are acceptance tests of the V0.11 implementation; PREREG-2 may cite them as conformance evidence, never to select or tune a rule.
9. **Bot-side forward comparisons stay separate.** The harvest gate trio (`app/hvgate.py`: paper ladders gated, buy and soft, loop families `hv_r3_gated`, `hv_r3_buy`, `hv_r3_soft`, rule G1 on the 28-day dates from 2027-01-10 with `seqtest.judge`, r = 0.1, alpha 0.025 per comparison), the move-policy shadow log (`minmove/YYYY-MM.jsonl`) and the planned real/shadow twins produce forward data and owner proposals only. PREREG-2 never reads them for in-sample selection. Two cautions carry from D5: the mixture SPRT with the iid plug-in variance (the sample variance that `seqtest.judge` uses) had a false-pass rate of 0.148 in the V7 bootstrap world under the registered construction (R 2.16, D5.2 caveat; construction-dependent), and D5.1's promotion condition was not met in any published-series world; so G1's "costs" or "saves" is a proposal signal, not vault-grade evidence. If PREREG-2 wants a vault verdict on a gate variant, it creates a record under rules 2-4 and prints the bot-side G1 result beside it, never combined with it.
10. **The old vault.** Any PREREG-2 batch that reads S3 adds a `vault_open` (6.1).

Timeline consequence: a PREREG-2 record hashed in January 2027 starts the next day and has its first look on 2027-02-07 at the earliest (if hashed by 2027-02-06); its 730-day box ends in early 2029.

---

## 8. Decisions to take before any V0.12 batch runs (consolidated)

| # | decision | who | recommended default | blocks |
|---|---|---|---|---|
| O1 | harm and kill e-process of vault_2026 (bet vs Wang-Ramdas) | owner or architect; written as a dated amendment in research_V0.11/PREREG.md section 28 by the owner's session | Wang-Ramdas | hashing any vault_2026 record |
| O2 | endpoint of `vault_2026_B7_5-4h` (D-D5b-2) | owner or architect | interval score vs R53, pooled over the four phases; per-phase and miss-clustering lines descriptive | hashing that record |
| O3 | null construction for future families (A2) | architect | block sign-flip null + synthetic correlated worlds | PREREG-2's D5b-type plans |
| O4 | band 2 of the shadow collar (D10.4) | owner | three-source median, with a staleness check | the shadow collar's spec |
| O5 | D4.3-a mark reading | coordinator or architect | realized (fails either way) | nothing in V0.12 |
| O6 | D-B1-3 reading | coordinator | approve as the definition used; never cite the in-window result | nothing in V0.12 |
| O7 | D9.1 and D9.4-fix2 sign-off | architect | review the code | their use as shadow defaults or test models |
| O8 | `lib.dl` client identity change (L2-7) | owner (permission) | a fixed generic research-client identity, no personal detail | CEX.IO prints, the pair list, the OKX fetches |
| O9 | host requests | owner | `arxiv.org`, `export.arxiv.org`; the OKX historical-files host once identified; `community-api.coinmetrics.io` only if the owner's status page shows data | section 5 items |
| O10 | re-decide the short-leg friction rules now or wait for the forward shadow | owner | wait (low value while F-SHORT has no pass) | section 4 re-tests |

---

## Appendix A. tf28 n_eff by window (computed here; non-overlapping windows of the frame's nominal length)

| frame | S1 (2,922 d) | S2 (1,438 d) | S1 ∪ S2 (4,360 d) | 730-day box |
|---|---|---|---|---|
| 1m | 4,207,680 | 2,070,720 | 6,278,400 | 1,051,200 |
| 5m | 841,536 | 414,144 | 1,255,680 | 210,240 |
| 10m | 420,768 | 207,072 | 627,840 | 105,120 |
| 15m | 280,512 | 138,048 | 418,560 | 70,080 |
| 30m | 140,256 | 69,024 | 209,280 | 35,040 |
| 1h | 70,128 | 34,512 | 104,640 | 17,520 |
| 2h | 35,064 | 17,256 | 52,320 | 8,760 |
| 3h | 23,376 | 11,504 | 34,880 | 5,840 |
| 4h | 17,532 | 8,628 | 26,160 | 4,380 |
| 6h | 11,688 | 5,752 | 17,440 | 2,920 |
| 10h | 7,012.8 | 3,451.2 | 10,464 | 1,752 |
| 12h | 5,844 | 2,876 | 8,720 | 1,460 |
| 1d | 2,922 | 1,438 | 4,360 | 730 |
| 2d | 1,461 | 719 | 2,180 | 365 |
| 3d | 974 | 479.3 | 1,453.3 | 243.3 |
| 1w | 417.4 | 205.4 | 622.9 | 104.3 |
| 2w | 208.7 | 102.7 | 311.4 | 52.1 |
| 3w | 139.1 | 68.5 | 207.6 | 34.8 |
| 1M | 96.0 | 47.2 | 143.2 | 24.0 |
| 2M | 48.0 | 23.6 | 71.6 | 12.0 |
| 4M | 24.0 | 11.8 | 35.8 | 6.0 |
| 6M | 16.0 | 7.9 | 23.9 | 4.0 |
| 1Y | 8.0 | 3.9 | 11.9 | 2.0 |
| 2Y | 4.0 | 2.0 | 6.0 | 1.0 |
| 3Y | 2.7 | 1.3 | 4.0 | 0.7 |
| 4Y | 2.0 | 1.0 | 3.0 | 0.5 |
| 6Y | 1.3 | 0.7 | 2.0 | 0.3 |
| 8Y | 1.0 | 0.5 | 1.5 | 0.2 |

These are upper bounds on independent information: overlapping or rolling windows (`tf28.rolling`) add observations but not independent ones, and serial dependence lowers the effective count further.

## Appendix B. Family counts PREREG-2 inherits (R 1.6)

| family | keys in the V0.11 register | DSR N at the end of V0.11 (keys + BACKFILL) | luck level of the best of N, per-day Sharpe with var_sr = 1/1,438, annualized x sqrt(365) (computed here with `Trials.expected_max_sr`) |
|---|---|---|---|
| F-CRASH | 31 | 33 | 1.06 |
| F-SLEEVE | 36 | 37 | 1.09 |
| F-RISK | 75 | 77 | 1.23 |
| F-FALLBACK | 68 | 68 | 1.21 |
| F-EXEC | 17 | 18 | 0.93 |
| F-SHORT | 2 | 3 | 0.43 |
| F-VOL | 49 | 58 | 1.18 |
| F-DIST | 63 | 65 | 1.20 |
| F-MULTI | 11 | 11 | 0.82 |
| deterministic | 250 | (no alpha) | n/a |
| BACKFILL outside any V0.11 family | `direction` 31, `frames28` 28 | enter any PREREG-2 family that searches direction rules or frames | |

The luck level uses var_sr = 1/n, the floor of P 2.8; with the measured cross-arm variance it is higher. DSR carries a bar only in the money families (P 2.8); the forecast families' values are printed for scale. Program-level count at the end of V0.11 (R 1.6): 478 trials run by V0.11 + 142 earlier or choice trials + 78 BACKFILL trials + 29 vault openings by V0.11.
