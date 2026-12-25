"""research_V0.12 batch DX-ST: one joint random-walk test over horizons (PREREG.md section 11, tf28.md TF-STRUCT). Descriptive: no alpha, no source, no rule. It
labels CMR together with DX-PD.

  returns     5-minute log returns of the Bitstamp minutes in S1i and in S2 (a minute without a trade carries the price)
  statistic   Chow and Denning (1993): the largest |z| over the horizons 15m, 1h, 4h, 1d and 1w (3, 12, 48, 288 and 2,016 returns), z = the variance ratio less 1
              over its heteroskedasticity-robust standard error (Lo and MacKinlay 1988, overlapping returns, unbiased)
  null        Kim's (2006) wild bootstrap: every return times an independent N(0, 1) number, the same statistic. The products have no autocorrelation and keep the size
              of every return in its place, so volatility clusters, the hours of the day, fat tails and returns of zero are in the null. Not in the null: the bounce
              between bid and ask, a small reversal from minute to minute without a structure to trade on. A bounce of 3 bp to each side is enough to depart
  hourly      the same test from returns of 1 hour over 4h, 1d and 1w, which the bounce hardly reaches
  departs     the bootstrap p is at most 0.05 in S1i and in S2, from returns of 5 minutes and also from returns of 1 hour (RULE names the reading that is
              the label; the others are printed, the registered statistic alone among them)

gate.json: departs, by_reading, and structural_support, the word for CMR that needs DX-PD's label as well: 'yes' only if DX-ST departs, 'by DX-PD alone, not
confirmed by DX-ST', 'no' if neither departs, 'not known' if DX-PD gave no label. Roll's estimate of the bounce is printed beside and decides nothing. When DX-PD
departs, the two causes that can do that without any structure stand beside the label: a bounce, and a volatility that rises after falls (its two numbers are DX-PD's).

  python3 -B b_dxst.py                         the real run (needs out/run_ok_DX-ST.json and complete TF0, HV, CM and DX-PD)
  python3 -B b_dxst.py --dry W0 --to DIR       the real length"""
import sys; sys.dont_write_bytecode = True
import math, os

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np
from numba import njit
import b_dx_core as X

HORIZONS = {'15m': 3, '1h': 12, '4h': 48, '1d': 288, '1w': 2016}; QS = np.array(list(HORIZONS.values())); HOURLY = {'4h': 4, '1d': 24, '1w': 168}; QH = np.array(list(HOURLY.values())); DRAWS = 2000; BAR = 5; KINDS = ('normal', 'signs', 'hourly')
FIVE, HOURS, BOTH, ANY, SIGNS = 'both windows', 'both windows, hourly returns', 'both windows, confirmed by hourly returns', 'any window', 'both windows, random signs'
RULE = BOTH                                                             # the label, decided before any real run (D-V12-DX-ST-1); FOUND speaks of this reading only
READINGS = {BOTH: 'p at most 0.05 in S1i and in S2, from returns of 5 minutes over 15m to 1w and also from returns of 1 hour over 4h to 1w', FIVE: 'p at most 0.05 in S1i and in S2: the registered statistic alone, returns of 5 minutes over 15m, 1h, 4h, 1d and 1w',
            HOURS: 'p at most 0.05 in S1i and in S2 from returns of 1 hour over 4h, 1d and 1w alone: hardly touched by the bounce between bid and ask', ANY: 'the registered statistic, the largest |z| over the horizons and both windows, p at most 0.05',
            SIGNS: 'the registered statistic in S1i and in S2, the returns times +1 or -1 instead of N(0, 1)'}
READINGS = {k: READINGS[k] for k in (RULE, *(k for k in READINGS if k != RULE))}                                             # the label's reading is printed first

FOUND = ((17, 20, 3, 20), (20, 20, 20, 20), 0, 430, '99 draws from returns of 5 minutes and 199 from hourly ones'); EITHER = ((20, 20, 3, 20), (20, 20, 20, 20), 0, 420, '199 random paths or draws of a kind (19 for steps of 5 minutes in 100 of the 420 worlds)')        # X.strict: DX-ST's rule alone; DX-ST or DX-PD on the same worlds
OWN = f"where it does, DX-ST's rule departed in {X.ST_BOUNCE}"                                                              # X.strict beside DX-ST's own rule
ALONE = 'by DX-PD alone, not confirmed by DX-ST'
OTHER = 'DX-ST other readings'                                                                                               # one counted key for them all

# ------------------------------------------------------------------ the statistic
@njit(cache=False)
def ratios(y, qs):
    """(VR, z) per horizon q: overlapping q-sums of the demeaned returns, unbiased variances, and Lo-MacKinlay's z* that is robust to heteroskedasticity:
    phi* = sum over j < q of (2 (q - j) / q)^2 delta_j, delta_j = sum_t e_t^2 e_(t-j)^2 / (sum e^2)^2. The sums over j are kept as running moments, O(T) per horizon, and made anew every q returns, because a rounding
    error in them grows with the square of the steps"""
    T = len(y); mu = y.mean(); e = y - mu; s = 0.; vr = np.empty(len(qs)); z = np.empty(len(qs)); w = np.empty(T)
    for t in range(T): w[t] = e[t] * e[t]; s += w[t]
    if not s > 0.: vr[:] = np.nan; z[:] = np.nan; return vr, z
    w /= s
    for i in range(len(qs)):
        q = qs[i]; c = 0.; v = 0.; a = 0.; b = 0.; d = 0.; ph = 0.
        for t in range(T):
            c += e[t]
            if t >= q: c -= e[t - q]
            if t >= q - 1: v += c * c
            if t % q == 0:
                a = 0.; b = 0.; d = 0.
                for j in range(1, min(q, t + 1)): u = w[t - j]; a += u; b += j * u; d += j * (j * u)
            ph += w[t] * 4. * (a - 2. * b / q + d / q / q)                               # a, b, d = the sums of j^0, j^1, j^2 times w[t - j] over 1 <= j < q
            u = w[t - q + 1] if t >= q - 1 else 0.                                       # it had lag q - 1 at t and leaves now
            d += 2. * b + a + w[t] - q * q * u; b += a + w[t] - q * u; a += w[t] - u
        vr[i] = v / (q * (T - q + 1.) * (1. - q / T)) / (s / (T - 1.)); z[i] = (vr[i] - 1.) / math.sqrt(ph)
    return vr, z

def hourly(y): return y.reshape(-1, 60 // BAR).sum(1)

def bootstrap(y, g, n, kind, qs=None):
    """n x horizons: |z| of the returns times independent numbers (Kim: N(0, 1); 'signs': +1 or -1)"""
    qs = QS if qs is None else qs; out = np.empty((n, len(qs)))
    for i in range(n): out[i] = np.abs(ratios(y * (g.integers(0, 2, len(y)) * 2. - 1. if kind == 'signs' else g.standard_normal(len(y))), qs)[1])
    return out

def p_value(x, draws):
    """the share of the draws, the real value among them, that are at least as large; 1 for a series without any move, which cannot depart"""
    return float((1 + (draws >= x).sum()) / (1 + len(draws))) if math.isfinite(x) else 1.

def judge(W):
    """the readings of 'departs' from {window: dict(z, normal, signs; from hourly returns: z_hourly, hourly)}"""
    p = {k: [p_value(np.abs(w['z_hourly' if k == 'hourly' else 'z']).max(), w[k].max(1)) for w in W.values()] for k in KINDS}
    top = max(np.abs(w['z']).max() for w in W.values()); joint = p_value(top, np.max([w['normal'].max(1) for w in W.values()], 0))          # the windows' draws are independent
    r = {BOTH: max(p['normal'] + p['hourly']), FIVE: max(p['normal']), HOURS: max(p['hourly']), ANY: joint, SIGNS: max(p['signs'])}
    return dict(p=p, any_window=joint, readings={k: dict(rule=READINGS[k], p=v, departs=bool(v <= .05)) for k, v in ((k, r[k]) for k in READINGS)})


# ------------------------------------------------------------------ the run
ARMS = [R.Arm('DX-ST', 'descriptive', 'DX-ST joint random-walk test over horizons: Chow-Denning with a wild bootstrap', '11', dict(entry='DX-ST', returns='5m', horizons=list(HORIZONS), hourly=list(HOURLY), draws=DRAWS, weights='N(0,1)', windows=['S1i', 'S2'], rule=RULE), X.SPAN, note=X.NOTE),
        R.Arm(OTHER, 'descriptive', 'DX-ST other readings: the other forms of the rule for the label, the bounce by Roll', '11', dict(entry='DX-ST', readings=[k for k in READINGS if k != RULE], bounce='Roll, one-minute returns', windows=['S1i', 'S2']), X.SPAN, kind='variant', note='reading; not in the plan of 2.9 (D-V12-DX-ST-3)')]

def returns_(ctx):
    """the 5-minute log returns of every window, without the days that TF0 removed. The first return of a window starts from the last close before it"""
    P = X.C.minutes(X.A18 - 1, X.AE); c = P['lc'][1439::BAR]; r = np.diff(c); ok = np.repeat(X.days_left(ctx)[X.A18:X.AE], 1440 // BAR); out = {}
    for k, (a, b) in X.WINDOWS.items(): s = slice((a - X.A18) * 1440 // BAR, (b - X.A18) * 1440 // BAR); out[k] = r[s][ok[s]]
    return dict(r=out, roll=X.roll(P['lc'], X.A18 - 1, X.days_left(ctx)), missing=P['missing'], without_trade=int((~P['tr'][1440:]).sum()))

def _window(ctx, item):
    k, kind, i, n = item; y = ctx.r['returns']['r'][k]; g = np.random.default_rng([ctx.seed(X.ROW['DX-ST'], X.wtype(ctx)), list(X.WINDOWS).index(k), KINDS.index(kind), i]); return bootstrap(hourly(y), g, n, kind, QH) if kind == 'hourly' else bootstrap(y, g, n, kind)

def boot(ctx):
    """both windows, both kinds of weights and the hourly returns, in parts of 250 draws"""
    it = [(k, kind, i, 250) for k in X.WINDOWS for kind in KINDS for i in range(DRAWS // 250)]; x = ctx.map(_window, it); out = {}
    for k in X.WINDOWS: y = ctx.r['returns']['r'][k]; (vr, z), (vh, zh) = ratios(y, QS), ratios(hourly(y), QH); out[k] = dict(n=len(y), vr=vr, z=z, vr_hourly=vh, z_hourly=zh, **{kind: np.concatenate([v for a, v in zip(it, x) if a[:2] == (k, kind)]) for kind in KINDS})
    return out

def word(v, p): return 'within chance' if p > .05 else 'the moves partly turn back (below 1)' if v < 1 else 'the moves partly go on (above 1)'      # no direction without a small p

def finish(ctx, r):
    B, d = r['bootstrap'], r['returns']; J = judge(B); rows = []; dep = J['readings'][RULE]['departs']
    for k, w in B.items():
        for i, h in enumerate(HORIZONS): rows.append(dict(window=k, returns_of='5m', horizon=h, returns=w['n'], variance_ratio=w['vr'][i], z=w['z'][i], p_of_this_horizon_alone=p_value(abs(w['z'][i]), w['normal'][:, i]), p_random_signs=p_value(abs(w['z'][i]), w['signs'][:, i])))
        for i, h in enumerate(HOURLY): rows.append(dict(window=k, returns_of='1h', horizon=h, returns=w['n'] // 12, variance_ratio=w['vr_hourly'][i], z=w['z_hourly'][i], p_of_this_horizon_alone=p_value(abs(w['z_hourly'][i]), w['hourly'][:, i]), p_random_signs=None))
    j = {k: int(np.abs(w['z']).argmax()) for k, w in B.items()}; H = list(HORIZONS); pd_ = ctx.gates['DX-PD'].get('departs'); p5 = ctx.gates['DX-PD'].get('five_minutes_per_window'); cm = ctx.gates['CM'].get('cmr') or {}; won = [a for a, v in cm.items() if v == 'passed']
    ph = J['p']['hourly']; note = 'Returns of 5 minutes depart and returns of 1 hour do not: the bounce between bid and ask can be all of it.' if J['readings'][FIVE]['departs'] and not J['readings'][HOURS]['departs'] else ''
    support = 'yes' if dep else ALONE if pd_ else 'not known' if pd_ is None else 'no'; label = {'yes': 'structural support: yes, at a strict rule. It says that the path is no random walk, not that it is the pattern CMR looks for; the direction stands in the variance ratios below', ALONE: f'structural support: {ALONE}', 'no': f'no structural support {X.STRICT}', 'not known': 'structural support: not known (DX-PD gave no label)'}[support]
    say = ['DX-ST: one joint test of the random walk over horizons from 15 minutes to a week. It decides nothing and creates no rule; with DX-PD it labels CMR.', X.data_line(ctx), '',
           f"Label for CMR: {label}. DX-ST {'departs' if dep else 'does not depart'}, DX-PD {'departs' if pd_ else 'does not depart' if pd_ is not None else 'gave no label'}. " + (f"Arms of CMR that passed: {', '.join(won)}." if won else 'No arm of CMR passed, so the label changes no result.'),
           '  Departs by the registered statistic alone (DX-ST, returns of 5 minutes): ' + ', '.join(f"{k} {X.yes(p <= .05)} (p = {p:.4f})" for k, p in zip(B, J['p']['normal'])) + '.' + (' By steps of 5 minutes alone (DX-PD): ' + ', '.join(f'{k} {X.yes(v)}' for k, v in p5.items()) + '.' if p5 else ''),
           X.strict(*EITHER).replace('the rule departs', 'one of the two departs')] + ([f"  DX-PD departs {'as well' if dep else 'alone'}. Two causes without any structure to trade on could do that, and DX-ST's rule departed for neither: in 0 of 64 synthetic worlds of the first (5 or 8 bp to each side in both windows) and in 0 of 119 of the second (41 of them from day to day only):"] + X.causes(d['roll'], ctx.gates['DX-PD']['volatility_after_falls']) if pd_ else [X.bounce_line(d['roll'])]) + ['',
           f"DX-ST {'departs' if dep else 'does not depart'} from a random walk (rule: {READINGS[RULE]}).", X.strict(*FOUND).replace(X.CLUSTERED, OWN)] + [
           f"  {k}: largest |z| {np.abs(w['z']).max():.2f} at {H[j[k]]}, variance ratio {w['vr'][j[k]]:.4f}: {word(w['vr'][j[k]], J['p']['normal'][i])}; p = {J['p']['normal'][i]:.4f}" for i, (k, w) in enumerate(B.items())] + [
           f"  returns of 1 hour over 4h, 1d and 1w: p = {ph[0]:.4f} in S1i and {ph[1]:.4f} in S2."] + ([f'  {note}'] if note else []); screen = list(say)            # the screen: the label and DX-ST's own result
    say += ['', 'A variance ratio of 1 is a random walk. Below 1, part of a move is given back within the horizon; above 1, part of it goes on. The size of the ratio, not the p-value, says how much:', 'with about 420,000 returns in a window a ratio that differs from 1 by one or two percent at a short horizon can already be significant, and the bounce between bid and ask alone makes the',
           'ratios from 5-minute returns smaller than 1: at 15m by about 0.3 percent for 1 bp to each side (rarely enough to depart), by about 3 percent for 3 bp (always enough).', '']
    say += X.table(rows, [('window', lambda x: x['window'], -6), ('returns', lambda x: x['returns_of'], 7), ('horizon', lambda x: x['horizon'], 7), ('variance ratio', lambda x: X.num(x['variance_ratio'], '.4f'), 14), ('z', lambda x: X.num(x['z'], '.2f'), 7), ('p alone', lambda x: X.num(x['p_of_this_horizon_alone'], '.4f'), 8), ('p alone, signs', lambda x: '' if x['p_random_signs'] is None else X.num(x['p_random_signs'], '.4f'), 14)])
    say += ['', 'Readings of "departs"' + ' (the first is the rule):'] + X.table([dict(k=k, **v) for k, v in J['readings'].items()], [('reading', lambda x: x['k'], -42), ('p', lambda x: X.num(x['p'], '.4f'), 7), ('departs', lambda x: 'yes' if x['departs'] else 'no', 7), ('rule', lambda x: '  ' + x['rule'], -1)])
    say += ['', f"{DRAWS} draws per window and kind of weights. Minutes missing in the store: {d['missing']}; minutes without a trade from 2018 on: {d['without_trade']}."]
    dev = [dict(id='D-V12-DX-ST-1', what=f"'departs' = {READINGS[RULE]} (wild-bootstrap p of the largest |z|); the other readings, the registered statistic alone among them, are printed", why='the text gives no level and no rule for the two windows, and a bounce between bid and ask of 3 bp to each side makes the statistic from 5-minute returns depart on a pure random walk (30 of 30 synthetic worlds) and hourly returns not (0 of 30); fixed before the run'),
           dict(id='D-V12-DX-ST-2', what='DX-PD is a condition of this batch', why='the label for CMR needs both entries, and the run order (section 1 and the entry RUN-R of section 16) puts DX-PD first'),
           dict(id='D-V12-DX-ST-3', what=f"one key that the plan of 2.9 does not list: '{OTHER}' (the other forms of the rule for the label; Roll's estimate of the bounce between bid and ask)", why='other readings of the text are printed and therefore counted (G8); the family is descriptive and has no bar, so nothing else moves')]
    files = {'DX-ST_RESULTS.txt': '\n'.join(say) + '\n', 'DX-ST_horizons.csv': rows, 'DX-ST.json': dict(rule=RULE, departs=dep, **J, windows={k: dict(returns=w['n'], variance_ratio=w['vr'], z=w['z'], max_abs_z=np.abs(w['z']).max(), critical_5pct=np.quantile(w['normal'].max(1), .95), critical_5pct_random_signs=np.quantile(w['signs'].max(1), .95), hourly=dict(variance_ratio=w['vr_hourly'], z=w['z_hourly'], critical_5pct=np.quantile(w['hourly'].max(1), .95))) for k, w in B.items()}, dx_pd_departs=pd_, structural_support=support, label=label, roll_bounce_bp_to_each_side=d['roll'])}
    return R.Result(files, {'DX-ST': R.Outcome('ran', t=max(np.abs(w['z']).max() for w in B.values()), n=sum(w['n'] for w in B.values()), note=f"{'departs' if dep else 'does not depart'} ({RULE})"), OTHER: R.Outcome('ran', note='descriptive: ' + ', '.join(k for k, v in J['readings'].items() if k != RULE and v['departs']) + ' depart' if any(v['departs'] for k, v in J['readings'].items() if k != RULE) else 'descriptive: none departs')}, screen,
                    gate=dict(passed=True, departs=dep, rule=RULE, five_minutes_per_window={k: p <= .05 for k, p in zip(B, J['p']['normal'])}, by_reading={k: v['departs'] for k, v in J['readings'].items()}, dx_pd_departs=pd_, structural_support=support, label=label, roll_bounce_bp_to_each_side=d['roll']), deviations=dev)

WORLDS = {
    'W0': R.World(X.CM.full_world, gates=X.gates(pd=False), about='W0 over the real span: no structure; the run that measures time, memory and disk'),
    'PW-both': R.World(X.plant(X.REVERT, X.REVERT), gates=X.gates(pd=True), about='moves turn back in both windows: departs'),
    'PW-one': R.World(X.plant(X.REVERT, X.NONE), gates=X.gates(pd=True), about='moves turn back in S1i only: one window is not enough for the rule; DX-PD departs alone'),
    'PW-gates': R.World(X.plant(X.NONE, X.NONE), gates=X.gates(pd=None, years_removed_intraday=[2023]), about='TF0 removed a year; DX-PD gave no label'),
    'TF0-failed': R.World(None, gates=X.gates(passed=False), about='TF0 did not pass: nothing runs')}

BATCH = R.Batch('DX-ST', b=8, script=__file__, arms=ARMS, steps=[('returns', returns_), ('bootstrap', boot)], finish=finish, s3=False, needs=X.NEEDS + ('DX-PD',), blocked=X.blocked, worlds=WORLDS, planned={'descriptive': 2}, about='DX-ST: joint random-walk test over horizons')

if __name__ == '__main__': sys.exit(R.main(BATCH))
