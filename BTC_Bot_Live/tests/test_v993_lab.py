"""9.9.3 batch C4 (audit v3 K5, G2 F1-F3): the live lab's promotion gate. Each case first shows the 9.9.2 gate (research_safety.lab
off: LL.SAFE all False), then the fixed one: the DSR with the normal denominator, sr_var measured across trials, no promotion of the
'exec' family, and the effective number of trials beside n_trials."""
import sys, os, tempfile, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import numpy as np, pandas as pd
import lablive as LL
fails = []
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:400]); (None if cond else fails.append(name))
ON = dict(LL.SAFE); OFF = {k: False for k in LL.SAFE}

def skewed(seed=3, T=89):
    """A sparse, positively skewed daily excess with no structure, shaped like the real rules' eligible windows (G2 s13: skew ~3,
    kurtosis ~10, t ~4): the case in which the PSR's skew term lifts the DSR above 0.95."""
    rng = np.random.default_rng(seed); rng.normal(0, .001, T); ex = rng.exponential(.001, T) ** 1.5 * .3
    return ex - ex.mean() + rng.uniform(0., .5) * ex.std()

# ---- 1. the denominator (K5, G2 F1)
ex = skewed(); t = ex.mean() / ex.std() * math.sqrt(len(ex)); sk = float(pd.Series(ex).skew())
d_old = LL.dsr(ex, 388); d_new = LL.dsr(ex, 388, normal=True)
check(f'9.9.2 reproduced: a skewed excess with t {t:.2f} and skew {sk:.1f} gets DSR {d_old:.3f} >= 0.95 from the skew/kurtosis term', t >= 2.4 and d_old >= .95, (t, d_old))
check(f'9.9.3: with the normal denominator the same excess gets {d_new:.3f} < 0.95', d_new < .95, d_new)
g = np.random.default_rng(0).normal(.003, .01, 400)
check('9.9.3: on a normal excess the two denominators agree (within 0.02)', abs(LL.dsr(g, 388) - LL.dsr(g, 388, normal=True)) < .02, (LL.dsr(g, 388), LL.dsr(g, 388, normal=True)))
check('dsr_from(sr, T) equals dsr(normal=True) when sr_var is 1/T', abs(LL.dsr_from(ex.mean() / ex.std(), len(ex), 388) - d_new) < 1e-9)

# ---- 2. the gate end to end in _promote
def lab_with(rules_ex, safe):
    """A Lab on a temp home; the given rules get live records: rule value = twin x cumprod(1 + twin return + excess)."""
    LL.SAFE.clear(); LL.SAFE.update(safe)
    h = tempfile.mkdtemp(); os.makedirs(h + '/state', exist_ok=True); L = LL.Lab(h, cfg=dict(safety=safe))
    n = max(len(e) for e in rules_ex.values()) + 1; days = np.arange(20000, 20000 + n, dtype=np.int64)
    rng = np.random.default_rng(9); rt = rng.normal(.0005, .02, n - 1); tw = 1000 * np.r_[1, np.cumprod(1 + rt)]
    L._twin_series = lambda: (days, tw)
    base = next(r for r in L.reg['rules'] if r['fam'] == 'exec' and r['p'].get('base')); L.reg['exec_base'] = base['id']
    L.live[base['id']] = dict(days=list(days), usd=list(tw), btc=[1.] * n, x=[.5] * n, tr=list(range(n)), S={}, last=0)
    for rid, e in rules_ex.items():
        e = np.r_[np.zeros(n - 1 - len(e)), e]; u = 1000 * np.r_[1, np.cumprod(1 + rt + e)]
        L.live[rid] = dict(days=list(days), usd=list(u), btc=[1.] * n, x=[.5] * n, tr=list(range(n)), S={}, last=0)
    return L
lab0 = LL.Lab(tempfile.mkdtemp())
fol = next(r for r in lab0.reg['rules'] if r['fam'] == 'follow'); exe = next(r for r in lab0.reg['rules'] if r['fam'] == 'exec' and not r['p'].get('base'))
L = lab_with({fol['id']: skewed()}, OFF); L._promote(); r = L.by_id[fol['id']]
check('9.9.2 reproduced: a zero-structure skewed record (90 live days, 30+ trades) becomes "eligible"', r['status'] == 'eligible' and r['live']['dsr'] >= .95, r.get('live'))
L = lab_with({fol['id']: skewed()}, ON); L._promote(); r = L.by_id[fol['id']]
check('9.9.3: the same record stays "testing" (DSR with the normal denominator below 0.95)', r['status'] == 'testing' and r['live']['dsr'] < .95, r.get('live'))
strong = np.random.default_rng(4).normal(.004, .006, 120)
L = lab_with({exe['id']: strong}, OFF); L._promote(); r = L.by_id[exe['id']]
check('9.9.2 reproduced: an execution variant (limit offset/wait) with a strong excess becomes "eligible"', r['status'] == 'eligible', r.get('live'))
L = lab_with({exe['id']: strong, fol['id']: strong}, ON); L._promote(); r = L.by_id[exe['id']]; rf = L.by_id[fol['id']]
check('9.9.3: the execution variant is never promoted (it is an execution setting, not an edge)', r['status'] == 'testing' and 'ביצוע' in (r['live'].get('no_promote') or ''), r.get('live'))
check('9.9.3: a rule outside the exec family with the same strong excess still passes the corrected gate', rf['status'] == 'eligible', rf.get('live'))
r['status'] = 'eligible'; L._promote(); check('9.9.3: an exec rule left "eligible" by 9.9.2 goes back to "testing"', r['status'] == 'testing')

# ---- 3. sr_var across trials and the effective number of trials (G2 F3)
rng = np.random.default_rng(11); others = [r for r in lab0.reg['rules'] if r['fam'] in ('follow', 'grid', 'candle') and r['measure'] == 'usd'][:40]
recs = {r_['id']: rng.normal(0, .01, 400) + rng.normal(0, .004) for r_ in others}            # SRs spread more than 1/T
recs[fol['id']] = np.random.default_rng(5).normal(.0016, .01, 400)
L = lab_with(recs, ON); L._promote(); tr = L.reg.get('trials') or {}; o = L.by_id[fol['id']]['live']
check('9.9.3: sr_var is measured across the rules and is larger than 1/T here', tr.get('sr_var') and tr['sr_var'] > 1 / 400 and tr['rules_with_sr'] >= 40, tr)
check('9.9.3: the rule\'s DSR uses the measured sr_var (lower than with 1/T)', o.get('sr_var') and o.get('dsr_1T') is not None and o['dsr'] < o['dsr_1T'], o)
check('9.9.3: n_eff for 41 independent records is close to their number', tr.get('n_eff') and tr['n_eff'] > 25, tr)
same = {r_['id']: np.random.default_rng(2).normal(0, .01, 120) * (1 + .01 * i) for i, r_ in enumerate(others[:20])}
L = lab_with(same, ON); L._promote(); tr = L.reg.get('trials') or {}
check('9.9.3: n_eff for 20 copies of one excess is about 1', tr.get('n_eff') is not None and tr['n_eff'] < 1.5, tr)
check('9.9.3: the view shows the trials note and the switches', 'n_eff' in (L.view()['trials'] or {}) and L.view()['safety']['dsr_normal'])
LL.SAFE.clear(); LL.SAFE.update(ON)
es = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'engine.py'), encoding='utf-8').read()
check("engine: the lab gets research_safety.lab", "safety=RSF('lab')" in es)
print('passed all' if not fails else f'FAILED {len(fails)}: {fails}')
sys.exit(1 if fails else 0)
