#!/usr/bin/env python3
"""V8 candidate: V7 with the core target scaled down when realized volatility is high.
Passed its pre-registered test on 2026-11-11: target volatility 40% chosen on 2016-2021 by Sharpe; on 2022+ Sharpe 1.23 vs 1.16,
max drawdown -28.3% vs -30.0%, final value 93% of V7. The short rule keeps using the unscaled target (the variant where the short
followed the scaled target failed: final value 85% of V7). Runs on paper next to V7; V7 itself stays frozen.
The simulate function is the frozen V7 one with a single added line, derived from its source at start-up and checked to give
exactly V7's results when the scale is 1."""
import inspect, numpy as np, pandas as pd

TARGET_VOL = .40; WIN = 20


def make_vt(W7):
    src = inspect.getsource(W7.simulate); a = "SH = (E5 <= p['short_below']) & np.isfinite(E5);"
    if src.count(a) != 1: raise RuntimeError('frozen V7 source changed; candidate disabled')
    src = src.replace('def simulate(', 'def simulate_vt(_SC, ', 1).replace(a, a + ' E5 = np.round(E5 * _SC, 2);', 1)
    ns = dict(W7.__dict__); exec(compile(src, 'v8cand_simulate_vt', 'exec'), ns); return ns['simulate_vt']


def scale_bars(close_daily, idx, day_of_bar, target=TARGET_VOL, win=WIN):
    """Scale known at each day's close, applied to the next day's bars (the same day shift as the core target itself)."""
    c = close_daily.reindex(idx); rv = np.log(c).diff().rolling(win, min_periods=15).std() * np.sqrt(365)
    sc = (target / rv).clip(upper=1.).fillna(1.).values; d = np.clip(np.asarray(day_of_bar) - 1, 0, len(sc) - 1)
    return sc[d], float(sc[-1]), float(rv.iloc[-1]) if rv.notna().any() else None
