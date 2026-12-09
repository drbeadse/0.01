#!/usr/bin/env python3
"""Paper cash-and-carry: long spot + short perpetual of equal size. Earns funding and gives up price direction.
Capital is split half spot, half margin, so funding is earned on 50% of capital.
Basis moves, liquidation and exchange risk are NOT modeled. Paper only."""
import numpy as np, pandas as pd


def carry_backtest(rates, capital=1000., enter=.10, exit_=.02, window=21, fee_side=.0015, per_year=None, start=None):
    """rates: per-period funding Series indexed by time. The signal uses only funding already paid.
    start: no position may be opened before this time (the trailing signal may still use earlier funding)."""
    r = rates.dropna().sort_index()
    if per_year is None:
        per_year = 365.25 * 86400 / r.index.to_series().diff().dt.total_seconds().median()
    v, pos, rows, trades, earned, paid = capital, False, [], 0, 0., 0.
    ann = r.rolling(window, min_periods=window).mean() * per_year
    a, x, ix = ann.values, r.values, r.index
    for i in range(len(r)):
        if pos:
            g = v * .5 * x[i]; v += g; earned += g
        if i >= window - 1 and (start is None or ix[i] >= start):
            if not pos and a[i] >= enter:
                c = v * .5 * fee_side; v -= c; paid += c; pos = True; trades += 1
            elif pos and a[i] <= exit_:
                c = v * .5 * fee_side; v -= c; paid += c; pos = False
        rows.append((ix[i], v, pos))
    e = pd.DataFrame(rows, columns=['t', 'value', 'pos']).set_index('t')
    return e, dict(trades=trades, earned=round(earned, 2), costs=round(paid, 2), signal_ann_pct=round(float(a[-1]) * 100, 2) if len(a) and a[-1] == a[-1] else None, in_position=bool(pos))


def summary(e, cap):
    d = e.value.resample('1D').last().ffill()
    y = max((d.index[-1] - d.index[0]).days, 1) / 365.25
    return dict(final=round(float(e.value.iloc[-1]), 2), cagr_pct=round(((e.value.iloc[-1] / cap) ** (1 / y) - 1) * 100, 2),
                max_dd_pct=round(float((d / d.cummax() - 1).min()) * 100, 2), time_in_pct=round(float(e.pos.mean()) * 100, 1))
