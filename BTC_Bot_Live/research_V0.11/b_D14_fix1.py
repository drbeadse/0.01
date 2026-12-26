"""research_V0.11 batch D14, fix round 1 (PREREG 2.14), run once after the registered run (out/D14/D14.json exists, no 'fix1' in it).

The adversarial verifier's findings on D14 and what this module does about them (RESULTS_D14.md, 'Verification log'):

(1) serious, D14.4 (b), D-D14-7. PREREG section 26: "4 tranches deciding 6 hours apart, each holding 1/4 of the target, net of the extra
    trades and spread". The registered run built 4 independent sub-accounts, each starting with 1/4 of the capital and never brought back
    to 1/4, and summed them; over 2014-2025 the sub-accounts drift apart (end weights 0.09..0.50 inside an account), so the account is no
    longer 4 tranches each holding 1/4, and the summed account's CAGR gains from summing compounding books (the verifier: 0.27..2.22
    points above the mean CAGR of its own sub-books). That construction departs from the PREREG wording; it is treated as a construction
    bug under 2.14, and every arm of D14.4 (b) (accounts 1,000, 250 and 1,000 'fixed' USD at cex0 and cex25) is rerun with a single
    account, as one counted variant (2.9; kind variant, note rerun). The registered D14.4 (b) line is archived as superseded.
    Not blind (stated in RESULTS): this construction was written after the registered result and the verifier's reset readings (which
    fail the rule) were known; it is fixed by the PREREG text, not by an outcome, and it is the reading the verifier's fix names.

    THE DECIDING CONSTRUCTION, 'single account' (D-D14-10). One account (one cash balance, one ledger, one minimum per order, fees and 2 bp
    slippage per order) and 4 tranches k = 0..3 deciding at hours o + 6k (o = 0..5, the 6 schedules of D-D14-7). Each tranche keeps its
    own core BTC inventory b_k and its own range bid (its order state, fill and holding q_k), all on its own clock exactly as the frozen
    V7ns engine (reverse_bot_v7.engine with lib_engine's hooks: band 2%, minimum max(10 USD, 0.00026 BTC x price) or the fixed 10 USD,
    short 0, no interest). "Each holding 1/4 of the target": at tranche k's daily decision (its newday bar) the account value
    W = cash + (sum_j b_j + sum_j q_j) x close is computed and tranche k's quarter is Wq = W / 4; the tranche's core order is
    d = E_k x Wq - b_k x close (E_k = its own target), placed if |d| >= 2% of Wq and |d| >= the minimum (the frozen rule on the quarter),
    capped by the bar's volume limit (capd x daily volume x close), a buy also by the tranche's free cash max(0, min(cash, Wq - (b_k + q_k)
    x close)) and a sell by b_k. Its range bid is sized as the frozen bid on its quarter: notional min(share x free cash of the quarter,
    caps x daily volume / 6 x close) at its window start, filled at its level (maker fee) if the account's cash allows, sold at the close
    (taker) after its holding windows. So each tranche is brought back to 1/4 of the account at each of its decisions, and the trades
    that re-sizing needs are real orders, charged with fees and spread ("net of the extra trades and spread"). Within one 5-minute bar
    the tranches act in the order k = 0..3; between bars nothing is netted (tranches decide at different hours). The account is marked at
    each real UTC day's engine close (the D14.4 common clock, D-D14-9). With one tranche (N = 1, weight 1) this engine is the frozen
    engine line for line; it is checked to reproduce all 288 registered single-hour books of D14.4 (24 clocks x 6 books x 2 costs).
    Rule (unchanged, D-D14-8): SD(CAGR) and SD(MaxDD) across the 6 tranched schedules each <= 50% of those across the 24 single hours of
    the same capital and minimum rule (the registered D14.4 (a) books) AND median tranched CAGR >= median single-hour CAGR, at 1,000 USD,
    at cex0 AND cex25 -> tranching listed for accounts >= 1,000 USD (register passed); otherwise not listed, timing luck accepted
    (failed). The CAGR-only reading of "dispersion" is printed beside, as before.

    REPORTED BESIDE (decide nothing; the verdict is reading-dependent if any of them disagrees, and RESULTS says so):
    'pooled'      one core inventory for the whole account: at tranche k's decision its target E_k replaces its previous one and the
                  account rebalances its core to mean_k(E_k) x W (band 2% of W, minimum per order; a tranche that has not decided yet
                  counts with target 0); range bids per tranche as above, free cash of a quarter = min(cash, Wq (1 - E_k)). This nets
                  the tranches' changes and drift inside one order (the netting the verifier mentions).
    'sub-accounts' the registered construction (D-D14-7), recomputed as the sum of the 4 sub-books (checked equal to D14.json).
    'reset D/M/Q/Y' the verifier's readings: the same 4 sub-books' daily returns with the tranches set back to 1/4 of the account after
                  each UTC day / month / quarter / year close (virtual: the trades that re-sizing would need are not charged).

(2) minor, D14.2: no change of method; the mean-of-the-two agreements reading is added to the reading-dependence flag (report only).
(3) minor, D14.4 (b): the minimum-order caveats are kept next to the verdict and the owner item (report only); a later PREREG could use
    rolling start dates or a capped account size.
(4) minor, header wording. This rerun reads Coin Metrics from a copy of frozen/cm_btc.csv cut at 2025-12-08 (scratch; frozen/ is not
    edited), passes a zero interest series and no funding series (both enter V7ns as zero: no_rf and short 0), and loads no cached
    benchmark or input from cache/; the Bitstamp minutes are read by UTC calendar day through 2025-12-09 and cut at 2025-12-09 00:00 UTC
    on load (the same provider as the registered run). The N = 1 check therefore also shows that no Coin Metrics row after 2025-12-08
    changes any D14.4 book. Before the rerun, an outcome-free input check (`check`) compared the engine inputs of clocks 0 and 23 built
    with the full and with the cut Coin Metrics file (every array the engine reads, both costs).

Development on synthetic data with a throw-away register (`python3 b_D14_fix1.py dev`, 2.13: day-permuted minutes, synthetic Coin Metrics),
where the N = 1 engine is also checked against b_D14.book (lib_engine.run) on the same synthetic inputs. b_D14.py, lib*.py and frozen/ are
imported, not edited. At most 2 worker processes with 1 thread each; no download."""
import os, sys, json, time, math, shutil, copy, traceback
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ[_v] = '1'
import multiprocessing as mp
import numpy as np, pandas as pd
from numba import njit
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib
import lib_stats as LS
import lib_engine as LE
import b_D14 as M

FIX = 'fix1'
OUTD = M.OUTD
TMPF = os.path.join(lib.SCRATCH, 'd14fix1tmp')
COSTS = M.COSTS
OFFSETS = M.OFFSETS
ACCOUNTS = {'1000': dict(capital=1000., rule='price', single='1000p', sub='250p', role='decides'),
            '250': dict(capital=250., rule='price', single='250p', sub='62.5p', role='feasibility report'),
            '1000-fixed': dict(capital=1000., rule='fixed', single='1000f', sub='250f', role='reported (2.6 default minimum at 1,000 USD)')}
MODES = {'single account': 0, 'pooled': 1}
DECIDES = 'single account'
RESETS = {'reset D': 'D', 'reset M': 'M', 'reset Q': 'Q', 'reset Y': 'Y'}
ARGN = ('H', 'L', 'C', 'Vo', 'Vd', 'E5', 'newday', 'day', 's', 'e', 'nd', 'cap0', 'fm', 'ft', 'slip', 'eps', 'capd', 'caps', 'ws', 'bL', 'okb',
        'share', 'Nb', 'rh0', 'dep', 'yld', 'SH', 'shs', 'fund', 'pf', 'band', 'minabs', 'minfrac', 'minbtc', 'bm')
CONFIG = dict(M.CONFIG['D14.4b'], fix='fix round 1 (2.14, D-D14-10): single account, 4 tranches each holding 1/4 of the account at its own decision; '
              'pooled, sub-account and reset readings reported', engine='tranche_engine (N = 1 = the frozen engine)', cm='frozen/cm_btc.csv cut at 2025-12-08')
_G = {}

# ====================================================================================================================== engine inputs
def _make_capture():
    """lib_engine's hooked simulate with its engine call replaced by a capture of the engine's arguments (no engine run)"""
    src = LE.SIM_SRC; a = '    R = _ENG('
    if src.count(a) != 1: raise RuntimeError('simulate capture pattern')
    ns = dict(LE.W7.__dict__); ns['_CAP'] = lambda *x: x; ns['_BM'] = LE._bm_bars
    exec(compile(src.replace(a, '    return _CAP('), 'simulate_capture', 'exec'), ns)
    return ns['simulate_x']

CAPTURE = _make_capture()

def engine_args(inp, ex, rule='price'):
    """the arguments lib_engine.run(ex, start='2014-01-01', inp=inp, short=0., no_rf=True, min_rule=rule) passes to the hooked engine"""
    I = inp['I']; X = LE.min_rule_X(0., rule)
    a = CAPTURE(dict(X), I, start='2014-01-01', capital=1., F=None, trips=inp['trips'][ex], rf=pd.Series(0., index=I['idx']), exchange=ex,
                funding=None, P=inp['P'], short=0.)
    if len(a) != len(ARGN): raise RuntimeError(f'engine argument count {len(a)}')
    a = dict(zip(ARGN, a))
    chk = dict(rh0=a['rh0'] == a['s'], e=a['e'] == len(a['C']), dep=not np.any(a['dep']), yld=not np.any(a['yld']), shs=a['shs'] == 0., minfrac=a['minfrac'] == 0.,
               bm=bool(np.all(np.asarray(a['bm']) == 1.)), band=a['band'] == .02, minabs=a['minabs'] == 10., minbtc=a['minbtc'] == (LE.MIN_BTC if rule == 'price' else 0.))
    bad = [k for k, v in chk.items() if not v]
    if bad: raise RuntimeError(f'engine arguments not V7ns: {bad}')
    return a

def clock_on_grid(inp, h, real_lab, real_C):
    """clock h's engine arrays mapped onto the real 5-minute grid (bar t of clock h is the real bar at its label + h hours)"""
    P = inp['P']; I = inp['I']; lab = M.minute_number(P.b.index) + 60 * h
    pos = np.searchsorted(real_lab, lab); ok = (pos < len(real_lab))
    ok[ok] = real_lab[pos[ok]] == lab[ok]
    a0 = engine_args(inp, COSTS[0]); s = int(a0['s'])
    if not ok[s:].all(): raise RuntimeError(f'clock {h}: {int((~ok[s:]).sum())} bars after the start are not on the real grid')
    ps = pos[s:]
    if not (np.all(np.diff(ps) == 1) and ps[-1] == len(real_lab) - 1): raise RuntimeError(f'clock {h}: the bars after the start are not the real grid to its end')
    NBR = len(real_lab); out = dict(h=h, s=int(ps[0]), nd=int(a0['nd']), idx=I['idx'], chk={})
    def put(x, fill, dt):
        y = np.full(NBR, fill, dtype=dt); y[ps] = np.asarray(x, dtype=dt)[s:]; return y
    for c in ('H', 'L', 'C', 'Vo'): out[c] = put(a0[c], np.nan, np.float64)
    out['chk']['C_vs_real_max_abs'] = float(np.max(np.abs(out['C'][ps] - real_C[ps])))
    out['Vd'] = put(a0['Vd'], np.nan, np.float64); out['E5'] = put(a0['E5'], np.nan, np.float64)
    out['newday'] = put(a0['newday'], False, np.bool_); out['day'] = put(a0['day'], -1, np.int64); out['ws'] = put(a0['ws'], False, np.bool_)
    sc = {k: a0[k] for k in ('fm', 'ft', 'slip', 'eps', 'capd', 'caps', 'share')}
    out['ex'] = {}
    for ex in COSTS:
        a = a0 if ex == COSTS[0] else engine_args(inp, ex)
        for c in ('E5', 'Vd', 'newday', 'day', 'ws', 'C', 'H', 'L', 'Vo'):
            if not np.array_equal(np.asarray(a[c])[s:], np.asarray(a0[c])[s:], equal_nan=np.asarray(a0[c]).dtype.kind == 'f'): raise RuntimeError(f'clock {h}: {c} differs between costs')
        out['ex'][ex] = dict(bL=put(a['bL'], np.nan, np.float64), okb=put(a['okb'], False, np.bool_), Nb=put(a['Nb'], 2, np.int64),
                             sc={k: float(a[k]) for k in ('fm', 'ft', 'slip', 'eps', 'capd', 'caps', 'share')})
    out['sc'] = {k: float(v) for k, v in sc.items()}
    return out

# ====================================================================================================================== the tranche engine
@njit
def _tranche_engine(N, mode, H, L, C, Vo, Vd, E5, ND, DAY, WS, BL, OKB, NB, sk, ndmax, cap0, fm, ft, slip, eps, capd, caps, share, band, minabs, minbtc):
    """N tranches in one account (mode 0 'single account': own core inventory per tranche, each re-sized to E_k x W / N at its decision;
    mode 1 'pooled': one core inventory rebalanced to mean_k E_k x W). Per tranche and bar the steps of reverse_bot_v7.engine (V7ns:
    no short, no interest, no deposit) in the frozen order: bid fill, window start, core decision, bid placement; N = 1 is the frozen
    engine with lib_engine's hooks (band, minimum)."""
    nb = C.shape[0]; taker = ft + slip; cash = cap0
    btc = np.zeros(N); st = np.zeros(N, np.int64); lv = np.zeros(N); nn = np.zeros(N); q = np.zeros(N); t0 = np.zeros(N, np.int64)
    left = np.zeros(N, np.int64); Elast = np.zeros(N); pbtc = 0.
    v = np.full(nb, np.nan); drs = np.full((N, ndmax), 5, np.int64)
    lt = [0][:0]; lk = [0][:0]; lc = [0][:0]; ls = [0][:0]; lp = [0.0][:0]; lq = [0.0][:0]
    s0 = sk.min()
    for t in range(s0, nb):
        for k in range(N):
            if t < sk[k]: continue
            # bid fill
            if st[k] == 1 and t > t0[k] and Vo[t] > 0 and L[t] < lv[k] * (1 - eps):
                n = min(nn[k], cash / (1 + fm)); qq = n / lv[k]
                if qq > 0 and n >= max(minabs, 0., minbtc * lv[k]):
                    cash -= n * (1 + fm); q[k] = qq; st[k] = 2; t0[k] = t; left[k] = NB[k, t]
                    lt.append(t); lk.append(k); lc.append(1); ls.append(1); lp.append(lv[k]); lq.append(qq)
                else:
                    st[k] = 0
            # window start
            if WS[k, t]:
                if st[k] == 1:
                    st[k] = 0
                elif st[k] == 2:
                    left[k] -= 1
                    if left[k] <= 0:
                        cash += q[k] * C[t] * (1 - taker); lt.append(t); lk.append(k); lc.append(1); ls.append(-1); lp.append(C[t]); lq.append(q[k]); q[k] = 0.; st[k] = 0
            # core decision
            e_ = E5[k, t]
            if ND[k, t] and e_ == e_:
                qt = 0.
                for j in range(N): qt += q[j]
                if mode == 0:
                    bt = 0.
                    for j in range(N): bt += btc[j]
                    Wc = cash + (bt + qt) * C[t]; base = Wc / N; d_ = e_ * base - btc[k] * C[t]; hold = btc[k]
                else:
                    Elast[k] = e_; A = 0.
                    for j in range(N): A += Elast[j]
                    A = A / N; Wc = cash + (pbtc + qt) * C[t]; base = Wc; d_ = A * Wc - pbtc * C[t]; hold = pbtc
                dd = DAY[k, t]; drs[k, dd] = 1; mn = max(minabs, 0. * base, minbtc * C[t])
                if abs(d_) >= band * base and abs(d_) >= mn:
                    w0 = abs(d_); rs_ = 0
                    d_ = min(abs(d_), capd * Vd[k, t] * C[t]) * (1.0 if d_ > 0 else -1.0)
                    if abs(d_) < w0 - 1e-9: rs_ = 2
                    if d_ > 0:
                        if mode == 0 and N > 1: fc = max(0., min(cash, Wc / N - (btc[k] + q[k]) * C[t]))
                        else: fc = cash
                        d2 = min(d_, fc / (1 + taker))
                        if d2 < d_ - 1e-9: rs_ = 3
                        d_ = d2
                    if abs(d_) >= mn:
                        if d_ > 0:
                            qq = d_ / C[t]; cash -= d_ * (1 + taker)
                            if mode == 0: btc[k] += qq
                            else: pbtc += qq
                            lt.append(t); lk.append(k); lc.append(0); ls.append(1); lp.append(C[t]); lq.append(qq)
                        else:
                            qq = min(-d_ / C[t], hold); cash += qq * C[t] * (1 - taker)
                            if mode == 0: btc[k] -= qq
                            else: pbtc -= qq
                            lt.append(t); lk.append(k); lc.append(0); ls.append(-1); lp.append(C[t]); lq.append(qq)
                        drs[k, dd] = rs_
                    else:
                        drs[k, dd] = 4
            # bid placement
            if WS[k, t] and st[k] == 0 and OKB[k, t] and BL[k, t] == BL[k, t]:
                if N == 1:
                    fc = cash
                else:
                    qt = 0.
                    for j in range(N): qt += q[j]
                    if mode == 0:
                        bt = 0.
                        for j in range(N): bt += btc[j]
                        Wq = (cash + (bt + qt) * C[t]) / N; fc = max(0., min(cash, Wq - (btc[k] + q[k]) * C[t]))
                    else:
                        Wq = (cash + (pbtc + qt) * C[t]) / N; fc = max(0., min(cash, Wq * (1. - Elast[k]) - q[k] * C[t]))
                n = min(share * 1.0 * fc, caps * Vd[k, t] / 6 * C[t])
                if n >= max(minabs, 0., minbtc * C[t] * np.exp(-BL[k, t])):
                    st[k] = 1; nn[k] = n; lv[k] = C[t] * np.exp(-BL[k, t]); t0[k] = t
        tot = 0.
        for j in range(N): tot += btc[j] + q[j]
        tot += pbtc
        v[t] = cash + tot * C[t]
    return v, drs, np.array(lt), np.array(lk), np.array(lc), np.array(ls), np.array(lp), np.array(lq), cash, btc, q, pbtc

tranche_engine = lib.guarded(_tranche_engine)

def run_book(clocks, ex, cap, rule, mode, key, real_lab, labels):
    """one account on the given clocks (N = len(clocks)); returns marks at the real engine closes, trades, costs and minimum blocks"""
    N = len(clocks); c0 = clocks[0]; sc = c0['ex'][ex]['sc']
    for c in clocks[1:]:
        if c['ex'][ex]['sc'] != sc: raise RuntimeError('engine constants differ between clocks')
    s0 = min(c['s'] for c in clocks)
    H = c0['H'].copy(); Lo = c0['L'].copy(); Cl = c0['C'].copy(); Vo = c0['Vo'].copy()
    for c in clocks[1:]:                                    # the real bars are the same on every clock: fill and check
        k = np.isfinite(c['C'])
        for nm, arr in (('H', H), ('L', Lo), ('C', Cl), ('Vo', Vo)):
            both = k & np.isfinite(arr)
            if not np.array_equal(arr[both], c[nm][both]): raise RuntimeError(f'real bar {nm} differs between clocks')
            arr[k & ~np.isfinite(arr)] = c[nm][k & ~np.isfinite(arr)]
    if not np.isfinite(Cl[s0:]).all(): raise RuntimeError('missing real bars after the first start')
    st2 = lambda nm, sub=None: np.ascontiguousarray(np.stack([(c['ex'][ex][nm] if sub else c[nm]) for c in clocks]))
    sk = np.array([c['s'] for c in clocks], np.int64); ndmax = max(c['nd'] for c in clocks)
    minbtc = LE.MIN_BTC if rule == 'price' else 0.
    r = tranche_engine(N, mode, H, Lo, Cl, Vo, st2('Vd'), st2('E5'), st2('newday'), st2('day'), st2('ws'), st2('bL', 1), st2('okb', 1), st2('Nb', 1), sk, ndmax,
                       float(cap), sc['fm'], sc['ft'], sc['slip'], sc['eps'], sc['capd'], sc['caps'], sc['share'], .02, 10., minbtc, key=key)
    v, drs, lt, lk, lc, ls, lp, lq, cash, btc, qh, pbtc = r
    lab_min = M.minute_number(labels); jb = np.searchsorted(real_lab, lab_min, side='right') - 1
    marks = np.where(jb >= s0, v[np.maximum(jb, 0)], float(cap))
    if not np.isfinite(marks).all(): raise RuntimeError('non-finite mark')
    # ledger check: the account rebuilt from the orders equals the engine's last value
    fm, taker = sc['fm'], sc['ft'] + sc['slip']; usd = lp * lq; buy = ls > 0; bid = lc == 1
    dcash = np.where(buy & ~bid, -usd * (1 + taker), np.where(buy & bid, -usd * (1 + fm), usd * (1 - taker)))
    btc_end = float(np.sum(np.where(buy, lq, -lq))); v_led = cap + float(dcash.sum()) + btc_end * Cl[-1]
    led = abs(v_led / v[-1] - 1)
    cost = np.where(buy & bid, usd * fm, usd * taker); tr = real_lab[lt] if len(lt) else np.zeros(0, np.int64)
    w = (tr >= M.minute_number(pd.DatetimeIndex([M.START]))[0]) & (tr <= M.minute_number(pd.DatetimeIndex([M.CUT]))[0])
    blk = wnt = 0
    for k, c in enumerate(clocks):
        idx = c['idx']; rs = drs[k, :c['nd']]; m_ = (idx >= M.START) & (idx <= M.OWN_END); rs = rs[m_]
        blk += int((rs == 4).sum()); wnt += int(np.isin(rs, (0, 2, 3, 4)).sum())
    return dict(marks=marks, trades=dict(core=int((w & ~bid).sum()), bid_buy=int((w & bid & buy).sum()), bid_sell=int((w & bid & ~buy).sum())),
                cost_usd=float(cost[w].sum()), traded_usd=float(usd[w].sum()), min_blocked_days=blk, wanted_days=wnt, ledger_rel_diff=float(led), n_orders=int(len(lt)))

# ====================================================================================================================== worker: one schedule
def sched_worker(args):
    o, key, dev = args
    t0 = time.time(); m = _G['m']; real_lab = _G['real_lab']; real_C = _G['real_C']; days, labels = M.mark_grid()
    hs = [o + 6 * k for k in range(4)]; clocks = []; info = dict(build_s={}, checks={}); devchk = {}
    for h in hs:
        tb = time.time(); inp = M.build_hour(h, m, _G['cm_path']); info['build_s'][h] = round(time.time() - tb, 1)
        c = clock_on_grid(inp, h, real_lab, real_C); info['checks'][h] = c.pop('chk'); clocks.append(c)
        if dev:                                              # synthetic only: N = 1 against b_D14.book (lib_engine.run) on the same inputs
            for cfg, (cap, rule) in M.CFGS.items():
                for ex in COSTS:
                    bk = M.book(inp, h, ex, cap, rule, _G['dev_keys'][M.CFG_KEY[cfg]], real_lab, real_C, labels)
                    devchk[(h, cfg, ex)] = bk['marks']
        del inp
    out = dict(o=o, hours=hs, n1={}, acc={}, info=info)
    for c in clocks:
        for cfg, (cap, rule) in M.CFGS.items():
            for ex in COSTS:
                out['n1'][(c['h'], cfg, ex)] = run_book([c], ex, cap, rule, 0, key, real_lab, labels)
    for rd, mode in MODES.items():
        for acc, spec in ACCOUNTS.items():
            for ex in COSTS:
                out['acc'][(rd, acc, ex)] = run_book(clocks, ex, spec['capital'], spec['rule'], mode, key, real_lab, labels)
    if dev:
        out['dev_n1_vs_book'] = float(max(np.max(np.abs(out['n1'][k]['marks'] / devchk[k] - 1)) for k in devchk))
    info['total_s'] = round(time.time() - t0, 1)
    return out

# ====================================================================================================================== assemble
def summarize(v, days, trades=None, cost=None, blk=None, wnt=None):
    mt = M.metrics_of(v); yrs = M.years_of(mt['n']); r = dict(mt, cagr_S1=M.window_cagr(v, days, *lib.S1), cagr_S2=M.window_cagr(v, days, lib.S2[0], M.WEND))
    if trades is not None:
        r.update(trades_yr=M.r6(sum(trades.values()) / yrs), core_trades_yr=M.r6(trades['core'] / yrs), cost_pct_yr=M.r6(cost / float(np.mean(v[1:])) / yrs * 100),
                 min_blocked_share=M.r6(blk / wnt) if wnt else None)
    return r

def reset_marks(subs, days, freq):
    """the verifier's reading: sub-book daily returns with the 4 tranches set back to 1/4 of the account after each period's close"""
    g = subs[:, 1:] / subs[:, :-1]; T_ = g.shape[1]
    per = pd.DatetimeIndex(days).tz_localize(None).to_period(freq).astype(str).values
    h = subs[:, 0].astype(float).copy(); V = [h.sum()]
    for t in range(1, T_ + 1):
        h = h * g[:, t - 1]; V.append(h.sum())
        if t < T_ and per[t] != per[t + 1]: h = np.full(len(h), V[-1] / len(h))
    return np.array(V)

def rule_eval(rows, single):
    cg = M.disp([r['cagr'] for r in rows.values()]); dd = M.disp([r['maxdd'] for r in rows.values()]); sc, sd_ = single['cagr'], single['maxdd']
    rc = cg['sd'] / sc['sd']; rd = dd['sd'] / sd_['sd']; med_ok = cg['median'] >= sc['median']
    o = dict(schedules=rows, cagr=cg, maxdd=dd, cvar5=M.disp([r['cvar5'] for r in rows.values()]), single_cagr=sc, single_maxdd=sd_,
             sd_ratio_cagr=M.r6(rc), sd_ratio_maxdd=M.r6(rd), median_cagr_gap=M.r6(cg['median'] - sc['median']), median_not_lower=bool(med_ok),
             rule_met=bool(rc <= .5 and rd <= .5 and med_ok), rule_met_cagr_only_reading=bool(rc <= .5 and med_ok))
    if all('trades_yr' in r for r in rows.values()):
        o.update(trades_yr_median=M.r6(np.median([r['trades_yr'] for r in rows.values()])), cost_pct_yr_median=M.r6(np.median([r['cost_pct_yr'] for r in rows.values()])))
    return o

def assemble(outs, reg=None):
    """the single-hour books (N = 1), every reading of (b), the rule, and the checks against the registered run (reg = D14.json or None)"""
    days = M.mark_grid()[0]; N1 = {}; ACC = {}
    for o in outs: N1.update(o['n1']); ACC.update({(k[0], k[1], k[2], o['o']): v for k, v in o['acc'].items()})
    hours = sorted({k[0] for k in N1}); res = dict(single={}, readings={}, checks={})
    for ex in COSTS:
        res['single'][ex] = {}
        for cfg, (cap, rule) in M.CFGS.items():
            rows = {}
            for h in hours:
                b = N1[(h, cfg, ex)]; rows[h] = summarize(b['marks'], days, b['trades'], b['cost_usd'], b['min_blocked_days'], b['wanted_days'])
            res['single'][ex][cfg] = dict(hours=rows, cagr=M.disp([rows[h]['cagr'] for h in hours]), maxdd=M.disp([rows[h]['maxdd'] for h in hours]),
                                          trades_yr_median=M.r6(np.median([rows[h]['trades_yr'] for h in hours])),
                                          cost_pct_yr_median=M.r6(np.median([rows[h]['cost_pct_yr'] for h in hours])))
    offs = sorted({o['o'] for o in outs})
    for rd in list(MODES) + ['sub-accounts'] + list(RESETS):
        res['readings'][rd] = {}
        for ex in COSTS:
            res['readings'][rd][ex] = {}
            for acc, spec in ACCOUNTS.items():
                rows = {}
                for o_ in offs:
                    hs = [o_ + 6 * k for k in range(4)]
                    if rd in MODES:
                        b = ACC[(rd, acc, ex, o_)]; r = summarize(b['marks'], days, b['trades'], b['cost_usd'], b['min_blocked_days'], b['wanted_days'])
                        r['ledger_rel_diff'] = b['ledger_rel_diff']
                    else:
                        subs = np.array([N1[(h, spec['sub'], ex)]['marks'] for h in hs])
                        if rd == 'sub-accounts':
                            bs = [N1[(h, spec['sub'], ex)] for h in hs]; tr = {k: sum(b['trades'][k] for b in bs) for k in bs[0]['trades']}
                            r = summarize(subs.sum(0), days, tr, sum(b['cost_usd'] for b in bs), sum(b['min_blocked_days'] for b in bs), sum(b['wanted_days'] for b in bs))
                            w = subs[:, -1] / subs[:, -1].sum(); r['end_weight_min'] = M.r6(w.min()); r['end_weight_max'] = M.r6(w.max())
                        else:
                            r = summarize(reset_marks(subs, days, RESETS[rd]), days)
                    r['hours'] = hs; rows[o_] = r
                if len(rows) < 2: continue
                single = res['single'][ex][spec['single']]
                res['readings'][rd][ex][acc] = dict(rule_eval(rows, single), role=spec['role'], single_trades_yr_median=single['trades_yr_median'],
                                                    single_cost_pct_yr_median=single['cost_pct_yr_median'])
    dec = res['readings'][DECIDES]
    ok = [dec[ex].get('1000', {}).get('rule_met') for ex in COSTS]; okc = [dec[ex].get('1000', {}).get('rule_met_cagr_only_reading') for ex in COSTS]
    res['listed'] = bool(all(x is True for x in ok)); res['listed_cagr_only_reading'] = bool(all(x is True for x in okc))
    res['decision'] = 'tranching listed for accounts >= 1,000 USD (shadow default and owner item, 2.12)' if res['listed'] else 'not listed: timing luck accepted'
    res['listed_by_reading'] = {rd: bool(all(res['readings'][rd][ex].get('1000', {}).get('rule_met') is True for ex in COSTS)) for rd in res['readings']}
    res['reading_dependent'] = len(set(res['listed_by_reading'].values())) > 1
    res['checks']['ledger_max_rel_diff'] = float(max(b['ledger_rel_diff'] for o in outs for b in list(o['n1'].values()) + list(o['acc'].values())))
    if reg is not None: res['checks'].update(compare_registered(N1, res, reg))
    return res

def compare_registered(N1, res, reg):
    """N = 1 books against the registered run: every daily mark (D14_4_marks.csv.gz, 8 significant digits) and every per-hour metric of
    D14.json; the sub-account reading against the registered D14.4 (b)"""
    out = {}; MK = pd.read_csv(os.path.join(OUTD, 'D14_4_marks.csv.gz'), index_col=0)
    rel = [float(np.max(np.abs(N1[(h, cfg, ex)]['marks'] / MK[f'{cfg}|{ex}|h{h:02d}'].values - 1))) for (h, cfg, ex) in N1]
    out['n1_marks_n'] = len(rel); out['n1_marks_max_rel_diff'] = max(rel)
    A = reg['entries']['D14.4a']['a']; flds = ('cagr', 'maxdd', 'cvar5', 'sharpe', 'final', 'trades_yr', 'cost_pct_yr', 'min_blocked_share', 'cagr_S1', 'cagr_S2'); diff = {f: 0. for f in flds}
    for ex in COSTS:
        for cfg in M.CFGS:
            for h, r in res['single'][ex][cfg]['hours'].items():
                g = A[ex][cfg]['hours'][str(h)]
                for f in flds:
                    if g.get(f) is None and r.get(f) is None: continue
                    d = abs(float(r[f]) - float(g[f])); diff[f] = max(diff[f], d / max(1., abs(float(g[f]))) if f == 'final' else d)
    out['n1_metrics_max_abs_diff'] = diff
    B = reg['entries']['D14.4b']['b']; mx = 0.
    for ex in COSTS:
        for acc in ACCOUNTS:
            n = res['readings']['sub-accounts'][ex][acc]; g = B[ex][acc]
            for f in ('sd_ratio_cagr', 'sd_ratio_maxdd', 'median_cagr_gap'): mx = max(mx, abs(n[f] - g[f]))
            for o_, r in n['schedules'].items():
                for f in ('cagr', 'maxdd', 'trades_yr', 'cost_pct_yr'): mx = max(mx, abs(r[f] - g['schedules'][str(o_)][f]))
    out['subaccounts_vs_registered_max_abs_diff'] = mx
    return out

# ====================================================================================================================== Coin Metrics cut, register, run
def cut_cm():
    """a copy of frozen/cm_btc.csv with the rows dated up to 2025-12-08 (scratch; the frozen file is read, not edited)"""
    os.makedirs(TMPF, exist_ok=True); src = os.path.join(lib.FROZEN, 'cm_btc.csv'); dst = os.path.join(TMPF, 'cm_btc_to_2025-12-08.csv')
    with open(src, newline='') as f: lines = f.readlines()
    head, rows = lines[0], lines[1:]; ti = head.rstrip('\r\n').split(',').index('time')
    keep = [r for r in rows if r.split(',')[ti][:10] <= str(M.WEND.date())]
    with open(dst, 'w', newline='') as f: f.write(head); f.writelines(keep)
    return dst, dict(rows_full=len(rows), rows_kept=len(keep), last_kept=keep[-1].split(',')[ti][:10], sha256_full=lib.sha256_file(src))

def compute(outs_args, workers=2):
    ctx = mp.get_context('fork'); outs = []
    with ctx.Pool(workers) as pool:
        for o in pool.imap_unordered(sched_worker, outs_args):
            outs.append(o); M.log(f'{FIX} schedule', o['o'], 'hours', o['hours'], 'done', o['info']['total_s'], 's')
    return sorted(outs, key=lambda o: o['o'])

def compact(res):
    """the JSON block (no mark arrays)"""
    r = copy.deepcopy(res); return M.jsonable(r)

def write_csvs(res, outs, outd):
    rows = []
    for rd, by in res['readings'].items():
        for ex, accs in by.items():
            for acc, o in accs.items():
                for s, r in o['schedules'].items():
                    rows.append(dict(reading=rd, decides=rd == DECIDES, cost=ex, account=acc, offset=s, **{k: (','.join(map(str, v)) if isinstance(v, list) else v) for k, v in r.items() if k != 'n'}))
    pd.DataFrame(rows).to_csv(os.path.join(outd, 'D14_4b_fix1_schedules.csv'), index=False, float_format='%.6g')
    days = M.mark_grid()[0]; cols = {}
    for o in outs:
        for (rd, acc, ex), b in sorted(o['acc'].items()): cols[f'{rd}|{acc}|{ex}|o{o["o"]}'] = b['marks']
    pd.DataFrame(cols, index=days).to_csv(os.path.join(outd, 'D14_4b_fix1_marks.csv.gz'), float_format='%.8g')

def main():
    t0 = time.time(); M.LOGF = os.path.join(OUTD, 'run_log.txt')
    pre = lib.check_prereg(); lib.check_snapshot(); M.log(f'D14 {FIX} start; PREREG', pre[:16])
    p = os.path.join(OUTD, 'D14.json'); reg = json.load(open(p))
    if reg.get(FIX): raise SystemExit(f'{FIX} already applied')
    R = lib.register(); orig = reg['keys']['D14.4b']; R.require(orig)
    a, b = M.WINDOWS['D14.4b']
    key = R.register('deterministic', M.NAMES['D14.4b'] + ' (batch D14)', CONFIG, (str(a.date()), str(b.date())), M.code_files() + [os.path.abspath(__file__)],
                     kind='variant', note='fix round 1 rerun (2.14, D-D14-10): every D14.4 (b) arm with a single account whose 4 tranches each hold 1/4 of the account at their decision; counted')
    M.log(f'{FIX} registered variant', key[:16])
    cm_path, cm_info = cut_cm(); m = M.Real().minutes(); rb = M.real_bars(m)
    _G.update(m=m, cm_path=cm_path, real_lab=rb['lab'], real_C=rb['C'])
    outs = compute([(o, key, False) for o in OFFSETS]); _G.pop('m', None)
    res = assemble(outs, reg)
    st = 'passed' if res['listed'] else 'failed'
    R.update(key, 'ran', n=int(len(M.mark_grid()[0]) - 1), note=f'D14 {FIX} run')
    R.update(key, st, n=int(len(M.mark_grid()[0]) - 1), note='passed = tranching listed for accounts >= 1,000 USD; failed = not listed (timing luck accepted); single-account reading (D-D14-10), fix round 1 (supersedes the registered D14.4 (b))')
    R.update(orig, 'archived', n=int(len(M.mark_grid()[0]) - 1), note=f'superseded by the counted fix-round-1 rerun (D-D14-10) under key {key[:16]}: the registered construction summed 4 independent sub-accounts never brought back to 1/4 (D-D14-7), against the PREREG wording "each holding 1/4 of the target"')
    blk = dict(key=key, superseded_key=orig, status=st, started=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(t0)), secs=round(time.time() - t0, 1), prereg_sha256=pre,
               prereg_sha256_after=lib.check_prereg(), code_sha256=lib.sha256_file(os.path.abspath(__file__)), cm=dict(cm_info, path_used='scratch copy cut at 2025-12-08'),
               build_info={o['o']: o['info'] for o in outs}, **compact(res))
    reg[FIX] = blk; reg['final_status_fix1'] = {'D14.4b': st}
    json.dump(M.jsonable(reg), open(p, 'w'), indent=1, default=str)
    write_csvs(res, outs, OUTD); shutil.rmtree(TMPF, ignore_errors=True)
    c = res['checks']; M.log(f'D14 {FIX} finished', blk['secs'], 's; checks: N=1 marks max rel', c.get('n1_marks_max_rel_diff'), 'metrics', c.get('n1_metrics_max_abs_diff'),
                             'sub-accounts vs registered', c.get('subaccounts_vs_registered_max_abs_diff'), 'ledger', c.get('ledger_max_rel_diff'), '; status', st)
    return blk

def dev(seed=7, offsets=(0, 1)):
    """synthetic data, throw-away register (2.13): the N = 1 engine against b_D14.book, the readings' machinery; prints synthetic numbers only"""
    with lib.temp_register() as REG:
        keys = M.register_all(REG); a, b = M.WINDOWS['D14.4b']
        key = REG.register('deterministic', 'dev ' + M.NAMES['D14.4b'], CONFIG, (str(a.date()), str(b.date())), M.code_files() + [os.path.abspath(__file__)], kind='variant')
        P = M.Synthetic(seed); m = P.minutes(); rb = M.real_bars(m)
        _G.update(m=m, cm_path=P.cm_path, real_lab=rb['lab'], real_C=rb['C'], dev_keys=keys)
        outs = compute([(o, key, True) for o in offsets]); _G.pop('m', None)
        res = assemble(outs, None)
        M.log('dev N=1 vs b_D14.book max rel diff', max(o['dev_n1_vs_book'] for o in outs), '; ledger', res['checks']['ledger_max_rel_diff'])
        for rd, by in res['readings'].items():
            for ex in COSTS:
                o = by[ex]['1000']; M.log('dev', rd, ex, 'CAGR', [round(r['cagr'], 2) for r in o['schedules'].values()], 'trades/yr', [r.get('trades_yr') for r in o['schedules'].values()])
        d = os.path.join(lib.SCRATCH, 'd14dev', FIX); os.makedirs(d, exist_ok=True); write_csvs(res, outs, d)
    shutil.rmtree(M.TMP, ignore_errors=True); shutil.rmtree(TMPF, ignore_errors=True)
    return res, outs

def check():
    """outcome-free input check on real data before the rerun: the engine inputs of clocks 0 and 23 built with the full and with the cut
    Coin Metrics file (every array the engine reads, both costs) must be identical; prints only the differences"""
    M.LOGF = os.path.join(OUTD, 'run_log.txt'); lib.check_prereg(); M.log('fix1 input check start (outcome-free: engine inputs only)')
    cm_cut, info = cut_cm(); m = M.Real().minutes(); full = os.path.join(lib.FROZEN, 'cm_btc.csv'); out = dict(cm=info)
    for h in (0, 23):
        A = {}
        for nm, pth in (('full', full), ('cut', cm_cut)):
            inp = M.build_hour(h, m, pth); A[nm] = {ex: engine_args(inp, ex) for ex in COSTS}; del inp
        d = {}
        for ex in COSTS:
            for c in ARGN:
                x, y = A['full'][ex][c], A['cut'][ex][c]
                if isinstance(x, np.ndarray): same = np.array_equal(x, y, equal_nan=x.dtype.kind == 'f')
                else: same = x == y
                if not same: d[f'{ex}:{c}'] = 'differs'
        out[h] = d or 'identical'
        M.log('fix1 check clock', h, out[h])
    shutil.rmtree(TMPF, ignore_errors=True)
    return out

if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else ''
    if c == 'run': main()
    elif c == 'dev': dev()
    elif c == 'check': check()
    else: print('usage: b_D14_fix1.py run | dev | check')
