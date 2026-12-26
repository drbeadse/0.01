"""research_V0.11 batch B10, fix round 1 (adversarial verification of the registered B10 run: eight minor findings, no serious one).

b10_multi.py, b10_data.py and b10_universe.py are NOT edited (their SHA-256 are asserted equal to the registered files' named in B10.json);
lib*.py are not edited. No registered number is changed and no verdict is re-chosen. Every number this round adds is a descriptive reading
printed beside the registered cells. Everything below was fixed before this script's real run (2.13): the script was first run on synthetic
klines and synthetic engine paths with a throw-away register (`dev`), where its reproduction code is checked against b10_multi's own b102 /
b103. Stated before the real run: no reading below can change a verdict. Every F-MULTI arm needs the family gate (SPA p < 0.10 in S1 and
S2), which the registered cells miss (p 0.43 and 0.54) and which this round does not recompute; B10.2 also needs every 250 USD cell, where
every registered cell fails; B10.3 also needs U2 (D-B10-21).

Findings and what this round does (repeated in RESULTS_B10.md, 'Fix round 1' and 'Verification log'):
1. EXECUTION TIMING (finding 1; D-B10-23). The daily simulator (ETH sleeve, B10.3 basket) trades at the very close whose price produced the
   signal; the engine (BTC sleeves, V7ns, R5) rebalances its core only on the first 5-minute bar of the next UTC day (newday bars), at that
   bar's close, with the previous day's target (lib_engine.bar_of_day). The gap is therefore one 5-minute bar, not a day, but it favours the
   arm side (an instant fill at the signal's own price cannot be realised). Printed: (a) the engine's core-trade times of day (R5 runs:
   core trades only); (b) the Binance next-open vs close gap of the input klines (|open[t+1] / close[t] - 1|: ETH, and the basket's coins);
   (c) a bound from the other side: the ETH and basket signals (and the basket's member schedule and exit signals) shifted by one whole
   day and traded at the next close, every registered B10.2 cell (250 and 1,000 USD, both fees, S1 and S2) and every B10.3 cell. A
   one-day lag is far longer than the engine's 5 minutes, so it favours the benchmark: the registered cells and the lagged cells bracket
   a timing-matched comparison.
2. FIXED LOT AT 1,000 USD (finding 2; D-B10-24). PREREG 2.6 makes the fixed lot the default at 1,000 USD and reports the hook beside it;
   D-B10-7 used the price-dependent minimum at every capital. Printed: the 2.6 default at 1,000 USD, lib_engine's 'fixed' rule (10 USD
   minimum, no BTC-unit term; batch L's reading of 2.6 and A2) on every BTC engine run of a 1,000 USD account (B10.2's BTC half at 500
   USD and its benchmark at 1,000 USD; B10.3's V7ns) and, by the same rule, a flat 10 USD minimum in the daily simulator (the ETH half;
   the basket's BTC and ETH, which used 0.00026 BTC / 0.008 ETH): B10.2-D, B10.2-V, B10.3, both fees, S1 and S2.
3. COSTED 50/50 REBALANCE (finding 3; D-B10-25). D-B10-5 rebalanced the two halves to 50/50 daily at no cost. On one account a transfer T
   between halves is free in cash, but each half's target is its exposure x times its own value, so the giving half sells about x_give T
   and the receiving half buys about x_recv T. Charged here: T / V = |r_BTC-half - r_ETH-half| / 4 per day, cost = (fee + 2 bp) x
   (x_BTC-half + x_ETH-half) x T / V, with x the end-of-day exposures of the halves (the engine's exposure, the simulator's invested
   share); the 2% band is ignored (an upper bound on the extra trading). Every registered B10.2 cell. With the never-rebalanced sum
   (D-B10-5) on the other side, the two bracket a real 50/50 book.
4. ETH-HALF TURNOVER IN THE WINDOW (finding 4; D-B10-26). The registered table printed the ETH half's whole-run order count (with S2's
   60-day warm-up) beside per-year in-window counts. Recounted: orders inside [w0, w1] a year, for the ETH half (every B10.2 cell, 85 USD
   included) and, by the same rule, for the B10.3 basket (its registered column had the same mix). The simulator is a copy of b10_multi's
   sim_book that records each order's day (sim_book_rec); every copy run is asserted equal to b10_multi.sim_book (value path and counters).
5-7. Findings 5 (one read-only git status, disclosed), 6 (U2 not run, CEX.IO 403) and 7 (fixed candidate list, D-B10-1): no computation.
8. The 85 USD rows of B10.3 (finding 8): V7ns unscaled is printed from B10.json (report only, b10_report.py).

Reproduction (every registered B10.2 cell at 250 and 1,000 USD and every B10.3 cell): recomputed with b10_multi's own functions (matched,
cmp_cell, the engine runs with the price rule) and asserted equal to B10.json (point estimates, bootstrap t and p and CIs, max abs diff
<= 1e-9). No S3 row is computed (no vault_open).

Trial counting (2.9, 2.14): one infrastructure record (D-L7 convention; 'research' kind, family 'infrastructure', not a hypothesis test)
for the reproduction runs, the input timing checks and the in-window recount; and 8 counted F-MULTI variants (kind 'variant', note 'fix
round 1'), each registered before anything is computed and marked 'ran' after (descriptive readings, no verdict of their own):
B10.2-D / B10.2-V / B10.3 x one-day lag; B10.2-D / B10.2-V / B10.3 x the 2.6 fixed lot at 1,000 USD; B10.2-D / B10.2-V x costed rebalance.
They enter the register's F-MULTI count (N) from now on.
Outputs: out/B10/B10_fix1.json (every fix-round number and check), out/B10/run_log_fix1.txt; out/B10/B10.json gains a 'fix_round_1' key
(summary; the registered content is kept); RESULTS_B10.md is rewritten by b10_report.py.
Usage: python3 b10_fix1.py dev (synthetic data, throw-away register) | run (once, real data)."""
import os, sys, json, time, argparse
if __name__ == '__main__': os.environ.setdefault('OMP_NUM_THREADS', '1')
sys.dont_write_bytecode = True
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_engine as LE, lib_stats as LS
import b10_multi as M

REGISTERED = {'b10_multi.py': 'f058c3000c1946fabff98215a666b58c65d80405646b68f843bc88774ef63293',
              'b10_data.py': '77215140256d3ff2efeff3c16128b9d43620e0f31f15c3754153634355ba3df8',
              'b10_universe.py': '0de44ce4e3d43c46ef6fbed5e93cbe70fb4a08c4a8ceab28c8e1adac321e8195'}
DAY = M.DAY
FIX1_NOTE = 'fix round 1 (2.14): descriptive reading beside the registered cells; the registered verdict stands'
VARIANTS = [('B10.2-D', 'lag1'), ('B10.2-V', 'lag1'), ('B10.3', 'lag1'), ('B10.2-D', 'fixlot'), ('B10.2-V', 'fixlot'), ('B10.3', 'fixlot'),
            ('B10.2-D', 'rebalcost'), ('B10.2-V', 'rebalcost')]
VTEXT = dict(lag1='ETH / basket signals, member schedule and exits one day late (benchmark-favourable timing bound; finding 1)',
             fixlot='PREREG 2.6 default at 1,000 USD: fixed 10 USD minimum on every order of arm and benchmark (finding 2)',
             rebalcost='the daily 50/50 rebalance of the two halves charged at the cell fee + 2 bp (finding 3)')
INFRA_NAME = 'batch B10 fix round 1: reproduction of the registered B10.2 / B10.3 cells, timing input checks, in-window turnover (not a hypothesis test)'
LOGF = None

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files(): return M.code_files() + [os.path.join(HERE, 'b10_fix1.py')]

# ===================================================================================================================== the simulator with order days
def sim_book_rec(days, P, S, schedule, N, capital, fee, hs, min_units, min_usd=M.MIN_USD, band=M.BAND, exitm=None, lastday=None):
    """b10_multi.sim_book, line for line, plus the day index of every order (cnt['_odays']); asserted equal to sim_book on every use"""
    D, A = P.shape
    units = np.zeros(A); scash = np.zeros(A); active = np.zeros(A, bool); lastpx = np.full(A, np.nan)
    G = float(capital); V = np.empty(D); nm = np.zeros(D, np.int64); inv = np.empty(D); cashv = np.empty(D)
    cnt = dict(orders=0, buys=0, sells=0, skipped_min=0, exits=0, delist_exits=0, fees=0., spread=0., turnover=0.)
    od = []; sk = []; cur = [0]
    sched = {int(k): list(v) for k, v in schedule.items()}
    def mn(a, px): return max(min_usd, min_units[a] * px)
    def sell(a, u, px):
        nonlocal G
        pr = u * px * (1 - hs); f_ = pr * fee; G += pr - f_; units[a] -= u
        if units[a] < 1e-15: units[a] = 0.
        if active[a]: scash[a] += pr - f_
        cnt['orders'] += 1; cnt['sells'] += 1; cnt['fees'] += f_; cnt['spread'] += u * px * hs; cnt['turnover'] += u * px; od.append(cur[0])
    def buy(a, q, px):
        nonlocal G
        f_ = q * fee; units[a] += q / (px * (1 + hs)); G -= q + f_; scash[a] -= q + f_
        cnt['orders'] += 1; cnt['buys'] += 1; cnt['fees'] += f_; cnt['spread'] += q * hs / (1 + hs); cnt['turnover'] += q; od.append(cur[0])
    for t in range(D):
        cur[0] = t
        p = P[t]; ok = np.isfinite(p); lastpx[ok] = p[ok]
        if t in sched:
            Mm = [int(a) for a in sched[t]][:N]; Ms = set(Mm)
            for a in np.nonzero(units > 0)[0]:
                if a in Ms: continue
                if ok[a] and units[a] * p[a] >= mn(a, p[a]): sell(a, units[a], p[a])
                active[a] = False; scash[a] = 0.
            for a in np.nonzero(active)[0]:
                if a not in Ms: active[a] = False; scash[a] = 0.
            hold = units * np.where(np.isfinite(lastpx), lastpx, 0.)
            orphan = float(sum(hold[a] for a in np.nonzero(units > 0)[0] if a not in Ms))
            E = G + float(hold.sum()); sv = (E - orphan) / N
            active[:] = False; scash[:] = 0.
            for a in Mm:
                if not np.isfinite(lastpx[a]): continue
                active[a] = True; scash[a] = sv - hold[a]
        acts = list(np.nonzero(active)[0]); buys = []
        for a in acts:
            ex_rule = exitm is not None and bool(exitm[t, a])
            ex_list = lastday is not None and int(lastday[a]) == t and t < D - 1
            if ex_rule or ex_list:
                if units[a] > 0 and ok[a] and units[a] * p[a] >= mn(a, p[a]): sell(a, units[a], p[a])
                active[a] = False; scash[a] = 0.; cnt['exits'] += 1; cnt['delist_exits'] += int(ex_list and not ex_rule)
                continue
            if not ok[a]: continue
            s = S[t, a]; s = 0. if not np.isfinite(s) else min(max(s, 0.), 1.)
            h = units[a] * p[a]; sv_a = scash[a] + h; tgt = s * sv_a; d = tgt - h
            if abs(d) < band * max(sv_a, 0.) or abs(d) <= 1e-12: continue
            if d < 0:
                u = min(units[a], -d / p[a])
                if u * p[a] >= mn(a, p[a]): sell(a, u, p[a])
                else: cnt['skipped_min'] += 1; sk.append(t)
            else: buys.append((a, d))
        for a, d in buys:
            q = min(d, max(scash[a], 0.) / (1 + fee), max(G, 0.) / (1 + fee))
            if q >= mn(a, p[a]): buy(a, q, p[a])
            else: cnt['skipped_min'] += 1; sk.append(t)
        for a in np.nonzero((units > 0) & ~active)[0]:
            if ok[a] and units[a] * p[a] >= mn(a, p[a]): sell(a, units[a], p[a])
        hold = units * np.where(np.isfinite(lastpx), lastpx, 0.)
        V[t] = G + float(hold.sum()); nm[t] = int(active.sum()); inv[t] = float(hold.sum()) / V[t] if V[t] > 0 else 0.; cashv[t] = G
    cnt['_odays'] = np.array(od, np.int64); cnt['_sdays'] = np.array(sk, np.int64)
    return pd.DataFrame(dict(value=V, cash=cashv, members=nm, invested=inv), index=days), cnt

CHECKS = dict(sim_copies=0, sim_max_abs_diff=0.)
def checked_sim(*a, **k):
    """sim_book_rec, asserted equal to b10_multi.sim_book (value path, invested share and every counter)"""
    df, cnt = sim_book_rec(*a, **k); df0, cnt0 = M.sim_book(*a, **k)
    dv = float(np.nanmax(np.abs(df.value.values - df0.value.values))) if len(df) else 0.
    di = float(np.nanmax(np.abs(df.invested.values - df0.invested.values))) if len(df) else 0.
    bad = [x for x in cnt0 if not np.isclose(cnt0[x], cnt[x], rtol=0, atol=1e-9)]
    if dv > 1e-9 or di > 1e-12 or bad: raise RuntimeError(f'sim_book_rec differs from sim_book: value {dv}, invested {di}, counters {bad}')
    CHECKS['sim_copies'] += 1; CHECKS['sim_max_abs_diff'] = max(CHECKS['sim_max_abs_diff'], dv)
    return df, cnt

def in_window(cnt, days, w0, w1):
    """orders and minimum-skips inside [w0, w1] and their per-year rates (the orders_in convention of b10_multi)"""
    d = pd.DatetimeIndex(days); od = d[cnt['_odays']] if len(cnt['_odays']) else d[:0]; sd = d[cnt['_sdays']] if len(cnt['_sdays']) else d[:0]
    n = int(((od >= w0) & (od <= w1)).sum()); s = int(((sd >= w0) & (sd <= w1)).sum()); yrs = ((w1 - w0).days + 1) / 365.
    return dict(orders=n, orders_yr=n / yrs, skipped_min=s, orders_run_total=int(cnt['orders']))

def single_sleeve_rec(close, signal, start, end, capital, fee, hs, min_units_coin):
    """b10_multi.single_sleeve through checked_sim (also returns the counters with order days)"""
    days = M.drange(start, end)
    P = close.reindex(days).values.reshape(-1, 1).astype(float)
    S = np.round(signal.reindex(days).values.reshape(-1, 1).astype(float), 2)
    df, cnt = checked_sim(days, P, S, {0: [0]}, 1, capital, fee, hs, np.array([min_units_coin]))
    return dict(value=M.with_initial(df, capital), invested=df.invested, cnt=cnt, days=days)

def lagged(s, lag):
    """a daily series moved `lag` calendar days later (the value of close t used at close t + lag)"""
    s = s.copy(); s.index = s.index + lag * DAY; return s

def basket_var(Uv, run, w1, N, universe, freq, capital, fee, hs=M.HS_STRESS, lag=0, flat_min=False):
    """b10_multi.basket with (lag) the signals, the member schedule and the exit signals moved `lag` days later (each is acted on at the close
    `lag` days after the close that produced it; a delisting exit stays at the last kline) and (flat_min) a 10 USD minimum for every coin.
    lag = 0 and flat_min = False is b10_multi.basket (asserted in the reproduction)."""
    sch = Uv.schedule(run, w1, N, universe, freq)
    used = sorted(set(a for m in sch.values() for a in m))
    days = Uv.days[(Uv.days >= run) & (Uv.days <= w1)]
    if not used:
        df = pd.DataFrame(dict(value=capital, cash=capital, members=0, invested=0.), index=days)
        return dict(value=M.with_initial(df, capital), df=df, cnt=dict(orders=0, skipped_min=0, _odays=np.zeros(0, np.int64), _sdays=np.zeros(0, np.int64)), used=[], days=days)
    cols = {a: i for i, a in enumerate(used)}
    P = Uv.C.loc[days, used].values.astype(float)
    S = np.round(np.column_stack([Uv.signal(a).shift(lag).reindex(days).values for a in used]).astype(float), 2)
    X = Uv.exitm[used].shift(lag).fillna(False).astype(bool).loc[days].values if lag else Uv.exitm.loc[days, used].values
    lastd = np.array([int(np.searchsorted(days, Uv.last[a])) if Uv.last[a] <= days[-1] else len(days) + 10 for a in used])
    lastd = np.where(np.array([Uv.last[a] < days[-1] for a in used]), lastd, len(days) + 10)
    di = {t: i for i, t in enumerate(days)}
    sched = {}
    for t, m in sch.items():
        i = di[t] + lag
        if i < len(days): sched[i] = [cols[a] for a in m]
    minu = np.zeros(len(used)) if flat_min else np.array([M.MIN_UNITS.get(Uv.names[a][0], 0.) for a in used])
    df, cnt = checked_sim(days, P, S, sched, N, capital, fee, hs, minu, exitm=X, lastday=lastd)
    return dict(value=M.with_initial(df, capital), df=df, cnt=cnt, used=used, days=days)

# ===================================================================================================================== engine runs with a minimum rule
class FixMixin:
    def engine2(self, key, kind, ex, cap, start, r5=None, rule='price'):
        if rule == 'price': return self.engine(key, kind, ex, cap, start, r5=r5)
        return self.engine_fixed(key, kind, ex, cap, start, r5)

class FixReal(FixMixin, M.Real):
    def __init__(self): super().__init__(); self.engf = {}
    def engine_fixed(self, key, kind, ex, cap, start, r5=None):
        """b10_multi.Real.engine with lib_engine's 'fixed' minimum (10 USD, no BTC-unit term): PREREG 2.6's default at 1,000 USD"""
        k = (kind, ex, float(cap), str(M.T(start).date()))
        if k in self.engf: lib.register().require(key); return self.engf[k]
        X = dict(minabs=M.MIN_USD, minbtc=0.); kw = dict(short=0., no_rf=True)
        if kind == 'R5': X['f'] = M.replace_hook(r5, self.idx()); kw['share'] = 0.
        elif kind != 'V7ns': raise ValueError(kind)
        r = LE.run(ex, X=X, capital=cap, start=str(M.T(start).date()), key=key, min_rule='fixed', **kw)
        d = r['days']; d = d[d.index <= lib.LAST_FULL]; L = r['L']
        out = dict(value=d.value.astype(float), exposure=d.exposure.astype(float), order_times=pd.DatetimeIndex(L.time), track=np.asarray(L.track))
        self.engf[k] = out; return out
    def core_times(self, key, start):
        """time of day of the R5 engine's trades (share 0: core trades only) at 1,000 USD, cex0, run from `start`: an input check of the
        engine's execution timing, no outcome"""
        X = dict(minabs=M.MIN_USD, minbtc=M.MIN_UNITS['BTC'], f=M.replace_hook(M.r5_donch_ens(self.btc_close()), self.idx()))
        r = LE.run('cex0', X=X, capital=1000., start=str(M.T(start).date()), key=key, min_rule='price', short=0., no_rf=True, share=0.)
        L = r['L']; tt = pd.DatetimeIndex(L.time); core = np.asarray(L.track) == 'CORE'
        tod = (tt[core] - tt[core].normalize()).total_seconds() / 60.
        vc = pd.Series(tod).value_counts()
        return dict(n_trades=int(len(L)), n_core=int(core.sum()), minutes_after_midnight_top=[(float(m), int(c)) for m, c in vc.head(5).items()],
                    share_first_bar=float((tod <= 5.).mean()) if core.sum() else None, bar_minutes=5)

class FixSynth(FixMixin, M.Synth):
    def engine_fixed(self, key, kind, ex, cap, start, r5=None):
        return self.engine(key, kind, ex, cap * (1 + 1e-7), start, r5=r5)     # a different synthetic path (dev only)
    def core_times(self, key, start): return dict(note='synthetic: no engine')

# ===================================================================================================================== comparisons
NUM = ('d_cvar_pt', 'd_maxdd_pt', 'd_cagr_pt', 'd_calmar_pt', 'cumret_diff', 'k_arm_mean', 'k_bench_mean')
def flat_nums(c):
    o = {k: c.get(k) for k in NUM}; o['n'] = c.get('n')
    for k in ('arm', 'bench'): o[k + '_cagr'] = (c.get(k) or {}).get('cagr'); o[k + '_maxdd'] = (c.get(k) or {}).get('maxdd'); o[k + '_cvar5'] = (c.get(k) or {}).get('cvar5')
    for k in ('dcvar', 'dmaxdd'):
        x = c.get(k) or {}
        for f in ('est', 'se', 't', 'p'): o[f'{k}_{f}'] = x.get(f)
        for f in ('ci95',): v = x.get(f) or (None, None); o[f'{k}_{f}_lo'] = v[0]; o[f'{k}_{f}_hi'] = v[1]
    o['d_p_one'] = (c.get('d') or {}).get('p_one')
    return o

def maxdiff(a, b):
    fa, fb = flat_nums(a), flat_nums(b); m = 0.; worst = None
    for k in fa:
        x, y = fa[k], fb.get(k)
        if x is None and y is None: continue
        if x is None or y is None: return float('inf'), k
        x, y = float(x), float(y)
        if not (np.isfinite(x) or np.isfinite(y)): continue
        dd = abs(x - y)
        if dd > m: m = dd; worst = k
    return m, worst

def slim(c):
    """a cell without its daily series, for the JSON"""
    return {k: v for k, v in c.items() if not k.startswith('_')}

def sub103(Mx):
    out = {}
    for sp, (a, b) in M.SUB103.items():
        Ms = Mx[(Mx.index >= a) & (Mx.index <= b)]; x, y = Ms.a.values, Ms.b.values
        out[sp] = dict(n=int(len(Ms)), d_cvar_pt=float(LS.cvar(x) - LS.cvar(y)), cumret_diff=float(np.prod(1 + x) - np.prod(1 + y)), met=bool(LS.cvar(x) - LS.cvar(y) >= 0 and np.prod(1 + x) - np.prod(1 + y) >= 0))
    return out

def open_close_gap(assets, ids, w0, w1):
    """|open[t+1] / close[t] - 1| of the input klines (consecutive kline days only), pooled over `ids`, days in [w0, w1]: an input check"""
    g = []
    for a in ids:
        x = assets[a]; x = x[(x.index >= w0 - DAY) & (x.index <= w1)]
        if len(x) < 2: continue
        nxt = x.index[1:]; prv = x.index[:-1]; okd = (nxt - prv) == DAY
        r = np.abs(x.open.values[1:][okd] / x.close.values[:-1][okd] - 1)
        g.append(r[np.isfinite(r)])
    g = np.concatenate(g) if g else np.zeros(0)
    if not len(g): return dict(n=0)
    return dict(n=int(len(g)), median=float(np.median(g)), mean=float(np.mean(g)), q99=float(np.quantile(g, .99)), share_zero=float((g == 0).mean()), share_le_1bp=float((g <= 1e-4).mean()))

# ===================================================================================================================== compute
def compute(P, KF, Kinf, J=None, ref=None):
    """KF: {(arm, variant): key}; J: the registered B10.json (real) or None; ref: {'B102': ..., 'B103': ...} from b10_multi's own functions
    on the same synthetic data (dev) for the reproduction check"""
    t0 = time.time(); out = dict(b102={}, b103={}, repro={}, turnover102={}, turnover103={}, rebal={}, timing={})
    assets, names, splits, joins = P.load(end=M.END_IS)
    btc_c = P.btc_close(); btc_is = btc_c[btc_c.index <= M.END_IS]
    eth_id = max((a for a in assets if a.startswith('ETHUSDT#')), key=lambda a: len(assets[a]))
    eth_c = assets[eth_id].close
    rb5 = M.r5_donch_ens(btc_is); re5 = M.r5_donch_ens(eth_c)
    W = M.b102_windows(re5)
    log('data ready', len(assets), 'assets', round(time.time() - t0), 's')
    seed2, seed3 = M.SEEDS['B10.2'], M.SEEDS['B10.3']
    rep = []
    # ------------------------------------------------------------------ B10.2
    for w, d in W.items():
        for cap in M.CAPS102 + M.FEAS102:
            for fk, fd in M.FEES.items():
                fee = fd['fee']; c_lbl = f'{int(cap)}|{fk}|{w}'
                eh = single_sleeve_rec(eth_c, re5, d['run'], d['w1'], cap / 2., fee, M.SLIP, M.MIN_UNITS['ETH'])
                r_e = M.ret_of(eh['value'])
                out['turnover102'][c_lbl] = dict(eth_half=in_window(eh['cnt'], eh['days'], d['w0'], d['w1']))
                if cap not in M.CAPS102: continue
                el = single_sleeve_rec(eth_c, lagged(re5, 1), d['run'], d['w1'], cap / 2., fee, M.SLIP, M.MIN_UNITS['ETH'])
                r_el = M.ret_of(el['value'])
                if cap == 1000.:
                    ef = single_sleeve_rec(eth_c, re5, d['run'], d['w1'], cap / 2., fee, M.SLIP, 0.)
                    r_ef = M.ret_of(ef['value'])
                    out['turnover102'][c_lbl]['eth_half_fixlot'] = in_window(ef['cnt'], ef['days'], d['w0'], d['w1'])
                out['turnover102'][c_lbl]['eth_half_lag1'] = in_window(el['cnt'], el['days'], d['w0'], d['w1'])
                for arm, kind in (('B10.2-D', 'R5'), ('B10.2-V', 'V7ns')):
                    half = P.engine2(Kinf, kind, fd['ex'], cap / 2., d['run'], r5=rb5); full = P.engine2(Kinf, kind, fd['ex'], cap, d['run'], r5=rb5)
                    vh = half['value']; vh = vh[vh.index <= d['w1']]; vf = full['value']; vf = vf[vf.index <= d['w1']]
                    r_h = M.ret_of(vh); r_f = M.ret_of(vf)
                    j = pd.concat([r_h.rename('h'), r_e.rename('e')], axis=1, join='inner'); r_arm = .5 * j.h + .5 * j.e
                    # reproduction (the registered cell)
                    c0 = M.cmp_cell(M.matched(r_arm, r_f, d['w0'], d['w1']), Kinf, seed2, boot=True)
                    regc = (J['B102']['cells'].get(f'{arm}|{c_lbl}') if J is not None else ref['B102']['cells'].get((arm, cap, fk, w)))
                    md, wk = maxdiff(c0, regc); rep.append(md); out['repro'][f'{arm}|{c_lbl}'] = dict(max_abs_diff=md, worst=wk)
                    cells = out['b102'].setdefault(arm, {})
                    # (finding 3) costed daily 50/50 rebalance
                    xe = eh['invested']; xh = half['exposure']
                    jj = pd.concat([r_h.rename('h'), r_e.rename('e'), xh.rename('xh'), xe.rename('xe')], axis=1, join='inner')
                    if len(jj) != len(j) or jj.isna().any().any(): raise RuntimeError(f'rebalance join: {len(jj)} of {len(j)} days, NaN {int(jj.isna().sum().sum())}')
                    tv = (jj.h - jj.e).abs() / 4.; trade = (jj.xh + jj.xe) * tv; cost = (fee + M.SLIP) * trade
                    r_c = .5 * jj.h + .5 * jj.e - cost
                    if not np.allclose((.5 * jj.h + .5 * jj.e).values, r_arm.reindex(jj.index).values, atol=1e-15): raise RuntimeError('rebalance join changed r_arm')
                    cc = M.cmp_cell(M.matched(r_c, r_f, d['w0'], d['w1']), KF[(arm, 'rebalcost')], seed2, boot=True)
                    cc['own'], cc['own_ok'] = M.own_102(cc)
                    inw = (jj.index >= d['w0']) & (jj.index <= d['w1']); yrs = ((d['w1'] - d['w0']).days + 1) / 365.
                    cc['rebalance'] = dict(transfer_per_year=float(tv[inw].sum() / yrs), traded_per_year=float(trade[inw].sum() / yrs), cost_per_year=float(cost[inw].sum() / yrs),
                                           cost_rate=fee + M.SLIP, mean_exposure_btc_half=float(jj.xh[inw].mean()), mean_exposure_eth_half=float(jj.xe[inw].mean()))
                    cells.setdefault('rebalcost', {})[c_lbl] = cc
                    # (finding 1) one-day-lag ETH execution
                    jl = pd.concat([r_h.rename('h'), r_el.rename('e')], axis=1, join='inner')
                    cl = M.cmp_cell(M.matched(.5 * jl.h + .5 * jl.e, r_f, d['w0'], d['w1']), KF[(arm, 'lag1')], seed2, boot=True)
                    cl['own'], cl['own_ok'] = M.own_102(cl)
                    cells.setdefault('lag1', {})[c_lbl] = cl
                    # (finding 2) the 2.6 fixed lot at 1,000 USD
                    if cap == 1000.:
                        hf = P.engine2(KF[(arm, 'fixlot')], kind, fd['ex'], cap / 2., d['run'], r5=rb5, rule='fixed')
                        ff = P.engine2(KF[(arm, 'fixlot')], kind, fd['ex'], cap, d['run'], r5=rb5, rule='fixed')
                        vhf = hf['value']; vhf = vhf[vhf.index <= d['w1']]; vff = ff['value']; vff = vff[vff.index <= d['w1']]
                        jf = pd.concat([M.ret_of(vhf).rename('h'), r_ef.rename('e')], axis=1, join='inner')
                        cf = M.cmp_cell(M.matched(.5 * jf.h + .5 * jf.e, M.ret_of(vff), d['w0'], d['w1']), KF[(arm, 'fixlot')], seed2, boot=True)
                        cf['own'], cf['own_ok'] = M.own_102(cf)
                        cf['turnover'] = dict(arm_btc_half=M.orders_in(hf['order_times'], d['w0'], d['w1']), arm_eth_half=out['turnover102'][c_lbl]['eth_half_fixlot'],
                                              bench=M.orders_in(ff['order_times'], d['w0'], d['w1']))
                        cells.setdefault('fixlot', {})[c_lbl] = cf
                log('B10.2', c_lbl, 'done', round(time.time() - t0), 's')
    # ------------------------------------------------------------------ B10.3 (U1; U2 not run, D-B10-21)
    Uv = M.Universe(assets, names, None, M.END_IS)
    W3 = M.b103_windows()
    used_all = set()
    for w, d in W3.items():
        for fk, fd in M.FEES.items():
            fee = fd['fee']; c_lbl = f'U1|{fk}|{w}'; cap = 1000.
            bench = P.engine2(Kinf, 'V7ns', fd['ex'], cap, d['run']); vb = bench['value']; vb = vb[vb.index <= d['w1']]; r_b = M.ret_of(vb)
            bk = basket_var(Uv, d['run'], d['w1'], M.MAIN_SPEC[0], 'U1', M.MAIN_SPEC[1], cap, fee)
            bk0 = M.basket(Uv, d['run'], d['w1'], M.MAIN_SPEC[0], 'U1', M.MAIN_SPEC[1], cap, fee)
            if float(np.abs(bk['value'].values - bk0['value'].values).max()) > 1e-9: raise RuntimeError('basket_var(lag 0) differs from b10_multi.basket')
            used_all |= set(bk['used'])
            Mx = M.matched(M.ret_of(bk['value']), r_b, d['w0'], d['w1'])
            c0 = M.cmp_cell(Mx, Kinf, seed3, boot=True)
            regc = J['B103']['cells'].get(c_lbl) if J is not None else ref['B103']['cells'].get(('U1', fk, w))
            md, wk = maxdiff(c0, regc); rep.append(md); out['repro'][f'B10.3|{c_lbl}'] = dict(max_abs_diff=md, worst=wk)
            out['turnover103'][c_lbl] = dict(basket=in_window(bk['cnt'], bk['days'], d['w0'], d['w1']), bench=M.orders_in(bench['order_times'], d['w0'], d['w1']))
            cells = out['b103']
            bl = basket_var(Uv, d['run'], d['w1'], M.MAIN_SPEC[0], 'U1', M.MAIN_SPEC[1], cap, fee, lag=1)
            Ml = M.matched(M.ret_of(bl['value']), r_b, d['w0'], d['w1'])
            cl = M.cmp_cell(Ml, KF[('B10.3', 'lag1')], seed3, boot=True); cl['own'], cl['own_ok'] = M.own_103(cl)
            cl['basket_orders'] = in_window(bl['cnt'], bl['days'], d['w0'], d['w1'])
            if w == 'S2': cl['sub'] = sub103(Ml)
            cells.setdefault('lag1', {})[c_lbl] = cl
            bf = basket_var(Uv, d['run'], d['w1'], M.MAIN_SPEC[0], 'U1', M.MAIN_SPEC[1], cap, fee, flat_min=True)
            bnf = P.engine2(KF[('B10.3', 'fixlot')], 'V7ns', fd['ex'], cap, d['run'], rule='fixed'); vbf = bnf['value']; vbf = vbf[vbf.index <= d['w1']]
            Mf = M.matched(M.ret_of(bf['value']), M.ret_of(vbf), d['w0'], d['w1'])
            cf = M.cmp_cell(Mf, KF[('B10.3', 'fixlot')], seed3, boot=True); cf['own'], cf['own_ok'] = M.own_103(cf)
            cf['basket_orders'] = in_window(bf['cnt'], bf['days'], d['w0'], d['w1']); cf['bench_orders'] = M.orders_in(bnf['order_times'], d['w0'], d['w1'])
            if w == 'S2': cf['sub'] = sub103(Mf)
            cells.setdefault('fixlot', {})[c_lbl] = cf
            log('B10.3', c_lbl, 'done', round(time.time() - t0), 's')
    out['repro_max_abs_diff'] = float(max(rep)) if rep else None
    # ------------------------------------------------------------------ timing input checks (no outcome)
    out['timing']['engine_core_trades'] = P.core_times(Kinf, W['S2']['run'])
    out['timing']['binance_next_open_vs_close'] = dict(
        ETH_S1=open_close_gap(assets, [eth_id], W['S1']['w0'], W['S1']['w1']), ETH_S2=open_close_gap(assets, [eth_id], W['S2']['w0'], W['S2']['w1']),
        basket_coins_2019_2025=open_close_gap(assets, sorted(used_all), W3['S1']['w0'], W3['S2']['w1']))
    out['sim_checks'] = dict(CHECKS); out['elapsed_s'] = time.time() - t0
    return out

def summarize(fx):
    """own-rule tallies per variant (descriptive)"""
    s = {}
    for arm, vs in fx['b102'].items():
        for v, cells in vs.items():
            s[f'{arm}|{v}'] = dict(cells=len(cells), own_met=int(sum(bool(c['own_ok']) for c in cells.values())),
                                   cvar_better=int(sum(bool(c['own']['cvar_better']) for c in cells.values())),
                                   max_dcvar_t=max((c['dcvar']['t'] for c in cells.values() if c['dcvar'].get('t') is not None), default=None))
    for v, cells in fx['b103'].items():
        s[f'B10.3|{v}'] = dict(cells=len(cells), own_met=int(sum(bool(c['own_ok']) for c in cells.values())),
                               cvar_better=int(sum(bool(c['own']['cvar_better']) for c in cells.values())),
                               max_dcvar_t=max((c['dcvar']['t'] for c in cells.values() if c['dcvar'].get('t') is not None), default=None),
                               sub_met=[x['met'] for c in cells.values() for x in (c.get('sub') or {}).values()])
    return s

def register_fix(REG):
    Kinf = REG.register('infrastructure', INFRA_NAME, dict(batch='B10', stage='fix1-infra', prereg=lib.check_prereg()), ('2017-08-17', '2025-12-08'), code_files(),
                        kind='research', note='infrastructure of batch B10 fix round 1 (D-L7 convention): reproduction of the registered cells, timing input checks, in-window turnover; no arm rerun, no S3 row')
    KF = {}
    for arm, v in VARIANTS:
        i = M.ARM_INFO[arm]
        KF[(arm, v)] = REG.register('F-MULTI', f'{arm}-{v}-fix1 {i["hyp"]}: batch B10 (multi-asset trend at matched risk), fix round 1: {VTEXT[v]}',
                                    dict(M.arm_config(arm), fix_round=1, variant=v), ('2017-08-17', '2025-12-08'), code_files(), kind='variant', note=FIX1_NOTE)
    return Kinf, KF

def mark_ran(REG, KF, fx):
    sm = summarize(fx)
    for (arm, v), k in KF.items():
        if arm.startswith('B10.2'): prim = fx['b102'][arm][v].get('1000|f0|S2')
        else: prim = fx['b103'][v].get('U1|f0|S2')
        t = (prim or {}).get('dcvar', {}).get('t'); t = float(t) if t is not None and np.isfinite(t) else None
        x = sm[f'{arm}|{v}']
        REG.update(k, 'ran', sr=t, n=(prim or {}).get('n'), note=f"{FIX1_NOTE}; own rule met in {x['own_met']} of {x['cells']} cells; dCVaR > 0 in {x['cvar_better']}; max dCVaR t {x['max_dcvar_t']}")
    return sm

def run(real=True, seed=7):
    global LOGF
    t0 = time.time()
    outdir = M.OUTD if real else os.path.join(lib.SCRATCH, 'rB10_fix1_dev'); os.makedirs(outdir, exist_ok=True)
    LOGF = os.path.join(outdir, 'run_log_fix1.txt')
    pre = lib.check_prereg(); lib.check_snapshot()
    have = {f: lib.sha256_file(os.path.join(HERE, f)) for f in REGISTERED}
    if have != REGISTERED: raise SystemExit(f'a registered B10 file changed: {have}')
    J = json.load(open(os.path.join(M.OUTD, 'B10.json')))
    if any(J['code_sha256'].get(f) != h for f, h in REGISTERED.items()) or J.get('synthetic'): raise SystemExit('B10.json does not name the registered files')
    if real and 'fix_round_1' in J: raise SystemExit('fix round 1 already ran: a rerun must be registered as a further counted variant')
    log('PREREG', pre[:16], 'registered files unchanged', 'real' if real else f'synthetic seed {seed}')
    REG = lib.register()
    Kinf, KF = register_fix(REG); log('registered infrastructure', Kinf[:16], 'and', len(KF), 'F-MULTI variants')
    if real:
        P = FixReal(); fx = compute(P, KF, Kinf, J=J)
    else:
        P = FixSynth(seed)
        Kd = dict(infra=Kinf, **{a: M.register_arm(REG, a) for a in ('B10.2-D', 'B10.2-V', 'B10.3')})
        assets, names, _, _ = P.load(end=M.END_IS); btc = P.btc_close(); btc = btc[btc.index <= M.END_IS]
        eth = assets[max((a for a in assets if a.startswith('ETHUSDT#')), key=lambda a: len(assets[a]))].close
        ref = dict(B102=M.b102(P, Kd, btc, eth, None), B103=M.b103(P, Kd, M.Universe(assets, names, None, M.END_IS), specs=False, feas=False, unis=('U1',)))
        fx = compute(P, KF, Kinf, J=None, ref=ref)
    if fx['repro_max_abs_diff'] is None or fx['repro_max_abs_diff'] > 1e-9:
        raise RuntimeError(f"registered cells not reproduced: max abs diff {fx['repro_max_abs_diff']}: {fx['repro']}")
    log('reproduction max abs diff', fx['repro_max_abs_diff'], 'sim copies checked', fx['sim_checks'])
    sm = mark_ran(REG, KF, fx); REG.update(Kinf, 'ran', note=f"B10 fix round 1: reproduction max abs diff {fx['repro_max_abs_diff']:.2e}; {fx['sim_checks']['sim_copies']} simulator copies equal to sim_book")
    fx.update(summary=sm, time=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), prereg_sha256=pre, prereg_sha256_after=lib.check_prereg(),
              keys=dict(infra=Kinf, **{f'{a}|{v}': k for (a, v), k in KF.items()}),
              code_sha256={os.path.basename(p): lib.sha256_file(p) for p in [os.path.join(HERE, 'b10_fix1.py')] + [os.path.join(HERE, f) for f in REGISTERED]},
              elapsed_s=round(time.time() - t0, 1), real=real, variants={f'{a}|{v}': VTEXT[v] for a, v in VARIANTS})
    log('summary', json.dumps(M.tidy(sm), default=str))
    fxj = M.tidy(fx)
    if real:
        with open(os.path.join(M.OUTD, 'B10_fix1.json'), 'w') as f: json.dump(fxj, f, indent=1, default=str)
        J['fix_round_1'] = dict(file='out/B10/B10_fix1.json', keys=fxj['keys'], summary=fxj['summary'], repro_max_abs_diff=fx['repro_max_abs_diff'],
                                verdicts_changed=[], note='descriptive readings beside the registered cells; no verdict re-chosen')
        with open(os.path.join(M.OUTD, 'B10.json'), 'w') as f: json.dump(J, f, indent=1, default=str)
        log('written', os.path.join(M.OUTD, 'B10_fix1.json'), 'and the fix_round_1 key of B10.json')
    else:
        with open(os.path.join(outdir, 'B10_fix1_dev.json'), 'w') as f: json.dump(fxj, f, indent=1, default=str)
        log('dev written', outdir)
    log('done', round(time.time() - t0, 1), 's')
    return fx

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('mode', choices=['dev', 'run']); ap.add_argument('--seed', type=int, default=7)
    a = ap.parse_args()
    if a.mode == 'dev':
        with lib.temp_register():
            run(real=False, seed=a.seed)
    else:
        run(real=True)
