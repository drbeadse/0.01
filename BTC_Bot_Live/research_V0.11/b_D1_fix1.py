"""research_V0.11 batch D1, fix round 1 (adversarial verification of the registered D1 run: 6 findings, all minor).

One counted run on real data after the registered run (D1.3 only). b_D1.py is NOT edited: its SHA-256 is asserted equal to the registered
file's (REGISTERED_SHA), and the registered D1.3-absorb key is recomputed from the current b_D1.py, lib.py, lib_engine.py and lib_stats.py and
must equal the key in out/D1/D1.json (so the engine, the D1.3 rule and the metrics are the registered ones). lib*.py are not edited.
Everything below was fixed before this script's real run (2.13): the new metric code was first run on synthetic ledgers with a throw-away
register (`python3 b_D1_fix1.py dev`). Choices of this round (repeated in RESULTS_D1.md):

D-D1-10 D1.3 REALIZATION TIMING (finding 1). In every registered D1.3 run the account holds no BTC on 2025-12-08, so the total FIFO realized
  gain equals terminal wealth minus deposits by construction and cannot measure deferral. The registered conclusion "no tax deferral" is
  withdrawn. D1.3 is rerun at the registered sizes (a counted variant, 2.9, 2.14; every registered number must be reproduced exactly) with
  timing metrics computed from the same FIFO lot pool, costs and order of b_D1.fifo_realized (one pool for core and BID, lot cost incl. the
  buy cost, proceeds net of the sell cost, ledger sorted by time with a stable sort):
  (i) realized gains by calendar year of the sell's engine day, 2014..2025 (2025 = to 2025-12-08; bars are stamped at their end, so a fill
       stamped 1 January 00:00 belongs to 31 December, as in the registered ledger cut);
  (ii) the final liquidation = every sell after the run's last buy (core or BID); after it the run only sells, and it ends with no BTC
       when btc_end = 0 (printed). Realized gains before the final liquidation (sells at or before the last buy) and in it, and the share
       of the total realized before it;
  (iii) present value at 2014-01-01 of the realized gains, each sell discounted at 5% a year from its time (years = days / 365.25): the
       5% is the discount rate PREREG fixes for deferred tax in D2.5, a generic rate, not tuned; over all sells, over the sells before
       the final liquidation, and the ratio PV / undiscounted total (lower = later realization);
  (iv) the generic taxable base with annual netting and loss carry-forward (no carry-back): per year net = sum of the year's realized
       gains; base = max(0, net - losses carried), the unused loss carried forward; its PV at 5% with each year's base discounted from
       31 December of that year. A flat rate t multiplies the base, so no rate is chosen. Generic arithmetic only (section 14): nothing
       assumes the owner's jurisdiction.
  (v) cumulative realized gains and the unrealized gain (BTC value at the day end - remaining lot cost) at each year end 2014..2024 and at
       2025-12-08, with the check that the remaining lot BTC equals the engine's BTC (incl. an open range-bid lot).
  All of it is descriptive and decides nothing; the D1.3 verdict is the registered one.
D-D1-11 1,000 + 50 USD PRICE-DEPENDENT MINIMUM (finding 4). 2.6: at 1,000 USD the fixed lot is the default and the hook result is reported
  beside it; the registered run_d13 ran only the fixed lot at 1,000 + 50. That variant is run here (band rule and drift absorption, the
  price-dependent minimum max(10 USD, 0.00026 BTC x price)), registered as its own counted variant; its rule conditions are printed and
  decide nothing; D-D1-7's claim of identical paths is checked on it (max abs difference of the daily value against the fixed-lot run).
D-D1-12 S3 WORDING (finding 2). "No S3 day is computed" (b_D1.py's docstring, the registered RESULTS) is not literally true: the three neutral
  checks run lib_engine.run to the data end (2026-12-09), the engine set-up captured per start (targets per bar) and the input series
  (daily closes, rolling highs, sigma-hat with its HAR walk) span the full store. Correct wording: no S3 value was read or printed; every
  run and every comparison is cut at its window end (by 2025-12-08). 2.9 owes a vault_open only for reading S3 outcomes, so none is added.
  b_D1.py's docstring is left as registered (its hash is in the keys); RESULTS_D1.md carries the corrected wording.
D-D1-13 D1.3 READING (finding 3). "At all three sizes" is the source note's own proposed test (deposits_custody_tax.md, the H3 row: "Pass:
  sells -30% AND terminal wealth >= -0.5% AND mean tracking error <= +2 percentage points, at all three sizes"), which PREREG transcribes
  with the three sizes. D1.3 is recorded as failed (2.12: a fail is written as it came out), without a review flag; the 250 USD near miss
  is a descriptive remark.
D-D1-14 WHOLE LOTS (finding 5). PREREG D1.1 (a) says "in whole lots"; the engine trades fractional BTC above the minimum order (no lot-step
  rounding). This applies to every policy, benchmark and entry of D1 alike; recorded as a deviation, nothing rerun.
D-D1-15 sr (finding 6). The rules of D1.2-lump, D1.2-cond, D1.3-absorb and D1.4-glide read win shares, percentiles, counts and medians and
  have no t statistic; their sr stays empty (no t is invented after the fact). The variants of this round carry no t either.
Output: out/D1/D1_fix1.json, out/D1/run_log_fix1.txt; out/D1/D1.json gains a 'fix_round_1' key (summary; the registered content is kept).
Usage: python3 b_D1_fix1.py dev (synthetic ledgers, throw-away register) | run (once, real data).
"""
import os, sys, json, time
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
import lib_engine as LE
import b_D1 as D

OUTD = D.OUTD
REGISTERED_SHA = 'ccbd1eef9366aaa7016b2df8c02a3f3d45d304bf83e2d4494cf351e6b9b39ec3'     # b_D1.py of the registered run (keys in D1.json)
TT, DAY = D.TT, D.DAY
S13, E13 = '2014-01-01', '2025-12-08'
T0 = TT('2014-01-01')
RATE = 0.05                                     # D2.5's discount rate for deferred tax (generic; D-D1-10)
COMBOS = [(85., 25., 'price'), (85., 25., 'fixed10'), (250., 25., 'price'), (250., 25., 'fixed10'), (1000., 50., 'fixed10'), (1000., 50., 'price')]
REGISTERED_COMBOS = ['85+25|price', '85+25|fixed10', '250+25|price', '250+25|fixed10', '1000+50|fixed10']
NEW_COMBO = '1000+50|price'
NAME_RERUN = ('D1.3-absorb-fix1 deposits_custody_tax-H3: batch D1 fix round 1, rerun of D1.3 at the registered sizes with realization-timing '
              'metrics (decides nothing)')
NAME_1000P = ('D1.3-absorb-1000p deposits_custody_tax-H3: batch D1 fix round 1, 1,000 + 50 USD with the price-dependent minimum (2.6 hook '
              'result beside the fixed-lot default; decides nothing)')
NAME_INFRA = 'batch D1 fix round 1: band-rule benchmark reruns of D1.3 (not a hypothesis test)'
LOGF = os.path.join(OUTD, 'run_log_fix1.txt')

def log(*a):
    msg = time.strftime('%H:%M:%S ') + '[fix1] ' + ' '.join(str(x) for x in a); print(msg, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(msg + '\n')

def code_files(): return D.code_files() + [os.path.join(HERE, 'b_D1_fix1.py')]

# ------------------------------------------------------------------ realization timing (D-D1-10)
def years_since(t): return (TT(t) - T0).total_seconds() / (365.25 * 86400.)
def trade_day(t):
    """the engine day of a ledger time: bars are stamped at their end, so day d holds the bars d 00:05 .. d + 1 00:00"""
    return (TT(t) - pd.Timedelta(minutes=5)).normalize()
def disc(t): return (1. + RATE) ** (-years_since(t))

def fifo_events(L, fee, marks=()):
    """b_D1.fifo_realized's lot pool, costs and order, but per sell: [(time, gain)]; marks: timestamps at which the remaining pool (btc,
    cost) is recorded (state after every ledger row with time <= mark)"""
    taker = fee['ft'] + fee['slip']; lots = []; ev = []; marks = sorted(TT(m) for m in marks); snap = {}; mi = 0
    Ls = L.sort_values('time', kind='mergesort')
    for x in Ls.itertuples(index=False):
        while mi < len(marks) and x.time > marks[mi]:
            snap[marks[mi]] = (sum(q for q, _ in lots), sum(q * c for q, c in lots)); mi += 1
        if x.side == 'BUY':
            c = x.price * (1 + (taker if x.track == 'CORE' else fee['fm'])); lots.append([x.btc, c])
        else:
            q = x.btc; p = x.price * (1 - taker); g = 0.
            while q > 1e-15 and lots:
                take = min(q, lots[0][0]); g += take * (p - lots[0][1]); lots[0][0] -= take; q -= take
                if lots[0][0] <= 1e-15: lots.pop(0)
            ev.append((x.time, g))
    while mi < len(marks):
        snap[marks[mi]] = (sum(q for q, _ in lots), sum(q * c for q, c in lots)); mi += 1
    return ev, snap

def taxable_base(by_year):
    """annual netting with loss carry-forward (no carry-back): -> {year: base}"""
    carry = 0.; out = {}
    for y in sorted(by_year):
        net = by_year[y]
        if net > 0: b = max(0., net - carry); carry = max(0., carry - net)
        else: b = 0.; carry += -net
        out[y] = b
    return out

def timing(L, fee, days, end=E13):
    """the timing metrics of D-D1-10 for one run (L: the run's ledger cut at the window end; days: the run's per-day frame)"""
    yrs = list(range(TT(S13).year, TT(end).year + 1))
    marks = [TT(f'{y + 1}-01-01') for y in yrs[:-1]] + [TT(end) + DAY]          # the last bar of each year end day and of the window's last day
    ev, snap = fifo_events(L, fee, marks)
    tot = float(sum(g for _, g in ev))
    by_year = {y: 0. for y in yrs}
    for t, g in ev: by_year[trade_day(t).year] += g
    buys = L[L.side == 'BUY']; last_buy = TT(buys.time.max()) if len(buys) else None
    before = float(sum(g for t, g in ev if last_buy is not None and TT(t) <= last_buy)); final = tot - before
    pv = float(sum(g * disc(t) for t, g in ev)); pv_before = float(sum(g * disc(t) for t, g in ev if last_buy is not None and TT(t) <= last_buy))
    base = taxable_base(by_year); pv_base = float(sum(b * disc(TT(f'{y}-12-31')) for y, b in base.items()))
    ye = []
    for y, m in zip(yrs, marks):
        dday = trade_day(m); row = days.loc[dday] if dday in days.index else None
        cum = float(sum(g for t, g in ev if TT(t) <= m)); q_pool, c_pool = snap[TT(m)]
        btc_val = float(row.value - row.cash) if row is not None else None
        ye.append(dict(date=str(dday.date()), cum_realized=cum, unrealized=(btc_val - c_pool) if btc_val is not None else None, btc_value=btc_val,
                       pool_btc=q_pool, engine_btc=float(row.btc) if row is not None else None,
                       pool_vs_engine_btc_abs_diff=abs(q_pool - float(row.btc)) if row is not None else None))
    btc_end = float(days.btc.iloc[-1])
    return dict(total=tot, by_year={str(y): v for y, v in by_year.items()}, last_buy=str(last_buy) if last_buy is not None else None,
                n_sells_after_last_buy=int(sum(1 for t, _ in ev if last_buy is not None and TT(t) > last_buy)),
                realized_before_final=before, realized_final=final, share_before_final=(before / tot) if tot else None,
                pv5=pv, pv5_before_final=pv_before, pv5_ratio=(pv / tot) if tot else None, taxable_base={str(y): b for y, b in base.items()},
                pv5_taxable_base=pv_base, taxable_total=float(sum(base.values())), year_end=ye, btc_end=btc_end,
                max_pool_vs_engine_btc_diff=float(max(x['pool_vs_engine_btc_abs_diff'] for x in ye if x['pool_vs_engine_btc_abs_diff'] is not None)))

def chg(a, b): return (a / b - 1.) if b else None

# ------------------------------------------------------------------ D1.3 rerun (registered metrics exactly as b_D1.run_d13, plus timing)
def run_combo(cap, amt, mr, k_absorb, k_band):
    s, e = S13, E13
    deps = [(d, x) for d, x in LE.monthly_deposits(s, amt, end=e) if d <= TT(e)]
    res = {}; vals = {}
    for nm, key, dr in (('band', k_band, False), ('absorb', k_absorb, True)):
        r = D.run_d1(key, s, e, cap, min_rule='price' if mr == 'price' else 'fixed', deps=deps, drift=dr); Dd = r['days']; L = r['L']
        L = L[L.time < TT(e) + DAY + pd.Timedelta(minutes=1)]
        tgt = Dd.target.ffill(); te = (Dd.exposure - tgt).abs().dropna() * 100
        res[nm] = dict(tw=float(Dd.value.iloc[-1]), core_sells=int(((L.track == 'CORE') & (L.side == 'SELL')).sum()), all_sells=int((L.side == 'SELL').sum()),
                       core_buys=int(((L.track == 'CORE') & (L.side == 'BUY')).sum()), realized_fifo=D.fifo_realized(L, r['fee']), mean_abs_te_pts=float(te.mean()),
                       absorbed=r['absorbed'], dep_total=float(cap + sum(x for _, x in deps)))
        res[nm]['timing'] = timing(L, r['fee'], Dd)
        vals[nm] = Dd.value
    b, a = res['band'], res['absorb']
    dec = dict(sells_cut_ge_30=bool(a['core_sells'] <= .70 * b['core_sells']), tw_ge_m05=bool(a['tw'] >= .995 * b['tw']), te_le_p2=bool(a['mean_abs_te_pts'] <= b['mean_abs_te_pts'] + 2.))
    dec['met'] = bool(all(dec.values()))
    tb, ta = b['timing'], a['timing']
    tcmp = dict(total_change=chg(ta['total'], tb['total']), before_final_change=chg(ta['realized_before_final'], tb['realized_before_final']),
                final_change=chg(ta['realized_final'], tb['realized_final']), share_before_final=[tb['share_before_final'], ta['share_before_final']],
                pv5_change=chg(ta['pv5'], tb['pv5']), pv5_before_final_change=chg(ta['pv5_before_final'], tb['pv5_before_final']),
                pv5_ratio=[tb['pv5_ratio'], ta['pv5_ratio']], pv5_taxable_change=chg(ta['pv5_taxable_base'], tb['pv5_taxable_base']),
                by_year_diff={y: ta['by_year'][y] - tb['by_year'][y] for y in tb['by_year']},
                realized_equals_tw_minus_deposits=[abs(tb['total'] - (b['tw'] - b['dep_total'])), abs(ta['total'] - (a['tw'] - a['dep_total']))])
    out = dict(band=b, absorb=a, decision=dec, sells_change=float(a['core_sells'] / b['core_sells'] - 1) if b['core_sells'] else None,
               tw_change=float(a['tw'] / b['tw'] - 1), te_change_pts=float(a['mean_abs_te_pts'] - b['mean_abs_te_pts']),
               realized_change=float(a['realized_fifo'] / b['realized_fifo'] - 1) if b['realized_fifo'] else None, timing_cmp=tcmp)
    return out, vals

REG_FIELDS = ('tw', 'core_sells', 'all_sells', 'core_buys', 'realized_fifo', 'mean_abs_te_pts', 'absorbed', 'dep_total')

def reproduction(sizes, J):
    """every registered D1.3 number against the rerun (expected identical)"""
    out = {}; worst = 0.
    for k in REGISTERED_COMBOS:
        reg = J['D13']['sizes'][k]; d = {}
        for nm in ('band', 'absorb'):
            for f in REG_FIELDS:
                x = abs(float(sizes[k][nm][f]) - float(reg[nm][f])); d[f'{nm}.{f}'] = x; worst = max(worst, x)
        d['decision_equal'] = sizes[k]['decision'] == reg['decision']
        out[k] = d
    return dict(per_combo=out, max_abs_diff=worst, decisions_equal=all(v['decision_equal'] for v in out.values()))

def register_fix(REG, prereg):
    cfg = D.arm_config('D1.3-absorb', 'D1.3', prereg)
    K13r = REG.register('deterministic', NAME_RERUN, dict(cfg, fix_round=1, design='rerun of the registered sizes + realization timing (D-D1-10)'), (S13, E13), code_files(),
                        kind='variant', note='fix round 1 (verifier finding 1): counted rerun of D1.3 for the realization-timing metrics; decides nothing (2.9, 2.14)')
    K13p = REG.register('deterministic', NAME_1000P, dict(cfg, fix_round=1, design='1000+50 USD, price-dependent minimum (D-D1-11)'), (S13, E13), code_files(),
                        kind='variant', note='fix round 1 (verifier finding 4): 2.6 hook result at 1,000 USD beside the fixed-lot default; decides nothing')
    Kinf = REG.register('infrastructure', NAME_INFRA, dict(batch='D1', stage='fix1-infra', prereg=prereg), (S13, E13), code_files(), kind='research',
                        note='infrastructure of batch D1 fix round 1: band-rule benchmark runs')
    return K13r, K13p, Kinf

def compute(K13r, K13p, Kinf):
    sizes = {}; same_path = None; V = {}
    for cap, amt, mr in COMBOS:
        k = f'{int(cap)}+{int(amt)}|{mr}'
        sizes[k], V[k] = run_combo(cap, amt, mr, K13p if k == NEW_COMBO else K13r, Kinf); log('D1.3 rerun', k, 'done')
    a, b = V['1000+50|fixed10'], V['1000+50|price']
    same_path = {nm: float(np.max(np.abs(a[nm].values - b[nm].reindex(a[nm].index).values))) for nm in ('band', 'absorb')}
    return sizes, same_path

def jsonable(x): return D.jsonable(x)

def main():
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot(); log('fix round 1 start; PREREG', prereg[:16])
    have = lib.sha256_file(os.path.join(HERE, 'b_D1.py'))
    if have != REGISTERED_SHA: raise SystemExit(f'b_D1.py differs from the registered file: {have}')
    J = json.load(open(os.path.join(OUTD, 'D1.json')))
    if 'fix_round_1' in J: raise SystemExit('fix round 1 already written into D1.json')
    k_reg = lib.Register.make_key(dict(D.arm_config('D1.3-absorb', 'D1.3', J['prereg_sha256']), family='deterministic',
                                       name='D1.3-absorb deposits_custody_tax-H3: batch D1 (deposit policy)'), (S13, E13), D.code_files())
    if k_reg != J['keys']['D1.3-absorb']: raise SystemExit('the registered D1.3 key is not reproduced from the current code files')
    REG = lib.register()
    if any(r.get('name', '') in (NAME_RERUN, NAME_1000P) for r in REG.T.rows()): raise SystemExit('fix round 1 already registered: a rerun must be registered as a counted variant')
    K13r, K13p, Kinf = register_fix(REG, prereg); log('registered', K13r[:16], K13p[:16], 'infra', Kinf[:16])
    sizes, same_path = compute(K13r, K13p, Kinf)
    rep = reproduction(sizes, J); log('reproduction of the registered D1.3 numbers: max abs diff', rep['max_abs_diff'], 'decisions equal', rep['decisions_equal'])
    if rep['max_abs_diff'] > 1e-6 or not rep['decisions_equal']: log('WARNING: the rerun does not reproduce the registered D1.3 numbers')
    dp = sizes[NEW_COMBO]['decision']
    REG.update(K13r, 'ran', n=len(REGISTERED_COMBOS), note=f"fix round 1: registered D1.3 numbers reproduced (max abs diff {rep['max_abs_diff']:.3g}); timing metrics added; decides nothing")
    REG.update(K13p, 'ran', n=1, note=('fix round 1: 1,000 + 50 USD price-dependent minimum; rule conditions (sells/TW/TE) '
                                       + ''.join('Y' if dp[x] else 'n' for x in ('sells_cut_ge_30', 'tw_ge_m05', 'te_le_p2'))
                                       + f"; same path as the fixed lot: max |diff| band {same_path['band']:.3g}, absorb {same_path['absorb']:.3g} USD; decides nothing"))
    res = dict(prereg_sha256=prereg, keys=dict(rerun=K13r, p1000=K13p, infra=Kinf), b_D1_sha256=have, registered_key_reproduced=True,
               sizes=sizes, primary=[k for k in sizes if k in J['D13']['primary']], reproduction=rep, same_path_1000_fixed_vs_price=same_path,
               rate=RATE, trial_status={'D1.3-absorb-fix1': dict(status='ran', key=K13r, n=len(REGISTERED_COMBOS)),
                                        'D1.3-absorb-1000p': dict(status='ran', key=K13p, n=1), 'fix1-infra': dict(status='registered', key=Kinf)})
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files()}
    res['prereg_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    res['utc'] = dict(start=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0)), end=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    out = jsonable(res)
    with open(os.path.join(OUTD, 'D1_fix1.json'), 'w') as f: json.dump(out, f, indent=1)
    J['fix_round_1'] = dict(file='out/D1/D1_fix1.json', code_sha256=out['code_sha256']['b_D1_fix1.py'], keys=out['keys'], trial_status=out['trial_status'],
                            reproduction_max_abs_diff=rep['max_abs_diff'], decisions_equal=rep['decisions_equal'],
                            d13_1000p_decision=out['sizes'][NEW_COMBO]['decision'], same_path_1000_fixed_vs_price=out['same_path_1000_fixed_vs_price'],
                            d13_verdict_unchanged=bool(J['D13']['met_all_sizes'] is False), utc=out['utc'])
    with open(os.path.join(OUTD, 'D1.json'), 'w') as f: json.dump(J, f, indent=1)
    log('done', round(time.time() - t0), 's')
    return res

# ------------------------------------------------------------------ development on synthetic ledgers (2.13)
def dev(seed=7):
    """the timing metrics on synthetic ledgers with known answers, and the registration plumbing on a throw-away register; real data untouched"""
    global LOGF
    LOGF = None
    rng = np.random.default_rng(seed); fee = dict(ft=0., slip=0.0002, fm=0.)
    # 1) hand case: buy 1 @100 (2014-02-01), buy 1 @200 (2015-03-01), sell 1.5 @300 (2016-06-01), sell 0.5 @150 (2017-01-02)
    L = pd.DataFrame(dict(time=[TT('2014-02-01'), TT('2015-03-01'), TT('2016-06-01'), TT('2017-01-02')], track=['CORE'] * 4, side=['BUY', 'BUY', 'SELL', 'SELL'],
                          price=[100., 200., 300., 150.], btc=[1., 1., 1.5, .5], maker=[0] * 4))
    tk = fee['ft'] + fee['slip']; c1, c2 = 100 * (1 + tk), 200 * (1 + tk)
    g1 = 1 * (300 * (1 - tk) - c1) + .5 * (300 * (1 - tk) - c2); g2 = .5 * (150 * (1 - tk) - c2)
    ev, snap = fifo_events(L, fee, [TT('2016-01-01'), TT('2017-01-01')])
    assert abs(ev[0][1] - g1) < 1e-9 and abs(ev[1][1] - g2) < 1e-9, ev
    assert abs(sum(g for _, g in ev) - D.fifo_realized(L, fee)) < 1e-9
    assert abs(snap[TT('2016-01-01')][0] - 2.) < 1e-12 and abs(snap[TT('2017-01-01')][1] - .5 * c2) < 1e-9
    assert trade_day(TT('2017-01-01 00:00')) == TT('2016-12-31') and trade_day(TT('2017-01-01 00:05')) == TT('2017-01-01')
    assert taxable_base({2014: 10., 2015: -30., 2016: 25., 2017: 10.}) == {2014: 10., 2015: 0., 2016: 0., 2017: 5.}
    assert abs(disc('2015-01-01') - 1 / 1.05) < 1e-3
    # 2) random ledgers on a synthetic day frame: totals agree with b_D1.fifo_realized, the year sums add up, the pool equals the engine BTC
    for _ in range(20):
        n = 400; t = pd.date_range('2014-01-03', '2025-12-01', periods=n, tz='UTC').floor('h'); px = 500 * np.exp(np.cumsum(rng.normal(0, .05, n)))
        side, q, held = [], [], 0.
        for i in range(n):
            if held > 1e-9 and rng.random() < .45: s_ = 'SELL'; qq = held * rng.uniform(.1, 1.) if i < n - 1 else held
            else: s_ = 'BUY'; qq = rng.uniform(.01, .2)
            if i == n - 1: s_, qq = 'SELL', held
            held += qq if s_ == 'BUY' else -qq; side.append(s_); q.append(qq)
        L = pd.DataFrame(dict(time=t, track=rng.choice(['CORE', 'BID'], n), side=side, price=px, btc=q, maker=0))
        days_idx = pd.date_range('2014-01-01', E13, freq='D', tz='UTC'); bt = np.zeros(len(days_idx)); val = np.zeros(len(days_idx))
        hold = pd.Series(np.where(L.side == 'BUY', L.btc, -L.btc), index=L.time).groupby(level=0).sum().cumsum()
        bt = hold.reindex(days_idx + DAY, method='ffill').fillna(0.).values
        days = pd.DataFrame(dict(value=1000. + bt * 600., cash=1000., btc=bt), index=days_idx)
        m = timing(L, fee, days)
        assert abs(m['total'] - D.fifo_realized(L, fee)) < 1e-6 * max(1., abs(m['total']))
        assert abs(sum(m['by_year'].values()) - m['total']) < 1e-6 * max(1., abs(m['total']))
        assert abs(m['realized_before_final'] + m['realized_final'] - m['total']) < 1e-9 * max(1., abs(m['total']))
        assert m['max_pool_vs_engine_btc_diff'] < 1e-9, m['max_pool_vs_engine_btc_diff']
    # 3) registration plumbing on a throw-away register
    with lib.temp_register() as REG:
        K13r, K13p, Kinf = register_fix(REG, 'dev')
        assert len({K13r, K13p, Kinf}) == 3 and all(REG.known(k) for k in (K13r, K13p, Kinf))
        assert all('batch D1' in nm for nm in (NAME_RERUN, NAME_1000P, NAME_INFRA))
    print('dev ok: hand case, 20 synthetic ledgers, registration plumbing')

if __name__ == '__main__':
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev': dev()
    else: print('usage: b_D1_fix1.py dev | run')
