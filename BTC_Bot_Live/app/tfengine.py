"""9.3: the all-timeframes engine. Nine time frames (1 minute to 1 year) plus seconds from the recordings, each in two ways:
  bound = the last COMPLETED candle of that time frame (calendar candles: UTC hours and days, weeks from Monday, calendar months and years),
  free  = a window of the same length that ends now and starts at any minute (no candle boundary).
For each one: the high, the low and the price's place between them, the return, the momentum state (band = 1 x the median move of that time
frame before 2018, as in R39), and where a breakout or a buy-low/sell-high order would rest. Beside it, what the research found for that time
frame and mode at the real costs (R38, R39): on paper all of 1 minute to 4 hours lost most or all of the money.

Also here: the live zigzag at nine thresholds (0.3% to 30%) with the current leg and how big it already is against the legs of the last year,
the journal of small gaps (every completed leg of 0.3%, 0.5% and 1%, with its hour, weekday and what came after), and the paper lead of
R39's best case (momentum on the week candle) with its pre-registered forward test against V7 (PREREG_b part l, F1).
Nothing here places an order."""
import glob, json, math, os, time
import numpy as np, pandas as pd

TF = [('1m', 1), ('5m', 5), ('15m', 15), ('1h', 60), ('4h', 240), ('1d', 1440), ('1w', 10080), ('1mo', 43200), ('1y', 525600)]
NAME = {'1m': 'דקה', '5m': '5 דקות', '15m': '15 דקות', '1h': 'שעה', '4h': '4 שעות', '1d': 'יום', '1w': 'שבוע', '1mo': 'חודש', '1y': 'שנה'}
MED = {'1m': .00047, '5m': .00121, '15m': .00202, '1h': .004, '4h': .00815, '1d': .01564, '1w': .05918, '1mo': .15017, '1y': 1.39159}     # research_9.3/r9o.json
ZZ = (.003, .005, .01, .02, .03, .05, .10, .20, .30)
SMALL = (.003, .005, .01)
LEAD = dict(key='mom_w', label='מומנטום על נר שבוע (נייר)', band=.05918, fee=.0025, slip=.0005, days=90, written='2026-11-15', prereg='research_9.3/PREREG_b.md part l (F1)')
SECONDS = (1, 10, 30, 60, 300)
COST_RT = .006                                                      # a buy and a sell at 0.25% each plus 0.05% slippage each


def _cid(ix, name, N):
    em = (ix.as_unit('s').asi8 // 60).astype(np.int64)
    if name == '1w': return (em // 1440 + 3) // 7
    if name == '1mo': return ix.year.values.astype(np.int64) * 12 + ix.month.values
    if name == '1y': return ix.year.values.astype(np.int64)
    return em // N


def _state(r, band):
    """Momentum state from a series of returns: in (1) above +band, out (0) below -band, else unchanged. Starts out."""
    s = np.where(r > band, 1., np.where(r < -band, 0., np.nan)); s = pd.Series(s).ffill().fillna(0.).values
    return s


def levels(m, research=None):
    """m: minute bars (UTC index, open/high/low/close). Uses the last 800 days. Returns one row per time frame and mode."""
    if m is None or len(m) < 1500: return []
    x = m.iloc[-800 * 1440:]; ix = x.index if x.index.tz is not None else x.index.tz_localize('UTC'); H = x.high.values; L = x.low.values; C = x.close.values; O = x.open.values; px = float(C[-1]); out = []
    for name, N in TF:
        band = MED[name]; cid = _cid(ix, name, N); st = np.r_[0, np.flatnonzero(cid[1:] != cid[:-1]) + 1]; en = np.r_[st[1:] - 1, len(x) - 1]
        Hc = np.maximum.reduceat(H, st); Lc = np.minimum.reduceat(L, st); Oc = O[st]; Cc = C[en]
        if len(st) >= 2:
            rb = Cc[:-1] / Oc[:-1] - 1; sb = _state(rb, band)
            j = len(st) - 2; b = dict(name=name, he=NAME[name], mode='bound', high=round(float(Hc[j]), 2), low=round(float(Lc[j]), 2), ret_pct=round(float(rb[-1]) * 100, 2), state=int(sb[-1]),
                                      start=str(ix[st[j]])[:16], cur_high=round(float(Hc[-1]), 2), cur_low=round(float(Lc[-1]), 2))
            out.append(b)
        if len(x) > N + 2:
            hh = float(H[-N:].max()); ll = float(L[-N:].min()); k = min(len(x) - N - 1, 200000); r = C[-k:] / C[-k - N:-N] - 1; sf = _state(r, band)
            out.append(dict(name=name, he=NAME[name], mode='free', high=round(hh, 2), low=round(ll, 2), ret_pct=round(float(r[-1]) * 100, 2), state=int(sf[-1]), start=str(ix[-N])[:16]))
    for r in out:
        rg = r['high'] - r['low']; r['pos_pct'] = None if rg <= 0 else round((px - r['low']) / rg * 100, 1); r['range_pct'] = round((r['high'] / r['low'] - 1) * 100, 2) if r['low'] > 0 else None
        r['to_high_pct'] = round((r['high'] / px - 1) * 100, 2); r['to_low_pct'] = round((r['low'] / px - 1) * 100, 2); r['band_pct'] = round(MED[r['name']] * 100, 3)
        r['covers_cost'] = bool(r['range_pct'] is not None and r['range_pct'] / 100 > COST_RT)
        if research: r['research'] = (research.get(r['mode']) or {}).get(r['name'])
    return out


def research_board(home):
    """What R38 (fixed band 0.6%) and R39 (band by time frame) found at the real costs, per time frame and mode: final value 2018-2021 / from 2022."""
    out = dict(bound={}, free={}, bench=None, note=None)
    try:
        R = json.load(open(os.path.join(home, 'research_9.3', 'r9p.json'), encoding='utf-8')); out['bench'] = R['bench']
        for k, c in R['cases'].items():
            meth, md, tf = k.split('|')
            if tf == 'all': continue
            out[md].setdefault(tf, {})[meth] = dict(a=c['2018-2021']['final'], b=c['2022+']['final'], level1=c.get('level1'), trades=c['2022+']['trades_per_year'])
        R9 = json.load(open(os.path.join(home, 'research_9.3', 'r9o.json'), encoding='utf-8'))
        for k, c in R9['cases'].items():
            meth, md, tf, kk = k.split('|')
            if meth != 'mom' or kk != 'k1': continue
            out[md].setdefault(tf, {})['mom_scaled'] = dict(a=c['2018-2021']['final'], b=c['2022+']['final'], level1=c.get('level1'), trades=c['2022+']['trades_per_year'])
        for md in ('bound', 'free'):
            for tf, d in out[md].items():
                best = max(d.values(), key=lambda v: min(v['a'], v['b'])); d['survives'] = bool(min(best['a'], best['b']) > 1000)
        out['note'] = 'שווי בסוף מ-1,000$: 2018-2021 / מ-2022, עם עמלה 0.25% ו-0.05% החלקה. אף מקרה לא עבר את שומר המזל, ואף אחד לא הגיע ל-V7.'
    except Exception as e:
        out['note'] = f'קובצי המחקר חסרים: {type(e).__name__}'
    return out


def seconds(rec_dir, hours=2):
    """From the latest second-by-second trade bars: for windows of 1, 10, 30, 60 and 300 seconds, the last window's high, low and range, the
    median range over the last `hours`, and how often a window's range would cover a buy and a sell (0.6%)."""
    fs = sorted(glob.glob(os.path.join(rec_dir or '', 'bitstamp', '*_trades1s.csv.gz')))
    if not fs: return dict(ok=False, why='אין עדיין הקלטות של שניות. ההקלטה פועלת כשהבוט רץ.')
    try: s = pd.read_csv(fs[-1], usecols=['t', 'h', 'l', 'c'])
    except Exception as e: return dict(ok=False, why=f'הקובץ לא נקרא: {type(e).__name__}')
    s = s.dropna().sort_values('t')
    if not len(s): return dict(ok=False, why='הקובץ ריק')
    s = s[s.t >= s.t.iloc[-1] - hours * 3600]; px = float(s.c.iloc[-1]); rows = []
    for w in SECONDS:
        k = (s.t // w).values; g = pd.DataFrame(dict(k=k, h=s.h.values, l=s.l.values)).groupby('k').agg(h=('h', 'max'), l=('l', 'min')); rg = (g.h / g.l - 1).values
        rows.append(dict(sec=w, high=round(float(g.h.iloc[-1]), 2), low=round(float(g.l.iloc[-1]), 2), range_pct=round(float(rg[-1]) * 100, 3), median_range_pct=round(float(np.median(rg)) * 100, 3),
                         cover_cost_pct=round(float((rg > COST_RT).mean()) * 100, 2), n=int(len(rg))))
    return dict(ok=True, file=os.path.basename(fs[-1]), until=int(s.t.iloc[-1]), price=px, rows=rows,
                note='טווח של חלון = הגבוה חלקי הנמוך בתוכו. "מכסה עלות" = טווח מעל 0.6%, קנייה ומכירה ב-0.25% ועוד 0.05% החלקה לכל אחת.')


def _zig(H, L, thr):
    """Zigzag on highs and lows: a turn is confirmed when the price comes back thr from the extreme. Returns the turning points (index, price,
    1 = a high, -1 = a low) and the leg in progress (direction, start index, extreme index)."""
    n = len(H); piv = []; d = 0; lo_i = 0; lo = L[0]; hi_i = 0; hi = H[0]
    for i in range(1, n):
        if d == 0:                                     # the first leg: checked against the extremes of the bars before, like the others
            if H[i] >= lo * (1 + thr): piv.append((lo_i, lo, -1)); d = 1; hi, hi_i = H[i], i
            elif L[i] <= hi * (1 - thr): piv.append((hi_i, hi, 1)); d = -1; lo, lo_i = L[i], i
            else:
                if H[i] > hi: hi, hi_i = H[i], i
                if L[i] < lo: lo, lo_i = L[i], i
            continue
        if d == 1:                                     # a turn is checked against the extreme of the bars before, so one bar never both extends and turns
            if L[i] <= hi * (1 - thr): piv.append((hi_i, hi, 1)); d = -1; lo, lo_i = L[i], i
            elif H[i] > hi: hi, hi_i = H[i], i
        else:
            if H[i] >= lo * (1 + thr): piv.append((lo_i, lo, -1)); d = 1; hi, hi_i = H[i], i
            elif L[i] < lo: lo, lo_i = L[i], i
    cur = None
    if piv:
        si, sp, sk = piv[-1]; cur = dict(dir=d, start_i=si, start=sp, ext_i=hi_i if d == 1 else lo_i, ext=hi if d == 1 else lo)
    return piv, cur


def zigzag(m, days=365, thresholds=ZZ):
    """The live zigzag at each threshold on the last `days` of minutes (5-minute highs and lows, for speed): legs per year, the median leg,
    and the leg in progress with its size so far against the completed legs."""
    if m is None or len(m) < 3000: return []
    x = m.iloc[-days * 1440:]; b = x.resample('5min', label='right', closed='right').agg(dict(high='max', low='min', close='last')).dropna(); H = b.high.values; L = b.low.values; ix = b.index; px = float(x.close.iloc[-1]); out = []
    yrs = max((ix[-1] - ix[0]).total_seconds() / 86400 / 365.25, 1e-6)
    for thr in thresholds:
        piv, cur = _zig(H, L, thr)
        if len(piv) < 3: out.append(dict(thr_pct=thr * 100, legs=0)); continue
        sz = np.array([abs(piv[k][1] / piv[k - 1][1] - 1) for k in range(1, len(piv))]); du = np.array([(ix[piv[k][0]] - ix[piv[k - 1][0]]).total_seconds() / 3600 for k in range(1, len(piv))])
        row = dict(thr_pct=thr * 100, legs=int(len(sz)), legs_per_year=round(len(sz) / yrs, 1), median_leg_pct=round(float(np.median(sz)) * 100, 2), median_hours=round(float(np.median(du)), 1),
                   beyond_2x_pct=round(float((sz >= 2 * thr).mean()) * 100, 1))
        if cur:
            so_far = abs((cur['ext'] / cur['start']) - 1); back = abs(px / cur['ext'] - 1)
            row.update(cur_dir='עולה' if cur['dir'] == 1 else 'יורדת', cur_from=str(ix[cur['start_i']])[:16], cur_start=round(float(cur['start']), 2), cur_ext=round(float(cur['ext']), 2),
                       cur_size_pct=round(so_far * 100, 2), cur_back_pct=round(back * 100, 2), cur_hours=round((ix[-1] - ix[cur['start_i']]).total_seconds() / 3600, 1),
                       cur_pctile=round(float((sz < so_far).mean()) * 100, 1))
        out.append(row)
    return out


def gap_journal(home, m, days=3):
    """Appends every completed small leg (0.3%, 0.5%, 1%) of the last `days` that is not in the journal yet, with what came after it;
    returns counts by hour of day and weekday from the whole journal."""
    p = os.path.join(home, 'state', 'gaps.csv'); old = None
    try: old = pd.read_csv(p)
    except Exception: pass
    if m is None or len(m) < 3000: return dict(rows=0)
    x = m.iloc[-(days + 2) * 1440:]; H = x.high.values; L = x.low.values; ix = x.index; new = []
    for thr in SMALL:
        piv, _ = _zig(H, L, thr)
        for k in range(1, len(piv) - 1):
            a, b, c = piv[k - 1], piv[k], piv[k + 1]
            new.append(dict(thr_pct=thr * 100, start=str(ix[a[0]])[:16], end=str(ix[b[0]])[:16], dir='up' if b[2] == 1 else 'down', size_pct=round(abs(b[1] / a[1] - 1) * 100, 3),
                            minutes=int((ix[b[0]] - ix[a[0]]).total_seconds() // 60), hour=int(ix[b[0]].hour), wd=int(ix[b[0]].dayofweek), next_pct=round(abs(c[1] / b[1] - 1) * 100, 3)))
    d = pd.DataFrame(new)
    if old is not None and len(old) and len(d): d = d[~(d.thr_pct.astype(str) + d.start).isin(set(old.thr_pct.astype(str) + old.start))]
    if len(d):
        os.makedirs(os.path.dirname(p), exist_ok=True); d.to_csv(p, mode='a', header=not os.path.exists(p), index=False)
    allj = pd.concat([old, d]) if old is not None else d
    if allj is None or not len(allj): return dict(rows=0)
    allj = allj.tail(200000); out = dict(rows=int(len(allj)), added=int(len(d)), since=str(allj.start.min())[:10], by=[])
    for thr, g in allj.groupby('thr_pct'):
        cov = g.next_pct >= COST_RT * 100
        out['by'].append(dict(thr_pct=float(thr), n=int(len(g)), median_size_pct=round(float(g.size_pct.median()), 3), median_minutes=float(g.minutes.median()),
                              next_covers_cost_pct=round(float(cov.mean()) * 100, 1), by_hour={int(h): int(n) for h, n in g.groupby('hour').size().items()},
                              by_wd={int(w): int(n) for w, n in g.groupby('wd').size().items()}))
    return out


# ---------- the paper lead: momentum on the week candle (R39), forward against V7
def lead_curve(d, band=LEAD['band'], fee=LEAD['fee'], slip=LEAD['slip'], start=None):
    """d: daily bars by day start (UTC), columns open/close (or o/c). The week candle runs Monday to Sunday. On each Monday's open the last
    week's return decides: in above +band, out below -band, else unchanged; trades pay fee + slip. Value from 1000 at `start`, out of the
    market on the first day (as in R39). Returns the daily values and the trades."""
    o = (d['open'] if 'open' in d else d['o']).astype(float); c = (d['close'] if 'close' in d else d['c']).astype(float); ix = pd.DatetimeIndex(d.index)
    ix = ix.tz_localize(None) if ix.tz is not None else ix; o.index = ix; c.index = ix
    if start is not None: s0 = pd.Timestamp(start); s0 = s0.tz_localize(None) if s0.tzinfo else s0
    else: s0 = ix[0]
    cash, q, w, vals, days, trades = 1000., 0., 0, [], [], []
    for k, day in enumerate(ix):
        if day < s0: continue
        if day.dayofweek == 0:
            mon_prev = day - pd.Timedelta(days=7); sun = day - pd.Timedelta(days=1)
            if mon_prev in o.index and sun in c.index:
                r = float(c[sun] / o[mon_prev] - 1); want = 1 if r > band else (0 if r < -band else w)
                if want != w:
                    p = float(o[day]); E = cash + q * p
                    if want == 1: pf = p * (1 + slip); q = E / (pf * (1 + fee)); cash = 0.
                    else: pf = p * (1 - slip); cash = q * pf * (1 - fee); q = 0.
                    w = want; trades.append(dict(day=str(day.date()), side='קנייה' if want else 'מכירה', price=round(pf, 2), week_ret_pct=round(r * 100, 2)))
        vals.append(cash + q * float(c[day])); days.append(day)
    return pd.Series(vals, index=pd.DatetimeIndex(days)), trades, w


def lead_view(d, start, v7=None, today=None):
    """The forward test F1: from `start`, the lead and V7 (daily values of the V7 paper account) rebased to 1000; the verdict after 90 days."""
    if d is None or not len(d) or not start: return dict(ok=False, why='אין עדיין נתונים')
    v, tr, w = lead_curve(d, start=start)
    full, full_trades, wnow = lead_curve(d, start=pd.DatetimeIndex(d.index)[0])          # the state the rule is in today, from all history
    out = dict(ok=True, **{k: LEAD[k] for k in ('key', 'label', 'band', 'days', 'written', 'prereg')}, start=str(start)[:10], in_market=bool(wnow), days_run=int(len(v)),
               value=round(float(v.iloc[-1]), 2) if len(v) else None, trades=tr[-20:], dd_pct=round(float((v / v.cummax() - 1).min() * 100), 2) if len(v) else None)
    try:                                                                                  # how fragile the rule is: the same rule with the band 0.5 points lower or higher, from 2022
        s22 = pd.Timestamp('2022-01-01'); sens = {}
        for db in (-.005, 0., .005):
            vv, tt, _ = lead_curve(d, band=LEAD['band'] + db, start=s22); sens[f'{(LEAD["band"] + db) * 100:.2f}%'] = round(float(vv.iloc[-1]), 1) if len(vv) else None
        near = sum(1 for t in full_trades if abs(abs(t['week_ret_pct']) - LEAD['band'] * 100) < .5)
        out['fragility'] = dict(from_2022=sens, near_band_trades=near, note='שינוי של חצי נקודה בסף משנה את התוצאה מ-2022 כך. החלטה שבועית אחת קרובה לסף יכולה להזיז את התוצאה בעשרות אחוזים.')
    except Exception: pass
    if v7 is not None and len(v7):
        s = v7.copy(); s.index = pd.DatetimeIndex(s.index); s.index = s.index.tz_localize(None) if s.index.tz is not None else s.index; s = s[s.index >= pd.Timestamp(str(start)[:10])]
        if len(s) >= 2:
            s = 1000 * s / s.iloc[0]; out['v7_value'] = round(float(s.iloc[-1]), 2); out['v7_dd_pct'] = round(float((s / s.cummax() - 1).min() * 100), 2)
    n = out['days_run']
    if n < LEAD['days'] or out.get('v7_value') is None: out['verdict'] = f'אוסף: {n} מתוך {LEAD["days"]} ימים'
    else:
        ok = out['value'] >= out['v7_value'] and out['dd_pct'] >= out['v7_dd_pct'] - 2
        out['verdict'] = 'עבר קדימה: מועמד למבחן חלוקה שייכתב מראש' if ok else 'לא עבר קדימה: נשאר על נייר'
    return out


def view(m, home, rec_dir=None, lead=None):
    t0 = time.time(); rb = research_board(home)
    v = dict(made=time.strftime('%Y-%m-%d %H:%M'), price=float(m.close.iloc[-1]) if m is not None and len(m) else None, levels=levels(m, rb), research=rb,
             seconds=seconds(rec_dir), zigzag=zigzag(m), lead=lead, cost_rt_pct=COST_RT * 100, names=NAME)
    v['sec'] = round(time.time() - t0, 2); return v
