"""9.9.17: upgrades of V7's core target, each as a test written before its result (2026-12-03).

The core's daily target is the average of two frozen signals, rounded to steps of 25 points, with a floor and a ceiling from the value
percentile. Four questions about it that were never tested:
  fine8    steps of 12.5 points instead of 25;
  raw      no rounding at all (the two signals are themselves in steps of 25 points, so their average is already in steps of 12.5:
           raw and fine8 are the same thing, and are reported as one);
  volsize  the target scaled down when the 30-day volatility is above a yearly 60% (neighbours: 50%, 70%);
  small    for a small account (100$, the exchange's minimum order 12.5$, 0.25% a side): when should a gap smaller than the minimum be
           traded? today: from half the minimum, rounded up to a minimum-size order ('half'); alternatives: only from a full minimum
           ('full'), or from half the minimum only in the direction of the last trade ('same_dir').
(More than one decision a day cannot be tested on daily closes and is not tested here.)

How: one daily simulator for every variant and for the baseline (the same 25-point target), so the comparison is like for like: the
target known at a day's close is held from the next close, 0.3% a side. The frozen V7 has more parts (range buying, the short, interest)
that this simulator does not have; a variant that passes here is a candidate for the forward paper test, not a proven change.

The gate, fixed before any number was seen: in BOTH periods (2018-2021 and 2022+) the final value at least 2% above the baseline's; the
largest drawdown not worse than the baseline's by more than 2 points; still not below the baseline in both periods at double cost; and
for a variant with a parameter, a neighbour that is also not below the baseline in both periods.
The small-account question has its own measure: the final value of the 100$ account, in both periods, against today's rule."""
import numpy as np, pandas as pd

WRITTEN = '2026-12-03'; COST = .003; EDGE = 1.02; DD_PTS = 2.
PERIODS = (('2018-2021', '2018-01-01', '2022-01-01'), ('2022+', '2022-01-01', '2100-01-01'))
HE = dict(base='הבסיס: צעדים של 25 נקודות (היום)', fine8='צעדים של 12.5 נקודות', raw='בלי עיגול', volsize60='גודל לפי תנודתיות, יעד 60% לשנה', volsize50='גודל לפי תנודתיות, יעד 50%', volsize70='גודל לפי תנודתיות, יעד 70%')


def targets(rule, ml, q, close, nf_mask=None):
    """Every variant's daily target from the two frozen signals (rule, ml), the value percentile q and the closes."""
    A = (rule + ml.fillna(rule)) / 2
    def floors(E):
        qf = q if nf_mask is None else q.where(nf_mask)
        E = E.where(~(qf < .10), np.maximum(E, .75)); return E.where(~(qf > .90), np.minimum(E, .5))
    out = dict(base=floors((A * 4).round() / 4), fine8=floors((A * 8).round() / 8), raw=floors(A))
    vol = np.log(close.astype(float)).diff().rolling(30, min_periods=30).std() * np.sqrt(365)
    for tv in (.5, .6, .7): out[f'volsize{int(tv * 100)}'] = (out['base'] * np.minimum(1., tv / vol)).where(vol.notna(), out['base'])
    return {k: v.clip(0, 1) for k, v in out.items()}


def run(target, close, cost=COST):
    """The target known at a day's close is held from the next close. Value from 1000."""
    p = target.reindex(close.index).shift(1).fillna(0.).clip(0, 1); r = close.astype(float).pct_change().fillna(0.); turn = p.diff().abs().fillna(0.)
    return 1000. * (1 + p * r - turn * cost).cumprod()


def stats(v, a, b):
    s = v[(v.index >= a) & (v.index < b)]
    if len(s) < 100: return None
    s = s / s.iloc[0]; return dict(final=round(float(s.iloc[-1]), 4), dd_pct=round(float((s / s.cummax() - 1).min() * 100), 2), days=int(len(s)))


def small_account(target, close, rule='half', usd=100., min_usd=12.5, fee=.0025):
    """A 100$ account following the 25-point target with the exchange's minimum order. rule: 'half' (today), 'full', 'same_dir'."""
    t = target.reindex(close.index).shift(1).fillna(0.).values; p = close.astype(float).values; cash = usd; btc = 0.; last = 0; out = np.empty(len(p)); n = 0
    for i in range(len(p)):
        eq = cash + btc * p[i]; gap = t[i] * eq - btc * p[i]; g = abs(gap); sd = 1 if gap > 0 else -1; amt = 0.
        if g >= min_usd: amt = g
        elif g >= .5 * min_usd and (rule == 'half' or (rule == 'same_dir' and sd == last)): amt = min_usd
        if amt > 0:
            if sd > 0: amt = min(amt, cash / (1 + fee))
            else: amt = min(amt, btc * p[i])
            if amt >= min_usd * .999:
                if sd > 0: cash -= amt * (1 + fee); btc += amt / p[i]
                else: cash += amt * (1 - fee); btc -= amt / p[i]
                last = sd; n += 1
        out[i] = cash + btc * p[i]
    return pd.Series(out, index=close.index), n


def study(rule, ml, q, close, nf_mask=None):
    T = targets(rule, ml, q, close, nf_mask); V = {k: run(t, close) for k, t in T.items()}; V2 = {k: run(t, close, 2 * COST) for k, t in T.items()}
    rows = {}; base = {nm: stats(V['base'], a, b) for nm, a, b in PERIODS}; base2 = {nm: stats(V2['base'], a, b) for nm, a, b in PERIODS}
    if any(v is None for v in base.values()): return dict(ok=False, why='אין מספיק היסטוריה לשתי התקופות')
    def beats(k, edge=1., double=False):
        S = V2 if double else V; B = base2 if double else base
        return all((stats(S[k], a, b) or {}).get('final', 0) >= B[nm]['final'] * edge for nm, a, b in PERIODS)
    for k in T:
        st = {nm: stats(V[k], a, b) for nm, a, b in PERIODS}; row = dict(label=HE.get(k, k), periods=st, turnover=round(float(T[k].shift(1).diff().abs().sum()), 1),
                                                                         days_differ_pct=round(float((T[k] - T['base']).abs().gt(1e-9).mean() * 100), 1))
        if k != 'base':
            nb = dict(volsize60=('volsize50', 'volsize70'), fine8=('raw',), raw=('fine8',)).get(k, ())
            g = dict(edge=beats(k, EDGE), dd=all(st[nm]['dd_pct'] >= base[nm]['dd_pct'] - DD_PTS for nm, _, _ in PERIODS), double_cost=beats(k, 1., True), neighbour=any(beats(x) for x in nb) if nb else None)
            row['gate'] = g; row['passed'] = bool(g['edge'] and g['dd'] and g['double_cost'] and g['neighbour'] is not False) if k in ('fine8', 'raw', 'volsize60') else None
            row['vs_base_pct'] = {nm: round((st[nm]['final'] / base[nm]['final'] - 1) * 100, 2) for nm, _, _ in PERIODS}
        rows[k] = row
    # the small account starts with 100$ at the start of EACH period (an account that grew for years is not small any more)
    def per(fn):
        out = {}
        for nm, a_, b_ in PERIODS:
            c_ = close[(close.index >= a_) & (close.index < b_)]; v = fn(c_); out[nm] = (v if isinstance(v, tuple) else (v, None))
        return out
    sm = {}
    for r_ in ('half', 'full', 'same_dir'):
        o = per(lambda c_: small_account(T['base'], c_, r_)); sm[r_] = dict(trades=int(sum(x[1] for x in o.values())), periods={nm: dict(final=round(float(v.iloc[-1] / 100.), 4), dd_pct=round(float((v / v.cummax() - 1).min() * 100), 2)) for nm, (v, _) in o.items()})
    best = max(sm, key=lambda r_: min(sm[r_]['periods'][nm]['final'] / sm['half']['periods'][nm]['final'] for nm, _, _ in PERIODS))
    gain = {nm: round((sm[best]['periods'][nm]['final'] / sm['half']['periods'][nm]['final'] - 1) * 100, 2) for nm, _, _ in PERIODS}
    small = dict(rules=sm, best=best, best_vs_today_pct=gain, passed=bool(best != 'half' and all(g >= 1. for g in gain.values())))
    passed = [k for k, r in rows.items() if r.get('passed')]
    return dict(ok=True, written=WRITTEN, rows=rows, small=small, passed=passed, not_tested=['יותר מהחלטה אחת ביום: אי אפשר לבדוק על סגירות יומיות'],
                gate=f'בשתי התקופות: לפחות {int((EDGE - 1) * 100)}% מעל הבסיס, ירידה מרבית לא גרועה ביותר מ-{DD_PTS:g} נקודות, לא מתחת לבסיס בעלות כפולה, ושכן שגם לא מתחת לבסיס',
                until=str(close.index[-1])[:10])
