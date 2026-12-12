"""9.4: steps inside the trend (מדרגות), on every time frame from 1 minute to 1 year.

A staircase is a run of legs where every top is higher than the one before and every low is higher than the one before (or the mirror,
going down). The legs come from a zigzag on the path inside each candle (open, then low and high in the order the candle's colour implies,
then close, plus the jump from the previous close), with a threshold z = 1 x the time frame's median candle move before 2018 (tfengine.MED).

For each time frame the page shows: the current staircase (up, down or mixed) and how many steps it has, the leg now and its size, the
pullback so far against the usual pullback, whether the usual step covers the round-trip cost (0.6%), and the measured question behind
"exploit the steps": after a pullback inside an up-staircase, is the old top reached before the new low more often than a random walk
would say (R50 on history, F2 forward)? The research answer is shown beside it. Nothing here places an order.

One function (walk) is used by the history test (research_9.4/r50.py) and by the live page, so both use the same definition."""
import json, math, os, time
import numpy as np, pandas as pd

try:
    import tfengine as TFE
    TF, NAME, MED = TFE.TF, TFE.NAME, TFE.MED
except Exception:                                                   # standalone use (the research script)
    TF = [('1m', 1), ('5m', 5), ('15m', 15), ('1h', 60), ('4h', 240), ('1d', 1440), ('1w', 10080), ('1mo', 43200), ('1y', 525600)]
    NAME = {'1m': 'דקה', '5m': '5 דקות', '15m': '15 דקות', '1h': 'שעה', '4h': '4 שעות', '1d': 'יום', '1w': 'שבוע', '1mo': 'חודש', '1y': 'שנה'}
    MED = {'1m': .00047, '5m': .00121, '15m': .00202, '1h': .004, '4h': .00815, '1d': .01564, '1w': .05918, '1mo': .15017, '1y': 1.39159}
EVENT_TF = ('15m', '1h', '4h', '1d', '1w')                          # R50
F2_TF = ('1h', '4h', '1d')                                           # forward test
FEE, SLIP, COST_RT, HORIZON, PAD = .0025, .0005, .006, 50, .002
LIVE_CANDLES = 5000
F2 = dict(prereg='research_9.4/PREREG_b.md part m addendum and amendment (F2)', n=100, t=2.4, judged='mean net trade result > 0 with t >= 2.4')


def cid(ix, name, N):
    em = (ix.as_unit('s').asi8 // 60).astype(np.int64)
    if name == '1w': return (em // 1440 + 3) // 7
    if name == '1mo': return ix.year.values.astype(np.int64) * 12 + ix.month.values
    if name == '1y': return ix.year.values.astype(np.int64)
    return em // N


def candles(m, name, N):
    """Minute bars -> candles of the time frame (UTC calendar; weeks from Monday). Returns DataFrame open/high/low/close indexed by start."""
    ix = m.index if m.index.tz is not None else m.index.tz_localize('UTC'); c = cid(ix, name, N)
    st = np.r_[0, np.flatnonzero(c[1:] != c[:-1]) + 1]; en = np.r_[st[1:] - 1, len(m) - 1]
    H = m.high.values; L = m.low.values
    return pd.DataFrame(dict(open=m.open.values[st], high=np.maximum.reduceat(H, st), low=np.minimum.reduceat(L, st), close=m.close.values[en]), index=ix[st])


def _exp_long(p, tgt, stp):
    a, b = math.log(p / stp), math.log(tgt / p)
    return a / (a + b) if a > 0 and b > 0 else None


def _exp_short(p, tgt, stp):
    a, b = math.log(stp / p), math.log(p / tgt)
    return a / (a + b) if a > 0 and b > 0 else None


def walk(O, H, L, C, z, horizon=HORIZON):
    """Zigzag on the candle path and the staircase events with their outcomes.
    Returns dict(pivots=[(kind 'H'/'L', price, candle)], events=[...], skipped=int, d=current leg (+1 up, -1 down, 0 none), ext, ext_i)."""
    n = len(O); piv = []; ev = []; opn = []; skipped = 0
    d = 0; hi = lo = float(O[0]) if n else 0.; ext = 0.; ext_i = 0; hi_i = lo_i = 0
    pts = [0.] * 5
    for k in range(n):
        pts[0] = float(C[k - 1]) if k else float(O[k]); pts[1] = float(O[k])
        if C[k] >= O[k]: pts[2] = float(L[k]); pts[3] = float(H[k])
        else: pts[2] = float(H[k]); pts[3] = float(L[k])
        pts[4] = float(C[k])
        for g in range(1, 5):
            a = pts[g - 1]; b = pts[g]
            if b == a: continue
            if opn:                                                  # outcomes of the open events (a monotonic segment can touch only one side)
                keep = []
                for e in opn:
                    if e['side'] == 'long':
                        if b > a and b >= e['target']: e['outcome'] = 1; e['k_out'] = k
                        elif b < a and b <= e['stop']: e['outcome'] = 0; e['k_out'] = k
                    else:
                        if b < a and b <= e['target']: e['outcome'] = 1; e['k_out'] = k
                        elif b > a and b >= e['stop']: e['outcome'] = 0; e['k_out'] = k
                    if e['outcome'] is None and k - e['k'] > horizon: e['outcome'] = None; e['k_out'] = k; e['no_touch'] = True
                    if e['outcome'] is None and not e.get('no_touch'): keep.append(e)
                opn = keep
            if d == 0:
                if b > hi: hi = b; hi_i = k
                if b < lo: lo = b; lo_i = k
                if b >= lo * (1 + z) and lo_i <= k and b > a: piv.append(('L', lo, lo_i)); d = 1; ext = b; ext_i = k
                elif b <= hi * (1 - z) and b < a: piv.append(('H', hi, hi_i)); d = -1; ext = b; ext_i = k
                continue
            if d == 1:
                if b > ext: ext = b; ext_i = k
                elif b < a and b <= ext * (1 - z):
                    lv = ext * (1 - z); pc = a if a <= lv else lv; piv.append(('H', ext, ext_i)); d = -1; ext = b; ext_i = k
                    if len(piv) >= 4 and piv[-4][0] == 'L' and piv[-1][1] < piv[-3][1] and piv[-2][1] < piv[-4][1]:     # down-staircase: LH and LL
                        tgt = piv[-2][1] * (1 - PAD); stp = piv[-1][1] * (1 + PAD); e_ = _exp_short(pc, tgt, stp)
                        if e_ is None: skipped += 1
                        else: x = dict(side='short', k=k, p=pc, target=tgt, stop=stp, e=e_, outcome=None, k_out=None); ev.append(x); opn.append(x)
            else:
                if b < ext: ext = b; ext_i = k
                elif b > a and b >= ext * (1 + z):
                    lv = ext * (1 + z); pc = a if a >= lv else lv; piv.append(('L', ext, ext_i)); d = 1; ext = b; ext_i = k
                    if len(piv) >= 4 and piv[-4][0] == 'H' and piv[-2][1] > piv[-4][1] and piv[-1][1] > piv[-3][1]:     # up-staircase: HH and HL
                        tgt = piv[-2][1] * (1 + PAD); stp = piv[-1][1] * (1 - PAD); e_ = _exp_long(pc, tgt, stp)
                        if e_ is None: skipped += 1
                        else: x = dict(side='long', k=k, p=pc, target=tgt, stop=stp, e=e_, outcome=None, k_out=None); ev.append(x); opn.append(x)
    for e in ev:
        if e['outcome'] is None: continue
        if e['side'] == 'long':
            ent = e['p'] * (1 + SLIP); ex = e['target'] if e['outcome'] == 1 else e['stop'] * (1 - SLIP); e['net'] = ex * (1 - FEE) / (ent * (1 + FEE)) - 1
        else:
            ent = e['p'] * (1 - SLIP); ex = e['target'] if e['outcome'] == 1 else e['stop'] * (1 + SLIP); e['net'] = ent * (1 - FEE) / (ex * (1 + FEE)) - 1
    return dict(pivots=piv, events=ev, skipped=skipped, d=d, ext=ext, ext_i=ext_i)


def score(events, side='long'):
    """mean(outcome - e) with its t, the hit share against the random-walk share, and the trade view."""
    g = [e for e in events if e['side'] == side and e['outcome'] is not None]; nt = sum(1 for e in events if e['side'] == side and e.get('no_touch'))
    if not g: return dict(n=0, no_touch=nt)
    x = np.array([e['outcome'] - e['e'] for e in g]); r = np.array([e['net'] for e in g])
    t = lambda v: float(v.mean() / v.std(ddof=1) * math.sqrt(len(v))) if len(v) > 2 and v.std(ddof=1) > 0 else None
    tx, tr = t(x), t(r)
    return dict(n=len(g), no_touch=nt, hit_pct=round(float(np.mean([e['outcome'] for e in g])) * 100, 1), expected_pct=round(float(np.mean([e['e'] for e in g])) * 100, 1),
                edge_pts=round(float(x.mean()) * 100, 2), t_edge=round(tx, 2) if tx is not None else None, net_mean_pct=round(float(r.mean()) * 100, 3), t_net=round(tr, 2) if tr is not None else None)


def staircase(piv, d, ext, px):
    """The current staircase from the pivots: direction, number of steps, the leg now."""
    if len(piv) < 2: return dict(kind='none', steps=0)
    hs = [p for p in piv if p[0] == 'H']; ls = [p for p in piv if p[0] == 'L']
    up = 0
    for i in range(len(hs) - 1, 0, -1):
        if hs[i][1] > hs[i - 1][1]: up += 1
        else: break
    upl = 0
    for i in range(len(ls) - 1, 0, -1):
        if ls[i][1] > ls[i - 1][1]: upl += 1
        else: break
    dn = 0
    for i in range(len(hs) - 1, 0, -1):
        if hs[i][1] < hs[i - 1][1]: dn += 1
        else: break
    dnl = 0
    for i in range(len(ls) - 1, 0, -1):
        if ls[i][1] < ls[i - 1][1]: dnl += 1
        else: break
    kind = 'up' if min(up, upl) >= 1 else 'down' if min(dn, dnl) >= 1 else 'mixed'
    steps = min(up, upl) if kind == 'up' else min(dn, dnl) if kind == 'down' else 0
    last = piv[-1]; leg = 'up' if d == 1 else 'down' if d == -1 else 'none'
    since = last[1]; size = (ext / since - 1) * 100 if since else None; back = ((px / ext - 1) * 100) if ext else None
    return dict(kind=kind, steps=int(steps), leg=leg, leg_from=round(float(since), 2), leg_size_pct=round(float(size), 2) if size is not None else None,
                from_extreme_pct=round(float(back), 2) if back is not None else None, last_top=round(float(hs[-1][1]), 2) if hs else None, last_low=round(float(ls[-1][1]), 2) if ls else None)


def legs_stats(piv):
    up = []; dn = []
    for i in range(1, len(piv)):
        a, b = piv[i - 1], piv[i]
        if a[0] == 'L' and b[0] == 'H': up.append(b[1] / a[1] - 1)
        elif a[0] == 'H' and b[0] == 'L': dn.append(1 - b[1] / a[1])
    md = lambda v: round(float(np.median(v)) * 100, 2) if v else None
    return dict(legs=len(up) + len(dn), up_median_pct=md(up), down_median_pct=md(dn), up_cover_cost_pct=round(float(np.mean([x > COST_RT for x in up])) * 100, 1) if up else None)


def research(home):
    """R48, R49, R50 from research_9.4 (if the files are there)."""
    out = {}
    for k, f in (('R48', 'r48.json'), ('R49', 'r49.json'), ('R50', 'r50.json')):
        try: out[k] = json.load(open(os.path.join(home, 'research_9.4', f), encoding='utf-8'))
        except Exception: out[k] = None
    return out


def view(m, home, research_=None):
    """m: minute bars. Every time frame on its last LIVE_CANDLES candles (800 days at most)."""
    if m is None or len(m) < 1500: return dict(ok=False, why='אין מספיק נתוני דקה')
    t0 = time.time(); x = m.iloc[-800 * 1440:]; px = float(x.close.iloc[-1]); rs = research_ if research_ is not None else research(home); r50 = ((rs or {}).get('R50') or {}).get('per_tf') or {}
    rows = []
    for name, N in TF:
        c = candles(x, name, N).iloc[-LIVE_CANDLES:]
        if len(c) < 8: rows.append(dict(name=name, he=NAME[name], ok=False, why=f'{len(c)} נרות בלבד')); continue
        z = MED[name]; w = walk(c.open.values, c.high.values, c.low.values, c.close.values, z)
        sc = staircase(w['pivots'], w['d'], w['ext'], px); ls = legs_stats(w['pivots'])
        ev = [e for e in w['events'] if e['side'] == 'long']; last = ev[-1] if ev else None
        meas = name in EVENT_TF                                      # as in R50: below 15 minutes the 0.2% beyond the old top is larger than a step
        row = dict(name=name, he=NAME[name], ok=True, z_pct=round(z * 100, 3), candles=len(c), since=str(c.index[0])[:16], **sc, **ls,
                   live_long=score(w['events'], 'long') if meas else dict(n=0, note='לא נמדד: בטווח הזה 0.2% מעל השיא גדולים מהמדרגה (כמו ב-R50)'),
                   live_short=score(w['events'], 'short') if meas else dict(n=0), z_covers_cost=bool(z * 2 > COST_RT), research=r50.get(name), open_event=None)
        if meas and last is not None and last['outcome'] is None and not last.get('no_touch'):
            row['open_event'] = dict(p=round(last['p'], 2), target=round(last['target'], 2), stop=round(last['stop'], 2), e_pct=round(last['e'] * 100, 1), since=str(c.index[last['k']])[:16])
        rr = (r50.get(name) or {}).get('shuffled_null_long')
        if rr: row['shuffled_hit_pct'] = rr['hit_pct']
        rows.append(row)
    return dict(ok=True, price=px, rows=rows, made=time.strftime('%Y-%m-%d %H:%M'), took_s=round(time.time() - t0, 2), f2=f2_load(home), research=_research_digest(rs))


def _research_digest(rs):
    out = {}
    try:
        r = rs.get('R48')
        if r: out['R48'] = dict(passed=any(r['R48_passed'].values()), best_2022=max(v['final'] for v in r['periods']['2022+']['variants'].values()), v7_2022=r['periods']['2022+']['v7_core']['final'],
                                limit_share=[v['reload_by_limit_pct'] for v in r['periods']['2022+']['variants'].values()])
    except Exception: pass
    try:
        r = rs.get('R49')
        if r: out['R49'] = dict(level1_any_fee=[k for k, v in r['summary'].items() if v['highest_fee_level1']])
    except Exception: pass
    try:
        r = rs.get('R50')
        if r: out['R50'] = dict(passed=[k for k, v in r['R50_passed'].items() if v], per_tf={k: dict(a=v['2018-2021']['long'], b=v['2022+']['long']) for k, v in r['per_tf'].items()})
    except Exception: pass
    return out


# ---- F2: the steps, forward (from the first day 9.4 runs)
def _f2_path(home): return os.path.join(home, 'data', 'steps', 'f2.json')


def f2_load(home):
    try: return json.load(open(_f2_path(home), encoding='utf-8'))
    except Exception: return None


def f2_update(m, home, now=None):
    """Once a day: the long events confirmed since the start day, graded on the candles since then. Deterministic: recomputed each day."""
    p = _f2_path(home); os.makedirs(os.path.dirname(p), exist_ok=True); st = f2_load(home) or {}
    if not st.get('start'): st['start'] = str((now or pd.Timestamp.now(tz='UTC')).date())
    start = pd.Timestamp(st['start'], tz='UTC'); per = {}
    if m is not None and len(m):
        for name, N in TF:
            if name not in F2_TF: continue
            warm = {'1h': 30, '4h': 120, '1d': 400}[name]; x = m[m.index >= start - pd.Timedelta(days=warm)]
            if len(x) < 100: continue
            c = candles(x, name, N); w = walk(c.open.values, c.high.values, c.low.values, c.close.values, MED[name])
            ev = [e for e in w['events'] if c.index[e['k']] >= start]; s = score(ev, 'long')
            s['verdict'] = ('עבר' if (s.get('t_net') or 0) >= F2['t'] and (s.get('net_mean_pct') or 0) > 0 else 'לא עבר') if s['n'] >= F2['n'] else f"אוסף: {s['n']} מתוך {F2['n']}"     # amended before any data: the trade view only
            per[name] = s
    st.update(per_tf=per, updated=time.strftime('%Y-%m-%d %H:%M'), rule=F2)
    tmp = p + '.tmp'; json.dump(st, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, p)
    return st


def digest(v):
    """For the AI brain: one line per time frame."""
    if not v or not v.get('ok'): return None
    he = {'up': 'מדרגות עולות', 'down': 'מדרגות יורדות', 'mixed': 'מעורב', 'none': 'אין'}
    return {r['name']: (f"{he.get(r.get('kind'), '')} {r.get('steps', 0)}; רגל {r.get('leg')} {r.get('leg_size_pct')}%; ההמשך בחי {((r.get('live_long') or {}).get('hit_pct'))}% מול {((r.get('live_long') or {}).get('expected_pct'))}% במקרה"
                           if r.get('ok') else r.get('why')) for r in v['rows']}
