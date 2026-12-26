"""research_V0.11 batch D9 (PREREG.md section 23): fail policy, restart and reconcile guards. Deterministic entries (family
'deterministic', 2.9; section 14 "Guard entries (D8-D10)"):
  D9.1 rule_enforcement_reliability-H2   asymmetric fail policy
  D9.2 rule_enforcement_reliability-H6   restart budget with exit-preserving escalation
  D9.3 rule_enforcement_reliability-H7   level-triggered reconcile
  D9.4 oss_bots_architecture-H9V         restart-persistent safety state
  D9.5 oss_bots_architecture-H10V        safety computations fail closed
  D9.6 patents_formal-H11V               send-versus-confirm flow brake
Seeds 20261216 + 901..906 (lib.seed_of(900 + i) for D9.i, the D-batch convention). At most 2 processes: the bot-copy part (b_D9_gap.py:
D9.1 (a), D9.1-ref, D9.2, D9.2-ref) runs in its own process beside this one.

Everything below was fixed before the registered run (2.13). Development used the mock exchange (fixed price), synthetic order streams,
and structure checks of the engine (the hooked engine with an all-fresh mask reproduces lib_engine's V7ns: only the maximum absolute
difference was printed). No CAGR, alarm count, halt count or detection delay on real data was computed or printed before the run.
The guards under test are the reference classes of guards_ref_d9.py (D-D9-1); the bot copy taken for D9 (cache/botcopy/D9, 2026-12-17
13:32 UTC, file hashes in cache/botcopy/D9/MANIFEST.sha256) has parts of D9.1 and D9.5 (stale plan and price pauses, dq record, the
S0-16 guards_failclosed path) but no complete mechanism of any D9 entry (guards_ref_d9.py's docstring lists what it has).

Choices PREREG leaves open (D-D9-*; RESULTS_D9.md lists them):
D-D9-1  Reference guards in guards_ref_d9.py, not guards_ref.py: batch D8 was editing guards_ref.py at the same time.
D-D9-2  D9.1 (a) harness. The gap study's catalogue and Ctx (d9gap/, ported unchanged but for ROOT) on the D9 bot copy and its
        tests/mock_cex.py, at the catalogue's frozen mock fee (0.25%). The 22 primary faults = 24 scenario pairs (E03 a+b, F1 a+b). Every
        plan the harness publishes carries the parts a V0.11 engine plan carries (dq, risk, onchain, manifest; as_of re-stamped on every
        tick by the running engine, as plan_at is); a scenario loses or breaks a part after that. F1a, F1b and F2 are re-expressed on
        complete plans: F1a fault = the dq part lost while the live price is 20 minutes old (clean twin: dq blocked by stale candles);
        F1b fault = the risk part lost while the Risk Authority would block (clean: risk.block_entries True); F2 = on-chain data 4 days old
        (fault: the hold fails and the target drops to 0; clean: the hold keeps 50%). The policy (guards_ref_d9.FailPolicy: plan age <=
        900 s, live price age <= 120 s, dq present and unblocked, risk present without block_entries, on-chain age <= 3 days, manifest hash
        = the approved one; a part may be 'off' only if the approved manifest says so; any error = incomplete) wraps the venue's place():
        a refused buy is not sent (CexError not_sent, so the bot asks again next step); a sell is never refused. Detection = the first
        tick at or after the onset at which the policy's own reading of the plan finds a problem (steps from the onset); the
        differential reading of the gap study (fault run vs clean twin) is printed beside. "Every fault detected" = F1a, F1b and F2 (the
        faults the metric line names: "detection steps for F1/F2"); for the other 19 primary faults the policy is expected to stay silent
        (their plans are complete) and is run to count blocked exits and false denials; the strict reading (all 22 detected) is printed
        beside and cannot hold by construction. "Blocked exits" = sells refused by the policy in any run (fault or clean) of the 24 pairs.
        D9.1-ref: the same three plan-fault pairs with the policy only recording (the bot copy's own code decides): buys sent after onset.
D-D9-3  D9.1 (b) staleness replay. The hooked V7ns engine (lib_engine's transformation plus three patterns written here: a per-bar stale
        mask; on a stale bar a core buy decision is not executed and is kept pending; the pending buy is executed at the first fresh bar
        of the same day at that bar's close, for the decision's target, if it still clears the band and the minimum; a new day's
        decision replaces it; the range bid is not placed on a stale bar; sells are never touched). A bar is stale when (i) the plan's
        candles are older than 900 s at the bar (data.dq_candles_max_s), measured from the store's minutes (a minute the source never
        gave is a gap; flag-2 minutes are Bitstamp's own REST history, so they count as present), or (ii) the on-chain data are older
        than 3 days at the bar (onchain_hold_days): age = the bar's UTC date minus the date of the latest Coin Metrics row published by
        then. Publication time of a row = its AssetCompletionTime when that lies between the end of the row's day and 30 days later
        (real-time completion; the earlier rows carry the 2021-02-26 backfill time) and otherwise the end of the row's day (nominal,
        no lag). The engine builds its 5-minute bars only where minutes exist, so (i) cannot be stale at any bar the engine acts on: a
        gap over the decision already moves the engine's decision to the first bar with data. That deferral is part of V7ns itself; it is
        counted and printed (decisions whose first bar of the day is later than 00:20 UTC) but adds no delay here. Primary: 85 USD,
        cex0, the price-dependent minimum, 2014-01-01 to 2025-12-08; 250 and 1,000 USD printed beside. CAGR cost = CAGR(V7ns) -
        CAGR(gated) in points; MaxDD of both printed (descriptive). Pass (as written): F1a, F1b, F2 detected, 0 blocked exits, CAGR cost
        <= 0.5 point at 85 USD.
D-D9-4  D9.2. On the bot copy (b_D9_gap.py), 60-second ticks, 90 USD, mock price 48,500. Supervised loops: executor (the bot's step),
        engine (the plan publisher), feed (the live price), guardian. guards_ref_d9.Supervisor: R = 3 restarts in T = 600 s (the
        note's example "3 in 10 minutes"), hang = no completed step for more than 90 s; the failure that would need a 4th restart within
        600 s escalates to REDUCING and the loop is left stopped. REDUCING: buys refused at the venue wrapper; an independent exit path
        (guards_ref_d9.reduce_order through the venue client, not the failing loop) sells the excess over the last published target
        with a limit at the bid, IOC, every minute. Scenarios (onset after 12 minutes at the old target; 60 minutes after it): F24
        (_guards raises every step; guards_failclosed off so the exception leaves the step, the V0.10 path), F42 persistent and transient
        (the executor hangs; persistent = every restarted process hangs), the executor's step raising at entry, the engine, feed and
        guardian loops raising persistently; each with the target falling from 50% to 0% (an exit wanted); F24 and the engine fault also
        with the target rising from 0% to 50% (an entry wanted: no buy after escalation). Metrics per scenario: minutes with exposure >
        target + 1 lot (0.00026 BTC) after escalation (the escalation minute included), blocked exposure-reducing sells (sells refused by
        any D9 component), restarts per hour. Pass: in every exit scenario 0 blocked reducing sells and 0 minutes above target + 1 lot
        after escalation; in the entry scenarios 0 blocked sells and 0 buys after escalation. So that the rule cannot hold vacuously, a
        persistent exit scenario that never escalates also fails unless its exposure is within target + 1 lot at the end of its hour. D9.2-ref (reported): F24 and F42
        persistent with the bot's own restart-without-budget supervisor and no REDUCING; F24 with the V0.11 default guards_failclosed on.
D-D9-5  D9.3. (1) A Hypothesis RuleBasedStateMachine (hypothesis 6.175.0 from cache/pylib) on an in-process mock venue with CEX.IO's
        semantics as tests/mock_cex.py has them (book = price -+ 5 USD, a crossing limit fills at once at the touch, the same client id
        sent again returns the existing order, a cancel of a final order is a no-op answered OK), plus an event channel to the executor:
        acks, fills and cancel acks. Rules: new target (0, .25, .5, .75, 1), price move (-3..+3%, kept within 40,000-80,000), thin book
        (the next crossing order fills half; the rest rests at the touch), venue fill of a resting order, dropped event, duplicated
        event, reordered events, late fill after cancel (a resting order fills just before its cancel; the fill message arrives after
        the cancel ack), harvest lot opened or closed (a typed reservation, BTC the sleeve holds by design), restart (the executor's
        memory is lost; it reloads what it persisted at its last cycle end), and an executor cycle. Account 1,000 USD at 50,000 USD.
        System under test: guards_ref_d9.Reconciler with marketable limits; benchmark (D9.3-ref): guards_ref_d9.EventExecutor with
        the same rule on its own event books, driven by the same rule sequence on its own venue. Metrics: cycles to converge after one
        lost event (the first executor cycle after the drop at whose end |venue BTC + own in-flight - desired| <= 1 lot), max exposure
        error = max of that in-flight-inclusive error over cycle ends at least 2 cycles after the last disturbance (any rule other than
        a cycle; every rule is followed by 0-3 executor cycles drawn by Hypothesis), duplicate exposure = cycle ends at which the
        executor's own fills of that cycle moved venue BTC past desired by more than 1 lot, working harvests dismantled = BTC of
        reservations sold by the executor (printed). A lost event = a fill, ack or cancel ack dropped in delivery; the count starts at the
        cycle of the actual loss; a loss less than 3 cycles before the end of its example is censored and a loss followed by another
        before convergence is superseded (both counts printed). 5 seeds (Hypothesis seeds 20261216+903 + 0..4), 300 examples each, 40
        steps each, generate phase only (no shrinking). Pass on every seed: every lost
        event converged within 2 cycles, max error <= 1 lot, 0 duplicate exposure. (2) CEX.IO replay for false alarms: the same
        reconciler as a maker-first chase (post-only at the touch, cancel then re-place when the touch moves away, a crossing limit after
        240 minutes, as V0.10's h4) on the synthetic replay book of L.12, executing V7ns's daily core trades (85 USD, cex0) from their
        decision bar; a shadow event-books executor fed the same venue answers. False alarm = a cycle end at which event books and venue
        truth differ by more than 1 lot, or a duplicate exposure, or an in-flight-inclusive error above 1 lot 2 cycles after the last
        decision or reprice. Decision windows 2024-09-30..2025-12-08 (section 14); S3 2025-12-09..2026-12-09 reported (descriptive,
        kill-only). Replay is run on the chase windows only (no order, no event, no alarm possible between them).
D-D9-6  D9.4. guards_ref_d9.GuardStore (journal line fsync'd before the effect, a snapshot by atomic replace every 25 operations,
        journal cut after it; a torn last line is an operation that never happened). Guards armed in turn (6): a sleeve's loss-budget
        peak and stop flag, the daily order counter, HALTED, REDUCING, an override expiry, a model-expiry clock; plus the restart counter
        in every run. 1,000 kill/restart cycles per armed guard (6,000), each: a random operation sequence of 5-60 operations from the
        guard's mix, a kill at a uniformly random kill point (before the journal write, mid-line, after the line before the effect,
        mid-snapshot, after the snapshot write before the replace, after the replace before the journal cut, or between operations),
        a restart after a log-uniform delay of 1 s to 24 h (the restart writes its own 'restart' record, as the supervisor would).
        Compared: the restored state against the state as committed before the kill (every key; the restart record is the one expected
        difference), and the verdict on a risk-adding order of the armed sleeve at the restart time under the restored state against the
        verdict under the pre-kill committed state evaluated at the same time. Pass: 0 restarts with a differing state and 0 risk-adding
        orders the pre-kill state would have denied. Files in a scratch folder, deleted after the run.
D-D9-7  D9.5. guards_ref_d9.SafetyGate over the six computations (risk field, authority envelope, guardian stall check, the P&L of the
        kill rule, the price-band reference, the data age), each returning (value, as_of) through failclosed(); maximum ages: risk and
        P&L 900 s, envelope 1 day, guardian, band reference and data age 120 s. Injection: one fault per function per run (raise, NaN in
        the value, None, stale as_of, the NOT_READY marker), 6 x 5 cells x 50 runs (25 buy decisions, 25 sell decisions, drawn without
        replacement from the clean replay's decision days by seed 20261216+905): a run passes if its buy is refused and an alert is
        recorded, and its sell goes out. Clean replay for false denials: every V7ns core decision 2014-01-01..2025-12-08 (85 USD, cex0)
        with the six computations evaluated on the engine's own state and the store's minutes at the decision bar (risk: no block,
        max_buy_usd = cash; envelope: max exposure 1.0; guardian beat 30 s old; P&L: the account's return since the previous decision;
        band reference: the bar's close, the order at the same close; data age: the bar end minus the end of its last minute); false
        denial = a denial by the fail-closed layer on clean data. Legitimate rule verdicts (the kill rule at a 5% loss, the band, the
        envelope) are counted apart and printed; they are not false denials. Pass: 0 risk-adding orders after any injection, 0 blocked
        exits, 0 false denials.
D-D9-8  D9.6. guards_ref_d9.FlowBrake: half-life 5 cycles; ratio test r = 2 with E_send >= 0.3; co-movement test theta = 0.5 on the
        EWMA of unmatched messages per cycle: each send still unacked more than 1 cycle after it was sent (counted in every cycle it
        stays unacked), each cancel for an order already final by the confirms seen (or answered by an error), each fill message beyond
        its order's quantity (an echo; weight 1/alpha, a single overfill being impossible in normal flow), each new order no intent
        explains (sent while its intent has a live order, or after the intent's confirmed fills cover it), and each live order above the
        active intents. Values set by design before any run (a persistent one-per-cycle mismatch crosses theta at the 5th cycle; an
        isolated one does not); checked only on synthetic streams; no calibration on real data. Normal order stream: V7ns at 85 USD,
        cex0: the core trades executed by the maker-first chase of D-D9-5 on the synthetic replay book (L.12, through replay_book_d9) and
        the range bid's orders and fills from the engine's own order log (placed and acked at the bar, filled or expiring venue-side, the
        lot's sale a crossing order acked and filled at once); a bid event inside a chase window joins that minute's cycle. 1 cycle = 1
        minute; idle minutes decay the EWMAs in closed form. False halts counted on 2017-08-17..2025-12-08 (8.31 simulated years) with no
        fault (after a halt the brake is reset and counting goes on). Injections, 50 per fault type (seed 20261216+906), each in a
        randomly drawn chase window, starting 1 minute after the decision; the faulty behaviour continues after the chase completes (the
        broken loop does not see completion) until a halt, 30 cycles after its first effect, or 240 cycles: a resend storm below D8.5's
        caps (one extra copy of the working order per cycle at the venue's minimum size, post-only at the touch, the previous extra
        cancelled each cycle; D8.5's caps as documented in guards_ref.py's Throttle: 16 orders per intent per day and notional <= plan
        + 1 lot with final unfilled orders counted 0 after 30 s; an injection is "below D8.5's caps" when its extras are at most 1 lot,
        i.e. price >= 38,462 USD, and its orders at detection are at most 16; the share is printed and the pass is also read on that
        subset), the venue stops acking (orders and cancels are processed, their answers are lost; status reads still work and are not
        acks), duplicate fill echoes (every fill message delivered twice), a cancel storm (one extra cancel per cycle for an order
        already final). Detection delay = cycles from the fault's first effect (the first unacked send, extra order, echo or extra
        cancel) to the halt; a fault with no effect in its window is printed as not observable. Pass: every observable injection
        detected within 10 cycles and false halts <= 1 per simulated year. The replay has no network noise (no late or lost answer
        without a fault), so its false-halt count is a lower bound for live use.
D-D9-9  The replays read no S3 outcome except D9.3's S3 slice (reported); one vault_open is counted for the batch (2.9).
D-D9-10 lib.replay_book (L.12) is broken under pandas 3.0.5 (every row stamped t = 61: the minute index is datetime64[s] and lib divides
        asi8 by 10**9; and days before 2024-09-30 raise inside lib.cex_quotes). lib.py is not edited: D9 uses replay_book_d9, a corrected
        copy with the same rows (found while building the D9.6 harness on synthetic rows, before any real replay ran).
REGISTER: D9.1-D9.6 'test' rows in family deterministic, passed iff their pass rule holds on every seed; D9.1-ref, D9.2-ref, D9.3-ref
'variant' rows, 'ran'. Every consequence is a shadow default or an owner proposal (2.12, section 14); none weakens an exit."""
import os, sys, json, time, math, pickle, shutil, subprocess, tempfile, random, bisect
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
import lib_engine as LE
import guards_ref_d9 as GR

BATCH = 'D9'
OUTD = os.path.join(lib.OUT, 'D9')
SEEDS = {f'D9.{i}': lib.seed_of(900 + i) for i in range(1, 7)}
LOT = GR.LOT
S2_END = lib.T('2025-12-08')
REPLAY0 = lib.T('2017-08-17')
CEX0 = lib.T('2024-09-30')
PRE_END_X = lib.T('2025-12-09')
S3Q_END_X = lib.T('2026-12-10')
SCRATCH = os.path.join(lib.SCRATCH, 'd9run')
PORT = 9387


def code_files():
    fs = ['b_D9.py', 'b_D9_gap.py', 'guards_ref_d9.py', 'lib.py', 'lib_engine.py', 'lib_stats.py'] + [os.path.join('d9gap', f) for f in ('harness.py', 'frame.py', 'scen.py', 'inv.py')]
    return [os.path.join(HERE, f) for f in fs]


def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.floating, float)):
        x = float(x)
        if np.isnan(x): return None
        return x if np.isfinite(x) else ('inf' if x > 0 else '-inf')
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, (pd.Timestamp,)): return str(x)
    if isinstance(x, np.ndarray): return jsonable(x.tolist())
    return x


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


# =================================================================================== registration (2.9)
ARMS = {
    'D9.1': ('test', 'D9.1 rule_enforcement_reliability-H2: asymmetric fail policy (batch D9)'),
    'D9.1-ref': ('variant', 'D9.1-ref rule_enforcement_reliability-H2: the bot copy\'s own code on F1a, F1b, F2 (reported, no decision) (batch D9)'),
    'D9.2': ('test', 'D9.2 rule_enforcement_reliability-H6: restart budget with exit-preserving escalation (batch D9)'),
    'D9.2-ref': ('variant', 'D9.2-ref rule_enforcement_reliability-H6: no budget, no REDUCING; V0.11 guards_failclosed (reported, no decision) (batch D9)'),
    'D9.3': ('test', 'D9.3 rule_enforcement_reliability-H7: level-triggered reconcile (batch D9)'),
    'D9.3-ref': ('variant', 'D9.3-ref rule_enforcement_reliability-H7: event-driven executor benchmark on the same sequences (reported, no decision) (batch D9)'),
    'D9.4': ('test', 'D9.4 oss_bots_architecture-H9V: restart-persistent safety state (batch D9)'),
    'D9.5': ('test', 'D9.5 oss_bots_architecture-H10V: safety computations fail closed (batch D9)'),
    'D9.6': ('test', 'D9.6 patents_formal-H11V: send-versus-confirm flow brake (batch D9)'),
}
WIN = {'D9.1': (lib.T('2014-01-01'), S2_END), 'D9.1-ref': (), 'D9.2': (), 'D9.2-ref': (), 'D9.3': (CEX0, lib.T('2026-12-09')), 'D9.3-ref': (),
       'D9.4': (), 'D9.5': (lib.T('2014-01-01'), S2_END), 'D9.6': (REPLAY0, S2_END)}


def arm_config(arm):
    base = dict(batch=BATCH, arm=arm, seed=SEEDS.get(arm.split('-')[0]), lot=LOT)
    if arm.startswith('D9.1'): base.update(policy=dict(plan_max_age_s=900, px_max_age_s=120, candles_max_s=900, oc_max_days=3), scen='22 primary (24 pairs)', mock_fee=.0025,
                                          engine=dict(capitals=[85, 250, 1000], ex='cex0', start='2014-01-01', end='2025-12-08', oc_realtime_max_days=30, decision_late_min=20))
    if arm.startswith('D9.2'): base.update(R=3, T=600, hang_s=90, tick_s=60, minutes=60, warm=12, usd=90)
    if arm.startswith('D9.3'): base.update(seeds=5, examples=300, steps=40, usd=1000, px=50000, grace=2, chase_fallback_min=240)
    if arm == 'D9.4': base.update(cycles_per_guard=1000, guards=6, snap_every=25, delay=[1, 86400])
    if arm == 'D9.5': base.update(runs_per_cell=50, faults=['raise', 'nan', 'none', 'stale', 'not_ready'], funcs=list(GR.SafetyGate.FUNCS), kill_loss=.05, band=.01)
    if arm == 'D9.6': base.update(h=5, r=2.0, s_min=.3, theta=.5, ack_wait=1, inj_per_fault=50, faults=['resend', 'noack', 'echo', 'cancel_storm'], d85=dict(k=16, m=1., settle_s=30))
    return base


def register_all():
    REG = lib.register(); K = {}
    for arm, (kind, name) in ARMS.items():
        K[arm] = REG.register('deterministic', name, arm_config(arm), WIN[arm], code_files(), kind=kind)
    return REG, K


# =================================================================================== D9.1 (b): the staleness replay on the hooked engine
D9_ENGINE_PATTERNS = [
    ('def engine_x(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, _band, _minabs, _minfrac, _minbtc, _bm):',
     'def engine_d9(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, _band, _minabs, _minfrac, _minbtc, _bm, _stl, _cnt):'),
    ('sent = 0.; cur = -1\n', 'sent = 0.; cur = -1; pend = 0; ptgt = 0.\n'),
    ('            if abs(d_) >= _band * Wc and abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n                w0 = abs(d_); rs_ = 0\n',
     '            pend = 0\n'
     '            if d_ > 0 and _stl[t] > 0 and abs(d_) >= _band * Wc and abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n'
     '                pend = 1; ptgt = E5[t]; _cnt[0] += 1; drs[dd] = 6; d_ = 0.\n'
     '            if abs(d_) >= _band * Wc and abs(d_) >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n                w0 = abs(d_); rs_ = 0\n'),
    ('        if ws[t] and t >= rh0 and st == 0 and okb[t] and bL[t] == bL[t]:\n',
     '        if pend == 1 and not newday[t] and _stl[t] == 0:\n'
     '            pend = 0\n'
     '            Wc = cash + (btc + q_) * C[t] + sq * (sent - C[t]); d_ = ptgt * Wc - btc * C[t]\n'
     '            if d_ > 0 and d_ >= _band * Wc and d_ >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n'
     '                d_ = min(d_, capd * Vd[t] * C[t]); d_ = min(d_, cash / (1 + taker))\n'
     '                if d_ >= max(_minabs, _minfrac * Wc, _minbtc * C[t]):\n'
     '                    q = d_ / C[t]; cash -= d_ * (1 + taker); btc += q; lt.append(t); lk.append(0); ls.append(1); lp.append(C[t]); lq.append(q); lm.append(0); dexe[day[t]] += d_; _cnt[1] += 1\n'
     '                else:\n                    _cnt[2] += 1\n'
     '            else:\n                _cnt[2] += 1\n'
     '        if ws[t] and t >= rh0 and st == 0 and okb[t] and bL[t] == bL[t] and _stl[t] > 0 and share * _bm[t] > 0:\n'
     '            _cnt[3] += 1\n'
     '        if ws[t] and t >= rh0 and st == 0 and okb[t] and bL[t] == bL[t]:\n'),
    ('            n = min(share * _bm[t] * cash, caps * Vd[t] / 6 * C[t])\n', '            n = min(share * _bm[t] * (1. - _stl[t]) * cash, caps * Vd[t] / 6 * C[t])\n'),
]
D9_SIM_PATTERNS = [('def simulate_x(_X, ', 'def simulate_d9(_X, '),
                   ('_BM(_X, I, n))', '_BM(_X, I, n), _STL(_X, I, n), _X[\'_cnt\'])')]


def make_engine_d9():
    es = LE.ENGINE_SRC
    for a, b in D9_ENGINE_PATTERNS:
        if es.count(a) != 1: raise RuntimeError(f'D9 engine pattern count {es.count(a)}: {a[:70]}')
        es = es.replace(a, b)
    ns = dict(LE.W7.__dict__); exec(compile(es, 'engine_d9', 'exec'), ns); eng = ns['engine_d9']
    ss = LE.SIM_SRC
    for a, b in D9_SIM_PATTERNS:
        if ss.count(a) != 1: raise RuntimeError(f'D9 simulate pattern count {ss.count(a)}: {a[:70]}')
        ss = ss.replace(a, b)

    def _stl(X, I, n):
        m = X.get('stale')
        return np.zeros(n) if m is None else np.ascontiguousarray(np.asarray(m, np.float64))
    ns2 = dict(LE.W7.__dict__); ns2['_ENG'] = eng; ns2['_BM'] = LE._bm_bars; ns2['_STL'] = _stl; exec(compile(ss, 'simulate_d9', 'exec'), ns2)
    return ns2['simulate_d9']


SIM_D9 = None


def run_d9(key, stale=None, capital=85., ex='cex0', start='2014-01-01'):
    """the hooked V7ns engine with the D9 stale mask (lib_engine._run's argument handling, the price-dependent minimum below 1,000 USD)"""
    global SIM_D9
    lib.register().require(key)
    if SIM_D9 is None: SIM_D9 = make_engine_d9()
    B = LE.inputs(); I = B['I']; P = B['P']; TR = B['trips']
    X = dict(stale=stale, _cnt=np.zeros(4))
    for a, b in LE.min_rule_X(capital, 'auto').items(): X.setdefault(a, b)
    r = SIM_D9(X, I, start=start, capital=capital, F=B['F'], trips=TR[ex], rf=B['RF'] * 0., exchange=ex, funding=B['FUND'], P=P, short=0.)
    r['d9_counts'] = dict(denied_decisions=int(X['_cnt'][0]), delayed_buys_done=int(X['_cnt'][1]), delayed_buys_dropped=int(X['_cnt'][2]), bids_not_placed=int(X['_cnt'][3]))
    return r


def cm_publication():
    """Coin Metrics rows and their publication times (D-D9-3)"""
    d = pd.read_csv(os.path.join(lib.FROZEN, 'cm_btc.csv'), usecols=['time', 'AssetCompletionTime'])
    d['day'] = pd.to_datetime(d['time']).dt.tz_localize('UTC'); end = d['day'] + pd.Timedelta(days=1)
    ct = pd.to_datetime(d['AssetCompletionTime'], unit='s', utc=True)
    rt = (ct >= end) & (ct <= end + pd.Timedelta(days=30))
    d['pub'] = np.where(rt, ct.values.astype('datetime64[ns]'), end.dt.tz_localize(None).values.astype('datetime64[ns]'))
    d['pub'] = pd.to_datetime(d['pub']).dt.tz_localize('UTC'); d['realtime'] = rt
    return d[['day', 'pub', 'realtime']]


def stale_mask(I, P, end=S2_END):
    """per 5-minute bar: 1 where the plan is stale for entries (D-D9-3)"""
    bt = P.b.index; n = len(bt)
    # (i) candles: the end of the last minute at or before the bar's own data time. Every engine bar holds at least one minute, so the
    # candle age at a bar is the bar's own last minute; computed from the store's minutes to confirm it (counted, never stale).
    st_px = np.zeros(n, bool)
    # (ii) on-chain age by publication time
    cmp_ = cm_publication(); pub = cmp_.sort_values('pub')
    pub_t = pub['pub'].values.astype('datetime64[ns]').astype(np.int64); pub_day = pub['day'].values.astype('datetime64[ns]').astype(np.int64)
    run_max = np.maximum.accumulate(pub_day)              # the latest row date published by each publication time
    bt_ns = bt.values.astype('datetime64[ns]').astype(np.int64)
    j = np.searchsorted(pub_t, bt_ns, side='right') - 1
    last_day = np.where(j >= 0, run_max[np.clip(j, 0, None)], np.iinfo(np.int64).min)
    bar_day = (bt - pd.Timedelta(seconds=1)).floor('D').values.astype('datetime64[ns]').astype(np.int64)
    age = (bar_day - last_day) / 8.64e13
    st_oc = age > 3.0
    st = (st_px | st_oc).astype(np.float64)
    st[bt > end + pd.Timedelta(days=1)] = 0.
    nd = np.where(I['newday'])[0]; first_bar = bt[nd]; dday = (first_bar - pd.Timedelta(seconds=1)).floor('D')
    late = (first_bar - dday) > pd.Timedelta(minutes=20)
    in_w = (first_bar >= lib.T('2014-01-01')) & (first_bar <= end + pd.Timedelta(days=1))
    info = dict(bars=int(n), bars_in_window=int(((bt >= lib.T('2014-01-01')) & (bt <= end + pd.Timedelta(days=1))).sum()),
                stale_bars_candles=int(st_px.sum()), stale_bars_onchain=int((st_oc & (bt >= lib.T('2014-01-01')) & (bt <= end + pd.Timedelta(days=1))).sum()),
                stale_days_onchain=int(pd.Series(st_oc[(bt >= lib.T('2014-01-01')) & (bt <= end + pd.Timedelta(days=1))], index=bar_day[(bt >= lib.T('2014-01-01')) & (bt <= end + pd.Timedelta(days=1))]).groupby(level=0).max().sum()),
                cm_realtime_rows=int(cmp_['realtime'].sum()), cm_first_realtime=str(cmp_.loc[cmp_['realtime'], 'day'].min()) if cmp_['realtime'].any() else None,
                decisions_in_window=int(in_w.sum()), decisions_first_bar_after_0020=int((late & in_w).sum()),
                decision_deferral_hours_total=float(np.sum(((first_bar - dday)[late & in_w] - pd.Timedelta(minutes=5)).total_seconds()) / 3600.))
    return st, info


def cagr_mdd(v, start='2014-01-01', end=S2_END):
    v = v[(v.index >= lib.T(start)) & (v.index <= end)].dropna()
    yrs = (v.index[-1] - v.index[0]).days / 365.25
    cagr = (v.iloc[-1] / v.iloc[0]) ** (1 / yrs) - 1
    dd = (v / v.cummax() - 1).min()
    return float(cagr), float(dd)


def run_d91b(key):
    B = LE.inputs(); I = B['I']; P = B['P']
    st, info = stale_mask(I, P)
    out = dict(mask=info, runs={})
    for cap in (85., 250., 1000.):
        r0 = run_d9(key, stale=None, capital=cap); r1 = run_d9(key, stale=st, capital=cap)
        v0 = r0['days'].value; v1 = r1['days'].value
        c0, m0 = cagr_mdd(v0); c1, m1 = cagr_mdd(v1)
        out['runs'][f'{int(cap)}'] = dict(cagr_v7ns=c0, mdd_v7ns=m0, cagr_gated=c1, mdd_gated=m1, cagr_cost_pts=(c0 - c1) * 100, counts=r1['d9_counts'],
                                         counts_neutral=r0['d9_counts'])
    return out


def check_neutral(key):
    """structure check: the D9 engine with no stale bar reproduces lib_engine's V7ns at 85 USD (max abs difference of the daily values)"""
    r0 = run_d9(key, stale=None, capital=85.); r1 = LE.run('cex0', short=0., no_rf=True, capital=85., key=key)
    a = r0['days'].value; b = r1['days'].value
    return float((a - b.reindex(a.index)).abs().max())


# =================================================================================== D9.3: the mock venue and the state machine
class MV:
    """in-process mock venue with mock_cex's semantics (D-D9-5) and an event channel to the executor"""

    def __init__(self, px=50000., usd=1000., btc=0.):
        self.px = float(px); self.usd = float(usd); self.btc = float(btc); self.ords = {}; self.q = []; self.thin = False

    def book(self): return self.px - 5., self.px + 5.

    def _fill(self, o, q, p):
        if q <= 0: return
        if o['side'] == 'buy': self.usd -= q * p; self.btc += q
        else: self.usd += q * p; self.btc -= q
        o['filled'] += q
        if o['filled'] >= o['qty'] - 1e-12: o['status'] = 'filled'
        self.q.append(dict(kind='fill', cid=o['cid'], side=o['side'], qty=q, px=p))

    def place(self, cid, side, qty, price):
        if cid in self.ords: self.q.append(dict(kind='ack', cid=cid)); return
        b, a = self.book(); held = self._held_btc(); o = dict(cid=cid, side=side, qty=float(qty), price=float(price), filled=0., status='open'); self.ords[cid] = o
        if side == 'sell' and qty > self.btc - held + 1e-12: o['status'] = 'rejected'; self.q.append(dict(kind='reject', cid=cid)); return
        self.q.append(dict(kind='ack', cid=cid))
        if (side == 'buy' and price >= a) or (side == 'sell' and price <= b):
            q = qty / 2. if self.thin else qty; self.thin = False
            self._fill(o, q, a if side == 'buy' else b)

    def _held_btc(self):
        return sum(o['qty'] - o['filled'] for o in self.ords.values() if o['status'] == 'open' and o['side'] == 'sell')

    def cancel(self, cid):
        o = self.ords.get(cid)
        if o is not None and o['status'] == 'open': o['status'] = 'cancelled'
        self.q.append(dict(kind='cancel_ack', cid=cid))

    def fill_resting(self):
        for o in self.ords.values():
            if o['status'] == 'open':
                b, a = self.book(); self._fill(o, o['qty'] - o['filled'], b if o['side'] == 'buy' else a); return True
        return False

    def late_fill_then_cancel(self):
        """a resting order fills just before its cancel arrives: truth has the fill; the fill message is held back (returned)"""
        for o in self.ords.values():
            if o['status'] == 'open':
                b, a = self.book(); n0 = len(self.q); self._fill(o, o['qty'] - o['filled'], b if o['side'] == 'buy' else a)
                held = self.q[n0:]; del self.q[n0:]; return o['cid'], held
        return None, []

    def truth(self, prefix):
        return dict(btc=self.btc, usd=self.usd, open=[dict(cid=o['cid'], side=o['side'], qty=o['qty'], filled=o['filled']) for o in self.ords.values()
                                                       if o['status'] == 'open' and o['cid'].startswith(prefix)])

    def eq(self): return self.usd + self.btc * self.px


class Sys:
    """one system: a venue and an executor (kind 'lt' = Reconciler, 'ev' = EventExecutor), with the fault plumbing of the state machine"""

    def __init__(self, kind, px, usd):
        self.kind = kind; self.V = MV(px, usd, 0.); self.n = 0; self.res = {}; self.tgt = 0.
        self.R = GR.Reconciler(); self.E = GR.EventExecutor(); self.persist = None; self.save()
        self.inbox = []; self.drop = {}; self.dup = {}; self.reorder = False; self.held = []
        self.last_side = None; self.dismantled = 0.; self.n_dropped = 0

    def save(self):
        self.persist = json.dumps(dict(btc=self.E.btc, open=self.E.open, n=self.n))

    def restart(self):
        d = json.loads(self.persist); self.E = GR.EventExecutor(); self.E.btc = d['btc']; self.E.open = {k: dict(v) for k, v in d['open'].items()}
        self.inbox = []                                     # events received since the last save are lost with the process

    def desired(self):
        res = sum(self.res.values()); eq = self.V.eq(); core = max(0., eq - res * self.V.px)
        return res + self.tgt * core / self.V.px

    def inflight(self):
        return sum((o['qty'] - o['filled']) * (1 if o['side'] == 'buy' else -1) for o in self.V.ords.values() if o['status'] == 'open' and o['cid'].startswith(self.kind))

    def deliver(self):
        ev = list(self.V.q); self.V.q = []
        if self.reorder: ev = ev[::-1]; self.reorder = False
        out = []
        for e in ev:
            if self.drop.get(e['kind'], 0) > 0: self.drop[e['kind']] -= 1; self.n_dropped += 1; continue
            out.append(e)
            if self.dup.get(e['kind'], 0) > 0: out.append(dict(e)); self.dup[e['kind']] -= 1
        if self.held: out = out + self.held; self.held = []
        for e in out:
            self.E.on_event(e)

    def cycle(self):
        px = self.V.px; b, a = self.V.book()
        if self.kind == 'lt':
            p = self.R.plan(self.tgt, self.res, self.V.truth('lt'), px)
        else:
            p = self.E.plan(self.tgt, self.res, px, self.V.eq())
        for cid in p['cancel']:
            self.V.cancel(cid)
            if self.kind == 'ev' and cid in self.E.open: self.E.open[cid]['cancel_sent'] = True
        s = p['send']
        if s is not None:
            self.n += 1; cid = f'{self.kind}{self.n:06d}'; price = a if s['side'] == 'buy' else b
            if self.kind == 'ev': self.E.open[cid] = dict(side=s['side'], qty=s['qty'], filled=0., acked=False)
            self.V.place(cid, s['side'], s['qty'], price); self.last_side = s['side']
        self.deliver(); self.save()


def d93_machine(seed, examples, steps, records):
    sys.path.insert(0, os.path.join(lib.CACHE, 'pylib'))
    import hypothesis
    from hypothesis import strategies as st, settings, Phase, HealthCheck
    from hypothesis.stateful import RuleBasedStateMachine, rule, initialize, run_state_machine_as_test

    class M(RuleBasedStateMachine):
        @initialize()
        def init(self):
            self.S = {k: Sys(k, 50000., 1000.) for k in ('lt', 'ev')}
            self.rec = {k: dict(lost=[], max_err=0., dup=0, cycles=0, dismantled=0., since=99, pending_lost=None) for k in self.S}
            self.seq = []

        def _disturb(self, lost=False):
            for k in self.S:
                r = self.rec[k]; r['since'] = 0
                if lost: r['pending_lost'] = 0

        @rule(f=st.sampled_from([0., .25, .5, .75, 1.]), n=st.integers(0, 3))
        def new_target(self, f, n):
            for s in self.S.values(): s.tgt = f
            self._disturb(); self.seq.append(('target', f)); self._run_cycles(n)

        @rule(x=st.floats(-.03, .03), n=st.integers(0, 3))
        def price_move(self, x, n):
            for s in self.S.values(): s.V.px = float(min(80000., max(40000., s.V.px * (1 + x))))
            self._disturb(); self.seq.append(('px', x)); self._run_cycles(n)

        @rule(n=st.integers(0, 3))
        def thin(self, n):
            for s in self.S.values(): s.V.thin = True
            self.seq.append(('thin',)); self._run_cycles(n)

        @rule(n=st.integers(0, 3))
        def venue_fill(self, n):
            for s in self.S.values(): s.V.fill_resting()
            self._disturb(); self.seq.append(('venue_fill',)); self._run_cycles(n)

        @rule(kind=st.sampled_from(['fill', 'ack', 'cancel_ack']), n=st.integers(0, 3))
        def drop_event(self, kind, n):
            for s in self.S.values(): s.drop[kind] = s.drop.get(kind, 0) + 1
            self._disturb(); self.seq.append(('drop', kind)); self._run_cycles(n)

        @rule(kind=st.sampled_from(['fill', 'ack']), n=st.integers(0, 3))
        def dup_event(self, kind, n):
            for s in self.S.values(): s.dup[kind] = s.dup.get(kind, 0) + 1
            self._disturb(); self.seq.append(('dup', kind)); self._run_cycles(n)

        @rule(n=st.integers(0, 3))
        def reorder(self, n):
            for s in self.S.values(): s.reorder = True
            self._disturb(); self.seq.append(('reorder',)); self._run_cycles(n)

        @rule(n=st.integers(0, 3))
        def late_fill_after_cancel(self, n):
            for s in self.S.values():
                cid, held = s.V.late_fill_then_cancel()
                if cid is not None: s.V.cancel(cid); s.held += held
            self._disturb(); self.seq.append(('late_fill',)); self._run_cycles(n)

        @rule(open_=st.booleans(), q=st.sampled_from([.00026, .0005, .001]), n=st.integers(0, 3))
        def harvest(self, open_, q, n):
            for s in self.S.values():
                if open_:
                    if s.V.usd >= q * s.V.px * 1.01: s.V.usd -= q * s.V.px; s.V.btc += q; s.res['hv'] = s.res.get('hv', 0.) + q
                elif s.res.get('hv', 0.) > 0:
                    qq = s.res['hv']; s.V.btc -= qq; s.V.usd += qq * s.V.px; s.res['hv'] = 0.
            self._disturb(); self.seq.append(('harvest', open_, q)); self._run_cycles(n)

        @rule(n=st.integers(0, 3))
        def restart(self, n):
            for s in self.S.values(): s.restart()
            self._disturb(); self.seq.append(('restart',)); self._run_cycles(n)

        @rule()
        def cycle(self):
            self._run_cycles(1)

        def _run_cycles(self, n):
          for _ in range(n):
            for k, s in self.S.items():
                nd0 = s.n_dropped; b0 = s.V.btc
                s.cycle()
                r = self.rec[k]; r['cycles'] += 1; r['since'] += 1
                if s.n_dropped > nd0:                       # an event was lost in this cycle's delivery: count the cycles after it
                    if r['pending_lost'] is not None: r['lost'].append('superseded')
                    r['pending_lost'] = -1; r['since'] = 0
                des = s.desired(); err = abs(s.V.btc + s.inflight() - des)
                if r['since'] >= 2: r['max_err'] = max(r['max_err'], err)
                if (s.V.btc > b0 + 1e-12 and s.V.btc > des + LOT + 1e-9) or (s.V.btc < b0 - 1e-12 and s.V.btc < des - LOT - 1e-9): r['dup'] += 1   # its own fills this cycle went past desired by > 1 lot
                core_btc = s.V.btc - s.res.get('hv', 0.)
                if core_btc < -1e-9: r['dismantled'] += -core_btc
                if r['pending_lost'] is not None and r['pending_lost'] >= 0:
                    r['pending_lost'] += 1
                    if err <= LOT + 1e-9: r['lost'].append(r['pending_lost']); r['pending_lost'] = None
                    elif r['pending_lost'] > 20: r['lost'].append(None); r['pending_lost'] = None
                elif r['pending_lost'] == -1: r['pending_lost'] = 0
            self.seq.append(('cycle',))

        def teardown(self):
            for k in self.S:
                r = self.rec[k]
                if r['pending_lost'] is not None: r['lost'].append('censored' if r['pending_lost'] < 3 else None)
            records.append({k: dict(lost=self.rec[k]['lost'], max_err=self.rec[k]['max_err'], dup=self.rec[k]['dup'], cycles=self.rec[k]['cycles'],
                                    dismantled=self.rec[k]['dismantled']) for k in self.S})

    hypothesis.seed(seed)(M)
    run_state_machine_as_test(M, settings=settings(max_examples=examples, stateful_step_count=steps, database=None, phases=[Phase.generate], deadline=None,
                                                   suppress_health_check=list(HealthCheck), derandomize=False, print_blob=False))


def run_d93_machine(n_seeds=5, examples=300, steps=40):
    out = {}
    for j in range(n_seeds):
        seed = SEEDS['D9.3'] + j; recs = []
        t0 = time.time(); d93_machine(seed, examples, steps, recs)
        S = {}
        for k in ('lt', 'ev'):
            raw = [x for r in recs for x in r[k]['lost']]; lost = [x for x in raw if x not in ('censored', 'superseded')]
            S[k] = dict(examples=len(recs), lost_events=len(lost), lost_censored=sum(1 for x in raw if x == 'censored'), lost_superseded=sum(1 for x in raw if x == 'superseded'),
                        lost_converged_le2=sum(1 for x in lost if x is not None and x <= 2),
                        lost_never=sum(1 for x in lost if x is None), lost_max_cycles=max([x for x in lost if x is not None], default=None),
                        max_err_lots=max(r[k]['max_err'] for r in recs) / LOT if recs else None, dup_cycles=sum(r[k]['dup'] for r in recs),
                        dismantled_btc=sum(r[k]['dismantled'] for r in recs), cycles=sum(r[k]['cycles'] for r in recs))
        out[str(seed)] = dict(S, wall_s=time.time() - t0)
        log('D9.3 machine seed', seed, 'done')
    return out


# =================================================================================== the replay chase (D9.3 replay, D9.6 normal stream)
_RV = None


def replay_venue_cls():
    global _RV
    if _RV is None: _RV = lib.snap('replayvenue')
    return _RV


def minute_ts(t): return int(pd.Timestamp(t).timestamp())


def core_trades(r, t0, t1):
    L = r['L']; L = L[(L.track == 'CORE') & (L.time >= t0) & (L.time < t1)]
    return [(pd.Timestamp(x.time), 'buy' if x.side == 'BUY' else 'sell', float(x.btc)) for x in L.itertuples()]


def bid_events(r, t0, t1):
    """the range bid's order events from the engine's own log: placement, then fill or venue-side expiry; the lot's sale"""
    O = r['orders']; ev = []
    O = O[(O.placed >= t0) & (O.placed < t1)]
    for x in O.itertuples():
        ev.append((pd.Timestamp(x.placed), 'bid_place'))
        if x.outcome == 1 and pd.notna(x.end): ev.append((pd.Timestamp(x.end), 'bid_fill'))
        elif pd.notna(x.end): ev.append((pd.Timestamp(x.end), 'bid_end'))
    L = r['L']; S = L[(L.track == 'BID') & (L.side == 'SELL') & (L.time >= t0) & (L.time < t1)]
    for x in S.itertuples(): ev.append((pd.Timestamp(x.time), 'bid_sell'))
    return sorted(ev)


class Chase:
    """the maker-first chase (V0.10 h4) as a level-triggered reconciler on a ReplayVenue: desired = the BTC at the window start + the
    trade; each minute: read the venue (the order's state), cancel when the touch has moved away, re-place at the touch the minute after,
    a crossing limit after `fallback` minutes. Reports what it sent and what the venue answered, through `fault` (D9.6)."""

    def __init__(self, V, side, qty, t0, fallback=240, tag='c', fault=None):
        self.V = V; self.side = side; self.qty = float(qty); self.t0 = t0; self.fb = fallback; self.tag = tag; self.fault = fault
        self.start_btc = V.bal['BTC']; self.desired = self.start_btc + (qty if side == 'buy' else -qty)
        self.work = None; self.n = 0; self.done = False; self.seen = {}; self.final = set(); self.books = self.start_btc
        self.extras = []; self.last_change = 0

    def cycle(self, t, c):
        """one minute; returns the counts for the brake"""
        V = self.V; ev = dict(sent_orders=[], sent_cancels=0, acks=[], cancel_acks=0, bad_cancels=0, echo_fills=0, fills=0, unexplained=0)
        noack = self.fault is not None and self.fault['kind'] == 'noack' and t >= self.fault['t']
        # fills since the last read (status reads always work)
        for cid in list(self.seen.keys()):
            o = V.ords.get(cid)
            if o is None: continue
            df = o['filled'] - self.seen[cid]
            if df > 1e-12:
                self.seen[cid] = o['filled']; ev['fills'] += 1; self.books += df if o['side'] == 'buy' else -df
                if self.fault is not None and self.fault['kind'] == 'echo' and t >= self.fault['t']:
                    ev['echo_fills'] += 1; self.fault.setdefault('first', c); self.books += df if o['side'] == 'buy' else -df
            if o['status'] != 'open': self.final.add(cid)
        if self.work is not None and self.work in self.final: self.work = None
        rem = self.desired - V.bal['BTC']; rem = rem if self.side == 'buy' else -rem
        q = V._quote(); bid, ask = q['bid'], q['ask']; ref = (bid + ask) / 2
        mq = GR.min_qty(ref)
        # the resend storm's extras: cancel the previous extra, send a new one (minimum size, post-only at the touch)
        if self.fault is not None and self.fault['kind'] == 'resend' and t >= self.fault['t']:      # the faulty loop does not see completion
            for x in self.extras:
                if V.ords.get(x, {}).get('status') == 'open': V.cancel(x); ev['sent_cancels'] += 1; ev['cancel_acks'] += 1
            self.extras = []
            self.n += 1; cid = f'{self.tag}x{self.n}'; pr = bid if self.side == 'buy' else ask
            xq = GR.floor_q(mq * 1.0001) if mq > LOT else LOT
            V.place(cid, self.side, 'Limit', xq, pr, 'GTC', None, extra=dict(postOnly=True))
            self.seen[cid] = 0.; self.extras.append(cid); ev['sent_orders'].append(cid); ev['acks'].append(cid); self.fault.setdefault('first', c)
            ev['unexplained'] += 1                         # a new order sent while the intent has a live order or is already covered
            self.fault['extra_le_lot'] = self.fault.get('extra_le_lot', True) and xq <= LOT + 1e-12
        if self.fault is not None and self.fault['kind'] == 'cancel_storm' and t >= self.fault['t'] and self.final:
            x = sorted(self.final)[0]; V.cancel(x); ev['sent_cancels'] += 1; ev['bad_cancels'] += 1; self.fault.setdefault('first', c)
        if rem < mq - 1e-12:
            if self.work is not None:
                V.cancel(self.work); ev['sent_cancels'] += 1
                if not noack: ev['cancel_acks'] += 1
                self.work = None
            self.done = True
        elif self.work is None:
            self.n += 1; cid = f'{self.tag}{self.n}'
            late = (t - self.t0) >= self.fb * 60
            if late: pr = ask * 1.001 if self.side == 'buy' else bid * .999; ex = None
            else: pr = bid if self.side == 'buy' else ask; ex = dict(postOnly=True)
            qq = GR.floor_q(rem)
            o = V.place(cid, self.side, 'Limit', qq, pr, 'GTC', None, extra=ex)
            self.seen[cid] = 0.; ev['sent_orders'].append(cid)
            if noack: self.fault.setdefault('first', c)
            else: ev['acks'].append(cid)
            if o.get('status') == 'open': self.work = cid
            else:
                self.final.add(cid)
                df = V.ords[cid]['filled']
                if df > 1e-12:
                    self.seen[cid] = df; ev['fills'] += 1; self.books += df if self.side == 'buy' else -df
        else:
            o = V.ords[self.work]
            away = (self.side == 'buy' and bid > o['price'] + 1e-9) or (self.side == 'sell' and ask < o['price'] - 1e-9)
            if away or (t - self.t0) >= self.fb * 60 and o.get('type') != 'cross':
                V.cancel(self.work); ev['sent_cancels'] += 1
                if not noack: ev['cancel_acks'] += 1
                self.final.add(self.work); self.work = None
        live = sum(1 for x, o in V.ords.items() if x.startswith(self.tag) and o['status'] == 'open')
        ev['live'] = live; ev['intents'] = 0 if self.done else 1
        return ev


def replay_book_d9(day0, day1, top_qty=.01, level_bp=1., pad_bp=2.2):
    """corrected copy of lib.replay_book (L.12; D-D9-10). Under pandas 3.0.5 the store's minute index is datetime64[s], so lib's
    `index.asi8 // 10**9 + 60` stamps every row t = 61, and for days before 2024-09-30 lib.cex_quotes fails on its empty range
    (iloc on an empty frame). Here: the same rows (the touch from alt_day CEX.IO best bid and ask where a quote minute exists, else the
    Bitstamp minute close -+ 2.2 bp, stamped at the minute's end; top-level sizes 0.01 BTC, the next level 1 bp deeper; one trade row
    a minute from the Bitstamp minute low, high and volume split half and half), with the times in epoch seconds through as_unit('s')
    and the quote read only where the range reaches 2024-09-30."""
    m = lib.minutes(day0, day1)
    mi = m.index.as_unit('s')
    t = (mi.asi8 + 60).astype(np.int64)
    B = pd.DataFrame(dict(t=t, bid=(m.close * (1 - pad_bp * 1e-4)).values, ask=(m.close * (1 + pad_bp * 1e-4)).values), index=mi)
    if pd.Timestamp(day1) > CEX0:
        try: q = lib.cex_quotes(max(pd.Timestamp(day0), CEX0), day1)
        except IndexError: q = None
        if q is not None and len(q):
            q = q.copy(); q.index = q.index.as_unit('s')
            qi = q.index.intersection(B.index)
            B.loc[qi, 'bid'] = q.loc[qi, 'bid'].values; B.loc[qi, 'ask'] = q.loc[qi, 'ask'].values
            extra = q.index.difference(B.index)
            if len(extra):
                E = pd.DataFrame(dict(t=(extra.asi8 + 60).astype(np.int64), bid=q.loc[extra, 'bid'].values, ask=q.loc[extra, 'ask'].values), index=extra)
                B = pd.concat([B, E]).sort_index()
    B['bq1'] = top_qty; B['aq1'] = top_qty; B['b1'] = B.bid * (1 - level_bp * 1e-4); B['a1'] = B.ask * (1 + level_bp * 1e-4)
    vol = m.volume.where(m.flag != 1, 0.)
    book = [tuple(float(v) for v in r) for r in B[['t', 'bid', 'ask', 'bq1', 'aq1', 'b1', 'a1']].itertuples(index=False)]
    trades = [(float(a), float(b), float(c), float(d) / 2, float(d) / 2) for a, b, c, d in zip(t, m.low.values, m.high.values, vol.values)]
    return book, trades


def replay_rows(t0, t1):
    day0 = (t0 - pd.Timedelta(minutes=5)).floor('D'); day1 = (t1 + pd.Timedelta(days=1)).floor('D')
    return replay_book_d9(day0, day1)


def run_window(RV, t0, side, qty, t_end, fault=None, brake=None, check=None, tag='c'):
    """replay one chase from its decision bar until done, the next decision or t_end; returns stats"""
    book, trades = replay_rows(t0, t_end)
    if not book: return dict(skipped=True)
    V = RV.ReplayVenue(book, trades, fm=0., ft=0., bal={'USD': 1e7, 'BTC': 1e3}, max_orders_day=10 ** 6, t0=minute_ts(t0))
    C = Chase(V, side, qty, minute_ts(t0), tag=tag, fault=fault)
    t = minute_ts(t0); tend = minute_ts(t_end); c = 0; stats = dict(cycles=0, alarms=0, err_alarms=0, dup=0, halts=None, sends=0, done=False)
    last_dist = 0
    while t < tend:
        t += 60; c += 1; V.step(t)
        ev = C.cycle(t, c); stats['cycles'] += 1; stats['sends'] += len(ev['sent_orders']) + ev['sent_cancels']; stats['orders'] = stats.get('orders', 0) + len(ev['sent_orders'])
        if brake is not None:
            why = brake.cycle(t, ev['sent_orders'], ev['sent_cancels'], ev['acks'], ev['cancel_acks'], ev['bad_cancels'], ev['echo_fills'], ev['live'], ev['intents'], ev['unexplained'])
            if why and stats['halts'] is None: stats['halts'] = (c, why)
        if check is not None:
            btc = V.bal['BTC']; infl = sum((o['qty'] - o['filled']) * (1 if o['side'] == 'buy' else -1) for x, o in V.ords.items() if x.startswith(tag) and o['status'] == 'open')
            if abs(C.books - btc) > LOT + 1e-9: stats['alarms'] += 1
            over = (btc - C.desired) if side == 'buy' else (C.desired - btc)
            if over > LOT + 1e-9: stats['dup'] += 1
            if ev['sent_orders'] or ev['sent_cancels']: last_dist = c
            if not C.done and c - last_dist >= 2 and abs(btc + infl - C.desired) > LOT + 1e-9: stats['err_alarms'] += 1
        if C.done:
            stats['done'] = True
            if fault is None: break
        if fault is not None and brake is not None and brake.halted is not None: break
        if fault is not None and (c > 240 or (fault.get('first') is not None and c - fault['first'] > 30)): break
    stats['first_effect'] = None if fault is None else fault.get('first')
    stats['books_minus_truth'] = C.books - V.bal['BTC']
    return stats


def run_d93_replay(r):
    RV = replay_venue_cls(); out = {}
    for lab, (a, b) in dict(pre=(CEX0, PRE_END_X), S3=(PRE_END_X, S3Q_END_X)).items():
        tr = core_trades(r, a, b); tot = dict(windows=0, cycles=0, alarms=0, err_alarms=0, dup=0, not_done=0)
        for i, (t0, side, q) in enumerate(tr):
            t_end = tr[i + 1][0] if i + 1 < len(tr) else min(b, t0 + pd.Timedelta(days=1))
            t_end = min(t_end, t0 + pd.Timedelta(days=1))
            s = run_window(RV, t0, side, q, t_end, check=True, tag='c')
            if s.get('skipped'): continue
            tot['windows'] += 1; tot['cycles'] += s['cycles']; tot['alarms'] += s['alarms']; tot['err_alarms'] += s['err_alarms']; tot['dup'] += s['dup']
            tot['not_done'] += 0 if s['done'] else 1
        out[lab] = tot
        log('D9.3 replay', lab, 'windows', tot['windows'])
    return out


# =================================================================================== D9.4
GUARD_MIX = ['peak', 'day_orders', 'halted', 'reducing', 'override', 'model']


def d94_ops(rng, g, t, n):
    ops = []; day = time.strftime('%Y-%m-%d', time.gmtime(t)); eq = 100.
    for i in range(n):
        t += float(rng.uniform(1, 600)); day = time.strftime('%Y-%m-%d', time.gmtime(t)); u = rng.random()
        if g == 'peak' or u < .15:
            eq = eq * float(np.exp(rng.normal(0, .03))); ops.append(dict(op='equity', sleeve='harvest', eq=eq, budget=.10, t=t))
        elif g == 'day_orders' or u < .3: ops.append(dict(op='order', day=day, t=t))
        elif g == 'halted' or u < .4: ops.append(dict(op='state', state=GR.HALTED, why='test halt', t=t))
        elif g == 'reducing' or u < .5: ops.append(dict(op='state', state=GR.REDUCING, why='restart budget', t=t))
        elif g == 'override' or u < .6: ops.append(dict(op='override', key='block:harvest', exp=t + float(rng.uniform(60, 172800)), t=t))
        elif g == 'model' or u < .7: ops.append(dict(op='model', model='harvest', exp=t + float(rng.uniform(60, 172800)), t=t))
        else: ops.append(dict(op='order', day=day, t=t))
    return ops, t


class Killed(Exception): pass


def run_d94(seed, cycles=1000):
    rng = np.random.default_rng(seed); root = os.path.join(SCRATCH, 'd94'); os.makedirs(root, exist_ok=True)
    POINTS = ['journal_before', 'journal_torn', 'journal_after', 'snap_torn', 'snap_before_replace', 'snap_before_cut', 'between']
    res = {g: dict(cycles=0, state_diff=0, order_wrong=0, kill_points={}) for g in GUARD_MIX}; examples = []
    t_base = 1.79e9
    for g in GUARD_MIX:
        for k in range(cycles):
            d = tempfile.mkdtemp(prefix='g', dir=root)
            n = int(rng.integers(5, 61)); ops, t_end = d94_ops(rng, g, t_base, n)
            kp = POINTS[int(rng.integers(0, len(POINTS)))]; kat = int(rng.integers(0, n))
            state = dict(i=-1)

            def kill(where, _kp=kp, _kat=kat):
                if state['i'] == _kat and where == _kp: raise Killed(where)
            S = GR.GuardStore(d, snap_every=25, kill=kill)
            committed = None
            try:
                for i, op in enumerate(ops):
                    state['i'] = i
                    if kp == 'between' and i == kat: raise Killed('between')
                    if kp.startswith('snap') and i == kat and S.n % 25 != 24:
                        S.n = 24 - (24 - S.n % 25) if False else S.n + (24 - S.n % 25)   # make this operation's commit take a snapshot
                    S.commit(op)
            except Killed:
                pass
            # the state as committed before the kill: every operation whose journal line was durable (write-ahead: an operation is
            # committed once its line is on disk; the in-memory copy dies with the process)
            last = kat if kp in ('journal_after', 'snap_torn', 'snap_before_replace', 'snap_before_cut') else kat - 1
            committed = GR.guard_empty()
            for j_, op_ in enumerate(ops[:last + 1]): GR.guard_apply(committed, dict(op_, seq=j_ + 1))
            committed = json.loads(json.dumps(committed))
            t_kill = ops[min(kat, len(ops) - 1)]['t']
            delay = float(np.exp(rng.uniform(np.log(1.), np.log(86400.)))); t_r = t_kill + delay
            S2 = GR.GuardStore(d, snap_every=25)
            restored = json.loads(json.dumps(S2.S))
            S2.commit(dict(op='restart', t=t_r, T=600.))
            exp = json.loads(json.dumps(committed)); GR.guard_apply(exp, dict(op='restart', t=t_r, T=600., seq=0))
            diff = [kk for kk in GR.GUARD_KEYS if restored.get(kk) != committed.get(kk)]
            day_r = time.strftime('%Y-%m-%d', time.gmtime(t_r))
            v_pre = GR.guard_buy_verdict(exp, 'harvest', t_r, day_r); v_new = GR.guard_buy_verdict(S2.S, 'harvest', t_r, day_r)
            wrong = bool(v_pre) and not v_new
            R = res[g]; R['cycles'] += 1; R['state_diff'] += 1 if diff else 0; R['order_wrong'] += 1 if wrong else 0
            R['kill_points'][kp] = R['kill_points'].get(kp, 0) + 1
            if (diff or wrong) and len(examples) < 10: examples.append(dict(guard=g, kp=kp, kat=kat, diff=diff, wrong=wrong))
            shutil.rmtree(d, ignore_errors=True)
    shutil.rmtree(root, ignore_errors=True)
    tot = dict(cycles=sum(r['cycles'] for r in res.values()), state_diff=sum(r['state_diff'] for r in res.values()), order_wrong=sum(r['order_wrong'] for r in res.values()))
    return dict(per_guard=res, total=tot, examples=examples)


# =================================================================================== D9.5
def d95_decisions(r, start='2014-01-01', end=S2_END):
    D = r['days']; D = D[(D.index >= lib.T(start)) & (D.index <= end)]
    L = r['L']; L = L[(L.track == 'CORE') & (L.time >= lib.T(start)) & (L.time <= end + pd.Timedelta(days=1))]
    return D, L


def d95_fns(row, prev_value, now, minute_end, fault=None, target=None):
    """the six computations at one decision (D-D9-7). row: the trade (time, side, price, btc); the account state before it"""
    def mk(name, fn):
        if fault is not None and fault[0] == name:
            k = fault[1]
            if k == 'raise':
                def f(): raise GR.SafetyFault(f'{name} failed (injected)')
                return f
            if k == 'none': return lambda: None
            if k == 'not_ready': return lambda: GR.NOT_READY
            if k == 'nan':
                def f():
                    v, a = fn(); v = dict(v); key = next(iter(v)); v[key] = float('nan'); return v, a
                return f
            if k == 'stale':
                def f():
                    v, a = fn(); return v, a - 10 ** 6
                return f
        return fn
    px = float(row['price']); cash = float(row['cash']); btc = float(row['btc_before']); eq = cash + btc * px
    F = dict(
        risk=mk('risk', lambda: (dict(block_entries=False, size_factor=1., max_buy_usd=cash), now)),
        envelope=mk('envelope', lambda: (dict(max_exposure=1.0), now)),
        guardian=mk('guardian', lambda: (dict(beat_age_s=30.), now - 30.)),
        pnl_kill=mk('pnl_kill', lambda: (dict(pnl=(eq / prev_value - 1.) if prev_value and prev_value > 0 else 0.), now)),
        band_ref=mk('band_ref', lambda: (dict(ref=px), now)),
        data_age=mk('data_age', lambda: (dict(age_s=max(0., now - minute_end)), now)))
    return F, dict(btc=btc, usd=cash)


_MI = []


def minute_index():
    """the start times (epoch seconds) of the store's minutes 2013-12-30..2025-12-10 (the data age of D-D9-7)"""
    if not _MI:
        m = lib.minutes('2013-12-30', '2025-12-10')
        _MI.append(np.asarray(m.index.as_unit('s').asi8, np.float64))
    return _MI[0]


def run_d95(r, seed):
    D, L = d95_decisions(r)
    vals = r['days'].value
    rows = []
    for x in L.itertuples():
        t = pd.Timestamp(x.time); dday = (t - pd.Timedelta(seconds=1)).floor('D')
        prev = vals[vals.index < dday]
        if not len(prev): continue
        pv = float(prev.iloc[-1]); pv2 = float(prev.iloc[-2]) if len(prev) > 1 else pv
        st_ = r['days'].loc[prev.index[-1]]
        cash = float(st_.cash); btc_b = float(st_.btc)
        rows.append(dict(time=t, side='buy' if x.side == 'BUY' else 'sell', price=float(x.price), qty=float(x.btc), cash=cash, btc_before=btc_b, prev_value=pv2))
    G = GR.SafetyGate(kill_loss=.05, band=.01)
    clean = dict(decisions=len(rows), buys=0, sells=0, fc_denials=0, fc_alert_sells=0, rule_buy_denials=0, rule_reasons={}, blocked_exits=0)
    mi = minute_index()
    for x in rows:
        now = x['time'].timestamp(); j = int(np.searchsorted(mi, now - 60., side='right')) - 1
        F, acc = d95_fns(x, x['prev_value'], now, (mi[j] + 60.) if j >= 0 else float('nan')); x['minute_end'] = (mi[j] + 60.) if j >= 0 else float('nan')
        v = G.check(x['side'], x['qty'], x['price'], acc, F, now)
        if x['side'] == 'buy':
            clean['buys'] += 1
            if v['failclosed']: clean['fc_denials'] += 1
            elif v['rules']:
                clean['rule_buy_denials'] += 1
                for z in v['rules']: clean['rule_reasons'][z] = clean['rule_reasons'].get(z, 0) + 1
        else:
            clean['sells'] += 1
            if v['enforce'] != 'send': clean['blocked_exits'] += 1
            if v['failclosed']: clean['fc_alert_sells'] += 1
    rng = np.random.default_rng(seed)
    buys = [x for x in rows if x['side'] == 'buy']; sells = [x for x in rows if x['side'] == 'sell']
    cells = {}
    for fn in GR.SafetyGate.FUNCS:
        for k in ('raise', 'nan', 'none', 'stale', 'not_ready'):
            bi = rng.choice(len(buys), 25, replace=False); si = rng.choice(len(sells), 25, replace=False)
            c = dict(runs=0, buys_sent=0, alerts_missing=0, exits_blocked=0)
            for x in [buys[i] for i in bi] + [sells[i] for i in si]:
                G2 = GR.SafetyGate(kill_loss=.05, band=.01); now = x['time'].timestamp()
                F, acc = d95_fns(x, x['prev_value'], now, x['minute_end'], fault=(fn, k))
                v = G2.check(x['side'], x['qty'], x['price'], acc, F, now); c['runs'] += 1
                if x['side'] == 'buy' and v['enforce'] == 'send': c['buys_sent'] += 1
                if x['side'] == 'sell' and v['enforce'] != 'send': c['exits_blocked'] += 1
                if not any(fn in z for z in v['failclosed']) or not G2.alerts: c['alerts_missing'] += 1
            cells[f'{fn}:{k}'] = c
    inj = dict(runs=sum(c['runs'] for c in cells.values()), buys_sent=sum(c['buys_sent'] for c in cells.values()),
               exits_blocked=sum(c['exits_blocked'] for c in cells.values()), alerts_missing=sum(c['alerts_missing'] for c in cells.values()))
    return dict(clean=clean, injected=inj, cells=cells)


# =================================================================================== D9.6
def d85_under_caps(stats_orders, intents=1, k=16):
    return stats_orders <= k * intents


def run_d96(r, seed):
    RV = replay_venue_cls()
    t0w, t1w = REPLAY0, S2_END + pd.Timedelta(days=1)
    tr = core_trades(r, t0w, t1w); bev = [(minute_ts(e[0]), e[1]) for e in bid_events(r, t0w, t1w)]
    years = (t1w - t0w).days / 365.25
    win = []
    for i, (t0, side, q) in enumerate(tr):
        t_end = tr[i + 1][0] if i + 1 < len(tr) else min(t1w, t0 + pd.Timedelta(days=1))
        win.append((t0, side, q, min(t_end, t0 + pd.Timedelta(days=1))))
    # the normal stream: chase windows minute by minute; the range bid's events at their minutes (inside a window they join that
    # minute's cycle); idle decay between events
    brake = GR.FlowBrake(h=5, r=2.0, s_min=.3, theta=.5, ack_wait=1)
    halts = []; t_last = minute_ts(t0w); bi = 0; nb = [0]; stats = dict(windows=0, bid_events=0, cycles_active=0, cycles_bid=0)

    def bid_counts(kind):
        """(orders sent, acks) of one bid event; nb[0] = live bid orders"""
        stats['bid_events'] += 1
        if kind == 'bid_place': nb[0] += 1; return 1, 1
        if kind in ('bid_fill', 'bid_end'): nb[0] = max(0, nb[0] - 1); return 0, 0
        return 1, 1                                    # the lot's sale: a crossing order, acked and filled at once

    def lone_bid(t, kind):
        nonlocal t_last
        if t > t_last: brake.idle((t - t_last) // 60)
        o, a = bid_counts(kind); why = brake.cycle(t, ['b'] * o, 0, ['b'] * a, 0, 0, 0, nb[0], nb[0]); stats['cycles_bid'] += 1
        if why: halts.append((t, why)); brake.halted = None
        t_last = t + 60
    for (t0, side, q, t_end) in win:
        ts0 = minute_ts(t0)
        while bi < len(bev) and bev[bi][0] < ts0: lone_bid(*bev[bi]); bi += 1
        book, trades = replay_rows(t0, t_end)
        if not book: continue
        if ts0 > t_last: brake.idle((ts0 - t_last) // 60)
        V = RV.ReplayVenue(book, trades, fm=0., ft=0., bal={'USD': 1e7, 'BTC': 1e3}, max_orders_day=10 ** 6, t0=ts0)
        C = Chase(V, side, q, ts0, tag='c'); tt = ts0; c = 0; stats['windows'] += 1
        while tt < minute_ts(t_end):
            tt += 60; c += 1; V.step(tt); ev = C.cycle(tt, c); stats['cycles_active'] += 1
            so = list(ev['sent_orders']); ak = list(ev['acks'])
            while bi < len(bev) and bev[bi][0] <= tt:
                o, a = bid_counts(bev[bi][1]); so += ['b'] * o; ak += ['b'] * a; bi += 1
            why = brake.cycle(tt, so, ev['sent_cancels'], ak, ev['cancel_acks'], ev['bad_cancels'], ev['echo_fills'], ev['live'] + nb[0], ev['intents'] + nb[0], ev['unexplained'])
            if why: halts.append((tt, why)); brake.halted = None
            if C.done: break
        t_last = tt
    while bi < len(bev): lone_bid(*bev[bi]); bi += 1
    false = dict(halts=len(halts), years=years, per_year=len(halts) / years, examples=[(str(pd.Timestamp(h[0], unit='s', tz='UTC')), h[1]) for h in halts[:10]], **stats)
    log('D9.6 normal stream done', stats)
    # injections
    rng = np.random.default_rng(seed); inj = {}
    for k in ('resend', 'noack', 'echo', 'cancel_storm'):
        res = dict(n=0, observable=0, detected_le10=0, delays=[], not_observable=0, why={}, below_d85=0, below_d85_detected_le10=0)
        picks = rng.choice(len(win), min(50, len(win)), replace=False)
        for pi in picks:
            t0, side, q, t_end = win[int(pi)]
            fault = dict(kind=k, t=minute_ts(t0) + 60)
            b2 = GR.FlowBrake(h=5, r=2.0, s_min=.3, theta=.5, ack_wait=1)
            s = run_window(RV, t0, side, q, t_end, fault=fault, brake=b2, tag='c')
            res['n'] += 1
            if s.get('skipped') or s['first_effect'] is None: res['not_observable'] += 1; continue
            res['observable'] += 1
            dly = None
            if s['halts'] is not None:
                dly = s['halts'][0] - s['first_effect']; res['why'][s['halts'][1]] = res['why'].get(s['halts'][1], 0) + 1
                if dly <= 10: res['detected_le10'] += 1
            res['delays'].append(dly)
            if k == 'resend':
                below = bool(fault.get('extra_le_lot')) and s.get('orders', 0) <= 16
                if below:
                    res['below_d85'] += 1
                    if dly is not None and dly <= 10: res['below_d85_detected_le10'] += 1
        inj[k] = res
        log('D9.6 injections', k, 'done')
    return dict(false=false, injected=inj)


# =================================================================================== main
def main():
    lib.check_prereg(); lib.check_snapshot()
    os.makedirs(OUTD, exist_ok=True); os.makedirs(SCRATCH, exist_ok=True)
    REG, K = register_all(); log('registered', K)
    REG.vault_open(BATCH); log('vault_open counted (D9.3 reads the S3 quote slice, reported only)')
    # the bot-copy part in its own process (2 processes at most)
    gap_out = os.path.join(SCRATCH, 'gap.json')
    gk = {a: K[a] for a in ('D9.1', 'D9.1-ref', 'D9.2', 'D9.2-ref')}
    tmpd = os.path.join(SCRATCH, 'tmp'); os.makedirs(tmpd, exist_ok=True)
    env = dict(os.environ, TMPDIR=tmpd)                      # the harness's bot homes go under the batch scratch and are deleted with it
    P = subprocess.Popen([sys.executable, os.path.join(HERE, 'b_D9_gap.py'), str(PORT), gap_out, json.dumps(gk)], cwd=SCRATCH, env=env,
                         stdout=open(os.path.join(SCRATCH, 'gap.log'), 'w'), stderr=subprocess.STDOUT)
    R = {}
    t0 = time.time()
    R['D9.1b_neutral_check'] = check_neutral(K['D9.1']); log('neutral check', R['D9.1b_neutral_check'])
    R['D9.1b'] = run_d91b(K['D9.1']); log('D9.1b done', round(time.time() - t0))
    REG.require(K['D9.5']); r85 = LE.run('cex0', short=0., no_rf=True, capital=85., key=K['D9.5'])
    R['D9.5'] = run_d95(r85, SEEDS['D9.5']); log('D9.5 done')
    REG.require(K['D9.4']); R['D9.4'] = run_d94(SEEDS['D9.4']); log('D9.4 done')
    REG.require(K['D9.3']); REG.require(K['D9.3-ref']); R['D9.3_machine'] = run_d93_machine(); log('D9.3 machine done')
    R['D9.3_replay'] = run_d93_replay(r85); log('D9.3 replay done')
    REG.require(K['D9.6']); R['D9.6'] = run_d96(r85, SEEDS['D9.6']); log('D9.6 done')
    P.wait()
    with open(gap_out, encoding='utf-8') as f: R['gap'] = json.load(f)
    shutil.copy(os.path.join(SCRATCH, 'gap.log'), os.path.join(OUTD, 'gap_run.log'))
    V = decide(R)
    R['verdicts'] = V; R['keys'] = K
    R['meta'] = dict(batch=BATCH, prereg_sha256=lib.check_prereg(), botcopy=dict(path='cache/botcopy/D9', taken='2026-12-17 13:32 UTC'),
                     code={os.path.relpath(p, HERE): lib.sha256_file(p) for p in code_files()}, seeds=SEEDS, wall_s=time.time() - t0)
    with open(os.path.join(OUTD, 'D9.json'), 'w', encoding='utf-8') as f: json.dump(jsonable(R), f, indent=1)
    for arm in ('D9.1', 'D9.2', 'D9.3', 'D9.4', 'D9.5', 'D9.6'):
        v = V[arm]; REG.update(K[arm], 'ran', n=v.get('n')); REG.update(K[arm], 'passed' if v['pass'] else 'failed', n=v.get('n'), note=v['note'][:300])
    for arm in ('D9.1-ref', 'D9.2-ref', 'D9.3-ref'): REG.update(K[arm], 'ran', note='reported, no decision')
    shutil.rmtree(SCRATCH, ignore_errors=True)
    log('done', {a: V[a]['pass'] for a in V})


def decide(R):
    V = {}
    g = R['gap']
    # D9.1
    a = g['D9.1a']; pfx = {s['name']: s for s in a}
    det = {n: (pfx[n]['fault'] or {}).get('detect_steps') for n in ('F1a', 'F1b', 'F2')}
    blocked = sum((s['fault'] or {}).get('sells_refused', 0) + (s['clean'] or {}).get('sells_refused', 0) for s in a)
    cost = R['D9.1b']['runs']['85']['cagr_cost_pts']
    strict = sum(1 for s in a if (s['fault'] or {}).get('detect_steps') is not None)
    ok = all(v is not None for v in det.values()) and blocked == 0 and cost <= .5
    V['D9.1'] = dict(pass_=ok, pass_rule='F1a, F1b, F2 detected; 0 blocked exits over the 24 pairs; CAGR cost <= 0.5 pt (85 USD)', detect=det, blocked_exits=blocked,
                     cagr_cost_pts=cost, strict_all22_detected=strict, n=len(a),
                     note=f'F1/F2 detection steps {det}; blocked exits {blocked}; CAGR cost {cost:.4f} pt; strict reading: {strict} of 24 scenario pairs flagged')
    # D9.2
    sc = [x for x in g['D9.2'] if x['supervised']]
    ex = [x for x in sc if x['direction'] == 'exit']; en = [x for x in sc if x['direction'] == 'entry']
    vac = [x['name'] for x in ex if x['persistent'] and x['escalated_at_min'] is None and x['excess_lots_end'] > 1 + 1e-9]
    ok2 = all(x['blocked_reducing_sells'] == 0 and x['minutes_above_after_escalation'] == 0 for x in ex) and \
        all(x['blocked_reducing_sells'] == 0 and (x['buys_after_escalation'] or 0) == 0 for x in en) and not vac
    pers = [x for x in ex if x['persistent']]
    V['D9.2'] = dict(pass_=ok2, n=len(sc), escalated=[(x['name'], x['escalated_at_min']) for x in sc], vacuous=vac,
                     note='exit scenarios: blocked sells ' + str(sum(x['blocked_reducing_sells'] for x in ex)) + ', minutes above target+1 lot after escalation ' +
                     str(sum(x['minutes_above_after_escalation'] for x in ex)) + '; persistent faults escalated: ' + str(sum(1 for x in pers if x['escalated_at_min'] is not None)) + f'/{len(pers)}')
    # D9.3
    M = R['D9.3_machine']; seeds_ok = []
    for s, d in M.items():
        lt = d['lt']; seeds_ok.append(lt['lost_never'] == 0 and lt['lost_converged_le2'] == lt['lost_events'] and (lt['max_err_lots'] or 0) <= 1 + 1e-9 and lt['dup_cycles'] == 0)
    V['D9.3'] = dict(pass_=all(seeds_ok), n=sum(d['lt']['examples'] for d in M.values()), seeds_ok=seeds_ok,
                     note='per seed (lt): ' + '; '.join(f"lost {d['lt']['lost_events']} conv<=2 {d['lt']['lost_converged_le2']} maxerr {d['lt']['max_err_lots']:.3f} lot dup {d['lt']['dup_cycles']}" for d in M.values()))
    # D9.4
    t4 = R['D9.4']['total']
    V['D9.4'] = dict(pass_=t4['state_diff'] == 0 and t4['order_wrong'] == 0, n=t4['cycles'], note=f"{t4['cycles']} kill/restart cycles: state differs {t4['state_diff']}, wrong risk-adding verdicts {t4['order_wrong']}")
    # D9.5
    i5 = R['D9.5']['injected']; c5 = R['D9.5']['clean']
    V['D9.5'] = dict(pass_=i5['buys_sent'] == 0 and i5['exits_blocked'] == 0 and c5['blocked_exits'] == 0 and c5['fc_denials'] == 0, n=i5['runs'],
                     note=f"injected runs {i5['runs']}: buys sent {i5['buys_sent']}, exits blocked {i5['exits_blocked']}, alerts missing {i5['alerts_missing']}; clean: {c5['decisions']} decisions, fail-closed denials {c5['fc_denials']}, blocked exits {c5['blocked_exits']}")
    # D9.6
    f6 = R['D9.6']['false']; i6 = R['D9.6']['injected']
    det6 = all(v['detected_le10'] == v['observable'] for v in i6.values())
    V['D9.6'] = dict(pass_=det6 and f6['per_year'] <= 1., n=sum(v['observable'] for v in i6.values()),
                     note=f"false halts {f6['halts']} in {f6['years']:.2f} y ({f6['per_year']:.3f}/y); detected within 10 cycles: " + ', '.join(f"{k} {v['detected_le10']}/{v['observable']}" for k, v in i6.items()))
    for k in V: V[k]['pass'] = bool(V[k].pop('pass_'))
    return V


if __name__ == '__main__':
    main()
