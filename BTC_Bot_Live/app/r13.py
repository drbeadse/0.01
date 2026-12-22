#!/usr/bin/env python3
"""7.7: research round 13, written down before any of it was run, and run on the user's computer once a day, as soon as its data exist
(the data cannot be fetched from where the bot was built: Fear & Greed, Binance minutes and the recordings, CEX.IO's own quotes).

A. Fear & Greed (alternative.me, daily from 2018-02).
   A1 Event study: the next 7- and 30-day bitcoin return after a day with the index at 20 or below (extreme fear) and at 80 or above
      (extreme greed), minus the same for all days. 90% interval by block bootstrap (blocks of 30 days, 2,000 draws).
      Passes if the interval excludes zero in both 2018-2021 and 2022 on, with the same sign.
   A2 Three rules built on it run in the live lab (V7 ±25% in fear/greed, buy in fear and sell at 60, V7 with a 50% floor in fear).
B. Who moves first: Binance spot (BTCUSDT) or Bitstamp (BTCUSD).
   B1 1-minute returns over the last 13 months (Binance candles from data.binance.vision): correlation at lags -5..+5 minutes,
      and how much of Bitstamp's next minute is explained by Binance's last one (R^2).
   B2 The same on the recordings at 1-second steps (lags -10..+10 s), once there are at least 7 days of both.
   B3 Can it be traded: Bitstamp's move over the next 1 and 5 minutes after Binance moved more than k (10, 20, 40) basis points in a
      minute, in that direction. Passes if the mean follow-through is above the round-trip cost (0.60%) with t >= 2.4.
C. CEX.IO against Bitstamp (CEX.IO's own 1-minute best bid/ask, collected): premium = CEX.IO mid / Bitstamp close - 1.
   C1 Its median, 5% and 95%, the share of minutes beyond +-0.30%, and how fast a gap closes (half-life from an AR(1)).
   C2 When CEX.IO is cheaper than Bitstamp by more than x (10, 20, 30) basis points, how the gap moves over the next 5 and 30 minutes.
      Passes (as an execution rule for the lab) if buying at such moments instead of at once saves money with t >= 2.4.
Nothing here trades. Results: state/r13.json and the lab page."""
import glob, gzip, io, json, math, os, time
import numpy as np, pandas as pd

PREREG = __doc__


def _boot_diff(x_sel, x_all, n=2000, block=30, seed=3):
    """90% interval of mean(x_sel) - mean(x_all) by drawing blocks of days (x_sel: values on the signal days, as a series by day)."""
    rng = np.random.default_rng(seed); idx = x_all.index; T = len(idx); sel = x_all.index.isin(x_sel.index); v = x_all.values; out = []
    if sel.sum() < 5: return None
    for k_ in range(n):
        if k_ % 100 == 0: _checkpoint()                          # V0.11 F3 fix round (FB-13): round 13 paused inside a part too (every 100 draws)
        ii = [];
        while len(ii) < T:
            s = rng.integers(0, T); ii += list(range(s, min(T, s + block)))
        ii = np.array(ii[:T]); s_ = sel[ii]
        if s_.sum() == 0: continue
        out.append(v[ii][s_].mean() - v[ii].mean())
    return [round(float(np.quantile(out, .05)) * 100, 2), round(float(np.quantile(out, .95)) * 100, 2)] if out else None


def part_a(home, close):
    try:
        d = pd.read_csv(f'{home}/data/collect/fear_greed.csv'); fg = pd.Series(d.value.values.astype(float), index=pd.DatetimeIndex(pd.to_datetime(d.t, unit='s', utc=True)).normalize())
    except Exception: return dict(status='אין נתונים', why='data/collect/fear_greed.csv עוד לא נאסף')
    fg = fg[~fg.index.duplicated(keep='last')].sort_index(); cl = close.copy(); cl.index = pd.DatetimeIndex(cl.index).normalize(); cl = cl[~cl.index.duplicated(keep='last')]
    out = dict(status='בוצע', since=str(fg.index[0].date()), days=int(len(fg)), periods={})
    for nm, a, b in (('2018_21', '2018-02-01', '2022-01-01'), ('2022_', '2022-01-01', '2100-01-01')):
        P = {}
        for h in (7, 30):
            fr = (cl.shift(-h) / cl - 1).dropna(); fr = fr[(fr.index >= pd.Timestamp(a, tz='UTC')) & (fr.index < pd.Timestamp(b, tz='UTC'))]
            f_ = fg.reindex(fr.index)
            for lab, m in (('fear20', f_ <= 20), ('greed80', f_ >= 80)):
                sel = fr[m.fillna(False).values]
                P[f'{lab}_{h}d'] = dict(days=int(len(sel)), mean_pct=None if not len(sel) else round(float(sel.mean()) * 100, 2), all_pct=round(float(fr.mean()) * 100, 2),
                                         diff_pct=None if not len(sel) else round(float(sel.mean() - fr.mean()) * 100, 2), ci90=_boot_diff(sel, fr))
        out['periods'][nm] = P
    res = {}
    for k in ('fear20_7d', 'fear20_30d', 'greed80_7d', 'greed80_30d'):
        c1 = out['periods'].get('2018_21', {}).get(k, {}).get('ci90'); c2 = out['periods'].get('2022_', {}).get(k, {}).get('ci90')
        res[k] = bool(c1 and c2 and ((c1[0] > 0 and c2[0] > 0) or (c1[1] < 0 and c2[1] < 0)))
    out['passes'] = res; return out


def _xcorr(a, b, lags):
    """corr(a[t], b[t-L]) for each lag L (positive L: b moves first)."""
    out = {}
    for L in lags:
        if L > 0: x, y = a[L:], b[:-L]
        elif L < 0: x, y = a[:L], b[-L:]
        else: x, y = a, b
        m = np.isfinite(x) & np.isfinite(y)
        out[str(L)] = round(float(np.corrcoef(x[m], y[m])[0, 1]), 4) if m.sum() > 100 else None
    return out


def part_b(home, m1):
    o = dict(B1=None, B2=None, B3=None)
    try: k = pd.read_csv(f'{home}/data/collect/vision_klines_1m.csv.gz')
    except Exception: k = None
    if k is None or not len(k): o['B1'] = dict(status='אין נתונים', why='נרות הדקה של Binance עוד לא נאספו (data/collect/vision_klines_1m.csv.gz)')
    else:
        bn = pd.Series(k.c.values, index=pd.to_datetime(k.t, unit='s', utc=True)); bn = bn[~bn.index.duplicated(keep='last')].sort_index()
        bs = m1.close[(m1.index >= bn.index[0]) & (m1.index <= bn.index[-1])]; j = bs.index.intersection(bn.index)
        if len(j) < 10000: o['B1'] = dict(status='אין מספיק חפיפה', minutes=int(len(j)))
        else:
            rb = np.log(bn[j]).diff().values; rs = np.log(bs[j]).diff().values
            xc = _xcorr(rs, rb, range(-5, 6)); m = np.isfinite(rb[:-1]) & np.isfinite(rs[1:])
            beta = np.polyfit(rb[:-1][m], rs[1:][m], 1); r2 = float(np.corrcoef(rb[:-1][m], rs[1:][m])[0, 1] ** 2)
            lead = max((L for L in xc if L != '0' and xc[L] is not None), key=lambda L: abs(xc[L]))
            o['B1'] = dict(status='בוצע', minutes=int(len(j)), from_=str(j[0])[:16], to=str(j[-1])[:16], xcorr=xc, lead_lag=int(lead), r2_next_minute_pct=round(r2 * 100, 3), beta=round(float(beta[0]), 4),
                           meaning='לג חיובי: Binance זז קודם ו-Bitstamp אחריו')
            B3 = {}
            for kbp in (10, 20, 40):
                for N in (1, 5):
                    _checkpoint()                                # V0.11 F3 fix round (FB-13)
                    sig = np.where(np.abs(rb) > kbp / 1e4)[0]; sig = sig[(sig + N < len(rs))]
                    if not len(sig): continue
                    f = np.array([np.nansum(rs[i + 1:i + 1 + N]) for i in sig]) * np.sign(rb[sig])
                    t = float(f.mean() / f.std() * math.sqrt(len(f))) if f.std() > 0 else None
                    B3[f'{kbp}bp_{N}m'] = dict(n=int(len(f)), follow_pct=round(float(f.mean()) * 100, 4), t=None if t is None else round(t, 2), passes=bool(f.mean() > .006 and (t or 0) >= 2.4))
            o['B3'] = dict(status='בוצע', cost_round_trip_pct=.6, rows=B3)
    # B2: seconds from the recordings
    try:
        days = sorted({os.path.basename(f)[:10] for f in glob.glob(f'{home}/data/record/binance/*_trades1s.csv.gz')} & {os.path.basename(f)[:10] for f in glob.glob(f'{home}/data/record/bitstamp/*_trades1s.csv.gz')})
        if len(days) < 7: o['B2'] = dict(status='מחכה להקלטה', days=len(days), need=7)
        else:
            def sec(ex):
                _checkpoint()                                    # V0.11 F3 fix round (FB-13): one exchange's recordings at a time
                fr = [pd.read_csv(f'{home}/data/record/{ex}/{d}_trades1s.csv.gz', usecols=['t', 'c']) for d in days[-14:]]
                s = pd.concat(fr).drop_duplicates('t').set_index('t').c.sort_index(); return s
            a = sec('binance'); b = sec('bitstamp'); full = np.arange(max(a.index[0], b.index[0]), min(a.index[-1], b.index[-1]) + 1)
            a = a.reindex(full).ffill(); b = b.reindex(full).ffill(); ra = np.log(a).diff().values; rb_ = np.log(b).diff().values
            xc = _xcorr(rb_, ra, range(-10, 11)); lead = max((L for L in xc if L != '0' and xc[L] is not None), key=lambda L: abs(xc[L]))
            o['B2'] = dict(status='בוצע', days=len(days[-14:]), seconds=int(len(full)), xcorr=xc, lead_lag_s=int(lead), meaning='לג חיובי: Binance זז קודם')
    except Exception as e: o['B2'] = dict(status='נכשל', error=f'{type(e).__name__}: {e}'[:200])
    return o


def part_c(home, m1):
    try: q = pd.read_csv(f'{home}/data/collect/cex_quotes_1m.csv.gz')
    except Exception: return dict(status='אין נתונים', why='נרות הציטוט של CEX.IO עוד לא נאספו')
    if len(q) < 1000: return dict(status='אין מספיק נתונים', minutes=int(len(q)))
    mid = pd.Series(((q.bid_c + q.ask_c) / 2).values, index=pd.to_datetime(q.t, unit='s', utc=True)); mid = mid[~mid.index.duplicated()].sort_index()
    bs = m1.close.reindex(mid.index); pr = (mid / bs - 1).dropna()
    if len(pr) < 1000: return dict(status='אין מספיק חפיפה', minutes=int(len(pr)))
    x = pr.values; phi = float(np.corrcoef(x[1:], x[:-1])[0, 1]); hl = math.log(.5) / math.log(phi) if 0 < phi < 1 else None
    o = dict(status='בוצע', minutes=int(len(pr)), from_=str(pr.index[0])[:16], to=str(pr.index[-1])[:16], median_bp=round(float(np.median(x)) * 1e4, 2), p5_bp=round(float(np.quantile(x, .05)) * 1e4, 2),
             p95_bp=round(float(np.quantile(x, .95)) * 1e4, 2), beyond_30bp_pct=round(float((np.abs(x) > .003).mean()) * 100, 2), ar1=round(phi, 4), half_life_min=None if hl is None else round(hl, 1),
             spread_bp_median=round(float(((q.ask_c - q.bid_c) / ((q.ask_c + q.bid_c) / 2)).median()) * 1e4, 2))
    C2 = {}
    for xb in (10, 20, 30):
        for N in (5, 30):
            _checkpoint()                                        # V0.11 F3 fix round (FB-13)
            i = np.where(x[:-N] < -xb / 1e4)[0]
            if not len(i): continue
            s = x[i + N] - x[i]                                      # how much more expensive CEX.IO became relative to Bitstamp
            t = float(s.mean() / s.std() * math.sqrt(len(s))) if s.std() > 0 else None
            C2[f'{xb}bp_{N}m'] = dict(n=int(len(i)), saving_bp=round(float(s.mean()) * 1e4, 2), t=None if t is None else round(t, 2), passes=bool(s.mean() > 0 and (t or 0) >= 2.4))
    o['C2'] = C2; return o


def run(home, m1, log=None):
    t0 = time.time(); close = m1.close.resample('1D').last().dropna(); out = dict(made=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), prereg=PREREG)
    for k, f in (('A', lambda: part_a(home, close)), ('B', lambda: part_b(home, m1)), ('C', lambda: part_c(home, m1))):
        _checkpoint()                                            # V0.11 F3 (FB-13)
        try: out[k] = f()
        except Exception as e: out[k] = dict(status='נכשל', error=f'{type(e).__name__}: {e}'[:300])
    out['sec'] = round(time.time() - t0, 1)
    p = f'{home}/state/r13.json'; json.dump(out, open(p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, default=str); os.replace(p + '.tmp', p)
    if log: log(f'round 13 in {out["sec"]}s')
    return out


def load(home):
    try: return json.load(open(f'{home}/state/r13.json', encoding='utf-8'))
    except Exception: return None


def _checkpoint():
    """V0.11 stage 1, batch F3 (FB-13): between two units of this research work, wait while the engine's money step runs (health.checkpoint;
    jobs.research_gate). Outside the engine (tests, research scripts) it returns at once."""
    try:
        import health as _H
        _H.checkpoint()
    except Exception: pass
