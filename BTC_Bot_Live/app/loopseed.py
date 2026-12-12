"""9.9.11 (track 2): the starting point of the loop's families, from history. Each function replays one family's rule on past days and
returns a daily value series (index: the day, value: any unit). loop.Loop.seed keeps the last 365 days before the family's first live
day. Nothing here trades and nothing here reads the future: every day's value uses only what that day's rule knew.

  v7        V7's own days from the full frozen run the engine already holds (the same numbers as the history page);
  hold      the daily close;
  v7m       V7 with the margin short at CEX.IO's published costs (loop.margin_short_value, the R6 rule), full and half size;
  hv_shadow the harvest ladder exactly as the live shadow ladder steps it (harvest.Ladder.step_bar on 5-minute bars, the 30-day
            volatility and the frozen gate known at the previous daily close, the year's k/m/widen), from a flat ladder at the start
            of the window. The live shadow ladder may hold lots older than that; the replay cannot know them."""
import numpy as np, pandas as pd
import harvest as HV, loop as LP


def daily_last(values, idx5):
    """One value a day from a 5-minute series: the last bar of each UTC day (a bar stamped 00:00 closes the day before)."""
    d = (pd.DatetimeIndex(idx5) - pd.Timedelta(seconds=1)).floor('D')
    s = pd.Series(np.asarray(values, dtype=float), index=d); return s[~s.index.duplicated(keep='last')]


def harvest_hist(b5, vol_d, gate_d, params, fee=.0025, budget=100., min_btc=None, min_quote=None, choices=None):
    """b5: 5-minute bars (high, low, close; index = bar end, UTC) of the window. vol_d / gate_d: daily series indexed by the day they
    are known FOR (the day after the close they were computed at). params: dict(k, m, widen) of this year; choices: [[year, k, m, vmax,
    widen], ...] for earlier years. Returns the ladder's value at the end of every day."""
    if b5 is None or len(b5) < 288: return None
    idx = pd.DatetimeIndex(b5.index); vol5 = pd.Series(vol_d).reindex(idx, method='ffill').values.astype(float)
    g5 = pd.Series(gate_d).reindex(idx, method='ffill'); g5 = g5.where(g5.notna(), True).values.astype(bool)
    H = b5['high'].values.astype(float); L = b5['low'].values.astype(float); C = b5['close'].values.astype(float); yrs = idx.year.values
    by = {int(x[0]): (float(x[1]), float(x[2]), float(x[4])) for x in (choices or []) if len(x) >= 5}; cur = (float(params['k']), float(params['m']), float(params['widen']))
    S = HV.Ladder(cash=float(budget), fee=float(fee)); S.mark(C[0]); out = np.empty(len(idx)); t = idx.asi8 // 10 ** 9 if idx.unit == 'ns' else idx.asi8
    for i in range(len(idx)):
        k, m, w = by.get(int(yrs[i]), cur); c = C[i]
        mn = max(float(min_quote or 0.), float(min_btc or 0.) * c) or None
        S.step_bar(float(t[i]), H[i], L[i], c, 1., vol5[i], bool(g5[i]), k, m, w, n_allowed=S.n_allowed(c, mn), cap=1e9)
        out[i] = S.value(c)
    return daily_last(out, idx)


def harvest_hist_hourly(h, vol_d, gate_d, params, fee=.003, cash=1000., choices=None):
    """9.9.12: the plain hourly harvest ladder (family hv_h) as pathmodel steps it: one step per completed hour, up to 20 lots, the
    day's volatility, gate and k/m/widen. h: hourly bars (high, low, close; index = the hour's start, UTC)."""
    if h is None or len(h) < 48: return None
    idx = pd.DatetimeIndex(h.index); end = idx + pd.Timedelta(hours=1); vol = pd.Series(vol_d).reindex(end, method='ffill').values.astype(float)
    g = pd.Series(gate_d).reindex(end, method='ffill'); g = g.where(g.notna(), True).values.astype(bool); yrs = end.year.values
    by = {int(x[0]): (float(x[1]), float(x[2]), float(x[4])) for x in (choices or []) if len(x) >= 5}; cur = (float(params['k']), float(params['m']), float(params['widen']))
    H = h['high'].values.astype(float); L = h['low'].values.astype(float); C = h['close'].values.astype(float); S = HV.Ladder(cash=float(cash), fee=float(fee)); out = np.empty(len(idx))
    for i in range(len(idx)):
        if vol[i] == vol[i]:
            k, m, w = by.get(int(yrs[i]), cur); S.step_bar(str(idx[i]), H[i], L[i], C[i], 1., vol[i], bool(g[i]), k, m, w)
        out[i] = S.value(C[i])
    return daily_last(out, end)


def brain_hist(h, days=385, window=400):
    """9.9.12: the continuous brain in shadow (family brain), hour by hour over the last `days`, with its own code (brainshadow.Brain.
    step on a copy that saves nothing). Its plan for an hour uses only hours that ended at least 30 days before it, as live. One
    difference from live, stated: the scaling of the features (mean and spread) is taken once from all hours, live takes it up to now."""
    import brainshadow as BSH, tempfile
    if h is None or len(h) < 24 * 400: return None
    B = BSH.Brain(tempfile.mkdtemp()); B.save = lambda: None; B.load_pool(h); n = len(h); s = max(window, n - int(days) * 24)
    e = []
    for i in range(s, n + 1):
        B.step(h.iloc[max(0, i - window):i])
        if B.st['equity'] and (not e or e[-1][0] != B.st['equity'][-1][0]): e.append(list(B.st['equity'][-1]))      # the brain keeps 3000 hours; the replay keeps all
    if not e: return None
    return daily_last([x[1] for x in e], pd.DatetimeIndex(pd.to_datetime([x[0] for x in e])) + pd.Timedelta(hours=1))


def build(v7_days=None, close_d=None, v7_frame=None, day=None, harvest=None, days=380, harvest_h=None, brain_h=None):
    """The seeds the engine can make now. v7_days: V7's daily frame (value); close_d: daily closes; v7_frame: V7's days with o, h, c,
    value, target, short (for the margin short); harvest: kwargs for harvest_hist or None. Every part is optional and independent."""
    out = {}; why = {}
    def part(name, fn):
        try:
            s = fn()
            if s is not None and len(s): out[name] = s
        except Exception as e: why[name] = f'{type(e).__name__}: {str(e)[:80]}'
    if v7_days is not None: part('v7', lambda: v7_days['value'].astype(float).iloc[-days:])
    if close_d is not None: part('hold', lambda: close_d.astype(float).iloc[-days:])
    if v7_frame is not None and len(v7_frame) > 30:
        st = v7_frame.index[max(0, len(v7_frame) - days)]
        part('v7m', lambda: LP.margin_short_value(v7_frame, st)); part('v7m_half', lambda: LP.margin_short_value(v7_frame, st, size=.5))
    if harvest: part('hv_shadow', lambda: harvest_hist(**harvest))
    if harvest_h: part('hv_h', lambda: harvest_hist_hourly(**harvest_h))
    if brain_h is not None: part('brain', lambda: brain_hist(brain_h, days=days + 5))
    return out, why
