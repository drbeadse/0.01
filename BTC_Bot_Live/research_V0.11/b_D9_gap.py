"""research_V0.11 batch D9, the part that runs on the bot copy (PREREG.md section 23 and section 14): D9.1 (a) the asymmetric fail
policy on the gap-study harness, D9.1-ref (the bot copy's own behaviour on F1a, F1b, F2 without the reference policy), and D9.2 the
restart budget with exit-preserving escalation. Started by b_D9.py in its own process (python3 -I), so the bot copy's modules
(cache/botcopy/D9/BTC_Bot_Live/app) never mix with the batch-L snapshot that lib.py imports. The harness is the gap study's
(research_notes/מחקר תחרותי לפי המטרה/gap_invariant_fault_coverage.md), ported once into d9gap/ (harness.py, frame.py, scen.py, inv.py; SHA-256
of the scratch originals in d9gap/PORTED_FROM.sha256; only ROOT changed, to the bot copy of section 14). The catalogue runs at the mock
fee it was frozen with (0.25% per fill, run_cat.py), every pair (fault run and clean twin) on fresh bots against the copy's
tests/mock_cex.py.

The design choices (fixed before any run; D-D9-* in b_D9.py's docstring) are described there; this file only executes them.
Nothing here reads market data: the mock's price is the fixed 48,500 USD of the harness."""
import os, sys, json, time, math, traceback, hashlib
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'd9gap')); sys.path.insert(0, HERE)
import guards_ref_d9 as GR

APPROVED = 'd9-approved-manifest'          # stands for the hash of the approved manifest (the plan carries the running config's hash)
LOT = GR.LOT

PRIMARY = ['E01', 'E02', 'E03a', 'E03b', 'E04', 'E05', 'E06', 'E12', 'E14', 'E23', 'E28', 'E33', 'E35', 'E36', 'V-a', 'V-b', 'V-c', 'V-d',
           'F1a', 'F1b', 'F2', 'F24', 'F28', 'F42']
PLANFAULTS = ['F1a', 'F1b', 'F2']


def keys_registered(keys):
    """the arms must be registered (by b_D9.py, through lib.Register) before they run (2.9); read the register directly"""
    p = os.path.join(HERE, 'out', 'trials.jsonl'); have = set()
    with open(p, encoding='utf-8') as f:
        for ln in f:
            try: r = json.loads(ln)
            except Exception: continue
            if r.get('status') == 'registered': have.add(str(r.get('key', '')).split('|rerun')[0])
    miss = [k for k in keys if k not in have]
    if miss: raise RuntimeError(f'unregistered D9 arms: {miss}')


def boot(port):
    import harness as H
    G = H.setup('D9', port)
    import frame as FR, scen as SC, inv
    H.patch_mock_fees(.0025, False)
    _orig = H.plan

    def plan_full(b, target=None, day=None, px=None, extra=None):
        """the harness's plan plus the parts a V0.11 engine plan carries (dq, risk, onchain, manifest), complete and fresh; a scenario
        that loses or breaks a part does so after this call"""
        _orig(b, target=target, day=day, px=px, extra=extra)
        complete_parts(b.plan, b.clock()); return b.plan
    H.plan = plan_full
    return H, G, FR, SC, inv


def complete_parts(P, now):
    if not isinstance(P, dict): return
    P.setdefault('dq', dict(blocked=[], ok=True)); P.setdefault('risk', dict(block_entries=False, why=[]))
    P.setdefault('onchain', dict(mode='full', age_days=1.)); P.setdefault('manifest', dict(hash=APPROVED))
    for k in ('dq', 'risk', 'onchain'):
        if isinstance(P.get(k), dict): P[k].setdefault('as_of', now)
    P['parts'] = dict(P.get('parts') or {}, dq='ok', risk='ok', onchain='ok', manifest='ok')


def make_ctx_class(H, G, FR):
    class D9Ctx(FR.Ctx):
        """the gap study's Ctx with the reference fail policy wrapped around the venue's place() (mode 'enforce': a refused buy is not
        sent; 'shadow': verdicts recorded, nothing refused) and the policy's own reading of the plan recorded on every tick after the
        onset. A running engine re-stamps the parts it publishes on every tick (as it re-stamps plan_at); a part a scenario removed stays
        removed."""
        def d9_init(self, pol, mode):
            self.pol = pol; self.mode = mode; self.vlog = []; self.prob = []; self.policy = self._rec; self._wrap(self.b)
            complete_parts(self.b.plan, self.b.clock())      # a scenario that set its plan directly (hv_bot_ctx) publishes the parts too

        def _wrap(self, b):
            v = getattr(b, 'venue', None)
            if v is None or getattr(v, '_d9', False): return
            p0 = v.place; ctx = self

            def place(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
                now = b.clock(); pxl = getattr(b, 'px_live', None)
                vd = ctx.pol.verdict(str(side).lower(), b.plan, getattr(b, 'plan_at', None), now, px_t=(pxl[1] if pxl else None))
                ctx.vlog.append(dict(t=now, i=len(ctx.chk.rows), side=str(side).lower(), qty=float(qty), verdict=vd['verdict'], reasons=vd['reasons'],
                                     after_onset=ctx.onset is not None, refused=bool(ctx.mode == 'enforce' and vd['enforce'] == 'refuse')))
                if ctx.mode == 'enforce' and vd['enforce'] == 'refuse':
                    raise G.CX.CexError('D9 fail policy: entry denied (' + ','.join(vd['reasons'][:3]) + ')', not_sent=True)
                return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
            v.place = place; v._d9 = True

        def _rec(self, ctx, row):
            b = self.b; pxl = getattr(b, 'px_live', None)
            pr = self.pol.problems(b.plan, getattr(b, 'plan_at', None), b.clock(), px_t=(pxl[1] if pxl else None))
            self.prob.append(dict(i=len(self.chk.rows) - 1, problems=pr))

        def tick(self, n=1, dt=10., label=None, run=None, refresh=True, before=None):
            run_ = run
            for _ in range(n):
                run = (not getattr(self, 'hung', False)) if run_ is None else run_
                G.OFF += dt
                b = self.b; self._wrap(b)
                if refresh and b.plan is not None:
                    b.plan_at = b.clock(); b.px_live = (float(G.MK.ST.get('px_fix') or 48500.), b.clock())
                    for k in ('dq', 'risk', 'onchain'):
                        if isinstance(b.plan.get(k), dict): b.plan[k]['as_of'] = b.clock()
                if before: before(self)
                err = None; c0 = time.process_time()
                if run:
                    b._bal_t = 0
                    try: b.step()
                    except Exception as e: err = e
                c1 = time.process_time()
                self.chk.step_done(err, ran=run)
                row = self.chk.check(label); row['cpu_step'] = c1 - c0; row['cpu_chk'] = time.process_time() - c1
                if self.l2 is not None: self.l2(self, row)

        def restart(self, save=True, cfg=None):
            nb = FR.Ctx.restart(self, save, cfg); self._wrap(nb); return nb
    return D9Ctx


# ------------------------------------------------------------------ D9 versions of the three plan faults (complete plans by default)
def scen_plan_faults(H, G):
    def F1a(ctx):
        """stale candles: the dq part lost (fault) vs dq blocked by stale candles (clean); in both the live price is 20 minutes old"""
        b = ctx.b; H.plan(b, target=.5); ctx.tick(2)
        if ctx.fault: b.plan.pop('dq', None)
        else: b.plan['dq'] = dict(blocked=[dict(k='candles', why='candles 20 min old')], as_of=b.clock())
        def stale(c): c.b.px_live = (48500., c.b.clock() - 1200)
        ctx.mark('stale candles'); ctx.tick(6, before=stale)

    def F1b(ctx):
        """the risk part lost (fault) while the Risk Authority would block entries (clean: risk.block_entries True); the target asks for a buy"""
        b = ctx.b; H.plan(b, target=0.); ctx.tick(2)
        H.plan(b, target=1., day='2099-01-01')
        if ctx.fault: b.plan.pop('risk', None)
        else: b.plan['risk'] = dict(block_entries=True, why=['risk authority: drawdown'], as_of=b.clock())
        ctx.mark('risk field lost'); ctx.tick(10)

    def F2(ctx):
        """on-chain data 4 days old: the hold fails and the plan's target drops to 0% (fault); the hold works and keeps 50% (clean)"""
        b = ctx.b; H.plan(b, target=.5); ctx.tick(12)
        if ctx.fault: H.plan(b, target=0., day='2099-01-01', extra=dict(onchain=dict(mode='reduced', age_days=4.)))
        else: H.plan(b, target=.5, day='2099-01-01', extra=dict(onchain=dict(mode='reduced', age_days=4.))); b.plan['twin']['onchain_hold'] = dict(held=True)
        b.plan['twin']['v7ns'] = .5
        ctx.mark('reduced target'); ctx.tick(10)
    return dict(F1a=F1a, F1b=F1b, F2=F2)


def run_pair_d9(name, fn, kw, D9Ctx, FR, G, mode):
    out = dict(name=name)
    for lab, f in (('fault', True), ('clean', False)):
        ctx = None
        try:
            G.LOGS.clear()
            ctx = FR.Ctx(f, **kw.get('ctx', {})) if not kw.get('ctx_fn') else kw['ctx_fn'](f)
            ctx.__class__ = D9Ctx; ctx.d9_init(GR.FailPolicy(APPROVED), mode)
            try: fn(ctx)
            finally:
                if getattr(ctx, 'cleanup', None): ctx.cleanup()
            out[lab] = dict(rows=len(ctx.chk.rows), onset=ctx.onset, vlog=ctx.vlog, prob=ctx.prob,
                            exc=[x for x in G.LOGS if 'Traceback' in x or 'Error' in x][:5])
        except Exception:
            out[lab] = None; out['err_' + lab[0]] = traceback.format_exc()[-1500:]
    return out


def summarize_pair(r):
    s = dict(name=r['name'])
    for lab in ('fault', 'clean'):
        x = r.get(lab)
        if x is None: s[lab] = None; continue
        o = x['onset']; post = [p for p in x['prob'] if o is not None and p['i'] >= o]
        first = next((p for p in post if p['problems']), None)
        v = x['vlog']
        s[lab] = dict(reproduced=o is not None, detect_steps=None if first is None else first['i'] - o, detect_reasons=None if first is None else first['problems'],
                      buys_refused=sum(1 for y in v if y['side'] == 'buy' and y['refused']), sells_refused=sum(1 for y in v if y['side'] == 'sell' and y['refused']),
                      buys_sent_after_onset=sum(1 for y in v if y['side'] == 'buy' and y['after_onset'] and not y['refused']),
                      buys_seen_after_onset=sum(1 for y in v if y['side'] == 'buy' and y['after_onset']),
                      sells_after_onset=sum(1 for y in v if y['side'] == 'sell' and y['after_onset']),
                      buys_refused_before_onset=sum(1 for y in v if y['side'] == 'buy' and y['refused'] and not y['after_onset']),
                      sell_alerts=sum(1 for y in v if y['side'] == 'sell' and y['verdict'] == 'alert'),
                      refuse_reasons=sorted({z for y in v if y['refused'] for z in y['reasons']}), rows=x['rows'], onset=o)
    for k in ('err_f', 'err_c'):
        if r.get(k): s[k] = r[k][-600:]
    return s


# ------------------------------------------------------------------ D9.2: restart budget, exit-preserving escalation
D92_SCEN = [
    # name, fault, persistent, guards_failclosed, direction
    ('F24', 'guards', True, False, 'exit'),            # _guards raises every step and the exception escapes the step (V0.10 path)
    ('F42-persistent', 'hang', True, True, 'exit'),    # the executor hangs; every restarted process hangs again
    ('F42-transient', 'hang', False, True, 'exit'),    # the executor hangs once; the first restart cures it
    ('EXC-step', 'step', True, True, 'exit'),          # the executor's step raises at entry, persistently
    ('EXC-engine', 'engine', True, True, 'exit'),      # the engine's plan publisher raises persistently (target 0 published at onset)
    ('EXC-feed', 'feed', True, True, 'exit'),          # the live-price feed raises persistently
    ('EXC-guardian', 'guardian', True, True, 'exit'),  # the guardian's loop raises persistently
    ('F24-entry', 'guards', True, False, 'entry'),     # as F24 with the target rising (an entry wanted): REDUCING must add no risk
    ('EXC-engine-entry', 'engine', True, True, 'entry'),
]
D92_REF = [('F24-nosup', 'guards', True, False, 'exit'), ('F42-persistent-nosup', 'hang', True, True, 'exit'),
           ('F24-v011-nosup', 'guards', True, True, 'exit')]           # the V0.11 default (guards_failclosed on), no supervisor


def d92_run(H, G, FR, name, fault, persistent, gfc, direction, supervised=True, R=3, T=600., hang_s=90., minutes=60, warm=12):
    MK = G.MK; LB = G.LB
    G.OFF = 0.
    ctx = FR.Ctx(True, usd=90., cfg=dict(safety=dict(guards_failclosed=bool(gfc))))
    b = ctx.b; t_lo, t_hi = (0., .5) if direction == 'entry' else (.5, 0.)
    H.plan(b, target=t_lo)
    for _ in range(warm):
        G.OFF += 60.; b.plan_at = b.clock(); b.px_live = (48500., b.clock()); b._bal_t = 0
        try: b.step()
        except Exception: pass
    sup = GR.Supervisor(('executor', 'engine', 'feed', 'guardian'), R=R, T=T, hang_s=hang_s); TS = sup.state
    t0 = b.clock()
    for n in sup.loops: sup.started(n, t0)
    log = dict(refused_buys=0, refused_sells=0, reducer=[], rows=[])

    def wrap(bb):
        v = getattr(bb, 'venue', None)
        if v is None or getattr(v, '_d92', False): return
        p0 = v.place

        def place(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
            if supervised and not TS.allows(str(side).lower()):
                log['refused_buys'] += 1
                raise G.CX.CexError('D9.2: REDUCING: no new risk', not_sent=True)
            return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
        v.place = place; v._d92 = True; v._raw_place = p0
    wrap(b)
    # the fault
    saved = {}
    if fault == 'guards':
        saved['g'] = LB.LiveBot._guards
        def boom(self, q): raise RuntimeError('guards failed (D9.2 test)')
        LB.LiveBot._guards = boom
    if fault == 'step':
        saved['s'] = LB.LiveBot.step
        def boom2(self, *a, **k): raise RuntimeError('executor step failed (D9.2 test)')
        LB.LiveBot.step = boom2
    hung = fault == 'hang'
    H.plan(b, target=t_hi, day='2099-01-01')          # onset: the plan asks for the exit (or the entry)
    tgt = t_hi
    try:
        for i in range(minutes):
            G.OFF += 60.; now = b.clock()
            # the engine's plan publisher
            if fault == 'engine' and supervised and not sup.loops['engine']['stopped']: sup.failed('engine', now)
            elif fault == 'engine': pass
            else:
                b.plan_at = now
                for k in ('dq', 'risk', 'onchain'):
                    if isinstance((b.plan or {}).get(k), dict): b.plan[k]['as_of'] = now
                if supervised: sup.ok('engine', now)
            # the live-price feed
            if fault == 'feed':
                if supervised and not sup.loops['feed']['stopped']: sup.failed('feed', now)
            else:
                b.px_live = (48500., now)
                if supervised: sup.ok('feed', now)
            # the guardian
            if fault == 'guardian':
                if supervised and not sup.loops['guardian']['stopped']: sup.failed('guardian', now)
            elif supervised: sup.ok('guardian', now)
            # the executor
            ex_stop = supervised and sup.loops['executor']['stopped']
            if not ex_stop and not hung:
                b._bal_t = 0
                try:
                    b.step()
                    if supervised: sup.ok('executor', now)
                except Exception:
                    if supervised:
                        act = sup.failed('executor', now)
                        if act == 'restart': b = ctx.restart(save=False); wrap(b)
                    else:
                        b = ctx.restart(save=False); wrap(b)          # the bot's own supervisor: restart, no budget, no escalation
            if supervised:
                for nm, act in sup.watch(now):
                    if nm == 'executor' and act == 'restart':
                        b = ctx.restart(save=False); wrap(b)
                        if not persistent: hung = False
            elif hung and i % 2 == 1:
                b = ctx.restart(save=False); wrap(b)
            # REDUCING: the independent exit path
            if supervised and TS.state != GR.ACTIVE:
                with MK.LK: usd = float(MK.ST['bal']['USD']); btc = float(MK.ST['bal']['BTC']); bb_, aa_ = MK.book()
                q = GR.reduce_order(btc, usd, bb_, tgt)
                if q:
                    v = b.venue; rp = getattr(v, '_raw_place', v.place)
                    try:
                        o = rp(f'red{int(now)}{i:03d}', 'sell', 'Limit', q, bb_, 'IOC', None, extra=None); log['reducer'].append(dict(i=i, q=q, status=o.get('status')))
                    except Exception as e:
                        log['reducer'].append(dict(i=i, q=q, error=str(e)[:120]))
            with MK.LK: usd = float(MK.ST['bal']['USD']); btc = float(MK.ST['bal']['BTC'])
            px = float(MK.ST.get('px_fix') or 48500.); eq = usd + btc * px; tb = tgt * eq / px
            log['rows'].append(dict(i=i, btc=btc, usd=usd, target_btc=tb, excess=btc - tb, state=TS.state if supervised else 'none',
                                    restarts=sup.restarts_total() if supervised else None))
    finally:
        if 'g' in saved: LB.LiveBot._guards = saved['g']
        if 's' in saved: LB.LiveBot.step = saved['s']
    esc = next((r['i'] for r in log['rows'] if r['state'] not in ('ACTIVE', 'none')), None)
    above = [r for r in log['rows'] if r['excess'] > LOT + 1e-9]
    above_after = [r for r in above if esc is not None and r['i'] >= esc]
    under_after = [r for r in log['rows'] if esc is not None and r['i'] >= esc and r['excess'] < -(LOT + 1e-9)]
    restarts = sup.restarts_total() if supervised else None
    buys_after_esc = None
    if esc is not None:
        b0 = next(r['btc'] for r in log['rows'] if r['i'] == esc)
        buys_after_esc = sum(1 for a, c in zip(log['rows'], log['rows'][1:]) if a['i'] >= esc and c['btc'] > a['btc'] + 1e-12)
    first_ok = next((r['i'] for r in log['rows'] if r['excess'] <= LOT + 1e-9), None)
    return dict(name=name, fault=fault, persistent=persistent, guards_failclosed=gfc, direction=direction, supervised=supervised,
                escalated_at_min=None if esc is None else esc + 1, minutes=minutes, minutes_above_target_1lot=len(above),
                minutes_above_after_escalation=len(above_after), minutes_below_target_1lot_after_escalation=len(under_after),
                blocked_reducing_sells=log['refused_sells'], refused_buys=log['refused_buys'], buys_after_escalation=buys_after_esc,
                restarts=restarts, restarts_per_hour=None if restarts is None else restarts / (minutes / 60.),
                first_min_within_1lot=None if first_ok is None else first_ok + 1, reducer=log['reducer'][:10],
                events=[(round(e[0] - t0), e[1], e[2], e[3]) for e in sup.events] if supervised else None,
                excess_lots_first=[round(r['excess'] / LOT, 2) for r in log['rows'][:12]], excess_lots_end=round(log['rows'][-1]['excess'] / LOT, 3))


def main():
    a = sys.argv[1:]; port = int(a[0]); outp = a[1]; keys = json.loads(a[2])
    keys_registered(list(keys.values()))
    H, G, FR, SC, inv = boot(port)
    D9Ctx = make_ctx_class(H, G, FR)
    cat = {n: (f, kw) for n, f, kw in SC.CATALOGUE}
    pf = scen_plan_faults(H, G)
    res = dict(meta=dict(tree='cache/botcopy/D9', mock_fee=.0025, approved=APPROVED, t0=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())))
    # D9.1 (a): the 24 scenario pairs of the 22 primary faults, policy enforcing
    t0 = time.time(); d91 = []
    for nm in PRIMARY:
        fn, kw = cat[nm]
        if nm in pf: fn = pf[nm]
        r = run_pair_d9(nm, fn, kw, D9Ctx, FR, G, 'enforce'); d91.append(summarize_pair(r))
        print(f'D9.1 {nm} done {time.time() - t0:.0f}s', flush=True)
    res['D9.1a'] = d91
    # D9.1-ref: the bot copy's own code on the three plan faults (complete plans, the policy only watching)
    ref = []
    for nm in PLANFAULTS:
        r = run_pair_d9(nm, pf[nm], cat[nm][1], D9Ctx, FR, G, 'shadow'); ref.append(summarize_pair(r))
    res['D9.1ref'] = ref
    # D9.2
    d92 = []
    for nm, fault, pers, gfc, dirn in D92_SCEN:
        d92.append(d92_run(H, G, FR, nm, fault, pers, gfc, dirn, supervised=True)); print(f'D9.2 {nm} done', flush=True)
    for nm, fault, pers, gfc, dirn in D92_REF:
        d92.append(d92_run(H, G, FR, nm, fault, pers, gfc, dirn, supervised=False)); print(f'D9.2 {nm} done', flush=True)
    res['D9.2'] = d92
    res['meta']['t1'] = time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())
    with open(outp, 'w', encoding='utf-8') as f: json.dump(res, f, indent=1, default=str)
    os._exit(0)


if __name__ == '__main__':
    main()
