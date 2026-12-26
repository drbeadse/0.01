#!/usr/bin/env python3
"""9.9.21: the time machine. The learning parts of the bot are run over the history one simulated day after another, each seeing only
what was known on that day, so years of "live" record exist after hours of computing instead of after years of waiting.

  arena    the whole arena (breeding, the judge, culling, the meta account) is stepped day by day from START. What is recorded is what
           the bot would have DONE: on each day, the position of the accounts that were champions on that day (nothing when there were
           none), and what the next day paid. Three more accounts beside it show what the judge is worth: the meta account without the
           judge, "follow the best account of the judge's stretch" without the bar, and holding.
  tracks   the coin tracks (multi.py) walked forward: at every month the variant of each track is chosen again from the past only,
           and the next month is recorded. Every recorded day is a day the choice had not seen.
  gate     before a part is replayed it is checked for looking ahead on the real data: the last hours are changed and no earlier
           decision may move. A part that fails is marked and its replay does not count.
  vault    the last VAULT days are not replayed at all. Opening the vault runs them once; it can be done once per version of the bot,
           every opening is written down, and every opening raises the t that is needed (it is one more try).
  stress   the walk is run again with double costs, with every decision one hour late, and without the largest coin.
  parity   the live record of the tracks against the replay of the same days: the same numbers, or the replay is not to be trusted.
No keys, no orders. The replay has its own arena state (state/replay_arena) and never touches the live one."""
import json, math, os, time
import numpy as np, pandas as pd

P0 = dict(start='2018-01-01', vault_days=365, budget_s=600, wf_first_days=580, gate_hours=500)


def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return 0. if len(x) < 5 or x.std() < 1e-12 else float(x.mean() / x.std(ddof=1) * math.sqrt(len(x)))


def stats(r):
    r = np.asarray(r, float); r = r[np.isfinite(r)]
    if not len(r): return dict(n=0, ret=0., t=0., sharpe=0., dd=0.)
    v = np.cumprod(1 + r); sd = r.std(ddof=1) if len(r) > 1 else 0.
    cl = lambda x: round(float(min(99., max(-99., x))), 2)
    return dict(n=int(len(r)), ret=round(float(v[-1] - 1) * 100, 2), t=cl(tstat(r)), sharpe=cl(r.mean() / sd * math.sqrt(365)) if sd > 1e-12 else 0.,
                dd=round(float((v / np.maximum.accumulate(v) - 1).min()) * 100, 2))


def t_required(n): return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)


# ---------------------------------------------------------------- V0.11 stage 1 (FB-1): the history page's replay of V7
# engine.hist_get (/api/history?start=, history.html) has called RP.build(W7, r7, r3, pr, I_, start, capital, label, home) since the 9.9.23
# import, but this module became the time machine in 9.9.21 and had no build(): every open of the history page raised AttributeError. No
# earlier copy of build() exists in this repository, so it is written again here from what the page reads (history.html: days, decisions,
# actions, orders, positions, quarters, years, summary, notes, and the four graded sections: grade (every action graded in hindsight, the
# forecasts against reality by year, the quarterly self-correction, the range chart) and expect (the expectations against reality, from
# expect.py, the module the engine's daily_expect uses)). It is pure: it reads only its arguments (the frozen V7 and V3 runs the engine
# has just made, the daily preparation and the light inputs), never the clock, a file or the network, so the same inputs give the same bytes
# (tests/test_v011_f1.py checks that, and that the past decisions do not move when later days are added).
HE_TRACK = {'CORE': 'ליבה', 'BID': 'קניית טווח', 'SHORT': 'שורט'}
HE_SIDE = {'BUY': 'קנייה', 'SELL': 'מכירה'}
HOLD_FEE = .0025                                         # buy-and-hold: one buy on the first day at 0.25% (as engine.hist_all_build)


def _num(x, nd=2):
    """a finite number rounded, or None (the page and JSON read no NaN)"""
    try: x = float(x)
    except (TypeError, ValueError): return None
    return round(x, nd) if math.isfinite(x) else None


def _col(s, nd=2, scale=1.):
    return [_num(v * scale, nd) for v in np.asarray(s, float)]


def _streak(e):
    """days in a row the value has held, ending at each day (NaN breaks the run)"""
    out = []; k = 0; p = None
    for v in np.asarray(e, float):
        if v != v: k = 0; p = None
        else: k = k + 1 if p == v else 1; p = v
        out.append(k if v == v else None)
    return out


def _day_of(ix):
    """the day the frozen code (W4._keys) puts a 5-minute bar or a daily window on: the day its interval ends in (00:05 opens the day; the
    bar labelled 00:00 closes the day before)"""
    return (pd.DatetimeIndex(ix) - pd.Timedelta(seconds=1)).floor('D')


def _pct(m):
    """the share of True in m, in %, or None when m is empty"""
    m = np.asarray(m, bool)
    return _num(100. * float(m.mean()), 1) if m.size else None


GRADE_NOTE = ('כל פעולה נבדקת בדיעבד מול מחיר הסגירה היומי 7 ו-30 יום אחריה: קנייה צדקה אם המחיר עלה, מכירה אם ירד, ובשורט הפוך. בטבלת השנים: '
              'הטווח הצפוי הוא תחזית הטווח היומי הקפואה (V4) שהבוט עובד איתה, מול הטווח בפועל; רמות 30% ו-20% הן הרמות שהעבר אומר שנוגעים בהן '
              'ב-30% וב-20% מהימים; הכיוון הוא הצעת המוח של אותו יום (מעל 50% = עלייה, מתחת ל-50% = ירידה, 50% בדיוק = בלי כיוון, לא נספר) מול הסגירה '
              '7 ו-30 יום אחר כך, ולצדו כמה פעמים המחיר באמת עלה; טווח 30 יום הוא פס 80% למחיר בעוד 30 יום מתנועות 30 הימים של עד 3 השנים שלפני '
              'היום (יעד 80). כל תחזית בנויה רק ממה שהיה ידוע באותו יום; רק התוצאה עצמה באה אחריו.')
SELF_HE = lambda s: None if not s else f"נגיעה {s.get('touch_pct')}%, החזקה {s.get('hold_days')} ימים, תנודתיות פי {s.get('vol_ratio')}"


def grade(idx, acts, positions, r7, pr, E0):
    """The page's 'how right was the bot' sections (history.html grade()): every action graded in hindsight by track and side, the
    forecasts against reality by year, the quarterly self-correction of the range bid, and the daily range chart. Every forecast is the
    one the bot had on that day (the frozen range forecast, the brain's proposal, a band from the past only); only the outcome is later."""
    A = pd.DataFrame(acts, columns=['track', 'side', 'day', 'r7', 'r30', 'usd30']) if acts else pd.DataFrame(columns=['track', 'side', 'day', 'r7', 'r30', 'usd30'])
    fl = lambda s: pd.to_numeric(s, errors='coerce').astype(float)
    tracks = []
    for tr in HE_TRACK.values():
        for sd in HE_SIDE.values():
            g = A[(A.track == tr) & (A.side == sd)]
            if not len(g): continue
            r7_ = fl(g.r7).dropna().values; r30_ = fl(g.r30).dropna().values
            tracks.append(dict(track=tr, side=sd, n=int(len(g)), right7=_pct(r7_ > 0), right30=_pct(r30_ > 0), avg30=_num(r30_.mean()) if len(r30_) else None,
                               med_right=_num(np.median(r30_[r30_ > 0])) if (r30_ > 0).any() else None, med_wrong=_num(np.median(r30_[r30_ <= 0])) if (r30_ <= 0).any() else None))
    # the frozen daily range forecast (W4's, inside V7's run), each window on its own day
    F = r7.get('F'); cols = ['R', 'Rhat', 'up', 'dn', 'kd_20', 'ku_20', 'kd_30', 'ku_30']
    if F is not None and len(F) and all(k in F for k in cols):
        G = F[cols].copy(); G.index = _day_of(G.index); G = G[~G.index.duplicated(keep='first')].reindex(idx).astype(float)
    else: G = pd.DataFrame(np.nan, index=idx, columns=cols)
    R = G.R.values; Rh = G.Rhat.values; fin = np.isfinite(R) & np.isfinite(Rh) & (Rh > 0)
    ratio = np.where(fin, R / np.where(fin, Rh, 1.), np.nan); r30m = pd.Series(ratio).rolling(30, min_periods=10).median().values
    with np.errstate(invalid='ignore'):
        lo30 = G.dn.values >= G.kd_30.values * Rh; hi30 = G.up.values >= G.ku_30.values * Rh; none20 = (G.dn.values < G.kd_20.values * Rh) & (G.up.values < G.ku_20.values * Rh)
    ok30 = fin & np.isfinite(G.kd_30.values) & np.isfinite(G.ku_30.values); ok20 = fin & np.isfinite(G.kd_20.values) & np.isfinite(G.ku_20.values)
    # direction: the brain's proposal of the day (known at its close) against the close 7 and 30 days later; the 30-day band from the past only
    cl = pr['d']['close'].astype(float); cl = cl[~cl.index.duplicated(keep='last')]; lc = np.log(cl)
    e = (E0 if isinstance(E0, pd.Series) else pd.Series(E0, dtype=float)).astype(float); e = e[~e.index.duplicated(keep='last')].reindex(cl.index)
    call = np.sign(e.values - .5); dirs = {}
    for h in (7, 30):
        fw = (lc.shift(-h) - lc).values; kn = np.isfinite(fw) & np.isfinite(call) & (call != 0)
        dirs[h] = (pd.Series(kn, index=cl.index).reindex(idx, fill_value=False).values, pd.Series(np.where(kn, np.sign(fw) == call, False), index=cl.index).reindex(idx, fill_value=False).values,
                   pd.Series(np.isfinite(fw), index=cl.index).reindex(idx, fill_value=False).values, pd.Series(np.nan_to_num(fw) > 0, index=cl.index).reindex(idx, fill_value=False).values)
    past30 = lc - lc.shift(30); lo_b = past30.rolling(1095, min_periods=365).quantile(.1); hi_b = past30.rolling(1095, min_periods=365).quantile(.9); out30 = lc.shift(-30) - lc
    okb = (out30.notna() & lo_b.notna() & hi_b.notna()).reindex(idx, fill_value=False).values; inb = ((out30 >= lo_b) & (out30 <= hi_b)).reindex(idx, fill_value=False).values
    years = []; yv = idx.year.values; ay = A.day.astype(str).str[:4].values if len(A) else np.array([], dtype=str)
    for y in sorted(set(yv)):
        m = yv == y; a_ = A[ay == str(y)] if len(A) else A; core = a_[a_.track == HE_TRACK['CORE']]; rc = fl(core.r30).dropna().values; u30 = fl(a_.usd30).dropna().values
        k7, h7, n7, u7 = dirs[7]; k30, h30, n30, u30d = dirs[30]
        years.append(dict(year=int(y), core_n=int(len(core)), core_right30=_pct(rc > 0), all_usd30=_num(u30.sum()) if len(u30) else None,
                          range_ratio=_num(np.nanmedian(ratio[m]), 2) if np.isfinite(ratio[m]).any() else None, touch_low30=_pct(lo30[m & ok30]), touch_high30=_pct(hi30[m & ok30]),
                          band80=_pct(none20[m & ok20]), dir7_hit=_pct(h7[m & k7]), dir7_up=_pct(u7[m & n7]), dir30_hit=_pct(h30[m & k30]), dir30_up=_pct(u30d[m & n30]), band30=_pct(inb[m & okb])))
    # the range bid's quarterly setting (V7 chooses it from the round trips already closed) and what each quarter's own round trips made
    Q = list(r7.get('choices') or []); first = str(idx[0].date()) if len(idx) else ''; bids = [p for p in positions if p.get('track') == HE_TRACK['BID'] and p.get('ret') is not None]
    selfcorr = []
    for i, q in enumerate(Q):
        a = str(q.get('quarter')); z = str(Q[i + 1].get('quarter')) if i + 1 < len(Q) else '9999-12-31'
        if z <= first: continue
        tr_ = [float(p['ret']) for p in bids if a <= str(p['open'])[:10] < z]
        selfcorr.append(dict(quarter=a, setting=SELF_HE(q.get('setting')), changed=bool(i > 0 and q.get('setting') != Q[i - 1].get('setting')), past_score=_num(q.get('score'), 3),
                             trades=len(tr_), result=_num((float(np.prod([1 + x / 100 for x in tr_])) - 1) * 100) if tr_ else None))
    summ = dict(quarters=len(selfcorr), changed=sum(1 for x in selfcorr if x['changed']), quarters_traded=sum(1 for x in selfcorr if x['trades']),
                quarters_positive=sum(1 for x in selfcorr if x['trades'] and (x['result'] or 0) > 0))
    series = dict(exp=[_num(x) for x in np.expm1(Rh) * 100], act=[_num(x) for x in np.expm1(np.where(np.isfinite(R), R, np.nan)) * 100], ratio30=[_num(x, 3) for x in r30m])
    return dict(tracks=tracks, years=years, selfcorr=selfcorr, selfcorr_summary=summ, series=series, note=GRADE_NOTE)


def expect_view(val, hold, expo):
    """The page's 'expectations against reality' (history.html expect()): the same computation as the engine's daily_expect, on this run.
    calibration: every 91 (30: 31) days an 80% band for the run's value 90 (30) days later from the past only, and where reality landed;
    mc: the spread of 1,000$ from the run's last day, its width corrected by the calibration's misses. expect.py is seeded: same bytes."""
    import expect as EX
    cal = EX.calibration(val, hold, expo); cal30 = EX.calibration(val, hold, expo, H=30, step=31)
    al = {h: c_['alpha_now'] for h, c_ in ((90, cal), (30, cal30)) if c_} or None
    return dict(mc=EX.montecarlo(val, hold, expo, alpha=al), calibration=cal, calibration30=cal30)


def build(W7, r7, r3, pr, I_, start, capital, label, home=None):
    """The history page of the main account: V7's frozen run from `start`, day by day. W7: the frozen V7 module (its REASON and OUTCOME
    texts); r7, r3: W7.simulate and the frozen V3 run from `start` on the same inputs; pr: the daily preparation (daily bars, the core's
    parts); I_: the light inputs (the 5-minute bars, the unconfirmed core level E0). home is not read (kept for the engine's call)."""
    D = r7['days']; idx = D.index; d = pr['d'].reindex(idx); c = d['close'].astype(float)
    reason_he = getattr(W7, 'REASON', {}) or {}; outcome_he = getattr(W7, 'OUTCOME', {}) or {}
    val = D['value'].astype(float); c0 = float(c.dropna().iloc[0]) if c.notna().any() else float('nan')
    hold = capital * c / c0 * (1 - HOLD_FEE)
    v3 = r3['eq'][~r3['eq'].index.duplicated(keep='last')].reindex(idx).ffill() if r3 is not None and len(r3.get('eq', [])) else pd.Series(np.nan, index=idx)
    dd = (val / val.cummax() - 1) * 100
    # the core's inputs as the decision of each day saw them: the level of the day before (the confirmed target of day X trades from X+1)
    E0 = pd.Series(I_['E0'], dtype=float).reindex(idx) if not isinstance(I_['E0'], pd.Series) else I_['E0'].astype(float).reindex(idx)
    prop = E0.shift(1); streak = pd.Series(_streak(E0.values), index=idx, dtype=float).shift(1)
    part = {k: (pr[k].reindex(idx).shift(1) if isinstance(pr.get(k), pd.Series) else pd.Series(np.nan, index=idx)) for k in ('rule', 'ml', 'q')}
    # the range bid's plan of each day: the plan row of the day's first 5-minute bar, whole (a row is never mixed from several), each row on
    # the frozen code's own day (_day_of: the bar labelled 00:00 is the last bar of the day before)
    P = r7.get('plan'); C5 = I_['b5']['close'].values; pl = pd.DataFrame(index=idx, columns=['range', 'level', 'touch', 'vol', 'need', 'active'], dtype=float)
    if P is not None and len(P):
        q_ = P.copy(); q_['day'] = _day_of(q_.index); q_ = q_[~q_['day'].duplicated(keep='first')].set_index('day')
        q_['level'] = [C5[int(t)] * math.exp(-float(x)) if x == x and 0 <= int(t) < len(C5) else np.nan for t, x in zip(q_['t'], q_['level_dist'])]
        q_ = q_.reindex(idx)
        pl = pd.DataFrame(dict(range=q_['range'].astype(float) * 100, level=q_['level'].astype(float), touch=q_['touch_pct'].astype(float), vol=q_['vol_ratio'].astype(float),
                               need=q_['vol_needed'].astype(float), active=q_['active'].fillna(False).astype(bool)), index=idx)
    tg = D['target'].astype(float) * 100
    days = dict(date=[str(x.date()) for x in idx], o=_col(d['open']), h=_col(d['high']), l=_col(d['low']), c=_col(c), value=_col(val), hold=_col(hold), v3=_col(v3),
                cash=_col(D['cash']), btc=_col(D['btc'], 8), short=_col(D['short_btc'], 8), exposure=_col(D['exposure'], 2, 100.), dd=_col(dd, 2),
                interest=_col(D['interest'], 6), funding=_col(D['funding'], 6), target=_col(tg, 1), proposal=_col(prop, 1, 100.), streak=[None if x != x else int(x) for x in streak.values],
                rule=_col(part['rule'], 1, 100.), ml=_col(part['ml'], 1, 100.), q=_col(part['q'], 1, 100.), wanted=_col(D['wanted']), done=_col(D['done']),
                reason=[reason_he.get(int(x), '') if x == x else '' for x in D['reason'].astype(float).values],
                range=_col(pl['range'], 3), level=_col(pl['level']), touch=_col(pl['touch'], 1), vol=_col(pl['vol'], 3), need=_col(pl['need'], 3),
                active=[bool(x) for x in pl['active'].fillna(False).values])
    # one row for every day the core did something or was about to: the target moved, a trade, or a proposal still waiting for its 5 days
    decisions = []; prev = None
    for i, day in enumerate(days['date']):
        t_, p_, dn_ = days['target'][i], days['proposal'][i], days['done'][i] or 0.
        moved = prev is not None and t_ is not None and t_ != prev; waiting = p_ is not None and t_ is not None and p_ != t_
        if moved or dn_ != 0 or waiting:
            pc = lambda v: '—' if v is None else f'{v:g}'
            src = f"חוקי מגמה {pc(days['rule'][i])}%, מודל למידה {pc(days['ml'][i])}%, אחוזון שווי {pc(days['q'][i])}%"
            if moved: why = f'היעד עבר מ-{pc(prev)}% ל-{pc(t_)}%: הצעת המוח {pc(p_)}% החזיקה {pc(days["streak"][i])} ימים ברצף ({src})'
            elif waiting: why = f'המוח מציע {pc(p_)}% ({pc(days["streak"][i])} ימים ברצף); היעד נשאר {pc(t_)}% עד שההצעה מחזיקה 5 ימים ברצף ({src})'
            else: why = f'היעד {pc(t_)}% לא השתנה: ההחזקה הותאמה אליו ({days["reason"][i]})'
            decisions.append(dict(date=day, prev=prev, target=t_, proposal=p_, wanted=days['wanted'][i], done=days['done'][i], result=days['reason'][i], why=why))
        if t_ is not None: prev = t_
    # every action of the frozen ledger, with how it looked 7 and 30 days later (at the daily close; a short counts the other way)
    L = r7['L']; cl = pr['d']['close'].astype(float); cli = cl.index; acts = []
    for x in L.itertuples(index=False):
        t = pd.Timestamp(x.time); sg = 1 if x.side == 'BUY' else -1
        if x.track == 'SHORT': sg = -sg
        g7 = g30 = u30 = None; d0 = t.floor('D')
        for h_ in (7, 30):
            j = int(cli.searchsorted(d0 + pd.Timedelta(days=h_)))
            if j < len(cl):
                pf = float(cl.iloc[j]); r_ = _num(sg * (pf / float(x.price) - 1) * 100)
                if h_ == 7: g7 = r_
                else: g30 = r_; u30 = _num(sg * float(x.btc) * (pf - float(x.price)))
        acts.append(dict(time=str(t)[:16], day=str(d0.date()), track=HE_TRACK.get(x.track, x.track), side=HE_SIDE.get(x.side, x.side), price=_num(x.price), btc=_num(x.btc, 8),
                         usd=_num(x.usd), maker=bool(getattr(x, 'maker', False)), r7=g7, r30=g30, usd30=u30))
    O = r7.get('orders'); orders = []
    if O is not None:
        for o in O.itertuples(index=False):
            ref = _num(o.ref); lv = _num(o.level)
            orders.append(dict(placed=str(o.placed)[:16], day=str(pd.Timestamp(o.placed).date()), ref=ref, level=lv, dist=_num((lv / ref - 1) * 100) if ref and lv else None, usd=_num(o.usd),
                               outcome=outcome_he.get(int(o.outcome), 'פתוחה'), end=None if pd.isna(o.end) else str(o.end)[:16], qty=_num(o.qty, 8)))
    # positions: a range bid from its buy to its sale, a short from its sale to its buy back; one still open has no close
    positions = []
    for tr, op, cl_ in (('BID', 'BUY', 'SELL'), ('SHORT', 'SELL', 'BUY')):
        a = None
        for y in L[L.track == tr].itertuples(index=False):
            if y.side == op: a = y
            elif a is not None:
                g_ = (y.price / a.price - 1) if tr == 'BID' else (a.price / y.price - 1)
                positions.append(dict(track=HE_TRACK[tr], open=str(a.time)[:16], entry=_num(a.price), close=str(y.time)[:16], exit=_num(y.price),
                                      days=_num((pd.Timestamp(y.time) - pd.Timestamp(a.time)).total_seconds() / 86400, 1), ret=_num(g_ * 100), usd=_num(a.usd))); a = None
        if a is not None: positions.append(dict(track=HE_TRACK[tr], open=str(a.time)[:16], entry=_num(a.price), close=None, exit=None, days=None, ret=None, usd=_num(a.usd)))
    positions.sort(key=lambda z: z['open'])
    quarters = [dict(quarter=q.get('quarter'), setting=q.get('setting'), score=_num(q.get('score'), 3)) for q in (r7.get('choices') or [])]
    years = []; lt = L.copy(); lt['y'] = pd.to_datetime(lt.time, utc=True).dt.year if len(lt) else []
    for y in sorted(set(idx.year)):
        m = idx.year == y; g = val[m]; gh = hold[m]; s_ = val[idx.year < y]; sh_ = hold[idx.year < y]
        v0 = float(s_.iloc[-1]) if len(s_) else float(g.iloc[0]); h0 = float(sh_.iloc[-1]) if len(sh_) else float(gh.iloc[0]); ly = lt[lt.y == y] if len(lt) else lt
        years.append(dict(year=int(y), start=_num(v0), end=_num(g.iloc[-1]), ret=_num((float(g.iloc[-1]) / v0 - 1) * 100), hold=_num((float(gh.iloc[-1]) / h0 - 1) * 100) if h0 == h0 and h0 else None,
                          dd=_num(((g / g.cummax()) - 1).min() * 100), core=int((ly.track == 'CORE').sum()) if len(ly) else 0, bid=int(((ly.track == 'BID') & (ly.side == 'BUY')).sum()) if len(ly) else 0,
                          short=int(((ly.track == 'SHORT') & (ly.side == 'SELL')).sum()) if len(ly) else 0, interest=_num(D['interest'][m].sum(), 4), funding=_num(D['funding'][m].sum(), 4)))
    r = val.pct_change().dropna(); yrs = max((idx[-1] - idx[0]).days / 365.25, 1 / 365.25) if len(idx) > 1 else 1 / 365.25; last_c = float(c.iloc[-1]) if len(c) else float('nan')
    summary = dict(label=label, start=days['date'][0] if days['date'] else str(start), end=days['date'][-1] if days['date'] else str(start), capital=_num(capital),
                   final=_num(val.iloc[-1]) if len(val) else None, hold=_num(hold.iloc[-1]) if len(hold) else None, v3=_num(v3.iloc[-1]) if len(v3) else None,
                   multiple=_num(val.iloc[-1] / capital, 3) if len(val) and capital else None, cagr=_num(((val.iloc[-1] / val.iloc[0]) ** (1 / yrs) - 1) * 100, 2) if len(val) > 1 else None,
                   max_dd=_num(dd.min(), 2), hold_dd=_num(((hold / hold.cummax()) - 1).min() * 100, 2), sharpe=_num(r.mean() / r.std() * math.sqrt(365), 3) if len(r) > 2 and r.std() > 0 else None,
                   btc_equiv=_num(val.iloc[-1] / last_c, 8) if len(val) and last_c == last_c and last_c else None, hold_btc=_num(hold.iloc[-1] / last_c, 8) if len(hold) and last_c == last_c and last_c else None,
                   trades=int(len(L)), core_trades=int((L.track == 'CORE').sum()), bid_orders=int(len(O)) if O is not None else 0,
                   bid_filled=int((O.outcome.astype(int) == 1).sum()) if O is not None and len(O) else 0, shorts=int(((L.track == 'SHORT') & (L.side == 'SELL')).sum()),
                   interest=_num(r7.get('interest'), 4), funding=_num(r7.get('funding_total'), 4), decisions=len(decisions))
    notes = [f'ההרצה היא הקוד הקפוא של V7 על ההיסטוריה מ-{summary["start"]}, עם 1,000$ בהתחלה ועם אותם נתונים שהבוט מחליט איתם היום; אותם קלטים נותנים בדיוק את אותן החלטות עבר.',
             'הביצוע הוא המודל של V7 (עמלה והחלקה קבועות), לא ספר פקודות היסטורי.',
             'הצעת המוח ושלושת המרכיבים שלה מוצגים כפי שההחלטה של אותו יום ראתה אותם: הערך של היום הקודם (יעד שאושר ביום X נסחר מ-X+1).',
             'קנה והחזק: קנייה ביום הראשון בעמלה של 0.25%.']
    out = dict(summary=summary, days=days, decisions=decisions, actions=acts, orders=orders, positions=positions, quarters=quarters, years=years, notes=notes)
    # the four graded sections of the page; a part that fails is said in the notes (the page shows them), the rest of the page stands
    for k_, fn_, he_ in (('grade', lambda: grade(idx, acts, positions, r7, pr, I_['E0']), 'הדירוג בדיעבד'), ('expect', lambda: expect_view(val, hold, D['exposure'].astype(float)), 'הציפיות מול המציאות')):
        try: out[k_] = fn_()
        except Exception as e_: out[k_] = None; notes.append(f'החלק "{he_}" לא חושב: {type(e_).__name__}: {str(e_)[:120]}')
    return out


# ---------------------------------------------------------------- the gate: nothing may look ahead
def _shock(hours):
    """the change put on the last hours: a jump at the very first changed hour and a wild path after it, so that a part reading even one
    hour ahead decides differently just before the change (a smooth ramp starts too gently to be noticed)"""
    return 1.3 * np.exp(np.cumsum(np.random.default_rng(99).normal(0, .03, hours)))


def gate_tracks(C, F, hours=500):
    import multi as M
    if len(C) < hours * 4: return dict(part='tracks', ok=None, why='אין מספיק היסטוריה')
    a = M.run(C, F)['hourly']; C2 = C.copy(); C2.iloc[-hours:] = C2.iloc[-hours:].values * _shock(hours)[:, None]; F2 = F.copy(); F2.iloc[-hours:] = .01
    b = M.run(C2, F2)['hourly']; d = float((a.iloc[:-hours] - b.iloc[:-hours]).abs().max().max())
    return dict(part='tracks', he='מסלולי המטבעות (15 גרסאות)', ok=bool(d == 0.), max_diff=d, changed_hours=hours)


def gate_walk(C, F, hours=500):
    import multi as M
    hours = max(hours, 24 * (int(M.P0['hold_days']) + 90))      # the choice of a variant leaves its last 180 days out, so the change must reach further back than that to be seen at all
    if len(C) < hours * 2: return dict(part='walk', ok=None, why='אין מספיק היסטוריה')
    a = walk(M.run(C, F), 0)['T']; C2 = C.copy(); C2.iloc[-hours:] = C2.iloc[-hours:].values * _shock(hours)[:, None]
    b = walk(M.run(C2, F), 0)['T']; cut = C.index[-hours].normalize() - pd.Timedelta(days=1); d = float((a[a.index < cut] - b[b.index < cut]).abs().max().max()) if len(a) else 0.
    return dict(part='walk', he='ההליכה קדימה של המסלולים והמקצה', ok=bool(d == 0.), max_diff=d, changed_hours=hours)


def gate_arena(h, extra=None, hours=500, n=24):
    import arena as AR
    if len(h) < 24 * 500: return dict(part='arena', ok=None, why='אין מספיק היסטוריה')
    h = h.iloc[-24 * 900:]; M1 = AR.Market(h, extra); h2 = h.copy(); k = _shock(hours)
    for c in ('open', 'high', 'low', 'close'):
        if c in h2: h2.iloc[-hours:, h2.columns.get_loc(c)] = h2[c].values[-hours:] * k
    M2 = AR.Market(h2, extra); rng = np.random.default_rng(7); bad = []; kinds = M1.kinds()
    for i in range(n):
        g = AR.random_genome(rng, kinds[i % len(kinds)], M1); p1 = AR.position(M1, g); p2 = AR.position(M2, g)
        if float(np.abs(p1[:-hours] - p2[:-hours]).max()) > 0: bad.append(AR.describe(g))
    return dict(part='arena', he=f'הזירה ({n} חשבונות מכל הסוגים)', ok=not bad, failed=bad[:5], changed_hours=hours)


# ---------------------------------------------------------------- the coin tracks, walked forward
def walk(R, vault_days, first_days=580):
    """R: multi.run(). Every month the variant of each track is chosen from the days before it (multi.choose keeps its own 180 days out
    as well); the month is then recorded. The last vault_days are left out."""
    import multi as M
    D = R['daily']; P = R['P']; end = len(D) - int(vault_days); T = {tr: pd.Series(dtype=float) for tr in M.VARIANTS}; picks = []
    if end <= first_days + 30: return dict(T=pd.DataFrame(), picks=[], bench=pd.DataFrame())
    months = sorted(set(D.index[first_days:end].to_period('M')))
    for mo in months:
        i0 = max(first_days, int(np.searchsorted(D.index, mo.start_time))); i1 = min(end, int(np.searchsorted(D.index, mo.end_time.normalize() + pd.Timedelta(days=1))))
        if i1 <= i0: continue
        ch = M.choose(D.iloc[:i0], P); picks.append(dict(month=str(mo), **ch))
        for tr in M.VARIANTS: T[tr] = pd.concat([T[tr], D[ch[tr]].iloc[i0:i1]])
    T = pd.DataFrame(T); w, a = M.allocate(T); T['alloc'] = a; T['alloc_risk'] = M.risk_overlay(a)[1]
    return dict(T=T, picks=picks, bench=R['bench'].reindex(T.index), weights=w)


def walk_report(C, F, P, vault_days, opens=0, with_stress=True):
    import multi as M
    R = M.run(C, F, P); W = walk(R, vault_days); T = W['T']
    if not len(T): return dict(ready=False, why='אין מספיק ימים להליכה קדימה')
    need = t_required(M.N_JUDGED + opens); rows = []
    for tr in list(M.VARIANTS) + ['alloc', 'alloc_risk']:
        s = stats(T[tr].values); yrs = {str(y): round(float(np.prod(1 + g.values) - 1) * 100, 1) for y, g in T[tr].groupby(T.index.year)}
        rows.append(dict(track=tr, label=M.LABEL[tr], **s, years=yrs, passed=bool(s['t'] >= need), changes=len({p[tr] for p in W['picks']}) if tr in M.VARIANTS else None))
    for bk in ('hold_btc', 'hold_eq'): rows.append(dict(track=bk, label=M.LABEL[bk], **stats(W['bench'][bk].values), years={str(y): round(float(np.prod(1 + g.values) - 1) * 100, 1) for y, g in W['bench'][bk].groupby(T.index.year)}, passed=None))
    out = dict(ready=True, from_=str(T.index[0])[:10], to=str(T.index[-1])[:10], days=int(len(T)), t_required=need, rows=rows, picks=W['picks'][-6:], months=len(W['picks']))
    if with_stress:
        S = []
        for name, he, fn in (('cost2', 'עלויות כפולות', lambda: M.run(C, F, dict(P or {}, fee_perp=2 * R['P']['fee_perp'], fee_spot=2 * R['P']['fee_spot'], slip=2 * R['P']['slip']))),
                             ('late1', 'כל החלטה באיחור של שעה', lambda: M.run(C, F, dict(P or {}, delay=1))),
                             ('nobig', 'בלי המטבע הגדול (ביטקוין)', lambda: M.run(C.drop(columns=[c for c in ('BTCUSDT',) if c in C and C.shape[1] > 3]), F, P))):
            try:
                t = walk(fn(), vault_days)['T']; S.append(dict(test=name, he=he, alloc=stats(t['alloc'].values), tracks={tr: stats(t[tr].values)['t'] for tr in M.VARIANTS}))
            except Exception as e: S.append(dict(test=name, he=he, error=f'{type(e).__name__}: {e}'))
        base = [r for r in rows if r['track'] == 'alloc'][0]
        for s in S: s['holds'] = bool('alloc' in s and s['alloc']['ret'] > 0 and s['alloc']['t'] >= .5 * base['t']) if base['t'] > 0 else False
        out['stress'] = S
    return out


def parity(live, live_var, R):
    """the live record of the tracks against the replay of the same days with the same variants. Whole days only."""
    D = R['daily']; rows = []; worst = 0.; n = 0
    for tr, L in (live or {}).items():
        days = sorted(L)[1:-1]
        for d in days:
            v = ((live_var or {}).get(d) or {}).get(tr)
            if v is None or v not in D or pd.Timestamp(d) not in D.index: continue
            x = abs(float(L[d]) - float(D.at[pd.Timestamp(d), v])); n += 1; worst = max(worst, x)
            if x > 1e-9: rows.append(dict(track=tr, day=d, live=round(float(L[d]) * 100, 4), replay=round(float(D.at[pd.Timestamp(d), v]) * 100, 4)))
    return dict(days=n, worst=worst, ok=None if n < 3 else bool(worst < 1e-9), differ=rows[:10],
                text='אין עדיין מספיק ימים חיים שלמים להשוואה' if n < 3 else ('הרשומה החיה זהה להרצה' if worst < 1e-9 else f'הרשומה החיה שונה מההרצה ב-{len(rows)} ימים: ההרצה לא אמינה עד שיובן למה'))


# ---------------------------------------------------------------- the arena, one simulated day after another
class Replay:
    def __init__(self, home, log=None, version='?', clock=None):
        self.home = home; self.p = f'{home}/state/replay.json'; self.ahome = f'{home}/state/replay_arena'; os.makedirs(f'{self.ahome}/state', exist_ok=True)
        self.log = log or (lambda *a: None); self.version = version; self.clock = clock or time.time; self.out = None
        try: self.st = json.load(open(self.p, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('arena', []), ('opens', []), ('gates', {}), ('walk', None), ('vault_arena', []), ('parity', None), ('walk_vault', None)): self.st.setdefault(k, v)

    def save(self):
        json.dump(self.st, open(self.p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(self.p + '.tmp', self.p)

    def reset_arena(self):
        import shutil
        shutil.rmtree(self.ahome, ignore_errors=True); os.makedirs(f'{self.ahome}/state', exist_ok=True); self.st['arena'] = []; self.st['vault_arena'] = []; self.save()

    def _day_ends(self, h):
        d = pd.Series(np.arange(len(h)), index=h.index.normalize()); last = d.groupby(level=0).last()
        return last[:-1]                                    # the running day is not closed

    def arena_run(self, h, extra=None, P=None, into_vault=False):
        """continue the replay from where it stopped, for at most budget_s seconds. Returns how far it got."""
        import arena as AR
        P = dict(P0, **(P or {})); ends = self._day_ends(h); tz = h.index.tz; t_end = ends.index[-1]; vault0 = t_end - pd.Timedelta(days=P['vault_days'])
        start = pd.Timestamp(P['start'], tz=tz); key = 'vault_arena' if into_vault else 'arena'; rows = self.st[key]
        done = pd.Timestamp(rows[-1]['day'], tz=tz) if rows else (pd.Timestamp(self.st['arena'][-1]['day'], tz=tz) if into_vault and self.st['arena'] else None)
        todo = ends[(ends.index >= start) & ((ends.index > vault0) if into_vault else (ends.index <= vault0))]
        if done is not None: todo = todo[todo.index > done]
        if into_vault and (not self.st['arena'] or pd.Timestamp(self.st['arena'][-1]['day'], tz=tz) < vault0 - pd.Timedelta(days=2)): return dict(done=False, why='ההרצה עד הכספת עוד לא הסתיימה')
        A = AR.Arena(self.ahome); t0 = time.time(); c = h['close'].values; n = 0
        for day, i in todo.items():
            if time.time() - t0 > P['budget_s']: break
            _rcheck()                                            # V0.11 F3 fix round (FB-13): one day of the arena at a time, never beside the money step
            o = A.step(h.iloc[:int(i) + 1], extra=extra); ch = o.get('champions') or []; m = o.get('meta') or {}; best = (o.get('profit') or [None])[0]
            row = dict(day=str(day.date()), px=float(c[int(i)]), n_champ=len(ch), judge=round(float(np.mean([r['pos_now'] for r in ch])), 3) if ch else 0., meta=float(m.get('pos_now') or 0.) if m.get('champion') else 0.,
                       meta_raw=float(m.get('pos_now') or 0.), best_hold=float(best['pos_now']) if best else 0., tested=int(o.get('tested') or 0), need=float(o.get('t_required') or 0),
                       top_t=float(best['hold']['t']) if best else 0., champs=[r['text'][:60] for r in ch][:3])
            rows.append(row); n += 1
            if n % 50 == 0: self.save()
        self.save(); left = max(0, len(todo) - n)
        return dict(done=left == 0, stepped=n, left=left, secs=round(time.time() - t0, 1), last=rows[-1]['day'] if rows else None)

    @staticmethod
    def arena_report(rows, cost=.003, tested_extra=0):
        """what each way of acting on the arena would have earned: the position decided on a day earns the next day's move."""
        if len(rows) < 30: return dict(ready=False, days=len(rows))
        px = np.array([r['px'] for r in rows]); r = px[1:] / px[:-1] - 1; out = []; days = [x['day'] for x in rows]
        for k, he in (('judge', 'כסף רק לפי השופט (מה שהבוט היה עושה)'), ('meta', 'המנוע שמעל המנועים, רק אחרי השופט'), ('meta_raw', 'המנוע שמעל המנועים, בלי השופט'), ('best_hold', 'ללכת אחרי המוביל של תקופת השיפוט, בלי רף'), ('hold', 'החזקה')):
            p = np.ones(len(rows)) if k == 'hold' else np.array([x[k] for x in rows], float); pnl = p[:-1] * r - cost * np.abs(np.diff(np.r_[0., p]))[:-1]
            s = stats(pnl); yrs = {}
            for y in sorted({d[:4] for d in days[1:]}):
                m = np.array([d[:4] == y for d in days[1:]]); yrs[y] = round(float(np.prod(1 + pnl[m]) - 1) * 100, 1)
            out.append(dict(key=k, label=he, **s, years=yrs, in_market_pct=round(float((np.abs(p) > .05).mean()) * 100, 1)))
        nc = np.array([x['n_champ'] for x in rows]); first = next((x['day'] for x in rows if x['n_champ']), None)
        return dict(ready=True, from_=days[0], to=days[-1], days=len(rows), rows=out, days_with_champion=int((nc > 0).sum()), first_champion=first,
                    tested=rows[-1]['tested'], need=rows[-1]['need'], top_t_now=rows[-1]['top_t'], last_champs=next((x['champs'] for x in rows[::-1] if x['champs']), []))

    # ---- the vault
    def can_open(self):
        return not any(o.get('version') == self.version for o in self.st['opens'])

    def open_vault(self, h=None, extra=None, C=None, F=None, P=None, MP=None):
        """once per version: the replay goes through the vault days, and the result is written down for good."""
        if not self.can_open(): return dict(ok=False, error=f'הכספת כבר נפתחה בגרסה {self.version}. פתיחה נוספת רק בגרסה חדשה של הבוט.')
        P = dict(P0, **(P or {})); res = dict(version=self.version, at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), n=len(self.st['opens']) + 1)
        if h is not None:
            r = self.arena_run(h, extra, dict(P, budget_s=10 ** 9), into_vault=True)
            if r.get('done') is False and r.get('why'): return dict(ok=False, error=r['why'])
            res['arena'] = self.arena_report(self.st['vault_arena'])
        if C is not None and len(C):
            import multi as M
            R = M.run(C, F, MP); full = walk(R, 0)['T']; v = full.iloc[-P['vault_days']:] if len(full) > P['vault_days'] else full.iloc[0:0]; need = t_required(M.N_JUDGED + len(self.st['opens']) + 1)
            res['tracks'] = dict(t_required=need, days=int(len(v)), rows=[dict(track=tr, label=M.LABEL[tr], **stats(v[tr].values), passed=bool(stats(v[tr].values)['t'] >= need)) for tr in v.columns])
        self.st['opens'].append(res); self.save()
        tr_ = getattr(self, 'trials', None)          # V0.06: every opening of the vault is a trial in the one register (trials.py)
        if tr_ is not None:
            try: tr_.add('vault_open', 'vault_2025', f'vault opened by the replay, version {self.version}', 'replay', status='ran', key=f'replay|{self.version}|{len(self.st["opens"])}')
            except Exception: pass
        return dict(ok=True, result=res)

    # ---- one run of everything that is cheap; the arena replay continues with its budget
    def step(self, h=None, extra=None, C=None, F=None, P=None, MP=None, live=None, live_var=None):
        P = dict(P0, **(P or {})); day = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); G = self.st['gates']
        if G.get('day') != day:
            G = dict(day=day, parts=[])
            for fn, args in ((gate_arena, (h, extra, P['gate_hours'])), (gate_tracks, (C, F, P['gate_hours'])), (gate_walk, (C, F, P['gate_hours']))):
                try:
                    if args[0] is None or not len(args[0]): continue
                    G['parts'].append(fn(*args))
                except Exception as e: G['parts'].append(dict(part=fn.__name__, ok=False, error=f'{type(e).__name__}: {str(e)[:160]}'))
            self.st['gates'] = G
            if C is not None and len(C):
                try: self.st['walk'] = walk_report(C, F, MP, P['vault_days'], opens=len(self.st['opens'])); self.st['walk']['day'] = day
                except Exception as e: self.st['walk'] = dict(ready=False, why=f'{type(e).__name__}: {str(e)[:160]}')
                try:
                    import multi as M
                    self.st['parity'] = parity(live, live_var, M.run(C, F, MP))
                except Exception as e: self.st['parity'] = dict(ok=None, text=f'{type(e).__name__}: {str(e)[:160]}')
            self.save()
        ok = {g['part']: g.get('ok') for g in G.get('parts', [])}; prog = None
        if h is not None and len(h) and ok.get('arena') is not False: prog = self.arena_run(h, extra, P)
        return self.view(prog, P)

    def view(self, prog=None, P=None):
        P = dict(P0, **(P or {})); G = self.st['gates']; bad = [g.get('he') or g['part'] for g in G.get('parts', []) if g.get('ok') is False]
        self.out = dict(ok=True, version=self.version, vault_days=P['vault_days'], start=P['start'], gates=G, gates_failed=bad, arena=self.arena_report(self.st['arena']), arena_progress=prog or self.out and self.out.get('arena_progress'),
                        walk=self.st['walk'], parity=self.st['parity'], opens=self.st['opens'], can_open=self.can_open(),
                        notes=['ההרצה משתמשת באותו קוד של הזירה ושל המסלולים שרץ חי, עם מצב משלה; היא לא נוגעת בזירה החיה.',
                               'הביצוע בהרצה הוא מודל (עלות קבועה לכל שינוי): אין ספר פקודות היסטורי.',
                               'ההרצה בודקת את מנגנון הלמידה כפי שהוא היום. אם משנים את המנגנון אחרי שרואים את התוצאה, התוצאה כבר לא נקייה; בשביל זה הכספת.'])
        return self.out


def _rcheck():
    """V0.11 F3 fix round (FB-13): between two units of this research work, wait while the engine's money step runs, and while the executors
    apply its plans (health.research_checkpoint: only in a research job's thread; elsewhere, and outside the engine, it returns at once)."""
    try:
        import health as _H
        _H.research_checkpoint()
    except Exception: pass
