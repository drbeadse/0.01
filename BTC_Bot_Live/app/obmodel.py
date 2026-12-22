"""9.1 (R14): does the recorded order book say where the price goes next, by more than the fee? Runs on this computer's own recordings
(data/record/<stream>/*_book10s.csv.gz, written by the recorder since 7.6), once a day, and writes state/obmodel.json for the audit page.
For each stream and each horizon (1, 5, 15, 60 minutes): the imbalance of the book within 0.5% of the price (against its own median of the
last 4 hours), the price move that followed, the mean result of following the imbalance, t on hourly blocks, and the break-even fee per
side. A result is a candidate only with 7 days of recordings or more; fewer days are shown as "collecting"."""
import glob, json, math, os, time
import numpy as np, pandas as pd

HORIZONS = (1, 5, 15, 60)


def load(home, stream, days=14):
    files = sorted(glob.glob(f'{home}/data/record/{stream}/*_book10s.csv.gz'))[-days:]
    if not files: return None, 0
    parts = []
    for f in files:
        try: parts.append(pd.read_csv(f, usecols=lambda c: c in ('t', 'bid', 'ask', 'spread_bp', 'imb50')))
        except Exception: pass
    if not parts: return None, 0
    d = pd.concat(parts); t = pd.to_numeric(d.t, errors='coerce')
    ts = pd.to_datetime(t, unit='ms' if float(t.dropna().iloc[0]) > 1e11 else 's', utc=True) if t.notna().mean() > .9 else pd.to_datetime(d.t, utc=True, errors='coerce')
    d = d.assign(ts=ts).dropna(subset=['ts', 'bid', 'ask', 'imb50']).set_index('ts').sort_index()
    return d, len(files)


def analyse(d):
    x = pd.DataFrame(dict(mid=((d.bid + d.ask) / 2).resample('1min').last(), imb=d.imb50.resample('1min').mean(), spread=d.spread_bp.resample('1min').mean() if 'spread_bp' in d else np.nan)).dropna(subset=['mid', 'imb'])
    sig = np.sign(x.imb - x.imb.rolling(240, min_periods=60).median().shift(1)); out = {}
    for hmin in HORIZONS:
        fwd = np.log(x.mid.shift(-hmin) / x.mid); g = (sig * fwd).dropna().iloc[::hmin]; g = g[g != 0]
        if len(g) < 50: out[f'{hmin}m'] = dict(n=int(len(g))); continue
        bm = g.groupby(g.index.floor('h')).mean(); t = float(bm.mean() / bm.std() * math.sqrt(len(bm))) if len(bm) > 2 and bm.std() > 0 else 0.
        cc = float(np.corrcoef(x.imb.reindex(g.index), fwd.reindex(g.index))[0, 1])
        out[f'{hmin}m'] = dict(n=int(len(g)), corr=round(cc, 4), mean_bp=round(float(g.mean() * 1e4), 3), t=round(t, 2), breakeven_fee_pct=round(float(g.mean() / 2 * 100), 4))
    return dict(minutes=int(len(x)), spread_bp=None if x.spread.isna().all() else round(float(x.spread.mean()), 2), horizons=out)


# ---- 9.2: three more questions to the recordings: who moves first, does the flow of trades say where the price goes, and what follows a
# burst of forced liquidations. Each one reports the mean result of following the signal, t on hourly blocks, and the fee per side at
# which it breaks even. The same rule as above: fewer than 7 days of recordings = "collecting", not a result.
def secs(home, stream, days=7):
    """One row a second (close, bought, sold) from the recorded trades of a stream; seconds without a trade are missing."""
    files = sorted(glob.glob(f'{home}/data/record/{stream}/*_trades1s.csv.gz'))[-days:]; parts = []
    for f in files:
        try: parts.append(pd.read_csv(f, usecols=lambda c: c in ('t', 'c', 'buy', 'sell')))
        except Exception: pass
    if not parts: return None, 0
    d = pd.concat(parts); d['t'] = pd.to_numeric(d.t, errors='coerce'); d = d.dropna(subset=['t', 'c']).drop_duplicates('t').sort_values('t')
    d.index = pd.to_datetime(d.t.astype('int64'), unit='s', utc=True); return d[['c', 'buy', 'sell']].astype(float), len(files)


def _blocks(g):
    bm = g.groupby(g.index.floor('h')).mean(); return float(bm.mean() / bm.std() * math.sqrt(len(bm))) if len(bm) > 2 and bm.std() > 0 else 0.


def leadlag(lead, foll, ks=(1, 5, 30), thr_bp=5., hold=30):
    """lead, foll: 1-second close series. For each k: the correlation between the leader's move over the last k seconds and the follower's
    move over the next k seconds. And a rule: after the leader moved more than thr_bp in 5 seconds, the follower's move in the next `hold`."""
    ix = pd.date_range(max(lead.index[0], foll.index[0]), min(lead.index[-1], foll.index[-1]), freq='1s')
    if len(ix) < 600: return dict(seconds=int(len(ix)))
    a = np.log(lead.reindex(ix).ffill(limit=120)); b = np.log(foll.reindex(ix).ffill(limit=120)); out = dict(seconds=int(len(ix)), corr={})
    for k in ks:
        x = (a - a.shift(k)).iloc[::k]; y = (b.shift(-k) - b).iloc[::k]; m = x.notna() & y.notna() & ((x != 0) | (y != 0))
        out['corr'][f'{k}s'] = None if m.sum() < 100 else round(float(np.corrcoef(x[m], y[m])[0, 1]), 4)
    x = a - a.shift(5); y = b.shift(-hold) - b; sig = np.sign(x.where(x.abs() >= thr_bp / 1e4)); g = (sig * y).dropna(); g = g[g != 0].iloc[::hold] if len(g) else g
    out['rule'] = dict(n=int(len(g))) if len(g) < 30 else dict(n=int(len(g)), mean_bp=round(float(g.mean() * 1e4), 3), t=round(_blocks(g), 2), breakeven_fee_pct=round(float(g.mean() / 2 * 100), 4))
    return out


def flow(d, horizons=(1, 5)):
    """d: secs() of one stream. The share of the minute's volume that was bought (minus sold) against the stream's own move afterwards."""
    v = (d.buy + d.sell).resample('1min').sum(); im = ((d.buy - d.sell).resample('1min').sum() / v).where(v > 0); px = d.c.resample('1min').last().ffill(limit=5); out = dict(minutes=int(im.notna().sum()), horizons={})
    for hmin in horizons:
        fwd = np.log(px.shift(-hmin) / px); g = (np.sign(im) * fwd).dropna().iloc[::hmin]; g = g[g != 0]
        if len(g) < 50: out['horizons'][f'{hmin}m'] = dict(n=int(len(g))); continue
        m = im.notna() & fwd.notna()
        out['horizons'][f'{hmin}m'] = dict(n=int(len(g)), corr=round(float(np.corrcoef(im[m], fwd[m])[0, 1]), 4), mean_bp=round(float(g.mean() * 1e4), 3), t=round(_blocks(g), 2), breakeven_fee_pct=round(float(g.mean() / 2 * 100), 4))
    return out


def liq_bursts(home, px, days=7, horizons=(1, 5, 15), floor_usd=50000.):
    """Forced liquidations (Binance futures) by minute and side. A burst = a minute at or above the 95th percentile of the minutes that had
    any (and above floor_usd). After a burst of closed longs (SELL) or closed shorts (BUY): the price move that followed, signed so that a
    positive number means the move continued in the direction of the liquidations. px: a 1-second close series."""
    files = sorted(glob.glob(f'{home}/data/record/liq/*_liq.csv.gz'))[-days:]; parts = []
    for f in files:
        try: parts.append(pd.read_csv(f))
        except Exception: pass
    if not parts: return dict(days=0, status='אין עדיין הקלטות')
    d = pd.concat(parts); d.index = pd.to_datetime(pd.to_numeric(d.t_ms, errors='coerce'), unit='ms', utc=True); d = d[d.index.notna()]
    out = dict(days=len(files), events=int(len(d)), usd=round(float(d.usd.sum()), 0), horizons={})
    if px is None or len(d) < 50: out['status'] = 'אוסף'; return out
    pm = px.resample('1min').last().ffill(limit=5)
    for side, sgn in (('SELL', -1.), ('BUY', 1.)):
        u = d[d.side == side].usd.resample('1min').sum(); u = u[u > 0]
        if len(u) < 40: continue
        thr = max(float(u.quantile(.95)), floor_usd); b = u[u >= thr]
        for hmin in horizons:
            mv = (np.log(pm.shift(-hmin) / pm).reindex(b.index) * sgn).dropna()
            if len(mv) >= 10: out['horizons'][f"{'לונגים נסגרו' if side == 'SELL' else 'שורטים נסגרו'}, {hmin} דקות"] = dict(n=int(len(mv)), threshold_usd=round(thr, 0), continued_bp=round(float(mv.mean() * 1e4), 2), t=round(float(mv.mean() / mv.std() * math.sqrt(len(mv))), 2) if mv.std() > 0 else 0.)
    out['status'] = 'אוסף (פחות מ-7 ימים)' if len(files) < 7 else 'נמדד'
    return out


def extra(home, fee_pct=.25, days=7):
    S = {}; nd = {}
    for s in ('binance', 'bitstamp', 'cex'): S[s], nd[s] = secs(home, s, days)
    out = dict(leadlag={}, flow={}, liq=None)
    for a_, b_ in (('binance', 'cex'), ('binance', 'bitstamp'), ('bitstamp', 'cex'), ('cex', 'binance')):
        if S[a_] is None or S[b_] is None: out['leadlag'][f'{a_}→{b_}'] = dict(status='אין עדיין הקלטות'); continue
        try: r = leadlag(S[a_].c, S[b_].c)
        except Exception as e: r = dict(error=f'{type(e).__name__}: {e}'[:120])
        n_ = min(nd[a_], nd[b_]); be = (r.get('rule') or {}).get('breakeven_fee_pct')
        r.update(days=n_, status='אוסף (פחות מ-7 ימים)' if n_ < 7 else ('מועמד לבדיקה' if be is not None and be >= fee_pct else 'לא מכסה את העמלה')); out['leadlag'][f'{a_}→{b_}'] = r
    for s in ('binance', 'bitstamp', 'cex'):
        if S[s] is None: out['flow'][s] = dict(status='אין עדיין הקלטות'); continue
        try: r = flow(S[s])
        except Exception as e: r = dict(error=f'{type(e).__name__}: {e}'[:120])
        best = max((v.get('breakeven_fee_pct', -9) for v in (r.get('horizons') or {}).values()), default=-9)
        r.update(days=nd[s], status='אוסף (פחות מ-7 ימים)' if nd[s] < 7 else ('מועמד לבדיקה' if best >= fee_pct else 'לא מכסה את העמלה')); out['flow'][s] = r
    try: out['liq'] = liq_bursts(home, None if S['binance'] is None else S['binance'].c, days)
    except Exception as e: out['liq'] = dict(error=f'{type(e).__name__}: {e}'[:120])
    return out


def run(home, fee_pct=.25):
    res = dict(made=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), fee_pct=fee_pct, streams={})
    for s in ('bitstamp', 'binance', 'cex'):
        _rcheck()                                                # V0.11 F3 fix round (FB-13): one exchange at a time, never beside the money step
        d, nd = load(home, s)
        if d is None or len(d) < 500: res['streams'][s] = dict(days=nd, status='אין עדיין הקלטות' if not nd else 'אוסף'); continue
        a = analyse(d); best = max((v.get('breakeven_fee_pct', -9) for v in a['horizons'].values()), default=-9)
        a.update(days=nd, status='אוסף (פחות מ-7 ימים)' if nd < 7 else ('מועמד לבדיקה' if best >= fee_pct else 'לא מכסה את העמלה'))
        res['streams'][s] = a
    try: res.update(extra(home, fee_pct))                             # 9.2: who moves first, the flow of trades, liquidation bursts
    except Exception as e: res['extra_error'] = f'{type(e).__name__}: {e}'[:160]
    try:
        json.dump(res, open(f'{home}/state/obmodel.json.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(f'{home}/state/obmodel.json.tmp', f'{home}/state/obmodel.json')
    except Exception: pass
    return res


def _rcheck():
    """V0.11 F3 fix round (FB-13): between two units of this research work, wait while the engine's money step runs, and while the executors
    apply its plans (health.research_checkpoint: only in a research job's thread; elsewhere, and outside the engine, it returns at once)."""
    try:
        import health as _H
        _H.research_checkpoint()
    except Exception: pass
