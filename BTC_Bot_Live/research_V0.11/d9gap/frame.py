"""Scenario frame: one fault scenario = a function f(ctx) run twice (fault=True, then the clean twin fault=False) on fresh bots against
the copy's mock exchange; the checker runs after every executor step. Detection is computed offline (inv.l0) by comparing the two traces
step by step from the onset."""
import os, sys, time, json, traceback, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness as H
import inv

G = H.G


def vs_factory(ctx):
    def vs():
        MK = G.MK
        with MK.LK:
            hu, hb = MK.holds(); bb, aa = MK.book()
            od = [dict(cid=o.get('clientOrderId'), side=str(o.get('side')).lower(), status=o.get('status'), filled=float(o.get('executedAmountCcy1') or 0), price=o.get('price'),
                       qty=float(o.get('amountCcy1') or 0), fee=float(o.get('feeAmount') or 0), fee_ccy=o.get('feeCurrency')) for o in MK.ST['orders'].values()]
            s = dict(usd=float(MK.ST['bal']['USD']), btc=float(MK.ST['bal']['BTC']), usd_hold=hu, btc_hold=hb, orders=od, book=(bb, aa))
        try: s['offset'] = float(ctx.b.venue.api.offset) if ctx.b and ctx.b.venue is not None and hasattr(ctx.b.venue, 'api') else 0.
        except Exception: s['offset'] = 0.
        return s
    return vs


class Ctx:
    def __init__(self, fault, usd=80., btc=0., px=48500., cfg=None, live=True, halt_mode=None, min_btc=0.00026, target=None, keys=True):
        self.fault = fault; G.OFF = 0.; H.reset(btc=btc, usd=usd, px=px)
        self.cfg = cfg; self.home = tempfile.mkdtemp(prefix='inv_')
        self.b = H.new_bot(cfg, home=self.home, keys=keys)
        if halt_mode: self.b.set_halt_mode(halt_mode)
        self.chk = inv.Checker(self.b, vs_factory(self)); self.onset = None; self.notes = {}; self.l2 = None; self.extra_rows = []; self.hung = False; self.policy = None
        if live:
            r = H.go_live(self.b, min_btc=min_btc); self.chk.bind(self.b)
            if not r.get('ok'): raise RuntimeError(f'go_live failed: {r}')
        if target is not None: H.plan(self.b, target=target)

    @property
    def mk(self): return G.MK

    def px(self, p):
        with G.MK.LK: G.MK.ST['px_fix'] = float(p)
        if self.b.plan: self.b.plan['px'] = float(p)

    def plan(self, target=None, **kw):
        return H.plan(self.b, target=target, **kw)

    def tick(self, n=1, dt=10., label=None, run=None, refresh=True, before=None):
        run_ = run
        if getattr(self, 'split_long', False) and dt > 600:          # L2 runs: a long jump is walked in 1-minute steps (the policy watches each)
            n = n * int(dt // 60); dt = 60.
        for _ in range(n):
            run = (not getattr(self, 'hung', False)) if run_ is None else run_
            G.OFF += dt
            b = self.b
            if refresh and b.plan is not None:
                b.plan_at = b.clock(); b.px_live = (float(G.MK.ST.get('px_fix') or 48500.), b.clock())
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

    def setup_done(self): self.chk.reset_books()

    def mark(self, why=''):
        """the next check is the onset of the fault (the L2 policy, when one is given, starts watching here)"""
        self.onset = len(self.chk.rows); self.notes['onset_why'] = why; self.t_onset = self.b.clock()
        if getattr(self, 'policy', None) is not None: self.l2 = self.policy

    def restart(self, save=True, cfg=None):
        """a new process on the same folder (save=False: killed, nothing written since the last save)"""
        if save: self.b.save()
        old = self.b; old.stop = True
        LB = G.LB
        nb = LB.LiveBot(self.home, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **(cfg or self.cfg or {})), notify=lambda m: None, log=H._log, clock=H.clock)
        nb.set_plan(old.plan); nb.px_live = getattr(old, 'px_live', None)
        if nb.venue is not None and hasattr(nb.venue, 'learned'): nb.venue.learned['baseMin'] = 0.00026; nb.venue._lim = None
        self.b = nb; self.chk.bind(nb); return nb


def run_pair(name, fn, **kw):
    """run fault + clean twin; returns dict(name, fault=rows, clean=rows, onset_f, onset_c, notes, err)"""
    out = dict(name=name)
    for lab, f in (('fault', True), ('clean', False)):
        try:
            G.LOGS.clear()
            ctx = Ctx(f, **kw.get('ctx', {})) if not kw.get('ctx_fn') else kw['ctx_fn'](f)
            try: fn(ctx)
            finally:
                if getattr(ctx, 'cleanup', None): ctx.cleanup()
            out['exc_' + lab[0]] = [x for x in G.LOGS if 'Traceback' in x or 'Error' in x][:5]
            out[lab] = ctx.chk.rows; out['onset_' + lab[0]] = ctx.onset; out['notes_' + lab[0]] = dict(ctx.notes)
        except Exception as e:
            out[lab] = None; out['err_' + lab[0]] = traceback.format_exc()[-1500:]
    return out


def detect(res, p=None, horizon=None):
    """first step >= onset with an invariant breached in the fault run and not in the clean twin at the same step"""
    p = p or dict(inv.DEF)
    F, C = res.get('fault'), res.get('clean'); o = res.get('onset_f')
    if F is None or o is None: return dict(detected=None, why='not reproduced')
    oc = res.get('onset_c', o)
    for s in range(o, len(F) if horizon is None else min(len(F), o + horizon)):
        bf = inv.l0(F[s], p)
        j = s - o + (oc if oc is not None else o)
        bc = inv.l0(C[j], p) if (C is not None and 0 <= j < len(C)) else set()
        new = bf - bc - {'I7a'}
        if new: return dict(detected=True, steps=s - o, inv=sorted(new), all_f=sorted(bf), all_c=sorted(bc))
    return dict(detected=False, steps=None, inv=[])
