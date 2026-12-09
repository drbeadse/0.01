#!/usr/bin/env python3
"""7.4: missed opportunities. The real-money configuration (spot V7, panic bid with the funding gate, no short, no interest, the
account's fees) is replayed on the whole history; the price is cut into legs (20% and 10% zigzag), and for every leg: what the
bot knew and decided, how much it caught, how much it missed and why, split into four causes, and what came before.
Also: the periods where the bot saw no edge (core target 25% or less) and what it did in dollars and in bitcoin.
Read only: nothing here changes a decision."""
import numpy as np, pandas as pd

CAUSE_HE = dict(signal='אות: המוח עוד לא הסתובב', confirm='אישור: 5 ימים באותה רמה', level='רמה חלקית', exec='ביצוע')
CAUSE_FIX = dict(
    signal='המוח הסתובב בחציון 2.5–6 ימים אחרי תחילת התנועה. אין דרך לדעת מוקדם יותר בלי לנחש כיוון, ותחזיות כיוון נבדקו על 10 שנים ואין בהן יתרון.',
    confirm='נבדק בסבב 9: אישור של 3 או 4 ימים, אישור מהיר רק לעלייה או רק לירידה, אישור לפי כיוון במקום רמה, והאצה כשטווחי יום ושבוע מסכימים. כולם הרוויחו פחות (מ-2022 פי 2.5–4.36 מול 4.38). האישור מסנן אותות שווא בשוק בלי כיוון, והפספוס בתנועות החזקות הוא המחיר שלו.',
    level='חשיפה חלקית (25%–75%) היא האופן שבו המוח מבטא אי-ודאות. בעלייה היא מפספסת, בירידה היא חוסכת. בבדיקה מ-2022: ירידה מרבית 27.7% מול 67% להחזקה.',
    exec='ההפרש בין היעד לחשיפה בפועל: קניית טווח מוסיפה חשיפה בירידות (לרוב לטובה), עמלות ומינימום פקודה מורידים מעט.')


def zigzag(v, th):
    """Turning points: a move of th from the last extreme confirms a new leg. Before the first leg, high and low are tracked separately."""
    n = len(v)
    if n < 3: return [0, max(n - 1, 0)]
    hi = lo = 0; trend = 0; ext = 0; piv = [0]
    for i in range(1, n):
        if trend == 0:
            if v[i] > v[hi]: hi = i
            if v[i] < v[lo]: lo = i
            if v[hi] > v[lo] * (1 + th):
                if hi > lo: piv = [0, lo] if lo > 0 else [0]; trend = 1; ext = hi
                else: piv = [0, hi] if hi > 0 else [0]; trend = -1; ext = lo
            continue
        if trend == 1:
            if v[i] > v[ext]: ext = i
            elif v[i] < v[ext] * (1 - th): piv.append(ext); trend = -1; ext = i
        else:
            if v[i] < v[ext]: ext = i
            elif v[i] > v[ext] * (1 + th): piv.append(ext); trend = 1; ext = i
    piv.append(n - 1); return sorted(set(piv))


def _bid_trips(L, close_index):
    if L is None or not len(L) or 'track' not in L: return pd.DataFrame(columns=['entry', 'exit', 'ret'])
    x = L[L.track == 'BID'].sort_values('time'); out = []; o = None
    for y in x.itertuples():
        if y.side == 'BUY': o = y
        elif o is not None: out.append(dict(entry=pd.Timestamp(o.time), exit=pd.Timestamp(y.time), ret=float(y.price) / float(o.price) - 1)); o = None
    return pd.DataFrame(out, columns=['entry', 'exit', 'ret'])


def _fmt_money(x): return f'{x:,.0f}$'


def audit(days, E0, close, L=None, funding_high=None, split='2022-01-01'):
    """days: daily frame with value, exposure, target (from the frozen simulate); E0: the brain's daily proposal; close: daily close."""
    c = close.copy(); c.index = pd.DatetimeIndex(c.index).normalize(); c = c[~c.index.duplicated(keep='last')]
    D = days.copy(); D.index = pd.DatetimeIndex(D.index).normalize(); D = D[~D.index.duplicated(keep='last')]
    idx = D.index.intersection(c.index); c = c.reindex(idx); D = D.reindex(idx)
    r = c.pct_change().fillna(0.); x = D.exposure.astype(float).fillna(0.).clip(lower=-1, upper=2); B = D.target.astype(float).ffill().fillna(0.)
    e0 = pd.Series(np.asarray(E0.values, float), index=pd.DatetimeIndex(E0.index).normalize()); e0 = e0[~e0.index.duplicated(keep='last')].reindex(idx).ffill().fillna(0.)
    val = D.value.astype(float); ath = c.cummax(); bt = _bid_trips(L, idx)
    fh = None if funding_high is None else funding_high.reindex(idx)
    out = {}
    for th in (.2, .1):
        p = zigzag(c.values, th); legs = []
        for a, z in zip(p[:-1], p[1:]):
            if z - a < 2: continue
            seg = slice(a + 1, z + 1); rr = r.values[seg]; up = c.iloc[z] > c.iloc[a]
            A, Bt, C = x.values[seg], B.values[seg], e0.values[seg]
            Dd = np.where(C > 0, 1., 0.) if up else np.where(C < 1, 0., 1.); P = np.ones_like(A) if up else np.zeros_like(A)
            k = lambda p_, q_: float(((p_ - q_) * rr).sum() * 1000)
            comp = dict(exec=k(Bt, A), confirm=k(C, Bt), level=k(Dd, C), signal=k(P, Dd)) if up else dict(exec=k(A, Bt), confirm=k(Bt, C), level=k(C, Dd), signal=k(Dd, P))
            i0, i1 = idx[a], idx[z]
            lag_p = next((j - a for j in range(a + 1, z + 1) if (e0.iloc[j] > e0.iloc[a] if up else e0.iloc[j] < e0.iloc[a])), None)
            lag_t = next((j - a for j in range(a + 1, z + 1) if (B.iloc[j] > B.iloc[a] if up else B.iloc[j] < B.iloc[a])), None)
            chg = [dict(date=str(idx[j].date()), frm=round(float(B.iloc[j - 1]) * 100), to=round(float(B.iloc[j]) * 100)) for j in range(a + 1, z + 1) if B.iloc[j] != B.iloc[j - 1]]
            nb = bt[(bt.entry >= i0) & (bt.entry <= i1 + pd.Timedelta(days=1))] if len(bt) else bt
            pre = max(0, a - 30)
            bot = float(val.iloc[z] / val.iloc[a] - 1) if val.iloc[a] > 0 else None
            miss = sum(comp.values()); main = max(comp, key=lambda q: comp[q] if up else -comp[q])
            legs.append(dict(start=str(i0.date()), end=str(i1.date()), days=int(z - a), dir='up' if up else 'down', btc_pct=round(float(c.iloc[z] / c.iloc[a] - 1) * 100, 1),
                             bot_pct=None if bot is None else round(bot * 100, 1), exposure_avg=round(float(A.mean()) * 100, 1), target_avg=round(float(Bt.mean()) * 100, 1),
                             proposal_avg=round(float(C.mean()) * 100, 1), missed=round(miss, 1), **{f'by_{q}': round(v, 1) for q, v in comp.items()}, main=main,
                             days_to_proposal=lag_p, days_to_target=lag_t, target_changes=chg[:12],
                             proposal_start=round(float(e0.iloc[a]) * 100), target_start=round(float(B.iloc[a]) * 100),
                             before=dict(btc_30d_pct=round(float(c.iloc[a] / c.iloc[pre] - 1) * 100, 1), from_ath_pct=round(float(c.iloc[a] / ath.iloc[a] - 1) * 100, 1),
                                         funding_high=None if fh is None or fh.iloc[a] != fh.iloc[a] else bool(fh.iloc[a] == 1.)),
                             bids=int(len(nb)), bids_ret_pct=None if not len(nb) else round(float(nb.ret.mean()) * 100, 2)))
        for g in legs: g['story'] = story(g)
        agg = {}
        for per, m in (('until_2021', lambda s: s < split), ('from_2022', lambda s: s >= split), ('all', lambda s: True)):
            for dr in ('up', 'down'):
                G = [g for g in legs if g['dir'] == dr and m(g['start'])]
                if not G: continue
                agg[f'{per}_{dr}'] = dict(legs=len(G), missed=round(sum(g['missed'] for g in G)), **{f'by_{q}': round(sum(g[f'by_{q}'] for g in G)) for q in ('signal', 'confirm', 'level', 'exec')},
                                          median_days_to_proposal=_med([g['days_to_proposal'] for g in G]), median_days_to_target=_med([g['days_to_target'] for g in G]),
                                          exposure_avg=round(float(np.mean([g['exposure_avg'] for g in G])), 1))
        out[f'zz{int(th * 100)}'] = dict(legs=legs, agg=agg)
    # periods with no edge (target 25% or less): what the bot did in dollars and in bitcoin
    low = (B <= .25).astype(int); grp = (low.diff().fillna(0) != 0).cumsum(); ne = []
    for _, m in low.groupby(grp):
        if m.iloc[0] != 1 or len(m) < 5: continue
        a_, z_ = m.index[0], m.index[-1]; ca, cz, ea, ez = float(c[a_]), float(c[z_]), float(val[a_]), float(val[z_])
        if ea <= 0: continue
        ne.append(dict(start=str(a_.date()), end=str(z_.date()), days=int(len(m)), btc_pct=round((cz / ca - 1) * 100, 1), usd_pct=round((ez / ea - 1) * 100, 1),
                       btc_equiv_pct=round(((ez / cz) / (ea / ca) - 1) * 100, 1)))
    prod = lambda v: round(float(np.prod([1 + q / 100 for q in v]) - 1) * 100, 1)
    out['no_edge'] = dict(periods=ne, summary=None if not ne else dict(periods=len(ne), days=sum(q['days'] for q in ne), btc_pct=prod([q['btc_pct'] for q in ne]), usd_pct=prod([q['usd_pct'] for q in ne]),
                                                                       btc_equiv_pct=prod([q['btc_equiv_pct'] for q in ne]), share_btc_equiv_up=round(100 * sum(q['btc_equiv_pct'] > 0 for q in ne) / len(ne), 1)))
    v0, v1 = float(val.iloc[0]), float(val.iloc[-1]); c0, c1 = float(c.iloc[0]), float(c.iloc[-1])
    out['whole'] = dict(start=str(idx[0].date()), end=str(idx[-1].date()), usd_mult=round(v1 / v0, 2), hold_mult=round(c1 / c0, 2), btc_equiv_mult=round((v1 / c1) / (v0 / c0), 2))
    out['causes'] = dict(names=CAUSE_HE, fixes=CAUSE_FIX)
    return out


def _med(v):
    v = [q for q in v if q is not None]
    return None if not v else float(np.median(v))


def story(g):
    up = g['dir'] == 'up'
    s = (f"המחיר {'עלה' if up else 'ירד'} {abs(g['btc_pct']):.0f}% בין {g['start']} ל-{g['end']} ({g['days']} ימים). "
         f"בתחילת התנועה הבוט היה ב-{g['target_start']}% (המוח הציע {g['proposal_start']}%). ")
    s += (f"המוח הציע {'להעלות' if up else 'להוריד'} חשיפה אחרי {g['days_to_proposal']} ימים" if g['days_to_proposal'] is not None else f"המוח לא הציע {'להעלות' if up else 'להוריד'} חשיפה בתנועה הזו")
    s += (f", והיעד השתנה אחרי {g['days_to_target']} ימים" if g['days_to_target'] is not None else ', והיעד לא השתנה בתנועה')
    if g['days_to_target'] is not None and g['days_to_proposal'] is not None and g['days_to_target'] - g['days_to_proposal'] > 6:
        s += ' (ההצעה זזה בין רמות, ולכן האישור של 5 ימים באותה רמה התאפס)'
    s += '. '
    s += f"חשיפה ממוצעת {g['exposure_avg']:.0f}%. "
    if up: s += f"החשבון {'עלה' if (g['bot_pct'] or 0) >= 0 else 'ירד'} {abs(g['bot_pct'] or 0):.1f}%; פוספסו כ-{_fmt_money(g['missed'])} לכל 1,000$."
    else:
        s += f"החשבון {'ירד' if (g['bot_pct'] or 0) < 0 else 'עלה'} {abs(g['bot_pct'] or 0):.1f}% (ביטקוין ירד {abs(g['btc_pct']):.0f}%); "
        s += f"הפסד שלא נחסך: כ-{_fmt_money(-g['missed'])} לכל 1,000$." if g['missed'] < 0 else f"בלי הפסד שאפשר היה לחסוך (+{_fmt_money(g['missed'])} לכל 1,000$)." 
    b = g['before']; s += f" לפני: 30 יום {b['btc_30d_pct']:+.0f}%, {b['from_ath_pct']:.0f}% מהשיא."
    if g['bids']: s += f" קניות טווח בתנועה: {g['bids']} (ממוצע {g['bids_ret_pct']:+.2f}%)."
    return s


# ---------------------------------------------------------------- 7.5: every swing at every scale, also inside candles
try:
    from numba import njit as _njit
except Exception:                                   # without numba the same loop runs in Python (slower, same result)
    def _njit(f): return f


@_njit
def _zig_fast(v, th):
    n = len(v); piv = np.empty(n, np.int64); m = 0; hi = 0; lo = 0; tr = 0; ext = 0
    piv[m] = 0; m += 1
    for i in range(1, n):
        if tr == 0:
            if v[i] > v[hi]: hi = i
            if v[i] < v[lo]: lo = i
            if v[hi] > v[lo] * (1 + th):
                if hi > lo:
                    if lo > 0:
                        piv[m] = lo; m += 1
                    tr = 1; ext = hi
                else:
                    if hi > 0:
                        piv[m] = hi; m += 1
                    tr = -1; ext = lo
            continue
        if tr == 1:
            if v[i] > v[ext]: ext = i
            elif v[i] < v[ext] * (1 - th):
                piv[m] = ext; m += 1; tr = -1; ext = i
        else:
            if v[i] < v[ext]: ext = i
            elif v[i] > v[ext] * (1 + th):
                piv[m] = ext; m += 1; tr = 1; ext = i
    piv[m] = n - 1; m += 1
    return piv[:m]


def _secs(ix):
    """Unix seconds of a time index, whatever unit pandas stores it in."""
    return ((ix - pd.Timestamp(0, tz='UTC')) // pd.Timedelta(seconds=1)).values.astype(np.int64)


TF_SEC = (('15m', 900), ('1h', 3600), ('4h', 14400), ('1d', 86400), ('1w', 604800))


def swing_map(m, ths=(.005, .01, .02, .03, .05, .10, .20), fees=(('A', .0025), ('B', .0015)), since='2022-01-01'):
    """m: minute frame (open/high/low/close/volume) of the whole history. For every swing size: how many swings, how many fall
    inside each 15m/1h/4h/1d/1w candle, and the profit a perfect trader would have taken after maker fees on both sides
    (long only: every rise; with bitcoin held: every swing). Plus each candle size's typical range against its net move."""
    c = np.ascontiguousarray(m.close.values.astype(np.float64)); sec = _secs(m.index)
    years = max((sec[-1] - sec[0]) / 86400 / 365.25, 1e-9); yr = m.index.year.values; keys = {tf: sec // s for tf, s in TF_SEC}
    ncand = {tf: len(np.unique(k)) for tf, k in keys.items()}; rows = []
    for th in ths:
        p = _zig_fast(c, th)
        if len(p) < 3: continue
        s = c[p[1:]] / c[p[:-1]] - 1; up = s > 0; inner = p[1:-1]
        row = dict(th_pct=round(th * 100, 2), n=int(len(s)), per_year=round(len(s) / years, 1), avg_up_pct=round(float(s[up].mean()) * 100, 2) if up.any() else None,
                   avg_down_pct=round(float(s[~up].mean()) * 100, 2) if (~up).any() else None, median_minutes=float(np.median(np.diff(p))))
        for nm, f in fees:
            nu = np.expm1(np.log1p(s[up]) + 2 * np.log1p(-f)); na = np.expm1(np.log1p(np.abs(s)) + 2 * np.log1p(-f))
            row[f'oracle_long_pct_year_{nm}'] = round(float(nu[nu > 0].sum()) / years * 100)
            row[f'oracle_both_pct_year_{nm}'] = round(float(na[na > 0].sum()) / years * 100)
        for tf, k in keys.items():
            _, cnt = np.unique(k[inner], return_counts=True)
            row[f'in_{tf}'] = dict(mean=round(len(inner) / ncand[tf], 2), share_2plus=round(float((cnt >= 2).sum()) / ncand[tf] * 100, 1))
        ys = {}
        for y in np.unique(yr[p[1:]]):
            mm = yr[p[1:]] == y; ys[int(y)] = int(mm.sum())
        row['by_year'] = ys; rows.append(row)
    cand = {}
    mm = m[m.index >= pd.Timestamp(since, tz='UTC')] if since else m
    if len(mm) > 100:
        s2 = _secs(mm.index)
        for tf, sv in TF_SEC:
            g = pd.Series(s2 // sv)
            o = mm.open.groupby(g.values).first(); h = mm.high.groupby(g.values).max(); l = mm.low.groupby(g.values).min(); cl = mm.close.groupby(g.values).last()
            rng = np.log(h / l); net = np.abs(np.log(cl / o))
            cand[tf] = dict(n=int(len(o)), range_pct=round(float(np.expm1(rng.median())) * 100, 3), net_pct=round(float(np.expm1(net.median())) * 100, 3),
                            ratio=round(float((rng / net.replace(0, np.nan)).median()), 2))
    return dict(swings=rows, candles=cand, since=since, start=str(m.index[0])[:10], end=str(m.index[-1])[:16], minutes=int(len(m)))
