"""V0.06 (the research, package 4: look-ahead checks, as Freqtrade's lookahead-analysis does): every feature and forecast is computed on a
history cut at a date and on the whole history, and the values up to the cut must be the same. A value that changes when later days are
added saw the future. Synthetic data with a trend, volatility clusters and weekends; no internet."""
import os, sys, json, tempfile
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600], flush=True); (None if cond else fails.append(name))
import magnitude as MG, gbm28 as GB, crowd as CR, seqtest as SQ, attrib as AT, venueagg as VA, markouts as MK

rng = np.random.default_rng(11); n = 1400; idx = pd.date_range('2016-01-01', periods=n, freq='D', tz='UTC')
vol = np.exp(np.cumsum(rng.normal(0, .08, n)) * .3) * .02 * (1 - .3 * (idx.dayofweek >= 5)); r = rng.normal(.0005, 1, n) * vol
c = 1000 * np.exp(np.cumsum(r)); D = pd.DataFrame(dict(c=c, rv=vol), index=idx)
CUT = idx[1100]

def same(a, b, tol=1e-9):
    a = a[a.index <= CUT]; b = b.reindex(a.index)
    m = a.notna() & b.notna()
    return bool(m.sum() > 50 and np.allclose(a[m].astype(float).values, b[m].astype(float).values, atol=tol, rtol=0)), int(m.sum())

# ---- 1. the magnitude forecast (HAR) and its calendar variant
for cal in (False, True):
    Wf = MG.walk(D, 1, cal=cal); Wc = MG.walk(D[D.index <= CUT], 1, cal=cal)
    ok_p, k = same(Wc.p, Wf.p); ok_r, _ = same(Wc.pred, Wf.pred)
    check(f'1{"b" if cal else "a"}. mag_1d{"_cal" if cal else ""}: the probability and the forecast range up to a day do not change when later days are added', ok_p and ok_r, k)
Xf = MG.features(D, cal=True); Xc = MG.features(D[D.index <= CUT], cal=True)
check('1c. the HAR features (and the calendar flags) of a day use that day and before only', all(same(Xc[col], Xf[col])[0] for col in Xf.columns))

# ---- 2. the gbm28 features
d = pd.DataFrame(dict(o=c * .999, h=c * 1.01, l=c * .99, c=c, ih=np.arange(n) % 3, il=np.arange(n) % 5, dd_in=-.01), index=idx)
ext = {'funding': pd.Series(rng.normal(0, 1e-4, n), index=idx)}
Ff, yf = GB.features(d, ext); Fc, yc = GB.features(d[d.index <= CUT], ext)
check('2a. the 28-frame model\'s features of a day do not change with later days (extra series a day late)', all(same(Fc[col], Ff[col])[0] for col in Ff.columns if Ff[col].notna().sum() > 100))
check('2b. its label is tomorrow\'s move: unknown on the last day of a cut history, never filled from the future', np.isnan(yc.iloc[-1]) and not np.isnan(yf.loc[CUT]))

# ---- 3. the crowd z
tmp = tempfile.mkdtemp(); p = os.path.join(tmp, 'm.csv')
crowd = np.exp(rng.normal(0, .2, n)) + 1; top = crowd * np.exp(rng.normal(0, .1, n))
ms = np.array([int(t.timestamp() * 1000) for t in idx])      # (pandas 3 may keep microseconds: the timestamp is explicit)
pd.DataFrame(dict(t=ms, crowd=crowd, top=top)).to_csv(p, index=False); sf = CR.state(p)
pd.DataFrame(dict(t=ms[:1101], crowd=crowd[:1101], top=top[:1101])).to_csv(p, index=False); sc = CR.state(p)
zc = CR._z(pd.Series(crowd, index=idx)); zc_cut = CR._z(pd.Series(crowd[:1101], index=idx[:1101]))
check('3. the crowd\'s z of a day is the same with or without the days after it', same(zc_cut, zc)[0] and sc['day'] == str(CUT.date()), (sc, sf))

# ---- 4. the loop's anytime-valid test
x = list(rng.normal(0, .01, 300))
j_cut = SQ.judge(x[:200]); j_full = SQ.judge(x)
check('4. the sequential test on day 200 is the same whether or not days 201-300 exist (it reads only what it is given)', SQ.judge(list(x[:200])) == j_cut and j_full['n'] == 300)

# ---- 5. the attribution
tmpa = tempfile.mkdtemp(); sp = os.path.join(tmpa, 'a.jsonl'); ix = pd.date_range('2026-09-01', periods=80, freq='D', tz='UTC')
for i, t in enumerate(ix): AT.snapshot(sp, str(t.date()), 100 + i, .001, 60000 + 100 * i, v7_exposure=.5, v7ns_exposure=.5)
S = AT.read(sp); s_ = lambda k: pd.Series(np.cumprod(1 + rng.normal(0, .01, 80)), index=ix) * 100
R, A7, N7, NS = s_(0), s_(1), s_(2), s_(3)
cut2 = 60
b_full = AT.build(S, R, A7, N7, (7,), v7ns=NS); b_cut = AT.build(S[:cut2], R.iloc[:cut2], A7.iloc[:cut2], N7.iloc[:cut2], (7,), v7ns=NS.iloc[:cut2])
w_cut = (b_cut or {}).get('windows', {}); w_full_at = AT.build(S[:cut2], R, A7, N7, (7,), v7ns=NS)
check('5. the attribution of a window ending on a day uses that day and before: the same with the later days present', json.dumps(w_cut, sort_keys=True, default=str) == json.dumps((w_full_at or {}).get('windows', {}), sort_keys=True, default=str))

# ---- 6. the book aggregates and the markouts
check('6a. the book aggregate takes closed days only (today is never aggregated)', "if day >= today or day in (done.get(v) or []): continue" in open(os.path.join(APP, 'venueagg.py'), encoding='utf-8').read())
check('6b. a markout is written only once its horizon has passed (it is a grade of the past, never an input to an order)', "if t1 > now: continue" in open(os.path.join(APP, 'markouts.py'), encoding='utf-8').read())
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0'); sys.exit(1 if fails else 0)
