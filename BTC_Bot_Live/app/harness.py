"""9.9: the research harness. One place for the checks every test must pass before its result counts, used by the research factory
(factory.py) on the user's computer and by the tests of the package:

  sanity      the position is between 0 and 1, values stay positive and finite, no look-ahead (changing tomorrow's price must not change
              today's position), and when a parameter grows the number of trades moves the way it must (board rec 50)
  two_books   every result in dollars, in bitcoin and against the half-half basket line (board recs 27 and 40)
  red_team    double cost and one day late (board rec 17)
  sensitivity a 25% change of each parameter; "fragile" when the final moves more than 20% (board rec 49)
  luck_guard  a pass counts only if a neighbouring parameter also beats the baseline in both periods (board rec 47)
  second      the same rule on a second price source when the computer has one (board rec 51)
  gate        Level 1 of the research (above holding and the basket line in both periods, 3 of 5 years above the line, drawdown not worse
              than holding's) plus a margin that grows with the number of earlier trials of the same idea (board recs 4 and 18)

Daily rules only: a position for each day is decided from closes up to the day before, traded at that day's close (0.3% a side by
default). Nothing here trades.

9.9.3 (audit v9.9.1 R1, v2 N4; research_safety.harness, on by default; off = 9.9.2):
  leak_k1   the look-ahead check compares the positions up to AND including the day of the cut (iloc[:k+1]). The position of day k
            earns day k's return and may only know closes up to k-1; comparing iloc[:k] let a rule without shift(1), and even a
            perfect oracle (3e11 from 1,000$), pass with sanity == [];
  canary    gate() first runs the check on an oracle and on a rule without shift(1) (synthetic prices): both must be caught, or
            nothing passes (the check itself is broken);
  gates     red team (double cost and one day late), sensitivity (no parameter at x0.75 / x1.25 moves the final by more than 20%)
            and the second source (when there is one: within 10%) are gates: passed needs all of them, not only Level 1 and the
            luck guard. 9.9.2 computed them after 'passed' was set and nothing read them.

V0.11 stage 1, batch MB1B (X2, enforce.hygiene): gate(..., trial=) takes the research run that trials.begin_run registered (after its
PREREG check) and records the gate's outcome under that run's key, with its label (confirmatory only with a committed PREREG id;
otherwise exploratory). The caller registers the run before the history is touched (the factory does); without it nothing changes."""
import math
import numpy as np, pandas as pd

SAFE = dict(leak_k1=True, canary=True, gates=True)

PERIODS = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2100-01-01'))
COST = .003


def run(pos, px, cost=COST, delay=0):
    """pos: position for each day (0..1, decided from data up to the day before); px: daily closes. Returns the value series from 1000."""
    p = pos.reindex(px.index).fillna(0.).clip(0, 1)
    if delay: p = p.shift(delay).fillna(0.)
    r = px.pct_change().fillna(0.); turn = p.diff().abs().fillna(p.iloc[0] if len(p) else 0.)
    return 1000. * (1 + p * r - turn * cost).cumprod()


def dd(v):
    v = np.asarray(v, float)
    return round(float((v / np.maximum.accumulate(v) - 1).min() * 100), 1) if len(v) else None


def seg(s, a, b):
    s = s[(s.index >= pd.Timestamp(a, tz=s.index.tz)) & (s.index < pd.Timestamp(b, tz=s.index.tz))].dropna()
    return s / s.iloc[0] * 1000 if len(s) else s


def years_above(v, b, years=range(2022, 2027)):
    n = 0; m = 0
    for y in years:
        a, c = v[v.index.year == y], b[b.index.year == y]
        if len(a) > 5 and len(c) > 5:
            m += 1; n += int(a.iloc[-1] / a.iloc[0] > c.iloc[-1] / c.iloc[0])
    return n, m


def two_books(v, px):
    """Dollars, bitcoin, and the basket line (half dollars, half bitcoin, untouched) from the same start."""
    if not len(v): return {}
    hold = 1000 * px.reindex(v.index) / float(px.reindex(v.index).iloc[0]); basket = 500 + hold / 2
    return dict(usd=round(float(v.iloc[-1]), 1), btc=round(float(v.iloc[-1] / px.reindex(v.index).iloc[-1]), 6),
                btc_start=round(float(1000 / px.reindex(v.index).iloc[0]), 6), basket_line=round(float(basket.iloc[-1]), 1),
                above_line=bool(v.iloc[-1] > basket.iloc[-1]), hold=round(float(hold.iloc[-1]), 1))


def trades(pos): return int((pos.diff().abs() > 1e-9).sum())


def sanity(fn, params, px):
    """fn(px, **params) -> position series. Returns a list of failed checks (empty = clean)."""
    bad = []
    try: p = fn(px, **params)
    except Exception as e: return [f'הכלל נכשל בהרצה: {type(e).__name__}']
    if not isinstance(p, pd.Series) or not len(p): return ['הכלל לא החזיר פוזיציה']
    if p.isna().any(): bad.append('יש ימים בלי פוזיציה')
    if (p < -1e-9).any() or (p > 1 + 1e-9).any(): bad.append('פוזיציה מחוץ ל-0 עד 1')
    v = run(p, px)
    if not np.isfinite(v.values).all() or (v <= 0).any(): bad.append('שווי לא תקין')
    # no look-ahead: replace everything from a cut onward (by half and by double the last price before it, at three cuts); the positions
    # before the cut must not move. A rule that reads even one day ahead changes on the day before the cut in one of the two (9.9 test:
    # the first version only scaled the future smoothly, and a one-day look-ahead passed it).
    seen = False
    for k in (len(px) // 3, len(px) // 2, len(px) * 2 // 3):
        for f in (.5, 2.):
            px2 = px.copy(); px2.iloc[k:] = float(px.iloc[k - 1]) * f
            try:
                p2 = fn(px2, **params); kk = k + 1 if SAFE.get('leak_k1') else k          # 9.9.3 (R1): day k's position must not see day k
                if not np.allclose(p.iloc[:kk].values, p2.iloc[:kk].values, equal_nan=True): seen = True
            except Exception:
                if 'הכלל נכשל על מחיר משונה' not in bad: bad.append('הכלל נכשל על מחיר משונה')
    if seen: bad.append('הכלל רואה את העתיד')
    return bad


def monotone_trades(fn, px, key, values, others=None, rising=False):
    """A parameter that makes the rule slower must not make it trade more (rising=True: more trades as the parameter grows)."""
    n = [trades(fn(px, **dict(others or {}, **{key: v}))) for v in values]
    ok = all(a >= b for a, b in zip(n, n[1:])) if not rising else all(a <= b for a, b in zip(n, n[1:]))
    return ok, n


def evaluate(fn, params, px, cost=COST, delay=0):
    """Per period: final, drawdown, trades a year, the two books, years above the basket line (from 2022)."""
    pos = fn(px, **params); v = run(pos, px, cost, delay); out = {}
    for per, a, b in PERIODS:
        s = seg(v, a, b)
        if len(s) < 60: out[per] = None; continue
        h = seg(px, a, b); basket = 500 + h / 2; yrs = (s.index[-1] - s.index[0]).days / 365.25
        ya, ym = years_above(s, basket)
        out[per] = dict(final=round(float(s.iloc[-1]), 1), dd=dd(s.values), hold=round(float(h.iloc[-1]), 1), hold_dd=dd(h.values), basket_line=round(float(basket.iloc[-1]), 1),
                        trades_per_year=round(trades(pos[(pos.index >= s.index[0]) & (pos.index <= s.index[-1])]) / max(yrs, .1), 1), years_above_line=ya, years_judged=ym, books=two_books(s, px))
    return out


def level1(r, margin=1.):
    """Above holding and the basket line (times margin) in both periods; 3 of 5 years above the line from 2022 (or all when fewer are
    judged); drawdown from 2022 not worse than holding's."""
    A, B = r.get('2018-2021'), r.get('2022+')
    if not A or not B: return False
    need = min(3, B['years_judged'])
    return bool(A['final'] > A['hold'] * margin and A['final'] > A['basket_line'] * margin and B['final'] > B['hold'] * margin and B['final'] > B['basket_line'] * margin
                and B['years_above_line'] >= need and B['dd'] >= B['hold_dd'])


def red_team(fn, params, px):
    out = {}
    for nm, kw in (('double_cost', dict(cost=COST * 2)), ('one_day_late', dict(delay=1)), ('both', dict(cost=COST * 2, delay=1))):
        r = evaluate(fn, params, px, **kw); out[nm] = dict(level1=level1(r), finals={p: (r[p] or {}).get('final') for p, _, _ in PERIODS})
    out['robust'] = all(v['level1'] for v in out.values() if isinstance(v, dict))
    return out


def sensitivity(fn, params, px, numeric=None):
    """Each numeric parameter at 0.75 and 1.25 of its value (rounded for integers)."""
    base = evaluate(fn, params, px); rows = {}; fragile = False
    for k, v in params.items():
        if numeric is not None and k not in numeric: continue
        if not isinstance(v, (int, float)) or isinstance(v, bool): continue
        for f in (.75, 1.25):
            nv = type(v)(round(v * f)) if isinstance(v, int) else v * f
            if nv == v: continue
            r = evaluate(fn, dict(params, **{k: nv}), px); ch = {}
            for p, _, _ in PERIODS:
                if base.get(p) and r.get(p): ch[p] = round((r[p]['final'] / base[p]['final'] - 1) * 100, 1); fragile = fragile or abs(ch[p]) > 20
            rows[f'{k}={nv:g}'] = ch
    return dict(rows=rows, fragile=fragile)


def second_source(fn, params, px, px2):
    if px2 is None or len(px2) < 400: return dict(available=False)
    a, b = evaluate(fn, params, px), evaluate(fn, params, px2); diff = {}
    for p, _, _ in PERIODS:
        if a.get(p) and b.get(p): diff[p] = round(abs(a[p]['final'] / b[p]['final'] - 1) * 100, 1)
    return dict(available=True, diff_pct=diff, sensitive=any(v > 10 for v in diff.values()), level1_second=level1(b))


def _oracle(px): return (px.pct_change() > 0).astype(float).fillna(0.)                       # perfect hindsight: in on every up day
def _same_bar(px, n=100): return (px > px.rolling(int(n)).mean()).astype(float).fillna(0.)    # the trend rule without shift(1)
_CANARY = {}


def canary():
    """9.9.3: the leak check on two rules that must fail it (an oracle and a rule that uses the close it trades at), on a synthetic
    daily path. ok = both caught. Computed once per process."""
    if 'r' not in _CANARY:
        rng = np.random.default_rng(0); idx = pd.date_range('2016-01-01', '2026-11-01', freq='D', tz='UTC')
        px = pd.Series(np.exp(np.cumsum(rng.normal(.001, .03, len(idx)))) * 400, index=idx)
        a, b = sanity(_oracle, {}, px), sanity(_same_bar, {}, px)
        _CANARY['r'] = dict(ok=bool('הכלל רואה את העתיד' in a and 'הכלל רואה את העתיד' in b), oracle=a, same_bar=b)
    return _CANARY['r']


def gates_ok(red, sens, second):
    """9.9.3 (N4): the three robustness checks as gates. Returns (ok, reasons that blocked)."""
    why = []
    if not red or not red.get('robust'): why.append('צוות אדום: לא עובר בעלות כפולה או ביום איחור')
    if not sens or sens.get('fragile'): why.append('רגישות: שינוי של 25% בפרמטר מזיז את התוצאה ביותר מ-20%')
    if second and second.get('available') and second.get('sensitive'): why.append('מקור שני: התוצאה שונה ביותר מ-10%')
    return (not why), why


def margin_for(trials):
    """The margin above the benchmarks grows with every earlier trial of the same idea: 1.00, 1.05, 1.10, ... (board rec 18)."""
    return 1. + .05 * max(0, int(trials))


def gate(fn, params, px, neighbours, trials=0, px2=None, trial=None):
    """The full gate. Returns everything that was computed, and passed = level1 with the margin AND the luck guard AND sanity clean.
    trial: a trials.Run (V0.11, X2): the outcome is recorded under its key and its label is returned (out['trial'])."""
    san = sanity(fn, params, px); r = evaluate(fn, params, px); m = margin_for(trials); l1 = level1(r, m)
    nb = []
    for p2 in neighbours:
        rr = evaluate(fn, p2, px); nb.append(dict(params=p2, level1=level1(rr), both_above=bool(rr.get('2018-2021') and rr.get('2022+') and rr['2018-2021']['final'] > rr['2018-2021']['basket_line'] and rr['2022+']['final'] > rr['2022+']['basket_line'])))
    guard = any(x['both_above'] for x in nb) if nb else False
    if SAFE.get('canary') and not canary()['ok']: san = list(san) + ['בדיקת הדליפה עצמה לא תופסת אורקל: שום כלל לא עובר עד שזה מתוקן']
    out = dict(result=r, sanity=san, margin=m, level1=l1, neighbours=nb, luck_guard=guard)
    out['passed'] = bool(l1 and guard and not san)
    if out['passed']:
        out['red_team'] = red_team(fn, params, px); out['sensitivity'] = sensitivity(fn, params, px); out['second_source'] = second_source(fn, params, px, px2)
        if SAFE.get('gates'):
            ok, why = gates_ok(out['red_team'], out['sensitivity'], out['second_source']); out['gates_ok'] = ok; out['blocked_by'] = why; out['passed'] = bool(ok)
    if trial is not None:                                 # V0.11 (MB1B, X2): the run's outcome in the trial register, under its own key
        out['trial'] = trial.info(); trial.done('passed' if out['passed'] else 'failed', n=len(px), note=None if not san else 'sanity: ' + '; '.join(san)[:200])
    return out
