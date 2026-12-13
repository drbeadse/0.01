"""9.9.1: two books for every result (board recs 27 and 40: "every result in dollars, in bitcoin and against the basket line").

The basket line = half dollars and half bitcoin at the start, never touched. A result is above the line when it holds more than both
would have: the excess over the line is what could be split between the two coins. A result in bitcoin = its value divided by the
price (more bitcoin than the start's bitcoin-equivalent means it beat holding). R33 showed why both are needed: a grid that "earns
dollars" can lose bitcoin.
"""
import os
import numpy as np, pandas as pd

def from_final(final, hold_final, start=1000.):
    """A result given as a final value with the hold's final value over the same days (start 1000 each): both books and the line."""
    if final is None or not hold_final: return None
    line = start * .5 + hold_final * .5
    return dict(usd_x=round(final / start, 4), btc_x=round(final / hold_final, 4), line=round(line, 1), above_line=bool(final > line), excess_pct=round((final / line - 1) * 100, 2))

def of_series(value, price):
    """A value path and the price on the same days: both books at the end, the line, and the share of days above it."""
    ix = value.dropna().index.intersection(price.dropna().index)
    if len(ix) < 2: return None
    v = value.reindex(ix).astype(float); p = price.reindex(ix).astype(float); v0, p0 = float(v.iloc[0]), float(p.iloc[0])
    line = v0 * (.5 + .5 * p / p0); above = (v > line).mean() * 100
    return dict(days=int(len(ix)), usd_x=round(float(v.iloc[-1] / v0), 4), btc_x=round(float((v.iloc[-1] / p.iloc[-1]) / (v0 / p0)), 4), line=round(float(line.iloc[-1]), 2),
                value=round(float(v.iloc[-1]), 2), excess_usd=round(float(v.iloc[-1] - line.iloc[-1]), 2), excess_pct=round(float(v.iloc[-1] / line.iloc[-1] - 1) * 100, 2),
                days_above_pct=round(float(above), 1), btc_now=round(float(v.iloc[-1] / p.iloc[-1]), 8), btc_start=round(v0 / p0, 8))

def _flows_of(history_twin_csv):
    """9.9.3: the deposits and withdrawals the executor recorded (state.json next to the record), as [(unix t, usd)]."""
    try:
        import json
        st = json.load(open(os.path.join(os.path.dirname(history_twin_csv), 'state.json'), encoding='utf-8'))
        return [(float(f['t']), float(f['usd'])) for f in st.get('flows') or [] if f.get('t') is not None and f.get('usd')]
    except Exception: return []

def without_flows(real, flows):
    """9.9.3 (N6/K): a value path with its deposits and withdrawals taken out, time-weighted: each step grows by (value - flows in the step) /
    previous value, starting from the first value. A deposit is then no gain and a withdrawal no loss."""
    if not flows: return real
    ts = [x.timestamp() for x in real.index]; out = [float(real.iloc[0])]
    for i in range(1, len(real)):
        f = sum(u for t, u in flows if ts[i - 1] < t <= ts[i]); prev = float(real.iloc[i - 1])
        out.append(out[-1] * ((float(real.iloc[i]) - f) / prev) if prev > 0 else out[-1])
    return pd.Series(out, index=real.index)

def account(history_twin_csv, start=None, flows='auto'):
    """The real account from its own record (state/live/history_twin.csv: t, twin, real, px), from its first real value or from `start`.
    9.9.3: deposits and withdrawals (the executor's flows, read from its state.json when flows='auto') are taken out (9.9.2 counted a deposit as
    profit in both books and above the line); flows=None keeps the raw values."""
    if not history_twin_csv or not os.path.exists(history_twin_csv): return dict(ok=False, why='אין עדיין רשומה של החשבון')
    try:
        h = pd.read_csv(history_twin_csv, usecols=['t', 'real', 'px']).dropna(); h['t'] = pd.to_datetime(h['t'], utc=True); h = h[(h.real > 0) & (h.px > 0)]
        if start: h = h[h.t >= pd.Timestamp(start, tz='UTC')]
        if len(h) < 2: return dict(ok=False, why='רק נקודה אחת ברשומה')
        h = h.set_index('t'); h = h[~h.index.duplicated(keep='last')].sort_index()      # V0.08: a bar written twice (a restart; 9.9.22's file had two) is one row
        fl = _flows_of(history_twin_csv) if flows == 'auto' else list(flows or [])
        raw_live = float(h.real.iloc[-1])
        if fl: h = h.assign(real=without_flows(h.real, fl))
        d = h.resample('1D').last().dropna()
        d = pd.concat([h.iloc[[0]], d.iloc[1:]]) if len(d) >= 2 else h.iloc[[0, -1]]          # the start is the first record, then one row a day
        r = of_series(d.real, d.px); r['ok'] = True; r['start'] = str(d.index[0].date()); r['live'] = dict(value=round(raw_live, 2), px=round(float(h.px.iloc[-1]), 2))
        v0, p0 = float(d.real.iloc[0]), float(d.px.iloc[0]); ln = v0 * (.5 + .5 * float(h.px.iloc[-1]) / p0); r['live'].update(line=round(ln, 2), excess_usd=round(float(h.real.iloc[-1]) - ln, 2))
        if fl: r['flows'] = dict(n=len(fl), net_usd=round(sum(u for _, u in fl), 2), value_without_flows=round(float(h.real.iloc[-1]), 2))
        return r
    except Exception as e: return dict(ok=False, why=f'הרשומה לא נקראה: {type(e).__name__}')
