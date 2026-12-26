"""9.9.3 batch C5 (audit v2 stage 5.1, component 18): the Risk Authority. It runs in the engine on every 5-minute bar, before the plans
are delivered, and on demand (POST /api/safety/risk_run). It reads every spot and margin account, decides for each one, and the decision
goes into that account's plan as plan['risk']. The executors (livebot.py, margin.py) read it defensively: a missing or broken field
changes nothing.

What it may do, and only this:
  * BLOCK new entries of an account (core buys, range buy, swing, lab buys, harvest buys, opening a margin short). Exits, sells, stops,
    the emergency sale and orders you place yourself are never blocked: it never sells anything by itself either (R7: cutting the
    exposure in a fall cost more than it saved; the owner chose 'entries only', audit v2 section 11 question 4);
  * REDUCE the size of new buys: size_factor in [0, 1] and max_buy_usd (a ceiling in dollars), never more than what the account asked.
  It has no way to increase anything: every number it writes is clamped to 'not more than without it' (clamp_decision), and the
  executors apply it as min(own size, its size).

The checks, one group per kind of money (the real accounts together, the shadow ones together, so a shadow account never blocks real money):
  exposure   the BTC of all accounts of the group (spot BTC at the price, minus margin shorts) against max_btc_exposure_pct of their
             equity together and max_btc_usd. Default 100% and 0 (off): no limit for any number of accounts. Under a set cap, the room
             left is shared out by equity as max_buy_usd, and an account at the cap gets no new entries;
  share      one account's equity against max_account_share_pct of the group (only with two or more accounts; default 100 = off);
  drawdown   a flow-adjusted value index of the group (each bar: the change of equity minus deposits and withdrawals, summed over the
             accounts, over their equity before; the part the price explains always counts, a rest of more than max_step_move of the
             equity in one bar, e.g. a withdrawal the bot has not recognised yet, is left out),
             its peak and the fall from it: at -dd_warn_pct (25%) a warning; only with dd_block on (default OFF since C8: the real-money
             twin re-run from 2016 with this block ends at 16,739 instead of 497,331 - after 2018 the account is mostly cash, the
             index cannot climb back above the release level, and only a peak reset ends the block), at -dd_block_pct (35%) no new entries
             in any account of the group until it is back above -dd_release_pct (30%) or you reset the peak on the page (with its phrase);
  health     the bar's data-quality record: 'blocked' (clock, stale candles) also blocks entries here, and is recorded; 'degraded'
             (no official candle this bar) applies degraded_size_factor (default 1 = record only). On demand, a plan older
             than plan_max_age_s blocks that account's entries (the executor pauses it anyway).
Every decision is written to the decision record (engine cycle_end, field 'risk'), to state/risk.json (the page) and, when it
changes, to state/risk_log.jsonl. Switches: config.json "risk" (DEF below); risk.on false = no decision at all (9.9.2/C4 behaviour)."""
import json, math, os, threading, time


def _consent(kind, given):
    """V0.03: approvals without typing (consent.py): a click, or a one-time ticket for a critical action; the old phrase still works"""
    try:
        import consent as CNSN; return CNSN.ok(kind, given)
    except Exception: return False


def _consent_err(kind):
    try:
        import consent as CNSN; return CNSN.err(kind)
    except Exception: return 'צריך אישור'

DEF = dict(on=True, max_btc_exposure_pct=100., max_btc_usd=0., max_account_share_pct=100., dd_block=False, dd_warn_pct=25., dd_block_pct=35.,
           dd_release_pct=30., max_step_move=.2, dq_block=True, degraded_size_factor=1., plan_max_age_s=900, log_max_lines=20000)
RESET_CONFIRM = 'אני מאפס את שיא רשות הסיכון'
GROUP_HE = {'live': 'כסף אמיתי', 'shadow': 'צל'}


def _num(x, d=None):
    try:
        v = float(x)
        return v if math.isfinite(v) else d
    except Exception:
        return d


def clamp_decision(d):
    """The one shape a decision may have; anything else is made 'not more than without it'. block_entries is a bool, size_factor in
    [0, 1] (bad or missing = 1), max_buy_usd >= 0 or None (no ceiling). A decision can never ask for more than the account would do."""
    d = dict(d or {}); f = _num(d.get('size_factor'), 1.); mb = _num(d.get('max_buy_usd'), None)
    d['block_entries'] = bool(d.get('block_entries')); d['size_factor'] = min(1., max(0., f if f is not None else 1.))
    d['max_buy_usd'] = None if mb is None else max(0., mb); d['why'] = [str(x)[:200] for x in (d.get('why') or [])][:10]
    return d


def read_spot(bot, px):
    """One spot account (livebot.LiveBot) as the authority sees it. Read without the bot's lock (plain reads); None when it has no balance."""
    st = getattr(bot, 'st', None) or {}; mode = st.get('mode', 'off'); b = getattr(bot, 'last_bal', None)
    grp = {'live': 'live', 'shadow': 'shadow'}.get(mode)
    row = dict(name=bot.name, kind='spot', mode=mode, group=grp, eq=None, btc_usd=None, nf=0., key=f"{mode}:{st.get('started_at')}",
               plan_at=getattr(bot, 'plan_at', None))
    try:
        q = getattr(bot, 'last_quote', None) or {}; p = _num(px) or _num(q.get('mid'))
        if b and p:
            usd = _num(b['USD']['total'], 0.); btc = _num(b['BTC']['total'], 0.)
            row.update(eq=usd + btc * p, btc_usd=btc * p, btc=btc, px=p)
        row['nf'] = _num(bot.net_flows(), 0.) if hasattr(bot, 'net_flows') else 0.
    except Exception:
        pass
    return row


def read_margin(mb, px):
    """One margin account (margin.MarginBot): live stage = real money (its entered deposit, the realized and open short), paper stage =
    shadow. A short counts as negative BTC exposure."""
    st = getattr(mb, 'st', None) or {}; stage = st.get('stage', 'read'); p = _num(px)
    grp = {'live': 'live', 'paper': 'shadow'}.get(stage)
    row = dict(name=mb.name, kind='margin', mode=stage, group=grp, eq=None, btc_usd=None, nf=0., key=f'{stage}', plan_at=getattr(mb, 'plan_at', None))
    try:
        if stage == 'live' and p:
            L = st.get('live') or {}; pos = L.get('pos') or {}; eq = mb.live_equity(p)
            row.update(eq=_num(eq), btc_usd=-_num(pos.get('btc'), 0.) * p, btc=-_num(pos.get('btc'), 0.), px=p, nf=_num((mb.cfg or {}).get('deposit_usd'), 0.), key=f"live:{L.get('start_equity')}")
        elif stage == 'paper' and p:
            P = st.get('paper') or {}; sb = _num(P.get('short_btc'), 0.)
            row.update(eq=_num(P.get('usd'), 0.) - sb * p, btc_usd=-sb * p, btc=-sb, px=p, key=f"paper:{P.get('start')}")
    except Exception:
        pass
    return row


class Authority:
    def __init__(self, home, cfg=None, clock=time.time, log=None, notify=None):
        self.home = home; self.clock = clock; self.log = log or (lambda *a: None); self.notify = notify or (lambda t: None)
        self.path = os.path.join(home, 'state', 'risk.json'); self.lpath = os.path.join(home, 'state', 'risk_log.jsonl')
        self.lock = threading.Lock(); self.set_cfg(cfg)
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        self.st.setdefault('groups', {}); self.st.setdefault('last', None)

    def set_cfg(self, cfg):
        self.cfg = dict(DEF); self.cfg.update({k: v for k, v in (cfg or {}).items() if k in DEF})

    def C(self, k): return self.cfg.get(k, DEF[k])

    # ---- the flow-adjusted index of a group
    def _index(self, name, rows):
        """One step of the group's flow-adjusted index. Per account: the change of equity minus the change of recorded flows. The part
        the price explains (BTC held before x the price change) always counts; a rest larger than max_step_move of the equity (a
        deposit or withdrawal the bot has not recorded yet, and the bar that records it later) is left out, so a withdrawal is never a
        loss while a crash always is."""
        G = self.st['groups'].setdefault(name, dict(idx=1., peak=1., last={}, blocked=False, warned=False, since=None, skipped=0))
        prev = G.get('last') or {}; num = den = 0.; skip = False; lim = float(self.C('max_step_move'))
        for r in rows:
            p = prev.get(r['name'])
            if not p or p.get('key') != r['key'] or r['eq'] is None or not (_num(p.get('eq'), 0.) > 0): continue
            d = r['eq'] - p['eq'] - (r['nf'] - _num(p.get('nf'), 0.))
            pe = _num(p.get('btc'), 0.) * (_num(r.get('px'), 0.) - _num(p.get('px'), 0.)) if _num(r.get('px')) and _num(p.get('px')) else 0.
            if abs(d - pe) > lim * p['eq']: d = pe; skip = True
            num += d; den += p['eq']
        if skip: G['skipped'] = int(G.get('skipped') or 0) + 1; G['skip_t'] = self.clock()
        step = num / den if den > 0 else 0.
        G['idx'] = max(float(G.get('idx') or 1.) * (1. + step), 1e-9); G['peak'] = max(float(G.get('peak') or 1.), G['idx'])
        G['last'] = {r['name']: dict(eq=r['eq'], nf=r['nf'], key=r['key'], btc=r.get('btc'), px=r.get('px')) for r in rows if r['eq'] is not None}
        return G, G['idx'] / G['peak'] - 1.

    def decide(self, rows, dq=None, cycle_id=None, on_demand=False):
        """rows: read_spot / read_margin of every account. Returns dict(accounts={name: decision}, groups={...}). Never raises for bad rows."""
        with self.lock:
            now = self.clock(); out = dict(t=round(now), at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(now)), cycle_id=cycle_id, on=bool(self.C('on')), groups={}, accounts={}, on_demand=bool(on_demand))
            if not self.C('on'): return out
            dq = dq if isinstance(dq, dict) else {}
            dqb = [str((x or {}).get('k') or x) for x in (dq.get('blocked') or [])] if isinstance(dq.get('blocked'), (list, tuple)) else []
            c_ = dq.get('candles') or {}; degraded = []
            if c_.get('official') is False: degraded.append('נר רשמי לא התקבל')
            changes = []
            # V0.11 S2B second fix round (M6), records beside max_buy_usd, which stays what it was: cap_set: is a cap below the physical limit set in the
            # settings (True with max_buy_usd None = a cap is set and this account's share is not known: no balance yet); btc: the BTC this decision
            # counted for the account (the exchange's total), so the executor counts what it bought since from there. V0.11 S2B third fix round: acct,
            # money: whose money this decision was made for (the row's key: the account's mode and when it started): a decision made on the paper
            # balance says nothing of the real one, and the executor uses each for its own money only
            cap_on = float(self.C('max_btc_exposure_pct')) / 100. < 1. or float(self.C('max_btc_usd') or 0) > 0
            for gname in ('live', 'shadow'):
                gr = [r for r in rows if r.get('group') == gname]
                if not gr: continue
                G, dd = self._index(gname, gr)
                E = sum(r['eq'] for r in gr if r['eq'] is not None and r['eq'] > 0); B = sum(r['btc_usd'] or 0. for r in gr if r['eq'] is not None)
                why_g = []; block_g = False
                # exposure cap (permissive by default: 100% of equity and no dollar cap = no limit at all)
                capf = float(self.C('max_btc_exposure_pct')) / 100.; capu = float(self.C('max_btc_usd') or 0); room = None
                if E > 0 and (capf < 1. or capu > 0):
                    cap = min(capf * E, capu) if capu > 0 else capf * E; room = max(cap - B, 0.)
                    if room <= 0: block_g = True; why_g.append(f'החשיפה לביטקוין ({B:,.0f}$) הגיעה לתקרה ({cap:,.0f}$)')
                # drawdown budget (flow-adjusted)
                ddp = dd * 100; was = bool(G.get('blocked'))
                if self.C('dd_block'):
                    if ddp <= -float(self.C('dd_block_pct')): G['blocked'] = True
                    elif was and ddp > -float(self.C('dd_release_pct')): G['blocked'] = False
                else: G['blocked'] = False
                if G['blocked']:
                    block_g = True; why_g.append(f"ירידה של {-ddp:.1f}% מהשיא (מותאם להפקדות ומשיכות; חסימה מ-{float(self.C('dd_block_pct')):.0f}%, שחרור מעל -{float(self.C('dd_release_pct')):.0f}%)")
                if G['blocked'] != was:
                    G['since'] = now if G['blocked'] else None
                    changes.append(f"{GROUP_HE[gname]}: " + (f'אין כניסות חדשות בכל החשבונות, ירידה של {-ddp:.1f}% מהשיא' if G['blocked'] else f'החסימה בגלל הירידה הוסרה ({ddp:.1f}% מהשיא)'))
                warn = ddp <= -float(self.C('dd_warn_pct'))
                if warn and not G.get('warned'): changes.append(f"{GROUP_HE[gname]}: אזהרה, ירידה של {-ddp:.1f}% מהשיא (סף אזהרה {float(self.C('dd_warn_pct')):.0f}%)")
                G['warned'] = bool(warn)
                if dqb and self.C('dq_block'): block_g = True; why_g.append('איכות הנתונים: ' + ' · '.join(dqb))
                sf = 1.
                if degraded: sf = min(1., max(0., _num(self.C('degraded_size_factor'), 1.)))
                out['groups'][gname] = dict(equity=round(E, 2), btc_usd=round(B, 2), exposure_pct=None if E <= 0 else round(B / E * 100, 2), dd_pct=round(ddp, 2), idx=round(G['idx'], 6),
                                            peak=round(G['peak'], 6), blocked_dd=bool(G['blocked']), warn=bool(warn), room_usd=None if room is None else round(room, 2), skipped=int(G.get('skipped') or 0),
                                            accounts=[r['name'] for r in gr], degraded=degraded)
                for r in gr:
                    why = list(why_g); blk = block_g; mbu = None; capa = None
                    if room is not None and r['eq'] and E > 0:
                        mbu = room * max(r['eq'], 0.) / E
                        # V0.11 S2B fix round (M6): the cap itself in dollars for this account, a record beside max_buy_usd (which is what the cap leaves
                        # after the BTC value only: open orders are not in it). Its BTC value + its share of the room; with no room left, its
                        # share of the group's cap, and never more than it holds now
                        b_ = max(float(r.get('btc_usd') or 0.), 0.); capa = b_ + mbu if room > 0 else min(b_, cap * max(r['eq'], 0.) / E)
                    shp = float(self.C('max_account_share_pct'))
                    if len(gr) >= 2 and shp < 100 and r['eq'] and E > 0 and r['eq'] / E * 100 > shp:
                        blk = True; why.append(f"החשבון מחזיק {r['eq'] / E * 100:.0f}% מההון של כל החשבונות (מותר עד {shp:.0f}%)")
                    if on_demand and r.get('plan_at') is not None and float(self.C('plan_max_age_s') or 0) > 0 and now - float(r['plan_at']) > float(self.C('plan_max_age_s')):
                        blk = True; why.append(f"התוכנית של החשבון ישנה ({(now - float(r['plan_at'])) / 60:.0f} דקות)")
                    out['accounts'][r['name']] = clamp_decision(dict(v=1, group=gname, block_entries=blk, why=why, size_factor=sf, max_buy_usd=mbu, dd_pct=round(ddp, 2), warn=bool(warn), cycle_id=cycle_id, t=round(now), cap_set=cap_on, acct=r['name'], money=r.get('key'),
                                                                     **({} if capa is None else dict(cap_usd=round(capa, 2))), **({} if capa is None or _num(r.get('btc')) is None else dict(btc=round(float(r['btc']), 8)))))
            for r in rows:            # an account outside both groups (off, read-only) gets the real-money group's verdict, so turning it on cannot skip it
                if r['name'] not in out['accounts']:
                    g = out['groups'].get('live') or {}
                    out['accounts'][r['name']] = clamp_decision(dict(v=1, group=None, block_entries=bool(g.get('blocked_dd')), why=['ירידה מהשיא בחשבונות האמיתיים'] if g.get('blocked_dd') else [],
                                                                     size_factor=1., max_buy_usd=None, dd_pct=g.get('dd_pct'), warn=bool(g.get('warn')), cycle_id=cycle_id, t=round(now), cap_set=cap_on, acct=r['name'], money=r.get('key')))
            self.st['last'] = out; self._save()
            sig = json.dumps({k: (v['block_entries'], v['size_factor'], None if v['max_buy_usd'] is None else round(v['max_buy_usd'], 0), v['why']) for k, v in out['accounts'].items()}, sort_keys=True, ensure_ascii=False)
            if sig != self.st.get('sig') or changes:
                self.st['sig'] = sig; self._log(dict(t=out['at'], cycle_id=cycle_id, accounts={k: {x: v[x] for x in ('block_entries', 'size_factor', 'max_buy_usd', 'why')} for k, v in out['accounts'].items()},
                                                     groups={k: {x: v[x] for x in ('dd_pct', 'exposure_pct', 'blocked_dd', 'warn')} for k, v in out['groups'].items()}, changes=changes))
            for c in changes:
                try: self.notify('🛡️ רשות הסיכון: ' + c)
                except Exception: pass
            return out

    def reset_peak(self, group, confirm=None):
        """The owner restarts the drawdown measure of a group from now (the block, if any, ends). Needs its phrase."""
        if not _consent('risk_reset', confirm): return dict(ok=False, error=_consent_err('risk_reset'), need_confirm=RESET_CONFIRM)
        with self.lock:
            G = self.st['groups'].get(group)
            if not G: return dict(ok=False, error='אין קבוצה כזאת')
            G['peak'] = G['idx']; G['blocked'] = False; G['since'] = None; G['warned'] = False; self._save()
            self._log(dict(t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), changes=[f'{GROUP_HE.get(group, group)}: השיא אופס ידנית']))
        return dict(ok=True)

    @staticmethod
    def brief(out):
        """The record's compact copy (decision record, field 'risk')."""
        if not out: return None
        return dict(on=out.get('on'), groups={k: {x: v.get(x) for x in ('dd_pct', 'exposure_pct', 'blocked_dd', 'warn', 'room_usd')} for k, v in (out.get('groups') or {}).items()},
                    blocked=sorted(k for k, v in (out.get('accounts') or {}).items() if v.get('block_entries')),
                    reduced={k: v['size_factor'] for k, v in (out.get('accounts') or {}).items() if v.get('size_factor', 1.) < 1.},
                    capped={k: round(v['max_buy_usd'], 2) for k, v in (out.get('accounts') or {}).items() if v.get('max_buy_usd') is not None})

    def view(self):
        rows = []
        if os.path.exists(self.lpath):
            try:
                with open(self.lpath, 'rb') as f:
                    f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 65536)); ls = f.read().decode('utf-8', 'replace').splitlines()[-40:]
                for l in ls:
                    try: rows.append(json.loads(l))
                    except Exception: pass
            except Exception: pass
        return dict(cfg=self.cfg, last=self.st.get('last'), groups={k: {x: v.get(x) for x in ('idx', 'peak', 'blocked', 'warned', 'since', 'skipped')} for k, v in self.st['groups'].items()},
                    log=rows[::-1], reset_confirm=RESET_CONFIRM)

    def _save(self):
        try:
            import atomicio as AIO
            AIO.write_json(self.path, self.st, fsync=False)
        except Exception:
            try:
                json.dump(self.st, open(self.path + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(self.path + '.tmp', self.path)
            except Exception as e: self.log('risk save', type(e).__name__)

    def _log(self, rec):
        try:
            with open(self.lpath, 'a', encoding='utf-8') as f: f.write(json.dumps(rec, ensure_ascii=False, default=str) + '\n')
            if os.path.getsize(self.lpath) > 200 * int(self.C('log_max_lines')):
                ls = open(self.lpath, encoding='utf-8').read().splitlines()[-int(self.C('log_max_lines')) // 2:]
                open(self.lpath, 'w', encoding='utf-8').write('\n'.join(ls) + '\n')
        except Exception as e: self.log('risk log', type(e).__name__)
