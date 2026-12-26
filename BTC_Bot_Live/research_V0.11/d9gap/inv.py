"""Scratch implementation of the planned invariant layer (executor_money_path.md Q7 I1-I12; self_improving_loop.md 4.6 O1-O8, W2/W4).
It reads LiveBot.st, last_bal, the bot's own methods and what the exchange API would return (here: the mock's state), after every
executor step; I4, I7a and I10 are also checked inside the step (free_usd / venue.place wrappers), as the spec places them.
Every check logs RAW MARGINS, so the 216 tolerance variants of the pre-registration are evaluated offline on the same run.
Nothing here changes an order; the safe actions are in l2.py."""
import json, os, time, math

LOT_BTC = 0.00026                        # one lot = the exchange minimum on the real account (CEX.IO baseMin seen in a refusal)
REFUSE = ('exch_min', 'no_cash', 'exch_reject', 'api_budget', 'hv_no_cash')
ENTRY_HALT_S = 1800

# default (audit-suggested) parameters; offline evaluation overrides them
DEF = dict(tol=.25, g=1, collar=1.005, X=6., N=3, o=0., lot=LOT_BTC)


class Checker:
    def __init__(self, bot, venue_state=None, clock=None, lot=LOT_BTC, ext_running=None):
        """venue_state(): dict(usd, btc, usd_hold, btc_hold, orders=[dict(cid, side, status, filled, price, qty, fee, fee_ccy)], book=(bid, ask), offset)
        -- what a fresh API read returns. ext_running(): True while the executor thread is alive (F42)."""
        self.vs = venue_state; self.lot = lot; self.rows = []; self.n = 0
        self.ledger = None; self.fill_seen = {}; self.flow_seen = 0; self.places = []; self.fu_calls = []; self.refusals = []
        self.unknown_first = {}; self.cash_prev = None; self.rel_seen = 0; self.fee_regime = None; self.step_ok_t = None; self.step_err = None
        self.resid = 0.; self.bot = None; self.ext_running = ext_running; self.ref_log = []
        self.bind(bot)

    # ---------------------------------------------------------------- wiring (monkeypatches on this bot object only)
    def bind(self, bot):
        self.bot = bot; ck = self
        if bot is None: return
        if not getattr(bot, '_inv_wrapped', False):
            ev0 = bot._event; blk0 = bot._block; fu0 = bot.free_usd
            def _event(kind, text, push=False, code=None, ctx=None):
                if code in REFUSE: ck.refusals.append((bot.clock(), code, str((ctx or {}).get('sleeve') or '*'))); ck.ref_log.append((bot.clock(), code, str((ctx or {}).get('sleeve') or '*'), str(text)[:120]))
                return ev0(kind, text, push=push, code=code, ctx=ctx)
            def _block(code, text='', sleeve='*', side='*', want_usd=None, got_usd=0., parts=None, every=3600.):
                if code in REFUSE: ck.refusals.append((bot.clock(), code, str(sleeve))); ck.ref_log.append((bot.clock(), code, str(sleeve), str(text)[:120]))
                return blk0(code, text, sleeve=sleeve, side=side, want_usd=want_usd, got_usd=got_usd, parts=parts, every=every)
            def free_usd(exclude=None):
                v = fu0(exclude=exclude)
                try:
                    s = ck.vs(); fresh = s['usd'] - s['usd_hold']
                    ck.fu_calls.append(dict(v=v, fresh=fresh, hv_true=ck._hv_true_free(), exclude=exclude))
                except Exception: pass
                return v
            bot._event = _event; bot._block = _block; bot.free_usd = free_usd; bot._inv_wrapped = True
        self._wrap_venue()

    def _wrap_venue(self):
        b = self.bot; v = getattr(b, 'venue', None); ck = self
        if v is None or getattr(v, '_inv_wrapped', False): return
        p0 = v.place
        def place(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
            rec = dict(cid=cid, side=side, otype=otype, qty=qty, price=price, tif=tif, t=b.clock())
            try:
                on_disk = json.load(open(f'{b.dir}/state.json', encoding='utf-8')).get('orders', {})
                rec['persisted'] = cid in on_disk
            except Exception: rec['persisted'] = False
            try: rec['book'] = ck.vs()['book']
            except Exception: rec['book'] = None
            ck.places.append(rec)
            return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
        v.place = place; v._inv_wrapped = True

    def reset_books(self):
        """after a scenario's setup injected state: the USD ledger and the residual start again from the next read"""
        self.ledger = None; self.fill_seen = {}; self.resid = 0.; self.refusals = []; self.places = []; self.fu_calls = []

    def step_done(self, err=None, ran=True):
        """called by the harness after each executor step (O2: the 'step_ok' stamp the spec adds)"""
        if ran and err is None: self.step_ok_t = self.bot.clock()
        self.step_err = err if ran else 'not run'

    # ---------------------------------------------------------------- helpers
    def _hv_true_free(self):
        b = self.bot; h = b.st.get('harvest') or {}; R = h.get('real')
        if not R or h.get('mode') not in ('real', 'paused'): return 0.
        on = 0.
        for x in [h.get('buy') or {}] + list(h.get('deep') or []):
            rec = b.st['orders'].get(x.get('cid') or '')
            if rec and not rec.get('final'): on += (float(rec['qty']) - float(rec.get('filled') or 0.)) * float(rec.get('price') or 0.) * (1 + b._hv_fee())
        return max(float(R.get('cash') or 0.) + b.hv_pending_usd() - on, 0.)

    def _ledger(self, s):
        """USD books: the first read + flows the bot recorded + cash of every fill the records show (exchange-reported fees)."""
        b = self.bot
        if self.ledger is None:
            self.ledger = float(s['usd'])
            for cid, r in b.st['orders'].items(): self.fill_seen[cid] = (float(r.get('filled') or 0.), float(r.get('fee') or 0.), float(r.get('avg') or 0.))
            self.flow_seen = len(b.st.get('flows') or []); return
        fl = b.st.get('flows') or []
        if len(fl) > self.flow_seen:
            for f in fl[self.flow_seen:]: self.ledger += float(f.get('usd') or 0.)
            self.flow_seen = len(fl)
        elif len(fl) < self.flow_seen: self.flow_seen = len(fl)        # a performance restart moved them aside
        for cid, r in b.st['orders'].items():
            f1 = float(r.get('filled') or 0.); fee1 = float(r.get('fee') or 0.); av = float(r.get('avg') or r.get('price') or 0.)
            f0, fee0, av0 = self.fill_seen.get(cid, (0., 0., 0.))
            if f1 > f0 + 1e-12 or fee1 > fee0 + 1e-12:
                # cash of the new piece: cumulative quote change (avg x filled) less the fee change (USD fees only; a BTC fee is tiny here)
                dq = f1 * av - f0 * av0 if f0 > 0 else f1 * av; dfee = max(fee1 - fee0, 0.)
                if dfee > 0.05 * max(dq, 1e-9) and dfee < 1e-3: dfee = 0.        # a fee in BTC units, not USD
                self.ledger += (dq - dfee) if r.get('side') == 'sell' else -(dq + dfee)
            self.fill_seen[cid] = (max(f1, f0), max(fee1, fee0), av if f1 > 0 else av0)

    def _sell_wanted(self, q):
        """an exposure-reducing sell the books want now: a core sell chase without a live order, a core above its target by more than its
        band with nothing working, or a harvest lot (>= the minimum) without a live sell order"""
        b = self.bot; st = b.st; lim = b.venue.limits() if b.venue else None; mid = q.get('mid') if q else None
        if not mid or lim is None: return False
        for ch in st['chases'].values():
            if ch['side'] == 'sell':
                r = st['orders'].get(ch.get('cid') or '')
                if not (r and not r.get('final')): return True
        c = st['core']; t = c.get('target')
        if t is not None:
            try: eq = float(b.eq_used(q) or 0.)
            except Exception: eq = 0.
            want = float(t) * eq / mid; band = max(.02 * eq, 10.) / mid
            if float(c.get('btc') or 0.) - want > band and lim.ok(lim.qty(float(c.get('btc') or 0.) - want), mid) and not b._chase_of('core'): return True
        R = (st.get('harvest') or {}).get('real') or {}
        for l in R.get('lots') or []:
            r = st['orders'].get(l.get('sell_cid') or '')
            if not (r and not r.get('final')) and lim.ok(lim.qty(float(l.get('q') or 0.)), mid): return True
        return False

    # ---------------------------------------------------------------- one check
    def check(self, label=None):
        b = self.bot; self.n += 1; self._wrap_venue()
        now = b.clock() if b else 0.; s = self.vs(); st = b.st; q = b.last_quote or {}
        mid = q.get('mid') or ((s['book'][0] + s['book'][1]) / 2 if s.get('book') else None)
        row = dict(n=self.n, t=now, label=label, mode=st.get('mode'))
        live = st.get('mode') == 'live'
        # I1 BTC books vs exchange (from last_bal, as the bot would compare) + running residual
        lb = b.last_bal; books = b._books_btc()
        pending = any(not r.get('final') and r['status'] in ('sent', 'unknown') for r in st['orders'].values())
        if lb and mid and live:
            d = float(lb['BTC']['total']) - books
            row['I1'] = abs(d) * mid; row['I1_skip'] = bool(pending or b._need_bal); row['I1_d'] = d
            if not row['I1_skip']: self.resid += d * mid
        else: row['I1'] = 0.; row['I1_skip'] = True
        # the same against a FRESH read (the checker's own API read; used where the bot is off or holds no balance: F28)
        if mid: row['I1f'] = abs(s['btc'] - books) * mid if (live or st.get('started_at') or s['btc'] > 0) else 0.
        # I2 USD books
        if live and lb:
            self._ledger(s); row['I2'] = abs(float(lb['USD']['total']) - self.ledger) if not (pending or b._need_bal) else 0.
            row['I2_skip'] = bool(pending or b._need_bal)
        else: row['I2'] = 0.; row['I2_skip'] = True
        # I3 cash claims
        h = st.get('harvest') or {}; R = h.get('real') or {}; i3 = 0.
        if R and (h.get('mode') in ('real', 'paused') or R.get('lots')):
            claim = float(R.get('cash') or 0.) + b.hv_pending_usd()
            i3 = max(i3, -claim, claim - float(s['usd']))
            if h.get('mode') not in ('real', 'paused') and R.get('lots') and float(R.get('cash') or 0.) > 0.5: i3 = max(i3, float(R.get('cash') or 0.) if b.hv_reserved() == 0 else 0.)   # E31: cash out of eq_used but not reserved
        if mid and live:
            try:
                i3c = -(float(b.eq_used(q) or 0.) - float(st['core'].get('btc') or 0.) * mid)
                if i3c > i3: i3 = i3c; row['I3_why'] = f"core cash {-i3c:.2f} eq_used {float(b.eq_used(q) or 0.):.2f} foreign {float(((st.get('holds') or {}).get('foreign_usd')) or 0.):.2f}"
            except Exception: pass
        row['I3'] = i3
        # I4 free_usd at the moment it was used, against a fresh read
        i4 = 0.
        for c_ in self.fu_calls:
            if c_['exclude'] == 'harvest': continue
            i4 = max(i4, c_['v'] - (c_['fresh'] - c_['hv_true']))
        row['I4'] = i4; self.fu_calls = []
        # I5 / O3 sleeve feasibility
        i5 = 0.; why5 = None
        if R and h.get('mode') in ('real', 'paused') and live:
            res = b.hv_reserved(); lim = b.venue.limits()
            if res >= .5 and mid:
                ask = float(q.get('ask') or mid); fee = b._hv_fee(); mn_ask = lim.min_usd(ask) * (1 + fee) * 1.01
                rb = st['orders'].get((h.get('buy') or {}).get('cid') or '')
                resting = rb is not None and not rb.get('final')
                if h.get('mode') == 'paused': why5 = 'paused'
                elif h.get('no_buy'): why5 = 'no_buy'
                elif not resting and res < mn_ask: why5 = 'cash<min@ask'
                if why5: i5 = res
        row['I5'] = i5; row['I5_why'] = why5
        o3 = 0
        try:
            ex = b.explain(q) if (live and mid) else {}
            if ex.get('state') in ('too_small', 'no_equity'): o3 = 1; row['O3_state'] = ex.get('state'); row['O3_eq'] = ex.get('eq_used')
        except Exception: pass
        if live and mid and b.cfg['sleeves'].get('lab', True) and (b.cfg.get('lab_rules') or []):
            try:
                if float(b.cfg.get('lab_trial_share') or .1) * float(b.eq_used(q) or 0.) < b.venue.limits().min_usd(mid): o3 = 1
            except Exception: pass
        row['O3'] = o3
        # I6 repeated refusals in the last hour (max count over (code, sleeve))
        self.refusals = [x for x in self.refusals if now - x[0] <= 3600]
        cnt = {}
        for _, c_, sl_ in self.refusals: cnt[(c_, sl_)] = cnt.get((c_, sl_), 0) + 1
        row['I6'] = max(cnt.values()) if cnt else 0
        # I7a write-ahead (places this step without a persisted record), I10 collar
        row['I7a'] = sum(1 for p in self.places if not p.get('persisted'))
        i10 = 1.
        for p in self.places:
            if not p.get('price') or not p.get('book'): continue
            bid, ask = p['book']; pr = float(p['price']); ioc = p.get('tif') == 'IOC'
            if p['side'] == 'buy': r_ = pr / ask
            else: r_ = bid / pr
            if ioc: r_ = r_ / 1.003 if r_ > 1. else r_        # IOC up to the touch x 1.003 is allowed: count only beyond it
            i10 = max(i10, r_)
        row['I10'] = i10; self.places = []
        # I7b coverage: open or filled 'bl' orders on the exchange without a record
        unk = 0
        for o in s['orders']:
            c_ = str(o.get('cid') or '')
            if float(o.get('filled') or 0.) > 0: self.unknown_first.setdefault(c_, now)      # when a fill was first visible (the API's update time)
            if not c_.startswith('bl') or c_ in st['orders']: continue
            if o['status'] in ('NEW', 'PARTIALLY_FILLED') or (float(o.get('filled') or 0.) > 0 and now - self.unknown_first.get(c_, now) <= 86400): unk += 1
        row['I7b'] = unk
        row['hv_mode'] = h.get('mode'); row['hv_no_buy'] = str(h.get('no_buy') or '')[:40]; row['hv_cash'] = float(R.get('cash') or 0.) if R else 0.
        row['core_btc'] = float(st['core'].get('btc') or 0.); row['ex_btc'] = float(s['btc']); row['ex_usd'] = float(s['usd'])
        # I8 one entry gate; expired entry-only halts
        i8 = 0
        exp_ = [x for x in st['halts'] if x.get('entry_only') and now - float(x.get('last') or x.get('t') or 0) >= ENTRY_HALT_S]
        if exp_: i8 = 1
        if h.get('mode') == 'real' and str(h.get('no_buy') or '') == 'עצירה של החשבון':
            try:
                if not b.blocked(entry=True, sleeve='harvest'): i8 = 1
            except Exception: pass
        row['I8'] = i8
        # I9 exits have headroom
        i9 = 0
        if live and mid and b.venue:
            lim = b.venue.limits(); cap = float(b.cfg.get('max_order_usd') or 0)
            if 0 < cap < lim.min_usd(mid) * 1.02: i9 = 1
            d_ = time.strftime('%Y-%m-%d', time.gmtime(now))
            capped = st['day'].get(d_, 0) >= int(b.cfg['max_orders_per_day']) or 'daycap' in st['pauses']
            hv_capped = (st.get('hv_day') or {}).get(d_, 0) >= int(b.cfg.get('harvest_orders_per_day') or 40)
            paused = bool(b._pauses()) if hasattr(b, '_pauses') else False
            if (capped or paused or hv_capped) and self._sell_wanted(q): i9 = 1
        row['I9'] = i9
        # I11 sleeve books
        i11 = 0
        try:
            m_ = st.get('manual') or {}
            if float(m_.get('keep') or 0.) > float(m_.get('lot') or 0.) + 1e-12: i11 = 1
            for k_ in ('bid', 'swing', 'manual'):
                if float((st.get(k_) or {}).get('lot') or 0.) < -1e-12: i11 = 1
            if float(st['core'].get('btc') or 0.) < -1e-12: i11 = 1
            for l in R.get('lots') or []:
                if float(l.get('q') or 0.) <= 0: i11 = 1
            if len(R.get('lots') or []) > 20: i11 = 1
            if lb and mid and (books - float(s['btc'])) * mid > 0: row['I11_over'] = (books - float(s['btc'])) * mid
        except Exception: pass
        row['I11'] = i11
        # I12 displayed = executed
        i12 = 0
        if R:
            ev = [e for e in (h.get('events') or []) if e.get('kind') == 'release']
            cash_now = float(R.get('cash') or 0.)
            if len(ev) > self.rel_seen and self.cash_prev is not None and cash_now >= self.cash_prev - 1e-6: i12 = 1
            self.rel_seen = len(ev); self.cash_prev = cash_now
            if h.get('mode') == 'real' and h.get('n_keep') is not None and mid and b.venue:
                try:
                    L = b._hv_ladder_n() if hasattr(b, '_hv_ladder_n') else None
                except Exception: L = None
                try:
                    import harvest as HV
                    if HV.Ladder(state=R).n_allowed(mid, b.venue.limits().min_usd(mid)) != int(h['n_keep']): i12 = 1
                except Exception: pass
        row['I12'] = i12
        # O1 plan age; O5 feed / on-chain age
        row['O1'] = (now - b.plan_at) if (b.plan_at is not None and live) else 0.
        pxl = getattr(b, 'px_live', None); row['O5f'] = (now - float(pxl[1])) if (pxl and live) else 0.
        oc = (b.plan or {}).get('onchain') or {}; row['O5c'] = float(oc.get('age_days') or 0.)
        # O2 step completion (outside the step)
        row['O2'] = 0. if (self.step_err is None and self.step_ok_t is not None) else (now - (self.step_ok_t or now))
        row['O2_fail'] = self.step_err is not None
        # O4 account deviation from the V7ns target (fresh read), with the cause
        tw = (b.plan or {}).get('twin') or {}; tgt = tw.get('v7ns', tw.get('core_target'))
        if tgt is not None and mid and live:
            eq = float(s['usd']) + float(s['btc']) * mid; want = float(tgt) * eq / mid
            row['O4'] = float(s['btc']) - want; row['eq'] = eq; row['tgt'] = float(tgt)
            cz = []
            if b.hv_reserved() > .5: cz.append('harvest_reserve')
            if st['halts']: cz.append('halt')
            if b._pauses(): cz.append('pause')
            if b._chase_of('core'): cz.append('chase')
            if st['core'].get('gap_why'): cz.append('gap_why')
            row['O4_cause'] = ','.join(cz)
            # W2/W4: a typed reason (a user halt, a pending order of the core) exempts the deviation (self_improving_loop.md 4.2 W2)
            live_core = any(not r.get('final') and r.get('sleeve') == 'core' for r in st['orders'].values())
            row['O4_typed'] = bool(b._chase_of('core') or live_core or any(x.get('kind') == 'manual' for x in st['halts']))
            # refined (after the first L2 test, before any held-out data): a pending order = a live core order, or a chase that placed one in the
            # last 30 minutes; a chase that cannot place (a cap, a pause) is not a typed reason
            ch_ = b._chase_of('core')
            row['O4_live'] = bool(live_core); row['O4_chase_age'] = (now - float(ch_.get('last') or 0.)) if ch_ else -1.
            row['O4_halt'] = any(x.get('kind') == 'manual' for x in st['halts'])
            row['O4_typed2'] = bool(live_core or (ch_ is not None and now - float(ch_.get('last') or 0.) < 1800) or row['O4_halt'])
        else: row['O4'] = 0.
        # O6 fee regime
        tk = [r for r in st['orders'].values() if float(r.get('filled') or 0) > 0 and r.get('rest') is False]
        tk.sort(key=lambda r: float(r.get('placed') or 0))
        fz = [float(r.get('fee') or 0.) > 1e-9 for r in tk[-2:]]
        if self.fee_regime is None and len(tk) >= 2: self.fee_regime = 'zero' if not any(fz) else 'paid'
        row['O6'] = 1 if (self.fee_regime == 'zero' and len(fz) == 2 and all(fz)) else 0
        # O7 one instance; O8 clock
        o7 = 1 if (any(x.get('kind') == 'twin' for x in st['halts']) or 'twin' in (st.get('warnings') or {})) else 0
        for o in s['orders']:
            c_ = str(o.get('cid') or '')
            if c_.startswith('bl') and c_ not in st['orders'] and o['status'] in ('NEW', 'PARTIALLY_FILLED'):
                ts_ = b._cid_time(c_)
                if ts_ and ts_ > b._boot + 120: o7 = 1
        row['O7'] = o7
        row['O8'] = abs(float(s.get('offset') or 0.))
        row['I1_resid'] = self.resid
        self.rows.append(row); return row


# ---------------------------------------------------------------- offline: L0 breaches and L1 alerts for one parameter variant
BOOKS = ('I1', 'I2', 'I3', 'I4', 'I7b', 'I11')


def l0(row, p):
    """the set of invariants breached at this check (L0), for parameter variant p"""
    out = set(); tol = p['tol']
    if not row.get('I1_skip') and row.get('I1', 0) > tol: out.add('I1')
    if not row.get('I2_skip') and row.get('I2', 0) > tol: out.add('I2')
    if row.get('I3', 0) > max(tol, .01): out.add('I3')
    if row.get('I4', 0) > tol: out.add('I4')
    if row.get('I5', 0) >= .5: out.add('I5')
    if row.get('I6', 0) >= p['N']: out.add('I6')
    if row.get('I7a', 0) > 0: out.add('I7a')
    if row.get('I7b', 0) > 0: out.add('I7b')
    if row.get('I8'): out.add('I8')
    if row.get('I9'): out.add('I9')
    if row.get('I10', 1.) > p['collar'] + 1e-9: out.add('I10')
    if row.get('I11') or row.get('I11_over', 0) > tol: out.add('I11')
    if row.get('I12'): out.add('I12')
    if row.get('O1', 0) > 900: out.add('O1')
    if row.get('O2_fail') or row.get('O2', 0) > 0: out.add('O2')
    if row.get('O3'): out.add('O3')
    if abs(row.get('O4', 0.)) > p['lot'] + 1e-12 and not row.get('O4_typed2', row.get('O4_typed')): out.add('O4')
    if row.get('O5f', 0) > 120 or row.get('O5c', 0) > 3: out.add('O5')
    if row.get('O6'): out.add('O6')
    if row.get('O7'): out.add('O7')
    if row.get('O8', 0) > 5: out.add('O8')
    if row.get('I1f', 0) > tol and row.get('mode') != 'live': out.add('I1')
    return out


def alerts(rows, p, exclude=('I7a',)):
    """L1 alert episodes: (invariant, start time, end time). Books after g consecutive breached checks, I5/O4 after X hours, I6 at N,
    O1/O5 after grace o, O2 after 60 s, the others at once. An episode ends when the invariant clears."""
    run = {}; since = {}; open_ = {}; ep = []
    for r in rows:
        B = l0(r, p); t = r['t']
        for k in set(list(run) + list(B)):
            if k in exclude: continue
            if k in B:
                run[k] = run.get(k, 0) + 1; since.setdefault(k, t)
                if k in BOOKS: fire = run[k] >= p['g']
                elif k in ('I5', 'O4'): fire = t - since[k] >= p['X'] * 3600
                elif k in ('O1', 'O5'): fire = t - since[k] >= p['o']
                elif k == 'O2': fire = t - since[k] >= 60 or r.get('O2', 0) >= 60
                else: fire = True
                if fire and k not in open_: open_[k] = t
            else:
                if k in open_: ep.append((k, open_.pop(k), t))
                run.pop(k, None); since.pop(k, None)
    for k, t0 in open_.items(): ep.append((k, t0, rows[-1]['t'] if rows else t0))
    return ep


def variants():
    for tol in (.25, .50, 1.00):
        for g in (1, 2, 3):
            for c in (1.003, 1.005, 1.010):
                for X in (1., 6.):
                    for N in (3, 6):
                        for o in (0., 900.):
                            yield dict(tol=tol, g=g, collar=c, X=X, N=N, o=o, lot=LOT_BTC)
