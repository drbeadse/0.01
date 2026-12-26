"""research_V0.12 batch TF0: the data gate of every frame and intraday entry (PREREG.md section 4, tf28.md section 6; deterministic, no alpha),
and the seven arms of the cancelled batch TF, registered and archived (section 16, RUN-R).

  TF0.1  full histstore.verify. A failure stops everything: TF0.2 to TF0.6 are not run and gate.json says passed = false
  TF0.2  minutes without a trade by year; a year of S1i or S2 above 5% leaves the intraday endpoints
  TF0.3  candles whose high and low fall into the same minute, per frame, S1i and S2; a frame above 10% leaves the first-extreme and
         fill-then-reach endpoints
  TF0.4  Bitstamp candles against CEX.IO quote candles, 2024-09-30..2025-12-08: Cohen's kappa of 'the candle reaches 0.5%' and the lag of the first
         reach. A frame needs kappa >= 0.8 and a median lag of at most 1 minute; otherwise 'proxy not validated' (5 bp trade-through). Printed and
         stored: kappa, lag and pass or fail. No reach rate or count is stored anywhere, not even in a checkpoint
  TF0.5  the share of quote minutes without a change for 15 minutes or more, per month; the rule for execution endpoints
  TF0.6  the phase grid at offset 0 equals the stored candles field by field; every other offset obeys the merge rules on synthetic minutes

TF0 passes when TF0.1 and TF0.6 pass; the others have their own branches (gate.json). Only TF0.1 reads S3 (it compares every stored row), under
TF0's own vault line; every other check ends on 2025-12-08.

gate.json, read by HV, CM and DX: passed, stop_reason, years_removed_intraday [year], frames_excluded_ties [frame], proxy {frame: {validated, label,
trade_through_bp}}, stale_minutes_excluded_from (15), fill_ratio_held_out {from, ratio}.

  python3 -B b_tf0.py                          the real run (needs out/run_ok_TF0.json)
  python3 -B b_tf0.py --dry W0 --to DIR        the real length (15 years of synthetic minutes); PW-ok, PW-bad-store, PW-bad-grid, PW-bad-gates are short"""
import sys; sys.dont_write_bytecode = True
import os, sqlite3

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np, pandas as pd
from numba import njit
import lib
import l2_frame28 as K8
import v12_worlds as VW

FRAMES_REACH = ('5m', '10m', '15m', '30m', '1h', '2h', '3h', '4h', '6h', '10h', '12h', '1d', '2d', '3d', '1w')     # DX-MD's list: every frame with a 0.5% or a basis-point endpoint
VERIFY_ZERO = ('hash_bad', 'mismatches', 'continuity_bad', 'volume_bad', 'shape_bad')
NOTRADE_MAX, TIE_MAX, KAPPA_MIN, LAG_MAX, STALE_MIN, MOVE = .05, .10, .8, 1., 15, .005
CEX0, END = '2024-09-30', '2025-12-09'                          # CEX.IO fit and held windows together (2.1); END is exclusive: no S3 row
HELD0 = '2025-07-01'; FILL_RATIO = 1.070                        # B5.3's held-out ratio, printed beside fill endpoints from HELD0 on
TABLE_21 = {2014: .242, 2015: .291, 2016: .332, 2017: .080}; MAX_FROM_2018 = .040      # 2.1's table of minutes without a trade
STOP = 'not run: data defect'; TF_NOTE = "not run: owner's decision before any outcome was read"
FLAGS = {0: 'with a trade', 1: 'without a trade', 2: 'repaired from exchange history', 3: 'recorded live'}


# ------------------------------------------------------------------ the arms
def tf_arms():
    a = [R.Arm(f'TFR-{f}', 'F-VOL', f'TFR-{f} temporal-hierarchy reconciliation of realized variance', 'TFR', dict(entry='TFR', frame=f, cancelled='RUN-R'), ('2018-01-01', '2025-12-08'), seen=False, archived=TF_NOTE) for f in ('1h', '2h', '4h', '12h', '1d')]
    return a + [R.Arm(f'TFB-{f}', 'F-DIST', f"TFB-{f} B7.5's band mechanism at a neighbour frame", 'TFB', dict(entry='TFB', frame=f, cancelled='RUN-R'), ('2018-01-01', '2025-12-08'), retest_of='B7.5', seen=True, archived=TF_NOTE) for f in ('2h', '12h')]

def _tf0(i, name, window, kind='test', note='', sid=None, **cfg): return R.Arm(sid or f'TF0.{i}', 'deterministic', f'TF0.{i} {name}', '4', dict(check=f'TF0.{i}', **cfg), window, kind=kind, note=note)
S12 = ('2018-01-01', '2025-12-08'); CEXW = (CEX0, '2025-12-08')
ARMS = [
    _tf0(1, 'full histstore verify', ('2011-08-18', '2026-12-09'), sample_blocks=None, zero=VERIFY_ZERO),
    _tf0(2, 'flag census by year', ('2011-08-18', '2025-12-08'), limit=NOTRADE_MAX),
    _tf0(3, 'tie census per frame and window', S12, limit=TIE_MAX, windows=['S1i', 'S2']),
    _tf0(4, 'Bitstamp against CEX.IO candles', CEXW, kappa_min=KAPPA_MIN, lag_max=LAG_MAX, move=MOVE, frames=FRAMES_REACH),
    _tf0(4, 'other readings of the concordance', CEXW, kind='variant', note='reading', sid='TF0.4-readings', readings=['up', 'down', 'fit', 'held', 'all phases', 'signed lag']),
    _tf0(5, 'CEX.IO staleness by month', CEXW, stale_min=STALE_MIN),
    _tf0(6, 'phase grids', ('2011-08-18', '2025-12-08'), offset0='stored candles, all 28 frames', others='merge rules on synthetic minutes')] + tf_arms()


# ------------------------------------------------------------------ TF0.1
def english(v):
    """histstore.verify's report without the words of the bot's own language (flag names, frame names) and without the clock"""
    H = lib.snap('histstore'); back = {he: FLAGS[k] for k, he in H.FLAG_HE.items()}; v = {k: x for k, x in v.items() if k not in ('at', 'why', 'journal')}
    if 'flags' in v: v['flags'] = {back.get(k, str(k)): n for k, n in v['flags'].items()}
    if 'frames' in v: v['frames'] = {k: {a: b for a, b in x.items() if a != 'he'} for k, x in v['frames'].items()}
    return v

def tf0_1(ctx):
    with ctx.s3('TF0.1: histstore.verify compares every stored row, S3 included'): v = lib.store().verify(sample_blocks=None)
    v = english(v); return dict(ok=bool(v['ok']) and all(v.get(k) == 0 for k in VERIFY_ZERO), report=v)

def stopped(ctx): return not ctx.r['TF0.1']['ok']               # a defect in the store: nothing after TF0.1 is computed from it


# ------------------------------------------------------------------ TF0.2
def year_row(y, em, flag, first, end):
    """one year of the flag census: minutes the store should hold (from its first minute to the end), the ones it holds, and their flags"""
    a = max(int(np.datetime64(f'{y}-01-01', 'D').astype(int)) * 1440, first); b = min(int(np.datetime64(f'{y + 1}-01-01', 'D').astype(int)) * 1440, end)
    n = np.bincount(np.asarray(flag, np.int64), minlength=4); want = b - a; w = 'S1i' if 2018 <= y <= 2021 else 'S2' if y >= 2022 else ''
    share = (want - n[0]) / want; return dict(year=y, window=w, minutes=want, missing=want - len(em), with_a_trade=int(n[0]), without_a_trade=int(n[1]), repaired=int(n[2]), live=int(n[3]),
                                          share_without_a_trade=share, share_by_the_flag_alone=n[1] / max(len(em), 1), removed_from_intraday=bool(w and share > NOTRADE_MAX))

def tf0_2(ctx):
    if stopped(ctx): return None
    st = lib.store(); first = int(st.first_min()); end = lib._day(END) * 1440; rows = []
    for y in range(1970 + int(np.datetime64(first // 1440, 'D').astype('datetime64[Y]').astype(int)), 2026):
        M = st.m1(lib._day(f'{y}-01-01'), min(lib._day(f'{y + 1}-01-01'), lib._day(END))); rows.append(year_row(y, M['em'], M['flag'], first, end))
    return rows


# ------------------------------------------------------------------ TF0.3
def tie_row(name, window, r):
    """the share of the window's closed candles whose high and low lie in the same minute (their order is then unknown)"""
    k = np.asarray(r['n']) > 0; n = int(k.sum()); t = int((np.asarray(r['ih'])[k] == np.asarray(r['il'])[k]).sum())
    return dict(frame=name, window=window, candles=n, ties=t, share=t / n if n else None, excluded=bool(n and t / n > TIE_MAX))

def tf0_3(ctx):
    if stopped(ctx): return None
    rows = []
    for nm in lib.snap('tf28').NAMES[1:]:                        # in a one-minute candle the order is never known: the census starts at 5m
        for w, a, b in (('S1i', '2018-01-01', '2022-01-01'), ('S2', '2022-01-01', END)): rows.append(tie_row(nm, w, lib.frame28(nm, a, b, log=None)))
    return rows


# ------------------------------------------------------------------ TF0.4
@njit(cache=False)
def first_reach(o, h, l, ok, starts, L, move):
    """per candle [s, s + L): are all its minutes present, and the first minute (from the open) at which the high reaches open x (1 + move)
    and the low open x (1 - move); -1 when it does not"""
    n = len(starts); whole = np.ones(n, np.bool_); up = np.full(n, -1, np.int64); dn = np.full(n, -1, np.int64)
    for i in range(n):
        s = starts[i]
        for j in range(s, s + L):
            if not ok[j]: whole[i] = False; break
        if not whole[i]: continue
        a = o[s] * (1. + move); b = o[s] * (1. - move)
        for j in range(s, s + L):
            if up[i] < 0 and h[j] >= a: up[i] = j - s
            if dn[i] < 0 and l[j] <= b: dn[i] = j - s
            if up[i] >= 0 and dn[i] >= 0: break
    return whole, up, dn

def kappa(x, y):
    """Cohen's kappa of two yes-or-no series; None when it is undefined (both series constant and equal, or nothing to compare)"""
    x, y = np.asarray(x, bool), np.asarray(y, bool)
    if not len(x): return None
    p, q = x.mean(), y.mean(); e = p * q + (1 - p) * (1 - q); return None if e >= 1. else float(((x == y).mean() - e) / (1. - e))

def concordance(b, q):
    """(kappa, median absolute lag, median signed lag, candles compared) of first-reach arrays (whole, up, dn) of both venues, on the candles that
    both hold in full; one indicator per candle and side, up and down together. Nothing that tells how often a reach happens leaves this
    function"""
    k = b[0] & q[0]; x = np.r_[b[1][k], b[2][k]]; y = np.r_[q[1][k], q[2][k]]; m = (x >= 0) & (y >= 0); d = y[m] - x[m]
    return dict(kappa=kappa(x >= 0, y >= 0), lag=float(np.median(np.abs(d))) if len(d) else None, signed_lag=float(np.median(d)) if len(d) else None, candles=int(k.sum()))

def verdict(kp, lag):
    """the rule of TF0.4. An undefined kappa or lag does not show agreement, so the proxy counts as not validated"""
    if kp is None: return False, 'kappa undefined'
    if lag is None: return False, 'lag undefined'
    bad = [w for w, x in (('kappa below 0.8', kp < KAPPA_MIN), ('median lag above 1 minute', lag > LAG_MAX)) if x]; return not bad, ' and '.join(bad)

def dense(A, cols, a, b):
    """minute rows laid on the full minute grid of the days [a, b): columns and a flag of the minutes that exist with a price"""
    n = (b - a) * 1440; i = np.asarray(A['em'], np.int64) - a * 1440; ok = np.zeros(n, bool); ok[i] = np.all([np.isfinite(A[c]) for c in cols], axis=0); out = []
    for c in cols: x = np.full(n, np.nan); x[i] = A[c]; out.append(x)
    return out, ok

def reach_table(BS, BID, ASK, a, b, frames=FRAMES_REACH, held=None):
    """TF0.4's table and its other readings from the minute rows of Bitstamp and of the best bid and ask for the days [a, b)"""
    (bo, bh, bl), bk = dense(BS, 'ohl', a, b); (qo, qh), k1 = dense(BID, 'oh', a, b); (ao, al), k2 = dense(ASK, 'ol', a, b)
    B = (bo, bh, bl, bk); Q = ((qo + ao) / 2., qh, al, k1 & k2); held = (lib._day(HELD0) if held is None else held) * 1440; rows, more = [], []
    for nm in frames:
        res = {}; L = int(lib.snap('tf28').LEN_MIN[nm])
        for off in lib.phase_offsets(nm):                       # offset 0 is the stored candle and decides; the other phases are a reading
            k0 = int(lib.phase_key(np.array([a * 1440]), nm, off)[0]); t0 = np.asarray(lib.phase_bounds(nm, np.arange(k0, k0 + (b - a) * 1440 // L + 2), off)[0]); t0 = t0[(t0 >= a * 1440) & (t0 + L <= b * 1440)]
            res[off] = (t0, first_reach(*B, t0 - a * 1440, L, MOVE), first_reach(*Q, t0 - a * 1440, L, MOVE))
        t0, x, y = res[0]; c = concordance(x, y); ok, why = verdict(c['kappa'], c['lag'])
        rows.append(dict(frame=nm, kappa=c['kappa'], median_lag_min=c['lag'], result='pass' if ok else 'fail', why=why, label='' if ok else 'proxy not validated'))
        w = x[0] & y[0]; cut = lambda r, k: tuple(v[k] for v in r); pool = lambda i: tuple(np.concatenate([res[o][i][j] for o in res]) for j in range(3))
        more.append(dict(frame=nm, candles_compared=c['candles'], signed_lag=c['signed_lag'], kappa_up=kappa(x[1][w] >= 0, y[1][w] >= 0), kappa_down=kappa(x[2][w] >= 0, y[2][w] >= 0),
                         kappa_fit=concordance(cut(x, t0 + L <= held), cut(y, t0 + L <= held))['kappa'], kappa_held=concordance(cut(x, t0 >= held), cut(y, t0 >= held))['kappa'],
                         **{f'{k}_all_phases': v for k, v in concordance(pool(1), pool(2)).items() if k in ('kappa', 'lag')}))
    return rows, more

def tf0_4(ctx):
    if stopped(ctx): return None
    st = lib.store(); a, b = lib._day(CEX0), lib._day(END); first = int(st.first_min()) // 1440
    bas = lib.snap('histstore').basis(st, max(first, lib._day('2017-08-17')), b)              # by year, up to 2025-12-08; Binance starts on 2017-08-17
    bas = {k: {y: x for y, x in v['years'].items()} for k, v in bas['sources'].items()}
    rows, more = reach_table(st.m1(a, b), st.alt('cex_bid', a, b), st.alt('cex_ask', a, b), a, b); return dict(rows=rows, readings=more, basis=bas)


# ------------------------------------------------------------------ TF0.5
def stale_rows(q, a, b):
    """per calendar month of the days [a, b): quote minutes, those without a change of either side for STALE_MIN minutes or more, and the minutes
    that have no quote at all"""
    em = np.asarray(lib.epoch_min(q.index)); s = q['stale_min'].to_numpy() >= STALE_MIN; mo = lambda x: (np.asarray(x, np.int64) // 1440).astype('datetime64[D]').astype('datetime64[M]')
    allm, want = np.unique(mo(np.arange(a, b) * 1440), return_counts=True); m = mo(em)
    return [dict(month=str(x), minutes=int((m == x).sum()), stale=int((s & (m == x)).sum()), share_stale=float((s & (m == x)).sum() / max((m == x).sum(), 1)), without_a_quote=int(w * 1440 - (m == x).sum())) for x, w in zip(allm, want)]

def tf0_5(ctx):
    if stopped(ctx): return None
    return stale_rows(lib.cex_quotes(CEX0, END), lib._day(CEX0), lib._day(END))


# ------------------------------------------------------------------ TF0.6
class MinuteStore:
    """synthetic minutes behind the one method that lib's phase grid asks for"""
    def __init__(self, M): self.M = M
    def m1(self, a=None, b=None, check=None):
        d = self.M['em'] // 1440; k = (d >= (a if a is not None else d[0])) & (d < (b if b is not None else d[-1] + 1)); return {c: v[k] for c, v in self.M.items()}

@njit(cache=False)
def brute(em, o, h, l, c, vs, tr, key, F, I):
    """the merge rules of a candle, minute by minute and written from their definitions (tf28.py's docstring), not from its code"""
    g = -1; last = -2 ** 62; mh = ml = 0.
    for i in range(len(em)):
        if key[i] != last:
            g += 1; last = key[i]; I[g] = (key[i], 0, 0, 0, em[i], em[i]); F[g] = (o[i], h[i], l[i], c[i], l[i], h[i], 1. - l[i] / o[i], h[i] / o[i] - 1.); lo_so_far = l[i]; hi_so_far = h[i]; first = True
        else: first = False
        if not first:
            F[g, 6] = max(F[g, 6], 1. - l[i] / hi_so_far, 1. - l[i] / o[i]); F[g, 7] = max(F[g, 7], h[i] / lo_so_far - 1., h[i] / o[i] - 1.)      # the fall from an earlier high, the rise from an earlier low
            lo_so_far = min(lo_so_far, l[i]); hi_so_far = max(hi_so_far, h[i])
            if h[i] > F[g, 1]: F[g, 1] = h[i]; I[g, 4] = em[i]; F[g, 4] = lo_so_far                # lbh: the lowest low up to the minute of the high
            if l[i] < F[g, 2]: F[g, 2] = l[i]; I[g, 5] = em[i]; F[g, 5] = hi_so_far                # hbl: the highest high up to the minute of the low
        F[g, 3] = c[i]; I[g, 1] += vs[i]; I[g, 2] += 1; I[g, 3] += tr[i]
    return g + 1

def grid_rules(name, offset, M, a, b):
    """lib.phase_grid at one offset against the brute rules, all candles (closed or not); returns the fields that differ"""
    r = lib.phase_grid(name, offset, a, b, done_only=False); key = np.asarray(lib.phase_key(M['em'], name, offset)); n = len(np.unique(key)); F, I = np.empty((n, 8)), np.empty((n, 6), np.int64)
    m = brute(M['em'], M['o'], M['h'], M['l'], M['c'], M['vs'], (M['flag'] == 0).astype(np.int64), key, F, I); t0, t1 = lib.phase_bounds(name, I[:m, 0], offset)
    want = dict(zip(('o', 'h', 'l', 'c', 'lbh', 'hbl', 'dd_in', 'ru_in'), F[:m].T), **dict(zip(('cid', 'vs', 'n', 'n_trade', 'ih', 'il'), I[:m].T)), t0=t0, t1=t1, n_exp=t1 - t0)
    want['tie'] = (want['ih'] == want['il']).astype(np.int64); want['done'] = (t1 <= int(M['em'][-1]) + 1).astype(np.int64)      # closed once its last minute is stored, as the store marks it
    return [k for k in lib.FRAME_COLS if len(r[k]) != m or not np.array_equal(np.asarray(r[k]), np.asarray(want[k]))]

def tf0_6(ctx):
    if stopped(ctx): return None
    TF, H, st = lib.snap('tf28'), lib.snap('histstore'), lib.store(); first = int(st.first_min()); a, b = first // 1440, lib._day(END)
    zero = ctx.map(lambda c, nm: {k: K8.run_frame(TF, H, st, nm, a, b, first, None)[k] for k in ('phase0_vs_stored', 'frame28_vs_bar_table')}, TF.NAMES)        # L2's own comparison (K8)
    d0 = lib._day('2024-01-01'); M = VW.minutes('PW', VW.words(ctx.seed(6, R.W_PW)), d0, d0 + 45, notrade=.10); k = np.ones(len(M['em']), bool); k[5000:5190] = False; k[20000:23000] = False; k[-7 * 60:] = False     # a gap inside a day, one longer than a day, an unfinished last day
    M = {c: v[k] for c, v in M.items()}; keep = lib._STORE; bad = {}; n = 0
    try:
        lib._STORE = MinuteStore(M)
        for nm in TF.NAMES[1:]:
            for off in lib.phase_offsets(nm)[1:]:
                n += 1; f = grid_rules(nm, off, M, d0, d0 + 45)
                if f: bad[f'{nm}+{off}'] = f
    finally: lib._STORE = keep
    return dict(offset0=dict(zip(TF.NAMES, zero)), other_offsets=n, other_offsets_bad=bad)

def tf0_6_ok(x): return all(f['phase0_vs_stored']['equal'] and f['phase0_vs_stored']['candles'] == f['phase0_vs_stored']['candles_other'] for f in x['offset0'].values()) and not x['other_offsets_bad'] and x['other_offsets'] > 0


# ------------------------------------------------------------------ results
def finish(ctx, r):
    O = R.Outcome; v = r['TF0.1']; rep = v['report']; rep['minutes'] = rep.get('minutes') or 0; files = {'TF0_1_verify.json': rep}; text = lambda xs: ', '.join(map(str, xs)) or 'none'
    say = [f"TF0.1 full verify: {'pass' if v['ok'] else 'FAIL'} ({', '.join(f'{k} {rep.get(k)}' for k in VERIFY_ZERO)}; {rep['minutes']:,} minutes, {rep.get('missing_minutes')} missing)"]
    out = {'TF0.1': O('passed' if v['ok'] else 'failed', n=rep['minutes'], note='' if v['ok'] else 'data defect: every frame and intraday entry and every harvest replay is not run')}
    if not v['ok']:
        for a in ARMS:
            if not a.archived and a.id != 'TF0.1': out[a.id] = O('archived', note=STOP + ' (TF0.1)')
        return R.Result(files, out, say + ['TF0.2 to TF0.6: ' + STOP, 'TF0 does not pass'], gate=dict(passed=False, stop_reason=STOP))
    Y, T, C, S, G = (r[f'TF0.{i}'] for i in range(2, 7)); years = [x['year'] for x in Y if x['removed_from_intraday']]; ties = [f for f in dict.fromkeys(x['frame'] for x in T) if any(x['excluded'] for x in T if x['frame'] == f)]
    diff = [x['year'] for x in Y if (abs(round(x['share_without_a_trade'], 3) - TABLE_21[x['year']]) > 1e-9 if x['year'] in TABLE_21 else x['year'] >= 2018 and round(x['share_without_a_trade'], 3) > MAX_FROM_2018)]
    bad = [x['frame'] for x in C['rows'] if x['result'] == 'fail']; g = tf0_6_ok(G); wrong = [k for k, x in G['offset0'].items() if not x['phase0_vs_stored']['equal']] + list(G['other_offsets_bad']); loader = [k for k, x in G['offset0'].items() if x['frame28_vs_bar_table'] and not x['frame28_vs_bar_table']['equal']]
    files.update({'TF0_2_minutes_by_year.csv': Y, 'TF0_3_ties.csv': T, 'TF0_4_proxy.csv': C['rows'], 'TF0_4_readings.csv': C['readings'], 'TF0_4_basis_by_year.json': C['basis'], 'TF0_5_stale_by_month.csv': S, 'TF0_6_grids.json': G})
    out['TF0.2'] = O('failed' if years else 'passed', n=len(Y), note=f'years removed from intraday endpoints: {text(years)}')
    out['TF0.3'] = O('failed' if ties else 'passed', n=len(T), note=f'frames above 10% ties, out of first-extreme and fill-then-reach endpoints: {text(ties)}')
    out['TF0.4'] = O('failed' if bad else 'passed', n=len(C['rows']), note=f'proxy not validated: {text(bad)}'); out['TF0.4-readings'] = O('ran', n=len(C['readings']))
    out['TF0.5'] = O('ran', n=sum(x['minutes'] for x in S), note='minutes without a quote change for 15 minutes or more leave the execution endpoints'); out['TF0.6'] = O('passed' if g else 'failed', n=len(G['offset0']) + G['other_offsets'], note='' if g else f'grids that differ: {text(wrong)}'[:250])
    say += [f"TF0.2 minutes without a trade: {', '.join(f'''{x['year']} {x['share_without_a_trade']:.1%}''' for x in Y)}; removed from intraday endpoints: {text(years)}; differs from the table of 2.1: {text(diff)}",
            f"TF0.3 ties (high and low in one minute): above 10% in S1i or S2: {text(ties)}"]
    say += [f"TF0.4 {x['frame']}: kappa {'undefined' if x['kappa'] is None else format(x['kappa'], '.3f')}, median lag {'undefined' if x['median_lag_min'] is None else format(x['median_lag_min'], 'g') + ' min'}, {x['result']}" + (f" ({x['label']}: {x['why']})" if x['why'] else '') for x in C['rows']]
    say += [f"TF0.5 quote minutes without a change for 15 minutes or more: {', '.join(f'''{x['month']} {x['share_stale']:.2%}''' for x in S)}", f"TF0.6 phase grids: {'pass' if g else 'FAIL (' + text(wrong) + ')'} ({len(G['offset0'])} frames at offset 0, {G['other_offsets']} other offsets); lib.frame28 differs from the stored candles in: {text(loader)}",
            f"TF0 {'passes' if g else 'does not pass'}", f"batch TF: {len(tf_arms())} arms registered and archived, {TF_NOTE}"]
    gate = dict(passed=g, stop_reason=None if g else STOP, years_removed_intraday=years, frames_excluded_ties=ties, proxy={x['frame']: dict(validated=x['result'] == 'pass', label=x['label'], trade_through_bp=1 if x['result'] == 'pass' else 5) for x in C['rows']},
                stale_minutes_excluded_from=STALE_MIN, fill_ratio_held_out={'from': HELD0, 'ratio': FILL_RATIO})
    dev = [dict(id='D-V12-TF0-1', what="TF0.4 also writes other readings of kappa and of the lag (per side, per window, all phases, signed) and the number of candles compared, in a file of their own and under one counted key; section 4 says that kappa, median lag and pass or fail per frame are printed 'only'",
                why='the readings show whether an open detail of the text decided a verdict; the registered table and the verdict do not use them, and no reach rate or count of reaches is written anywhere')]
    return R.Result(files, out, say, gate=gate, deviations=dev)


# ------------------------------------------------------------------ dry worlds
def full_world(ctx, folder):
    """the real span with a W0 path, close quotes, a day without quotes, some stale stretches, and a second venue for the basis table"""
    M = VW.minutes('W0', VW.words(ctx.seed(0, R.W_W0)), VW.DAY0, VW.DAY1 + 1, start=30000., tick=1., cut_ends=True); g = np.random.default_rng(ctx.seed(1, R.W_W0))
    q = VW.quotes(M, g, stale=[(700, 40), (50000, 300), (500000, 15)], drop_day=lib._day('2025-03-03')); k = M['em'] >= lib._day('2025-01-01') * 1440; bn = {c: M[c][k] * 1.0004 for c in 'ohlc'}; bn['em'] = M['em'][k]
    VW.store(folder, M, dict(cex_bid=q[0], cex_ask=q[1], binance=bn))

def corrupt(path, sql):
    """change exactly one stored row; a statement that changes none would make a world that tests nothing"""
    c = sqlite3.connect(path); n = c.execute(sql).rowcount; c.commit(); c.close()
    if n != 1: raise RuntimeError(f'the corruption changed {n} rows, not one')

def short_world(**k):
    """a short PW store around the CEX.IO windows; notrade, lag and gap decide which gates close"""
    def build(ctx, folder):
        M = VW.minutes('PW', VW.words(ctx.seed(0, R.W_PW)), lib._day('2024-09-02'), lib._day('2025-12-20'), notrade=k.get('notrade', .03)); g = np.random.default_rng(ctx.seed(1, R.W_PW))
        p = VW.store(folder, M, dict(zip(('cex_bid', 'cex_ask'), VW.quotes(M, g, gap_bp=k.get('gap', .3), lag=k.get('lag', 0), stale=[(1000, 60)]))))
        if 'sql' in k: corrupt(p, k['sql'])
    return build

H1 = "tf = 5 AND cid = (SELECT MAX(cid) - 500 FROM bar WHERE tf = 5)"      # one stored 1h candle (5 is tf28.CODE['1h'], the key in SQL)
WORLDS = {
    'W0': R.World(full_world, about='W0 over the real span of the store; the run to measure time, memory and disk'),
    'PW-ok': R.World(short_world(), about='PW, 15 months, close quotes'),
    'PW-bad-store': R.World(short_world(sql='UPDATE bar SET h = h * 1.001 WHERE ' + H1), about='one stored hour candle is wrong: TF0.1 fails'),
    'PW-bad-grid': R.World(short_world(sql='UPDATE bar SET done = 0 WHERE ' + H1), about='a closed candle is marked as open, which verify does not compare: TF0.6 fails'),
    'PW-bad-gates': R.World(short_world(notrade=.08, lag=4, gap=15.), about='8% of the minutes without a trade; quotes 4 minutes late with a wide gap: TF0.2 and TF0.4 fail')}

BATCH = R.Batch('TF0', b=2, script=__file__, arms=ARMS, steps=[('TF0.1', tf0_1), ('TF0.2', tf0_2), ('TF0.3', tf0_3), ('TF0.4', tf0_4), ('TF0.5', tf0_5), ('TF0.6', tf0_6)], finish=finish, s3=True, worlds=WORLDS,
                planned={'deterministic': 7, 'F-VOL': 5, 'F-DIST': 2}, about='TF0: the data gate')

if __name__ == '__main__': sys.exit(R.main(BATCH))
