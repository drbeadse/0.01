# research_V0.12: the second pre-registered research program (PREREG-2)

The tests planned for the bot's version V0.12. They were **designed after the V0.11 results were seen** (`research_V0.11/RESULTS.md`), and every re-test of a V0.11 hypothesis counts as a new trial in the same register (`research_V0.11/out/trials.jsonl` semantics, `app/trials.py`).

**Status (2026-12-24): approved by the owner on 2026-12-22 and hashed (`out/prereg.sha256`). Batch L2 (repair and calibration on synthetic worlds) is complete and closed: `out/L2_report_fix1.md`; its first close did not pass and is kept (`out/L2_report.md`). The owner accepted L2's record with its 25 deviations on 2026-12-24 and approved five changes and the run list (`L2_OWNER_SESSION.md`; `PREREG.md` section 16). Next: TF0, MV0, HV, CM, then five DX tables; batch TF is cancelled, the rest is deferred.** No test of an idea has read a market outcome. Where L2 used real data, and how, is on the first page of its report.

Files:
- `PREREG.md`: the pre-registration (method; 18 statistical arms, 17 in-sample and 1 forward that is expected to be forward-descriptive, in batches L2, TF0, P0, MV, HV, CM, TF, DX, FW; the owner's decisions in section 13, approved on 2026-12-22 and recorded in its "Decisions taken (2026-12-22)"; the limits in section 14; the review log in section 17).
- `design/power.md`, `design/power_md_sims.py`, `design/power_md_sims.json`: why V0.11 could not detect money effects, and the power levers (synthetic).
- `design/tf28.md`, `design/tf28_counts.py`, `design/tf28_counts.json`, `design/tf28_power.py`, `design/tf28_power.json`: testing across the 28 time frames (date arithmetic and a synthetic minute world).
- `design/carry.md`: what V0.11 leaves to repair or settle (library defects, readings, data access, final vs retry).
- `design/hypotheses.md`, `design/power_sketch.py`, `design/power_sketch_out.md`: which hypotheses to test, ranked by goal and testability.
- `design/prereg_rule_power.py`, `design/prereg_rule_power.json`: the power of PREREG.md's screen rules on synthetic data (a few seconds; run with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 nice -n 10 python3 design/prereg_rule_power.py`).
- `design/prereg_review_power.py`, `design/prereg_review_power.json`: the numbers behind the review-round fixes (size-check acceptance, neighbour support under the null, trend-episode counts, CMQ power, DSR bars, lot arithmetic; synthetic or arithmetic only, a few seconds; same command).
- `design/prereg_recheck_power.py`, `design/prereg_recheck_power.json`: the numbers behind the re-check-round fixes (GB-F's kill rule, DSR bars at the 1/n floor and above it, HV1 power at those bars, the in-sample effects a forward record needs, size-corrected critical values, the R3 gate's 2% branch on synthetic replays of the frozen ladder; synthetic or arithmetic only, under a minute; same command).

- `design/fw_study/`: a study on synthetic worlds of the rule that promotes a forward record (proposal FW (F), written after L2's results; not adopted, see `L2_OWNER_SESSION.md`).

Created by batch L2, after the owner's approval (given 2026-12-22) and the commits (the owner's session commits `PREREG.md` with this README alone, then adds `out/prereg.sha256`, computed from the committed file, in a later commit before L2 runs, because `tools/ci/prereg_order.py` counts every file under `out/` as a result that must come after the PREREG's commit): `lib*.py` (repaired copies of V0.11's), `out/` (the register copy, `power.csv`), `cache/` (gitignored).

Rules: nothing here edits `app/`, `frozen/`, `tests/` or `research_V0.11/`; research scripts run no git command; the repository is public, so no account data, amounts, order ids, names or jurisdiction.
