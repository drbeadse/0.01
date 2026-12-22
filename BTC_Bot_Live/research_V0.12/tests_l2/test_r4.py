"""Batch L2, sub-batch R4 (PREREG-2 section 3): engine and harvest repairs. The acceptance tests of L2-14 (two named minimum-order rules,
min10 and cexmin, and A2 reproduced with them), L2-15 (bench(capital, start) per window and the capped-account construction), L2-21 (the
one flow-neutral sleeve return and the matched twin on the same base), L2-22 (lib.r3_gate with registry.r3_remark's arithmetic from the
snapshot) and L2-23 (the harvest port with rest memory), each as the L2.1 table writes it, and the four-resolution tests of the
time-indexed functions these items add (L2-19; run by test_l2_19's meta-check too).

L2-23 also documents two differences between the port and hvgate.step(rest=...) that L2-23's list of four excluded cases does not name
(both from hvgate.step's own code): E1, after a fill hvgate.step places the next level one step later (the port's next level, set at the
close of the fill bar, rests from the next bar, as section 7 element 3 writes); E2, hvgate.step sizes a lot at the step's own close also
when no sell happened in the step (lots open, close moved), where the port sizes at the close of b-1. L2-23b's equality runs on bars
that avoid these two as well, L2-23c gives each its own fixture, and L2-23h shows that on unconstrained bars E2 is the first divergence on
every path (an amendment of L2-23's wording is proposed to the owner; nothing here edits PREREG.md).

Run: python3 -I tests_l2/test_r4.py [L2-14 L2-15 L2-21 L2-22 L2-23]   (from research_V0.12; no network, no git).
* The engine checks of L2-14 and L2-15 run the engine on the cached inputs that l2_engine_inputs.py builds once (a check whose inputs are
  missing is DEFERRED). Every engine path stops at the end of S2 (lib_engine's end hook) and only days up to 2025-12-08 are compared,
  so no S3 outcome is read. Identity checks on stored V0.11 artefacts print booleans, counts and maximum differences only (section 3,
  'Rules'); no return, score or test statistic of market data is printed.
* Synthetic fixtures draw from the seed table of 2.8: batch L2 (b = 1), a = the item's number: seed 20261222 + 1000 + a (L2-21: 21,
  L2-22: 22, L2-23: 23), one SeedSequence child per fixture.
Development results go to cache/dev/tests_l2/test_r4.json; temporary files to cache/tmp/tests_l2/r4/."""
import sys; sys.dont_write_bytecode = True       # no __pycache__ in the research folder
import ast, contextlib, json, math, os, pickle, shutil, textwrap, time, warnings
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from l2t import *          # noqa: F401,F403  (lib, np, pd, Results, four_units, ...)
import l2t
import lib

TMP4 = os.path.join(l2t.TMPD, 'r4')
S2_END = '2025-12-08'
V011_CACHE = os.path.join(l2t.V011, 'cache')
R3_FILE = os.path.join(l2t.ROOT, 'research_8.1', 'r3.json')

def seed_of(item): return 20261222 + 1000 * 1 + int(item)          # PREREG-2 2.8: b = 1 (L2), a = the item's number
def rng_of(item, k): return np.random.default_rng(np.random.SeedSequence(seed_of(item), spawn_key=(int(k),)))

def TS(x, unit, tz='UTC'):
    t = pd.Timestamp(x).as_unit(unit)
    return t.tz_localize(tz) if tz else t

def fresh(name):
    d = os.path.join(TMP4, name); shutil.rmtree(d, ignore_errors=True); os.makedirs(d); return d

@contextlib.contextmanager
def patched(obj, name, value):
    old = getattr(obj, name); setattr(obj, name, value)
    try: yield
    finally: setattr(obj, name, old)

def LE():
    import lib_engine
    return lib_engine

def engine_ready():
    return all(os.path.exists(os.path.join(lib.CACHE, f)) for f in ('I.pkl', 'F.pkl', 'trips.pkl', 'funding_binance.csv')) and l2t.snapshot_ready('store')

def rel(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    return float(np.nanmax(np.abs(a - b) / np.maximum(np.abs(b), 1e-300))) if len(a) else 0.

def ledger_cut(Lg, end=S2_END):
    """an engine ledger's rows up to the last bar of engine day `end` (the bar stamped end + 1 day 00:00)"""
    z = lib.T(end) + pd.Timedelta(days=1)
    return Lg[pd.DatetimeIndex(Lg.time) <= z].reset_index(drop=True)


# ===================================================================================================================== L2-14
def t_l2_14(R):
    E = LE()
    def a():
        X = E.min_rule_X
        ok = (X(85., 'min10') == dict(minabs=10., minbtc=0.) and X(85., 'cexmin') == dict(minabs=10., minbtc=.00026)
              and X(1000., 'fixed') == X(1000., 'min10') and X(85., 'price') == X(85., 'cexmin')
              and E.min_rule_name(85.) == 'cexmin' and E.min_rule_name(250.) == 'cexmin' and E.min_rule_name(1000.) == 'min10')
        try: X(85., 'fixedlot'); raised = False
        except ValueError: raised = True
        src = open(os.path.join(lib.HERE, 'lib_engine.py'), encoding='utf-8').read()
        cmt = 'V0.12 fix (L2-14; V0.11 deviation D-B10-24' in src
        return ok and raised and cmt, (f'min10 {X(85., "min10")}, cexmin {X(85., "cexmin")}; V0.11 names: fixed -> {E.min_rule_name(85., "fixed")}, '
                                       f'price -> {E.min_rule_name(85., "price")}; auto: 85 USD {E.min_rule_name(85.)}, 250 USD {E.min_rule_name(250.)}, '
                                       f'1,000 USD {E.min_rule_name(1000.)}; an unknown name raises {raised}; the fix names D-B10-24 {cmt}')
    R.run('L2-14a', 'two named minimum-order rules: min10 (the frozen engine\'s flat 10 USD) and cexmin (max(10 USD, 0.00026 BTC x price))', a)
    if not engine_ready():
        for c, d in (('L2-14b', 'A2 with min10 reproduces CAGR 71.44% and MaxDD -65.51% (out/L A2)'), ('L2-14c', "cexmin reproduces A2's 85 USD correlation 1.000000")):
            R.deferred(c, d, 'the engine inputs are not cached yet (run l2_engine_inputs.py)')
        return
    import lib_stats as LS
    def b():
        r = E._run('cex0', X=dict(end=S2_END), short=0., no_rf=True, capital=1000., min_rule='min10')
        v = r['days'].value; v = v[(v.index >= lib.T('2014-01-01')) & (v.index <= lib.T(S2_END))]; x = v.pct_change().dropna()
        c, m = LS.cagr(x) * 100, LS.maxdd(x) * 100
        st = json.load(open(os.path.join(l2t.V011, 'out', 'L', 'acceptance.json'), encoding='utf-8'))['A2']
        dc, dm = abs(c - st['cagr']), abs(m - st['maxdd'])
        eq2c, eq2m = round(c, 2) == 71.44, round(m, 2) == -65.51
        tol = abs(c - 71.) <= 2. and abs(m + 65.5) <= 1.5
        ends = r['days'].index[-1] == lib.T(S2_END)
        return (r['min_rule'] == 'min10' and eq2c and eq2m and tol and ends,
                f"the result records rule {r['min_rule']}; CAGR equals the published 71.44% to 2 decimals: {eq2c}; MaxDD equals -65.51%: {eq2m}; within A2's "
                f"tolerances (71 +- 2, -65.5 +- 1.5): {tol}; |difference| to V0.11's stored A2 values (out/L/acceptance.json): CAGR {dc:.1e} points, MaxDD {dm:.1e} "
                f"points; the engine stopped at the end of S2 (end hook): {ends}")
    R.run('L2-14b', 'A2 with min10 reproduces CAGR 71.44% and MaxDD -65.51% (out/L A2), V7ns 2014-01-01..2025-12-08, 1,000 USD, cex0', b)
    def c():
        sp = '/tmp/claude-0/s/396923183262/scratchpad/extra/goal_feasibility/out/series.pkl'      # V0.11's A2 reference (its lib.SCRATCH)
        if os.path.exists(sp):
            ref = pd.read_pickle(sp)['V7ns']['ret']; src = 'goal_feasibility series.pkl (V0.11 A2\'s reference)'
        else:
            st = pickle.load(open(os.path.join(V011_CACHE, 'bench_V7ns_85_cex0_2014-01-01.pkl'), 'rb')); ref = st['days'].value.pct_change()
            src = ('research_V0.11/cache/bench_V7ns_85_cex0_2014-01-01.pkl (V0.11\'s stored 85 USD V7ns path, price-dependent minimum; A2\'s '
                   'goal_feasibility series.pkl is no longer in V0.11\'s scratch folder)')
        out = {}
        for rule in ('cexmin', 'min10'):
            r85 = E._run('cex0', X=dict(end=S2_END), short=0., no_rf=True, capital=85., min_rule=rule)
            q = r85['days'].value.pct_change()
            j = pd.concat([q.rename('a'), ref.rename('b')], axis=1).dropna(); j = j[(j.index >= lib.T('2014-01-02')) & (j.index <= lib.T(S2_END))]
            out[rule] = (r85['min_rule'], float(j.corr().iloc[0, 1]), int(len(j)), float(np.max(np.abs(j.a.values - j.b.values))))
        ok = all(out[k][0] == k and round(out[k][1], 6) == 1.0 for k in out)
        det = '; '.join(f'{k}: rule recorded {out[k][0]}, correlation 1.000000 to 6 decimals {round(out[k][1], 6) == 1.0} over {out[k][2]} days (to {S2_END}), '
                        f'max |daily return difference| {out[k][3]:.1e}' for k in out)
        return ok, f'reference: {src}; {det}'
    R.run('L2-14c', "cexmin reproduces A2's 85 USD correlation 1.000000 (and min10 beside it, as A2 printed both)", c)


# ===================================================================================================================== L2-15
def t_l2_15(R):
    E = LE()
    def unit():
        rd = E.reset_dates('2014-01-01', S2_END, 'year'); rw = E.reset_dates('2014-01-01', S2_END, 'window'); r0 = E.reset_dates('2022-01-01', S2_END, 'year')
        ok = (len(rd) == 11 and rd[0] == lib.T('2015-01-01') and rd[-1] == lib.T('2025-01-01') and rw == [lib.T('2018-01-01'), lib.T('2022-01-01')]
              and r0 == [lib.T('2023-01-01'), lib.T('2024-01-01'), lib.T('2025-01-01')] and E.reset_dates('2014-01-01', S2_END, None) == [])
        k1 = E.bench_key('V7ns', 85., 'cex0', '2022-01-01', S2_END, None); k2 = E.bench_key('V7ns', 85., 'cex0', '2022-01-01', S2_END, 'year')
        ok = ok and k1 != k2 and 'cexmin' in k1 and E.WINDOW_BOUNDS['S2'] == ('2022-01-01', '2025-12-08') and E.WINDOW_BOUNDS['S1i'][0] == '2018-01-01'
        src = open(os.path.join(lib.HERE, 'lib_engine.py'), encoding='utf-8').read()
        cmt = 'V0.12 fix (L2-15; V0.11 deviation D-L18' in src and 'V0.12 (L2-15; V0.11 deviation D-L18' in src
        return ok and cmt, f'year resets 2015..2025: {len(rd)}; window resets {[str(x.date()) for x in rw]}; from 2022: {[str(x.date()) for x in r0]}; keys distinct {k1 != k2}; the fix names D-L18 {cmt}'
    R.run('L2-15-unit', 'reset dates (each year start or window start after the start), cache keys, window bounds of 2.3', unit)
    if not engine_ready():
        for c in ('L2-15a', 'L2-15b', 'L2-15c', 'L2-15d'): R.deferred(c, 'engine check', 'the engine inputs are not cached yet (run l2_engine_inputs.py)')
        return
    E.inputs()
    def a():
        res = []
        for nm, cap in (('V7ns', 85.), ('V7ns', 250.), ('V7ns', 1000.), ('v7z', 85.), ('v7q', 85.), ('V7', 1000.)):
            st = pickle.load(open(os.path.join(V011_CACHE, f'bench_{nm}_{int(cap)}_cex0_2014-01-01.pkl'), 'rb'))
            kw = {k: v for k, v in E.BENCH[nm].items() if v is not None}
            r = E._run('cex0', X=dict(end=S2_END), capital=cap, start='2014-01-01', min_rule='min10' if nm == 'V7' else 'auto', **kw)
            va = r['days'].value; vb = st['days'].value; vb = vb[vb.index <= lib.T(S2_END)]
            same_ix = va.index.equals(vb.index); d = rel(va.values, vb.values) if same_ix else np.inf
            leq = ledger_cut(st['L']).equals(r['L'].reset_index(drop=True))
            res.append((nm, int(cap), same_ix, d, leq))
        ok = all(x[2] and x[3] == 0. and x[4] for x in res)
        return ok, '; '.join(f'{n} {c} USD: same days {s}, max rel. value difference {d:.1e}, ledger equal {l}' for n, c, s, d, l in res) + \
            ' (V0.11\'s V7 path came from the frozen engine: the hooked engine with min10 and both new hooks neutral equals it, an A1-type identity on a stored artefact)'
    R.run('L2-15a', 'the new hooks are neutral: the hooked engine reproduces V0.11\'s stored 2014-start benchmark paths exactly to 2025-12-08 (values and ledgers)', a)
    d4 = fresh('bench')
    def b():
        out = []
        with lib.temp_register() as REG, patched(lib, 'CACHE', d4):
            key = REG.register('infrastructure', 'L2-15 window benchmarks (test_r4)', dict(t='r4'), ('2014-01-01', S2_END), [], kind='test', label='exploratory')
            for nm, cap, w in (('V7ns', 85., 'S2'), ('V7', 250., 'S2'), ('v7z', 85., 'S1'), ('hold', 85., 'S2'), ('V7ns', 250., 'S1i')):
                a_, z_ = E.WINDOW_BOUNDS[w]
                E.bench_run(nm, cap, 'cex0', start=a_, end=z_, key=key)
                d = E.bench_window(nm, cap, 'cex0', w)                     # the cached path, reloaded
                if nm == 'hold':
                    c = E.engine_close(z_); c = c[c.index >= lib.T(a_) - pd.Timedelta(days=1)]; fv = cap * c / c.iloc[0]; leq = d['L'] is None
                else:
                    kw = {k: v for k, v in E.BENCH[nm].items() if v is not None}
                    rr = E._run('cex0', X=dict(end=z_), capital=cap, start=a_, min_rule='min10' if nm == 'V7' else 'auto', **kw); fv = rr['days'].value
                    leq = d['L'].reset_index(drop=True).equals(rr['L'].reset_index(drop=True))
                v = d['days'].value; same = v.index.equals(fv.index); dd = rel(v.values, fv.values) if same else np.inf
                out.append((nm, int(cap), w, same, dd, leq, abs(v.iloc[0] - cap) < 1e-9, v.index[0] == lib.T(a_) - pd.Timedelta(days=1) and v.index[1] == lib.T(a_), v.index[-1] == lib.T(z_), float(d['set_aside'].abs().sum()) == 0.))
            try: E.bench_run('V7ns', 85., 'cex0', start='2022-01-01', end=S2_END, key=None, save=False); refused = False
            except lib.UnregisteredTrial: refused = True
        ok = all(x[3] and x[4] == 0. and all(x[5:]) for x in out) and refused          # x[4] is the max difference (0.0), the rest booleans
        return ok, '; '.join(f'{n} {c} USD {w}: equals a fresh engine run (max rel. diff {dd:.1e}, ledger equal {l}), starts at the stated size {s0}, '
                             f'its first row is the start-day row (the engine day before the window) and its second the window\'s first day {f0}, its last day the window\'s last {l0}, nothing set aside {na}' for n, c, w, _, dd, l, s0, f0, l0, na in out) + f'; refused without a key {refused}'
    R.run('L2-15b', 'bench(capital, start) per window: the window-start path equals a fresh engine run from the window\'s first day', b)
    def c():
        kw = dict(short=0., no_rf=True); res = {}
        for rule in ('cexmin', 'min10'):
            res[('S2', rule)] = E._run('cex0', X=dict(end=S2_END), capital=85., start='2022-01-01', min_rule=rule, **kw)['days'].value
            res[('2014', rule)] = E._run('cex0', X=dict(end=S2_END), capital=85., start='2014-01-01', min_rule=rule, **kw)['days'].value
        s2 = lambda v: v[v.index >= lib.T('2022-01-01')]
        bind_window = not np.array_equal(res[('S2', 'cexmin')].values, res[('S2', 'min10')].values)
        bind_2014 = not np.array_equal(s2(res[('2014', 'cexmin')]).values, s2(res[('2014', 'min10')]).values)
        r_w = res[('S2', 'cexmin')].pct_change().iloc[1:]; r_g = s2(res[('2014', 'cexmin')]).pct_change().iloc[1:]
        differ = not np.allclose(r_w.values, r_g.reindex(r_w.index).values, rtol=0, atol=1e-12)
        return bind_window and not bind_2014 and differ, (f'85 USD, S2: on the window-start path the two minimum rules give different paths (the price-dependent minimum '
                                                          f'binds on the stated size): {bind_window}; on the 2014-start path they give the same S2 path (D-L18: it never binds on '
                                                          f'the grown account): {not bind_2014}; the window path\'s S2 returns differ from the 2014 path\'s: {differ}')
    R.run('L2-15c', 'the fix does what D-L18 asked: in S2 the 85 USD window path meets the price-dependent minimum, the 2014-start path does not', c)
    def d():
        kw = dict(short=0., no_rf=True); cap = 85.
        rd = E.reset_dates('2014-01-01', S2_END, 'year')
        u = E._run('cex0', X=dict(end=S2_END), capital=cap, start='2014-01-01', **kw)
        k = E._run('cex0', X=dict(end=S2_END, cap_resets=[(x, cap) for x in rd]), capital=cap, start='2014-01-01', **kw)
        uv = u['days'].value; kv = k['days'].value; a_ = k['set_aside'].reindex(kv.index).fillna(0.)
        bind = a_[a_ > 0].index
        first = bind[0] if len(bind) else None
        eq_before = first is not None and np.array_equal(uv[uv.index < first].values, kv[kv.index < first].values)
        exact = all(abs((kv[kv.index < x].iloc[-1] - a_[x]) - cap) <= 1e-9 * cap for x in bind)
        idle = all(a_.get(x, 0.) == 0. for x in rd if x not in bind)
        idle_below = all(kv[kv.index < x].iloc[-1] <= cap * (1 + 1e-12) for x in rd if x not in bind)
        dep = abs(k['deposited'] - (cap - a_.sum())) <= 1e-9 * max(1., a_.sum())
        nb = E._run('cex0', X=dict(end=S2_END, cap_resets=[(x, 1e12) for x in rd]), capital=cap, start='2014-01-01', **kw)
        never = np.array_equal(nb['days'].value.values, uv.values) and float(nb['set_aside'].sum()) == 0. and nb['L'].equals(u['L'])
        # the capped holding: its flow-neutral return equals the uncapped holding's on every day (a holding is scale-free), through bench_returns
        d4 = fresh('capped')
        with lib.temp_register() as REG, patched(lib, 'CACHE', d4):
            key = REG.register('infrastructure', 'L2-15 capped account (test_r4)', dict(t='r4c'), ('2014-01-01', S2_END), [], kind='test', label='exploratory')
            hu = E.bench_run('hold', cap, 'cex0', start='2014-01-01', end=S2_END, key=key, save=False)
            hc = E.bench_run('hold', cap, 'cex0', start='2014-01-01', end=S2_END, resets='year', key=key, save=False)
            vw = E.bench_run('V7ns', cap, 'cex0', start='2014-01-01', end=S2_END, resets='window', key=key, save=False)
        hr = float(np.max(np.abs(E.bench_returns(hc).values - E.bench_returns(hu).values)))
        hb = hc['set_aside'][hc['set_aside'] > 0].index
        hexact = all(abs(hu['days'].value[hu['days'].value.index < x].iloc[-1] * (hc['days'].value.loc[x] / hu['days'].value.loc[x]) - cap) <= 1e-9 * cap for x in hb)
        wv = vw['days'].value; wa = vw['set_aside']; wb = wa[wa > 0].index
        weq = len(wb) == 0 or np.array_equal(uv[uv.index < wb[0]].values, wv[wv.index < wb[0]].values)
        ok = eq_before and exact and idle and idle_below and dep and len(bind) > 0 and never and hr <= 1e-12 and hexact and len(hb) > 0 and weq
        return ok, (f'yearly resets at 85 USD: at least one reset binds {len(bind) > 0}; the capped path equals the uncapped one exactly on every day before the first '
                    f'binding reset {eq_before}; at each binding reset the account restarts at the cap (value at the previous close less the amount set aside = 85 USD) '
                    f'{exact}; a reset with the account at or below the cap sets nothing aside {idle and idle_below}; deposited = 85 USD less the amounts set aside {dep}; '
                    f'a cap that never binds gives the uncapped path, ledger included {never}; the capped holding\'s flow-neutral return equals the uncapped holding\'s '
                    f'(max |difference| {hr:.1e}) and restarts at the cap {hexact}; window resets (S1i, S2 starts): equal to the uncapped path before the first binding reset {weq}')
    R.run('L2-15d', 'the capped account (capital reset to the stated size at each year or window start, the excess set aside) equals the uncapped one while below the cap', d)


# ===================================================================================================================== L2-21
def synth_book(rng, n=300, flat=False, flows=True, intraday=True, unit='ns', share=None, fixed_q=False, external=True):
    """a synthetic daily sleeve book: BTC held over each day, one intraday trade at a known price, flows at the start of the day (deposits,
    withdrawals (external=True), a sweep of all cash out and its return later, grown by 3% outside). Returns the daily frame (value,
    lots_value, close, flow, parked: the swept cash's value outside at each close) and the analytic r and x. share: hold a constant BTC
    share of the next day's base, rebalanced at each close (no intraday trade); fixed_q: hold a fixed BTC quantity (no trade)."""
    idx = pd.date_range('2024-01-01', periods=n, freq='D', tz='UTC').as_unit(unit)
    c = np.full(n, 60000.) if flat else 60000. * np.exp(np.cumsum(np.r_[0., rng.normal(0, .03, n - 1)]))
    F = np.zeros(n)
    if flows:
        for d in range(1, n):
            u = rng.random()
            if not external: continue
            if u < .08: F[d] = rng.uniform(5, 200)                            # deposit
            elif u < .14: F[d] = -rng.uniform(1, 50)                          # withdrawal (cash permitting, checked below)
        sw = rng.choice(np.arange(5, n - 30), 6, replace=False)               # sweeps: all cash out, back 1-20 days later
    q = np.zeros(n); cash = np.zeros(n); V = np.zeros(n); LV = np.zeros(n); ra = np.full(n, np.nan); xa = np.full(n, np.nan)
    q[0] = .01; cash[0] = 500.; V[0] = cash[0] + q[0] * c[0]; LV[0] = q[0] * c[0]; parked = 0.; eps_ = []; d_out = None
    if share is not None:
        q[0] = share * (V[0] + F[1]) / c[0]; cash[0] = V[0] - q[0] * c[0]; LV[0] = q[0] * c[0]
    for d in range(1, n):
        f = F[d]
        if flows and d in set(sw.tolist()) and parked == 0. and cash[d - 1] > 0:
            f = F[d] - cash[d - 1]; parked = cash[d - 1]; d_out = d
        elif flows and parked > 0 and rng.random() < .15:
            f = F[d] + parked * 1.03; eps_.append((d_out, d, parked)); parked = 0.     # the swept cash comes back, grown by 3% elsewhere
        if cash[d - 1] + f < 0: f = -cash[d - 1] * .5
        F[d] = f
        base = V[d - 1] + f; cs = cash[d - 1] + f; qh = q[d - 1]
        dq = 0.; pm = c[d]
        if intraday and share is None and not fixed_q:
            pm = c[d - 1] * (1 + rng.uniform(-.02, .02)) if not flat else c[d]
            dq = rng.uniform(-.5, .5) * qh if rng.random() < .5 else rng.uniform(0, .3) * max(cs, 0.) / pm
            cs -= dq * pm
        qn = qh + dq; V[d] = cs + qn * c[d]
        ra[d] = (qh * (c[d] - c[d - 1]) + dq * (c[d] - pm)) / base; xa[d] = dq * (c[d] - pm) / base
        if share is not None:                                                  # rebalance at the close to `share` of tomorrow's base
            nxt = F[d + 1] if d + 1 < n else 0.
            qn = share * (V[d] + nxt) / c[d]; cs = V[d] - qn * c[d]
        q[d] = qn; cash[d] = cs; LV[d] = qn * c[d]
    X = np.zeros(n)                                                            # the swept cash outside, growing to 1.03 x by its return day
    for a, b, amt in eps_:
        for dd in range(a, b): X[dd] = amt * 1.03 ** ((dd - a + 1) / (b - a))
    if parked > 0: X[d_out:] = parked
    D = pd.DataFrame(dict(value=V, lots_value=LV, close=c, flow=F, parked=X), index=idx)
    return D, pd.Series(ra, index=idx).iloc[1:], pd.Series(xa, index=idx).iloc[1:]

def v011_sleeve_defs():
    """V0.11's three sleeve-return definitions (B4.2), each from V0.11's own files, read-only:
    registered: the time-weighted index with the flows out (b4_core.hv_sim: base = V_{d-1} + in_d - out_d, idx *= V_d / base; transcribed,
    the source lines checked); fix round 1: the sleeve's own money (b4_fix1.NEW, executed from its source); post hoc: V + the parked cash
    with its return elsewhere (b4_posthoc.py's S = V + X, pct_change; transcribed, the source line checked)"""
    core = open(os.path.join(l2t.V011, 'b4_core.py'), encoding='utf-8').read()
    anchors = ('base = Vprev + in_d - out_d' in core) and ('if base > 1e-9: idx_ = idx_ * (Vn / base)' in core)
    fx = open(os.path.join(l2t.V011, 'b4_fix1.py'), encoding='utf-8').read(); new = None
    for nd in ast.parse(fx).body:
        if isinstance(nd, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'NEW' for t in nd.targets): new = ast.literal_eval(nd.value)
    ns = dict(np=np, pd=pd); exec(compile(textwrap.dedent(new), 'research_V0.11/b4_fix1.py::NEW', 'exec'), ns); own = ns['sleeve_ret']
    ph = open(os.path.join(l2t.V011, 'b4_posthoc.py'), encoding='utf-8').read()
    anchors = anchors and ".fillna(0.)).dropna(); r = S.pct_change().dropna()" in ph
    def registered(V, inflow, outflow):
        idx_ = [1.]
        for d in range(1, len(V)):
            base = V.iloc[d - 1] + inflow.iloc[d] - outflow.iloc[d]
            idx_.append(idx_[-1] * (V.iloc[d] / base) if base > 1e-9 else idx_[-1])
        I = pd.Series(idx_, index=V.index); return (I / I.shift(1)).dropna() - 1
    def fix1(V, inflow, outflow): return own(pd.DataFrame(dict(V=V, inflow=inflow, outflow=outflow)))
    def posthoc(V, X): S = (V + X.fillna(0.)).dropna(); return S.pct_change().dropna()
    return registered, fix1, posthoc, anchors

def t_l2_21(R):
    def a():
        worst = 0.; n0 = 0; xs = 0.
        for k in range(8):
            D, _, _ = synth_book(rng_of(21, k), flat=True, flows=True)
            S = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow)
            worst = max(worst, float(S.r.abs().max())); xs = max(xs, float(S.x.abs().max())); n0 += int((D.flow != 0).sum())
        return worst == 0. and xs == 0. and n0 > 50, f'8 synthetic books on a flat price, {n0} days with a deposit, withdrawal or sweep: max |r| {worst:.1e}, max |x| {xs:.1e} (dust rule of L2-11: |r| < 1e-12 is 0)'
    R.run('L2-21a', 'r = 0 on a flat price with any flows (deposits, withdrawals, sweeps of all cash out and back)', a)
    def b():
        dr = dx = 0.; nf = 0
        for k in range(8):
            D, ra, xa = synth_book(rng_of(21, 10 + k), flows=True)
            S = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow)
            dr = max(dr, float(np.max(np.abs(S.r.values - ra.values)))); dx = max(dx, float(np.max(np.abs(S.x.values - xa.values)))); nf += int((D.flow != 0).sum())
        return dr <= 1e-12 and dx <= 1e-12, f'8 books with flows ({nf} flow days), BTC held over each day and one intraday trade at a known price: max |r - analytic| {dr:.1e}, max |x - analytic| {dx:.1e}'
    R.run('L2-21b', 'r equals the analytic value for known flows and prices; x equals the analytic intraday-trade term', b)
    def c():
        m1 = m2 = 0.
        for k in range(6):
            D, _, _ = synth_book(rng_of(21, 20 + k), flows=True, share=[.3, .7, 1., .05, .5, .9][k])
            m1 = max(m1, float(lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow).x.abs().max()))
            D2, _, _ = synth_book(rng_of(21, 30 + k), flows=True, fixed_q=True)
            m2 = max(m2, float(lib.sleeve_returns(D2.value, D2.lots_value, D2.close, D2.flow).x.abs().max()))
        return m1 == 0. and m2 == 0., f'a sleeve holding a constant BTC share (rebalanced at each close, with flows): max |x| {m1:.1e}; a fixed BTC holding with flows: max |x| {m2:.1e}'
    R.run('L2-21c', "the twin's x_d = 0 when the sleeve holds a constant BTC share (flows included)", c)
    def d():
        reg, fix1, post, anchors = v011_sleeve_defs()
        dn = 0.
        for k in range(6):
            D, _, _ = synth_book(rng_of(21, 40 + k), flows=False)
            r = lib.flow_neutral_returns(D.value)
            z = pd.Series(0., index=D.index)
            for g in (reg(D.value, z, z), fix1(D.value, z, z), post(D.value, z)):
                dn = max(dn, float(np.max(np.abs(g.values - r.values))))
        # before / after with flows: the registered index is the same formula; the other two differ from the flow-neutral return
        D, ra, _ = synth_book(rng_of(21, 50), flows=True, external=False)    # B4.2's setting: every flow is a sweep to or from outside
        inflow = D.flow.clip(lower=0.); outflow = (-D.flow).clip(lower=0.)
        r = lib.flow_neutral_returns(D.value, D.flow); g1 = reg(D.value, inflow, outflow); g2 = fix1(D.value, inflow, outflow)
        g3 = post(D.value, D.parked)                                         # the parked cash with its return outside (post hoc)
        d1 = float(np.max(np.abs(g1.values - r.values))); d2 = float(np.max(np.abs(g2.values - ra.values))); d3 = float(np.max(np.abs(g3.values - ra.values)))
        ok = dn <= 1e-15 and anchors and d1 <= 1e-12 and d2 > 1e-6 and d3 > 1e-6
        return ok, (f'without flows the three V0.11 definitions (registered time-weighted index, fix round 1\'s own money, the post-hoc parked-cash measure; V0.11 source '
                    f'lines checked: {anchors}) equal the flow-neutral return: max |difference| {dn:.1e}. Before/after with flows: the registered index is the same formula '
                    f'(max |difference| {d1:.1e}); fix round 1 (released cash at 0%) and post hoc (parked cash with its 3% return) miss the analytic return by up to {d2:.4f} and {d3:.4f}')
    R.run('L2-21d', "equality with V0.11's three definitions where they agree (no flows); with flows the before/after", d)
    def e():
        D, _, _ = synth_book(rng_of(21, 60), flows=True); A, _, _ = synth_book(rng_of(21, 61), flows=True)
        A.index = D.index; A['close'] = D.close.values
        sv = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow); sg = lib.sleeve_returns(A.value, A.lots_value, A.close, A.flow)
        m = lib.matched_excess(sv, sg); m2 = (sv.r - sg.r) - (sv.e_prev - sg.e_prev) * sv.r_btc
        src = open(os.path.join(lib.HERE, 'lib.py'), encoding='utf-8').read()
        cmt = 'V0.12 fix (L2-21; V0.11 deviation D-B4-11' in src
        return float(np.max(np.abs(m.values - (sv.x - sg.x).values))) <= 1e-12 and float(np.max(np.abs(m.values - m2.where(~(m2.abs() < 1e-12), 0.).values))) <= 1e-15 and cmt, \
            f'HV2\'s m_d = (r_var - r_gated) - (e_var - e_gated) x r_BTC = x_var - x_gated on the same base: True; the fix names D-B4-11 {cmt}'
    R.run('L2-21e', "HV2's exposure-matched excess m_d on the same base (lib.matched_excess)", e)


# ===================================================================================================================== L2-22
def r3_lots(days0, days1, pnls, costs):
    """a lots table of the harvest port's shape (day0, day1 (NaT while open), closed, pnl, q, spent)"""
    d0 = pd.DatetimeIndex([lib.T(x) for x in days0]); d1 = pd.DatetimeIndex([lib.T(x) if x is not None else pd.NaT for x in days1], tz='UTC')
    cl = np.array([x is not None for x in days1]); q = np.ones(len(d0))
    return pd.DataFrame(dict(day0=d0, day1=d1, closed=cl, pnl=np.where(cl, pnls, np.nan), q=q, spent=np.asarray(costs, float) * q))

def value_path(start, end, yearly):
    """a daily value series whose calendar-year return is `yearly[y]` (a fraction) in each year (geometric within the year)"""
    idx = pd.date_range(start, end, freq='D', tz='UTC'); v = np.empty(len(idx)); x = 1000.
    for i, d in enumerate(idx):
        if i: x *= (1 + yearly.get(d.year, 0.)) ** (1 / 365.)
        v[i] = x
    return pd.Series(v, index=idx)

def direct_verdict(pn, marks, yrs):
    a = np.r_[np.asarray(pn, float), np.asarray(marks, float)]; mu = a.mean(); sd = a.std(ddof=1); t = mu / sd * math.sqrt(len(a))
    return bool(mu > 0 and t >= 2.4 and sum(1 for v in yrs.values() if v > 0) >= 3), t

def t_l2_22(R):
    RG = lib.snap('registry')
    def a():
        row = json.load(open(R3_FILE, encoding='utf-8'))['2022-01-01']
        x = RG.r3_remark(row, RG.R3_REF_PX); y = lib.r3_stat(row, RG.R3_REF_PX)
        RG.round = lambda v, n=None: v                               # r3_remark's own unrounded t (the module's round shadowed for one call)
        try: xr = RG.r3_remark(row, RG.R3_REF_PX)
        finally: del RG.round
        same_v = x['passed'] == y['passed']; same_t = x['t'] == y['t']; dt = abs(xr['t'] - y['t_raw']); dm = abs(round(xr['mean_pct'], 3) - y['mean_pct'])
        ok = same_v and same_t and dt == 0. and dm == 0. and y['branch2'] is False and x['passed'] is not None
        return ok, (f'the stored row of research_8.1/r3.json at R3_REF_PX: verdict equal {same_v}; t equal as r3_remark returns it (2 decimals) {same_t}; |unrounded t '
                    f'difference| {dt:.1e}; mean equal {dm == 0.}; the 2% branch does not fire on it {y["branch2"] is False} (r3_remark gives a verdict, not None)')
    R.run('L2-22a', "on the stored row of research_8.1/r3.json at R3_REF_PX lib.r3_stat reproduces registry.r3_remark's t and verdict exactly", a)
    def b():
        rng = rng_of(22, 0); worst = 0.; agree = 0; n = 0; br = 0; br_ok = True
        for i in range(300):
            nc = int(rng.integers(5, 300)); m = rng.normal(.02, .03); tc = round(float(rng.normal(2., 2.)), 2) or .5
            o = list(np.round(rng.uniform(-30, 1.9, int(rng.integers(0, 25))), 1))
            row = dict(closed=nc, mean_closed_pct=round(m * 100, 3), t_closed=tc, open_mtm_pct=o, years={y: float(rng.normal(5, 30)) for y in range(2022, 2027)})
            px = RG.R3_REF_PX * float(rng.uniform(.6, 1.05))
            x = RG.r3_remark(row, px); y = lib.r3_stat(row, px)
            if x['passed'] is None:
                br += 1; br_ok = br_ok and y['branch2'] is True and y['passed'] in (True, False)
                continue
            RG.round = lambda v, n=None: v
            try: xr = RG.r3_remark(row, px)
            finally: del RG.round
            n += 1; agree += x['passed'] == y['passed'] and x['t'] == y['t']
            if xr['t'] is not None: worst = max(worst, abs(xr['t'] - y['t_raw']))
        return agree == n and worst == 0. and br > 0 and br_ok, (f'300 synthetic rows re-marked at random prices: where r3_remark gives a verdict ({n}) the verdict and t agree in {agree} '
                                                                  f'(max |unrounded t difference| {worst:.1e}); where its 2% branch returns None ({br}) lib gives a verdict and flags branch2: {br_ok}')
    R.run('L2-22b', "the transformed arithmetic is r3_remark's on random rows; the 2% branch is a flag, not a state", b)
    def c():
        rng = rng_of(22, 1); day = '2020-06-15'; end = lib.T(day) - pd.Timedelta(days=1)
        pos = {y: .2 for y in range(2014, 2021)}; close = pd.Series(100., index=pd.date_range('2014-01-01', '2021-01-01', freq='D', tz='UTC'))
        def rec(pn, val=pos, extra=()):
            k = len(pn); d1 = [end - pd.Timedelta(days=int(x)) for x in rng.integers(0, 1500, k)]; d0 = [x - pd.Timedelta(days=20) for x in d1]
            L = r3_lots(d0 + [x[0] for x in extra], d1 + [x[1] for x in extra], list(pn) + [x[2] for x in extra], [100.] * k + [x[3] for x in extra])
            return lib.r3_record(L, value_path('2014-01-01', '2021-01-01', val), close)
        out = {}
        g = lib.r3_gate(rec(rng.normal(.03, .01, 40)), day); out['True (mean > 0, t >> 2.4, 5 positive years)'] = g['passed'] is True
        g = lib.r3_gate(rec(rng.normal(-.01, .01, 40)), day); out['False (mean < 0)'] = g['passed'] is False
        g = lib.r3_gate(rec(rng.normal(.001, .03, 40)), day); out['False (t < 2.4)'] = g['passed'] is False and g['t_raw'] < 2.4
        neg3 = dict(pos); neg3.update({2016: -.3, 2017: -.3, 2018: -.3})
        g = lib.r3_gate(rec(rng.normal(.03, .01, 40), val=neg3), day); out['False (2 of 5 years positive)'] = g['passed'] is False and g['npos'] == 2
        g = lib.r3_gate(rec(rng.normal(.03, .01, 29)), day); out['None (29 lots in the window)'] = g['passed'] is None and g['n'] == 29
        g = lib.r3_gate(rec(rng.normal(.03, .01, 30)), day); out['a verdict at exactly 30 lots (the 30-lot branch)'] = g['passed'] is True and g['n'] == 30
        # open lots marked at the close of day - 1 enter the statistic: equal to a direct pooled computation
        pn = rng.normal(.02, .02, 35); op = [(end - pd.Timedelta(days=5), None, np.nan, c_) for c_ in (95., 103., 120.)]
        r_ = rec(pn, extra=op); g = lib.r3_gate(r_, day)
        marks = [100. * (1 - .0025) / c_ - 1 for c_ in (95., 103., 120.)]
        yrs, _ = lib.r3_years(r_, lib.epoch_day(end)); dv, dt = direct_verdict(pn, marks, yrs)
        out['open lots marked at the previous close, pooled as a direct computation'] = g['n_open'] == 3 and g['passed'] == dv and abs(g['t_raw'] - dt) <= 1e-12 * abs(dt)
        return all(out.values()), '; '.join(f'{k}: {v}' for k, v in out.items())
    R.run('L2-22c', 'synthetic records give passed True / False / None in the constructed cases (the 30-lot branch exercised)', c)
    def d():
        # window, timing, initial state and the expanding reading
        day = lib.T('2021-03-01'); end = day - pd.Timedelta(days=1); close = pd.Series(100., index=pd.date_range('2014-01-01', '2022-01-01', freq='D', tz='UTC'))
        val = value_path('2014-01-01', '2022-01-01', {y: .2 for y in range(2014, 2023)})
        a_ = end - pd.Timedelta(days=1772)                                           # the window's first day (1,773 days ending with day - 1)
        rng = rng_of(22, 2); base = list(rng.normal(.03, .01, 29))
        d1 = [end - pd.Timedelta(days=int(x)) for x in rng.integers(1, 1700, 29)]
        def gate_with(extra_day1, day_=day, expanding=False):
            L = r3_lots([x - pd.Timedelta(days=3) for x in d1 + [extra_day1]], d1 + [extra_day1], base + [.03], [100.] * 30)
            return lib.r3_gate(lib.r3_record(L, val, close), day_, expanding=expanding)
        inside = gate_with(a_)['n'] == 30; outside = gate_with(a_ - pd.Timedelta(days=1))['n'] == 29
        gd = gate_with(day); gn = gate_with(day, day + pd.Timedelta(days=1))                       # a lot closed on day d: open (marked) on day d,
        today = gd['n_closed'] == 29 and gd['n_open'] == 1 and gn['n_closed'] == 30 and gn['n_open'] == 0   # closed from day d + 1
        exp = gate_with(a_ - pd.Timedelta(days=400), expanding=True)['n'] == 30 and gate_with(a_ - pd.Timedelta(days=400))['n'] == 29
        # initial state: open (None) until the record first holds 30 lots
        L = r3_lots([lib.T('2014-02-01') + pd.Timedelta(days=10 * i) for i in range(40)], [lib.T('2014-02-05') + pd.Timedelta(days=10 * i) for i in range(40)], [.03] * 40, [100.] * 40)
        rc = lib.r3_record(L, val, close)
        g = lib.r3_gate_series(rc, pd.date_range('2014-02-01', '2015-06-01', freq='D', tz='UTC'))
        first30 = g.index[g.n >= 30][0]
        init = bool(g.passed[g.index < first30].isna().all()) and g.passed[g.index >= first30].notna().all()
        return inside and outside and today and exp and init, (f'a lot closed on the window\'s first day counts {inside}, one day earlier not {outside}; a lot closed on day d '
                                                              f'is an open lot (marked) on day d and a closed one from day d + 1 (state computed at the close of d - 1) {today}; the expanding reading counts a lot outside '
                                                              f'the rolling window {exp}; open (None) until the record first holds 30 lots {init}')
    R.run('L2-22d', 'the rolling 1,773-day window ending at the previous close, the one-day lag, the initial state and the expanding reading', d)
    def e():
        # the descriptive 2%-branch counter: a constructed record with an open lot marked above +2% on known days; the state never changes by it
        days = pd.date_range('2020-01-01', '2020-03-31', freq='D', tz='UTC'); close = pd.Series(100., index=pd.date_range('2014-01-01', '2021-01-01', freq='D', tz='UTC'))
        hot = days[10:40]                                                              # the close is 106 on these days: the open lot (cost 103) is marked +2.6%
        close.loc[hot - pd.Timedelta(days=1)] = 106.
        val = value_path('2014-01-01', '2021-01-01', {y: .2 for y in range(2014, 2022)}); rng = rng_of(22, 3)
        pn = rng.normal(.03, .01, 40); d1 = [lib.T('2019-06-01') + pd.Timedelta(days=int(i)) for i in range(40)]
        L = r3_lots([x - pd.Timedelta(days=2) for x in d1] + [lib.T('2019-12-01')], d1 + [None], list(pn) + [np.nan], [100.] * 40 + [103.])
        rc = lib.r3_record(L, val, close); g = lib.r3_gate_series(rc, days)
        cnt = int(g.branch2.sum()); flags = lib.r3_gate_flags(g, dict(Q1=(days[0], days[-1])))['Q1']
        same = True
        for d_ in days:
            row = g.loc[d_]; end = lib.epoch_day(d_) - 1; px = close.loc[d_ - pd.Timedelta(days=1)]
            yrs, _ = lib.r3_years(rc, end); dv, dt = direct_verdict(pn, [px * (1 - .0025) / 103. - 1], yrs)
            same = same and row.passed == dv and abs(row.t_raw - dt) <= 1e-12 * abs(dt)
        ok = cnt == len(hot) and set(g.index[g.branch2]) == set(hot) and abs(flags['branch2_share'] - len(hot) / len(days)) < 1e-15 and same and g.passed.notna().all()
        return ok, (f'branch2 flagged on exactly the {len(hot)} constructed days: {cnt == len(hot) and set(g.index[g.branch2]) == set(hot)}; the flags\' share '
                    f'{flags["branch2_share"]:.4f} = {len(hot)}/{len(days)}; on every day the state equals the verdict without any branch (a direct pooled computation) '
                    f'{same} and is never None {bool(g.passed.notna().all())}')
    R.run('L2-22e', 'the descriptive 2%-branch counter counts a constructed record correctly and never changes the gate state', e)
    def f():
        S = lib.r3_size_share
        ok = (S('gated', False, 1.) == 0. and S('gated', None, None) == 1. and S('gated', True, 3.) == 1. and S('buy', False, -5.) == 1.
              and S('soft', False, -1.) == .25 and S('soft', False, -1.96) == 0. and S('soft', False, None) == 0. and S('soft', None, None) == 1.)
        src = open(os.path.join(lib.HERE, 'lib.py'), encoding='utf-8').read()
        cmt = 'V0.12 (L2-22; V0.11 deviation D-B4-3' in src
        pats = all(lib._R3X['src'].count(b) == 1 for a, b in lib.R3_PATTERNS) if lib._R3X else False
        return ok and cmt and pats, f'hvgate.size_for from the snapshot: gated/buy/soft shares as H61-3 writes them {ok}; the transformation patterns each applied once {pats}; the code names D-B4-3 {cmt}'
    R.run('L2-22f', "the gate state maps to each ladder's lot share through the snapshot's hvgate.size_for; counted source patterns", f)


# ===================================================================================================================== L2-23
def mkbars(rows, day0='2024-01-01', step='5min', stamps=None, unit='ns'):
    """bars from rows (open, high, low, close, volume), right-labelled from day0 00:05 every `step` (or explicit stamps)"""
    idx = pd.DatetimeIndex([lib.T(s) for s in stamps]) if stamps is not None else pd.date_range(lib.T(day0) + pd.Timedelta(minutes=5), periods=len(rows), freq=step)
    a = np.asarray(rows, float)
    return pd.DataFrame(dict(open=a[:, 0], high=a[:, 1], low=a[:, 2], close=a[:, 3], volume=a[:, 4]), index=idx.as_unit(unit))

def port(b5, **kw):
    E = LE(); p = dict(vol5=.02, budget=1000., fee_m=0., half5=2.2e-4, eps=.0005, cap=.1, min_rule='min10', nrule=0, Nfix=4, rest=True)
    p.update(kw); v = p.pop('vol5'); return E._harvest_port(b5, np.full(len(b5), v) if np.ndim(v) == 0 else v, **p)

def buys(r): return r['events'][r['events'].side > 0].reset_index(drop=True)
def sells(r): return r['events'][r['events'].side < 0].reset_index(drop=True)

def hvgate_run(b5, vol=.02, k=1., m=2., w=1., budget=1000., fee=0., eps=.0005, half=2.2e-4, N=4, gate=None, min_usd=10.):
    """the snapshot's hvgate.step driven bar by bar (step b: bar b's low as the lowest ask, its high as the highest bid, its close as the mid,
    ask = close x (1 + half)), with its rest memory"""
    HV = lib.snap('harvest'); HG = lib.snap('hvgate')
    Ld = HV.Ladder(cash=budget, fee=fee); rest = {}; F = dict(through=eps, maker=fee, taker=fee); ev = []
    for b in range(len(b5)):
        c = float(b5.close.iloc[b]); q = dict(bid=c * (1 - half), ask=c * (1 + half), mid=c)
        g = True if gate is None else bool(gate[b])
        for e in HG.step(Ld, b, q, float(b5.low.iloc[b]), float(b5.high.iloc[b]), vol, g, k, m, w, N, 1., F, min_usd=min_usd, rest=rest): ev.append((b,) + tuple(e))
    return ev, Ld

def gen_clean(rng, nbars=3000, vol=.015, k=1., m=2., w=1., budget=1000., fee=0., eps=.0005, half=2.2e-4, N=20, p_dip=.04):
    """a synthetic bar path that never triggers the four excluded cases (taker branch, volume cap, a sell and a buy in one bar, a re-price
    within the fill bar) nor the two further differences found here (a buy in the bar after a buy; a fill with lots open on a bar whose
    close differs from the previous close). Built step by step with the snapshot's hvgate.step as the state oracle: a fill happens only on
    a 'dip bar' (close = previous close, no lot's target in reach, no buy in the previous bar) whose low trades through the resting level;
    every other bar's low stays 0.1% above every level that could rest. Returns the bars and hvgate's event list."""
    HV = lib.snap('harvest'); HG = lib.snap('hvgate')
    Ld = HV.Ladder(cash=budget, fee=fee); rest = {}; F = dict(through=eps, maker=fee, taker=fee); ev = []
    rows = []; pc = 60000.; bought = False
    for b in range(nbars):
        rp = rest.get('rest') if rest.get('rest') else None
        nxt = Ld.level(vol, k, w) if (len(Ld.lots) < N and Ld.cash > 1e-9 and Ld.anchor) else None
        guard = max([x for x in (rp, nxt) if x] or [0.])
        tps = [l['tp'] for l in Ld.lots]; tmin = min(tps) if tps else np.inf
        dip = rp is not None and not bought and rng.random() < p_dip and pc * 1.0005 < tmin * (1 + eps) * (1 - 1e-4)
        if dip:
            c = pc; lo = rp * (1 - eps) * (1 - rng.uniform(2e-4, 3e-3)); hi = pc * (1 + min(abs(rng.normal(0, 3e-4)), 4e-4)); o = pc
        else:
            c = pc * math.exp(rng.normal(2e-5, 2e-3)); o = pc
            lo = min(o, c) * (1 - abs(rng.normal(0, 8e-4))); hi = max(o, c) * (1 + abs(rng.normal(0, 8e-4)))
            if guard > 0 and lo < guard * 1.001:
                lo = guard * 1.001 * (1 + abs(rng.normal(0, 2e-4))); c = max(c, lo * (1 + 1e-4)); o = max(o, lo); hi = max(hi, c, o)
        rows.append((o, hi, lo, c, 1e12))
        q = dict(bid=c * (1 - half), ask=c * (1 + half), mid=c)
        st = HG.step(Ld, b, q, lo, hi, vol, True, k, m, w, N, 1., F, min_usd=10., rest=rest)
        bought = any(e[0] == 'buy' for e in st)
        for e in st: ev.append((b,) + tuple(e))
        pc = c
    return mkbars(rows), ev, Ld

def compare_events(r, ev, rtol=1e-11):
    """the port's events against hvgate's: same bars, sides and prices, quantities and dollars within rtol"""
    P = r['events']; H = [(e[0], 1 if e[1] == 'buy' else -1, e[3], e[4], e[5] if e[1] == 'buy' else None) for e in ev]
    if len(P) != len(H): return False, f'{len(P)} port events vs {len(H)} hvgate events'
    for i, (row, h) in enumerate(zip(P.itertuples(), H)):
        if row.bar != h[0] or row.side != h[1] or abs(row.px - h[2]) > rtol * h[2] or abs(row.q - h[3]) > rtol * h[3] or (h[4] is not None and abs(row.usd - h[4]) > rtol * h[4]):
            return False, f'event {i} differs: port {(row.bar, row.side, row.px, row.q, row.usd)} hvgate {h}'
    return True, f'{len(P)} events equal'

def t_l2_23(R):
    E = LE()
    def a():
        # bar 0 closes at 100 (the level 98 rests); bar 1's close sets a new anchor (103) and its low (100.5) is under the new anchor's level
        # (100.94 x (1 - 0.0005) = 100.89) but above the resting one (98): harvest_engine's same-bar arithmetic fills in bar 1 at 100.94 (the
        # look-ahead); the port with rest memory does not, re-prices at bar 1's close and fills in bar 2 at 100.94
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 104, 100.5, 103, 1e9), (103, 103, 100.8, 101.5, 1e9), (101.5, 101.6, 101.4, 101.5, 1e9)])
        on = buys(port(b5)); off = buys(port(b5, rest=False))
        day, _ = E.engine_days(b5.index)
        h = E.harvest_engine(b5.high.values, b5.low.values, b5.close.values, b5.volume.values, np.full(4, .02), np.ones(4, bool), np.ones(4), np.full(4, 2.), np.ones(4),
                             4, 0., .0005, .1, 1000., 0, 4, day, int(day[-1]) + 1, 10., 0.)
        lv = 103 * .98
        ok = (len(on) == 1 and on.bar[0] == 2 and abs(on.px[0] - lv) < 1e-9 and len(off) == 1 and off.bar[0] == 1 and abs(off.px[0] - lv) < 1e-9
              and list(h[5]) == [1] and abs(h[7][0] - lv) < 1e-9)
        return ok, (f'rest memory: one buy, in bar {on.bar[0] if len(on) else None} (the bar after the one whose close set the anchor) at the re-priced level; '
                    f'same-bar arithmetic (port with rest off and lib_engine.harvest_engine alike): in bar {off.bar[0] if len(off) else None}, the bar that set the anchor')
    R.run('L2-23a', 'no fill in the bar that set the anchor (rest memory), where the frozen same-bar arithmetic fills', a)
    def b():
        rs = []; nb = ns = 0; worst = ''
        for kk in range(12):
            rng = rng_of(23, kk); fee = 0. if kk % 3 else .0025
            b5, ev, Ld = gen_clean(rng, fee=fee)
            r = port(b5, vol5=.015, fee_m=fee, Nfix=20, budget=1000.)
            P = r['events']; bb = P[P.side > 0].bar.values; sb = set(P[P.side < 0].bar.values.tolist())
            clean = dict(taker=int((P.how == 2).sum()) == 0 and not any(e[1] == 'buy' and e[6] == 'taker' for e in ev), capped=int(P.capped.sum()) == 0,
                         sell_and_buy=not any(x in sb for x in bb), buy_after_buy=not any((x + 1) in set(bb.tolist()) for x in bb))
            C = b5.close.values; nopen = 0; e2 = True                     # E2: every fill with lots open happens on a bar whose close equals the previous one
            for row in P.itertuples():
                if row.side > 0:
                    if nopen > 0 and C[row.bar] != C[row.bar - 1]: e2 = False
                    nopen += 1
                else: nopen -= 1
            clean['moved_close_fill'] = e2
            okc, det = compare_events(r, ev)
            vend = r['daily'].value.iloc[-1]; hend = Ld.cash + sum(l['q'] for l in Ld.lots) * float(b5.close.iloc[-1])
            rs.append((okc and all(clean.values()) and abs(vend - hend) <= 1e-9 * hend, det, clean)); nb += len(bb); ns += len(sb)
            if not rs[-1][0]: worst = f'path {kk}: {det} {clean}'
        ok = all(x[0] for x in rs)
        return ok, f'12 synthetic paths of 3,000 bars (fees 0% and 0.25%): {nb} buys and {ns} sell bars; the port equals hvgate.step(rest=...) lot for lot on every path: {ok}; excluded cases absent on every path: {all(all(x[2].values()) for x in rs)} {worst}'
    R.run('L2-23b', 'with rest memory the port equals hvgate.step(rest=...) lot for lot on synthetic bars that never trigger the excluded cases', b)
    def c():
        out = {}
        # (1) taker branch (element 6): the gate is closed on day 1 while the price falls under the level; the gate opens on day 2 under it
        # bar 3's low (95.7) would fill a next level taken from the lot's level (98 x 0.98 = 96.04); taken from the fill price it is 0.98 x px
        # = 93.61, which bar 4's low (93.5) fills, as a maker buy
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 95, 95, 1e9), (95.5, 96, 95.2, 95.8, 1e9), (95.8, 96, 95.7, 95.9, 1e9), (95.9, 95.9, 93.5, 95.9, 1e9)],
                    stamps=['2024-01-01 00:05', '2024-01-01 00:10', '2024-01-02 00:05', '2024-01-02 00:10', '2024-01-02 00:15'])
        gate = np.array([False, False, True, True, True])
        r = port(b5, gate5=gate, fee_t=.0025); B = buys(r)
        px = 95.5 * (1 + 2.2e-4); q = 250. / (px * 1.0025); lv = 98.; nxt = px * (1 - .02)
        lot = r['lots'].iloc[0] if len(r['lots']) else None
        e6 = (len(B) == 2 and B.bar[0] == 2 and B.how[0] == 2 and abs(B.px[0] - px) < 1e-12 * px and abs(B.q[0] - q) < 1e-12 * q and abs(B.usd[0] - 250.) < 1e-9
              and abs(lot.level - lv) < 1e-12 and abs(lot.tp - lv * 1.04) < 1e-9 and B.bar[1] == 4 and B.how[1] == 1 and abs(B.px[1] - nxt) < 1e-12 * nxt)
        ev, _ = hvgate_run(b5, gate=gate, fee=.0025)
        hb = [e for e in ev if e[1] == 'buy']
        out['taker'] = (e6, hb and hb[0][0] == 2 and hb[0][6] == 'taker' and abs(hb[0][3] - 95.8 * (1 + 2.2e-4)) < 1e-9)
        # (2) volume cap (element 5): a partial buy (10% of the bar's volume), a buy too small to fill (under 20% of the lot), a partial sell
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 99, 15.), (99, 99, 95.9, 99, 1.), (99, 99, 98.9, 99, 1e9), (99, 99, 95.9, 99, 100.),
                     (99, 102.1, 99, 102, 5.), (102, 102.1, 101.9, 102, 1e9)])
        r = port(b5); B = buys(r); S = sells(r)
        a1 = .1 * 15. * 98.; q1 = a1 / 98.
        W2 = (1000. - a1) + q1 * 99.; Z2 = min(1000. - a1, W2 / 4.); lv2 = 98. * .98; q2 = Z2 / lv2
        e5 = (len(B) == 2 and B.bar[0] == 1 and abs(B.usd[0] - a1) < 1e-9 and B.capped[0] == 1 and B.bar[1] == 4 and abs(B.usd[1] - Z2) < 1e-9 * Z2 and abs(B.px[1] - lv2) < 1e-12
              and len(S) >= 3 and S.bar[0] == 5 and abs(S.q[0] - min(q1, .5)) < 1e-12 and S.capped[0] == 1 and abs(S.px[0] - 98. * 1.04) < 1e-9)
        lots = r['lots']; full = lots.loc[lots.closed].iloc[0] if lots.closed.any() else None
        e5 = e5 and full is not None and full.parts == 2 and abs(full.pnl - (98. * 1.04 / 98. - 1)) < 1e-12
        ev, _ = hvgate_run(b5)
        out['volume cap'] = (e5, any(e[1] == 'buy' and abs(e[5] - 250.) < 1e-9 for e in ev))
        # (3) a sell and a buy in the same bar (element 3): lot 1 sells at its target and the second level, resting from the previous close, fills
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 99, 1e9), (99, 102, 95.9, 100, 1e9), (99.5, 99.6, 99.4, 99.5, 1e9)])   # bar 3 stays under lot 2's target
        r = port(b5); B = buys(r); S = sells(r)
        q1 = 250. / 98.; W = 750. + q1 * 99.; Z = min(750., W / 4.); lv2 = 98. * .98
        e3 = (len(B) == 2 and B.bar[1] == 2 and abs(B.px[1] - lv2) < 1e-12 and abs(B.usd[1] - Z) < 1e-9 * Z and len(S) == 1 and S.bar[0] == 2 and abs(S.px[0] - 101.92) < 1e-9)
        ev, _ = hvgate_run(b5)
        out['sell and buy in one bar'] = (e3, not any(e[1] == 'buy' and e[0] == 2 for e in ev))
        # (4) a re-price within the fill bar (element 3): the low trades through the resting level and the close raises the flat ladder's anchor by 1%
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 101.2, 97.9, 101, 1e9), (101, 101.1, 100.9, 101, 1e9)])
        r = port(b5); B = buys(r); lot = r['lots'].iloc[0] if len(r['lots']) else None
        e3b = len(B) == 1 and B.bar[0] == 1 and abs(B.px[0] - 98.) < 1e-12 and abs(B.usd[0] - 250.) < 1e-9 and abs(lot.tp - 98. * 1.04) < 1e-9
        ev, _ = hvgate_run(b5)
        out['re-price within the fill bar'] = (e3b, not any(e[1] == 'buy' and e[0] == 1 for e in ev))
        # (E1, found here) a buy in the bar after a buy: the port's next level rests from the close of the buy bar; hvgate places it one step later
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 98.5, 1e9), (98.5, 98.6, 95.9, 98.5, 1e9), (98.5, 98.6, 95.9, 98.5, 1e9)])
        r = port(b5); B = buys(r); W = 750. + (250. / 98.) * 98.5; Z = min(750., W / 4.)
        e1 = len(B) == 2 and B.bar[1] == 2 and abs(B.usd[1] - Z) < 1e-9 * Z
        ev, _ = hvgate_run(b5); hb = [e[0] for e in ev if e[1] == 'buy']
        out['E1: a buy in the bar after a buy (not in PREREG\'s list)'] = (e1, hb == [1, 3])
        # (E2, found here) a fill with lots open on a bar whose close differs from the previous one: the port sizes at the previous close
        b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 99, 1e9), (99, 99.1, 98.5, 99, 1e9), (99, 99.1, 95.9, 97, 1e9)])
        r = port(b5); B = buys(r); q1 = 250. / 98.; Zp = min(750., (750. + q1 * 99.) / 4.); Zh = min(750., (750. + q1 * 97.) / 4.)
        e2 = len(B) == 2 and B.bar[1] == 3 and abs(B.usd[1] - Zp) < 1e-9 * Zp
        ev, _ = hvgate_run(b5); hb = [e for e in ev if e[1] == 'buy']
        out['E2: a fill with lots open and a moved close (not in PREREG\'s list)'] = (e2, len(hb) == 2 and abs(hb[1][5] - Zh) < 1e-9 * Zh and abs(Zh - Zp) > 1e-6)
        ok = all(v[0] and v[1] for v in out.values())
        return ok, '; '.join(f'{k}: the port has the expected values of elements 3, 5 and 6 {v[0]}, hvgate.step differs as section 7 says {bool(v[1])}' for k, v in out.items())
    R.run('L2-23c', 'one fixture per excluded case (taker, volume cap, sell and buy in one bar, re-price within the fill bar) with the expected values of elements 3, 5 and 6', c)
    def d():
        res = []; worst = 0.
        for kk in range(10):
            rng = rng_of(23, 100 + kk); n = 288 * 12
            c = 60000. * np.exp(np.cumsum(rng.normal(0, 2e-3, n))); o = np.r_[c[0], c[:-1]]
            hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 1.5e-3, n))); lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 1.5e-3, n)))
            vv = np.where(rng.random(n) < .05, 0., rng.lognormal(-1.5, 1.2, n))          # some bars without a trade, many small volumes (the cap binds)
            b5 = pd.DataFrame(dict(open=o, high=hi, low=lo, close=c, volume=vv), index=pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC'))
            day, days = E.engine_days(b5.index); nd = len(days)
            vol = np.where(day < 1, np.nan, np.repeat(rng.uniform(.01, .04, nd), 288)[:n]); gate = np.repeat(rng.random(nd) < .8, 288)[:n]
            km = np.repeat(rng.choice([.5, 1., 1.5], nd), 288)[:n]; mm = np.repeat(rng.choice([1., 2., 3.], nd), 288)[:n]; ww = np.repeat(rng.choice([1., 1.2], nd), 288)[:n]
            N = [20, 6, 3][kk % 3]; fee = [0., .0025, .001][kk % 3]; minbtc = [0., .00026][kk % 2]; mr = 'min10' if minbtc == 0. else 'cexmin'
            h = E.harvest_engine(b5.high.values, b5.low.values, b5.close.values, b5.volume.values, vol, gate, km, mm, ww, N, fee, .0005, .1, 1000., 0, n, day, nd, 10., minbtc)
            r = E._harvest_port(b5, vol, gate5=gate, budget=1000., fee_m=fee, k5=km, m5=mm, w5=ww, eps=.0005, cap=.1, min_rule=mr, nrule=0, Nfix=N, rest=False)
            P = r['events']
            same_eq = np.array_equal(h[0], r['daily'].value.reindex(days).values, equal_nan=True)
            same_ev = len(h[5]) == len(P) and np.array_equal(h[5], P.bar.values) and np.array_equal(h[6], P.side.values) and np.array_equal(h[7], P.px.values) and np.array_equal(h[8], P.q.values)
            same_pnl = np.array_equal(h[1], r['pnl']); same_open = h[2] == r['open_end']['n'] and np.array_equal(h[3], r['open_end']['ent']) and np.array_equal(h[4], r['open_end']['q'])
            res.append(same_eq and same_ev and same_pnl and same_open)
            worst = max(worst, int(P.capped.sum()))
        return all(res), f'10 random paths of 12 days (bars without a trade, the volume cap binding on {worst}+ fills of a path, gates, NaN vol, varying k, m, widen, N 20/6/3, fees 0/0.25%/0.1%, min10 and cexmin): daily equity, event log, closed pnl and open lots identical to lib_engine.harvest_engine on {sum(res)} of 10'
    R.run('L2-23d', 'with rest memory off the port equals lib_engine.harvest_engine lot for lot (as b4_core\'s port did)', d)
    def e():
        bad = []
        for kk in range(4):
            rng = rng_of(23, 200 + kk); n = 288 * 8; c = 60000. * np.exp(np.cumsum(rng.normal(0, 2e-3, n))); o = np.r_[c[0], c[:-1]]
            b5 = pd.DataFrame(dict(open=o, high=np.maximum(o, c) * 1.0015, low=np.minimum(o, c) * .9985, close=c, volume=np.full(n, 1e9)),
                              index=pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC'))
            r = port(b5, vol5=.015, Nfix=20)
            for row in r['events'][r['events'].side > 0].itertuples():
                if row.how == 1:
                    prev_max = float(b5.close.values[:row.bar].max())
                    if row.level > prev_max * (1 - .015) * (1 + 1e-12) and (r['lots'].loc[row.id].level == row.level): bad.append((kk, row.bar))
        return not bad, f'4 random paths: no resting level that filled exceeds the highest close before its bar x (1 - s0) (it was set from state known at the previous close): {not bad}'
    R.run('L2-23e', 'on random bars every filled level was set from closes before its bar (no same-bar anchor)', e)
    def f():
        with lib.temp_register() as REG:
            b5 = mkbars([(100, 100, 100, 100, 1e9), (100, 100, 97.9, 99, 1e9)])
            try: E.harvest_port(b5, np.full(2, .02)); refused = False
            except lib.UnregisteredTrial: refused = True
            key = REG.register('infrastructure', 'L2-23 port (test_r4)', dict(t='r4p'), ('2024-01-01', '2024-01-02'), [], kind='test', label='exploratory')
            ran = len(E.harvest_port(b5, np.full(2, .02), key=key, min_rule='min10', nrule=0, Nfix=4)['events']) == 1
        src = open(os.path.join(lib.HERE, 'lib_engine.py'), encoding='utf-8').read()
        cmt = 'V0.12 fix (L2-23; V0.11\'s harvest port' in src and 'out/B4 D-B4-3' in src
        try: E._harvest_port(b5, np.full(2, .02), min_rule='auto'); named = False
        except ValueError: named = True
        return refused and ran and cmt and named, f'the guarded entry refuses without a key {refused} and runs with one {ran}; a named minimum rule is required {named}; the fix names its V0.11 source {cmt}'
    R.run('L2-23f', 'the port is a guarded backtest entry point; named minimum rule; the fix comment', f)
    def g():
        # element 9: N = min(20, floor(value / (cexmin x 1.02))) set at each close, on flat bars (no trade happens: the level is never reached)
        out = []
        for budget, px, want in ((500., 60000., 20), (500., 94000., 20), (500., 126000., 14), (42.5, 40000., 4), (42.5, 60000., 2), (42.5, 100000., 1)):
            b5 = mkbars([(px, px, px, px, 1e9)] * 6)
            r = port(b5, budget=budget, min_rule='cexmin', nrule=1, Nfix=20)
            N = int(r['daily'].N.dropna().iloc[-1]); exp_ = min(20, int(budget / (max(10., .00026 * px) * 1.02)))
            out.append((budget, int(px), N, N == exp_ == want))
        return all(x[3] for x in out), '; '.join(f'sleeve {b} USD at {p:,}: N {n} (expected {"yes" if ok else "no"})' for b, p, n, ok in out) + ' (PREREG-2 2.6\'s lot arithmetic)'
    R.run('L2-23g', "element 9's lot rule at the close: N = min(20, floor(value / (cexmin x 1.02))), PREREG-2 2.6's numbers", g)
    def h():
        # unconstrained random bars: classify the first event where the port and hvgate.step(rest=...) part (later events follow from it)
        def first_div(N, kk):
            rng = rng_of(23, 500 + kk); n = 2000; c = 60000. * np.exp(np.cumsum(rng.normal(0, 2.5e-3, n))); o = np.r_[c[0], c[:-1]]
            hi = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 2e-3, n))); lo = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 2e-3, n)))
            b5 = mkbars(np.c_[o, hi, lo, c, np.full(n, 1e12)]); r = port(b5, vol5=.015, Nfix=N); ev, _ = hvgate_run(b5, vol=.015, N=N)
            P = r['events']; m = min(len(P), len(ev)); first = None
            for i in range(m):
                row = P.iloc[i]; e = ev[i]
                if row.bar != e[0] or row.side != (1 if e[1] == 'buy' else -1) or abs(row.px - e[3]) > 1e-11 * e[3] or abs(row.q - e[4]) > 1e-11 * e[4]: first = i; break
            if first is None and len(P) == len(ev): return 'equal'
            first = m if first is None else first
            b = min(int(P.iloc[first].bar) if first < len(P) else 10 ** 9, int(ev[first][0]) if first < len(ev) else 10 ** 9)
            pb = P[P.bar == b]; hb = [e for e in ev if e[0] == b]; tags = []
            if (pb.how == 2).any() or any(e[1] == 'buy' and e[6] == 'taker' for e in hb): tags.append('taker')
            if ((pb.side > 0).any() and (pb.side < 0).any()) or (any(e[1] == 'buy' for e in hb) and any(e[1] == 'sell' for e in hb)): tags.append('sell and buy')
            if (pb.side > 0).any():
                nopen = int(((P.bar < b) & (P.side > 0)).sum() - ((P.bar < b) & (P.side < 0)).sum())
                if len(P[(P.bar == b - 1) & (P.side > 0)]): tags.append('E1 buy after buy')
                if nopen > 0 and b5.close.values[b] != b5.close.values[b - 1]: tags.append('E2 moved-close fill')
                if nopen == 0 and b5.close.values[b] > b5.close.values[:b].max() * 1.005: tags.append('re-price in the fill bar')
            return ' & '.join(tags) or 'unclassified'
        c20 = {}; c1 = {}
        for kk in range(30):
            x = first_div(20, kk); c20[x] = c20.get(x, 0) + 1; y = first_div(1, kk); c1[y] = c1.get(y, 0) + 1
        ok = 'unclassified' not in c20 and c1 == {'equal': 30}
        return ok, f'30 unconstrained random paths of 2,000 bars: with N = 20 the first divergence is {c20}; with N = 1 (no lot sizing against open lots, no consecutive buys) {c1}'
    R.run('L2-23h', 'on unconstrained random bars every first divergence from hvgate.step is a classified case (E2 dominates); with one lot the two agree', h)


# ===================================================================================================================== four resolutions (L2-19)
@four_units('lib.flow_neutral_returns', 'lib.sleeve_returns')
def fu_sleeve(unit):
    D, ra, xa = synth_book(rng_of(21, 90), n=60, flows=True, unit=unit)
    S = lib.sleeve_returns(D.value, D.lots_value, D.close, D.flow); r = lib.flow_neutral_returns(D.value, D.flow)
    assert lib.epoch_s(S.index)[0] == int(pd.Timestamp('2024-01-02', tz='UTC').timestamp()) and np.all(np.diff(lib.epoch_s(S.index)) == 86400)
    assert S.index.equals(r.index) and np.max(np.abs(S.r.values - ra.values)) <= 1e-12
    return [S, r]

def r3_fixture_unit(unit):
    days1 = [pd.Timestamp('2019-01-01', tz='UTC') + pd.Timedelta(days=13 * i) for i in range(45)]
    L = r3_lots([x - pd.Timedelta(days=5) for x in days1] + [pd.Timestamp('2020-05-01', tz='UTC')], days1 + [None], list(np.linspace(-.01, .05, 45)) + [np.nan], [100.] * 45 + [97.])
    L['day0'] = pd.DatetimeIndex(L.day0).as_unit(unit); L['day1'] = pd.DatetimeIndex(L.day1).as_unit(unit)
    val = value_path('2014-01-01', '2021-01-01', {y: .1 for y in range(2014, 2022)}); val.index = val.index.as_unit(unit)
    close = pd.Series(100., index=pd.date_range('2014-01-01', '2021-01-01', freq='D', tz='UTC').as_unit(unit))
    return lib.r3_record(L, val, close, start=TS('2014-01-01', unit))

@four_units('lib.r3_record', 'lib.r3_gate', 'lib.r3_gate_series', 'lib.r3_gate_flags')
def fu_r3(unit):
    rc = r3_fixture_unit(unit)
    g1 = lib.r3_gate(rc, TS('2020-06-15', unit)); g2 = lib.r3_gate(rc, TS('2020-06-15 09:00', unit, 'Asia/Tokyo'))     # Tokyo 09:00 = 00:00 UTC
    gs = lib.r3_gate_series(rc, pd.date_range('2020-06-01', '2020-06-30', freq='D', tz='UTC').as_unit(unit))
    fl = lib.r3_gate_flags(gs, dict(J=(TS('2020-06-01', unit), TS('2020-06-30', unit))))
    # open at the close of 2020-06-14: the constructed open lot and the lot entered 2020-06-12 that closes on 2020-06-17
    assert g1 == g2 and g1['end'] == int(pd.Timestamp('2020-06-14', tz='UTC').timestamp()) // 86400 and g1['n_open'] == 2 and fl['J']['days'] == 30
    assert lib.epoch_s(gs.index)[0] == int(pd.Timestamp('2020-06-01', tz='UTC').timestamp())
    return [g1, gs, fl]

@four_units('lib_engine.engine_days', 'lib_engine._harvest_port')
def fu_port(unit):
    E = LE(); n = 288 * 3; i = np.arange(n); px = 60000 * (1 + .03 * np.sin(i / 60.))
    b5 = pd.DataFrame(dict(open=np.r_[px[0], px[:-1]], high=px * 1.002, low=px * .998, close=px, volume=np.full(n, 5.)),
                      index=pd.date_range('2024-01-01 00:05', periods=n, freq='5min', tz='UTC').as_unit(unit))
    day, days = E.engine_days(b5.index)
    r = E._harvest_port(b5, np.full(n, .02), budget=1000., fee_m=0., start=TS('2024-01-01 06:00', unit, 'Asia/Tokyo'), end=TS('2024-01-02', unit, None))
    assert day[0] == 0 and day[287] == 0 and day[288] == 1 and lib.epoch_s(days)[0] == int(pd.Timestamp('2024-01-01', tz='UTC').timestamp())
    assert r['s'] == 0 and r['e'] == 576 and lib.epoch_s(r['daily'].index)[-1] == int(pd.Timestamp('2024-01-02', tz='UTC').timestamp())     # Tokyo 06:00 = 2023-12-31 21:00 UTC
    ev = r['events']; assert len(ev) and all(lib.epoch_s(pd.DatetimeIndex(ev.t))[j] == lib.epoch_s(b5.index)[ev.bar.values[j]] for j in range(len(ev)))
    L = r['lots']                                                       # the lots table in a comparable form (NaN-safe arrays, stamps as indexes)
    return [day, days, r['daily'], ev, L[['bar0', 'level', 'ent', 'q', 'spent', 'tp', 'how', 'got', 'parts', 'pnl', 'bar1']].to_numpy(float),
            pd.DatetimeIndex(L.t0), pd.DatetimeIndex(L.day0), pd.DatetimeIndex(L.t1), pd.DatetimeIndex(L.day1)]

@four_units('lib_engine._end_bar', 'lib_engine._capv_bars', 'lib_engine.reset_dates', 'lib_engine.bench_key')
def fu_hooks(unit):
    E = LE(); b = pd.DataFrame(index=pd.date_range('2023-12-31 00:05', periods=288 * 4, freq='5min', tz='UTC').as_unit(unit))
    e = E._end_bar(dict(end=TS('2024-01-01 18:00', unit)), b, len(b)); e0 = E._end_bar({}, b, len(b))
    v = E._capv_bars(dict(cap_resets=[(TS('2024-01-01', unit), 85.), (TS('2024-01-02 09:00', unit, 'Asia/Tokyo'), 90.)]), b, len(b))
    rd = E.reset_dates(TS('2014-01-01', unit), TS('2016-06-30', unit, 'Asia/Tokyo'), 'year'); k = E.bench_key('V7ns', 85., 'cex0', TS('2022-01-01', unit), TS(S2_END, unit), 'year')
    assert e == 288 * 2 and e0 == len(b) and lib.epoch_s(b.index)[e - 1] == int(pd.Timestamp('2024-01-02', tz='UTC').timestamp())   # the bar stamped 2024-01-02 00:00 closes 2024-01-01
    assert np.flatnonzero(v).tolist() == [288, 288 * 2] and v[288] == 85. and v[576] == 90.                                        # Tokyo 09:00 = 00:00 UTC
    assert rd == [lib.T('2015-01-01'), lib.T('2016-01-01')]
    return [e, e0, v, rd, k]

@four_units('lib_engine.bench_run', 'lib_engine.bench_returns')
def fu_bench(unit):
    E = LE(); d = os.path.join(TMP4, f'bench_{unit}'); os.makedirs(d, exist_ok=True)
    idx = pd.date_range('2021-12-30', periods=400, freq='D', tz='UTC').as_unit(unit); c = pd.Series(100. * np.exp(np.linspace(0, .5, 400)), index=idx)
    seen = []
    def fake_run(ex, X=None, capital=None, start=None, min_rule=None, key=None, **kw):
        seen.append((X.get('end'), X.get('cap_resets'), start)); v = c[(c.index >= lib.T(start)) & (c.index <= lib.T(X.get('end')))] * capital / 100.
        a = pd.Series(0., index=idx); return dict(days=pd.DataFrame(dict(value=v)), L=None, set_aside=a, min_rule='cexmin')
    with lib.temp_register() as REG, patched(E, 'run', fake_run), patched(E, 'engine_close', lambda end=None: c[c.index <= lib.T(end)]), patched(lib, 'CACHE', d):
        key = REG.register('infrastructure', 'fu_bench', dict(t='fu'), ('2022-01-01', '2023-01-31'), [], kind='test', label='exploratory')
        x = E.bench_run('V7ns', 85., 'cex0', start=TS('2022-01-01', unit), end=TS('2023-01-31', unit, 'Asia/Tokyo'), resets='year', key=key)
        h = E.bench_run('hold', 85., 'cex0', start=TS('2022-01-01', unit), end=TS('2023-01-31', unit), resets='year', key=key)
    assert lib.T(seen[0][0]) == lib.T('2023-01-30 15:00') and seen[0][1] == [(lib.T('2023-01-01'), 85.)]       # Tokyo midnight = 15:00 UTC the day before
    assert lib.epoch_s(h['days'].index)[0] == int(pd.Timestamp('2021-12-31', tz='UTC').timestamp()) and h['set_aside'].loc[lib.T('2023-01-01')] > 0   # the start-day row
    rh = E.bench_returns(h); ru = c[(c.index >= lib.T('2021-12-31')) & (c.index <= lib.T('2023-01-31'))].pct_change().iloc[1:]
    assert np.max(np.abs(rh.values - ru.values)) <= 1e-12
    return [os.path.basename(x['path']), x['resets'], h['days'], rh]


def main(argv=()):
    R = Results('R4')
    want = set(a for a in argv if a.startswith('L2-')) or {'L2-14', 'L2-15', 'L2-21', 'L2-22', 'L2-23'}
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', category=RuntimeWarning)
        for k, fn in (('L2-21', t_l2_21), ('L2-22', t_l2_22), ('L2-23', t_l2_23), ('L2-14', t_l2_14), ('L2-15', t_l2_15)):
            if k in want: fn(R)
        if 'four' in argv or not any(a.startswith('L2-') for a in argv):
            names = ('lib.flow_neutral_returns', 'lib.sleeve_returns', 'lib.r3_record', 'lib.r3_gate', 'lib.r3_gate_series', 'lib.r3_gate_flags', 'lib_engine.engine_days',
                     'lib_engine._harvest_port', 'lib_engine._end_bar', 'lib_engine._capv_bars', 'lib_engine.reset_dates', 'lib_engine.bench_key', 'lib_engine.bench_run',
                     'lib_engine.bench_returns')
            res = l2t.run_four(names)
            for fn_, tests in sorted(res.items()):
                for tname, per, eq in tests:
                    R.check(f'L2-19:{fn_}', eq, f'{fn_}: equal outputs and checked stamps at s, ms, us, ns ({tname})', str(per) if not eq else '')
    R.save('test_r4')
    return R.exit_code()

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
