"""9.9.6: the scenario planner. Before a trading decision it builds a plan for a rise, a fall and a range, checks what each one does to
the position and the open orders (including a reversal after the bot acted), compares the possible actions on the same price paths and
chooses the one that keeps the risk limits with the best expected result after costs and fill odds. Every decision, waiting included, is
one journal record from which the whole decision can be rebuilt.

What it decides, and what it never decides:
  core     HOW and WHEN the core moves to V7's target (at once, a limit at the best price moved every 15 minutes, a deeper limit, half now,
           or at the deadline), never the target itself: V7 sets the core exposure (its tests), the planner only executes it, and it
           never puts a stop on the core (R7: cutting the core in a fall cost more than it saved). Done by the deadline in every case.
  bid      V7's range buy: V7 gives the level, the size, the window and the holding days; the planner compares V7's own order with skipping
           it, a nearer or a deeper level, and exits after the fill (a target back to the placement price, with or without a stop).
  range    trading a range with the free cash (a buy limit at the range's low, a target, a stop, an expiry), inside its own budget; only when
           the expected result is positive under the base, the stressed AND the pessimistic fill assumptions.
  manage   a lot that is already held (range buy or range trade), when the price crosses a level of its plan, an order changes or the plan
           expires: hold with the plan, exit now, sell half now, or a target for half. The entry price is never a reason by itself.

Rules fixed in advance (also in the pre-registration of C13):
  R1  an optional entry (range trade, a range-buy variant other than V7's own) needs a positive expected result under the base costs,
      under the stress (fees x1.2, spread and slippage x3, latency x3, pessimistic fill) and under the pessimistic fill alone;
  R2  when the best action under the base and under the stress differ, the one with the smaller exposure is taken (the "fragile" mark);
  R3  limits: potential exposure (BTC held + every open buy + the new order) <= max_potential_pct of the account; an optional trade's 5%
      worst result >= -loss_budget_pct of the account; no new optional entry while the optional trades lost more than dd_stop_pct in the
      last 30 days; the free cash never below min_free_usd;
  R4  stale, missing or conflicting data: safe mode, no new exposure (cancel optional buys, keep exits; the core waits as it does today);
      no probability (too few past windows, no volatility): the existing rule is used for what must be done (the core, V7's own range
      buy as it is) and nothing optional; both are written in the record and on the page;
  R5  the core's choice is the lowest expected cost; when the stress ranks another action first, R2 applies.
Nothing here sends an order: it returns instructions; the executor (livebot.py, or the simulator) carries them out."""
import json, math, os, time, hashlib
import numpy as np
import scenpaths as SPX
import scensim as SSM

VERSION = 'planner-1'
DEFAULTS = dict(
    paths=1000, k_sigma=SPX.K_SIGMA, model='F1',
    risk=dict(max_potential_pct=100., loss_budget_pct=1., dd_stop_pct=3., min_free_usd=0., optional_budget_pct=10.),
    core=dict(deadline_s=4 * 3600, deep_k=(.25, .5), reprice_s=900, min_gain_bp=2., mode='keep_existing'),
    robust=dict(z=2.), safe_flags=('stale', 'missing', 'conflict'),
    bid=dict(variants=('v7', 'skip', 'near', 'deep', 'tp', 'tp_sl'), mode='keep_v7'),
    rng=dict(every_s=4 * 3600, horizon_s=86400, entry_expiry_s=12 * 3600, min_width_x=3., stop_k=.5),
    manage=dict(actions=('hold', 'exit', 'reduce', 'tp_half')))
KIND_HE = {'core': 'ליבה', 'bid': 'קניית טווח', 'range': 'מסחר בטווח', 'manage': 'ניהול מנה'}


def _merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items(): out[k] = _merge(a[k], v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return out


def _r(x, n=2):
    try: return None if x is None or not math.isfinite(float(x)) else round(float(x), n)
    except Exception: return None


class State:
    """The account as known before a decision: cash (total and reserved by open buys), BTC by part of the account, the cost basis of
    each lot, every open order with what it filled and what is still open."""

    def __init__(self, cash, btc, px, sleeves=None, lots=None, orders=None, equity=None):
        self.cash = float(cash); self.btc = float(btc); self.px = float(px); self.sleeves = dict(sleeves or {'core': float(btc)})
        self.lots = list(lots or []); self.orders = list(orders or [])          # orders: Order.view() dicts
        self.reserved = sum(float(o.get('open') or 0.) * float(o.get('price') or 0.) for o in self.orders if o.get('side') == 'buy')
        self.equity = float(equity) if equity is not None else self.cash + self.btc * self.px

    @property
    def free(self): return max(self.cash - self.reserved, 0.)

    def potential_pct(self, add_usd=0.):
        e = self.equity
        return 100. * (self.btc * self.px + self.reserved + max(add_usd, 0.)) / e if e > 0 else 0.

    def view(self):
        return dict(cash=_r(self.cash), reserved_usd=_r(self.reserved), free_usd=_r(self.free), btc=_r(self.btc, 8), by_sleeve={k: _r(v, 8) for k, v in self.sleeves.items()},
                    lots=self.lots, open_orders=self.orders, equity=_r(self.equity), exposure_pct=_r(100. * self.btc * self.px / self.equity if self.equity > 0 else 0., 1),
                    potential_pct=_r(self.potential_pct(), 1))

    @classmethod
    def of_sim(cls, sim, lots=None):
        q = sim.quote(); return cls(sim.cash, sim.btc, q['mid'], dict(sim.sleeve), lots, [o.view() for o in sim.book.live()])


class Planner:
    def __init__(self, cfg=None):
        self.cfg = _merge(DEFAULTS, cfg or {})

    # ------------------------------------------------------------ the parts
    def forecast(self, bars, i0, n, t, mid=None, model=None, salt=0, ref=None):
        model = model or self.cfg['model']
        ps = SPX.make(model, bars, i0, n, N=int(self.cfg['paths']), seed=SPX.seed_of(t, salt), now=t, quote_mid=mid, ref=ref if ref is not None else mid)
        sm = SPX.summarize(ps, self.cfg['k_sigma']); sm['digest'] = ps.digest(bars); sm['made_t'] = int(t); return ps, sm

    def _scen(self, sm, kind, side, plan, name=None):
        """The three scenarios of this decision: when each one counts as started (activation), what ends this plan's logic (invalidation),
        what happens to the open orders and to the position, and the exposure left after it. The text follows the action chosen (name)."""
        th = sm.get('thresholds') or {}; p = sm.get('probs') or {}; up, dn = th.get('up'), th.get('down'); V = sm.get('valid_until')
        def sc(nm, act, inv, orders, position, expo):
            return dict(name=nm, he=SPX.STATE_HE[nm], p=p.get(nm) if p else None, activation=act, invalidation=inv, orders=orders, position=position,
                        exposure_after=expo, valid_until=V)
        tgt = plan.get('target_btc'); tx = plan.get('target_txt', '')
        if kind == 'core':
            buy = side > 0; a_up = f'המחיר מעל {up:,.0f} לפני שהפקודה התמלאה' if up else 'עלייה'; a_dn = f'המחיר מתחת ל-{dn:,.0f}' if dn else 'ירידה'
            inv_up = 'אין: היעד של V7 נקבע ליום'; inv_dn = 'אין: ירידה לא משנה את היעד היומי, ואין עצירה על הליבה (R7)'
            chase = 'הלימיט עובר למחיר הטוב כל 15 דקות (כל שעה אחרי 6 הזזות); אחרי 4 שעות השארית מבוצעת מיד'
            if name == 'wait':                                         # the safe mode
                o_ = 'אין פקודה: הליבה ממתינה לנתונים תקינים ושואלת שוב כל 5 דקות'
                return [sc('up', a_up, inv_up, o_, 'ללא שינוי עד שהנתונים תקינים', 'ללא שינוי'), sc('down', a_dn, inv_dn, o_, 'ללא שינוי עד שהנתונים תקינים', 'ללא שינוי'),
                        sc('range', 'המחיר נשאר בין הרמות', 'הנתונים תקינים שוב', o_, 'ללא שינוי עד שהנתונים תקינים', 'ללא שינוי')]
            if name == 'now': o_up = o_dn = o_rg = 'הכול מבוצע מיד במחיר השוק; לא נשארת פקודה פתוחה'
            elif name == 'deadline': o_up = o_dn = o_rg = 'אין פקודה עד המועד האחרון (4 שעות); אז הכול מבוצע מיד'
            elif name and name.startswith('deep'):
                o_up = 'הלימיט העמוק לא מתמלא; במועד האחרון השארית מבוצעת מיד' if buy else 'הלימיט העמוק מתמלא'
                o_dn = 'הלימיט העמוק מתמלא' if buy else 'הלימיט העמוק לא מתמלא; במועד האחרון השארית מבוצעת מיד'
                o_rg = 'הלימיט העמוק נשאר עד המועד האחרון; אז השארית מבוצעת מיד'
            else:                                                       # the chase (the existing rule) and the split (half now, the rest chased)
                pre = 'חצי מבוצע מיד; על החצי השני: ' if name == 'split' else ''
                o_up = pre + (chase if buy else 'הלימיט מתמלא; עד המועד האחרון הכול מבוצע')
                o_dn = pre + ('הלימיט מתמלא בזול יותר' if buy else chase)
                o_rg = pre + 'הלימיט נשאר במחיר הטוב ומתעדכן כל 15 דקות; במועד האחרון השארית מבוצעת מיד'
            return [sc('up', a_up, inv_up, o_up, 'ההחזקה מגיעה ליעד', tx), sc('down', a_dn, inv_dn, o_dn, 'ההחזקה מגיעה ליעד', tx),
                    sc('range', 'המחיר נשאר בין הרמות', 'סוף המועד האחרון', o_rg, 'ההחזקה מגיעה ליעד', tx)]
        if kind in ('bid', 'range') and name in ('wait', 'skip'):     # no order is placed: nothing to cancel, the position is not changed
            o_ = 'אין פקודה' + ('; ההחלטה הבאה בבדיקה הבאה (כל 4 שעות)' if kind == 'range' else '; החלון הבא הוא החלטה חדשה')
            return [sc('up', f'המחיר מעל {up:,.0f}' if up else 'עלייה', '—', o_, 'ללא שינוי', 'ללא שינוי'),
                    sc('down', f'המחיר מתחת ל-{dn:,.0f}' if dn else 'ירידה', '—', o_, 'ללא שינוי', 'ללא שינוי'),
                    sc('range', 'המחיר נשאר בין הרמות', '—', o_, 'ללא שינוי', 'ללא שינוי')]
        if kind in ('bid', 'range'):
            ent = plan.get('entry'); st = plan.get('stop'); tp = plan.get('tp'); q = plan.get('qty', 0.)
            return [sc('up', f'המחיר מעל {up:,.0f}' if up else 'עלייה', f'המחיר הגיע ליעד {tp:,.0f} לפני הכניסה: ביטול הכניסה' if tp else 'עלייה לפני הכניסה: הלימיט פג בסוף החלון',
                       'ביטול לימיט הכניסה שלא התמלא, ואימות הביטול', 'מנה שהתמלאה: מכירה ביעד' if tp else 'מנה שהתמלאה: יציאה בזמן שנקבע', f'עד {q:.6f} BTC, ואז 0'),
                    sc('down', f'המחיר מתחת ל-{dn:,.0f}' if dn else 'ירידה', f'המחיר שבר את {st:,.0f}' if st else 'אין עצירה: יציאה בזמן שנקבע (כמו V7)',
                       'ביטול שארית הכניסה, אימות מול הבורסה של מה שהתמלא', 'יציאה מיידית על הכמות שהתמלאה בפועל' if st else 'החזקה עד היציאה בזמן; קנייה נוספת רק בהחלטה חדשה',
                       'הכמות שהתמלאה בפועל, עד היציאה'),
                    sc('range', 'המחיר נשאר בין הרמות', 'סוף תוקף התוכנית', f'הלימיט נשאר ב-{ent:,.0f} עד התפוגה' if ent else 'הלימיט נשאר עד התפוגה',
                       'מכירה ביעד או בזמן', f'עד {q:.6f} BTC')]
        return [sc(nm, '', '', '', '', '') for nm in ('up', 'down', 'range')]

    def _check(self, kind, row, st, add_usd, optional):
        """R3. Returns the reasons the action breaks a limit (empty = allowed)."""
        R = self.cfg['risk']; why = []; e = st.equity
        if add_usd > 0 and st.potential_pct(add_usd) > float(R['max_potential_pct']) + 1e-6:
            why.append(f"חשיפה אפשרית {st.potential_pct(add_usd):.0f}% מעל {R['max_potential_pct']:.0f}% (כולל לימיטים פתוחים)")
        if optional and e > 0 and row['q05'] < -float(R['loss_budget_pct']) / 100. * e:
            why.append(f"התוצאה ב-5% הגרועים {row['q05']:,.2f}$ מעבר לתקציב ההפסד ({R['loss_budget_pct']}% מהחשבון)")
        if add_usd > 0 and row['cash_left'] < float(R['min_free_usd']) - 1e-6: why.append('המזומן הפנוי יורד מתחת למינימום')
        return why

    def _evaluate(self, ps, cands, st, fill, kind, optional_names=()):
        stress = fill.stressed(); pess = SSM.presets(fill.fm, fill.ft)['pessimistic']; pess.hs, pess.slip = fill.hs, max(fill.slip, pess.slip)
        rows = []
        for c in cands:
            ca, bt = st.cash, st.btc
            if c.get('pre'):                                   # a part sold at once (taker) before the rest of the program
                q_ = min(float(c['pre']), bt); ca = ca + q_ * ps.ref * (1 - fill.taker_cost()) * (1 - fill.ft); bt = bt - q_
            opt = c['name'] in optional_names
            b = SSM.evaluate(ps, c['prog'], fill, ca, bt, base=(st.cash, st.btc))
            if b is None: continue
            # R1 needs all three positive for an optional action: when the base is not, the stress and the pessimistic runs cannot change that
            s = SSM.evaluate(ps, c['prog'], stress, ca, bt, base=(st.cash, st.btc)) if (not opt or b['ev'] > 0) else dict(ev=None)
            pz = SSM.evaluate(ps, c['prog'], pess, ca, bt, base=(st.cash, st.btc)) if (opt and b['ev'] > 0 and (s.get('ev') or 0) > 0) else None
            row = dict(name=c['name'], he=c.get('he', c['name']), ev=_r(b['ev'], 4), ev_se=_r(b['ev_se'], 4), ev_stress=_r(s['ev'], 4), ev_pess=None if pz is None else _r(pz['ev'], 4),
                       p_full=_r(b['p_full'], 3), p_part=_r(b['p_part'], 3), p_none=_r(b['p_none'], 3), q05=_r(b['q05'], 4), worst_value=_r(b['worst_value'], 2),
                       max_exposure=_r(b['max_exposure'], 2), cash_left=_r(b['cash_left'], 2), p_tp=_r(b['p_tp'], 3), p_sl=_r(b['p_sl'], 3), p_time=_r(b['p_time'], 3),
                       p_ambiguous=_r(b['p_ambiguous'], 3), ev_if_filled=_r(b['ev_if_filled'], 4), ev_if_not=_r(b['ev_if_not'], 4), avg_fill=_r(b['avg_fill'], 2),
                       add_usd=_r(c.get('add_usd', 0.), 2), exposure_btc=c.get('exposure_btc'))
            row['limits'] = self._check(kind, row, st, float(c.get('add_usd') or 0.), c['name'] in optional_names); row['_d'] = b['_d']; row['_ds'] = s.get('_d')
            if c.get('record_only'): row['record_only'] = True; row['risk_fallback'] = bool(c.get('risk_fallback'))
            row['_notional'] = float(c.get('add_usd') or 0.) or float(c.get('notional') or 0.); rows.append(row)
        # every action against the existing one on the SAME paths (paired), base and stress: the margin R5 needs to leave the existing rule
        ex = next((r for r, c in zip(rows, cands) if c.get('existing')), None)
        for r in rows:
            if ex is None or r is ex:
                for k_ in ('vs_existing', 'vs_existing_se', 'vs_existing_stress', 'vs_existing_stress_se'): r[k_] = 0. if r is ex else None
                continue
            dd = r['_d'] - ex['_d']; r['vs_existing'] = _r(float(dd.mean()), 4); r['vs_existing_se'] = _r(float(dd.std() / math.sqrt(len(dd))), 4)
            if r['_ds'] is not None and ex['_ds'] is not None:
                ds = r['_ds'] - ex['_ds']; r['vs_existing_stress'] = _r(float(ds.mean()), 4); r['vs_existing_stress_se'] = _r(float(ds.std() / math.sqrt(len(ds))), 4)
            else: r['vs_existing_stress'] = r['vs_existing_stress_se'] = None
        for r in rows: r.pop('_d', None); r.pop('_ds', None)
        return rows

    def _choose(self, rows, required=False, optional_names=(), fallback='wait', min_gain=0.):
        """R1, R2, R3, R5. Returns (chosen row, runner-up row, reason, fragile)."""
        ok = [r for r in rows if not r['limits'] and not r.get('record_only')]; z = float(self.cfg['robust']['z'])
        if not ok:                                                  # the kept action breaks a limit: the risk fallback (skip) when it exists
            ok = [r for r in rows if r.get('risk_fallback') and not r['limits']]
        def allowed(r):
            if r['name'] in optional_names:                    # R1: clearly positive (z standard errors), and positive under the stress and the pessimistic fill
                if not ((r['ev'] or 0) - z * (r['ev_se'] or 0) > 0 and (r['ev_stress'] or 0) > 0 and (r['ev_pess'] or 0) > 0): return False
            if required and r.get('vs_existing') is not None and r['vs_existing'] != 0.:
                # R5 (PREREG section 5): a required decision leaves the existing rule only when the gain on the same paths is above 2 standard
                # errors in the base AND under the stress, and above 0.02% of the trade (9.9.6 review: the stress needed only a positive mean)
                vs_s = r.get('vs_existing_stress')
                return (r['vs_existing'] - z * (r['vs_existing_se'] or 0) > min_gain
                        and vs_s is not None and vs_s - z * (r.get('vs_existing_stress_se') or 0) > min_gain)
            return True
        ok = [r for r in ok if allowed(r)]
        if not ok:
            fb = next((r for r in rows if r['name'] == fallback), rows[0] if rows else None)
            return fb, None, 'אף פעולה לא עמדה בכללים; ' + ('הפעולה הקיימת' if required else 'המתנה'), False
        val = lambda x: -1e18 if x is None else float(x)                     # an expected result of exactly 0 (waiting) is a number, not missing
        by_b = sorted(ok, key=lambda r: -val(r['ev'])); by_s = sorted(ok, key=lambda r: -val(r['ev_stress']))
        best, best_s = by_b[0], by_s[0]; fragile = best['name'] != best_s['name']
        if fragile:
            pick = min((best, best_s), key=lambda r: (r['max_exposure'] or 0., -val(r['ev'])))
            why = f"הטובה בהנחות הבסיס ({best['he']}) והטובה בלחץ ({best_s['he']}) שונות; נבחרה זו עם החשיפה הקטנה יותר (R2)"
        else: pick = best; why = 'התוצאה הצפויה הגבוהה ביותר בהנחות הבסיס ובלחץ'
        rest = [r for r in by_b if r is not pick]; ru = rest[0] if rest else None
        return pick, ru, why, fragile

    # ------------------------------------------------------------ one decision
    def decide(self, kind, ctx):
        """ctx: t (seconds), bars (scenpaths.Bars up to now), i0 (last known bar), quote (bid/ask/mid), state (State), fill (FillModel),
        model ('F0'/'F1'), and per kind: core: delta_btc; bid: level, usd, window_s, hold_days; manage: lot (qty, avg, tp, stop, exit_t)."""
        t = float(ctx['t']); q = ctx['quote']; mid = float(q['mid']); st = ctx['state']; fill = ctx['fill']; model = ctx.get('model') or self.cfg['model']
        if kind == 'core': n = max(1, int(self.cfg['core']['deadline_s'] // SPX.STEP_S))
        elif kind == 'bid': n = int((float(ctx['window_s']) + 86400 * int(ctx['hold_days'])) // SPX.STEP_S)
        elif kind == 'range': n = int(self.cfg['rng']['horizon_s'] // SPX.STEP_S)
        else: n = max(12, int(max(float(ctx['lot'].get('exit_t') or 0) - t, 86400.) // SPX.STEP_S))
        salt = {'core': 11, 'bid': 12, 'range': 13, 'manage': 14}[kind]
        # the 'conflict' check compares the exchange's price with the candles: only when they are two sources (not in the simulator,
        # whose quote comes from the same candles: 9.9.6 review, there it fired on any 1% move inside two minutes)
        ps, sm = self.forecast(ctx['bars'], int(ctx['i0']), n, t, mid if q.get('src') != 'sim' else None, model, salt, ref=mid)
        qual = sm['quality']; safe = any(f.get('k') in tuple(self.cfg['safe_flags']) for f in (qual.get('flags') or [])); rec = dict(id=hashlib.sha256(f'{kind}|{t}|{model}|{st.equity:.4f}'.encode()).hexdigest()[:12], t=int(t), kind=kind, kind_he=KIND_HE[kind],
                                         planner=VERSION, model=model, version=ps.version, market=dict(mid=_r(mid), bid=_r(q.get('bid')), ask=_r(q.get('ask'))),
                                         quality=qual, state=st.view(), forecast=sm, assumptions=dict(fill=fill.view(), stress=fill.stressed().view(), paths=ps.N, seed=ps.seed))
        fn = getattr(self, '_c_' + kind); cands, plan, required, optional = fn(ctx, ps, sm, n, st, mid)
        if safe:
            keep = [c for c in cands if c.get('reduces') or c['name'] in ('wait', 'skip', 'hold', 'exit', 'reduce')]
            rec['safe_mode'] = 'מצב בטוח: ' + ' · '.join(f['why'] for f in qual['flags'] if f.get('k') in tuple(self.cfg['safe_flags']))
            if kind == 'core': return self._finish(rec, plan, [], dict(name='wait', he='המתנה'), None, 'מצב בטוח: הליבה ממתינה לנתונים תקינים (כמו היום)', False, sm, kind)
            cands = keep or [c for c in cands if c['name'] in ('wait', 'skip')]
        if sm.get('no_prob'):
            ex = next((c for c in cands if c.get('existing')), None)
            rec['no_prob'] = sm.get('why') or 'אין מספיק מידע להערכת הסתברות'
            ch = dict(name=ex['name'], he=ex['he']) if ex is not None and required else dict(name='wait', he='המתנה')
            return self._finish(rec, plan, [], ch, None, 'אין הסתברות תקפה: ' + ('הכלל הקיים' if required else 'בלי פעולה רשות'), False, sm, kind, cands)
        rows = self._evaluate(ps, cands, st, fill, kind, optional)
        # R5's 0.02% of the trade: the core's move, or the range buy's size (V7 against "do not place"; 9.9.6 review: it was 0 for the range buy)
        mg = float(self.cfg['core']['min_gain_bp']) / 1e4 * (abs(float(ctx.get('delta_btc') or 0.)) * mid if kind == 'core' else float(ctx.get('usd') or 0.) if kind == 'bid' else 0.)
        ch, ru, why, fragile = self._choose(rows, required, optional, fallback=next((c['name'] for c in cands if c.get('existing')), 'wait') if required else 'wait', min_gain=mg)
        return self._finish(rec, plan, rows, ch, ru, why, fragile, sm, kind, cands)

    def _finish(self, rec, plan, rows, ch, ru, why, fragile, sm, kind, cands=None):
        c = next((x for x in (cands or []) if x['name'] == ch['name']), None)
        plan = dict(plan, **(c.get('plan') or {})) if c else plan
        rec['scenarios'] = self._scen(sm, kind, plan.get('side', 1), plan, ch['name'])
        rec['actions'] = rows
        if ru is None and rows:
            # the runner-up of the record: the best other action even when it could not be chosen, with the reason (display only)
            oth = [r for r in rows if r['name'] != ch['name']]
            if oth: ru = max(oth, key=lambda r: -1e18 if r['ev'] is None else float(r['ev']))
        orders = (c or {}).get('orders') or []
        act = 'wait' if not orders else ('buy' if any(o['side'] == 'buy' for o in orders) else 'sell')
        th = sm.get('thresholds') or {}
        recheck = [dict(k='price_up', level=th.get('up'), why='המחיר חצה את רמת העלייה'), dict(k='price_down', level=th.get('down'), why='המחיר חצה את רמת הירידה'),
                   dict(k='order', why='מילוי, מילוי חלקי, ביטול, דחייה או תפוגה של פקודה'), dict(k='expiry', t=sm.get('valid_until'), why='סוף תוקף התוכנית'),
                   dict(k='data', why='הנתונים הפכו לא תקינים (מצב בטוח)')]
        rec['decision'] = dict(name=ch['name'], he=ch.get('he', ch['name']), action=act, action_he={'buy': 'קנה', 'sell': 'מכור', 'wait': 'המתן'}[act], orders=orders,
                               reason=why, runner_up=None if ru is None else dict(name=ru['name'], he=ru['he'], ev=ru['ev'], ev_stress=ru['ev_stress'],
                                                                                  why_not=('רישום בלבד: הכלל הקיים נשמר' if ru.get('record_only') else ' · '.join(ru['limits']) if ru.get('limits')
                                                                                           else 'תוצאה צפויה נמוכה יותר, או לא עמדה בכללים (R1, R5)')),
                               margin=None if ru is None or not rows else _r((next((r['ev'] for r in rows if r['name'] == ch['name']), 0) or 0) - (ru['ev'] or 0), 4),
                               fragile=bool(fragile), recheck=recheck, plan=plan)
        return rec

    # ------------------------------------------------------------ the candidates of each kind
    def _c_core(self, ctx, ps, sm, n, st, mid):
        d = float(ctx['delta_btc']); side = 1 if d > 0 else -1; Q = abs(d); C = self.cfg['core']; rep = max(1, int(C['reprice_s'] // SPX.STEP_S)); q = ctx['quote']
        sg = (ps.sig_ref or 0.) * math.sqrt(n); T1 = float(ctx['t']) + C['deadline_s']
        tgt_txt = f"{float(ctx.get('target_pct', 0)):.0f}% מהחשבון" if ctx.get('target_pct') is not None else ''
        plan = dict(side=side, qty=Q, deadline_t=T1, target_btc=ctx.get('target_btc'), target_txt=tgt_txt)
        def od(kind, price=None, qty=Q, role='core', tif='GTC', exp=None, extra=None):
            o = dict(side='buy' if side > 0 else 'sell', kind=kind, price=None if price is None else round(price, 2), qty=round(qty, 8), tif=tif, expire_t=exp, role=role,
                     cancel_if=[dict(k='deadline', t=T1, then='ביצוע מיידי של השארית')], on_partial='השארית נשארת עד המועד האחרון, ואז מבוצעת מיד', replace_if='כל 15 דקות למחיר הטוב')
            o.update(extra or {}); return o
        cands = [dict(name='now', he='מיידי', prog=SSM.program(side, Q, 1., mark_step=n), orders=[od('market', tif='IOC')], add_usd=Q * mid if side > 0 else 0.),
                 dict(name='chase', he='לימיט במחיר הטוב (הכלל הקיים)', existing=True, prog=SSM.program(side, Q, 0., 2, 0., rep, 1, n, 1, mark_step=n),
                      orders=[od('limit', q['bid'] if side > 0 else q['ask'], extra=dict(peg='best'))], add_usd=Q * mid if side > 0 else 0.),
                 dict(name='split', he='חצי מיידי, חצי לימיט', prog=SSM.program(side, Q, .5, 2, 0., rep, 1, n, 1, mark_step=n),
                      orders=[od('market', qty=Q / 2, tif='IOC'), od('limit', q['bid'] if side > 0 else q['ask'], qty=Q / 2, extra=dict(peg='best'))], add_usd=Q * mid if side > 0 else 0.),
                 dict(name='deadline', he='המתנה עד המועד האחרון', prog=SSM.program(side, Q, 0., 0, 0., rep, 1, n, 1, mark_step=n),
                      orders=[od('market', tif='IOC', extra=dict(not_before=T1))], add_usd=Q * mid if side > 0 else 0.)]
        for k in C['deep_k']:
            rel = -side * k * sg; px = mid * math.exp(rel)
            cands.append(dict(name=f'deep{k:g}', he=f'לימיט עמוק ({k:g} סטיות)', prog=SSM.program(side, Q, 0., 1, rel, rep, 1, n, 1, mark_step=n),
                              orders=[od('limit', px, exp=T1)], add_usd=Q * mid if side > 0 else 0.))
        if C.get('mode') == 'keep_existing':
            # planner-3 (C13 deviation 3): V7 moves its target at the end of a 5-day confirmation, inside a move; a model of unconditional paths
            # does not see that drift, and every other way of executing it cost money in 2016-2024 (waiting, deeper limits). The existing
            # chase is kept; the other ways are computed and written for the record only
            for c in cands:
                if not c.get('existing'): c['record_only'] = True
        return cands, plan, True, ()

    def _c_bid(self, ctx, ps, sm, n, st, mid):
        L = float(ctx['level']); usd = float(ctx['usd']); W = int(float(ctx['window_s']) // SPX.STEP_S); Nb = int(ctx['hold_days']); xs = Nb * 288
        bL = math.log(mid / L) if L > 0 else 0.; T0 = float(ctx['t']); out = []
        def mk(name, he, lv, tp=np.nan, sl=np.nan, existing=False):
            qty = usd / (lv * (1 + 0.0026)) if lv > 0 else 0.
            prog = SSM.program(1, qty, 0., 1, math.log(lv / mid), 3, 1, W, 0, tp, sl, xs, n)
            o = dict(side='buy', kind='limit', price=round(lv, 2), qty=round(qty, 8), tif='GTD', expire_t=T0 + float(ctx['window_s']), role='bid_entry',
                     cancel_if=[dict(k='expiry', t=T0 + float(ctx['window_s'])), dict(k='price_up', level=round(mid * math.exp(bL), 2) if tp == tp else None, then='ביטול: היעד הגיע לפני הכניסה')],
                     on_partial='מה שהתמלא נכנס לתוכנית היציאה; השארית מבוטלת אם התוכנית נשברה', replace_if=None,
                     after_fill=dict(tp=None if tp != tp else f'entry x {math.exp(tp):.4f}', stop=None if sl != sl else f'entry x {math.exp(sl):.4f}', time_exit_days=Nb))
            plan = dict(side=1, entry=round(lv, 2), qty=qty, tp=round(lv * math.exp(tp), 2) if tp == tp else None, stop=round(lv * math.exp(sl), 2) if sl == sl else None,
                        exit_days=Nb, tp_rel=None if tp != tp else tp, sl_rel=None if sl != sl else sl)
            out.append(dict(name=name, he=he, prog=prog, orders=[o], add_usd=usd, existing=existing, plan=plan))
        V = self.cfg['bid']['variants']
        if 'v7' in V: mk('v7', 'קניית הטווח של V7 כמו שהיא', L, existing=True)
        if 'skip' in V: out.append(dict(name='skip', he='לא להציב', prog=SSM.program(1, 0., mark_step=n), orders=[], add_usd=0., plan=dict(side=1, qty=0.)))
        if 'near' in V: mk('near', 'רמה קרובה יותר (חצי מהמרחק)', mid * math.exp(-bL / 2))
        if 'deep' in V: mk('deep', 'רמה עמוקה יותר (פי 1.5)', mid * math.exp(-1.5 * bL))
        if 'tp' in V: mk('tp', 'הרמה של V7 עם יעד לחזרה למחיר ההצבה', L, tp=bL)
        if 'tp_sl' in V: mk('tp_sl', 'הרמה של V7 עם יעד ועצירה סימטרית', L, tp=bL, sl=-bL)
        plan = dict(side=1, entry=round(L, 2), qty=usd / L if L else 0., exit_days=Nb)
        if self.cfg['bid'].get('mode') == 'keep_v7':
            # planner-2 (C13 deviation 2): the forecast samples past windows without the conditions V7 waits for before it places a range buy
            # (its volatility ratio, its quarter's setting, the funding gate), so it cannot see the edge V7 measured; choosing by it skipped
            # validated buys (2016-2024: -18% of the result). V7's own buy is kept; the other variants are computed and written for the
            # record only. Skipping stays possible only for a risk limit (R3) or the safe mode (R4).
            for c in out:
                if c['name'] not in ('v7', 'skip'): c['record_only'] = True
            for c in out:
                if c['name'] == 'skip': c['record_only'] = True; c['risk_fallback'] = True
        return out, plan, True, tuple(c['name'] for c in out if c['name'] not in ('v7', 'skip'))

    def _c_range(self, ctx, ps, sm, n, st, mid):
        R = self.cfg['rng']; K = self.cfg['risk']; th = sm.get('thresholds') or {}; out = [dict(name='wait', he='המתנה', prog=SSM.program(1, 0., mark_step=n), orders=[], add_usd=0., plan=dict(side=1, qty=0.))]
        if not th or sm.get('no_prob'): return out, dict(side=1, qty=0.), False, ()
        s = th['sigma_h']; dn, up = th['down'], th['up']; fl = ctx['fill']; cost = 2 * (fl.fm + fl.ft) / 2 + fl.hs + fl.slip
        if (up / dn - 1) < float(R['min_width_x']) * cost:                          # the range does not pay for its round trip
            return out, dict(side=1, qty=0., why=f'רוחב הטווח {100 * (up / dn - 1):.2f}% קטן מ-{R["min_width_x"]:g} פעמים העלות'), False, ()
        budget = min(float(K['optional_budget_pct']) / 100. * st.equity, st.free * .995)
        T0 = float(ctx['t']); ex_n = int(R['entry_expiry_s'] // SPX.STEP_S)
        for nm, he, tp_px in (('rng_mid', 'קנייה בתחתית הטווח, מכירה באמצע', mid), ('rng_top', 'קנייה בתחתית הטווח, מכירה בראש', up)):
            entry = dn; stop = entry * math.exp(-float(R['stop_k']) * s)
            loss_ps = entry - stop * (1 - fl.ft - fl.hs - fl.slip) + entry * fl.fm
            qty = min(budget / (entry * (1 + fl.fm)), float(K['loss_budget_pct']) / 100. * st.equity * .8 / max(loss_ps, 1e-9))
            if qty * entry < 10: continue
            prog = SSM.program(1, qty, 0., 1, math.log(entry / mid), 3, 1, ex_n, 0, math.log(tp_px / entry), math.log(stop / entry), n, n)
            orders = [dict(side='buy', kind='limit', price=round(entry, 2), qty=round(qty, 8), tif='GTD', expire_t=T0 + R['entry_expiry_s'], role='range_entry',
                           cancel_if=[dict(k='price_up', level=round(tp_px, 2), then='היעד הגיע לפני הכניסה: ביטול'), dict(k='price_down', level=round(stop, 2), then='הטווח נשבר לפני הכניסה: ביטול'),
                                      dict(k='expiry', t=T0 + R['entry_expiry_s'])],
                           on_partial='מה שהתמלא נכנס ליציאות; השארית מבוטלת בשבירה או בתפוגה', after_fill=dict(tp=round(tp_px, 2), stop=round(stop, 2), time_exit_t=T0 + R['horizon_s']))]
            out.append(dict(name=nm, he=he, prog=prog, orders=orders, add_usd=qty * entry, plan=dict(side=1, entry=round(entry, 2), qty=qty, tp=round(tp_px, 2), stop=round(stop, 2))))
        return out, dict(side=1, qty=0.), False, tuple(c['name'] for c in out if c['name'] != 'wait')

    def _c_manage(self, ctx, ps, sm, n, st, mid):
        lot = ctx['lot']; q = float(lot['qty']); avg = float(lot['avg']); t = float(ctx['t']); fl = ctx['fill']
        xs = max(1, int((float(lot.get('exit_t') or (t + 86400)) - t) // SPX.STEP_S))
        tp = math.log(float(lot['tp']) / avg) if lot.get('tp') else np.nan; sl = math.log(float(lot['stop']) / avg) if lot.get('stop') else np.nan
        hold = SSM.program(1, 0., mark_step=n, tp_rel=tp, sl_rel=sl, exit_step=xs, pos0=q, avg0=avg, arm_lag=0)
        out = [dict(name='hold', he='החזקה לפי התוכנית', existing=True, prog=hold, orders=[], add_usd=0., plan=dict(side=-1, qty=q, tp=lot.get('tp'), stop=lot.get('stop')))]
        out.append(dict(name='exit', he='יציאה מיידית', reduces=True, prog=SSM.program(-1, q, 1., mark_step=n), orders=[dict(side='sell', kind='market', qty=round(q, 8), tif='IOC', role='exit')], add_usd=0.,
                        plan=dict(side=-1, qty=q)))
        # sell half now, the other half keeps the plan: evaluated by starting from the state after the sale
        out.append(dict(name='reduce', he='מכירת חצי עכשיו', reduces=True, prog=SSM.program(1, 0., mark_step=n, tp_rel=tp, sl_rel=sl, exit_step=xs, pos0=q / 2, avg0=avg, arm_lag=0),
                        pre=(q / 2), orders=[dict(side='sell', kind='market', qty=round(q / 2, 8), tif='IOC', role='reduce')], add_usd=0., plan=dict(side=-1, qty=q / 2)))
        return out, dict(side=-1, qty=q, tp=lot.get('tp'), stop=lot.get('stop')), True, ()


class Journal:
    """data/scen/decisions.jsonl: one record per decision, waiting included, and later its outcome (a second record with the same id)."""

    def __init__(self, path):
        self.path = path; os.makedirs(os.path.dirname(path), exist_ok=True)

    def add(self, rec):
        with open(self.path, 'a', encoding='utf-8') as f: f.write(json.dumps(rec, ensure_ascii=False, default=_js) + '\n')

    def read(self, last=200):
        if not os.path.exists(self.path): return []
        with open(self.path, encoding='utf-8') as f: lines = f.readlines()[-last:]
        out = []
        for ln in lines:
            try: out.append(json.loads(ln))
            except Exception: pass
        return out


def _js(x):
    if isinstance(x, (np.floating,)): return float(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, np.ndarray): return x.tolist()
    return str(x)


def attribute(rec, realized_rows, fills=None, k_surprise=.15):
    """Why the result differed from the plan, from what can be shown: 'forecast' (what happened had a low probability, or the path type
    did), 'decision' (another evaluated action did better on the real path AND was close to the chosen one before the fact), 'execution'
    (the fills differed from the fill model: price, partial, no fill), 'variance' (the choice was clearly best before the fact and the
    path was one the forecast allowed), or 'unknown' (not enough evidence). More than one can be true. realized_rows: {action: result on
    the real path}; fills: the executions (price and quantity) against what the model expected."""
    out = []; g = rec.get('grade') or {}; ch = (rec.get('decision') or {}).get('name')
    if g.get('p_seen') is not None and g['p_seen'] < k_surprise: out.append(dict(k='forecast', why=f"מה שקרה ({SPX.STATE_HE.get(g.get('state'), g.get('state'))}) קיבל רק {g['p_seen'] * 100:.0f}%"))
    if g.get('p_arch') is not None and g['p_arch'] < .05: out.append(dict(k='forecast', why=f"סוג המסלול ({SPX.ARCH_HE.get(g.get('archetype'))}) קיבל רק {g['p_arch'] * 100:.0f}%"))
    if g.get('p_seen') is not None and g['p_seen'] >= .5 and realized_rows and ch in realized_rows and realized_rows[ch] < 0 and g.get('archetype') in ('up_then_down', 'down_then_up', 'false_up', 'false_down'):
        out.append(dict(k='path', why=f"הכיוון בסוף נחזה נכון ({g['p_seen'] * 100:.0f}%), אבל סדר האירועים בדרך ({SPX.ARCH_HE.get(g['archetype'])}, {((g.get('p_arch') or 0) * 100):.0f}% בתחזית) הפעיל את היציאה קודם"))
    if realized_rows and ch in realized_rows:
        best = max(realized_rows, key=lambda k: realized_rows[k]); evs = {r['name']: r['ev'] for r in rec.get('actions') or []}
        if best != ch and realized_rows[best] - realized_rows[ch] > 0:
            close = evs.get(best) is not None and evs.get(ch) is not None and abs(evs[ch] - evs[best]) <= max(2 * abs((rec['decision'].get('margin') or 0)), 1e-9) + abs(evs[ch]) * .1
            out.append(dict(k='decision' if close else 'variance', why=f"בדיעבד {best} היה טוב יותר ב-{realized_rows[best] - realized_rows[ch]:,.2f}$" + (' והפער לפני ההחלטה היה קטן' if close else '; לפני ההחלטה הוא נראה פחות טוב')))
    for f in fills or []:
        if f.get('expected_px') and f.get('px') and abs(f['px'] / f['expected_px'] - 1) > .0005: out.append(dict(k='execution', why=f"מחיר ביצוע {f['px']:,.2f} מול {f['expected_px']:,.2f} שהמודל הניח"))
        if f.get('expected_fill') and not f.get('filled'): out.append(dict(k='execution', why='המודל צפה מילוי ולא היה'))
    if not out: out.append(dict(k='unknown', why='אין מספיק ראיות להכרעה'))
    return out
