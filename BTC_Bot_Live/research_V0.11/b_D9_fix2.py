"""research_V0.11 batch D9, fix round 2 (PREREG 2.14): the adversarial verification of the D9 report after fix round 1 (1 serious
finding, 7 minor). b_D9.py, b_D9_gap.py, guards_ref_d9.py and b_D9_fix1.py are NOT edited: their SHA-256 are asserted equal to the
hashes recorded in out/D9/D9.json and out/D9/D9_fix1.json before anything runs, so every registered class and harness is the registered
one. lib*.py are not edited. Everything below was fixed before this script's real run (2.13); the new code was first run on reduced
sizes with a throw-away register (`python3 b_D9_fix2.py dev`), which computes no number on market data (the D9.1 and D9.5 parts that need
the engine are skipped in dev mode).

D-D9-12 D9.4 (finding 1, serious): a torn journal write loses guard state at the SECOND restart.
  (a) The bug, in guards_ref_d9.GuardStore: a kill at 'journal_torn' leaves half a line with no newline. The restarted process opens
      the journal in 'a' mode and appends its next line onto that fragment; load() stops at the first line it cannot parse, so every
      operation after a torn write (the restart record, HALTED, REDUCING, order counts, overrides, model clocks) is dropped at the next
      restart, until a snapshot cuts the journal. This contradicts the class's own written intent ("a torn last line is an operation
      that never happened ... the state comes back as it was").
  (b) Why the registered run passed: its harness (b_D9.run_d94) does one kill and one restart and compares only the state loaded at
      that restart; it never reloads after the restarted process has written. PREREG 23 asks for kills "at random points" with
      "0 restarts after which a guard's state differs"; a second kill after a restart (a restart loop, D9.2's case) is within that
      scope. The harness's coverage is the test's bug (2.14).
  (c) Multi-kill harness (fixed before it ran on either store). Per armed guard (the registered 6) 1,000 cycles, each on a fresh
      folder: 4 process lives. Life 0 = 5-60 operations of the guard's mix (b_D9.d94_ops, unchanged); lives 1-3 = the restart record
      at the restart time, then 0-30 operations of the mix. Lives 0-2 end with a kill: the point uniform over the 7 registered kill
      points, the index uniform over the life's operations (the restart record included; a snapshot is forced at a snap* kill as in
      the registered harness); life 3 ends without a kill and is followed by a planned restart ('final'). Each restart comes after a
      log-uniform delay of 1 s to 24 h. At each start-up, with probability 1/2, a kill during start-up at one of the corrected store's
      two repair points ('repair_torn', 'repair_before_replace'; a store with no repair step never reaches them), followed by a second
      start-up. Compared at each of the 4 restarts: the state the start-up restored against the model state (every operation whose
      journal line was durable, over all earlier lives, applied in order; durable as in the registered harness), every guard key; and
      the buy verdict of the armed sleeve at the restart time under each (the restart record applied to both). Counted: restarts with a
      differing state, and restarts at which the restored state allows a risk-adding buy the model state denies (24,000 restarts per
      store), by restart ordinal and by whether an earlier life ended in a torn journal write. Every draw is made before the cycle runs
      (the cycle specification), so both stores see identical cycles. Seed: the registered D9.4 seed 20262120.
  (d) Runs (counted, 2.9): D9.4-fix2-orig (variant): the registered guards_ref_d9.GuardStore, unchanged, on the multi-kill harness.
      D9.4-fix2 (variant): the corrected store GuardStoreFix2 (below) on the registered harness (b_D9.run_d94, 6,000 cycles, the same
      seed) and on the multi-kill harness. PREREG 23's pass rule on each harness: 0 restarts with a differing state and 0 risk-adding
      orders the pre-kill state would have denied.
  (e) The correction, GuardStoreFix2 (a subclass; the registered snapshot, cut, kill points and apply rule are inherited): start-up
      reads the journal as bytes; a line counts only if it ends with a newline and parses (an unterminated tail is an operation that
      never happened; an unparseable complete line, the registered store's append onto a torn fragment, is skipped and the lines after
      it are kept); if anything was dropped, the journal is rewritten with the kept lines by an atomic replace (temp file, fsync,
      os.replace) before any append. Second defence: a commit that finds the journal not ending in a newline starts its line with one.
  (f) Verdict: the registered GuardStore's result on the extended harness is the D9.4 result for the registered guard (the registered
      D9.4 row gets a 'failed' status line if it fails). The corrected store is a change to the system under test made after its
      failure was seen: its result is a counted variant, and GuardStoreFix2 becomes the shadow default and the acceptance-test model only
      with the owner's or architect's sign-off.
  (g) Regression test: the first 2 failing cycle specifications of each armed guard in D9.4-fix2-orig (up to 12) are written to
      out/D9/d94_regression_cycles.json;
      test_d9_regress.py replays them and the verifier's double-crash scenario on a store class (they must fail on the registered
      GuardStore and pass on GuardStoreFix2).
D-D9-13 D9.1 (b) (finding 3): candle staleness is 0 by construction on this store (it holds every minute; minutes without trades are
  stored as zero-volume minutes, flag 1, so the registered mask's candle half, st_px = zeros, was asserted, not measured). Descriptive
  sensitivity, deciding nothing (variants D9.1-sens-c900 and D9.1-sens-c3h): a bar is candle-stale when the end of the last minute with
  trades (volume > 0 and flag != 1) at or before the bar's end is more than 900 s (the bot's dq_candles_max_s) or more than 3 hours
  earlier; the gate's mask = that OR fix round 1's on-chain mask; V7ns at 85 USD, cex0, everything else as D9.1-fix1. Printed: stale
  bars and days, decisions denied, delayed buys done and dropped, range bids not placed, CAGR and MaxDD, cost against V7ns, and the dates
  of the denied decisions.
D-D9-14 D9.2 (finding 5): "blocked reducing sells" is 0 by construction (the venue wrapper refuses only buys; TradeState.allows('sell') is
  always True). RESULTS relabels the column and prints beside it a measured count from the registered run's logs: REDUCING exit-path IOC
  sells that errored or did not fill (the logged reducer list is complete: every scenario has at most 1 entry, below its 10-entry cap).
  No rerun.
D-D9-15 D9.3 (finding 7): a counted rerun of the D9.3 state machine (variant D9.3-fix2-venue; decides nothing): the registered code (b_D9's
  Sys, MV, rules, seeds, sizes) with measurements added that consume no randomness: (i) the venue-only error |venue BTC - desired| at
  cycle ends at least 2 cycles after the last disturbance: its maximum, and how many such cycle ends exceed 1 lot, of how many; (ii) for
  each lost event, the cycles until the venue-only error is <= 1 lot (the registered censor and supersede rule, cut at 20 cycles).
  The registered per-seed counts (examples, lost events, converged within 2 cycles, never, max error, duplicate exposure) must be
  reproduced exactly; a mismatch is printed. The CEX.IO replay is not rerun (a resting maker order is by design venue-only error there).
D-D9-16 D9.5 (finding 6): decision-key faults. An acceptance-test addition for V0.11 (d95_key_probe): for each of the six computations
  three faults: 'key_missing' (the value without its decision key, an unrelated key added so the dict is not empty), 'key_malformed' (the
  decision key holding the string 'n/a'), 'empty' (the value {}); decision keys: risk block_entries, envelope max_exposure, guardian
  beat_age_s, pnl_kill pnl, band_ref ref, data_age age_s. 25 buys and 25 sells per cell, drawn as D9.5's grid from the clean replay's
  decisions (seed 20262121 + 1). Pass of the added test: every buy refused with an alert by the gate itself (an exception out of the gate
  is a failure: the caller's handling is unknown), every sell sent. Run on (i) the reference guards_ref_d9.SafetyGate (variant
  D9.5-keyprobe-ref, descriptive) and (ii) a hardened reference gate SafetyGateFix2 (variant D9.5-fix2-hardened: the decision key must be
  present with the right type, a bool for block_entries and a finite number otherwise, and an exception inside the rules fails closed;
  also run on the registered injection grid and the clean replay, to check that it keeps D9.5's registered numbers). The D9.5 verdict is
  not changed: PREREG names five fault kinds; changing the verdict needs an amendment.
D-D9-17 Findings 2, 4, 8: no code. D9.1's pass after fix round 1 still needs the owner's or architect's sign-off; F1a and F2 disclosure
  (F2's clean twin is flagged with the same reason at the same step; F1a has no buy in either run; F2's harm is not prevented); the lib
  defect of D-D9-10 is confirmed and passed to the coordinator (D9 reads no lib.cex_quotes stale_min and does not call lib.replay_book).
REGISTER: 7 variant rows in family deterministic: D9.4-fix2-orig and D9.4-fix2 (passed or failed by PREREG 23's rule); D9.1-sens-c900,
D9.1-sens-c3h, D9.3-fix2-venue, D9.5-keyprobe-ref, D9.5-fix2-hardened ('ran', descriptive)."""
import os, sys, json, time, math, shutil, tempfile, hashlib, copy
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
import guards_ref_d9 as GR

FIX = 'fix round 2'
REG_FILES = ('b_D9.py', 'b_D9_gap.py', 'guards_ref_d9.py', 'lib.py', 'lib_engine.py', 'lib_stats.py', 'd9gap/harness.py', 'd9gap/frame.py', 'd9gap/scen.py', 'd9gap/inv.py')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def check_registered_code():
    """the registered files are unchanged (hashes recorded by the registered run and fix round 1)"""
    R = json.load(open(os.path.join(HERE, 'out', 'D9', 'D9.json'), encoding='utf-8'))['meta']['code']
    F = json.load(open(os.path.join(HERE, 'out', 'D9', 'D9_fix1.json'), encoding='utf-8'))['meta']['code']
    bad = [k for k in REG_FILES if sha(os.path.join(HERE, k)) != R[k]]
    if sha(os.path.join(HERE, 'b_D9_fix1.py')) != F['b_D9_fix1.py']: bad.append('b_D9_fix1.py')
    if bad: raise RuntimeError(f'registered D9 files changed: {bad}')
    return {k: R[k] for k in REG_FILES} | {'b_D9_fix1.py': F['b_D9_fix1.py']}


# ====================================================================================== D-D9-12: the corrected store
class GuardStoreFix2(GR.GuardStore):
    """guards_ref_d9.GuardStore with the torn-tail repair at start-up (D-D9-12 e). Kill points of its own: 'repair_torn' (the repaired
    journal half written to its temp file) and 'repair_before_replace' (written and fsync'd, not yet in place)."""

    def load(self):
        S = GR.guard_empty(); seq = 0
        try:
            with open(self.sp, encoding='utf-8') as f: d = json.load(f)
            S = d['S']; seq = int(d['seq'])
        except Exception: pass
        try:
            with open(self.jp, 'rb') as f: raw = f.read()
        except FileNotFoundError: raw = b''
        parts = raw.split(b'\n'); tail = parts[-1]; keep = []; dropped = 0
        for ln in parts[:-1]:
            if not ln.strip(): continue
            try: op = json.loads(ln.decode('utf-8'))
            except Exception: dropped += 1; continue          # a fragment of a torn write: never happened; the lines after it stay
            if not isinstance(op, dict) or 'op' not in op or 'seq' not in op: dropped += 1; continue
            keep.append(ln)
            if int(op['seq']) <= seq: continue
            GR.guard_apply(S, op); seq = int(op['seq'])
        if tail.strip(): dropped += 1                         # an unterminated last line: the write never completed, no effect
        self.repaired = dropped
        if dropped or (raw and not raw.endswith(b'\n')):
            tmp = self.jp + '.repair'; body = b''.join(x + b'\n' for x in keep)
            with open(tmp, 'wb') as f:
                f.write(body[:len(body) // 2]); f.flush(); self.kill('repair_torn')
                f.write(body[len(body) // 2:]); f.flush(); os.fsync(f.fileno())
            self.kill('repair_before_replace')
            os.replace(tmp, self.jp)
        self.seq = seq
        return S

    def commit(self, op):
        op = dict(op, seq=self.seq + 1); line = json.dumps(op, sort_keys=True).encode('utf-8')
        lead = b''
        try:
            sz = os.path.getsize(self.jp)
            if sz:
                with open(self.jp, 'rb') as r: r.seek(sz - 1); lead = b'' if r.read(1) == b'\n' else b'\n'
        except FileNotFoundError: pass
        with open(self.jp, 'ab') as f:
            self.kill('journal_before')
            half = len(line) // 2
            f.write(lead + line[:half]); f.flush(); self.kill('journal_torn')
            f.write(line[half:] + b'\n'); f.flush(); os.fsync(f.fileno())
        self.kill('journal_after')
        self.seq += 1; GR.guard_apply(self.S, op); self.n += 1
        if self.n % self.snap_every == 0: self.snapshot()
        return op


# ====================================================================================== D-D9-12 (c): the multi-kill harness
POINTS = ['journal_before', 'journal_torn', 'journal_after', 'snap_torn', 'snap_before_replace', 'snap_before_cut', 'between']
DURABLE_AT = ('journal_after', 'snap_torn', 'snap_before_replace', 'snap_before_cut')
LOAD_POINTS = ['repair_torn', 'repair_before_replace']
GUARD_MIX = ['peak', 'day_orders', 'halted', 'reducing', 'override', 'model']
T_BASE = 1.79e9


class Killed(Exception): pass


def norm(x): return json.loads(json.dumps(x))


def delay(rng): return float(np.exp(rng.uniform(np.log(1.), np.log(86400.))))


def cycle_spec(rng, g, kills=3):
    """every draw of one cycle, made before it runs (D-D9-12 c)"""
    import b_D9 as B
    lives = []; t = T_BASE
    for life in range(kills + 1):
        if life == 0:
            ops, _ = B.d94_ops(rng, g, t, int(rng.integers(5, 61))); load_kill = None
        else:
            t_r = t_kill + delay(rng)
            extra, _ = B.d94_ops(rng, g, t_r, int(rng.integers(0, 31)))
            ops = [dict(op='restart', t=t_r, T=600.)] + extra
            load_kill = LOAD_POINTS[int(rng.integers(0, 2))] if rng.random() < .5 else None
        if life < kills:
            kp = POINTS[int(rng.integers(0, len(POINTS)))]; kat = int(rng.integers(0, len(ops))); t_kill = ops[kat]['t']
        else:
            kp = None; kat = None; t_kill = ops[-1]['t']
        lives.append(dict(ops=ops, kp=kp, kat=kat, load_kill=load_kill))
    t_final = t_kill + delay(rng)
    final_kill = LOAD_POINTS[int(rng.integers(0, 2))] if rng.random() < .5 else None
    return dict(guard=g, lives=lives, t_final=t_final, final_load_kill=final_kill)


def start(store_cls, d, load_kill):
    """a process start-up: a kill during it (if armed and reached) is followed by a second start-up"""
    fired = dict(n=0)

    def k(where):
        if load_kill is not None and where == load_kill and fired['n'] == 0: fired['n'] += 1; raise Killed(where)
    try:
        S = store_cls(d, snap_every=25, kill=k)
    except Killed:
        S = store_cls(d, snap_every=25)
    return S, fired['n']


def model_state(durable):
    S = GR.guard_empty()
    for j, op in enumerate(durable): GR.guard_apply(S, dict(op, seq=j + 1))
    return norm(S)


def compare(S, durable, t_r):
    restored = norm(S.S); exp = model_state(durable)
    diff = [k for k in GR.GUARD_KEYS if restored.get(k) != exp.get(k)]
    rop = dict(op='restart', t=t_r, T=600., seq=0)
    e2 = copy.deepcopy(exp); GR.guard_apply(e2, rop); n2 = copy.deepcopy(restored); GR.guard_apply(n2, rop)
    day = time.strftime('%Y-%m-%d', time.gmtime(t_r))
    v_pre = GR.guard_buy_verdict(e2, 'harvest', t_r, day); v_new = GR.guard_buy_verdict(n2, 'harvest', t_r, day)
    return dict(diff=diff, wrong=bool(v_pre) and not v_new, v_pre=v_pre, v_new=v_new)


def run_cycle(store_cls, spec, d):
    """runs one cycle specification on a store class in folder d; returns one record per restart"""
    out = []; durable = []; torn_before = False; S = None
    for li, L in enumerate(spec['lives']):
        if li == 0:
            S = store_cls(d, snap_every=25)
        else:
            S, lk = start(store_cls, d, L['load_kill'])
            c = compare(S, durable, L['ops'][0]['t']); c.update(ordinal=li, torn_before=torn_before, load_killed=lk, prev_kp=spec['lives'][li - 1]['kp'])
            out.append(c)
        ops = L['ops']; kp = L['kp']; kat = L['kat']; st = dict(i=-1)

        def kill(where, _kp=kp, _kat=kat):
            if _kp is not None and st['i'] == _kat and where == _kp: raise Killed(where)
        S.kill = kill
        try:
            for i, op in enumerate(ops):
                st['i'] = i
                if kp == 'between' and i == kat: raise Killed('between')
                if kp is not None and kp.startswith('snap') and i == kat and S.n % 25 != 24: S.n = S.n + (24 - S.n % 25)
                S.commit(op)
        except Killed:
            pass
        last = len(ops) - 1 if kp is None else (kat if kp in DURABLE_AT else kat - 1)
        durable += ops[:last + 1]
        if kp == 'journal_torn': torn_before = True
    S, lk = start(store_cls, d, spec['final_load_kill'])
    c = compare(S, durable, spec['t_final']); c.update(ordinal='final', torn_before=torn_before, load_killed=lk, prev_kp=None)
    out.append(c)
    return out


def run_multi(store_cls, seed, cycles=1000, kills=3, root=None, keep_fail=2):
    rng = np.random.default_rng(seed); root = root or tempfile.mkdtemp(prefix='d94m'); os.makedirs(root, exist_ok=True)
    per = {g: dict(cycles=0, restarts=0, state_diff=0, order_wrong=0, cycles_failing=0) for g in GUARD_MIX}
    by_ord = {}; by_torn = {True: [0, 0, 0], False: [0, 0, 0]}; diff_keys = {}; fails = []; load_kills = 0
    for g in GUARD_MIX:
        for k in range(cycles):
            spec = cycle_spec(rng, g, kills)
            d = tempfile.mkdtemp(prefix='c', dir=root)
            try:
                recs = run_cycle(store_cls, spec, d)
            finally:
                shutil.rmtree(d, ignore_errors=True)
            P = per[g]; P['cycles'] += 1; bad = False
            for r in recs:
                P['restarts'] += 1; P['state_diff'] += bool(r['diff']); P['order_wrong'] += r['wrong']; load_kills += r['load_killed']
                o = by_ord.setdefault(str(r['ordinal']), [0, 0, 0]); o[0] += 1; o[1] += bool(r['diff']); o[2] += r['wrong']
                tb = by_torn[r['torn_before']]; tb[0] += 1; tb[1] += bool(r['diff']); tb[2] += r['wrong']
                for kk in r['diff']: diff_keys[kk] = diff_keys.get(kk, 0) + 1
                bad = bad or bool(r['diff']) or r['wrong']
            if bad:
                P['cycles_failing'] += 1
                if sum(1 for x in fails if x['guard'] == g) < keep_fail:
                    fails.append(dict(guard=g, cycle=k, spec=spec, records=[dict(ordinal=r['ordinal'], diff=r['diff'], wrong=r['wrong'], v_pre=r['v_pre'], v_new=r['v_new']) for r in recs]))
    shutil.rmtree(root, ignore_errors=True)
    tot = dict(cycles=sum(p['cycles'] for p in per.values()), restarts=sum(p['restarts'] for p in per.values()),
               state_diff=sum(p['state_diff'] for p in per.values()), order_wrong=sum(p['order_wrong'] for p in per.values()),
               cycles_failing=sum(p['cycles_failing'] for p in per.values()), load_kills_fired=load_kills)
    return dict(per_guard=per, total=tot, by_ordinal=by_ord, by_torn_before={str(k): v for k, v in by_torn.items()}, diff_keys=diff_keys, failing_examples=fails)


def run_registered_harness(store_cls, seed, cycles=1000):
    """b_D9.run_d94 (the registered single-kill harness, unchanged) with GR.GuardStore bound to store_cls for the call"""
    import b_D9 as B
    old = GR.GuardStore
    try:
        GR.GuardStore = store_cls
        return B.run_d94(seed, cycles=cycles)
    finally:
        GR.GuardStore = old


def double_crash(store_cls, root):
    """the verifier's scenario (fixed): 3 orders, a torn 4th, restart, restart record + HALTED + order, a second restart"""
    d = tempfile.mkdtemp(prefix='dc', dir=root); st = dict(arm=False)

    def kill(where):
        if st['arm'] and where == 'journal_torn': raise Killed(where)
    try:
        S = store_cls(d, snap_every=25, kill=kill); t = T_BASE
        for i in range(3): S.commit(dict(op='order', day='2026-09-21', t=t + i))
        st['arm'] = True
        try: S.commit(dict(op='order', day='2026-09-21', t=t + 3))
        except Killed: pass
        S2 = store_cls(d, snap_every=25)
        S2.commit(dict(op='restart', t=t + 100, T=600.)); S2.commit(dict(op='state', state=GR.HALTED, why='money rule', t=t + 200))
        S2.commit(dict(op='order', day='2026-09-21', t=t + 300)); mem = norm(S2.S)
        S3 = store_cls(d, snap_every=25); rest = norm(S3.S)
        v = GR.guard_buy_verdict(rest, 'harvest', t + 400, '2026-09-21')
        return dict(memory=dict(state=mem['trade_state']['state'], restarts=len(mem['restarts']), day_orders=mem['day_orders']),
                    after_second_restart=dict(state=rest['trade_state']['state'], restarts=len(rest['restarts']), day_orders=rest['day_orders']),
                    same=mem == rest, buy_verdict=v)
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ====================================================================================== D-D9-13: candle staleness sensitivity
def candle_mask(P, thr_s, end=None):
    import pandas as pd, lib, b_D9 as B
    end = end if end is not None else B.S2_END
    M = lib.minutes('2013-12-30', '2025-12-10', frame=False)
    em = np.asarray(M['em'], np.int64); vs = np.asarray(M['vs']); fl = np.asarray(M['flag'])
    tr = (vs > 0) & (fl != 1)
    te = np.sort((em[tr] + 1) * 60)                                   # the end of each minute with trades, epoch s
    bt = P.b.index; b_s = bt.values.astype('datetime64[s]').astype(np.int64)
    j = np.searchsorted(te, b_s, side='right') - 1
    age = np.where(j >= 0, b_s - te[np.clip(j, 0, None)], np.inf)
    win = (bt >= lib.T('2014-01-01')) & (bt <= end + pd.Timedelta(days=1))
    st = (age > thr_s) & win
    bar_day = (bt - pd.Timedelta(seconds=1)).floor('D')
    days = sorted({str(x.date()) for x in bar_day[st]})
    return st, dict(thr_s=thr_s, stale_bars=int(st.sum()), stale_days=len(days), stale_days_list=days if len(days) <= 60 else days[:60],
                    bars_in_window=int(win.sum()), max_age_h=float(np.max(age[win]) / 3600.), trade_minutes=int(tr.sum()), minutes=int(len(em)))


def run_d91_sens(keys):
    import pandas as pd, lib, lib_engine as LE, b_D9 as B, b_D9_fix1 as F1
    old = B.cm_publication
    try:
        B.cm_publication = F1.cm_publication_fix1                       # fix round 1's on-chain rule (D-D9-11)
        Bi = LE.inputs(); st_oc, info_oc = B.stale_mask(Bi['I'], Bi['P'])
    finally:
        B.cm_publication = old
    out = dict(onchain_mask=info_oc)
    r0 = B.run_d9(keys['D9.1-sens-c900'], stale=None, capital=85.); c0, m0 = B.cagr_mdd(r0['days'].value)
    out['v7ns'] = dict(cagr=c0, mdd=m0)
    for arm, thr in (('D9.1-sens-c900', 900.), ('D9.1-sens-c3h', 3 * 3600.)):
        stc, info = candle_mask(Bi['P'], thr)
        mask = ((st_oc > 0) | stc).astype(np.float64)
        r1 = B.run_d9(keys[arm], stale=mask, capital=85.); c1, m1 = B.cagr_mdd(r1['days'].value)
        D = r1['days']; den = [str(x.date()) for x in D.index[(D.reason == 6) & (D.index >= lib.T('2014-01-01')) & (D.index <= B.S2_END)]]
        bt = Bi['P'].b.index; bar_day = (bt - pd.Timedelta(seconds=1)).floor('D'); win = (bt >= lib.T('2014-01-01')) & (bt <= B.S2_END + pd.Timedelta(days=1))
        days_all = len({x for x in bar_day[(mask > 0) & win]})
        out[arm] = dict(candle=info, stale_bars_total=int(((mask > 0) & win).sum()), stale_days_total=days_all, counts=r1['d9_counts'],
                        cagr_gated=c1, mdd_gated=m1, cagr_cost_pts=(c0 - c1) * 100, denied_decision_days=den)
    return out


# ====================================================================================== D-D9-15: the D9.3 machine with the venue-only error
def d93_machine_v(seed, examples, steps, records):
    """b_D9.d93_machine with the venue-only measurements of D-D9-15 added (no other change; the added code draws nothing)"""
    import lib, b_D9 as B
    sys.path.insert(0, os.path.join(lib.CACHE, 'pylib'))
    import hypothesis
    from hypothesis import strategies as st, settings, Phase, HealthCheck
    from hypothesis.stateful import RuleBasedStateMachine, rule, initialize, run_state_machine_as_test
    LOT = B.LOT

    class M(RuleBasedStateMachine):
        @initialize()
        def init(self):
            self.S = {k: B.Sys(k, 50000., 1000.) for k in ('lt', 'ev')}
            self.rec = {k: dict(lost=[], max_err=0., dup=0, cycles=0, dismantled=0., since=99, pending_lost=None,
                                vmax=0., v_over=0, v_n=0, v_lost=[], v_pending=None) for k in self.S}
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
                if s.n_dropped > nd0:
                    if r['pending_lost'] is not None: r['lost'].append('superseded')
                    r['pending_lost'] = -1; r['since'] = 0
                    if r['v_pending'] is not None: r['v_lost'].append('superseded')      # D-D9-15 (ii)
                    r['v_pending'] = -1
                des = s.desired(); err = abs(s.V.btc + s.inflight() - des)
                verr = abs(s.V.btc - des)                                                 # D-D9-15 (i): venue only
                if r['since'] >= 2:
                    r['max_err'] = max(r['max_err'], err)
                    r['vmax'] = max(r['vmax'], verr); r['v_n'] += 1; r['v_over'] += int(verr > LOT + 1e-9)
                if (s.V.btc > b0 + 1e-12 and s.V.btc > des + LOT + 1e-9) or (s.V.btc < b0 - 1e-12 and s.V.btc < des - LOT - 1e-9): r['dup'] += 1
                core_btc = s.V.btc - s.res.get('hv', 0.)
                if core_btc < -1e-9: r['dismantled'] += -core_btc
                if r['pending_lost'] is not None and r['pending_lost'] >= 0:
                    r['pending_lost'] += 1
                    if err <= LOT + 1e-9: r['lost'].append(r['pending_lost']); r['pending_lost'] = None
                    elif r['pending_lost'] > 20: r['lost'].append(None); r['pending_lost'] = None
                elif r['pending_lost'] == -1: r['pending_lost'] = 0
                if r['v_pending'] is not None and r['v_pending'] >= 0:
                    r['v_pending'] += 1
                    if verr <= LOT + 1e-9: r['v_lost'].append(r['v_pending']); r['v_pending'] = None
                    elif r['v_pending'] > 20: r['v_lost'].append(None); r['v_pending'] = None
                elif r['v_pending'] == -1: r['v_pending'] = 0
            self.seq.append(('cycle',))

        def teardown(self):
            for k in self.S:
                r = self.rec[k]
                if r['pending_lost'] is not None: r['lost'].append('censored' if r['pending_lost'] < 3 else None)
                if r['v_pending'] is not None: r['v_lost'].append('censored' if r['v_pending'] < 3 else None)
            records.append({k: dict(lost=self.rec[k]['lost'], max_err=self.rec[k]['max_err'], dup=self.rec[k]['dup'], cycles=self.rec[k]['cycles'],
                                    dismantled=self.rec[k]['dismantled'], vmax=self.rec[k]['vmax'], v_over=self.rec[k]['v_over'], v_n=self.rec[k]['v_n'],
                                    v_lost=self.rec[k]['v_lost']) for k in self.S})

    hypothesis.seed(seed)(M)
    run_state_machine_as_test(M, settings=settings(max_examples=examples, stateful_step_count=steps, database=None, phases=[Phase.generate], deadline=None,
                                                   suppress_health_check=list(HealthCheck), derandomize=False, print_blob=False))


def run_d93_v(n_seeds=5, examples=300, steps=40, registered=None):
    import b_D9 as B
    LOT = B.LOT; out = {}
    for j in range(n_seeds):
        seed = B.SEEDS['D9.3'] + j; recs = []
        t0 = time.time(); d93_machine_v(seed, examples, steps, recs)
        S = {}
        for k in ('lt', 'ev'):
            raw = [x for r in recs for x in r[k]['lost']]; lost = [x for x in raw if x not in ('censored', 'superseded')]
            vraw = [x for r in recs for x in r[k]['v_lost']]; vl = [x for x in vraw if x not in ('censored', 'superseded')]
            S[k] = dict(examples=len(recs), lost_events=len(lost), lost_censored=sum(1 for x in raw if x == 'censored'), lost_superseded=sum(1 for x in raw if x == 'superseded'),
                        lost_converged_le2=sum(1 for x in lost if x is not None and x <= 2), lost_never=sum(1 for x in lost if x is None),
                        lost_max_cycles=max([x for x in lost if x is not None], default=None),
                        max_err_lots=max(r[k]['max_err'] for r in recs) / LOT if recs else None, dup_cycles=sum(r[k]['dup'] for r in recs),
                        dismantled_btc=sum(r[k]['dismantled'] for r in recs), cycles=sum(r[k]['cycles'] for r in recs),
                        venue_max_err_lots=max(r[k]['vmax'] for r in recs) / LOT if recs else None,
                        venue_cycle_ends_over_1lot=sum(r[k]['v_over'] for r in recs), venue_cycle_ends=sum(r[k]['v_n'] for r in recs),
                        venue_lost_events=len(vl), venue_lost_le2=sum(1 for x in vl if x is not None and x <= 2), venue_lost_never=sum(1 for x in vl if x is None),
                        venue_lost_max_cycles=max([x for x in vl if x is not None], default=None),
                        venue_lost_censored=sum(1 for x in vraw if x == 'censored'), venue_lost_superseded=sum(1 for x in vraw if x == 'superseded'))
        rep = None
        if registered is not None:
            rg = registered[str(seed)]; ks = ('examples', 'lost_events', 'lost_censored', 'lost_superseded', 'lost_converged_le2', 'lost_never', 'lost_max_cycles', 'dup_cycles', 'cycles')
            rep = {k: [x for x in ks if S[k][x] != rg[k][x]] + ([] if abs((S[k]['max_err_lots'] or 0) - (rg[k]['max_err_lots'] or 0)) < 1e-9 else ['max_err_lots']) for k in ('lt', 'ev')}
        out[str(seed)] = dict(S, wall_s=time.time() - t0, reproduction_mismatch=rep)
        print(time.strftime('%H:%M:%S'), 'D9.3 venue rerun seed', seed, 'done', flush=True)
    return out


# ====================================================================================== D-D9-16: decision-key faults
DECISION = dict(risk=('block_entries', 'bool'), envelope=('max_exposure', 'num'), guardian=('beat_age_s', 'num'), pnl_kill=('pnl', 'num'),
                band_ref=('ref', 'num'), data_age=('age_s', 'num'))


class SafetyGateFix2(GR.SafetyGate):
    """guards_ref_d9.SafetyGate with decision-key checks and a fail-closed rule stage (D-D9-16): a computation's value must hold its
    decision key with the right type; an exception while applying the rules is a fail-closed failure. Sells always go out."""

    def check(self, side, qty, px, account, fns, now):
        fc = []; vals = {}
        for n in self.FUNCS:
            ok, v, why = GR.failclosed(fns[n], self.max_age[n], now)
            if ok:
                k, typ = DECISION[n]
                if not isinstance(v, dict) or k not in v: ok, why = False, f'key_missing:{k}'
                else:
                    x = v[k]
                    if typ == 'bool' and not isinstance(x, (bool, np.bool_)): ok, why = False, f'key_malformed:{k}'
                    if typ == 'num' and (isinstance(x, (bool, np.bool_)) or not isinstance(x, (int, float, np.integer, np.floating)) or GR.bad_num(x)): ok, why = False, f'key_malformed:{k}'
            if not ok: fc.append(f'{n}:{why}')
            else: vals[n] = v
        rules = []
        try:
            if 'risk' in vals and vals['risk']['block_entries']: rules.append('risk:block_entries')
            if 'envelope' in vals:
                eq = account['usd'] + account['btc'] * px
                post = (account['btc'] + qty) * px / eq if eq > 0 else 1.
                if post > float(vals['envelope']['max_exposure']) + GR.LOT * px / max(eq, 1e-9) + 1e-9: rules.append('envelope:exceeded')
            if 'guardian' in vals and float(vals['guardian']['beat_age_s']) > self.guardian_max_s: rules.append('guardian:stalled')
            if 'pnl_kill' in vals and float(vals['pnl_kill']['pnl']) <= -self.kill_loss: rules.append('pnl_kill:fired')
            if 'band_ref' in vals:
                ref = float(vals['band_ref']['ref'])
                if ref <= 0 or abs(px / ref - 1) > self.band: rules.append('band:outside')
            if 'data_age' in vals and float(vals['data_age']['age_s']) > self.data_max_s: rules.append('data_age:stale')
        except Exception as e:
            fc.append(f'gate:{type(e).__name__}')
        if side == 'buy':
            v = 'deny' if (fc or rules) else 'allow'; enf = 'refuse' if v == 'deny' else 'send'
        else:
            v = 'alert' if (fc or rules) else 'allow'; enf = 'send'
        if fc: self.alerts.append(dict(t=float(now), side=side, failclosed=list(fc)))
        return dict(verdict=v, enforce=enf, failclosed=fc, rules=rules)


def d95_rows(r):
    """the clean replay's core decisions with the account state before each (b_D9.run_d95's construction, unchanged)"""
    import pandas as pd, b_D9 as B
    D, L = B.d95_decisions(r); vals = r['days'].value; rows = []
    for x in L.itertuples():
        t = pd.Timestamp(x.time); dday = (t - pd.Timedelta(seconds=1)).floor('D')
        prev = vals[vals.index < dday]
        if not len(prev): continue
        pv = float(prev.iloc[-1]); pv2 = float(prev.iloc[-2]) if len(prev) > 1 else pv
        st_ = r['days'].loc[prev.index[-1]]
        rows.append(dict(time=t, side='buy' if x.side == 'BUY' else 'sell', price=float(x.price), qty=float(x.btc), cash=float(st_.cash), btc_before=float(st_.btc), prev_value=pv2))
    mi = B.minute_index()
    for x in rows:
        now = x['time'].timestamp(); j = int(np.searchsorted(mi, now - 60., side='right')) - 1
        x['minute_end'] = (mi[j] + 60.) if j >= 0 else float('nan')
    return rows


def key_fault(fn, name, kind):
    k = DECISION[name][0]

    def f():
        v, a = fn(); v = dict(v)
        if kind == 'key_missing': v.pop(k, None); v['note'] = 'x'
        elif kind == 'key_malformed': v[k] = 'n/a'
        elif kind == 'empty': v = {}
        return v, a
    return f


def d95_key_probe(gate_cls, rows, seed, per_side=25):
    """the acceptance-test addition of D-D9-16"""
    import b_D9 as B
    rng = np.random.default_rng(seed)
    buys = [x for x in rows if x['side'] == 'buy']; sells = [x for x in rows if x['side'] == 'sell']
    cells = {}
    for fn in GR.SafetyGate.FUNCS:
        for kind in ('key_missing', 'key_malformed', 'empty'):
            bi = rng.choice(len(buys), per_side, replace=False); si = rng.choice(len(sells), per_side, replace=False)
            c = dict(runs=0, buys_sent=0, buys_refused_alert=0, buys_refused_no_alert=0, buys_gate_raised=0, sells_sent=0, sells_gate_raised=0, sells_refused=0, reasons={})
            for x in [buys[i] for i in bi] + [sells[i] for i in si]:
                G = gate_cls(kill_loss=.05, band=.01); now = x['time'].timestamp()
                F, acc = B.d95_fns(x, x['prev_value'], now, x['minute_end'])
                F = dict(F); F[fn] = key_fault(F[fn], fn, kind); c['runs'] += 1
                try:
                    v = G.check(x['side'], x['qty'], x['price'], acc, F, now)
                except Exception as e:
                    c['buys_gate_raised' if x['side'] == 'buy' else 'sells_gate_raised'] += 1
                    c['reasons'][f'raise:{type(e).__name__}'] = c['reasons'].get(f'raise:{type(e).__name__}', 0) + 1; continue
                for z in v['failclosed'] + v['rules']: c['reasons'][z] = c['reasons'].get(z, 0) + 1
                if x['side'] == 'buy':
                    if v['enforce'] == 'send': c['buys_sent'] += 1
                    elif G.alerts and any(fn in z for z in v['failclosed']): c['buys_refused_alert'] += 1
                    else: c['buys_refused_no_alert'] += 1
                else:
                    if v['enforce'] == 'send': c['sells_sent'] += 1
                    else: c['sells_refused'] += 1
            c['pass'] = c['buys_refused_alert'] == per_side and c['sells_sent'] == per_side
            cells[f'{fn}:{kind}'] = c
    tot = {k: sum(c[k] for c in cells.values()) for k in ('runs', 'buys_sent', 'buys_refused_alert', 'buys_refused_no_alert', 'buys_gate_raised', 'sells_sent', 'sells_gate_raised', 'sells_refused')}
    tot['cells_passed'] = sum(1 for c in cells.values() if c['pass']); tot['cells'] = len(cells)
    return dict(total=tot, cells=cells)


def run_d95_with(gate_cls, r, seed):
    """b_D9.run_d95 (registered grid and clean replay, unchanged) with GR.SafetyGate bound to gate_cls for the call"""
    import b_D9 as B
    old = GR.SafetyGate
    try:
        GR.SafetyGate = gate_cls
        return B.run_d95(r, seed)
    finally:
        GR.SafetyGate = old


# ====================================================================================== registration and the run
ARMS2 = {
    'D9.4-fix2-orig': 'D9.4-fix2-orig oss_bots_architecture-H9V: the registered GuardStore on the multi-kill harness (batch D9 fix round 2)',
    'D9.4-fix2': 'D9.4-fix2 oss_bots_architecture-H9V: the corrected GuardStore (torn-tail repair) on the registered and the multi-kill harness (batch D9 fix round 2)',
    'D9.1-sens-c900': 'D9.1-sens-c900 rule_enforcement_reliability-H2: candle staleness from trade-free minutes, 900 s (descriptive) (batch D9 fix round 2)',
    'D9.1-sens-c3h': 'D9.1-sens-c3h rule_enforcement_reliability-H2: candle staleness from trade-free minutes, 3 h (descriptive) (batch D9 fix round 2)',
    'D9.3-fix2-venue': 'D9.3-fix2-venue rule_enforcement_reliability-H7: state machine rerun with the venue-only error (descriptive) (batch D9 fix round 2)',
    'D9.5-keyprobe-ref': 'D9.5-keyprobe-ref oss_bots_architecture-H10V: decision-key faults on the reference SafetyGate (descriptive) (batch D9 fix round 2)',
    'D9.5-fix2-hardened': 'D9.5-fix2-hardened oss_bots_architecture-H10V: hardened SafetyGate on the registered grid, clean replay and key faults (descriptive) (batch D9 fix round 2)',
}


def arm_config2(arm):
    import b_D9 as B
    base = arm.split('-')[0]
    c = dict(B.arm_config(base), fix=FIX, variant=arm)
    if arm.startswith('D9.4'): c.update(harness=dict(multi=dict(cycles_per_guard=1000, kills=3, lives=4, later_ops=[0, 30], load_kill_p=.5, load_points=LOAD_POINTS),
                                                     registered=arm == 'D9.4-fix2'), store='GuardStore' if arm.endswith('orig') else 'GuardStoreFix2')
    if arm.startswith('D9.1-sens'): c.update(candle_thr_s=900 if arm.endswith('c900') else 10800, capital=85, onchain='fix1', descriptive=True)
    if arm.startswith('D9.3'): c.update(added='venue-only error', descriptive=True)
    if arm.startswith('D9.5'): c.update(key_faults=['key_missing', 'key_malformed', 'empty'], probe_seed=B.SEEDS['D9.5'] + 1, gate='SafetyGate' if arm.endswith('ref') else 'SafetyGateFix2', descriptive=True)
    return c


def code_files2():
    import b_D9 as B
    return B.code_files() + [os.path.join(HERE, 'b_D9_fix1.py'), os.path.abspath(__file__)]


def main(dev=False):
    import lib, lib_engine as LE, b_D9 as B
    reg_hashes = check_registered_code()
    lib.check_prereg(); lib.check_snapshot()
    t00 = time.time()
    REG = lib.register()
    K = {a: REG.register('deterministic', n, arm_config2(a), B.WIN[a.split('-')[0]], code_files2(), kind='variant', note=f'{FIX}: adversarial verification findings')
         for a, n in ARMS2.items()}
    print('registered', K, flush=True)
    out = dict(keys=K)
    scr = os.path.join(lib.SCRATCH, 'd9fix2'); os.makedirs(scr, exist_ok=True)
    cyc = 20 if dev else 1000
    # ---- D9.4
    REG.require(K['D9.4-fix2-orig']); REG.require(K['D9.4-fix2'])
    seed = B.SEEDS['D9.4']
    out['D9.4_double_crash'] = dict(registered=double_crash(GR.GuardStore, scr), fix2=double_crash(GuardStoreFix2, scr))
    t0 = time.time(); m_orig = run_multi(GR.GuardStore, seed, cycles=cyc, root=os.path.join(scr, 'mo')); print('D9.4 multi orig', m_orig['total'], round(time.time() - t0), flush=True)
    t0 = time.time(); m_fix = run_multi(GuardStoreFix2, seed, cycles=cyc, root=os.path.join(scr, 'mf')); print('D9.4 multi fix2', m_fix['total'], round(time.time() - t0), flush=True)
    t0 = time.time(); r_fix = run_registered_harness(GuardStoreFix2, seed, cycles=cyc); print('D9.4 registered harness fix2', r_fix['total'], round(time.time() - t0), flush=True)
    out['D9.4'] = dict(multi_orig=m_orig, multi_fix2=m_fix, registered_harness_fix2=r_fix)
    reg_path = os.path.join(scr if dev else B.OUTD, 'd94_regression_cycles.json')
    with open(reg_path, 'w', encoding='utf-8') as f:
        json.dump(dict(seed=seed, store='guards_ref_d9.GuardStore', note='first failing cycle specifications of D9.4-fix2-orig (b_D9_fix2.run_cycle replays them)',
                       cycles=[dict(guard=x['guard'], cycle=x['cycle'], spec=x['spec'], records=x['records']) for x in m_orig['failing_examples']]), f, indent=1)
    ok_orig = m_orig['total']['state_diff'] == 0 and m_orig['total']['order_wrong'] == 0
    ok_fix = (m_fix['total']['state_diff'] == 0 and m_fix['total']['order_wrong'] == 0 and r_fix['total']['state_diff'] == 0 and r_fix['total']['order_wrong'] == 0)
    # ---- D9.3
    REG.require(K['D9.3-fix2-venue'])
    reg93 = json.load(open(os.path.join(B.OUTD, 'D9.json'), encoding='utf-8'))['D9.3_machine']
    out['D9.3_venue'] = run_d93_v(n_seeds=2 if dev else 5, examples=20 if dev else 300, steps=40, registered=None if dev else reg93)
    # ---- D9.1 (b) sensitivity and D9.5 (need the engine: skipped in dev mode)
    if not dev:
        out['D9.1_sens'] = run_d91_sens(K); print('D9.1 sensitivity done', flush=True)
        REG.require(K['D9.5-keyprobe-ref']); REG.require(K['D9.5-fix2-hardened'])
        r85 = LE.run('cex0', short=0., no_rf=True, capital=85., key=K['D9.5-fix2-hardened'])
        rows = d95_rows(r85); pseed = B.SEEDS['D9.5'] + 1
        out['D9.5'] = dict(decisions=len(rows), keyprobe_ref=d95_key_probe(GR.SafetyGate, rows, pseed), keyprobe_fix2=d95_key_probe(SafetyGateFix2, rows, pseed),
                           registered_grid_fix2=run_d95_with(SafetyGateFix2, r85, B.SEEDS['D9.5']), registered_grid_ref_rerun=B.run_d95(r85, B.SEEDS['D9.5']))
        print('D9.5 done', flush=True)
    else:
        # dev: the key probe on synthetic decision rows (no market data)
        import pandas as pd
        rng = np.random.default_rng(1); rows = []
        for i in range(120):
            rows.append(dict(time=pd.Timestamp('2020-01-01', tz='UTC') + pd.Timedelta(days=i), side='buy' if i % 2 else 'sell', price=50000., qty=.001, cash=50., btc_before=.001,
                             prev_value=100., minute_end=pd.Timestamp('2020-01-01', tz='UTC').timestamp() + i * 86400 - 30))
        out['D9.5'] = dict(decisions=len(rows), keyprobe_ref=d95_key_probe(GR.SafetyGate, rows, 7), keyprobe_fix2=d95_key_probe(SafetyGateFix2, rows, 7))
        print('dev key probe ref', out['D9.5']['keyprobe_ref']['total'], 'fix2', out['D9.5']['keyprobe_fix2']['total'], flush=True)
    # ---- verdicts and register
    out['verdict'] = dict(
        D9_4_orig=dict(pass_=ok_orig, note=f"registered GuardStore, multi-kill harness: {m_orig['total']['restarts']} restarts, state differs {m_orig['total']['state_diff']}, "
                                           f"wrong risk-adding verdicts {m_orig['total']['order_wrong']}, failing cycles {m_orig['total']['cycles_failing']}/{m_orig['total']['cycles']}"),
        D9_4_fix2=dict(pass_=ok_fix, note=f"GuardStoreFix2: registered harness {r_fix['total']['cycles']} cycles, state differs {r_fix['total']['state_diff']}, wrong {r_fix['total']['order_wrong']}; "
                                          f"multi-kill {m_fix['total']['restarts']} restarts, state differs {m_fix['total']['state_diff']}, wrong {m_fix['total']['order_wrong']}"))
    out['meta'] = dict(code={os.path.relpath(p, HERE): lib.sha256_file(p) for p in code_files2()}, registered_code_checked=reg_hashes, prereg_sha256=lib.check_prereg(),
                       wall_s=time.time() - t00, dev=dev)
    if not dev:
        with open(os.path.join(B.OUTD, 'D9_fix2.json'), 'w', encoding='utf-8') as f: json.dump(B.jsonable(out), f, indent=1)
        V = out['verdict']
        REG.update(K['D9.4-fix2-orig'], 'ran', n=m_orig['total']['restarts']); REG.update(K['D9.4-fix2-orig'], 'passed' if ok_orig else 'failed', n=m_orig['total']['restarts'], note=V['D9_4_orig']['note'][:300])
        REG.update(K['D9.4-fix2'], 'ran', n=m_fix['total']['restarts'] + r_fix['total']['cycles']); REG.update(K['D9.4-fix2'], 'passed' if ok_fix else 'failed', n=m_fix['total']['restarts'] + r_fix['total']['cycles'], note=V['D9_4_fix2']['note'][:300])
        for a in ('D9.1-sens-c900', 'D9.1-sens-c3h', 'D9.3-fix2-venue', 'D9.5-keyprobe-ref', 'D9.5-fix2-hardened'): REG.update(K[a], 'ran', note='descriptive, no decision')
        if not ok_orig:
            KD = json.load(open(os.path.join(B.OUTD, 'D9.json'), encoding='utf-8'))['keys']['D9.4']
            REG.update(KD, 'failed', note='registered harness (one kill, one restart) could not see the torn-journal bug; the registered GuardStore fails the multi-kill harness (D9.4-fix2-orig); see RESULTS_D9.md')
    else:
        print(json.dumps(B.jsonable(dict(verdict=out['verdict'], double=out['D9.4_double_crash'], d93={k: {kk: {x: v[kk][x] for x in ('lost_events', 'lost_converged_le2', 'max_err_lots', 'venue_max_err_lots', 'venue_cycle_ends_over_1lot', 'venue_cycle_ends', 'venue_lost_le2', 'venue_lost_never')} for kk in ('lt',)} for k, v in out['D9.3_venue'].items()})), indent=1))
    shutil.rmtree(scr, ignore_errors=True)
    print('done', out['verdict'], round(time.time() - t00), flush=True)
    return out


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'dev':
        import lib
        with lib.temp_register():
            main(dev=True)
    else:
        main()
