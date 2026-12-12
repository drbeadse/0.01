"""9.9.6: the four versions of C13 on the same market, the same money, the same fees and the same fill model, with V7's daily signals
(the core target of each day, and each range buy: its time, level, size as a share of the account and holding days). The same code runs
the history check and the live paper run, so the two cannot drift apart.

  V1  the existing bot, as the real-money executor (livebot.py) runs it: every day the core goes to V7's target with a limit at the best
      price, moved every 15 minutes, and what is left after 4 hours at once; V7's range buy as a one-day limit at V7's level, held for
      V7's days, then sold the same way as the core.
  V2  V1 with the new forecast attached to every decision for the record only. The existing rules read no forecast, so its money must
      be the same as V1's to the cent: this run proves the forecast has no side effect.
  V3  the new planner (scen.py) with the existing forecast model F0.
  V4  the new planner with the new forecast model F1.

Every order goes through scensim.Sim (latency, partial fills, the cancel race, expiry, the same-candle rule). A replacement is sent only
after the exchange has confirmed what the old order filled and that it is closed (the cancel answer)."""
import heapq, math, time
import numpy as np
import scenpaths as SPX
import scensim as SSM
import scen as SC

CORE_DELAY_S = 120               # the decision of day D is known at D 00:05 + the bar + the prep: the executor acts at 00:07
CHASE_S = 900                    # the existing chase: back to the best price every 15 minutes
CHASE_MAX_S = 4 * 3600           # and the rest at once after 4 hours
MIN_USD = 10.
WINDOW_S = 86280                 # the range buy rests until 2 minutes before the next window (livebot: GTD w + 86400 - 120)


class Runner:
    def __init__(self, name, sim, signals, bars, planner=None, model=None, journal=None, quiet=True, rng_on=True):
        self.name = name; self.sim = sim; self.sig = signals; self.B = bars; self.P = planner; self.model = model; self.J = journal
        self.plan_on = name[:2] in ('V3', 'V4') and planner is not None; self.rng_on = rng_on and self.plan_on
        self.q = []; self.n = 0; self.jobs = {}; self.lots = {}; self.daily = []; self.dec = []; self.viol = []; self.stats = dict(decisions={}, chosen={})
        self.opt_pnl = []                                                       # (time, realized result) of optional trades, for the drawdown guard
        self.cfg = (planner.cfg if planner is not None else SC.DEFAULTS)

    # -------------------------------------------------------------- the schedule
    def at(self, t, kind, **kw):
        self.n += 1; heapq.heappush(self.q, (float(t), self.n, kind, kw))

    def _id(self):
        self._gen = getattr(self, '_gen', 0) + 1; return self._gen

    def _stale(self, cur, gid):
        """An event scheduled for an earlier job or lot of the same name (C13 deviation 7: such an event acted on the newer one, e.g. the
        6-hour check of the previous range buy deleted the record of the next one and its BTC was never sold). Ignored, and counted."""
        if gid is not None and (cur is None or cur.get('id') != gid):
            self.stats['stale_events'] = self.stats.get('stale_events', 0) + 1; return True
        return False

    def mid(self): return self.sim.quote()['mid']

    def equity(self): return self.sim.value()

    def state(self):
        lots = [dict(sleeve=l['sleeve'], qty=round(l['qty'], 8), avg=round(l['avg'], 2), tp=l.get('tp'), stop=l.get('stop'), exit_t=l.get('exit_t')) for l in self.lots.values() if l['qty'] > 0]
        return SC.State.of_sim(self.sim, lots)

    def ctx(self, **kw):
        t = self.sim.now; i0 = self.B.idx_at(t) if self.B is not None else -1; q = self.sim.quote()
        out = dict(t=t, bars=self.B, i0=i0, quote=q, state=self.state(), fill=self.sim.fill, model=self.model); out.update(kw); return out

    def record(self, rec):
        k = rec['kind']; self.stats['decisions'][k] = self.stats['decisions'].get(k, 0) + 1
        c = f"{k}:{rec['decision']['name']}"; self.stats['chosen'][c] = self.stats['chosen'].get(c, 0) + 1
        pp = rec['state'].get('potential_pct')
        lim = float(self.cfg['risk']['max_potential_pct'])
        if pp is not None and pp > lim + .5: self.viol.append(dict(t=rec['t'], k='potential', v=pp))
        self.dec.append(dict(t=rec['t'], kind=k, name=rec['decision']['name'], ev={a['name']: a['ev'] for a in rec.get('actions') or []},
                             probs=(rec.get('forecast') or {}).get('probs'), th=(rec.get('forecast') or {}).get('thresholds'), steps=(rec.get('forecast') or {}).get('steps'),
                             i0=(rec.get('forecast') or {}).get('i0'), ref=(rec.get('forecast') or {}).get('ref'), fragile=rec['decision'].get('fragile'),
                             safe=bool(rec.get('safe_mode')), no_prob=bool(rec.get('no_prob'))))
        if self.J is not None: self.J.add(rec)

    # -------------------------------------------------------------- the core
    def on_core(self, target, day, retry_until=None):
        if retry_until is None: self.core_day = day
        elif day != getattr(self, 'core_day', None): return                # a newer decision came meanwhile
        old = self.jobs.get('core')
        if old: self._end_job(old, 'יעד חדש')
        eq = self.equity(); px = self.mid()
        if eq <= 0 or target is None or not math.isfinite(target): return
        want = float(target) * eq / px; have = self.sim.sleeve.get('core', 0.); d = want - have
        if d < 0 and have * px < MIN_USD: return
        if abs(d) * px < MIN_USD:
            if abs(d) * px < .5 * MIN_USD:
                # livebot (8.0): a gap under half the minimum is kept and looked at again every hour (price and value move)
                ru = retry_until or (self.sim.now + 86400 - 900)
                if self.sim.now + 3600 < ru: self.at(self.sim.now + 3600, 'core', target=target, day=day, retry_until=ru)
                return
            q_ = MIN_USD * 1.02 / px; d = q_ if d > 0 else -min(q_, have)  # livebot (8.0): from half the minimum, one order of the minimum size
        if d < 0: d = -min(-d, have)
        mode = 'chase'
        if self.plan_on or self.name == 'V2':
            rec = self.P.decide('core', self.ctx(delta_btc=d, target_pct=float(target) * 100, target_btc=want, model=self.model if self.plan_on else 'F1'))
            if self.plan_on:                                   # V2 only records: its money must stay V1's
                mode = rec['decision']['name'] if rec['decision']['name'] != 'wait' else 'chase'
                if rec['decision']['name'] == 'wait' and rec.get('safe_mode'): mode = 'wait'
            self.record(rec)
        if mode == 'wait':
            # the safe mode waits and asks again, as livebot keeps the core pending and retries every step (9.9.6 review: the day was lost)
            ru = retry_until or (self.sim.now + 86400 - 900)
            if self.sim.now + 300 < ru: self.at(self.sim.now + 300, 'core', target=target, day=day, retry_until=ru)
            return
        self._start_job('core', 'buy' if d > 0 else 'sell', abs(d), mode, 'core')

    def _start_job(self, key, side, qty, mode, sleeve, deadline_s=CHASE_MAX_S, level=None):
        t = self.sim.now; J = dict(key=key, id=self._id(), side=side, qty=float(qty), mode=mode, sleeve=sleeve, start=t, deadline=t + deadline_s, oid=None, done=0., level=level, state='run')
        self.jobs[key] = J; jid = J['id']
        if mode == 'now': self._send(J, 'market', None, J['qty'])
        elif mode == 'split': self._send(J, 'market', None, J['qty'] / 2); J['half'] = True; self._send(J, 'limit', None, J['qty'] / 2)   # (review: 1.5 x before)
        elif mode == 'deadline': self.at(J['deadline'], 'job_deadline', key=key, jid=jid)
        elif mode.startswith('deep'):
            k = float(mode[4:]); sg = (SPX.sig_ref_at(self.B, self.B.idx_at(t)) or 0.) * math.sqrt(self.P.cfg['core']['deadline_s'] / SPX.STEP_S)
            J['level'] = self.mid() * math.exp(-k * sg if side == 'buy' else k * sg); self._send(J, 'limit', J['level'])
        else: self._send(J, 'limit', None)                               # chase: the best price, moved every 15 minutes
        if mode != 'deadline': self.at(J['deadline'], 'job_deadline', key=key, jid=jid)
        if mode in ('chase', 'split'): self.at(t + CHASE_S, 'job_reprice', key=key, jid=jid)

    def _left(self, J):
        filled = sum(o.filled for o in J.get('orders', []))
        return max(J['qty'] - filled, 0.)

    def _send(self, J, kind, price, qty=None):
        """One order of a job, for what is left of it. A buy is capped by the free cash (cash less what other open buys reserve).
        price: the limit (None = the best price now); a market order has no price."""
        if kind == 'market': price = None
        if self.sim.book.unresolved(J['key']): return None                  # an order whose state the exchange has not confirmed: no replacement yet
        left = self._left(J) if qty is None else min(qty, self._left(J))
        q = self.sim.quote(); px = price if price is not None else (q['bid'] if J['side'] == 'buy' else q['ask'])
        if J['side'] == 'buy':
            free = self.sim.cash - sum(o.open_qty * (o.price or 0.) * 1.003 for o in self.sim.book.live() if o.side == 'buy')
            left = min(left, max(free, 0.) / (px * (1 + max(self.sim.fill.fm, self.sim.fill.ft) + self.sim.fill.taker_cost())))
        else: left = min(left, self.sim.sleeve.get(J['sleeve'], 0.))
        if left * px < MIN_USD * .5: return None
        o = self.sim.place(J['side'], left, None if kind == 'market' else px, kind=kind, tif='IOC' if kind == 'market' else 'GTC', role=J['key'], plan=J['key'], sleeve=J['sleeve'])
        J.setdefault('orders', []).append(o); J['oid'] = o.cid; return o

    def on_job_reprice(self, key, jid=None):
        J = self.jobs.get(key)
        if self._stale(J, jid) or not J: return
        if J['state'] != 'run':                     # a replacement is on the way: the chase goes on after it (before, the chase stopped here)
            gap_ = CHASE_S * (1 if J.get('reprices', 0) < 6 else 4)
            if J['state'] == 'replacing' and self.sim.now + gap_ < J['deadline']: self.at(self.sim.now + gap_, 'job_reprice', key=key, jid=J['id'])
            return
        o = self.sim.book.orders.get(J['oid'] or '')
        q = self.sim.quote(); best = q['bid'] if J['side'] == 'buy' else q['ask']
        if o is not None and not o.final and o.kind == 'limit':
            at_best = (J['side'] == 'buy' and o.price >= best * (1 - 1e-9)) or (J['side'] == 'sell' and o.price <= best * (1 + 1e-9))
            if not at_best:
                self.sim.cancel(o.cid); J['state'] = 'replacing'; J['reprices'] = J.get('reprices', 0) + 1; self.at(o.cancel_eff_t + 1, 'job_verified', key=key, then='limit', jid=J['id'])
        elif (o is None or o.final) and self._left(J) * self.mid() >= MIN_USD * .5 and self.sim.now < J['deadline']:
            self._send(J, 'limit', None)
        gap_ = CHASE_S * (1 if J.get('reprices', 0) < 6 else 4)                # livebot: after 6 re-prices, every hour
        if self.sim.now + gap_ < J['deadline']: self.at(self.sim.now + gap_, 'job_reprice', key=key, jid=J['id'])

    def on_job_verified(self, key, then, jid=None):
        """The replacement is sent only once the old order is final at the exchange (its filled quantity is then known)."""
        J = self.jobs.get(key)
        if self._stale(J, jid) or not J: return
        o = self.sim.book.orders.get(J['oid'] or '')
        if o is not None and not o.final: self.at(self.sim.now + 30, 'job_verified', key=key, then=then, jid=J['id']); return
        J['state'] = 'run'
        if self._left(J) * self.mid() < MIN_USD * .5: self._end_job(J, 'מולא'); return
        if then == 'market': self._send(J, 'market', None)
        elif self.sim.now < J['deadline']: self._send(J, 'limit', None if not J['mode'].startswith('deep') else J['level'])

    def on_job_deadline(self, key, jid=None):
        J = self.jobs.get(key)
        if self._stale(J, jid) or not J or J['state'] == 'end': return
        o = self.sim.book.orders.get(J['oid'] or '')
        if o is not None and not o.final:
            self.sim.cancel(o.cid); J['state'] = 'replacing'; self.at(o.cancel_eff_t + 1, 'job_verified', key=key, then='market', jid=J['id'])
        elif self._left(J) * self.mid() >= MIN_USD * .5: self._send(J, 'market', None)
        self.at(self.sim.now + 3600, 'job_close', key=key, jid=J['id'])

    def on_job_close(self, key, jid=None):
        J = self.jobs.get(key)
        if self._stale(J, jid): return
        if J and all(o.final for o in J.get('orders', [])): J['state'] = 'end'; self.jobs.pop(key, None)

    def _end_job(self, J, why):
        for o in J.get('orders', []):
            if not o.final: self.sim.cancel(o.cid)
        J['state'] = 'end'; self.jobs.pop(J['key'], None)

    # -------------------------------------------------------------- V7's range buy
    def on_bid(self, level, frac, hold_days, w_ts=None, retry=False):
        """V7's range buy of a window (w_ts = the time of V7's bar; the order rests until 2 minutes before the next window, as livebot's GTD).
        While the previous lot is still being sold, it waits and is placed as soon as that lot is flat (livebot goes idle when its exit
        ends, then places the window's buy; 9.9.6 review: dropped here before)."""
        t = self.sim.now; w_ts = float(w_ts if w_ts is not None else t); end = w_ts + WINDOW_S
        if t >= end - 120: return
        if any(l['sleeve'] == 'bid' and l['qty'] > 0 for l in self.lots.values()) or 'bid' in self.jobs or 'bid_exit' in self.jobs:
            self.at(t + 60, 'bid', level=level, frac=frac, hold_days=hold_days, w_ts=w_ts, retry=True); return
        eq = self.equity(); free = self.sim.cash - sum(o.open_qty * (o.price or 0.) for o in self.sim.book.live() if o.side == 'buy')
        usd = min(float(frac) * eq, max(free, 0.) * .995)
        if usd < MIN_USD: return
        v = dict(name='v7', plan=dict(tp_rel=None, sl_rel=None, entry=level))
        if self.plan_on or self.name == 'V2':
            rec = self.P.decide('bid', self.ctx(level=level, usd=usd, window_s=end - t, hold_days=int(hold_days), model=self.model if self.plan_on else 'F1'))
            self.record(rec)
            if self.plan_on:
                v = dict(name=rec['decision']['name'], plan=rec['decision']['plan'])
                if v['name'] in ('skip', 'wait') and rec.get('safe_mode'):          # the safe mode waits inside the window, like livebot's pause retry
                    self.at(t + 300, 'bid', level=level, frac=frac, hold_days=hold_days, w_ts=w_ts, retry=True); return
        if v['name'] == 'skip' or v['name'] == 'wait': return
        # V7's own buy is placed at V7's level exactly (the record rounds it to the cent; 9.9.6 smoke test: the kept buy then differed from V1's)
        lv = float(level) if v['name'] == 'v7' else float(v['plan'].get('entry') or level); qty = usd / (lv * 1.0026)
        o = self.sim.place('buy', qty, lv, tif='GTD', expire_t=end, role='bid_entry', plan='bid', sleeve='bid')
        self.jobs['bid'] = dict(key='bid', id=self._id(), entry=o, t=t, hold_end=w_ts + 86400 * int(hold_days), variant=v['name'], tp_rel=v['plan'].get('tp_rel'), sl_rel=v['plan'].get('sl_rel'),
                                ref=self.mid(), state='resting')
        self.at(end + 1, 'bid_window_end', jid=self.jobs['bid']['id'])

    def on_bid_window_end(self, jid=None):
        J = self.jobs.get('bid')
        if self._stale(J, jid) or not J or J['state'] != 'resting': return
        o = J['entry']
        if not o.final:                                                         # the exchange expires it; the bot checks it is closed
            self.at(self.sim.now + 60, 'bid_window_end', jid=J['id']); return
        self._bid_filled(J)

    def _bid_filled(self, J):
        o = J['entry']; q = o.filled
        if q * (o.avg or o.price) < MIN_USD * .5:
            self.jobs.pop('bid', None); return
        J['state'] = 'holding'; lot = dict(id=self._id(), sleeve='bid', qty=q, avg=o.avg or o.price, t=self.sim.now, exit_t=J['hold_end'], orders=[])
        if J.get('tp_rel') is not None:
            tp = lot['avg'] * math.exp(J['tp_rel']); lot['tp'] = tp; lot['orders'].append(self.sim.place('sell', q, tp, role='bid_tp', plan='bid', sleeve='bid'))
        if J.get('sl_rel') is not None:
            sp = lot['avg'] * math.exp(J['sl_rel']); lot['stop'] = sp; so = self.sim.place('sell', q, None, kind='stop', stop=sp, role='bid_stop', plan='bid', sleeve='bid'); lot['orders'].append(so)
            if J.get('tp_rel') is not None: self.sim.pair(lot['orders'][0].cid, so.cid)
        self.lots['bid'] = lot; self.at(max(J['hold_end'], self.sim.now + 1), 'lot_exit', key='bid', lid=lot['id'])

    def on_lot_exit(self, key, lid=None):
        lot = self.lots.get(key)
        if self._stale(lot, lid): return
        if not lot or lot['qty'] <= 0: self._lot_done(key); return
        for o in lot['orders']:
            if not o.final: self.sim.cancel(o.cid)
        held = self.sim.sleeve.get(lot['sleeve'], 0.)
        if held * self.mid() < MIN_USD * .5: self._lot_done(key); return
        # the existing bot sells a held range buy the same way as the core (chase, then at once after 4 hours); the planner sells at once
        mode = 'now' if (self.plan_on and lot['sleeve'] == 'range') else 'chase'
        self._start_job(key + '_exit', 'sell', held, mode, lot['sleeve'])
        self.at(self.sim.now + CHASE_MAX_S + 7200, 'lot_closed', key=key, lid=lot['id'])

    def on_lot_closed(self, key, lid=None):
        lot = self.lots.get(key)
        if self._stale(lot, lid) or lot is None: return
        if self.sim.sleeve.get(lot['sleeve'], 0.) * self.mid() >= MIN_USD * .5 and (key + '_exit') in self.jobs:
            self.at(self.sim.now + 3600, 'lot_closed', key=key, lid=lot.get('id')); return
        self._lot_done(key)

    def _lot_done(self, key):
        lot = self.lots.pop(key, None)
        if key == 'bid' or (lot and lot['sleeve'] == 'bid'): self.jobs.pop('bid', None)
        if key == 'range' or (lot and lot['sleeve'] == 'range'):
            R = self.jobs.pop('range', None)
            if R is not None and 'pnl' not in R: self._range_pnl(R)       # every range trade's result is recorded (C13 deviation 8: this path skipped it)

    # -------------------------------------------------------------- the planner's range trades
    def on_range(self):
        if not self.rng_on: return
        self.at(self.sim.now + float(self.cfg['rng']['every_s']), 'range')
        if 'range' in self.jobs or any(l['sleeve'] == 'range' and l['qty'] > 0 for l in self.lots.values()): return
        R = self.cfg['risk']; t = self.sim.now; lost = sum(p for t_, p in self.opt_pnl if t_ >= t - 30 * 86400)
        if lost < -float(R['dd_stop_pct']) / 100. * self.equity(): return            # R3: no new optional entry after a 30-day loss beyond the limit
        rec = self.P.decide('range', self.ctx()); self.record(rec)
        if rec['decision']['name'] == 'wait' or not rec['decision']['orders']: return
        od = rec['decision']['orders'][0]; pl = rec['decision']['plan']
        self.range_plan(float(od['price']), float(od['qty']), pl['tp'], pl['stop'], float(od['expire_t']), t + float(self.cfg['rng']['horizon_s']))

    def range_plan(self, entry, qty, tp, stop, expire_t, end_t):
        """A range trade's plan: a buy limit at entry until expire_t; cancelled if the target comes first or the range breaks first; after a
        fill, a target and a stop (one cancels the other) on the quantity really bought, and a time exit at end_t."""
        t = self.sim.now; o = self.sim.place('buy', float(qty), float(entry), tif='GTD', expire_t=float(expire_t), role='range_entry', plan='range', sleeve='range')
        self.jobs['range'] = dict(key='range', id=self._id(), entry=o, t=t, tp=float(tp), stop=float(stop), end=float(end_t), state='resting', cash0=self.sim.cash, fees0=self.sim.fees)
        self.at(float(expire_t) + 1, 'range_entry_end', jid=self.jobs['range']['id']); return o

    def on_fills(self, evs):
        """An order of a plan changed: a range entry or a range buy that is now completely filled starts its exits at once; a range trade
        whose position is flat again (its target or its exit filled) ends at once, so the next decision starts from the real state."""
        R = self.jobs.get('range')
        if R and R['state'] == 'resting' and R['entry'].status == 'filled': self.on_range_entry_end()
        R = self.jobs.get('range'); lot = self.lots.get('range')
        if R and R['state'] in ('holding', 'exiting') and self.sim.sleeve.get('range', 0.) * max(self.mid(), 1e-9) < MIN_USD * .5:
            ex = self.jobs.get('range_exit'); orders = (lot or {}).get('orders', []) + ((ex or {}).get('orders') or [])
            if all(o.final for o in orders):
                for o in orders: o.final or self.sim.cancel(o.cid)
                self._range_pnl(R); self.jobs.pop('range', None); self.lots.pop('range', None); self.jobs.pop('range_exit', None)
        B = self.jobs.get('bid')
        if B and B['state'] == 'resting' and B['entry'].status == 'filled': self._bid_filled(B)
        X = self.jobs.get('bid_exit')
        if X and all(o.final for o in X.get('orders', [])) and self.sim.sleeve.get('bid', 0.) * max(self.mid(), 1e-9) < MIN_USD * .5:
            self.jobs.pop('bid_exit', None); self._lot_done('bid')                # the lot is sold: the range buy part is free again at once

    def watch_levels(self):
        """The levels whose crossing makes the plan decide again: a range trade's target and stop before its entry filled (the target first:
        cancel the entry; the range broke: cancel it), and the stop of a range buy that is still filling (cancel the rest, then the plan
        for the fall runs on what was really bought)."""
        up, dn = None, None
        R = self.jobs.get('range')
        if R and R['state'] == 'resting': up, dn = R['tp'], R['stop']
        B = self.jobs.get('bid')
        if B and B['state'] == 'resting' and B.get('sl_rel') is not None and B['entry'].filled > 0:
            sp = (B['entry'].avg or B['entry'].price) * math.exp(B['sl_rel']); dn = sp if dn is None else max(dn, sp)
        return up, dn

    def on_watch(self, ev):
        R = self.jobs.get('range')
        if R and R['state'] == 'resting':
            if ev['hi'] >= R['tp'] or ev['lo'] <= R['stop']:
                o = R['entry']
                if not o.final: self.sim.cancel(o.cid)
                R['state'] = 'cancelling'; R['why'] = 'target_before_entry' if ev['hi'] >= R['tp'] else 'range_broke'
                self.at((o.cancel_eff_t or self.sim.now) + 1, 'range_entry_end', jid=R['id'])
        B = self.jobs.get('bid')
        if B and B['state'] == 'resting' and B.get('sl_rel') is not None and B['entry'].filled > 0:
            sp = (B['entry'].avg or B['entry'].price) * math.exp(B['sl_rel'])
            if ev['lo'] <= sp:
                o = B['entry']
                if not o.final: self.sim.cancel(o.cid)
                B['state'] = 'cancelling'; self.at((o.cancel_eff_t or self.sim.now) + 1, 'bid_broken', jid=B['id'])

    def on_bid_broken(self, jid=None):
        """The level the range buy leaned on broke while it was filling: the rest is cancelled, the exchange confirms what was bought (also
        a part that filled while the cancel was on the way), and the plan for the fall sells that quantity."""
        B = self.jobs.get('bid')
        if self._stale(B, jid) or not B: return
        o = B['entry']
        if not o.final: self.at(self.sim.now + 30, 'bid_broken', jid=B['id']); return
        q = self.sim.sleeve.get('bid', 0.)
        if q * self.mid() >= MIN_USD * .5:
            lot = self.lots['bid'] = dict(id=self._id(), sleeve='bid', qty=q, avg=o.avg or o.price, t=self.sim.now, exit_t=self.sim.now, orders=[])
            self._start_job('bid_exit', 'sell', q, 'now', 'bid'); self.at(self.sim.now + 3600, 'lot_closed', key='bid', lid=lot['id'])
        else: self.jobs.pop('bid', None)

    def on_range_entry_end(self, jid=None):
        R = self.jobs.get('range')
        if self._stale(R, jid) or not R: return
        if R['state'] not in ('resting', 'cancelling'): return     # its exits are already set (C13 deviation 8: a fill before the expiry set them twice)
        o = R['entry']
        if not o.final: self.at(self.sim.now + 30, 'range_entry_end', jid=R['id']); return
        q = self.sim.sleeve.get('range', 0.)
        if q * (o.avg or o.price) < MIN_USD * .5: self._range_pnl(R); self.jobs.pop('range', None); return
        if R.get('why') == 'range_broke':                                      # filled in part before the break: the plan for the fall, on the real quantity
            R['state'] = 'exiting'; self._start_job('range_exit', 'sell', q, 'now', 'range'); self.at(self.sim.now + 3600, 'range_closed', jid=R['id']); return
        R['state'] = 'holding'; tpo = self.sim.place('sell', q, R['tp'], role='range_tp', plan='range', sleeve='range')
        so = self.sim.place('sell', q, None, kind='stop', stop=R['stop'], role='range_stop', plan='range', sleeve='range'); self.sim.pair(tpo.cid, so.cid)
        lot = self.lots['range'] = dict(id=self._id(), sleeve='range', qty=q, avg=o.avg or o.price, t=self.sim.now, exit_t=R['end'], tp=R['tp'], stop=R['stop'], orders=[tpo, so])
        self.at(max(R['end'], self.sim.now + 1), 'lot_exit', key='range', lid=lot['id']); self.at(max(R['end'], self.sim.now + 1) + CHASE_MAX_S + 7300, 'range_closed', jid=R['id'])

    def on_range_closed(self, jid=None):
        R = self.jobs.get('range')
        if self._stale(R, jid) or not R: return
        if self.sim.sleeve.get('range', 0.) * self.mid() >= MIN_USD * .5 and any(not o.final for l in [self.lots.get('range')] if l for o in l['orders']):
            self.at(self.sim.now + 3600, 'range_closed', jid=R['id']); return
        self._range_pnl(R); self.jobs.pop('range', None); self.lots.pop('range', None)

    def _range_pnl(self, R):
        tr = [x for x in self.sim.trades if x['sleeve'] == 'range' and x['t'] >= R['t']]
        pnl = sum((x['qty'] * x['px'] if x['side'] == 'sell' else -x['qty'] * x['px']) - x['fee'] for x in tr)
        if tr: self.opt_pnl.append((self.sim.now, pnl))
        R['pnl'] = pnl
        if pnl < -1.5 * float(self.cfg['risk']['loss_budget_pct']) / 100. * self.equity(): self.viol.append(dict(t=self.sim.now, k='loss_budget', v=pnl))

    # -------------------------------------------------------------- the loop
    def run(self, t0, t1, progress=None):
        for t_, tg, day in self.sig['core']:
            if t0 <= t_ < t1: self.at(t_, 'core', target=tg, day=day)
        for t_, lv, fr, hd in self.sig['bids']:
            if t0 <= t_ < t1: self.at(t_ + 1, 'bid', level=lv, frac=fr, hold_days=hd, w_ts=t_ - 180)      # t_ = V7's bar + its minute + the 2 minutes of the executor
        if not self.daily: self.daily.append((int(t0), self.sim.value()))      # the start is a mark (the base of the first period)
        d = (int(t0) // 86400 + 1) * 86400
        while d < t1: self.at(d, 'mark'); d += 86400
        if self.rng_on: self.at(t0 + 3 * 3600 + 420, 'range')
        tic = time.time(); last = [0.]
        def prog(t):
            if progress and time.time() - last[0] > 60: last[0] = time.time(); progress(self.name, t, time.time() - tic)
        self.advance(t1, prog)
        self.sim.run_until(t1); self.t_end = t1                 # every version is valued at the same moment
        if not self.daily or self.daily[-1][0] < int(t1): self.daily.append((int(t1), self.sim.value()))       # the run's end is a mark too
        return self.result()

    def advance(self, T, prog=None):
        """Run the market and every scheduled step up to time T (also used by the tests and the live paper run)."""
        while self.q and self.q[0][0] < T:
            t, _, kind, kw = heapq.heappop(self.q); self.step_to(t)
            if kind == 'mark': self.daily.append((int(t), self.sim.value())); continue
            getattr(self, 'on_' + kind)(**kw)
            if prog: prog(t)
        self.step_to(T)

    def step_to(self, t):
        """The market up to t; after every candle that filled, ended or triggered an order of a plan, and after every crossing of a watched
        level, the plans react at once (the next candle already sees their new orders)."""
        while True:
            self.on_fills([])                                   # messages that came in between (inject), not from candles
            up, dn = self.watch_levels()
            evs = self.sim.run_until(t, up, dn, stop_on_fill=True)
            self.on_fills(evs)
            w = [e for e in evs if e['kind'] == 'watch']
            if w: self.on_watch(w[-1]); continue
            if self.sim.now >= t or self.sim.j >= len(self.sim.t): break

    def result(self):
        tr = self.sim.trades; book = self.sim.book.orders.values()
        lim = [o for o in book if o.kind == 'limit']; fin = [o for o in lim if o.final]
        part = [o for o in fin if 0 < o.filled < o.qty - 1e-12]
        return dict(name=self.name, daily=self.daily, trades=len(tr), fees=round(self.sim.fees, 4), final=self.sim.value(), limit_orders=len(lim),
                    fill_rate=round(sum(1 for o in fin if o.filled > 0) / len(fin), 4) if fin else None, partial_rate=round(len(part) / len(fin), 4) if fin else None,
                    flags=dict(self.sim.flags), decisions=self.stats, violations=self.viol, dec=self.dec, opt_pnl=self.opt_pnl,
                    by_role={r: round(sum((x['qty'] * x['px'] if x['side'] == 'sell' else -x['qty'] * x['px']) - x['fee'] for x in tr if x['role'].startswith(r)), 4) for r in ('core', 'bid', 'range')},
                    trade_list=[dict(t=x['t'], side=x['side'], qty=x['qty'], px=x['px'], fee=x['fee'], role=x['role'], sleeve=x['sleeve'], kind=x['kind'], trigger_px=x.get('trigger_px')) for x in tr],
                    order_list=[dict(t=o.t, role=o.role, kind=o.kind, side=o.side, qty=o.qty, price=o.price, filled=o.filled, status=o.status, flags=list(o.flags)) for o in book])
