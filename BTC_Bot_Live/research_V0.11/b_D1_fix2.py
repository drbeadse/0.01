"""research_V0.11 batch D1, fix round 2 (adversarial verification of the D1 report after fix round 1: 4 findings, all minor).

b_D1.py and b_D1_fix1.py are NOT edited: their SHA-256 are asserted equal to the registered files' (REGISTERED_SHA, FIX1_SHA), and the
registered D1.2-lump key is recomputed from the current b_D1.py, lib.py, lib_engine.py and lib_stats.py and must equal the key in
out/D1/D1.json (so the engine, the D1.2 schedules and the account arithmetic are the registered ones). lib*.py are not edited. Everything
below was fixed before this script's real run (2.13): the new code was first run on synthetic series with a throw-away register
(`python3 b_D1_fix2.py dev`). Choices of this round (repeated in RESULTS_D1.md):

D-D1-16 TRIAL-RECORD FILTER (finding 1). b_D1_report.py selected register rows whose name contains 'batch D1', which also matches the
  rows of batches D10, D11, D12 and D14 registered later on 2026-12-17. The committed table (written at 11:28 UTC, before those batches)
  held exactly the 54 D1 rows; a rebuild would have added the others. The report now selects a row only if its key (without a '|rerun'
  suffix) is one of the D1 keys (b_D1.py's 16 arm keys and infrastructure key, fix round 1's three keys, this round's key) or its name
  matches r'batch D1(?!\\d)' (this adds the development infrastructure key of D-D1-8, which has no other record). This round records how
  many rows each filter selects before it registers anything. Formatting only; no number changes.
D-D1-17 LABELS (finding 2). Wording only, in RESULTS_D1.md: the D-D1-n numbers there are not the docstring's labels. The choices of
  RESULTS's D-D1-1, -2, -4, -5, -6 are in b_D1.py's pre-run docstring under its labels D-D1-1 (ENGINE), D-D1-2 (D1.1), D-D1-3 (D1.2),
  D-D1-4 (D1.3), D-D1-5 (D1.4); D-D1-7's minimum-order variants are in the ENGINE and entry paragraphs; D-D1-8 is the docstring's
  unlabelled development paragraph; D-D1-9's choice (bounds while D11.4 had not run) ends the D1.1 paragraph. Written after the run:
  D-D1-3 (overlapping windows; the remark that the capped block makes p anti-conservative) and the observed values quoted in D-D1-4
  (the 2 USD minimum-rule difference), D-D1-7 (identical paths) and D-D1-9 (the bounds coincide). Nothing is rerun for it.
D-D1-18 CROSS-FAMILY HOLM, NOW COMPLETE (finding 3). D11 has run (out/D11/D11.json, key cross_family.primary: the 18 arms of 2.8 (i)
  with their own p and the Holm p). This round reads that file (its SHA-256 is recorded), checks that its 11 D1.1 p-values equal
  D1.json's within-entry Holm p and its two B7.5 p-values equal D1.json's b75_p_source, recomputes the Holm step-down over the 18 p-values
  independently (adjusted p_(i) = max over j <= i of min(1, (18 - j + 1) p_(j)), p sorted ascending) and must reproduce D11's Holm p;
  each D1.1 cell's complete cross-family Holm p and status (met at 5% or not) replace the bounds of D-D1-9. No p-value is recomputed
  from data.
D-D1-19 D1.2 RATIO PATH (finding 4, informational). A counted rerun of the D1.2 engine runs (lump and DCA12, 1,000 USD, the 96 registered
  starts, the fixed 10 USD minimum and the price-dependent minimum beside, everything else as registered), registered as the variant
  D1.2-lump-fix2 (2.9; decides nothing). Measures (fixed before the run):
  (i) reproduction: terminal lump and DCA12 values against out/D1/D1_2_windows.csv (max abs difference), and the keep-lump statistics
      (wins per half, p10 and median of the ratio) and the conditional arm's in-bucket statistics against out/D1/D1.json (max abs
      difference, decisions equal);
  (ii) per start, the daily ratio R_t = lump account / DCA12 account (engine value + parts not yet deployed, as run_d12) and its largest
      relative deviation from the terminal ratio, max |R_t / R_T - 1|, over the days from S + 12 months - 1 day (the last day of the DCA
      period) to the terminal day S + 24 months - 1 day, and over the days from S + 11 months (the last tranche's day) to it; across
      starts the maximum and median and the number of starts above 1e-9;
  (iii) per start, whether the two ledgers after the DCA period (fills after S + 12 months - 1 day, to the terminal day) have the same
      count, the same bar times, tracks and sides, and quantities in the same proportion as the accounts (max relative difference of
      q_lump / q_dca from R_T); the number of starts where all of that holds;
  (iv) the keep-lump statistics (wins in each half, p10, median of the ratio) at the terminal days S + 12 months - 1 day and S + 18
      months - 1 day beside the registered S + 24 months - 1 day.
  Descriptive; the D1.2 verdicts are the registered ones.
Output: out/D1/D1_fix2.json, out/D1/run_log_fix2.txt; out/D1/D1.json gains a 'fix_round_2' key (summary; the registered content is kept).
Usage: python3 b_D1_fix2.py dev (synthetic series, throw-away register) | run (once, real data).
"""
import os, sys, json, time, re
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
import lib
import b_D1 as D

OUTD = D.OUTD
REGISTERED_SHA = 'ccbd1eef9366aaa7016b2df8c02a3f3d45d304bf83e2d4494cf351e6b9b39ec3'     # b_D1.py of the registered run (keys in D1.json)
TT, DAY, months, day_ = D.TT, D.DAY, D.months, D.day_
W12 = (str(D.D12_STARTS[0].date()), str((D.months(D.D12_STARTS[-1], 24) - D.DAY).date()))
NAME = ('D1.2-lump-fix2 deposits_custody_tax-H2: batch D1 fix round 2, rerun of D1.2 (lump and DCA12, both minima) for the lump/DCA12 '
        'ratio path after the DCA period (decides nothing)')
NAME_RE = re.compile(r'batch D1(?!\d)')
CROSS_ARMS = 18
LOGF = os.path.join(OUTD, 'run_log_fix2.txt')

def log(*a):
    msg = time.strftime('%H:%M:%S ') + '[fix2] ' + ' '.join(str(x) for x in a); print(msg, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(msg + '\n')

def code_files(): return D.code_files() + [os.path.join(HERE, 'b_D1_fix2.py')]

# ------------------------------------------------------------------ D-D1-16: register rows of batch D1
def d1_keys(J, FX, extra=()):
    return set(J['keys'].values()) | {J['key_infra']} | set(FX['keys'].values()) | set(extra)

def is_d1_row(x, keys):
    return x.get('key', '').split('|rerun')[0] in keys or bool(NAME_RE.search(x.get('name', '')))

def filter_counts(path, keys):
    old, new = [], []
    for i, ln in enumerate(open(path), 1):
        if not ln.strip(): continue
        x = json.loads(ln)
        if x.get('key', '').split('|rerun')[0] in keys or 'batch D1' in x.get('name', ''): old.append(i)
        if is_d1_row(x, keys): new.append(i)
    return dict(old_filter_rows=len(old), strict_rows=len(new), strict_first_line=new[0] if new else None, strict_last_line=new[-1] if new else None,
                strict_contiguous=bool(new == list(range(new[0], new[-1] + 1))) if new else None, extra_rows_old_filter=len(old) - len(set(old) & set(new)))

# ------------------------------------------------------------------ D-D1-18: Holm over the 18 proposal arms
def holm(p):
    """Holm step-down adjusted p-values (dict name -> p)"""
    names = sorted(p, key=lambda k: (p[k], k)); m = len(names); out = {}; run = 0.
    for j, k in enumerate(names):
        run = max(run, min(1., (m - j) * p[k])); out[k] = run
    return out

def cross_family(J, D11):
    prim = D11['cross_family']['primary']; P = prim['p']
    if len(P) != CROSS_ARMS or prim['n'] != CROSS_ARMS: raise SystemExit(f'D11 cross-family list has {len(P)} arms, expected {CROSS_ARMS}')
    d11_cells = {f'D1.1-{c}': v['holm_p'] for c, v in J['D11']['cells'].items() if c != 'd-g0'}
    eq_d1 = max(abs(P[k] - v) for k, v in d11_cells.items())
    eq_b75 = max(abs(P[k] - v['p']) for k, v in J['D11']['b75_p_source'].items())
    H = holm(P); eq_holm = max(abs(H[k] - prim['holm'][k]) for k in P)
    cells = {k: dict(own_p=P[k], holm18=H[k], d11_holm18=prim['holm'][k], met=bool(H[k] < .05)) for k in d11_cells}
    return dict(arms=list(P), own_p=P, holm18=H, d11_holm18=prim['holm'], d11_met=prim['met'], max_abs_diff_d1_p=eq_d1, max_abs_diff_b75_p=eq_b75,
                max_abs_diff_holm_vs_d11=eq_holm, d1_cells=cells, met=[k for k in P if H[k] < .05], d1_cells_met=[k for k, v in cells.items() if v['met']])

# ------------------------------------------------------------------ D-D1-19: the D1.2 ratio path
def path_measures(s, vl, ad, Ll, Ld):
    """vl, ad: daily lump account and DCA12 account (index = engine days, S .. S + 24 months - 1 day); Ll, Ld: the two ledgers"""
    e = day_(months(s, 24) - DAY); r = (vl / ad).dropna(); rT = float(r.loc[e])
    out = dict(start=str(day_(s).date()), r_T=rT)
    for lab, d0 in (('dca_end', day_(months(s, 12) - DAY)), ('last_tranche', day_(months(s, 11)))):
        seg = r[(r.index >= d0) & (r.index <= e)]
        out[f'maxdev_from_{lab}'] = float(np.max(np.abs(seg.values / rT - 1.)))
        out[f'n_days_from_{lab}'] = int(len(seg))
    for h in (12, 18, 24): out[f'r_{h}'] = float(r.loc[day_(months(s, h) - DAY)])
    t0 = day_(months(s, 12) - DAY) + DAY; t1 = e + DAY + pd.Timedelta(minutes=1)
    a = Ll[(Ll.time >= t0) & (Ll.time < t1)].reset_index(drop=True); b = Ld[(Ld.time >= t0) & (Ld.time < t1)].reset_index(drop=True)
    same = bool(len(a) == len(b) and (a.time.values == b.time.values).all() and (a.track.values == b.track.values).all() and (a.side.values == b.side.values).all())
    out['orders_after'] = dict(lump=int(len(a)), dca=int(len(b)), same_times_tracks_sides=same,
                               qty_ratio_maxdev=(float(np.max(np.abs(a.btc.values / b.btc.values / rT - 1.))) if same and len(a) else None))
    return out

def keep_lump_stats(ratio, half):
    """ratio, half: arrays over the 96 starts; the registered rule's statistics (analyse_d12)"""
    ratio = np.asarray(ratio, float); half = np.asarray(half); win = ratio > 1
    o = dict(win_h1=float(win[half == 1].mean()), win_h2=float(win[half == 2].mean()), n_win_h1=int(win[half == 1].sum()), n_win_h2=int(win[half == 2].sum()),
             p10_ratio=D.pctl(ratio, 10), median_ratio=float(np.median(ratio)))
    o['met'] = bool(o['win_h1'] >= .65 and o['win_h2'] >= .65 and o['p10_ratio'] >= .80)
    return o

def cond_stats(tw_l, tw_d, half, in_bucket):
    tw_l, tw_d, half, ib = (np.asarray(x) for x in (tw_l, tw_d, half, in_bucket)); ib = ib.astype(bool)
    cr = np.where(ib, tw_d, tw_l) / tw_l
    c1 = cr[ib & (half == 1)] > 1; c2 = cr[ib & (half == 2)] > 1
    o = dict(n_bucket_h1=int((ib & (half == 1)).sum()), n_bucket_h2=int((ib & (half == 2)).sum()), win_vs_lump_h1=float(c1.mean()), win_vs_lump_h2=float(c2.mean()),
             p10_c_over_lump_bucket=D.pctl(cr[ib], 10), median_c_over_lump_bucket=float(np.median(cr[ib])))
    o['met'] = bool(o['win_vs_lump_h1'] >= .65 and o['win_vs_lump_h2'] >= .65 and o['p10_c_over_lump_bucket'] >= .80)
    return o

def summarize(rows, W12csv, J):
    out = {}
    for mr in ('fixed10', 'price'):
        X = [r for r in rows if r['min_rule'] == mr]; half = np.array([r['half'] for r in X])
        md = np.array([r['maxdev_from_dca_end'] for r in X]); mt = np.array([r['maxdev_from_last_tranche'] for r in X])
        oa = [r['orders_after'] for r in X]
        o = dict(n=len(X), maxdev_from_dca_end=dict(max=float(md.max()), median=float(np.median(md)), n_above_1e9=int((md > 1e-9).sum())),
                 maxdev_from_last_tranche=dict(max=float(mt.max()), median=float(np.median(mt)), n_above_1e9=int((mt > 1e-9).sum())),
                 orders_after=dict(n_same=int(sum(x['same_times_tracks_sides'] for x in oa)), n_starts=len(oa),
                                   qty_ratio_maxdev=max((x['qty_ratio_maxdev'] or 0.) for x in oa), total_lump=int(sum(x['lump'] for x in oa)), total_dca=int(sum(x['dca'] for x in oa))),
                 horizons={str(h): keep_lump_stats([r[f'r_{h}'] for r in X], half) for h in (12, 18, 24)})
        # (i) reproduction
        C = W12csv[W12csv.min_rule == mr].reset_index(drop=True)
        if len(C) != len(X) or any(str(TT(a).date()) != r['start'] for a, r in zip(C.start, X)): raise SystemExit('start dates differ from D1_2_windows.csv')
        dl = float(np.max(np.abs(C.tw_lump.values - np.array([r['tw_lump'] for r in X]))))
        dd = float(np.max(np.abs(C.tw_dca.values - np.array([r['tw_dca'] for r in X]))))
        reg = J['D12'][mr]; k24 = o['horizons']['24']
        cnd = cond_stats([r['tw_lump'] for r in X], [r['tw_dca'] for r in X], half, C.in_bucket.values)
        stat_diff = max(abs(k24[f] - reg[f]) for f in ('win_h1', 'win_h2', 'p10_ratio', 'median_ratio'))
        cnd_diff = max(abs(cnd[f] - reg['conditional'][f]) for f in ('win_vs_lump_h1', 'win_vs_lump_h2', 'p10_c_over_lump_bucket', 'median_c_over_lump_bucket'))
        o['reproduction'] = dict(tw_lump_max_abs_diff=dl, tw_dca_max_abs_diff=dd, stats_max_abs_diff=stat_diff, cond_max_abs_diff=cnd_diff,
                                 decisions_equal=bool(k24['met'] == reg['keep_lump']['met'] and cnd['met'] == reg['conditional']['met']),
                                 n_bucket_equal=bool(cnd['n_bucket_h1'] == reg['conditional']['n_bucket_h1'] and cnd['n_bucket_h2'] == reg['conditional']['n_bucket_h2']))
        out[mr] = o
    return out

def run_d12_paths(K, starts=None):
    rows = []; t0 = time.time(); starts = D.D12_STARTS if starts is None else starts
    for i, s in enumerate(starts):
        e = months(s, 24) - DAY; part = 1000. / 12.; deps = [(months(s, k), part) for k in range(1, 12)]
        for mr in ('fixed', 'price'):
            rl = D.run_d1(K, s, e, 1000., min_rule=mr)
            rd = D.run_d1(K, s, e, part, min_rule=mr, deps=deps)
            vl = rl['days'].value.ffill(); vd = rd['days'].value.ffill()
            und = pd.Series(0., index=rd['days'].index)
            for d, x in deps: und[und.index < day_(d)] += x
            ad = vd + und
            m = path_measures(s, vl, ad, rl['L'], rd['L'])
            m.update(min_rule='fixed10' if mr == 'fixed' else 'price', half=1 if s < TT('2018-01-01') else 2, tw_lump=float(vl.iloc[-1]), tw_dca=float(ad.iloc[-1]))
            rows.append(m)
        if i % 24 == 0: log(f'D1.2 path start {i + 1}/{len(starts)}, {time.time() - t0:.0f} s')
    return rows

def register_fix(REG, prereg):
    cfg = D.arm_config('D1.2-lump', 'D1.2', prereg)
    return REG.register('deterministic', NAME, dict(cfg, fix_round=2, design='rerun of D1.2 lump and DCA12 for the post-DCA ratio path (D-D1-19)'), W12, code_files(),
                        kind='variant', note='fix round 2 (verifier finding 4, informational): counted rerun of D1.2; decides nothing (2.9, 2.14)')

def main():
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True)
    prereg = lib.check_prereg(); lib.check_snapshot(); log('fix round 2 start; PREREG', prereg[:16])
    have = lib.sha256_file(os.path.join(HERE, 'b_D1.py'))
    if have != REGISTERED_SHA: raise SystemExit(f'b_D1.py differs from the registered file: {have}')
    J = json.load(open(os.path.join(OUTD, 'D1.json'))); FX = json.load(open(os.path.join(OUTD, 'D1_fix1.json')))
    fx1 = lib.sha256_file(os.path.join(HERE, 'b_D1_fix1.py'))
    if fx1 != FX['code_sha256']['b_D1_fix1.py']: raise SystemExit('b_D1_fix1.py differs from the file of fix round 1')
    if 'fix_round_2' in J: raise SystemExit('fix round 2 already written into D1.json')
    k_reg = lib.Register.make_key(dict(D.arm_config('D1.2-lump', 'D1.2', J['prereg_sha256']), family='deterministic',
                                       name='D1.2-lump deposits_custody_tax-H2: batch D1 (deposit policy)'), ('2014-01-01', '2025-12-08'), D.code_files())
    if k_reg != J['keys']['D1.2-lump']: raise SystemExit('the registered D1.2-lump key is not reproduced from the current code files')
    # D-D1-16 (before anything is registered)
    fc = filter_counts(os.path.join(lib.OUT, 'trials.jsonl'), d1_keys(J, FX)); log('trial filter: old', fc['old_filter_rows'], 'strict', fc['strict_rows'])
    # D-D1-18
    p11 = os.path.join(lib.OUT, 'D11', 'D11.json'); D11 = json.load(open(p11))
    if D11.get('prereg_sha256') != prereg: raise SystemExit('D11.json was written under another PREREG')
    xf = cross_family(J, D11); xf['d11_json_sha256'] = lib.sha256_file(p11)
    log('cross-family: D1 p diff', xf['max_abs_diff_d1_p'], 'B7.5 p diff', xf['max_abs_diff_b75_p'], 'Holm vs D11', xf['max_abs_diff_holm_vs_d11'], 'met', xf['met'])
    # D-D1-19
    REG = lib.register()
    if any(r.get('name', '') == NAME for r in REG.T.rows()): raise SystemExit('fix round 2 already registered: a rerun must be registered as a counted variant')
    K = register_fix(REG, prereg); log('registered', K[:16])
    rows = run_d12_paths(K)
    W12csv = pd.read_csv(os.path.join(OUTD, 'D1_2_windows.csv'))
    S = summarize(rows, W12csv, J)
    for mr, o in S.items():
        log(mr, 'reproduction', o['reproduction'], 'maxdev from DCA end', o['maxdev_from_dca_end'], 'orders after', o['orders_after'])
    f = S['fixed10']
    REG.update(K, 'ran', n=len(D.D12_STARTS), note=(f"fix round 2: registered D1.2 reproduced (TW max abs diff {max(f['reproduction']['tw_lump_max_abs_diff'], f['reproduction']['tw_dca_max_abs_diff']):.3g}); "
                                                    f"post-DCA lump/DCA12 ratio max rel deviation {f['maxdev_from_dca_end']['max']:.3g}; decides nothing"))
    fc_after = filter_counts(os.path.join(lib.OUT, 'trials.jsonl'), d1_keys(J, FX, [K]))
    res = dict(prereg_sha256=prereg, keys=dict(rerun=K), b_D1_sha256=have, b_D1_fix1_sha256=fx1, registered_key_reproduced=True,
               trial_filter=dict(before=fc, after=fc_after, pattern=NAME_RE.pattern), cross_family=xf, d12_paths=S, d12_rows=rows,
               trial_status={'D1.2-lump-fix2': dict(status='ran', key=K, n=len(D.D12_STARTS))})
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files()}
    res['prereg_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    res['utc'] = dict(start=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t0)), end=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    out = D.jsonable(res)
    with open(os.path.join(OUTD, 'D1_fix2.json'), 'w') as fh: json.dump(out, fh, indent=1)
    J['fix_round_2'] = dict(file='out/D1/D1_fix2.json', code_sha256=out['code_sha256']['b_D1_fix2.py'], keys=out['keys'], trial_status=out['trial_status'],
                            cross_family_complete={k: v['holm18'] for k, v in out['cross_family']['d1_cells'].items()}, cross_family_met=out['cross_family']['met'],
                            d12_reproduction=out['d12_paths']['fixed10']['reproduction'], d12_post_dca_ratio_maxdev=out['d12_paths']['fixed10']['maxdev_from_dca_end'],
                            verdicts_unchanged=True, utc=out['utc'])
    with open(os.path.join(OUTD, 'D1.json'), 'w') as fh: json.dump(J, fh, indent=1)
    log('done', round(time.time() - t0), 's')
    return res

# ------------------------------------------------------------------ development on synthetic series (2.13)
def dev(seed=11):
    rng = np.random.default_rng(seed)
    # 1) Holm on known values
    h = holm(dict(a=.01, b=.04, c=.03, d=.5)); want = dict(a=.04, b=.09, c=.09, d=.5)
    assert all(abs(h[k] - want[k]) < 1e-12 for k in want), h
    assert all(v == 1. for v in holm({str(i): 1. for i in range(18)}).values())
    # 2) path measures on a synthetic pair: DCA account = lump / R after the DCA period (scale-invariant), noise before
    s = TT('2016-03-01'); idx = pd.date_range(s, months(s, 24) - DAY, freq='D', tz='UTC')
    vl = pd.Series(1000. * np.exp(np.cumsum(rng.normal(0, .03, len(idx)))), index=idx)
    R = 1.37; ad = vl / R; pre = idx < day_(months(s, 11)); ad[pre] = ad[pre] * (1 + rng.normal(0, .05, pre.sum()))
    tl = pd.DatetimeIndex([s + pd.Timedelta(days=int(d), hours=1) for d in (3, 40, 400, 500, 700)])
    Ll = pd.DataFrame(dict(time=tl, track=['CORE'] * 5, side=['BUY', 'SELL', 'BUY', 'SELL', 'BUY'], btc=[.01, .02, .03, .04, .05]))
    Ld = Ll.copy(); Ld['btc'] = Ll.btc / R; Ld.loc[0, 'btc'] = .3
    m = path_measures(s, vl, ad, Ll, Ld)
    assert m['maxdev_from_dca_end'] < 1e-12 and m['maxdev_from_last_tranche'] < 1e-12 and abs(m['r_T'] - R) < 1e-12, m
    assert m['orders_after']['same_times_tracks_sides'] and m['orders_after']['lump'] == 3 and m['orders_after']['qty_ratio_maxdev'] < 1e-12, m
    ad2 = ad.copy(); ad2[idx >= day_(months(s, 18))] *= 1.01
    m2 = path_measures(s, vl, ad2, Ll, Ld.drop(index=4))
    assert abs(m2['maxdev_from_dca_end'] - .01) < 1e-9 and abs(m2['r_T'] - R / 1.01) < 1e-12 and abs(m2['r_12'] - R) < 1e-12, m2
    assert not m2['orders_after']['same_times_tracks_sides'] and m2['orders_after']['qty_ratio_maxdev'] is None, m2
    # 3) keep-lump and conditional statistics on synthetic ratios (the registered formulas)
    half = np.r_[np.ones(48, int), 2 * np.ones(48, int)]; ratio = np.exp(rng.normal(.1, .2, 96))
    k = keep_lump_stats(ratio, half)
    assert abs(k['win_h1'] - (ratio[:48] > 1).mean()) < 1e-12 and abs(k['p10_ratio'] - np.percentile(ratio, 10)) < 1e-12
    ib = rng.random(96) < .5; tl_, td_ = 1000 * ratio, np.full(96, 1000.)
    c = cond_stats(tl_, td_, half, ib); assert c['n_bucket_h1'] == int(ib[:48].sum())
    # 4) trial filter
    keys = {'k1', 'k2'}
    assert is_d1_row(dict(key='k1|rerun1', name='x'), keys) and is_d1_row(dict(key='z', name='batch D1: development'), keys)
    assert is_d1_row(dict(key='z', name='D1.3 ...: batch D1 fix round 1, ...'), keys)
    assert not any(is_d1_row(dict(key='z', name=f'arm: batch D{n} (x)'), keys) for n in (10, 11, 12, 13, 14))
    # 5) registration plumbing on a throw-away register
    with lib.temp_register() as REG:
        K = register_fix(REG, 'dev'); REG.require(K)
        REG.update(K, 'ran', n=96, note='dev'); assert any(r.get('status') == 'ran' for r in REG.T.rows())
    print('dev ok')

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    else: dev()
