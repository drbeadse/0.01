"""FW (F), a design study beside the close of batch L2: which promotion rule keeps the program's false promotions at 5% or below at the smallest loss of power?
Synthetic worlds only. Reads research_V0.12 (the world generators l2_c3_*.py, out/L2F.json, out/L2F_pools.csv); writes only into this folder; registers nothing.

  python3 -B study.py run        all stages in order; every unit is a file in ckpt/, so a restart goes on where it stopped and gives the same result
  python3 -B study.py evaluate   only the last stage (results.json, results.csv) from the finished units

Stages: repro (L2.F's rules (0) and (4) on L2.F's own seeds, by the rule engine of this file; the run stops if they differ), bounds (boundaries at the levels
the rules need), tune (null worlds for the boundary factor, worlds for the e-value constants), judge (other worlds), evaluate.

After the check of the study (2026-12-24): repair.py measures what the check found (skewed days, records made at different dates, episodes, a per-order record, 200,000 null
worlds, the thresholds) and holds the rules 3e and 3i (the recommended one); `evaluate` puts its rows and tables into results.json and results.csv. The rules of this file are unchanged. The
cached evaluations are now keyed by the source of the functions they use, not by the whole file (fix/rekey.py moved the old keys after comparing those sources).

Seeds. The replay uses L2.F's own seeds (a replay). Everything else: 24361222 + k + 100 x world-type class (1, 2, 5), stream key (0, cell, 6 w + path), k = 1 null
worlds for tuning, 2 effect worlds for tuning, 3 judging, 4 more null worlds for judging, 5 mean |x| of the correlated families. 2.8's table ends at 20270999 + 900."""
import hashlib, inspect, json, math, multiprocessing as mp, os, sys, time
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'; sys.dont_write_bytecode = True
V12 = '/home/user/0.01/BTC_Bot_Live/research_V0.12'; HERE = os.path.dirname(os.path.abspath(__file__)); CK = os.path.join(HERE, 'ckpt'); sys.path.insert(0, V12)
import numpy as np
from scipy import stats as sst
import l2_c3_null as N, l2_c3_plan as P, l2_c3_stats as S, l2_c3_worlds as W

BATCH = 4100; K_NULL, K_POWER, K_JUDGE, K_MORE, K_MABS = 1, 2, 3, 4, 5
N_NULL, N_POWER, N_JUDGE, N_MORE = 40000, 2000, 8000, 32000; UNIT = 250; WORKERS = 2; BUDGET_H = 6.
REC = P.RECORDS; THR = np.array([1.84, 2.35, 2.35, 2.35, 2.35]); MULT = (0., 1., 1.5)      # effect levels: none, the slot's planned-IR threshold, 1.5 times it (mean over the null's long-run SD)
G = np.array([P.GAMMA[r] for r in REC]); A0 = P.WEALTH * G; SLOT = np.array([P.SLOTS[r]['alpha'] for r in REC]); MONEY = np.array([1, 0, 0, 0, 0], bool)
J = json.load(open(os.path.join(V12, 'out', 'L2F.json'), encoding='utf-8')); ABC = {k: tuple(v) for k, v in J['long_run'].items()}
KF = S.FLOOR_LOOK - 1

# ------------------------------------------------------------------ worlds
def seed(k): return (BATCH, k)
def families():
    """(name, world type(s) of the money record and of the sources, correlation, signs): L2.F's form sqrt(rho) common + sqrt(1 - rho) own, and independence"""
    f = []
    for n in W.ZERO_INFLATED + W.DENSE:
        rh = (0., W.BY[n]['rho']) if 'rho' in W.BY[n] else (0., .3, .6, .9)
        f += [(f'{n}|{r:g}', n, n, r, 1) for r in rh]
    f += [(f'{n}|mirror', n, n, .6, -1) for n in ('SF-V7', 'ZI-57-10', 'iid', 'ar02')]               # the common part enters TWF and CMQ with a minus: dependence that is not positive
    f += [('stress-ar04|0', 'stress-ar04', 'stress-ar04', 0., 1)]                                      # x_t = 0.4 x_{t-1} + noise: outside L2.N's types, at effect 0 only
    return f + [('mix-iid|0', 'ZI-57-10', 'iid', 0., 1), ('mix-ar02|0', 'ZI-57-10', 'ar02', 0., 1)]       # a zero-inflated money record beside dense loss differentials
FAM = {f[0]: f for f in families()}

def paths(f, w, k):
    """(5 x 730 differences at effect 0, the first top-decile volatility day) of world w of a family"""
    _, m, s, rho, sg = FAM[f]
    if m == 'stress-ar04':
        g = W.rng_of(seed(k), W.W_PAR, 8, 0, w); e = g.standard_normal((5, W.T + 50)) * math.sqrt(1 - .16)
        for t in range(1, W.T + 50): e[:, t] += .4 * e[:, t - 1]
        return e[:, 50:], W.vol_day(W.ln_var(g))
    if 'rho' in W.BY[m] and rho > 0:
        g = W.rng_of(seed(k), W.W_ZI, 7, W.BY[m]['cell'], w); vd = W.vol_day(W.ln_var(g)); return W.synthetic(1 + g.integers(1 << 62), 5, rho), vd
    x = [W.world(m if j == 0 else s, 6 * w + j, a=seed(k)) for j in range(6)]; X = np.array([v[0] for v in x[:5]]); vd = x[5][1]
    if rho: sign = np.where(np.arange(5) % 2 == 1, sg, 1.)[:, None]; X = math.sqrt(rho) * sign * x[5][0][None] + math.sqrt(1 - rho) * X
    return X, vd

_MA = {}
def mean_abs(f, j):
    """mean |x| of record j of a family at effect 0: exact for independence and for lib.synthetic's families, else 500 worlds of their own"""
    _, m, s, rho, _ = FAM[f]; n = m if j == 0 else s
    if rho == 0 or 'rho' in W.BY[n]: return W.moments(n)[1]
    if f not in _MA: _MA[f] = None if W.moments(n)[1] is None else float(np.mean([np.abs(paths(f, w, K_MABS)[0]).mean() for w in range(500)]))
    return _MA[f]

def planted(f, X, i):
    """level i of the effect on all five records: x + c |x| (zero-inflated) or x + mu (dense), on the long-run SD of the type at effect 0; NaN where c >= 1"""
    if MULT[i] == 0: return X
    Y = np.empty_like(X)
    for j in range(5):
        n = FAM[f][1 if j == 0 else 2]; mu = MULT[i] * THR[j] * math.sqrt(ABC[n][0] / 365.); m = mean_abs(f, j)
        if m is None: Y[:, j] = X[:, j] + mu
        else: Y[:, j] = X[:, j] + (mu / m) * np.abs(X[:, j]) if mu / m < 1 else np.nan
    return Y

def path_stats(X):
    """t at the 26 looks, S / sqrt(V) at the looks (every normal-mixture t e-process is a function of it) and the day of the harm kill"""
    t = S.look_t(X); s = np.cumsum(X, 1)[:, S.LOOKS - 1]; v = np.cumsum(X * X, 1)[:, S.LOOKS - 1]
    with np.errstate(invalid='ignore', divide='ignore'): q = np.where(v > 0, s / np.sqrt(v), 0.)
    return t, q, S.kill_day(-X)

# ------------------------------------------------------------------ units
def u_pool(c, a, b): d = P.pool_unit(c, a, b); return dict(T=d['T'], E=d['E'], vd=d['volday'])
def u_plan(n, a, b):
    """L2.F's worlds of one record (its seeds), at the two thresholds"""
    r = [W.world(n, w, a=W.A_PLAN) for w in range(a, b)]; X0 = S.dust(np.array([x[0] for x in r])); o = [path_stats(W.plant(n, X0, P.plant_of(n, ir, ABC[n]))) for ir in (0., 1.84, 2.35)]
    return dict(T=np.stack([x[0] for x in o], 1), Q=np.stack([x[1] for x in o], 1), kill=np.stack([x[2] for x in o], 1), vd=np.array([x[1] for x in r]))
def u_null(n, a, b): X = S.dust(np.array([W.world(n, w, a=seed(K_NULL))[0] for w in range(a, b)])); t, q, _ = path_stats(X); return dict(T=t.astype(np.float32), Q=q.astype(np.float32))
def u_fam(f, k, lv, a, b):
    r = [paths(f, w, k) for w in range(a, b)]; X = S.dust(np.array([x[0] for x in r])); n = b - a; T = np.full((n, 5, lv, S.K), np.nan, np.float32); Q = T.copy(); kd = np.full((n, 5, lv), S.NO_DAY, np.int16)
    for i in range(lv):
        Y = planted(f, X, i)
        for j in range(5):
            if np.isnan(Y[0, j]).any(): continue
            T[:, j, i], Q[:, j, i], kd[:, j, i] = path_stats(Y[:, j])
    return dict(T=T, Q=Q, kill=kd, vd=np.array([x[1] for x in r]))
KIND = dict(pool=u_pool, plan=u_plan, null=u_null, fam=u_fam)

def path(u): return os.path.join(CK, u[0] + '.npz')
def work(u):
    t = time.process_time(); d = KIND[u[1]](*u[2]); p = path(u); np.savez(p + '.tmp.npz', cpu=time.process_time() - t, **d); os.replace(p + '.tmp.npz', p); return u[0], time.process_time() - t
def ch(n, k=UNIT): return [(x, min(x + k, n)) for x in range(0, n, k)]
def safe(s): return s.replace('|', '_')
POWER_FAM = [f for f in FAM if f.endswith('|0') and f.split('|')[0] in W.BY]; STRESS = [f for f in FAM if f.startswith('stress')]; MORE = [f for f in FAM if f.endswith('|0') and f not in STRESS]
def units(stage):
    if stage == 'repro': return [(f'pool_{c}_{a:05d}', 'pool', (c, a, b)) for c in range(6) for a, b in ch(4000)] + [(f'plan_{n}_{a:05d}', 'plan', (n, a, b)) for n in W.BY for a, b in ch(2000)]
    if stage == 'tune': return [(f'null_{n}_{a:05d}', 'null', (n, a, b)) for n in W.BY for a, b in ch(N_NULL, 1000)] + [(f'tp_{safe(f)}_{a:05d}', 'fam', (f, K_POWER, 3, a, b)) for f in POWER_FAM for a, b in ch(N_POWER)]
    return [(f'j_{safe(f)}_{a:05d}', 'fam', (f, K_JUDGE, 1 if f in STRESS else 3, a, b)) for f in FAM for a, b in ch(N_JUDGE)] + [(f'm_{safe(f)}_{a:05d}', 'fam', (f, K_MORE, 1, a, b)) for f in MORE for a, b in ch(N_MORE, 500)]

def say(s):
    s = f"{time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())} UTC  {s}"; print(s, flush=True)
    with open(os.path.join(HERE, 'progress.txt'), 'a', encoding='utf-8') as f: f.write(s + '\n')
def cpu_used():
    t = 0.
    for f in os.listdir(CK):
        if f.endswith('.npz') and not f.endswith('.tmp.npz'):
            with np.load(os.path.join(CK, f)) as z: t += float(z['cpu'])
    return t
def run_stage(stage):
    us = units(stage); todo = [u for u in us if not os.path.exists(path(u))]; say(f'{stage}: {len(us)} units, {len(todo)} to do'); c = cpu_used() if todo else 0.; t0 = c
    if todo:
        W.series(); [mean_abs(f, 1) for f in FAM if f not in STRESS] if stage == 'judge' else None
        with mp.get_context('fork').Pool(WORKERS, maxtasksperchild=200) as pool:
            for i, (n, s) in enumerate(pool.imap_unordered(work, todo)):
                c += s
                if c > BUDGET_H * 3600 * .9: pool.terminate(); raise SystemExit('the budget of core-hours is nearly used')
                if i % 100 == 99: say(f'  {stage} {i + 1} of {len(todo)}, {c / 3600:.3f} core-hours in all')
        say(f'{stage} done: {(c - t0) / 3600:.3f} core-hours')
def load(us, keys=('T', 'Q', 'kill', 'vd')):
    z = [np.load(path(u)) for u in us]; return {k: np.concatenate([x[k] for x in z]) for k in keys if k in z[0].files}

# ------------------------------------------------------------------ boundaries at any level: L2.N's own function (D5's draws at D5's recorded seed), kept in bounds.json
BF = os.path.join(HERE, 'bounds.json'); _B = {}
def nominal(a):
    a = round(float(a), 10); k = f'{a:.10f}'
    if not _B and os.path.exists(BF): _B.update(json.load(open(BF, encoding='utf-8')))
    if k not in _B:
        _B[k] = [float(x) if np.isfinite(x) else 1e9 for x in N.nominal_at(S.LOOKS, a)]
        with open(BF + '.tmp', 'w', encoding='utf-8') as f: json.dump(_B, f)
        os.replace(BF + '.tmp', BF)
    return np.array(_B[k])
REG = {round(float(k), 6): np.array(v) for k, v in J['boundaries'].items()}                           # the six levels of L2.N at its final boundaries
def registered(a): return REG[round(a, 6)] if round(a, 6) in REG else nominal(a)

# ------------------------------------------------------------------ the rule engine (written for this study; L2.F's programme() is used nowhere)
def subset(m): return np.array([(m >> j) & 1 for j in range(5)], bool)
def table(levels, bound): return np.array([[bound(a) if a > 0 else np.full(S.K, 1e9) for a in levels(subset(m))] for m in range(32)])
def pools_levels(made, recycle=True):
    """the registered slots: slot alpha x m / (m - r) inside the pool"""
    on = np.array(made, bool)
    def f(done):
        out = np.zeros(5)
        for p in (MONEY, ~MONEY):
            m = int((on & p).sum()); r = int((on & p & done).sum()); out[on & p & ~done] = (SLOT * m / max(m - r, 1) if recycle else SLOT)[on & p & ~done]
        return out
    return f
def split_levels(made, share=A0, how='holm', release=False):
    """the 5% shared over the slots of both pools. how: 'plain' no recycling; 'holm' a promoted record's share goes to every open made record in proportion to
    the shares; 'pools' it stays inside its pool while a made record is open there, HV1-M's share goes to the sources in equal parts, and the sources' share
    goes to HV1-M when no source is open. release: the shares of slots without a record are given out at the start (in proportion)"""
    on = np.array(made, bool); a = np.where(on, share, 0.); a = a * share.sum() / a.sum() if release else a
    def f(done):
        op = on & ~done
        if how == 'plain' or not a[op].sum() > 0: return np.where(op, a, 0.)
        if how == 'holm': return np.where(op, a * a.sum() / a[op].sum(), 0.)
        out = np.zeros(5); s = op & ~MONEY; S0 = a[~MONEY].sum(); M0 = a[0]
        if s.any(): out[s] = (S0 + (0. if op[0] else M0)) / s.sum()
        if op[0]: out[0] = M0 + (0. if s.any() else S0)
        return out
    return f
def lond_levels(made): on = np.array(made, bool); return lambda done: np.where(on & ~done, A0 * (1 + done.sum()), 0.)
def step_levels(made, theta):
    """e-LOND on a step calibrator of the group-sequential p-value: weight theta on the bar without a promotion, 1 - theta on the bar after one"""
    on = np.array(made, bool); a = np.array([theta, theta + 2 * (1 - theta)]); return lambda done: np.where(on & ~done, A0 * a[min(int(done.sum()), 1)], 0.)
def kappa_levels(made, kap): on = np.array(made, bool); return lambda done: np.where(on & ~done, (kap * A0 * (1 + done.sum())) ** (1 / (1 - kap)), 0.)      # the calibrator kap p^(kap - 1)
def elond_bars(): return np.array([-np.log(A0 * (1 + subset(m).sum())) for m in range(32)])

def loge(Q, spec):
    """log e-value at the looks from S / sqrt(V): spec = (list of c with equal weights, one-sided?). One-sided: the half-normal prior on the effect, which
    multiplies the two-sided mixture by 2 T_n(.) and needs no cut at S = 0"""
    n = S.LOOKS.astype(float); out = []
    for c in spec[0]:
        q = np.asarray(Q, float); r2 = q * q / (n + c); e = .5 * np.log(c / (n + c)) - n / 2 * np.log1p(-r2)
        out.append(e + np.log(2 * sst.t.cdf(np.sqrt(n) * np.sign(q) * np.sqrt(r2 / (1 - r2)), n)) if spec[1] else np.where(q > 0, e, -np.inf))
    return out[0] if len(out) == 1 else np.logaddexp.reduce(out, 0) - math.log(len(out))

def programme(T, vd, rule, made, E=None, kill=None):
    """promotions look by look. rule: BT boundaries [promoted set, record, look] or None; now: the set counts at the same look (recycling) or only from the next
    look on (LOND); bars: e-LOND's log bars [set before the look, record] or None; alt: log bars [promoted set, record] at which the e-statistic alone promotes; fb: the futility stop's boundaries (BT when absent). kill given: the full rule, with the harm kill and the futility stop (conditional
    power below 10% from look 13 on, at the record's current level). Returns (promoted, look)"""
    n = len(T); on = np.array(made, bool); done = np.zeros((n, 5), bool); at = np.full((n, 5), S.NONE); dead = ~np.broadcast_to(on, (n, 5)).copy(); bit = 1 << np.arange(5); rec = np.arange(5)[None]; BT = rule['BT']
    for k in range(KF, S.K):
        before = done @ bit; live = ~dead & (S.LOOKS[k] >= vd)[:, None]
        if kill is not None: live &= kill > S.LOOKS[k]
        while True:
            m = done @ bit if rule['now'] else before; b = BT[m[:, None], rec, k]; hit = T[:, :, k] >= b
            if rule.get('alt') is not None: hit |= E[:, :, k] >= rule['alt'][m[:, None], rec]
            new = live & ~done & hit
            if rule.get('bars') is not None: new &= E[:, :, k] >= rule['bars'][before[:, None], rec]
            if not new.any(): break
            done |= new; at[new] = k
            if not rule['now']: break
        if kill is not None and S.FUT_FROM <= k < S.K - 1 and not rule.get('nofut'):
            m = done @ bit if rule['now'] else before; I = S.INFO[k]; FB = rule.get('fb', BT); c = FB[m[:, None], rec, S.K - 1]; dead |= ~done & (T[:, :, k] < FB[m[:, None], rec, k]) & (sst.norm.sf((c - T[:, :, k] / math.sqrt(I)) / math.sqrt(1 - I)) < S.CP_MIN)
    return done, at

def rate(x): x = np.asarray(x, float); return float(x.mean()), float(x.std() / math.sqrt(len(x)))
def score(done, at, eff):
    """error rates with their standard errors, power per group of records with an effect, days to promotion"""
    nul = done & ~eff; tot = done.sum(1); o = {}; o['any_false'], o['any_false_se'] = rate(nul.any(1)); o['fdr'], o['fdr_se'] = rate(nul.sum(1) / np.maximum(tot, 1))
    for g, m in (('money', MONEY), ('source', ~MONEY)):
        e = eff & m
        if e.any():
            o[f'power_{g}'], o[f'power_{g}_se'] = rate(done[:, e].mean(1)); d = S.LOOKS[at[:, e][done[:, e]]]
            if len(d) > 1: o[f'days_{g}'], o[f'days_{g}_se'] = rate(d); o[f'median_day_{g}'] = float(np.median(d))
            for D in (364, 546): o[f'by{D}_{g}'], o[f'by{D}_{g}_se'] = rate((done[:, e] & (S.LOOKS[np.minimum(at[:, e], S.K - 1)] <= D)).mean(1))
    return o

# ------------------------------------------------------------------ stage repro
EVERY = (1, 1, 1, 1, 1)
def reg_rule(made, elond=True, recycle=True, spec=((100.,), False)): return dict(BT=table(pools_levels(made, recycle), registered), now=True, bars=elond_bars() if elond else None, spec=spec if elond else None)
def repro():
    import csv
    run_stage('repro'); us = units('repro'); rows = list(csv.DictReader(open(os.path.join(V12, 'out', 'L2F_pools.csv'), encoding='utf-8'))); worst = 0.; cmpd = 0; keep = {}
    rules = {mk: {'with_elond': reg_rule(m), 'without_elond': reg_rule(m, False), 'without_elond_or_recycling': reg_rule(m, False, False)} for mk, m in P.MADE.items()}
    for c, (kind, rho) in enumerate(P.CELLS):
        d = load([u for u in us if u[1] == 'pool' and u[2][0] == c], ('T', 'E', 'vd'))
        for row in rows:
            if row['dependence'] != kind or float(row['correlation']) != rho: continue
            made = P.MADE[row['made']]; on = np.array(made, bool); sc = np.array(P.SCENARIOS[row['scenario']]); eff = (sc > 0) & on; T = d['T'][:, np.arange(5), sc]; E = d['E'][:, np.arange(5), sc]
            for lab, r in rules[row['made']].items():
                done, _ = programme(T, d['vd'], r, made, E); nul = done & ~eff; o = dict(any_false=nul.any(1).mean(), fdr=(nul.sum(1) / np.maximum(done.sum(1), 1)).mean(), false_in_money_pool=nul[:, 0].mean(), false_in_sources_pool=nul[:, 1:].any(1).mean(), **(dict(promoted_with_an_effect=done[:, eff].mean()) if eff.any() else {}))
                for k, v in o.items(): worst = max(worst, abs(float(row[f'{lab}|{k}']) - v)); cmpd += 1
    out = dict(pool_values_compared=cmpd, pool_largest_difference=float(worst)); w2 = 0.; m2 = 0; tab = {(r['record'], r['world_type']): r for r in J['at_the_thresholds']}
    for n in W.BY:
        d = load([u for u in us if u[1] == 'plan' and u[2][0] == n])
        for j, lv, rec in ((0, 1, 'HV1-M'), (1, 2, 'a source')):
            made = tuple(int(i == j) for i in range(5)); T = np.zeros((len(d['T']), 5, S.K)); Q = T.copy(); kl = np.full((len(T), 5), S.NO_DAY); T[:, j], Q[:, j], kl[:, j] = d['T'][:, lv], d['Q'][:, lv], d['kill'][:, lv]
            for el, key in ((False, 'full_at_ir_null'), (True, 'full_with_elond_at_ir_null')):
                r = reg_rule(made, el); p = programme(T, d['vd'], r, made, loge(Q, r['spec']) if el else None, kl)[0][:, j].mean(); w2 = max(w2, abs(p - tab[(rec, n)][key])); m2 += 1; keep[f'{n}|{rec}|{key}'] = float(p)
    out.update(power_values_compared=m2, power_largest_difference=float(w2), powers=keep, reproduced=bool(worst < 1e-9 and w2 < 1e-9)); say(f"repro: {cmpd} pool values, largest difference {worst:.2e}; {m2} powers, largest difference {w2:.2e}")
    with open(os.path.join(HERE, 'repro.json'), 'w', encoding='utf-8') as f: json.dump(out, f, indent=1)
    if not out['reproduced']: raise SystemExit("L2.F's numbers are not reproduced: stop")
    return out

# ------------------------------------------------------------------ stage tune: constants from worlds that do not judge
TF = os.path.join(HERE, 'tuned.json')
def null_T(n, keys=('T', 'Q')): return load([u for u in units('tune') if u[1] == 'null' and u[2][0] == n], keys)
def levels_of(f): return {round(float(a), 10) for m in range(32) for a in f(subset(m)) if a > 0}
def needed():
    """every level that a rule with calibrated boundaries can use, and the grid of the table 'power by level'"""
    L = {round(x, 10) for x in GRID}
    for made in MADE.values():
        for how in ('plain', 'holm', 'pools'):
            for rel in (False, True): L |= levels_of(split_levels(made, how=how, release=rel))
        L |= {round(float(w * a), 10) for w in HYBRID for m in range(32) for a in split_levels(EVERY)(subset(m)) if a > 0} | levels_of(split_levels(made, share=A0 / A0.sum() * .05)) | levels_of(split_levels(made, share=np.array([.025, 0, .025 / 3, .025 / 3, .025 / 3])))
    return sorted(L, reverse=True)
HYBRID = (.5, .8)                                                                  # the share of a level that stays with the group-sequential test in the hybrid
GRID = (.0025, .00375, .005, .005625, .0075, .01, .0125, .015, .02, .0225, .025, .03, .0375, .045, .05)
MADE = {'every slot': EVERY, 'HV1-M, TWF, TFR': (1, 1, 1, 0, 0), 'HV1-M alone': (1, 0, 0, 0, 0), 'one source alone': (0, 1, 0, 0, 0)}
def calibrate():
    """L2.N's rule at the new levels: per level the smallest factor >= 1 at which the bare test (26 looks, no floor, no stop) passes in at most alpha of the null worlds
    of the worst type, here over all 14 types (the dense ones decide too) and 40,000 worlds per type; a smaller level never gets a lower boundary"""
    T0 = {n: null_T(n, ('T',))['T'].astype(float) for n in W.BY}; out = {}; prev = None
    for a in needed():
        b = nominal(a); m = {n: (T0[n] / b[None]).max(1) for n in T0}; k = int(math.floor(a * N_NULL + 1e-9)); fac = {n: max(1., (math.floor(np.sort(m[n])[::-1][k] * 1e6) + 1) / 1e6) if (m[n] >= 1).mean() > a else 1. for n in m}
        f = max(fac.values()); f10 = max(fac[n] for n in W.ZERO_INFLATED)
        if prev is not None and (f * b < prev).any(): f = float(np.ceil((prev / b).max() * 1e6) / 1e6)
        prev = f * b; out[f'{a:.10f}'] = dict(level=a, factor=f, factor_ten_deciding_types=f10, worst=max(fac, key=fac.get), last_boundary=float(prev[-1]), pass_rate_at_factor_1={n: float((m[n] >= 1).mean()) for n in m}, known_variance_mde80=float(S.brentq(lambda ir: S.known_power(ir, prev_z(a, f))[-1] - .8, .1, 8., xtol=1e-4)))
    return out
def prev_z(a, f): return S.ld_bounds(S.INFO, a) * f                                                # the z boundaries of the level, times the same factor (planning figure)
def e_tail(spec):
    """the e-statistic's simulated bars: entry k is the log bar that at most k of the 40,000 null worlds of the worst type reach at a look from day 196 on"""
    m = np.array([np.sort(loge(null_T(n, ('Q',))['Q'][:, None, :], spec)[:, 0, KF:].max(1))[::-1][:2600] for n in W.BY]); return (m.max(0) + 1e-9).tolist()
def e_bar(tail, a): return tail[int(math.floor(a * N_NULL + 1e-9))]
def e_table(levels, tail, w=1.): return np.array([[e_bar(tail, w * a) if a > 0 else 1e9 for a in levels(subset(m))] for m in range(32)])
def e_rule(made, tail, C, w, spec):
    """the shares and the recycling of rule 3c with another test per record: the e-statistic at its simulated bar with the share 1 - w of the level, the
    group-sequential test with the share w (w = 0: the e-statistic alone)"""
    L = split_levels(made); return dict(BT=table(lambda d: w * L(d), C) if w else np.full((32, 5, S.K), 1e9), alt=e_table(L, tail, 1 - w), fb=table(L, C), now=True, spec=spec)
C_GRID = (5., 10., 20., 30., 50., 70., 100., 150., 200., 300., 500., 1000.); MIXES = ((50., 200.), (25., 100., 400.), (10., 100., 1000.), (30., 100., 300.))
KAPPAS = (.02, .05, .1, .2, .3); THETAS = (.5, .6, .7, .8, .9, 1.)
def one(d, j, i, rule):
    """power of record j alone (the others not made) at effect level i, the full rule"""
    T = d['T'][:, :, i].astype(float); E = loge(d['Q'][:, :, i], rule['spec']) if rule.get('bars') is not None else None; return programme(T, d['vd'], rule, tuple(int(x == j) for x in range(5)), E, d['kill'][:, :, i])[0][:, j].mean()
def tune():
    run_stage('tune'); say('tune: boundaries and their factor'); cal = calibrate(); D = {f: load([u for u in units('tune') if u[1] == 'fam' and u[2][0] == f]) for f in POWER_FAM}; out = dict(calibration=cal, e_value={}, calibrator={})
    say('tune: constants of the e-values'); mean_power = lambda mk: float(np.mean([one(D[f], j, i, mk(j)) for f in D for j in (0, 1) for i in (1, 2)]))
    for side in (False, True):
        for sp in [(c,) for c in C_GRID] + list(MIXES): out['e_value'][f"{'one-sided' if side else 'registered form'}|{'+'.join(f'{c:g}' for c in sp)}"] = mean_power(lambda j: reg_rule(tuple(int(x == j) for x in range(5)), spec=(sp, side)))
    sc = ((1, 0, 0, 0, 0), (0, 1, 0, 0, 0), EVERY)
    def many(rule):
        r = []
        for f in D:
            for i in (1, 2):
                for s in sc: T = D[f]['T'][:, np.arange(5), np.array(s) * i].astype(float); d, _ = programme(T, D[f]['vd'], rule, EVERY, loge(D[f]['Q'][:, np.arange(5), np.array(s) * i], rule['spec']) if rule.get('alt') is not None else None, D[f]['kill'][:, np.arange(5), np.array(s) * i]); r.append(d[:, np.array(s, bool)].mean())
        return float(np.mean(r))
    for k in KAPPAS: out['calibrator'][f'kappa|{k:g}'] = many(dict(BT=table(kappa_levels(EVERY, k), nominal), now=False))
    for t in THETAS: out['calibrator'][f'theta|{t:g}'] = many(dict(BT=table(step_levels(EVERY, t), nominal), now=False))
    t1 = (max(C_GRID, key=lambda c: out['e_value'][f'one-sided|{c:g}']),); out['e_tail'] = e_tail((t1, True)); CB = lambda a: cal[f'{round(float(a), 10):.10f}']['factor'] * nominal(a)
    for w in (0.,) + HYBRID: out['calibrator'][f'hybrid|{w:g}'] = many(e_rule(EVERY, out['e_tail'], CB, w, (t1, True)))
    out['calibrator']['3c for comparison'] = many(dict(BT=table(split_levels(EVERY), CB), now=True))
    best = lambda d, pre, pred=lambda k: True: max((k for k in d if k.startswith(pre) and pred(k)), key=d.get)
    e = out['e_value']; c = out['calibrator']; out['chosen'] = dict(c=float(best(e, 'registered form', lambda k: '+' not in k).split('|')[1]), mixture=[float(x) for x in best(e, 'registered form', lambda k: '+' in k).split('|')[1].split('+')], one_sided=[float(x) for x in t1], hybrid=float(max(HYBRID, key=lambda w: c[f'hybrid|{w:g}'])), kappa=float(best(c, 'kappa').split('|')[1]), theta_below_1=float(best(c, 'theta', lambda k: k != 'theta|1').split('|')[1]))
    with open(TF + '.tmp', 'w', encoding='utf-8') as f: json.dump(out, f, indent=1)
    os.replace(TF + '.tmp', TF); say(f"tune: chosen {out['chosen']}"); return out

# ------------------------------------------------------------------ stage evaluate
def rules(tn, made=EVERY, reduced=False):
    ch_ = tn['chosen']; cal = {float(k): v['factor'] * nominal(float(k)) for k, v in tn['calibration'].items()}; C = lambda a: cal[round(float(a), 10)]; nolevel = dict(BT=np.full((32, 5, S.K), -1e9), fb=table(pools_levels(made), registered), now=True, bars=elond_bars()); one_ = (tuple(ch_['one_sided']), True)
    r = {'0 registered: pools + e-LOND, c 100': reg_rule(made), '4 two pools, no program rule': reg_rule(made, False), '3b split + recycling (Holm), nominal boundaries': dict(BT=table(split_levels(made), nominal), now=True), '3c split + recycling (Holm), calibrated boundaries': dict(BT=table(split_levels(made), C), now=True)}
    if reduced: r['5b split over the made records + recycling, calibrated'] = dict(BT=table(split_levels(made, release=True), C), now=True); return r
    r.update({'1a pools + e-LOND, c tuned': reg_rule(made, spec=((ch_['c'],), False)), '1b pools + e-LOND, mixture over c': reg_rule(made, spec=(tuple(ch_['mixture']), False)), '1c pools + e-LOND, one-sided e-value tuned': reg_rule(made, spec=(tuple(ch_['one_sided']), True)), '1d e-LOND alone, one-sided e-value tuned': dict(nolevel, spec=(tuple(ch_['one_sided']), True)),
              '2a e-LOND, e = 1/level at a crossing (= plain split)': dict(BT=table(split_levels(made, how='plain'), nominal), now=True), f"2b e-LOND, calibrator kappa {ch_['kappa']:g}": dict(BT=table(kappa_levels(made, ch_['kappa']), nominal), now=False), f"2c e-LOND, two-step e-value, theta {ch_['theta_below_1']:g}": dict(BT=table(step_levels(made, ch_['theta_below_1']), nominal), now=False),
              '3a LOND on group-sequential p-values': dict(BT=table(lond_levels(made), nominal), now=False), '3d split + recycling inside the pools first, calibrated': dict(BT=table(split_levels(made, how='pools'), C), now=True), '5a as 3c without the reserve for later files': dict(BT=table(split_levels(made, share=A0 / A0.sum() * .05), C), now=True),
              '6a shares of 3c, test = one-sided e-statistic at its simulated bar': e_rule(made, tn['e_tail'], C, 0., one_), f"6b shares of 3c, {ch_['hybrid']:g} to the group-sequential test, the rest to the e-statistic": e_rule(made, tn['e_tail'], C, ch_['hybrid'], one_),
              '7 as 3c, without the futility stop': dict(BT=table(split_levels(made), C), now=True, nofut=True),
              '5c half to HV1-M, half to TFR, CMQ, TFB, no TWF, calibrated': dict(BT=table(split_levels(made, share=np.array([.025, 0, .025 / 3, .025 / 3, .025 / 3])), C), now=True)})
    return r
SCEN = {'none': (0, 0, 0, 0, 0), 'HV1-M': (1, 0, 0, 0, 0), 'one source': (0, 0, 1, 0, 0), 'HV1-M and two sources': (1, 1, 1, 0, 0), 'three sources': (0, 1, 1, 1, 0), 'all but one source': (1, 1, 1, 1, 0), 'every source': (0, 1, 1, 1, 1), 'every record': EVERY}
def ev_key():
    src = (families, paths, mean_abs, planted, path_stats, u_fam, load, nominal, registered, subset, table, pools_levels, split_levels, lond_levels, step_levels, kappa_levels, elond_bars, loge, programme, rate, score, reg_rule, e_bar, e_table, e_rule, one, rules)
    return hashlib.sha256((''.join(inspect.getsource(f) for f in src) + repr((SCEN, MULT, THR.tolist(), A0.tolist(), SLOT.tolist(), GRID, MADE, KF)) + open(TF, encoding='utf-8').read()).encode()).hexdigest()
def ev_family(f):
    p = os.path.join(CK, f'ev_{safe(f)}.json'); key = ev_key()
    if os.path.exists(p):
        x = json.load(open(p, encoding='utf-8'))
        if x['key'] == key: return x['rows'], x['levels']
    t0 = time.process_time(); tn = json.load(open(TF, encoding='utf-8')); us = units('judge'); d = load([u for u in us if u[2][0] == f and u[2][1] == K_JUDGE]); more = [u for u in us if u[2][0] == f and u[2][1] == K_MORE]; mo = load(more) if more else None; out = []
    for mk, made in MADE.items():
        if mk != 'every slot' and not (f in POWER_FAM or f.endswith('|0.6')): continue
        on = np.array(made, bool)
        for rn, r in rules(tn, made, mk != 'every slot').items():
            for sn, s in SCEN.items():
                s = np.array(s); eff = s.astype(bool)
                if (eff & ~on).any() or (f in STRESS and sn != 'none') or (mk != 'every slot' and sn not in ('none', 'HV1-M', 'one source', 'HV1-M and two sources')): continue
                if mk == 'one source alone': s = np.array((0, 1, 0, 0, 0)) if sn == 'one source' else s; eff = s.astype(bool)
                for i in ((0,) if sn == 'none' else (1, 2)):
                    ix = s * i; T = d['T'][:, np.arange(5), ix].astype(float); Q = d['Q'][:, np.arange(5), ix]; kl = d['kill'][:, np.arange(5), ix]; vd = d['vd']
                    if sn == 'none' and mo is not None: T = np.concatenate([T, mo['T'][:, :, 0]]); Q = np.concatenate([Q, mo['Q'][:, :, 0]]); kl = np.concatenate([kl, mo['kill'][:, :, 0]]); vd = np.concatenate([vd, mo['vd']])
                    E = loge(Q, r['spec']) if r.get('spec') is not None else None
                    for full in (False, True): dn, at = programme(T, vd, r, made, E, kl if full else None); out.append(dict(family=f, made=mk, rule=rn, real=sn, effect=MULT[i], stops=full, worlds=len(T), **score(dn, at, eff)))
    lev = []
    if f in POWER_FAM:                                                             # one record alone at a fixed level: the price of a level, calibrated boundaries
        cal = {float(k): v['factor'] * nominal(float(k)) for k, v in tn['calibration'].items()}
        for a in GRID:
            r = dict(BT=np.broadcast_to(cal[round(a, 10)], (32, 5, S.K)), now=True)
            for j in (0, 1): lev += [dict(family=f, level=a, record=('HV1-M', 'a source')[j], effect=MULT[i], power=float(one(d, j, i, r))) for i in (1, 2)]
    with open(p + '.tmp', 'w', encoding='utf-8') as g: json.dump(dict(key=key, cpu=time.process_time() - t0, rows=out, levels=lev), g)
    os.replace(p + '.tmp', p); return out, lev

def group(f): n = f.split('|')[0]; return 'stress' if n.startswith('stress') else 'mix' if n.startswith('mix') else 'dense' if n in W.DENSE else 'deciding' if n in W.BY else 'outside'      # outside: repair.py's worlds of skewed or autocorrelated days
def crossings(tn):
    """how often an e-value reaches e-LOND's first bars under the null at any look from day 196 on, against the most it may (1 / bar), per type"""
    out = []; ch_ = tn['chosen']; sp = {'registered, c 100': ((100.,), False), f"c {ch_['c']:g}": ((ch_['c'],), False), 'one-sided, tuned': (tuple(ch_['one_sided']), True)}
    for n in W.BY:
        q = null_T(n, ('Q',))['Q'][:, None, :]
        for k, s in sp.items():
            m = loge(q, s)[:, 0, KF:].max(1)
            for b in (A0[0], A0[1]): p, e = rate(m >= -math.log(b)); out.append(dict(type=n, e_value=k, bar=1 / b, allowed=float(b), rate=p, se=e))
    return out

# ------------------------------------------------------------------ the engine checked by a plain second implementation; the rules on L2.F's own 96 settings
def slow(T, vd, kill, level_fn, bound, now, bars, E, full):
    """one world, no tables and no vector code"""
    done = set(); at = {}; dead = set(); L = S.LOOKS
    for k in range(6, 26):
        before = set(done)
        while L[k] >= vd:
            lev = level_fn(np.array([j in (done if now else before) for j in range(5)])); new = []
            for j in range(5):
                if j in done or j in dead or (full and kill[j] <= L[k]) or lev[j] <= 0 or T[j, k] < bound(lev[j])[k]: continue
                if bars and E[j, k] < math.log(1 / (.05 * G[j] * (len(before) + 1))) - 1e-12: continue
                new.append(j)
            for j in new: done.add(j); at[j] = k
            if not new or not now: break
        if full and 12 <= k < 25:
            lev = level_fn(np.array([j in (done if now else before) for j in range(5)])); I = L[k] / 728
            for j in range(5):
                if j not in done and lev[j] > 0 and T[j, k] < bound(lev[j])[k] and 1 - sst.norm.cdf((bound(lev[j])[25] - T[j, k] / math.sqrt(I)) / math.sqrt(1 - I)) < .10: dead.add(j)
    return done, at
def check():
    tn = json.load(open(TF, encoding='utf-8')); cal = {round(float(k), 10): v['factor'] * nominal(float(k)) for k, v in tn['calibration'].items()}; C = lambda a: cal[round(float(a), 10)]; bad = n = prom = 0; R = rules(tn)
    for f in ('iid|0', 'ZI-57-10|0', 'SF-V7|0', 'ar02|0'):
        d = load([u for u in units('tune') if u[1] == 'fam' and u[2][0] == f][:2])
        for sc in ((0, 0, 0, 0, 0), (1, 0, 1, 1, 0), (2, 2, 2, 2, 2)):
            T = d['T'][:, np.arange(5), np.array(sc)].astype(float); E = loge(d['Q'][:, np.arange(5), np.array(sc)], ((100.,), False)); kl = d['kill'][:, np.arange(5), np.array(sc)]
            for name, lf, bd, now, br in ((RN['reg'], pools_levels(EVERY), registered, True, True), (RN['pools'], pools_levels(EVERY), registered, True, False), (RN['holm'], split_levels(EVERY), C, True, False), (RN['lond'], lond_levels(EVERY), nominal, False, False)):
                for full in (True, False):
                    dn, at = programme(T, d['vd'], R[name], EVERY, E, kl if full else None)
                    for w in range(0, len(T), 5): s, a = slow(T[w], d['vd'][w], kl[w], lf, bd, now, br, E[w], full); n += 1; prom += len(s); bad += set(np.flatnonzero(dn[w])) != s or any(at[w, j] != a[j] for j in s)
    say(f'check: {n} worlds by the plain implementation, {prom} promotions, {bad} differ'); return dict(worlds=n, promotions=prom, differ=int(bad))
RN = dict(reg='0 registered: pools + e-LOND, c 100', pools='4 two pools, no program rule', holm='3c split + recycling (Holm), calibrated boundaries', lond='3a LOND on group-sequential p-values')
def l2f_settings(tn):
    """rules (0), (4), (3c) and (3a) on L2.F's own 24,000 worlds and 96 settings (its scale: IR 3 of the marginal SD; no stop), as in out/L2F_pools.csv"""
    out = {}
    for c, (kind, rho) in enumerate(P.CELLS):
        d = load([u for u in units('repro') if u[1] == 'pool' and u[2][0] == c], ('T', 'E', 'vd'))
        for mk, made in P.MADE.items():
            R = rules(tn, made) if mk == 'every slot' else None; on = np.array(made, bool)
            for key, name in RN.items():
                r = R[name] if R else {'reg': lambda: reg_rule(made), 'pools': lambda: reg_rule(made, False), 'holm': lambda: dict(BT=table(split_levels(made), lambda a: tn['calibration'][f'{round(float(a), 10):.10f}']['factor'] * nominal(a)), now=True), 'lond': lambda: dict(BT=table(lond_levels(made), nominal), now=False)}[key]()
                for sk, s in P.SCENARIOS.items():
                    s = np.array(s); eff = s.astype(bool) & on
                    if mk != 'every slot' and (s.astype(bool) & ~on).any(): continue
                    dn, at = programme(d['T'][:, np.arange(5), s], d['vd'], r, made, d['E'][:, np.arange(5), s]); x = score(dn, at, eff); o = out.setdefault(name, dict(settings=0, any_false=(0., ''), fdr=(0., ''), power={})); o['settings'] += 1
                    for k in ('any_false', 'fdr'): o[k] = max(o[k], (x[k], f'{kind} {rho:g}, {mk}, {sk}'))
                    if eff.any(): o['power'].setdefault(sk, []).append(float(dn[:, eff].mean()))
    for o in out.values(): o['power'] = {k: dict(mean=float(np.mean(v)), lowest=min(v), highest=max(v)) for k, v in o['power'].items()}
    return out

def evaluate(rp):
    import csv
    say('evaluate: the rules on the judging worlds'); W.series()
    with mp.get_context('fork').Pool(WORKERS) as pool: res = pool.map(ev_family, list(FAM), chunksize=1)
    rp_ = os.path.join(HERE, 'repair.json'); fix = json.load(open(rp_, encoding='utf-8')) if os.path.exists(rp_) else dict(rows=[])
    rows = [r for x in res for r in x[0]] + fix.pop('rows'); lev = [r for x in res for r in x[1]]; tn = json.load(open(TF, encoding='utf-8')); names = list(dict.fromkeys(r['rule'] for r in rows)); summ = {}
    cols = list(dict.fromkeys(k for r in rows for k in r))
    with open(os.path.join(HERE, 'results.csv'), 'w', newline='', encoding='utf-8') as f: w = csv.DictWriter(f, cols); w.writeheader(); w.writerows([{k: (f'{v:.6g}' if isinstance(v, float) else v) for k, v in r.items()} for r in rows])
    def top(rs, k):
        if not rs: return None
        r = max(rs, key=lambda x: x[k]); return dict(rate=r[k], se=r[k + '_se'], family=r['family'], real=r['real'], effect=r['effect'], worlds=r['worlds'])
    def avg(rs, k):
        rs = [r for r in rs if r.get(k) is not None]
        return None if not rs else dict(mean=float(np.mean([r[k] for r in rs])), se=float(np.sqrt(np.sum([r[k + '_se'] ** 2 for r in rs])) / len(rs)), lowest=float(min(r[k] for r in rs)), highest=float(max(r[k] for r in rs)), families=len(rs))
    for mk in MADE:
        for n in names:
            rs = [r for r in rows if r['rule'] == n and r['made'] == mk]
            if not rs: continue
            e = [r for r in rs if not r['stops'] and group(r['family']) not in ('stress', 'outside')]; o_ = [r for r in rs if not r['stops'] and group(r['family']) == 'stress']; g = lambda q, c: [r for r in e if group(r['family']) == q and c(r)]; nul = lambda r: r['real'] == 'none'; oth = lambda r: r['real'] != 'none'; o = dict(errors={}, power={})
            for q in ('deciding', 'dense', 'mix'): o['errors'][q] = dict(none_any_false=top(g(q, nul), 'any_false'), some_any_false=top(g(q, oth), 'any_false'), fdr=top(g(q, lambda r: True), 'fdr'))
            o['errors']['stress'] = top(o_, 'any_false'); o['errors']['settings'] = len(e); o['errors']['settings_any_false_above_0.05'] = sum(r['any_false'] > .05 for r in e); o['errors']['settings_fdr_above_0.05'] = sum(r['fdr'] > .05 for r in e)
            for q in ('deciding', 'dense'):
                for sn in SCEN:
                    for i in (1., 1.5):
                        x = [r for r in rs if r['stops'] and r['real'] == sn and r['effect'] == i and r['family'] in POWER_FAM and group(r['family']) == q]; o['power'][f'{q}|{sn}|{i:g}'] = {k: avg(x, k) for k in ('power_money', 'power_source', 'days_money', 'days_source', 'by364_money', 'by364_source', 'by546_money', 'by546_source') if avg(x, k)}
            o['outside_the_fourteen_types'] = {r['family']: {k: r[k] for k in ('any_false', 'any_false_se', 'worlds')} | {'with_the_stops': next(q['any_false'] for q in rs if q['stops'] and q['family'] == r['family'] and q['real'] == 'none')} for r in rs if not r['stops'] and r['real'] == 'none' and group(r['family']) == 'outside'}
            o['power'] = {k: v for k, v in o['power'].items() if v}; summ[f'{mk}|{n}'] = o
    lv = {}
    for a in GRID:
        for rc in ('HV1-M', 'a source'):
            for i in (1., 1.5):
                for q in ('deciding', 'dense'): lv[f'{a:g}|{rc}|{i:g}|{q}'] = float(np.mean([r['power'] for r in lev if r['level'] == a and r['record'] == rc and r['effect'] == i and group(r['family']) == q]))
    ev_cpu = sum(json.load(open(os.path.join(CK, f'ev_{safe(f)}.json'), encoding='utf-8'))['cpu'] for f in FAM)
    with open(os.path.join(HERE, 'results.json'), 'w', encoding='utf-8') as f:
        json.dump(dict(what='FW (F), a design study on synthetic worlds; not part of L2, nothing registered', files={k: J['files'][k] for k in ('l2_c3_stats.py', 'l2_c3_worlds.py', 'l2_c3_null.py', 'l2_c3_plan.py')}, seeds=dict(base=W.table_seed(seed(0), 0), stages=dict(null=K_NULL, power=K_POWER, judge=K_JUDGE, more=K_MORE, mean_abs=K_MABS)), worlds=dict(tune_null=N_NULL, tune_power=N_POWER, judge=N_JUDGE, more_null=N_MORE), families=list(FAM), thresholds=dict(zip(REC, THR.tolist())), core_hours=(cpu_used() + ev_cpu) / 3600,
                       repro={k: v for k, v in rp.items() if k != 'powers'}, tuned=tn, summary=summ, power_by_level=lv, crossings=crossings(tn), engine_check=check(), l2f_settings=l2f_settings(tn), level_conditions_hold_for_a_fixed_set_of_made_records=monotone(), repair=fix), f, indent=1)
    say(f'evaluate done: {len(rows)} rows, {(cpu_used() + ev_cpu) / 3600:.2f} core-hours in all'); return summ

def monotone():
    """the condition of the graphical procedure (Bretz et al. 2009; Maurer-Bretz 2013): the level of an open record never falls when another one is promoted, and the
    levels of the open records never sum above the budget; checked over every subset, for each set of made records. The set is FIXED here. When a record is made after a
    promotion the condition fails for 'the shares of all made records' (repair.late_arithmetic: up to 6.94%), so the rule needs a set that is closed before the first promotion"""
    ok = {}
    for mk, made in MADE.items():
        for how in ('holm', 'pools'):
            L = split_levels(made, how=how); r = True
            for m in range(32):
                a = L(subset(m)); r &= bool(a.sum() <= A0.sum() + 1e-12)
                for j in range(5):
                    if not subset(m)[j]: b = L(subset(m | 1 << j)); op = ~subset(m | 1 << j); r &= bool((b[op] >= a[op] - 1e-12).all())
            ok[f'{mk}|{how}'] = r
    return ok

if __name__ == '__main__':
    os.makedirs(CK, exist_ok=True); os.nice(max(0, 15 - os.nice(0))); m = sys.argv[1] if len(sys.argv) > 1 else ''
    bad = [k for k in ('l2_c3_stats.py', 'l2_c3_worlds.py', 'l2_c3_null.py', 'l2_c3_plan.py') if hashlib.sha256(open(os.path.join(V12, k), 'rb').read()).hexdigest() != J['files'][k]]
    if bad: raise SystemExit(f'{bad} are not the files that wrote out/L2F.json')
    if m == 'repro': repro()
    elif m == 'tune': tune()
    elif m == 'check': check()
    elif m == 'evaluate': evaluate(json.load(open(os.path.join(HERE, 'repro.json'), encoding='utf-8')))
    elif m == 'run':
        rp = repro()
        if not os.path.exists(TF): tune()
        run_stage('judge'); evaluate(rp)
    else: print(__doc__)
