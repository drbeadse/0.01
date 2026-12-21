"""8.3: the bot tests a rule by itself. A rule is data, never code: up to 4 conditions on features known at the daily close, and what the core
does then (a BTC share, or a fraction of V7's own target); on other days it follows V7. The test is the same for every rule and written here
before any rule arrives: daily, the change at the next open, 0.3% per side, judged from 2022 against V7's core in spot.
Pass = ALL of: final value higher; t >= 2.4 on the daily return differences; better in >= 3 of the 5 years 2022-2026; max drawdown not worse
by more than 2 points. 2016-2021 is reported. Note: a rule written by an AI model that has read about bitcoin's past is not blind to 2022+,
so a pass here only lets the rule into shadow; the live record is the real test.
V0.11 stage 1, batch MB1B (X2, enforce.hygiene): test(..., trial=) takes the research run trials.begin_run registered before the test and
records its outcome (passed / failed with the t of 2022+, or ran) under that run's key; the engine registers every rule test of the AI
and of the analyst that way (exploratory: such a rule has no committed PREREG). Without it nothing changes."""
import math
import numpy as np, pandas as pd

FEATS = {'r1': 'תשואה של יום', 'r7': 'תשואה של 7 ימים', 'r30': 'תשואה של 30 יום', 'r90': 'תשואה של 90 יום', 'vol30': 'תנודתיות יומית של 30 יום',
         'ma50': 'מרחק מממוצע 50 יום', 'ma200': 'מרחק מממוצע 200 יום', 'pos90': 'מיקום בטווח של 90 יום (0 עד 1)', 'dd': 'ירידה מהשיא', 'tgt': 'יעד V7 של היום'}
COST = .003


def features(D):
    c = D.c.astype(float); lr = np.log(c).diff(); f = pd.DataFrame(index=D.index)
    for k in (1, 7, 30, 90): f[f'r{k}'] = np.log(c / c.shift(k))
    f['vol30'] = lr.rolling(30).std(); f['ma50'] = c / c.rolling(50).mean() - 1; f['ma200'] = c / c.rolling(200).mean() - 1
    mx = c.rolling(90).max(); mn = c.rolling(90).min(); f['pos90'] = (c - mn) / (mx - mn); f['dd'] = c / c.cummax() - 1
    f = f.shift(1)                                           # known at the previous close, used at today's open
    f['tgt'] = D.target.astype(float).ffill().fillna(0) / 100
    return f


def validate(rule):
    """(ok, error, clean rule)."""
    if not isinstance(rule, dict): return False, 'הכלל אינו אובייקט', None
    w = rule.get('when'); t = rule.get('then') or {}
    if not isinstance(w, list) or not 1 <= len(w) <= 4: return False, 'צריך 1 עד 4 תנאים', None
    cl = []
    for c in w:
        if not isinstance(c, dict) or c.get('f') not in FEATS or c.get('op') not in ('<', '>'): return False, f'תנאי לא תקין: {c}', None
        try: v = float(c.get('v'))
        except Exception: return False, f'ערך לא מספרי: {c}', None
        if not math.isfinite(v): return False, 'ערך לא סופי', None
        cl.append(dict(f=c['f'], op=c['op'], v=v))
    if 'exposure' in t:
        x = float(t['exposure']); th = dict(exposure=min(1., max(0., x)))
    elif 'scale' in t:
        x = float(t['scale']); th = dict(scale=min(1., max(0., x)))
    else: return False, 'חסר then עם exposure או scale', None
    return True, '', dict(name=str(rule.get('name') or '')[:120], when=cl, then=th)


def exposure(rule, F):
    m = pd.Series(True, index=F.index)
    for c in rule['when']: m &= (F[c['f']] < c['v']) if c['op'] == '<' else (F[c['f']] > c['v'])
    m = m.fillna(False)
    x = F.tgt.copy()
    if 'exposure' in rule['then']: x[m] = rule['then']['exposure']
    else: x[m] = F.tgt[m] * rule['then']['scale']
    return x.clip(0, 1), m


def run(D, x, start, end=None):
    idx = D.index[(D.index >= start) & ((D.index <= end) if end is not None else True)]
    o = D.o.astype(float); c = D.c.astype(float); cash, btc, prev, vals = 1000., 0., None, []
    for d in idx:
        p = float(o[d]); v = cash + btc * p; xx = float(x[d])
        if prev is None or abs(xx - prev) > 1e-9:
            dq = xx * v / p - btc; cash -= dq * p + abs(dq * p) * COST; btc += dq; prev = xx
        vals.append(cash + btc * float(c[d]))
    return pd.Series(vals, index=idx)


def test(rule, D, trial=None):
    """The rule against V7's core from 2022 (and 2016-2021 reported). D: V7's daily frame (o, c, target). trial: a trials.Run (V0.11, X2)."""
    if trial is not None:
        out = test(rule, D); A = out.get('2022+') or {}; out['trial'] = trial.info()
        trial.done(('passed' if out.get('passed') else 'failed') if 'passed' in out else 'ran', sr=A.get('t'), n=len(D) if D is not None else None, note=out.get('error'))
        return out
    ok, err, R = validate(rule)
    if not ok: return dict(ok=False, error=err)
    F = features(D); x, m = exposure(R, F); tz = D.index.tz
    ts = lambda s: pd.Timestamp(s, tz=tz) if tz is not None else pd.Timestamp(s)
    out = dict(ok=True, rule=R, days_active_pct=None)
    for per, st, en in (('2022+', '2022-01-01', None), ('2016-2021', '2016-01-01', '2021-12-31')):
        st_, en_ = ts(st), (ts(en) if en else None)
        if not len(D.index[D.index >= st_]): continue
        a = run(D, F.tgt, st_, en_); b = run(D, x, st_, en_)
        diff = (b.pct_change() - a.pct_change()).dropna(); tt = float(diff.mean() / diff.std() * math.sqrt(len(diff))) if diff.std() > 0 else 0.
        yrs = {}
        for y in range(b.index[0].year, b.index[-1].year + 1):
            aa, bb = a[a.index.year == y], b[b.index.year == y]
            if len(aa) > 5: yrs[y] = round(((bb.iloc[-1] / bb.iloc[0]) - (aa.iloc[-1] / aa.iloc[0])) * 100, 2)
        dd = lambda s: round(float((s / s.cummax() - 1).min() * 100), 1)
        mm = m[(m.index >= st_) & ((m.index <= en_) if en_ is not None else True)]
        out[per] = dict(final=round(float(b.iloc[-1]), 1), base=round(float(a.iloc[-1]), 1), dd=dd(b), base_dd=dd(a), t=round(tt, 2), years=yrs, active_pct=round(float(mm.mean()) * 100, 1))
    A = out.get('2022+')
    if A:
        nb = sum(1 for y, v in A['years'].items() if 2022 <= y <= 2026 and v > 0)
        out['verdict'] = dict(final_higher=A['final'] > A['base'], t_ok=A['t'] >= 2.4, years_better=nb, dd_ok=A['dd'] >= A['base_dd'] - 2)
        out['passed'] = bool(out['verdict']['final_higher'] and out['verdict']['t_ok'] and nb >= 3 and out['verdict']['dd_ok'])
    return out


def now(rule, D):
    """9.1: is the rule's condition true today, and the BTC share it implies. For the rule book: a decision far from it is flagged."""
    ok, err, R = validate(rule)
    if not ok or D is None or not len(D): return None
    x, m = exposure(R, features(D)); return dict(active=bool(m.iloc[-1]), exposure=round(float(x.iloc[-1]), 4))


def since(rule, D, start):
    """9.1: the rule against V7's core from the day it entered the rule book (the forward record of the rule)."""
    ok, err, R = validate(rule)
    if not ok or D is None: return None
    F = features(D); x, m = exposure(R, F); st = pd.Timestamp(start, tz=D.index.tz) if D.index.tz is not None else pd.Timestamp(start)
    if len(D.index[D.index >= st]) < 2: return dict(days=int(len(D.index[D.index >= st])))
    a = run(D, F.tgt, st); b = run(D, x, st)
    return dict(days=int(len(a)), final=round(float(b.iloc[-1]), 1), base=round(float(a.iloc[-1]), 1), active_days=int(m[m.index >= st].sum()))
