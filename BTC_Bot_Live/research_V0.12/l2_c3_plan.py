"""L2.F, component C3 of batch L2 (PREREG-2 sections 2.10, 3 and 12): the forward-plan machinery that batch FW uses for every v012 record: the pools and
their slots, e-LOND's weights, the recycling, the labels, the plan of one record on L2.N's worlds, the plan of a per-order record, look 3's rule.

Fixed by the text (2.10): the slots and their alpha; the thresholds on the planned IR (1.84, 2.04, 2.35); the planned effect (half the in-sample one, on the
long-run scale); TWF's rule (power >= 0.8 at 0.0125 on its per-order statistic); the harm stops, never split; boundaries that look 3 never moves.

Fixed here, because the text leaves them to L2.F:
  e-LOND       program level (initial wealth) 0.05. Every slot has a constant weight in proportion to its registered alpha: HV1-M 0.45, each source slot
               0.1125, together 0.90; the j-th slot-holding record of a later file gets 0.10 / (j (j + 1)), so the weights never sum above 1. A record is
               rejected at a grid look where its e-value (its Wang-Ramdas t e-process at that look, never its running maximum) is at least
               1 / (0.05 x weight x (R + 1)), R the v012 records of both pools promoted at an EARLIER look in calendar time: two records promoted at the
               same look do not lower each other's bar. The weights belong to the slots, so the order in which records are made changes nothing.
               The bound (Xu-Ramdas: with alpha_t = alpha x weight_t x (R_before + 1) the FDR is at most alpha x the sum of the weights) holds for any
               dependence between the e-values, but only if each one has mean at most 1 under its null at the look where its record stops. That look
               depends on the other records (through R and the recycled level), so each e-process has to be valid in the joint filtration of all
               records, not only in its own: an assumption (ELOND_VALID, written to L2F.json); the pool tables measure the FDR of five correlated records
  promotion    the first look that is not before day 196, nor before the first top-decile volatility day, where t is at or above the record's boundary and
               the e-value is at or above e-LOND's bar, both at that look; a harm stop on the same day wins
  harm stops   the e-process kills every record at e >= 20 from day 28 on. The return harm bound (-1 point a year) applies to every record scored on a
               return difference (HV1-M and the forward-descriptive money records) and not to a source: a loss differential has no points a year (a
               departure from the words of 2.10 and 12, decided by the owner's session on the check of C3, 2026-12-23). The upper 95% bound of a source's
               loss differential is stored at each look and shown to nobody before the record has its verdict (the same, corrected at 19:22:39 UTC)
  TWF          a per-order record has no IR: the planned-IR thresholds refuse it, in the plan and at look 3. Its label is the power of the full rule on
               its orders (plan_orders), the calendar floor with its volatility day and the harm kill included. A look with fewer than 20 orders has no
               test: it neither promotes nor stops for futility, while the harm kill keeps running. A plan above 2,000 orders raises an error
  recycling    m = the pool's made records, whatever their label (2.10: 'the other made records'): after r promotions each of the others tests at slot
               alpha x m / (m - r), from that look on (that look included); the share of a slot that no record holds stays unspent
  the scale    a plant is c |x| a day, c < 1. Its IR is given on two scales: `ir_null`, the mean over the long-run SD of the world type at effect 0 (the
               grid of the simulation), and `ir`, the mean over the planted series' own long-run SD: what an in-sample fixed-b t x sqrt(365 / days)
               estimates (D5b's hac_ir) and so the scale of the planned IR. A proportional effect also raises the long-run variance, so `ir` has a
               ceiling in every zero-inflated type; a planned IR above it is reported as not reachable, with the power at the same `ir_null` beside
  look 3       reads two numbers of days 1-84, the mean of d^2 and the number of non-zero days, never the mean of d or its sign. sigma^2 = the mean of
               d^2; planned IR x (planned sigma / sigma) is compared with the slot's threshold again. With fewer than 28 non-zero days among the 84 (one
               grid step of days that say anything about sigma) the label stays. TWF: its power is computed again at the measured dispersion and fill rate"""
import hashlib, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np
from numba import njit
from scipy import stats as sst
import l2_c3_null as N, l2_c3_stats as S, l2_c3_worlds as W

POOLS = dict(money=dict(alpha=.05, slots=('HV1-M',)), sources=dict(alpha=.05, slots=('TWF', 'TFR', 'CMQ', 'TFB')))
SLOTS = {s: dict(pool=p, alpha=q['alpha'] / len(q['slots']), place=i + 1) for p, q in POOLS.items() for i, s in enumerate(q['slots'])}
THRESHOLD = {.05: 1.84, .025: 2.04, .0125: 2.35}; ORDER_POWER = .8; TARGET = .8
WEALTH = .05; TAIL = .10; GAMMA = {s: (1 - TAIL) * q['alpha'] / sum(x['alpha'] for x in SLOTS.values()) for s, q in SLOTS.items()}
MIN_ACTIVE = 28; BLIND_DAYS = 84; MIN_ORDERS = 20; MAX_ORDERS = 2000; ORDER_RECORDS = ('TWF',)   # per-order records: no daily series, so no IR (2.10)
ELOND_VALID = "the false discovery rate is at most 0.05 x the sum of the weights, whatever the dependence between the records' e-values, if every record's e-process is valid in the joint filtration of all records (each record's look of promotion depends on the others through R and the recycled level); this is an assumption, not shown here; L2F_pools.csv measures the rate for five correlated records"
LEVELS = (-3., -2., -1., -.5, 0., .5, 1., 1.5, 1.84, 2., 2.04, 2.35, 2.5, 3., 3.5, 4., 5.); PLAN_ALPHAS = (.05, .025, .0125)
HARM_SD = (.01, .02, .05, .094, .121, .18)                                        # tracking SDs in a year (the last three: power.md 5.2)
BARS = {'HV1-M, R 0': 1 / (WEALTH * GAMMA['HV1-M']), 'HV1-M, R 1': .5 / (WEALTH * GAMMA['HV1-M']), 'source, R 0': 1 / (WEALTH * GAMMA['TFR']), 'source, R 1': .5 / (WEALTH * GAMMA['TFR']), 'five equal weights, R 0': 1 / (WEALTH * .18), 'e 20': 20.}
OFF_LOOKS = N.OFF_LOOKS

def later_gamma(j): return TAIL / (j * (j + 1))
def elond_bar(gamma, rejected): return 1. / (WEALTH * gamma * (rejected + 1))
def recycled(slot_alpha, made, promoted):
    """the level of an open record after `promoted` of the pool's `made` records were promoted (each time the share passes in equal parts)"""
    if not 0 <= promoted < made: raise ValueError('no open record is left')
    return slot_alpha * made / (made - promoted)
def no_order_record(record):
    if record in ORDER_RECORDS: raise ValueError(f'{record} is a per-order record without an IR: its label is the power of the full rule on its orders (plan_orders), not a planned-IR threshold (2.10)')
def label(planned_ir, alpha): return 'promotable' if planned_ir >= THRESHOLD[alpha] else 'forward-descriptive'
def planned_ir(in_sample_t, days): """half the in-sample effect on the long-run scale: half of t x sqrt(365 / days)"""; return .5 * in_sample_t * math.sqrt(365. / days)
def look3_label(record, ir, sigma2_plan, mean_d2, active, now):
    """look 3's rule for a slot's record: (label, the re-read planned IR) from the mean of d^2 over days 1-84 and `active`, the number of non-zero days
    among them; the mean of d and its sign are not arguments. A record without a slot stays forward-descriptive (2.10), TWF is refused"""
    no_order_record(record)
    if record not in SLOTS: return 'forward-descriptive', None
    if active < MIN_ACTIVE or not mean_d2 > 0: return now, None
    q = ir * math.sqrt(sigma2_plan / mean_d2); return label(q, SLOTS[record]['alpha']), q

def machinery(folder=None):
    """what batch FW reads: L2.F's file, checked against its hash file, as (types' long-run constants, {alpha: final boundaries}, {alpha: factor}, the file).
    Refused when L2.N calibrated no null: every record is then forward-descriptive (L2.N)"""
    d = folder or os.path.join(HERE, 'out'); p = os.path.join(d, 'L2F.json'); b = open(p, 'rb').read(); want = {os.path.basename(l.split()[1]): l.split()[0] for l in open(os.path.join(d, 'L2F.sha256'), encoding='utf-8') if l.strip()}
    if hashlib.sha256(b).hexdigest() != want.get('L2F.json'): raise RuntimeError('out/L2F.json is not the file whose hash L2.F wrote')
    j = json.loads(b)
    if not j['records_can_be_promotable']: raise RuntimeError('L2.N calibrated no null: every v012 record is forward-descriptive until an amendment validates one')
    al = {a: N.akey(a) for a in N.ALPHAS}; return {n: tuple(v) for n, v in j['long_run'].items()}, {a: np.array(j['boundaries'][k]) for a, k in al.items()}, {a: j['scale_factors'][k] for a, k in al.items()}, j

def record_boundaries(first_look_day, alpha, factor):
    """(look days, boundaries) of a record whose first grid date is `first_look_day` days after its start: D5's method on the looks that lie inside the 730-day
    box, information = day / last look, times L2.N's factor at that alpha"""
    if not 1 <= first_look_day <= 28: raise ValueError('the first grid date is 1 to 28 days after the start')
    d = np.arange(first_look_day, S.T_DAYS + 1, 28); d = d[d >= 14]; return d, factor * np.array(N.nominal_at(d, alpha))

# ------------------------------------------------------------------ one record on L2.N's worlds
def plant_of(name, ir_null, abc):
    """the plant level of an IR on the null's long-run SD, or None at c >= 1"""
    m = W.moments(name)[1]; c = ir_null * math.sqrt(abc[0] / 365.) / (1. if m is None else m); return c if m is None or abs(c) < 1 else None

def ir_null_of(name, ir, abc):
    """the IR on the null's long-run SD of the plant whose IR on its own long-run SD is `ir`; None where no plant below c = 1 has it"""
    c = W.solve_level(name, ir, abc); m = W.moments(name)[1]; return None if c is None else c * (1. if m is None else m) * math.sqrt(365. / abc[0])

def plan_unit(name, a, b, levels, abc, bounds, seed=W.A_PLAN, off=None, cv=None, sds=HARM_SD):
    """worlds a .. b-1 of a type at the plants `levels` (ir_null): per level and alpha the first look of each event under the final boundaries `bounds`
    {alpha: 26 values}. abc: long_run() of the type; off: {alpha: boundaries of the looks of a start 14 days before a grid date}; sds: the tracking SDs
    (a year, long-run, at effect 0) at which the return harm bound is read"""
    import lib_stats as LS
    cv = cv or LS.fixedb_cv(.95, .1); al = tuple(bounds); r = [W.world(name, w, a=seed) for w in range(a, b)]; X0 = S.dust(np.array([x[0] for x in r])); vd = np.array([x[1] for x in r]); n = len(X0); L = len(levels); A = len(al); none = lambda *k: np.full((n, L) + k, S.NONE, np.int8)
    ok = (np.arange(S.K) >= S.FLOOR_LOOK - 1)[None, :] & (S.LOOKS[None, :] >= vd[:, None]); lb = np.log(list(BARS.values())); usd = math.sqrt(abc[0] * 365.)
    out = dict(worlds=np.arange(a, b), reached=np.zeros((n, L), bool), bare=none(A), floor=none(A), fut=none(A), elond=none(A, len(BARS)), kill=np.full((n, L), S.NO_DAY, np.int16), harm=none(len(sds)), harm_kv=none(len(sds)), d2_84=np.full((n, L), np.nan, np.float32), d2=np.full((n, L), np.nan, np.float32), active84=np.zeros((n, L), np.int16))
    for i, ir in enumerate(levels):
        c = plant_of(name, ir, abc)
        if c is None: continue
        X = W.plant(name, X0, c); M, SE = S.look_stats(X); t = S.tstat(M, SE['fbB1']); E = S.wr_daily(X)[:, S.LOOKS - 1]; out['reached'][:, i] = True; out['kill'][:, i] = S.kill_day(-X)
        out['d2_84'][:, i] = (X[:, :BLIND_DAYS] ** 2).mean(1); out['d2'][:, i] = (X[:, :728] ** 2).mean(1); out['active84'][:, i] = (X[:, :BLIND_DAYS] != 0).sum(1)
        for h, sd in enumerate(sds): out['harm'][:, i, h] = S.harm_bound_look(M, SE['fbB1'], cv, sd, usd); out['harm_kv'][:, i, h] = S.harm_bound_look(M, SE['fbB1'], 1.8663, sd, usd)
        for j, q in enumerate(al):
            hit = t >= bounds[q][None, :]; out['bare'][:, i, j] = S.first_true(hit, S.NONE); out['floor'][:, i, j] = S.first_true(hit & ok, S.NONE); out['fut'][:, i, j] = S.futility(t, bounds[q])
            for g, v in enumerate(lb): out['elond'][:, i, j, g] = S.first_true(hit & ok & (E >= v), S.NONE)
        if ir == 0 and off: to = S.look_t(X, OFF_LOOKS); out['off'] = np.stack([S.crossing(to, off[q]) for q in al], 1).astype(np.int8)
    return out

def events(u, i, j, harm=None, bar=None):
    """classify() of a unit's level i and alpha j: the first event of the box, with the return harm bound at tracking SD index `harm` (records scored on a
    return difference; None: a source) and with e-LOND's bar (index into BARS) added to the promotion; None: the group-sequential test alone"""
    n = len(u['kill']); promo = u['floor'][:, i, j] if bar is None else u['elond'][:, i, j, bar]; return S.classify(promo.astype(int), u['fut'][:, i, j].astype(int), np.full(n, S.NONE) if harm is None else u['harm'][:, i, harm].astype(int), u['kill'][:, i].astype(int))

def mde(levels, power, target=TARGET):
    """the IR (on the scale of `levels`) where the power reaches the target, linear between the levels; None where no reachable level does"""
    x = [(l, p) for l, p in zip(levels, power) if p is not None and l >= 0]
    for (l0, p0), (l1, p1) in zip(x, x[1:]):
        if p0 < target <= p1: return l0 + (target - p0) / (p1 - p0) * (l1 - l0)
    return None

def at_ir(rows, ir, f, scale='ir'):
    """a rate read off a power table at the IR `ir`, linear between the levels; None above the largest level"""
    x = [(r[scale], f(r)) for r in rows if r['reached'] and r[scale] >= 0]; k = [i for i, (v, _) in enumerate(x) if v >= ir]
    if not k: return None
    i = k[0]; return x[0][1] if i == 0 else x[i - 1][1] + (ir - x[i - 1][0]) / (x[i][0] - x[i - 1][0]) * (x[i][1] - x[i - 1][1])

def power_table(name, u, levels, alphas, abc, sds=HARM_SD):
    """{alpha: rows per level, MDE80} of one type: power of the bare test, of the full rule of a source record and of a money record at each tracking SD, each
    with and without e-LOND, and the stops. The MDE80 of each reading is given on both scales"""
    out = {}; n = len(u['kill']); bk = list(BARS); rate = lambda m: float(np.mean(m)); irs = [float(W.long_run_ir(name, plant_of(name, l, abc), abc)) if u['reached'][0, i] else None for i, l in enumerate(levels)]
    def money(i, j, h):
        e, x = events(u, i, j, h), events(u, i, j, h, 0); b = u['harm'][:, i, h] < S.K
        return dict(full=rate(e['promote']), full_with_elond=rate(x['promote']), harm_bound_365=rate(u['harm'][:, i, h] < 13), harm_bound_730=rate(b), harm_bound_730_kv=rate(u['harm_kv'][:, i, h] < S.K), any_stop=rate(b | (u['kill'][:, i] <= 730)))
    for j, q in enumerate(alphas):
        rows = []
        for i, l in enumerate(levels):
            if irs[i] is None: rows.append(dict(ir_null=l, reached=False)); continue
            ev = events(u, i, j); rows.append(dict(ir_null=l, ir=irs[i], reached=True, worlds=n, bare=rate(u['bare'][:, i, j] < S.K), full=rate(ev['promote']), futile=rate(ev['futile']), stopped_by_the_kill=rate(ev['kill']), kill_365=rate(u['kill'][:, i] <= 365), kill_730=rate(u['kill'][:, i] <= 730), median_day=float(np.median(ev['day'][ev['promote']])) if ev['promote'].any() else None,
                              full_with_elond={k: rate(events(u, i, j, bar=g)['promote']) for g, k in enumerate(bk)}, money={f'{100 * sd:g}': money(i, j, h) for h, sd in enumerate(sds)}))
        ks = [k for k, r in enumerate(rows) if r['reached']]; both = lambda f: dict(ir=mde([rows[k]['ir'] for k in ks], [f(rows[k]) for k in ks]), ir_null=mde([rows[k]['ir_null'] for k in ks], [f(rows[k]) for k in ks]))
        out[q] = dict(rows=rows, largest_ir=float(W.long_run_ir(name, .999999, abc)) if W.moments(name)[1] is not None else None, mde80=dict(bare=both(lambda r: r['bare']), full=both(lambda r: r['full']), full_with_elond={k: both(lambda r: r['full_with_elond'][k]) for k in bk}, money={f'{100 * sd:g}': both(lambda r: r['money'][f'{100 * sd:g}']['full']) for sd in sds}))
    return out

def look3_table(u, levels, alphas, ratios=(1., 1.5, 1 / 1.5)):
    """how look 3 re-labels: per alpha and planned IR, the share of worlds promotable after day 84 when the forward sigma is `ratio` times the planned one, and
    the share of null worlds that pass the bare test and are promotable (the size after the re-labelling)"""
    z = levels.index(0.); s2 = float(u['d2'][:, z].mean()); d = u['d2_84'][:, z].astype(float); act = u['active84'][:, z]; keep = act < MIN_ACTIVE; ln = np.log(np.maximum(d, 1e-300) / s2)[~keep] / 2; out = dict(no_reading=float(keep.mean()), sd_of_ln_sigma=float(ln.std()) if len(ln) else None, median_sigma_ratio=float(np.exp(np.median(ln))) if len(ln) else None, rows=[])
    for j, q in enumerate(alphas):
        for ir in (1., 1.5, THRESHOLD[q], 2.5, 3., 4.):
            now = label(ir, q) == 'promotable'; row = dict(alpha=q, planned_ir=ir, before=now)
            for r in ratios:
                with np.errstate(divide='ignore'): p = np.where(keep, now, ir * np.sqrt(s2 / np.maximum(d * r * r, 1e-300)) >= THRESHOLD[q])
                row[f'promotable_at_sigma_x{r:.3g}'] = float(p.mean()); row[f'null_pass_and_promotable_x{r:.3g}'] = float((p & (u['bare'][:, z, j] < S.K)).mean())
            for m in (10, 42):                                                    # the same with another minimum of non-zero days, sigma as planned
                with np.errstate(divide='ignore'): p = np.where(act < m, now, ir * np.sqrt(s2 / np.maximum(d, 1e-300)) >= THRESHOLD[q])
                row[f'promotable_with_a_minimum_of_{m}_days'] = float(p.mean())
            out['rows'].append(row)
    return out

def plan(record, ir, long_run_sd_points, abcs, bounds, worlds=1000, seed=W.A_PLAN, alpha=None, types=W.ZERO_INFLATED):
    """the D5b-type plan of one daily record before its hash. record: a slot's name (its alpha is the slot's) or any name with `alpha`; ir: the planned IR,
    already half the in-sample one (planned_ir()); long_run_sd_points: the record's tracking SD in points a year (for a source its SD in the loss's own
    unit x 100, or None: it only puts the MDE80 in that unit); abcs, bounds: L2.N's constants of the types and final boundaries {alpha: values}. Per type:
    the power of the full rule with and without e-LOND, the MDE80 as IR and in points, the false harm stops. The full rule holds the return harm bound for
    every record but a source; a money record without a slot and without its tracking SD gets a plan that says that the bound is not in it. The label reads
    the planned IR alone (2.10). Every power that is quoted has the power with e-LOND beside it, the rule that will be used (the owner's session on
    D-V12-L2-23); a record without a slot has none. TWF is refused: plan_orders"""
    no_order_record(record); slot = SLOTS.get(record); q = alpha if slot is None else slot['alpha']; source = slot is not None and slot['pool'] == 'sources'; per = {}; bar = 'source, R 0' if source else 'HV1-M, R 0'
    if slot is not None and not source and not long_run_sd_points: raise ValueError('a money record needs its tracking SD in points a year')
    sds = (long_run_sd_points / 100.,) if long_run_sd_points else (.01,); key = f'{100 * sds[0]:g}'; bound = bool(long_run_sd_points) and not source
    said = 'not applicable: a loss differential has no points a year' if source else 'in the full rule' if bound else 'NOT in the full rule of this plan: no tracking SD was given'
    for n in types:
        at = ir_null_of(n, ir, abcs[n]); lv = tuple(sorted({*LEVELS, float(ir), *(() if at is None else (float(at),))})); u = plan_unit(n, 0, worlds, lv, abcs[n], {q: np.asarray(bounds[q], float)}, seed=seed, sds=sds); t = power_table(n, u, lv, (q,), abcs[n], sds)[q]
        pick = lambda r: (r['money'][key]['full'], r['money'][key]['full_with_elond'] if slot else None) if bound else (r['full'], r['full_with_elond'][bar] if slot else None); rows = {r['ir_null']: r for r in t['rows']}; z = rows[0.]; m = t['mde80']['money'][key] if bound else t['mde80']['full']; hit = rows.get(at) if at is not None else None; same = rows[float(ir)]
        per[n] = dict(reachable=hit is not None, largest_ir=t['largest_ir'], power_bare=hit['bare'] if hit else None, power_full=pick(hit)[0] if hit else None, power_full_with_elond=pick(hit)[1] if hit else None, power_full_at_the_same_ir_null=pick(same)[0] if same['reached'] else None, power_full_with_elond_at_the_same_ir_null=pick(same)[1] if same['reached'] else None, mde80=m, mde80_points={k: v * long_run_sd_points for k, v in m.items() if v is not None} if long_run_sd_points else None,
                      false_kill=z['kill_730'], false_harm_bound=z['money'][key]['harm_bound_730'] if bound else None, false_harm_stop=z['money'][key]['any_stop'] if bound else z['kill_730'])
    p, pe, p0, pe0 = ([x[k] for x in per.values() if x[k] is not None] for k in ('power_full', 'power_full_with_elond', 'power_full_at_the_same_ir_null', 'power_full_with_elond_at_the_same_ir_null')); low = lambda v: min(v) if v else None; mid = lambda v: float(np.median(v)) if v else None
    return dict(record=record, alpha=q, planned_ir=ir, planned_points=ir * long_run_sd_points if long_run_sd_points else None, threshold=THRESHOLD[q], label=label(ir, q) if slot else 'forward-descriptive', slot=slot, return_harm_bound=said, elond_weight=GAMMA.get(record), worlds=worlds, types_where_reachable=len(p), power_full_lowest=low(p), power_full_with_elond_lowest=low(pe), power_full_median=mid(p), power_full_with_elond_median=mid(pe), power_full_median_at_the_same_ir_null=mid(p0), power_full_with_elond_median_at_the_same_ir_null=mid(pe0), types=per)

# ------------------------------------------------------------------ a per-order record (TWF)
@njit(cache=False)
def _order_t(x, cnt, b=.1):
    """the fixed-b t (Bartlett, b 0.1) of the mean of the first cnt[k] orders, and the Wang-Ramdas log e-value (c = 100 orders), at each look"""
    K = len(cnt); t = np.zeros(K); e = np.full(K, -np.inf); it = np.zeros(K)
    for k in range(K):
        n = cnt[k]
        if n < 2: continue
        m = 0.; v2 = 0.
        for i in range(n): m += x[i]; v2 += x[i] * x[i]
        s = m; m /= n; M = max(b * n, 1.); v = 0.; g0 = 0.
        for i in range(n): g0 += (x[i] - m) ** 2
        v = g0
        for l in range(1, int(math.ceil(M))):
            g = 0.
            for i in range(l, n): g += (x[i] - m) * (x[i - l] - m)
            v += 2 * (1 - l / M) * g
        v /= n; it[k] = m / math.sqrt(g0 / (n - 1) / n) if g0 > 0 else 0.
        if v > 1e-18: t[k] = m / math.sqrt(v / n)
        if s > 0 and v2 > 0: e[k] = .5 * math.log(100. / (n + 100.)) - n / 2. * math.log(1 - s * s / ((n + 100.) * v2))
    return t, e, it

def order_world(seed, law, w, rate):
    """(the days of the orders inside the box, their standardized losses, the first day of a top-decile volatility) of one world: three streams of its own,
    so a world has the same draws at every effect, dispersion and rate, and no order is left out: more than 2,000 orders in the box raise an error"""
    lw = ('normal', 't4').index(law); g = [W.rng_of(seed, W.W_PAR, W.ORDERS, lw + 2 * i, w) for i in range(3)]; day = np.cumsum(g[0].exponential(1., int(2 * S.LOOKS[-1] * rate + 60))) / rate
    if day[-1] <= S.LOOKS[-1]: raise RuntimeError('the drawn orders end inside the box')
    day = day[day <= S.LOOKS[-1]]; n = len(day)
    if n > MAX_ORDERS: raise ValueError(f'{n:,} orders in the box at {rate:g} a day: a plan above {MAX_ORDERS:,} orders is refused, not cut')
    return day, g[1].standard_normal(n) if law == 'normal' else g[1].standard_t(4, n) / math.sqrt(2.), W.vol_day(W.ln_var(g[2]))

def order_kill(x, day):
    """the kill of a per-order record: the first day from day 28 on, up to the last look, on which the harm e-process over the orders so far is at 20 or more"""
    if not len(x): return S.NO_DAY
    c = np.searchsorted(day, np.arange(1, S.LOOKS[-1] + 1), side='right'); e = np.where(c > 0, S.wr_daily(-x[None])[0][np.maximum(c, 1) - 1], -np.inf); e[:S.MIN_N - 1] = -np.inf; hit = e >= math.log(S.KILL_E); return int(hit.argmax()) + 1 if hit.any() else S.NO_DAY

def plan_orders(effect, dispersion, rate, bound, alpha=.0125, worlds=2000, law='normal', seed=W.A_PLAN, gamma=GAMMA['TWF'], first_world=0):
    """the plan of a per-order record: orders at `rate` a day (Poisson) over the 728 days to the last look, a mean gain of `effect` x the mean loss and an SD of
    `dispersion` x the mean loss per order. The full rule: the fixed-b t over the orders against L2.N's final boundary at the record's alpha, at each grid
    look that is not before day 196 nor before the first top-decile volatility day; futility from look 13 at the share of the box; the harm kill. A look
    with fewer than 20 orders has no test: it neither promotes nor stops for futility, and the harm kill keeps running. No return harm bound (a loss
    differential). The label's rule (2.10): the power of that full rule >= 0.8. Beside it: the test without floor, futility and kill (`power_bare`), and
    the rule without the volatility day and the kill. More than 2,000 orders in a world raise an error"""
    bound = np.asarray(bound, float); bz = S.ld_bounds(S.INFO[S.FLOOR_LOOK - 1:], alpha); lb = math.log(elond_bar(gamma, 0)); fl = np.arange(S.K) >= S.FLOOR_LOOK - 1; first = lambda m: int(np.argmax(m)) if m.any() else S.NONE
    look = np.empty((worlds, 5), int); kill = np.empty(worlds, int); num = np.empty(worlds, int); iid = 0                    # looks: bare, look 7 on, the floor, the floor and e-LOND, futility (t = inf where there is no test: never futile)
    for w in range(worlds):
        day, eps, vd = order_world(seed, law, first_world + w, rate); x = effect + dispersion * eps; cnt = np.searchsorted(day, S.LOOKS, side='right').astype(np.int64); t, e, it = _order_t(x, cnt); ok = cnt >= MIN_ORDERS; t = np.where(ok, t, 0.)
        hit = t >= bound; late = hit & fl & (S.LOOKS >= vd); look[w] = first(hit), first(hit & fl), first(late), first(late & (e >= lb)), int(S.futility(np.where(ok, t, np.inf)[None], bound)[0]); kill[w] = order_kill(x, day); num[w] = cnt[-1]
        p = sst.t.sf(it[S.FLOOR_LOOK - 1:], np.maximum(cnt[S.FLOOR_LOOK - 1:] - 1, 1)); iid += bool(((sst.norm.isf(p) >= bz) & ok[S.FLOOR_LOOK - 1:]).any())
    none = np.full(worlds, S.NONE); f, g = (S.classify(look[:, k], look[:, 4], none, kill) for k in (2, 3)); old = S.classify(look[:, 1], look[:, 4], none, np.full(worlds, S.NO_DAY)); full = float(f['promote'].mean())
    return dict(effect=effect, dispersion=dispersion, orders_a_day=rate, law=law, alpha=alpha, worlds=worlds, orders_mean=float(num.mean()), power_bare=float((look[:, 0] < S.K).mean()), power_full=full, power_full_with_elond=float(g['promote'].mean()), power_without_volatility_day_and_kill=float(old['promote'].mean()), stopped_by_the_kill=float(f['kill'].mean()), kill_730=float((kill < S.NO_DAY).mean()), futile=float(f['futile'].mean()), power_iid_t_from_look_7=iid / worlds, se=S.se(full, worlds), label='promotable' if full >= ORDER_POWER else 'forward-descriptive')

# ------------------------------------------------------------------ the five slots together
RECORDS = ('HV1-M', 'TWF', 'TFR', 'CMQ', 'TFB'); POOL_IR = (0., 3.); CELLS = [(f, r) for f in ('synthetic', 'signed') for r in W.RHOS]
SCENARIOS = {'no effect': (0, 0, 0, 0, 0), 'the money record at IR 3': (1, 0, 0, 0, 0), 'one source at IR 3': (0, 1, 0, 0, 0), 'two sources': (0, 1, 1, 0, 0), 'the money record and two sources': (1, 1, 1, 0, 0), 'three sources': (0, 1, 1, 1, 0), 'all but one': (1, 1, 1, 1, 0), 'every record': (1, 1, 1, 1, 1)}
MADE = {'every slot': (1, 1, 1, 1, 1), 'HV1-M, TWF, TFR': (1, 1, 1, 0, 0), 'TWF, TFR': (0, 1, 1, 0, 0)}

def pool_unit(cell, a, b, seed=W.A_PLAN):
    """worlds a .. b-1 of one dependence cell: five daily records at one pairwise correlation (lib.synthetic on D5's base, or its sign-flip counterpart),
    each at IR 0 and at IR 3 of its own SD: the t and the log e-value at the 26 looks and the volatility day"""
    kind, rho = CELLS[cell]; n = b - a; sd, m = W.moments(f'SYN-{rho}'); c = 3. * sd / math.sqrt(365.) / m; T = np.empty((n, 5, 2, S.K), np.float32); E = np.empty_like(T); vd = np.empty(n, int)
    for i, w in enumerate(range(a, b)):
        g = W.rng_of(seed, W.W_ZI if kind == 'synthetic' else W.W_SF, W.POOL, cell, w); vd[i] = W.vol_day(W.ln_var(g)); X = S.dust(W.synthetic(1 + g.integers(1 << 62), 5, rho) if kind == 'synthetic' else W.signed_family(g, 5, rho))
        for l in range(2): Y = X + l * c * np.abs(X); T[i, :, l] = S.look_t(Y); E[i, :, l] = S.wr_daily(Y)[:, S.LOOKS - 1]
    return dict(worlds=np.arange(a, b), T=T, E=E, volday=vd)

def programme(u, scenario, made, bounds, elond=True, recycle=True):
    """the records' promotions look by look: boundaries at each record's current level, recycled inside its pool from the look of the promotion on, with
    e-LOND's bar at R = the promotions of both pools at EARLIER looks. Returns (worlds x 5 promoted, the look). No futility and no harm stop: both only
    remove promotions"""
    n = len(u['volday']); ir = np.array(scenario); on = np.array(made, bool); T = np.stack([u['T'][:, r, ir[r]] for r in range(5)], 1); E = np.stack([u['E'][:, r, ir[r]] for r in range(5)], 1); done = np.zeros((n, 5), bool); at = np.full((n, 5), S.NONE); pool = np.array([0 if SLOTS[r]['pool'] == 'money' else 1 for r in RECORDS])
    key = {round(k, 9): np.asarray(v, float) for k, v in bounds.items()}; m = [int(on[pool == p].sum()) for p in (0, 1)]; gam = np.array([GAMMA[r] for r in RECORDS])
    for k in range(S.FLOOR_LOOK - 1, S.K):
        R = done.sum(1)                                                           # e-LOND: what was promoted before this look; it stays fixed while the look is repeated
        while True:                                                               # recycling: a promotion at this look raises the level of its pool's other records at this look
            r = [done[:, pool == p].sum(1) for p in (0, 1)]; new = np.zeros_like(done)
            for j in range(5):
                if not on[j]: continue
                p = pool[j]; a0 = SLOTS[RECORDS[j]]['alpha']; bd = np.array([key[round(recycled(a0, m[p], q if recycle else 0), 9)][k] if q < m[p] else np.inf for q in range(m[p] + 1)])[r[p]]; new[:, j] = ~done[:, j] & (T[:, j, k] >= bd) & (S.LOOKS[k] >= u['volday']) & ((E[:, j, k] >= -np.log(WEALTH * gam[j] * (R + 1))) if elond else True)
            if not new.any(): break
            done |= new; at[new] = k
    return done, at

def e_bh(E, on, level=.05):
    """e-BH (Wang-Ramdas) at one look on the log e-values of the made records: the m-hat largest e-values with e >= m / (level x rank)"""
    n = len(E); J = np.flatnonzero(on); m = len(J); e = E[:, J]; o = np.argsort(-e, 1); s = np.take_along_axis(e, o, 1); ok = s >= np.log(m / (level * np.arange(1, m + 1)))[None, :]; k = np.where(ok.any(1), m - np.argmax(ok[:, ::-1], 1), 0); out = np.zeros((n, E.shape[1]), bool)
    for i in range(n): out[i, J[o[i, :k[i]]]] = True
    return out

def pool_table(u, bounds):
    """per scenario and set of made records: the chance of a false promotion in each pool (level 0.05), the program's FDR with and without e-LOND, the
    promotions of the records with an effect, and how often e-BH at the last look names the same records. e-LOND counts promotions of earlier looks"""
    out = []
    for mk, made in MADE.items():
        on = np.array(made, bool)
        for sk, sc in SCENARIOS.items():
            eff = np.array(sc, bool) & on
            if mk != 'every slot' and (np.array(sc, bool) & ~on).any(): continue
            row = dict(made=mk, scenario=sk, worlds=len(u['volday']))
            for lab, el, rc in (('with_elond', True, True), ('without_elond', False, True), ('without_elond_or_recycling', False, False)):
                d, _ = programme(u, sc, made, bounds, el, rc); null = d & ~eff; tot = d.sum(1); row[lab] = dict(false_in_money_pool=float(null[:, 0].mean()), false_in_sources_pool=float(null[:, 1:].any(1).mean()), any_false=float(null.any(1).mean()), fdr=float((null.sum(1) / np.maximum(tot, 1)).mean()), promoted_with_an_effect=float(d[:, eff].mean()) if eff.any() else None)
                if lab == 'with_elond': E = np.stack([u['E'][:, r, sc[r]] for r in range(5)], 1)[:, :, -1]; row['e_bh_last_look_same'] = float((e_bh(E.astype(float), on) == d).all(1).mean())
            out.append(row)
    return out

if __name__ == '__main__': print(__doc__)
