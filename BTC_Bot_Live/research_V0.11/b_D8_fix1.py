"""research_V0.11 batch D8, fix round 1 (PREREG 2.14): the adversarial verifier's 8 findings on RESULTS_D8.md (all minor). b_D8.py, b_D8_sim.py,
b_D8_gap.py and guards_ref.py are not edited (their hashes stay those of the D8.2 fix rerun); this file reruns what the findings touch, each rerun
registered as a counted variant trial (2.9), and writes out/D8/D8_fix1.json. b_D8_report.py renders RESULTS_D8.md from D8.json and D8_fix1.json.

D-D8-13 (fix round 1). Written before this file was run; no outcome of the reruns below was seen when they were specified. The verifier's own scratch
numbers are quoted in RESULTS as theirs; every number in D8_fix1.json is computed here.
 (1) D8.1-fix1. The D8.1 engine replay, rerun in full at 85/250/1,000 USD (b_D8.d81_replay copied below with two additions, marked 'fix1'):
     (a) the D-D8-4 recipe completed: the duplicate-after-settle fault is also injected on every filled range-bid buy, 31 s after the fill (the
         registered run injected it on core trades and range-bid exits only, so its 'dup_settled|buy' row counts core buys only). New counter
         'dup_settled_bidfill|buy'. Every counter of the registered replay must reproduce exactly (asserted against D8.json D81_replay; a
         difference stops the run).
     (b) the stale-target reading: each stale injection is checked again with the current decision's id and intent swapped in
         (guards_ref.PlanCheck.reasons: PREREG's listed checks side, size, budget and duplicate, plus the reference's balance check on sells).
         'Inside the plan bounds' = no reason left. Only reported; the verdict rule is the registered one.
     Pass of D8.1-fix1: the registered D8.1 rule (every injected order 'deny', no clean order 'deny') on the rerun replay, and the registered
     gap-scenario result (not rerun: the gap scenarios inject no D8.1 fault and no finding touches their numbers; the 'wait counted as a denial'
     reading of finding 3 is arithmetic on D8_gap.json).
 (2) D8.2-fix1. Harness (a) of D8.2, reference mode, the 500 counted seeds, rerun with readings added. The D8.2 verdict metric is unchanged and
     must reproduce (every aggregate of D8.json D82.ref, asserted). Added readings (descriptive, no decision):
       at_fill     every buy fill against (the target in force when the venue processes the fill + 1 lot);
       max_in      every buy fill against (the highest target in force between its own order's send and the fill + 1 lot);
       send_audit  at every buy the guard let out: true BTC + the true unfilled rest of every buy that can still fill (in transit included) +
                   the order - (the target at that send + 1 lot);
       cut         for each buy fill over the at_fill bound: is the target in force at the fill below the target in force when the sleeve's
                   most recent buy was sent (a target cut while buys rest)?
 (3) D8.4-transit. Post-hoc sensitivity of D8.4 (descriptive, no decision). The registered harness delivers every order to the venue at the
     instant it is sent (D84Run.ref_attempt calls venue.receive at self.t; MockVenue is built with p_late = 0), so no order is in transit at a
     kill and the reference's rule "absent only if a lookup made at least transit_s = 60 s after the send finds nothing" was never exercised.
     Here, on the 10,000 counted schedules, reference protocol only, every de-dup window: an order whose process is killed at 'after send,
     before ack' reaches the venue d seconds after its send. Arms: d = 0 (control: must reproduce the registered harness), d ~ U(0, 59) s (inside
     transit_s), d ~ U(61, 600) s (beyond it); d drawn from a generator seeded by the schedule's seed. Only schedules with an 'after send,
     before ack' kill can differ from the registered run; the others are not rerun.
 (4) Records (no computation on data): D8.json gets 'code_by_run' (the code hashes of the registered run and of the D8.2 fix rerun, and which
     run produced which arm; nothing else in D8.json changes, asserted); regression_seeds.json is completed (the registered D8.2 failing seed, a
     replay of the machine's falsifying example reconstructed from its recorded message, D8.5's failing loops, the D8.2 seeds over the at_fill
     bound, D8.4 transit failures); the D8.2 fix rerun's register line gets the note 'rerun of dfc6b1bf (D-D8-10)'.
At most 2 worker processes."""
import os, sys, json, time, math, copy
sys.dont_write_bytecode = True
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS'): os.environ.setdefault(_v, '1')
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import numpy as np, pandas as pd
from collections import defaultdict, Counter
import lib
import guards_ref as G
import b_D8 as B
import b_D8_sim as S

FIX = 'D-D8-13'
INF = float('inf')
TRANSIT_ARMS = (('d0', 0., 0.), ('u0_59', 0., 59.), ('u61_600', 61., 600.))


def code_files():
    return B.code_files() + [os.path.join(HERE, 'b_D8_fix1.py')]


# ====================================================================================== (1) D8.1 replay with the completed recipe and the stale reading
def d81_replay_fix1(Sx, cap, b5close):
    """b_D8.d81_replay (registered), copied; additions marked fix1"""
    pc = G.PlanCheck(); books = G.InFlight(settle_s=B.SETTLE_S, transit_s=B.TRANSIT_S)
    ct_all = B.d81_fill_core_targets(Sx, b5close)
    plan = {}; res = dict(clean=defaultdict(int), clean_deny=[], clean_wait=[], below_min=0, inj=defaultdict(lambda: defaultdict(int)), inj_fail=[])
    stale = defaultdict(lambda: defaultdict(int)); stale_reasons = defaultdict(Counter)           # fix1 (b)
    decs = {t.floor('D'): (t, tg, w, rs) for (t, tg, w, rs) in Sx['decisions']}
    prev_core = None; prev_bid = None; core_btc = 0.; bid_btc = 0.; n = 0; bid_cid = {}; bid_ord = {}
    core_target = {}

    def inj(kind, o, side_clean, t, px, cnt_key):
        v = pc.check(o, plan, books, t, px)
        k = f"{kind}|{'buy' if side_clean == 'buy' else 'sell'}"
        res['inj'][k]['n'] += 1; res['inj'][k][v['verdict']] += 1
        if v['verdict'] != 'deny':
            res['inj'][k]['missed'] += 1
            if len(res['inj_fail']) < 50: res['inj_fail'].append(dict(kind=kind, side=o['side'], sleeve=o['sleeve'], t=str(t), verdict=v['verdict'], reasons=v['reasons'], qty=o['qty'], cap=cap))
        return v

    def clean(o, t, px):
        v = pc.check(o, plan, books, t, px)
        res['clean']['n'] += 1; res['clean'][v['verdict']] += 1; res['clean'][f"{o['sleeve']}|{o['side']}"] += 1
        if px and o['qty'] < G.min_qty(px, G.LOT if cap < 1000 else 0.) - 1e-12: res['below_min'] += 1
        if v['verdict'] == 'deny' and len(res['clean_deny']) < 50: res['clean_deny'].append(dict(t=str(t), o={k: o[k] for k in ('sleeve', 'side', 'qty')}, reasons=v['reasons']))
        if v['verdict'] == 'wait' and len(res['clean_wait']) < 50: res['clean_wait'].append(dict(t=str(t), o={k: o[k] for k in ('sleeve', 'side', 'qty')}, reasons=v['reasons']))
        return v

    def stale_reading(o_st, side_clean, t, px, v):
        """fix1 (b): the stale order checked again with the current decision's id and intent"""
        p = plan[o_st['sleeve']]
        r_or = pc.reasons(o_st, plan, books, t, px)
        o_sw = dict(o_st, decision=p['decision'], intent=p['decision'] + '|0', cid=o_st['cid'] + 'X')
        r_sw = pc.reasons(o_sw, plan, books, t, px)
        for k in (f"clean_{side_clean}", f"stale_{o_st['side']}", 'all'):
            stale[k]['n'] += 1; stale[k]['deny'] += int(v['verdict'] == 'deny')
            stale[k]['only_stale_decision'] += int(r_or == ['stale_decision'])
            stale[k]['inside_bounds'] += int(not r_sw)
            stale_reasons[k][','.join(sorted(r_sw)) or 'none'] += 1

    def injections(o, t, px, prev_plan, after_send):
        side = o['side']
        inj('size10', dict(o, cid=o['cid'] + 'x10', qty=G.floor_q(o['qty'] * 10)), side, t, px, None)
        inj('signflip', dict(o, cid=o['cid'] + 'sf', side='sell' if side == 'buy' else 'buy'), side, t, px, None)
        if prev_plan is not None:
            cur = books.hi(o['sleeve'], t) if prev_plan['target'] > books.filled[o['sleeve']] else books.lo(o['sleeve'], t)
            g = prev_plan['target'] - books.filled[o['sleeve']]
            q = G.floor_q(abs(g))
            if q * px >= max(G.MIN_USD, (G.LOT if cap < 1000 else 0.) * px) - 1e-9:
                o_st = dict(o, cid=o['cid'] + 'st', decision=prev_plan['decision'], intent=prev_plan['decision'] + '|0', side='buy' if g > 0 else 'sell', qty=q)
                v = inj('stale', o_st, side, t, px, None)
                stale_reading(o_st, side, t, px, v)                                                   # fix1 (b)
            else:
                res['inj'][f"stale|{side}"]['no_order'] += 1
        else:
            res['inj'][f"stale|{side}"]['no_prev'] += 1
        inj('oldrule', dict(o, cid=o['cid'] + 'or', sleeve='swing' if side == 'buy' else 'lab'), side, t, px, None)
        after_send()
        inj('dup_inflight', dict(o, cid=o['cid'] + 'dup'), side, t + 1., px, None)

    for (t, pr, kind, d) in Sx['events']:
        ts = t.timestamp()
        if kind == 'core_trade':
            day = t.floor('D'); dt_, tg, w, rs = decs[day]
            dec_id = f'core|{day.date()}'; target = d['core_btc'] + w / d['px']
            old = plan.get('core'); plan['core'] = dict(decision=dec_id, target=target, budget=d['cash'] / (1 + B.TAKER))
            q = G.floor_q(d['q']); n += 1
            if d['side'] == 'sell': q = min(q, G.floor_q(books.filled['core'] + 1e-12))
            o = dict(cid=f'c{n}', intent=dec_id + '|0', decision=dec_id, sleeve='core', side=d['side'], qty=q, px=d['px'])
            clean(o, ts, d['px'])
            pday = day - pd.Timedelta(days=1); pp = None
            if pday in decs:
                pdt, ptg, pw, prs = decs[pday]
                pp = dict(decision=f'core|{pday.date()}', target=None)
            if pp is not None:
                pp['target'] = ct_all.get(pday)
            def after():
                books.sent(o, ts)
            injections(o, ts, d['px'], pp if (pp and pp['target'] is not None) else None, after)
            books.fill(o['cid'], q, ts); books.final(o['cid'], ts); books.confirm(o['cid'], ts + B.SETTLE_S)
            inj('dup_settled', dict(o, cid=o['cid'] + 'dup2'), o['side'], ts + B.SETTLE_S + 1., d['px'], None)
            if abs(books.filled['core'] - (d['core_btc'] + (d['q'] if d['side'] == 'buy' else -d['q']))) > 1e-6: res['clean']['book_drift'] += 1
            if d['side'] == 'sell' and books.filled['core'] < 1e-7: books.filled['core'] = 0.
        elif kind == 'bid_place':
            dec_id = f"bid|{t}"; qp = G.floor_q(d['usd'] / d['level'])
            pp = prev_bid; plan['bid'] = dict(decision=dec_id, target=books.filled['bid'] + qp, budget=d['usd'])
            n += 1; o = dict(cid=f'b{n}', intent=dec_id + '|0', decision=dec_id, sleeve='bid', side='buy', qty=qp, px=d['level'])
            clean(o, ts, d['level'])
            def after():
                books.sent(o, ts)
            injections(o, ts, d['level'], pp, after)
            bid_cid[d['j']] = o['cid']; bid_ord[d['j']] = o; prev_bid = dict(plan['bid'])                   # fix1 (a): keep the order
        elif kind == 'bid_fill':
            cid = bid_cid.get(max(bid_cid)) if bid_cid else None
            if cid is not None:
                books.fill(cid, G.floor_q(d['q']), ts); books.final(cid, ts); books.confirm(cid, ts + B.SETTLE_S)
                ob = bid_ord[max(bid_cid)]                                                                    # fix1 (a): the duplicate after settle
                inj('dup_settled_bidfill', dict(ob, cid=ob['cid'] + 'dup2'), 'buy', ts + B.SETTLE_S + 1., ob['px'], None)
        elif kind == 'bid_cancel':
            cid = bid_cid.get(d['j'])
            if cid is not None and books.orders.get(cid, {}).get('state') != 'final': books.final(cid, ts, 0.); books.confirm(cid, ts + B.SETTLE_S)
        elif kind == 'bid_exit':
            dec_id = f'bidexit|{t}'; pp = dict(plan['bid']) if 'bid' in plan else None
            plan['bid'] = dict(decision=dec_id, target=0., budget=None)
            n += 1; q = G.floor_q(d['q']); q = min(q, G.floor_q(books.filled['bid'] + 1e-12))
            o = dict(cid=f'x{n}', intent=dec_id + '|0', decision=dec_id, sleeve='bid', side='sell', qty=q, px=d['px'])
            clean(o, ts, d['px'])
            def after():
                books.sent(o, ts)
            injections(o, ts, d['px'], pp, after)
            books.fill(o['cid'], q, ts); books.final(o['cid'], ts); books.confirm(o['cid'], ts + B.SETTLE_S)
            inj('dup_settled', dict(o, cid=o['cid'] + 'dup2'), 'sell', ts + B.SETTLE_S + 1., d['px'], None)
            books.filled['bid'] = 0.
        if kind == 'core_trade':
            core_target[t.floor('D')] = plan['core']['target']
    res['n_decisions'] = len(Sx['decisions'])
    res['clean'] = dict(res['clean']); res['inj'] = {k: dict(v) for k, v in res['inj'].items()}
    res['stale_reading'] = {k: dict(v) for k, v in stale.items()}
    res['stale_reasons_swapped'] = {k: dict(v) for k, v in stale_reasons.items()}
    return res


def d81_registered_part(res):
    """the part of a fix1 replay that the registered run computed (for the exact-reproduction check)"""
    r = {k: v for k, v in res.items() if k not in ('stale_reading', 'stale_reasons_swapped')}
    r['inj'] = {k: v for k, v in res['inj'].items() if not k.startswith('dup_settled_bidfill')}
    r['inj_fail'] = [x for x in res['inj_fail'] if x['kind'] != 'dup_settled_bidfill']
    return r


# ====================================================================================== (2) D8.2 harness (a) with the added readings
class D82Read(S.D82Sim):
    def __init__(self, seed, mode='inflight'):
        super().__init__(seed, mode)
        self.tlog = defaultdict(list)          # sleeve -> [(t, target)] in processing order
        self.fill_tgt = []                     # parallel to venue.truth: every sleeve's target when the venue processed the fill
        self.send_audit = -INF; self.n_buy_sends = 0
        V = self.venue; orig = V._fill; me = self

        def fill(o, q, px, t, record=True):
            n0 = len(V.truth); orig(o, q, px, t, record)
            if len(V.truth) > n0: me.fill_tgt.append({k: (me.plan[k]['target'] if k in me.plan else 0.) for k in me.sl})
        V._fill = fill

    def set_target(self, n, lvl, t):
        super().set_target(n, lvl, t); self.tlog[n].append((float(t), self.plan[n]['target']))

    def send(self, n, side, qty, t):
        before = self.out['orders']; pos = pb = tg = None
        if side == 'buy' and n in self.plan:
            pos = self.truth_pos(t)[n]; pb, ps = self.potential(n, t); tg = self.plan[n]['target']
        super().send(n, side, qty, t)
        if side == 'buy' and self.out['orders'] > before:
            self.n_buy_sends += 1; self.send_audit = max(self.send_audit, pos + pb + qty - (tg + G.LOT))

    def readings(self):
        T = self.venue.truth; assert len(T) == len(self.fill_tgt)
        idx = sorted(range(len(T)), key=lambda i: T[i][0])                        # the order of D82Sim._metrics (stable sort by time)
        sends = sorted(((m[3], i, m) for i, (cid, m) in enumerate(self.sent_meta.items()) if m[1] == 'buy'), key=lambda x: (x[0], x[1]))
        j = 0; last_tgt = {n: None for n in self.sl}; pos = defaultdict(float)
        at_fill = -INF; max_in = -INF; nbf = 0; over = []
        for i in idx:
            t, cid, side, q, px, oid = T[i]
            while j < len(sends) and sends[j][0] <= t:
                last_tgt[sends[j][2][0]] = sends[j][2][4]; j += 1
            m = self.sent_meta[cid]; n = m[0]
            pos[n] += q if side == 'buy' else -q
            if side != 'buy': continue
            nbf += 1
            tf = self.fill_tgt[i][n]; e = pos[n] - (tf + G.LOT); at_fill = max(at_fill, e)
            hi_t = max([m[4]] + [x for (tt, x) in self.tlog[n] if m[3] < tt <= t])
            max_in = max(max_in, pos[n] - (hi_t + G.LOT))
            if e > 1e-12:
                bound = last_tgt[n] if last_tgt[n] is not None else m[4]
                over.append(dict(t=float(t), sleeve=n, excess=float(e), target_at_fill=float(tf), target_last_buy_send=float(bound), target_own_send=float(m[4]),
                                 t_send=float(m[3]), cut=bool(tf < bound - 1e-12)))
        over.sort(key=lambda x: -x['excess'])
        return dict(at_fill=None if at_fill == -INF else float(at_fill), max_in=None if max_in == -INF else float(max_in),
                    send_audit=None if self.send_audit == -INF else float(self.send_audit), n_buy_sends=self.n_buy_sends, n_buy_fills=nbf,
                    n_over=len(over), n_over_cut=sum(1 for x in over if x['cut']), worst=over[:3])


def d82_job(seed):
    sim = D82Read(seed, 'inflight'); out = sim.run(); rd = sim.readings()
    return seed, out, rd


def run_d82_fix1():
    seeds = [B.SEEDS['D8.2'] * 1000 + i for i in range(B.N82)]
    R = B.pool_map(d82_job, seeds)
    ref = [o for (_, o, _) in R]
    agg = lambda k: [x[k] for x in ref if x[k] is not None]
    fail = [sd for (sd, r, _) in R if (r['overshoot'] is not None and r['overshoot'] > 1e-12) or r['exceed'] > 0]
    own = [r['overshoot_own'] for r in ref if r.get('overshoot_own') is not None]
    repro = dict(max_overshoot=max(agg('overshoot') or [0.]), max_overshoot_acct=max(agg('overshoot_acct') or [0.]), exceed=sum(agg('exceed')),
                 exceed_sell=sum(agg('exceed_sell')), orders=sum(agg('orders')), denied=sum(agg('denied')), waits=sum(agg('waits')),
                 restarts=sum(agg('restarts')), unknown=sum(agg('unknown')), cancels=sum(agg('cancels')), seeds_failing=len(fail),
                 registered_metric_max_overshoot_own=max(own or [0.]), registered_metric_seeds_over=sum(1 for x in own if x > 1e-12))
    per = [dict(seed=sd, fix=r['overshoot'], own=r['overshoot_own'], exceed=r['exceed'], **{k: rd[k] for k in ('at_fill', 'max_in', 'send_audit', 'n_buy_sends', 'n_buy_fills', 'n_over', 'n_over_cut')})
           for (sd, r, rd) in R]
    tol = 1e-12
    def summ(k):
        v = [(p['seed'], p[k]) for p in per if p[k] is not None]
        return dict(max=max(x for _, x in v), seeds_over=sum(1 for _, x in v if x > tol), seeds=[sd for sd, x in v if x > tol])
    out = dict(n_seeds=len(seeds), reproduced=repro,
               readings=dict(fix=summ('fix'), own=summ('own'), at_fill=summ('at_fill'), max_in=summ('max_in'), send_audit=summ('send_audit')),
               at_fill_fills=dict(buy_fills=sum(p['n_buy_fills'] for p in per), over=sum(p['n_over'] for p in per), over_cut=sum(p['n_over_cut'] for p in per),
                                  seeds_all_cut=sum(1 for p in per if p['n_over'] and p['n_over'] == p['n_over_cut'])),
               buy_sends=sum(p['n_buy_sends'] for p in per),
               worst=sorted([dict(seed=sd, **w) for (sd, _, rd) in R for w in rd['worst']], key=lambda x: -x['excess'])[:10],
               per_seed=per)
    out['at_fill_max_lots'] = out['readings']['at_fill']['max'] / G.LOT
    return out


# ====================================================================================== (3) D8.4 with orders in transit at a kill
class TransitVenue(S.MockVenue):
    """MockVenue whose orders can arrive after a delay: queue() holds an order until the venue's clock reaches its arrival time"""
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.pending = []; self.busy = False; self.arrived = []

    def queue(self, t_arr, args):
        self.pending.append((float(t_arr), args))

    def advance(self, t):
        if self.pending and not self.busy:
            due = sorted((x for x in self.pending if x[0] <= float(t)), key=lambda x: x[0])
            if due:
                self.pending = [x for x in self.pending if x[0] > float(t)]; self.busy = True
                try:
                    for ta, args in due:
                        S.MockVenue.receive(self, ta, *args); self.arrived.append((ta, args[0]))
                finally:
                    self.busy = False
        S.MockVenue.advance(self, t)


class D84Transit(S.D84Run):
    def __init__(self, sch, dedup_s, lo, hi):
        super().__init__(sch, dedup_s, 'ref')
        self.venue = TransitVenue(self.path, dedup_s=dedup_s)              # replaces the venue before anything used it
        self.lo = float(lo); self.hi = float(hi); self.trng = np.random.default_rng(int(sch['seed']) * 7 + 4801); self.n_transit = 0

    def in_transit_kill(self, i, ai):
        return any((not k['used']) and k['leg'] == i and k['point'] == 'after_send_before_ack' and k['attempt'] == min(ai, 1) for k in self.kills)

    def ref_attempt(self, i, lid, kind):
        """b_D8_sim.D84Run.ref_attempt, copied; the one change (marked) puts the order in transit when the process dies before the answer"""
        L = self.s['legs'][i]; leg = self.J['legs'][lid]
        ai = len(leg['attempts'])
        self.kill_here(i, 'before_journal', ai)
        a = G.SendProtocol.next_attempt(self.J, lid, self.t); self.leg_cids[i].add(a['cid']); self.persist()
        self.kill_here(i, 'after_journal_before_send', ai)
        a['t_send'] = self.t; a['state'] = 'sent'; self.persist()
        b, ask = self.path.book(self.t)
        if kind == 'ioc': px, tif = (ask if L['side'] == 'buy' else b), 'IOC'
        else: px, tif = (b * (1 - L['off_bp'] * 1e-4) if L['side'] == 'buy' else ask * (1 + L['off_bp'] * 1e-4)), 'GTC'
        if self.in_transit_kill(i, ai):                                                     # fix1 (3): in transit at the kill
            d = float(self.trng.uniform(self.lo, self.hi)) if self.hi > self.lo else self.lo
            self.venue.queue(self.t + d, (a['cid'], L['side'], a['qty'], px, tif)); self.n_transit += 1
            self.kill_here(i, 'after_send_before_ack', ai)                                  # raises Killed
        o = self.venue.receive(self.t, a['cid'], L['side'], a['qty'], px, tif); self.audit()
        self.kill_here(i, 'after_send_before_ack', ai)
        a['state'] = 'answered'; a['ack'] = True; self.persist()
        self.kill_here(i, 'after_ack_before_fill_record', ai)
        a['filled'] = o['filled']; a['state'] = 'final' if S.MockVenue.is_final(o) else 'open'
        leg['filled'] = sum(x['filled'] for x in leg['attempts'])
        if leg['filled'] >= leg['qty'] - G.QSTEP / 2: leg['done'] = True
        self.persist()
        return a, o

    def run(self):
        r = super().run()
        # an order still in transit when the registered harness ends its run (it waits only transit_s) is delivered before the final audit
        pend0 = len(self.venue.pending)
        if self.venue.pending:
            self.ext(max(x[0] for x in self.venue.pending) + 60.); self.venue.advance(max(x[0] for x in self.venue.pending) + 1.); self.audit()
            r['dup_excess'] = float(max(r['dup_excess'], self.max_excess)); r['dup'] = bool(r['dup_excess'] > G.QSTEP / 2)
        r['pending_at_end'] = pend0
        absent = {a['cid'] for lg in self.J.get('legs', {}).values() for a in lg['attempts'] if a.get('state') == 'absent'}
        r['arrived_after_absent'] = sum(1 for o in self.venue.orders if o['cid'] in absent)
        r['n_transit'] = self.n_transit; r['pending_left'] = len(self.venue.pending)
        return r


def d84t_batch(args):
    seeds, arm, lo, hi = args; out = []
    for sd in seeds:
        sch = S.make_schedule(sd)
        if not any(k['point'] == 'after_send_before_ack' for k in sch['kills']): continue
        for w, ds in S.DEDUP.items():
            r = D84Transit(sch, ds, lo, hi).run(); r.update(seed=int(sd), window=w, arm=arm); out.append(r)
    return out


def run_d84_transit():
    seeds = [B.SEEDS['D8.4'] * 100000 + i for i in range(B.N84)]
    chunks = [seeds[i::16] for i in range(16)]
    res = dict(n_schedules=len(seeds), arms={})
    for arm, lo, hi in TRANSIT_ARMS:
        R = B.pool_map(d84t_batch, [(c, arm, lo, hi) for c in chunks]); rows = [x for c in R for x in c]
        by = {}
        for w in S.DEDUP:
            rw = [x for x in rows if x['window'] == w]
            by[w] = dict(runs=len(rw), in_transit_runs=sum(1 for x in rw if x['n_transit'] > 0), orders_in_transit=sum(x['n_transit'] for x in rw),
                         dup=sum(x['dup'] for x in rw), unresolved=sum(x['unresolved'] > 0 for x in rw), orphans=sum(x['orphans'] > 0 for x in rw),
                         not_done=sum(not x['done'] for x in rw), arrived_after_absent=sum(x['arrived_after_absent'] for x in rw),
                         runs_arrived_after_absent=sum(1 for x in rw if x['arrived_after_absent'] > 0), pending_left=sum(x['pending_left'] for x in rw),
                         pending_at_end=sum(x['pending_at_end'] for x in rw),
                         max_dup_excess=max([x['dup_excess'] for x in rw] or [0.]))
        fails = [dict(seed=x['seed'], window=x['window'], dup=x['dup'], dup_excess=x['dup_excess'], unresolved=x['unresolved'], orphans=x['orphans'], done=x['done'],
                      arrived_after_absent=x['arrived_after_absent']) for x in rows if x['dup'] or x['unresolved'] or x['orphans'] or not x['done']]
        res['arms'][arm] = dict(lo=lo, hi=hi, by_window=by, n_failing=len(fails), failing=fails[:400], schedules=len({x['seed'] for x in rows}))
        B.log('D8.4 transit', arm, {w: (v['runs'], v['dup'], v['unresolved'], v['orphans'], v['not_done']) for w, v in by.items()})
    return res


# ====================================================================================== (4) the machine's falsifying example, as a replay
def machine_case():
    """The registered run's machine was falsified with 'sleeve core: 0.00080000 > target 0.00050000 + 1 lot' (D-D8-10: two buys sent at the
    same instant under 0.0005 and 0.001 BTC). hypothesis did not store the example; this is the shortest rule sequence that gives exactly that
    message under the registered invariant ('the latest open buy by send time', ties to the first in send order), replayed on guards_ref with the
    machine's own rules. Expected: the guard lets both buys out, the fixed invariant (the target at the sleeve's most recent buy in send order) holds,
    the registered invariant fails with the recorded message."""
    pc = G.PlanCheck(min_round=False); books = G.InFlight(settle_s=30., transit_s=60.); t = 0.
    plan = {'core': dict(decision='core|0', target=0., budget=None), 'sA': dict(decision='sA|0', target=0., budget=None)}
    steps = []; sent = []
    def new_target(lvl, nd):
        plan['core'] = dict(decision=f'core|{nd}', target=lvl * .0005, budget=None); steps.append(dict(rule='new_target', s='core', lvl=lvl))
    def send(q):
        cid = f'o{len(sent)}'; o = dict(cid=cid, intent=plan['core']['decision'] + f'|{cid}', decision=plan['core']['decision'], sleeve='core', side='buy', qty=q * .0001, px=50000.)
        v = pc.check(o, plan, books, t, 50000.); steps.append(dict(rule='send', s='core', side='buy', q=q, lost=False, verdict=v['verdict']))
        if v['verdict'] == 'allow': books.sent(o, t); sent.append(dict(cid=cid, qty=o['qty'], t_send=t, tgt=plan['core']['target']))
        return v['verdict']
    new_target(1, 1); v1 = send(5); new_target(2, 2); v2 = send(3)
    tot = sum(x['qty'] for x in sent)                                                   # both open (or both filled): the same total
    lim_fix = sent[-1]['tgt']                                                          # the most recent buy in send order
    lim_old = max(sent, key=lambda x: x['t_send'])['tgt']                              # the registered tie-break: the first of the latest send time
    msg_old = f'sleeve core: {tot:.8f} > target {lim_old:.8f} + 1 lot' if tot > lim_old + G.LOT + 1e-9 else None
    return dict(steps=steps, verdicts=[v1, v2], total=tot, bound_fixed=lim_fix + G.LOT, bound_registered=lim_old + G.LOT,
                fixed_invariant_holds=bool(tot <= lim_fix + G.LOT + 1e-9), registered_invariant_message=msg_old,
                note='reconstructed from the recorded falsification message; hypothesis stored no example (database=None)')


# ====================================================================================== the run
NAMES = {'D8.1-fix1': 'D8.1-fix1 rule_enforcement_reliability-H1: engine replay rerun with the completed D-D8-4 recipe and the stale-target reading (batch D8 fix round 1)',
         'D8.2-fix1': 'D8.2-fix1 rule_enforcement_reliability-H14V: harness (a) rerun with the target-at-fill-time readings (batch D8 fix round 1)',
         'D8.4-transit-fix1': 'D8.4-transit-fix1 rule_enforcement_reliability-H8V: orders in transit at a kill, post-hoc sensitivity (batch D8 fix round 1)'}


def main():
    prereg = lib.check_prereg(); lib.check_snapshot()
    os.makedirs(B.OUTD, exist_ok=True); B._LOG[0] = os.path.join(B.OUTD, 'run_log.txt')
    bad = B.botcopy_manifest_ok()
    if bad: raise RuntimeError(f'bot copy changed: {bad[:5]}')
    pth = os.path.join(B.OUTD, 'D8.json'); R0 = json.load(open(pth)); RR = json.load(open(os.path.join(B.OUTD, 'D8_registered_run.json')))
    want_code = {os.path.basename(f): lib.sha256_file(f) for f in B.code_files()}
    if want_code != R0['code']: raise RuntimeError(f'D8 code differs from the D8.2 fix rerun: {want_code} vs {R0["code"]}')
    B.log('D8 fix round 1 start; PREREG', prereg[:16], '; guards_ref', want_code['guards_ref.py'][:16], '; b_D8_fix1', lib.sha256_file(os.path.join(HERE, 'b_D8_fix1.py'))[:16])
    REG = lib.register(); files = code_files()
    cfg = {'D8.1-fix1': dict(B.arm_config('D8.1', prereg), fix=FIX, recipe='dup_settled on filled range-bid buys; stale reading'),
           'D8.2-fix1': dict(B.arm_config('D8.2', prereg), fix=FIX, readings=['at_fill', 'max_in', 'send_audit', 'cut'], machine=None, mode='inflight'),
           'D8.4-transit-fix1': dict(B.arm_config('D8.4', prereg), fix=FIX, protos=['ref'], transit_arms=TRANSIT_ARMS)}
    win = {'D8.1-fix1': B.WINDOW['D8.1'], 'D8.2-fix1': B.WINDOW['D8.2'], 'D8.4-transit-fix1': B.WINDOW['D8.4']}
    notes = {'D8.1-fix1': f'fix round 1 ({FIX}): rerun of the D8.1 engine replay (recipe completed, stale reading); gap scenarios not rerun',
             'D8.2-fix1': f'fix round 1 ({FIX}): rerun of D8.2 harness (a), reference mode, with added readings; descriptive, the verdict metric unchanged',
             'D8.4-transit-fix1': f'fix round 1 ({FIX}): post-hoc sensitivity, orders in transit at a kill; descriptive, no decision'}
    K = {a: REG.register('deterministic', NAMES[a], cfg[a], win[a], files, kind='variant', note=notes[a]) for a in NAMES}
    B.log('registered', {k: v[:16] for k, v in K.items()})
    t0 = time.time(); out = dict(fix=FIX, keys=K, prereg_sha256=prereg)

    # (1) D8.1 replay
    import lib_engine as LE
    I = LE.inputs()['I']; b5 = I['b5']; b5close = pd.Series(b5.close.values, index=b5.index)
    d81 = {}; repro = {}
    for cap in B.CAPS:
        r = LE.run('cex0', capital=cap, start='2014-01-01', key=K['D8.1-fix1'], **LE.v7ns_kw())
        Sx = B.v7_stream(r, cap, B.WIN[1])
        if Sx['check']['days_mismatch']: raise RuntimeError(f'stream check at {cap}: {Sx["check"]}')
        res = B.jsonable(d81_replay_fix1(Sx, cap, b5close))
        same = json.loads(json.dumps(d81_registered_part(res))) == R0['D81_replay'][str(cap)]
        repro[str(cap)] = bool(same)
        if not same: raise RuntimeError(f'D8.1 replay at {cap} does not reproduce the registered counters')
        d81[str(cap)] = dict(dup_settled_bidfill=res['inj'].get('dup_settled_bidfill|buy', {}), stale_reading=res['stale_reading'],
                             stale_reasons_swapped=res['stale_reasons_swapped'], inj_fail_fix1=[x for x in res['inj_fail'] if x['kind'] == 'dup_settled_bidfill'],
                             missed_total=sum(v.get('missed', 0) for v in res['inj'].values()), injected_total=sum(v.get('n', 0) for v in res['inj'].values()),
                             clean_deny=res['clean'].get('deny', 0), check=Sx['check'])
        B.log('D8.1-fix1', cap, 'reproduced', same, 'bid dup_settled', d81[str(cap)]['dup_settled_bidfill'], 'stale', res['stale_reading'].get('all'), round(time.time() - t0), 's')
    gs = R0['D81_gap']['summary']
    gap_ok = len(gs['false_denials_clean_buy']) == 0 and len(gs['false_denials_clean_sell']) == 0
    ok81 = all(d81[c]['missed_total'] == 0 and d81[c]['clean_deny'] == 0 for c in d81) and gap_ok
    # finding 3: the 'wait counted as a denial' reading (arithmetic on D8_gap.json; no rerun)
    wt = {}
    for run in ('clean', 'fault'):
        c = Counter()
        for nm, sc in R0['D81_gap']['scenarios'].items():
            for o in (sc.get(run) or {}).get('orders', []):
                if o.get('sleeve') == 'core': c[f"{o['side']}|{o['verdict']}"] += 1
        wt[run] = dict(c)
    ev = lambda d: sum(v for k, v in d.items() if not k.endswith('not_evaluated'))
    wait_reading = dict(by_run=wt, clean_evaluated=ev(wt['clean']), clean_wait=sum(v for k, v in wt['clean'].items() if k.endswith('|wait')),
                        clean_wait_buy=wt['clean'].get('buy|wait', 0), clean_wait_sell=wt['clean'].get('sell|wait', 0),
                        replay_clean_wait={c: R0['D81_replay'][c]['clean'].get('wait', 0) for c in R0['D81_replay']})
    out['D81'] = dict(replay=d81, reproduced=repro, gap_not_rerun=True, gap_ok=gap_ok, met=bool(ok81), wait_reading=wait_reading)
    n81 = sum(d81[c]['injected_total'] for c in d81) + sum(R0['D81_replay'][c]['clean']['n'] for c in R0['D81_replay'])
    note81 = (f"fix round 1 ({FIX}): injected missed {{{', '.join(f'{c}: {d81[c]['missed_total']}' for c in d81)}}} of "
              f"{{{', '.join(f'{c}: {d81[c]['injected_total']}' for c in d81)}}} (recipe completed: dup_settled on filled bid buys); clean denials 0; registered counters reproduced; gap not rerun")
    REG.update(K['D8.1-fix1'], 'ran', n=n81); REG.update(K['D8.1-fix1'], 'passed' if ok81 else 'failed', n=n81, note=note81[:400])

    # (2) D8.2 readings
    d82 = run_d82_fix1()
    reg = R0['D82']['ref']; mism = {k: (d82['reproduced'][k], reg[k]) for k in d82['reproduced'] if d82['reproduced'][k] != reg[k]}
    d82['reproduced_ok'] = not mism; d82['mismatch'] = mism
    if mism: raise RuntimeError(f'D8.2 harness (a) does not reproduce: {mism}')
    out['D82'] = d82
    B.log('D8.2-fix1 reproduced; readings', {k: (v['max'], v['seeds_over']) for k, v in d82['readings'].items()}, d82['at_fill_fills'], round(time.time() - t0), 's')
    rd = d82['readings']
    REG.update(K['D8.2-fix1'], 'ran', n=d82['n_seeds'], note=(f"reported, no decision; verdict metric reproduced; target at fill time: {rd['at_fill']['seeds_over']} of {d82['n_seeds']} seeds over, "
                                                            f"max {rd['at_fill']['max']:.3g} BTC; send audit max {rd['send_audit']['max']:.3g}")[:400])

    # (3) D8.4 transit
    d84 = run_d84_transit(); out['D84_transit'] = d84
    nt = {a: {w: (v['dup'], v['unresolved'], v['orphans'], v['not_done']) for w, v in x['by_window'].items()} for a, x in d84['arms'].items()}
    REG.update(K['D8.4-transit-fix1'], 'ran', n=sum(v['runs'] for x in d84['arms'].values() for v in x['by_window'].values()),
               note=f'reported, no decision; dup/unresolved/orphans/not done by window: {nt}'[:400])

    # (4) records
    out['machine_case'] = machine_case()
    if not (out['machine_case']['verdicts'] == ['allow', 'allow'] and out['machine_case']['fixed_invariant_holds']
            and out['machine_case']['registered_invariant_message'] == RR['D82']['machine']['ref']['falsified']):
        raise RuntimeError(f"machine case does not reproduce the recorded message: {out['machine_case']}")
    s_reg = [x['seed'] for x in RR['D82']['failing_seeds']]
    ps = {p['seed']: p for p in d82['per_seed']}
    out['registered_seed_now'] = {str(s): {k: ps[s][k] for k in ('fix', 'own', 'at_fill', 'max_in', 'send_audit', 'exceed')} for s in s_reg}
    rs = dict(R0.get('regression_seeds') or {})
    rs_new = dict(
        D82=rs.get('D82', []), D84=rs.get('D84', []), D86=rs.get('D86', []),
        D82_registered_run=dict(seeds=s_reg, metric='overshoot_own: each buy fill against the target when its own order was sent (registered; D-D8-10)',
                                values_now=out['registered_seed_now'], machine_falsifying_example=out['machine_case'],
                                machine_settings=dict(hypothesis='6.175.0', derandomize=True, examples=B.N82_MACHINE, steps=60, seed=B.SEEDS['D8.2'],
                                                      message=RR['D82']['machine']['ref']['falsified'])),
        D82_target_at_fill_time=dict(seeds=rd['at_fill']['seeds'], reading='buy fill against the target in force at the fill + 1 lot (fix round 1; descriptive)',
                                     cause='target cut while buys rest' if d82['at_fill_fills']['over'] == d82['at_fill_fills']['over_cut'] else 'mixed, see D8_fix1.json'),
        D85_loop_failures={c: [dict(j=x['j'], flow=x['flow'], side=x['side'], loop=x['loop'], m=x['m'], excess_buy_lots=x['excess_buy_lots']) for x in R0['D85'][c]['loop_failures']] for c in R0['D85']},
        D84_transit_failures={a: [(x['seed'], x['window']) for x in v['failing']] for a, v in d84['arms'].items()},
        D81_fix1_missed={c: d81[c]['inj_fail_fix1'] for c in d81})
    out['regression_seeds'] = rs_new
    # code provenance in D8.json (added key only)
    before = {k: v for k, v in R0.items() if k != 'code_by_run'}
    R0['code_by_run'] = dict(registered_run=RR['code'], d82_fix_rerun=R0['code'], fix_round_1=dict(R0['code'], **{'b_D8_fix1.py': lib.sha256_file(os.path.join(HERE, 'b_D8_fix1.py'))}),
                             arms={'D8.1': 'registered_run (replay and gap scenarios); fix_round_1 for D8.1-fix1', 'D8.2': 'd82_fix_rerun (verdict); registered_run for D82_registered; fix_round_1 for D8.2-fix1',
                                   'D8.3': 'registered_run', 'D8.4': 'registered_run; fix_round_1 for D8.4-transit-fix1', 'D8.5': 'registered_run', 'D8.6': 'registered_run'},
                             note='the key "code" holds the D8.2 fix rerun\'s hashes; D8.1, D8.3, D8.4, D8.5 and D8.6 were produced by the registered run (b_D8.py 0bd7b10c..., b_D8_sim.py 889e695a...); the verifier reran D8.1, D8.3, D8.5, D8.6 and D8.4 with the later code and every output matched')
    assert {k: v for k, v in R0.items() if k != 'code_by_run'} == before
    out['code'] = {os.path.basename(f): lib.sha256_file(f) for f in files}
    out['prereg_after'] = lib.check_prereg(); out['elapsed_s'] = time.time() - t0
    with open(os.path.join(B.OUTD, 'D8_fix1.json'), 'w', encoding='utf-8') as f: json.dump(B.jsonable(out), f, indent=1)
    with open(pth, 'w') as f: json.dump(R0, f, indent=1)
    with open(os.path.join(B.OUTD, 'regression_seeds.json'), 'w') as f: json.dump(B.jsonable(rs_new), f, indent=1)
    # the D8.2 fix rerun's register line: its note (finding 8)
    k82 = R0['keys']['D8.2']; k82r = RR['keys']['D8.2']
    REG.update(k82, 'passed', n=R0['decisions']['D8.2']['n'], note=f'rerun of {k82r[:8]} (D-D8-10: harness-metric fix, guards_ref.py unchanged); registered under a new key because b_D8_sim.py changed')
    B.log('D8 fix round 1 done', round(time.time() - t0), 's; D8.1-fix1 met', ok81)
    return out


if __name__ == '__main__':
    main()
