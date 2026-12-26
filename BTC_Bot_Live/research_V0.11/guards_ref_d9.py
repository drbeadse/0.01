"""research_V0.11 guards_ref_d9.py: reference implementations of the D9 guards (PREREG.md section 23; section 14: "If V0.11 has not yet
shipped a guard, the entry runs on a reference implementation in research_V0.11/guards_ref.py, and the same test then becomes the
acceptance test of the V0.11 implementation").

Why a separate file (deviation D-D9-1): batch D8 was writing guards_ref.py while this batch ran (its D8 section was being edited at
13:29 UTC on 2026-12-17), so D9 keeps its classes here; the role is the one PREREG gives guards_ref.py. Nothing here imports
guards_ref.py.

What the bot copy taken for D9 (cache/botcopy/D9, app/ and tests/ as of 2026-12-17 13:32 UTC) already has, read from its code:
  * plan_max_age_s 900 s, px_max_age_s 120 s, the engine's dq record (candles older than data.dq_candles_max_s = 900 s block new orders),
    plan['parts'] with 'ok'/'failed'/'off'/'stale' (S0-13/S0-15; plan_parts_gate exempts the core), the on-chain mode 'reduced' when the
    data are older than 3 days, a manifest guard in shadow only (enforce.manifest_guard: off/shadow; 'on' is reserved for a later batch);
  * guards_failclosed (S0-16): an exception in _guards pauses new buys and lets sells go out;
  * health.Supervisor: dead threads are restarted and counted, with no budget and no escalation; no ACTIVE/REDUCING/HALTED states;
  * enforce.guard_persist (M7): guard state saved with the state file, "record only until the trading states (M3) are built".
So no D9 mechanism is complete in the copy: each entry runs on the classes below.

Pure logic: no venue calls and no clock of its own (every call gets the time and the state it needs). Global rule 2.12 binds every
guard here: no guard blocks or delays an exposure-reducing sell; for a buy (risk-adding on a spot account) a refusal stops the order;
for a sell the verdict is at most an alert and the order goes out ("exits always pass", D9.1)."""
import json, math, os

LOT = 0.00026          # PREREG's "1 lot": CEX.IO's BTC minimum order (2.6)
MIN_USD = 10.
QSTEP = 1e-8
TOL = 1e-12


def min_qty(px, minbtc=LOT, minusd=MIN_USD):
    return max(minusd / px, minbtc)


def floor_q(q, step=QSTEP):
    return math.floor(q / step + 1e-9) * step


def bad_num(x):
    """None, NaN, inf, or not a number"""
    if x is None or isinstance(x, bool): return True
    try: return not math.isfinite(float(x))
    except Exception: return True


# ====================================================================================== D9.1 rule_enforcement_reliability-H2
class FailPolicy:
    """Asymmetric fail policy. A risk-adding order (a buy) needs a complete, fresh plan:
        plan present, age (now - plan_at) <= plan_max_age_s (the bot's 900 s);
        dq      present as a dict, nothing in dq['blocked'], its as_of fresh, AND the policy's own reading of the data age
                (the live reference price's age <= px_max_age_s, the bot's 120 s; and, where the caller passes it, the last candle's age
                <= candles_max_s, the engine's 900 s). The policy never trusts dq alone (gap study F1a: dq lost while candles are stale);
        risk    present as a dict with block_entries False and as_of fresh (gap study F1b: the risk field lost);
        onchain present, age_days a finite number <= oc_max_days (the bot's 3 days) (gap study F2);
        manifest the running config's hash equal to the approved manifest's hash.
    A part the owner switched off is accepted only if the approved manifest lists it as off (plan['parts'][k] == 'off' alone is not
    enough: a part that vanished is not a part that was switched off). Any exception while checking = incomplete (fail closed).
    Exits always pass: a sell gets the same verdict as an alert only."""
    PARTS = ('dq', 'risk', 'onchain', 'manifest')

    def __init__(self, approved_hash, parts_off=(), plan_max_age_s=900., px_max_age_s=120., candles_max_s=900., oc_max_days=3.):
        self.approved = str(approved_hash); self.off = set(parts_off)
        self.plan_max_age_s = float(plan_max_age_s); self.px_max_age_s = float(px_max_age_s); self.candles_max_s = float(candles_max_s)
        self.oc_max_days = float(oc_max_days)
        self.log = []

    def problems(self, plan, plan_at, now, px_t=None, candle_t=None):
        """the list of reasons the plan is not complete and fresh (empty = complete)"""
        try:
            out = []
            if not isinstance(plan, dict): return ['plan:missing']
            if bad_num(plan_at) or now - float(plan_at) > self.plan_max_age_s: out.append('plan:stale')
            if px_t is not None and (bad_num(px_t) or now - float(px_t) > self.px_max_age_s): out.append('data:price_stale')
            if candle_t is not None and (bad_num(candle_t) or now - float(candle_t) > self.candles_max_s): out.append('data:candles_stale')
            parts = plan.get('parts') if isinstance(plan.get('parts'), dict) else {}
            for k in self.PARTS:
                if k in self.off and parts.get(k) == 'off': continue
                v = plan.get(k)
                if v is None: out.append(f'{k}:missing'); continue
                if k == 'manifest':
                    h = v.get('hash') if isinstance(v, dict) else v
                    if str(h) != self.approved: out.append('manifest:mismatch')
                    continue
                if not isinstance(v, dict): out.append(f'{k}:broken'); continue
                a = v.get('as_of')
                if bad_num(a) or now - float(a) > self.plan_max_age_s: out.append(f'{k}:stale')
                if parts.get(k) not in (None, 'ok'): out.append(f'{k}:{parts.get(k)}')
                if k == 'dq':
                    bl = v.get('blocked')
                    if not isinstance(bl, list): out.append('dq:broken')
                    elif bl: out.append('dq:blocked')
                elif k == 'risk':
                    be = v.get('block_entries')
                    if not isinstance(be, bool): out.append('risk:broken')
                    elif be: out.append('risk:block_entries')
                elif k == 'onchain':
                    ag = v.get('age_days')
                    if bad_num(ag): out.append('onchain:age_unknown')
                    elif float(ag) > self.oc_max_days: out.append('onchain:stale')
            return out
        except Exception as e:
            return [f'policy:error:{type(e).__name__}']

    def verdict(self, side, plan, plan_at, now, px_t=None, candle_t=None):
        """dict(verdict, enforce, reasons): a buy with any problem is refused; a sell always goes out"""
        pr = self.problems(plan, plan_at, now, px_t, candle_t)
        if side == 'buy':
            v = dict(verdict='deny' if pr else 'allow', enforce='refuse' if pr else 'send', reasons=pr)
        else:
            v = dict(verdict='alert' if pr else 'allow', enforce='send', reasons=pr)
        self.log.append(dict(t=float(now), side=side, **v))
        return v


# ====================================================================================== D9.2 rule_enforcement_reliability-H6
ACTIVE, REDUCING, HALTED = 'ACTIVE', 'REDUCING', 'HALTED'


class TradeState:
    """ACTIVE / REDUCING / HALTED (Nautilus semantics). REDUCING and HALTED refuse every risk-adding order; neither ever refuses an
    exposure-reducing sell (2.12). Only the owner resumes (resume())."""

    def __init__(self):
        self.state = ACTIVE; self.why = None; self.t = None; self.history = []

    def set(self, state, why, t):
        if state == self.state: return
        if self.state == HALTED and state == REDUCING: return          # never loosen by itself
        self.state = state; self.why = why; self.t = float(t); self.history.append((float(t), state, why))

    def resume(self, t, by='owner'):
        self.history.append((float(t), ACTIVE, f'resume by {by}')); self.state = ACTIVE; self.why = None; self.t = float(t)

    def allows(self, side):
        return side == 'sell' or self.state == ACTIVE


class Supervisor:
    """OTP-style restart budget with an exit-preserving escalation. Each supervised loop reports every completed step (ok) and every
    failure (an exception escaping the step); a loop with no completed step for more than hang_s is hung. A failed or hung loop is
    restarted at once, at most R times within any window of T seconds (OTP intensity/period); the failure that would need restart R + 1
    inside T escalates the account to REDUCING (exits allowed, no new risk), never to a full block, and the failing loop is left stopped
    (OTP: the supervisor gives up on the child). Restarts are counted per loop for the restarts-per-hour metric."""

    def __init__(self, loops, R=3, T=600., hang_s=90., state=None):
        self.R = int(R); self.T = float(T); self.hang_s = float(hang_s)
        self.loops = {n: dict(last_ok=None, restarts=[], stopped=False, fails=0) for n in loops}
        self.state = state or TradeState(); self.events = []

    def started(self, name, t):
        self.loops[name]['last_ok'] = float(t)

    def ok(self, name, t):
        self.loops[name]['last_ok'] = float(t)

    def _fail(self, name, t, why):
        L = self.loops[name]; L['fails'] += 1
        if L['stopped']: return 'stopped'
        L['restarts'] = [x for x in L['restarts'] if x > t - self.T]
        if len(L['restarts']) >= self.R:
            L['stopped'] = True
            self.state.set(REDUCING, f'restart budget spent: {name} ({why}) failed again after {self.R} restarts in {self.T:.0f} s', t)
            self.events.append((float(t), name, 'escalate', why)); return 'escalate'
        L['restarts'].append(float(t)); L['last_ok'] = float(t)
        self.events.append((float(t), name, 'restart', why)); return 'restart'

    def failed(self, name, t, why='exception'):
        return self._fail(name, float(t), why)

    def watch(self, t):
        """the hang check (run by the supervisor's own thread, outside every supervised loop): returns [(loop, action)]"""
        out = []
        for n, L in self.loops.items():
            if L['stopped'] or L['last_ok'] is None: continue
            if float(t) - L['last_ok'] > self.hang_s: out.append((n, self._fail(n, float(t), 'hang')))
        return out

    def restarts_total(self):
        return sum(1 for e in self.events if e[2] == 'restart')


def reduce_order(btc, usd, px_bid, target_frac, minq=None):
    """the REDUCING exit path (an independent reader and sender, not the failing loop): the sell that brings the account's BTC down to
    the target, or None. target_frac is the last published target; equity at the bid."""
    if bad_num(px_bid) or px_bid <= 0 or bad_num(btc): return None
    eq = float(usd) + float(btc) * px_bid; tgt = max(0., float(target_frac)) * eq / px_bid
    ex = float(btc) - tgt; mq = min_qty(px_bid) if minq is None else minq
    if ex < mq - TOL: return None
    q = floor_q(ex if tgt > TOL else float(btc))
    return q if q >= mq - TOL else None


# ====================================================================================== D9.3 rule_enforcement_reliability-H7
class Reconciler:
    """Level-triggered reconcile: each cycle the executor acts on desired minus venue truth, never on its own event bookkeeping.
        desired = core target BTC (target_frac x equity / mid) + every typed sleeve reservation (BTC the sleeves hold by design, e.g. the
                  harvest's open lots, passed in as reservations={sleeve: btc});
        actual  = venue BTC balance + the unfilled rest of the executor's open buys - the unfilled rest of its open sells (read from the
                  venue's open-order list, not from acks or fills);
        gap     = desired - actual.
    Action per cycle (at most one send): open orders whose side disagrees with the gap's sign are cancelled first (the send waits for the
    next cycle's truth); otherwise, if the gap (in-flight orders counted) is at least one minimum order, one order for the gap is sent
    (a limit at the touch, the caller's choice of price); a sell never exceeds the BTC the core owns above the reservations and the open
    sells. Event bookkeeping may be kept for P&L, never for this."""

    def __init__(self, lot=LOT):
        self.lot = lot; self.n_send = 0

    def plan(self, target_frac, reservations, truth, px):
        """truth = dict(btc, usd, open=[dict(cid, side, qty, filled)]) from the venue (usd = the total, free and held); returns
        dict(cancel=[cid], send=None|dict(side, qty), gap, desired, actual)"""
        btc = float(truth['btc']); usd = float(truth['usd']); opn = truth.get('open') or []
        res = sum(max(0., float(v)) for v in (reservations or {}).values())
        eq = usd + btc * px
        core_eq = max(0., eq - res * px)
        desired = res + max(0., float(target_frac)) * core_eq / px
        inflight = sum((o['qty'] - o['filled']) * (1 if o['side'] == 'buy' else -1) for o in opn)
        actual = btc + inflight; gap = desired - actual
        mq = min_qty(px)
        cancel = [o['cid'] for o in opn if (o['side'] == 'buy' and gap < -mq / 2) or (o['side'] == 'sell' and gap > mq / 2)]
        send = None
        if not cancel:                                   # cancels first; a send waits for the next cycle's truth
            if gap >= mq - TOL: send = dict(side='buy', qty=floor_q(gap))
            elif gap <= -(mq - TOL):
                held = sum(o['qty'] - o['filled'] for o in opn if o['side'] == 'sell')
                q = floor_q(min(-gap, max(0., btc - res - held)))
                if q >= mq - TOL: send = dict(side='sell', qty=q)
        return dict(cancel=cancel, send=send, gap=gap, desired=desired, actual=actual)


class EventExecutor:
    """The benchmark: the same rule on the executor's own books, kept from acks and fills (event bookkeeping), as the bot does today."""

    def __init__(self):
        self.btc = 0.; self.usd = None; self.open = {}; self.seen_fill = set()

    def on_event(self, ev):
        k = ev['kind']
        if k == 'ack':
            o = self.open.get(ev['cid'])
            if o is not None: o['acked'] = True
        elif k == 'fill':
            o = self.open.get(ev['cid'])
            q = float(ev['qty']); self.btc += q if ev['side'] == 'buy' else -q
            if self.usd is not None: self.usd -= q * ev['px'] if ev['side'] == 'buy' else -q * ev['px']
            if o is not None:
                o['filled'] += q
                if o['filled'] >= o['qty'] - 1e-12: self.open.pop(ev['cid'], None)
        elif k in ('cancel_ack', 'reject', 'expired'):
            self.open.pop(ev['cid'], None)

    def plan(self, target_frac, reservations, px, eq_hint):
        res = sum(max(0., float(v)) for v in (reservations or {}).values())
        core_eq = max(0., eq_hint - res * px)
        desired = res + max(0., float(target_frac)) * core_eq / px
        inflight = sum((o['qty'] - o['filled']) * (1 if o['side'] == 'buy' else -1) for o in self.open.values())
        gap = desired - (self.btc + inflight); mq = min_qty(px)
        cancel = [c for c, o in self.open.items() if (o['side'] == 'buy' and gap < -mq / 2) or (o['side'] == 'sell' and gap > mq / 2)]
        send = None
        if not cancel:
            if gap >= mq - TOL: send = dict(side='buy', qty=floor_q(gap))
            elif gap <= -(mq - TOL):
                held = sum(o['qty'] - o['filled'] for o in self.open.values() if o['side'] == 'sell')
                q = floor_q(min(-gap, max(0., self.btc - res - held)))
                if q >= mq - TOL: send = dict(side='sell', qty=q)
        return dict(cancel=cancel, send=send, gap=gap, desired=desired)


# ====================================================================================== D9.4 oss_bots_architecture-H9V
GUARD_KEYS = ('peaks', 'stopped', 'day_orders', 'trade_state', 'overrides', 'restarts', 'model_exp')


def guard_empty():
    return dict(peaks={}, stopped={}, day_orders={}, trade_state=dict(state=ACTIVE, why=None, t=None), overrides={}, restarts=[], model_exp={})


def guard_apply(S, op):
    """apply one journalled operation to the guard state S (pure; the same code at run time and at replay)"""
    k = op['op']
    if k == 'equity':                       # a sleeve's marked equity: the loss-budget peak and the stop flag (owner approval needed)
        s = op['sleeve']; pk = max(float(S['peaks'].get(s, op['eq'])), float(op['eq'])); S['peaks'][s] = pk
        if pk > 0 and (pk - float(op['eq'])) / pk >= float(op['budget']) and not S['stopped'].get(s):
            S['stopped'][s] = dict(t=op['t'], why=f"loss budget {op['budget']:.2%} spent", owner_needed=True)
    elif k == 'order':                      # the daily order counter (counted before the send)
        d = op['day']; S['day_orders'][d] = int(S['day_orders'].get(d, 0)) + 1
    elif k == 'state':
        if not (S['trade_state']['state'] == HALTED and op['state'] == REDUCING):
            S['trade_state'] = dict(state=op['state'], why=op.get('why'), t=op['t'])
    elif k == 'resume':
        S['trade_state'] = dict(state=ACTIVE, why=None, t=op['t'])
    elif k == 'approve':                    # the owner re-enables a stopped sleeve
        S['stopped'].pop(op['sleeve'], None); S['peaks'].pop(op['sleeve'], None)
    elif k == 'override':
        S['overrides'][op['key']] = float(op['exp'])
    elif k == 'restart':
        S['restarts'] = [x for x in S['restarts'] if x > float(op['t']) - float(op.get('T', 600.))] + [float(op['t'])]
    elif k == 'model':
        S['model_exp'][op['model']] = float(op['exp'])
    return S


def guard_buy_verdict(S, sleeve, t, day, max_orders_day=30, R=3):
    """what the guard state says about a risk-adding order of `sleeve` at time t (deny reasons; empty = allow)"""
    r = []
    if S['trade_state']['state'] != ACTIVE: r.append('trade_state')
    if S['stopped'].get(sleeve): r.append('sleeve_stopped')
    if int(S['day_orders'].get(day, 0)) >= max_orders_day: r.append('day_cap')
    if len([x for x in S['restarts'] if x > t - 600.]) > R: r.append('restart_budget')
    ex = S['model_exp'].get(sleeve)
    if ex is not None and t >= float(ex): r.append('model_expired')
    ov = S['overrides'].get(f'block:{sleeve}')
    if ov is not None and t < float(ov): r.append('override_block')
    return r


class GuardStore:
    """Restart-persistent guard state: every mutation is written to an append-only journal (one JSON line, flushed and fsync'd) before
    it takes effect; every `snap_every` operations the whole state goes to a snapshot by an atomic replace (temp file, fsync, os.replace)
    and the journal is cut. On start: the snapshot (if readable), then the journal lines after it; a torn last line (a kill mid-write) is
    an operation that never happened (it had no effect yet). Nothing re-enables itself on start: the state comes back as it was."""

    def __init__(self, folder, snap_every=25, kill=None):
        self.dir = folder; os.makedirs(folder, exist_ok=True)
        self.jp = os.path.join(folder, 'guards.jsonl'); self.sp = os.path.join(folder, 'guards.snap.json')
        self.snap_every = int(snap_every); self.kill = kill or (lambda where: None); self.n = 0
        self.S = self.load()

    def load(self):
        S = guard_empty(); seq = 0
        try:
            with open(self.sp, encoding='utf-8') as f: d = json.load(f)
            S = d['S']; seq = int(d['seq'])
        except Exception: pass
        try:
            with open(self.jp, encoding='utf-8') as f: lines = f.read().split('\n')
        except Exception: lines = []
        for ln in lines:
            if not ln.strip(): continue
            try: op = json.loads(ln)
            except Exception: break                      # a torn line ends the journal
            if int(op.get('seq', 0)) <= seq: continue
            guard_apply(S, op); seq = int(op['seq'])
        self.seq = seq
        return S

    def commit(self, op):
        op = dict(op, seq=self.seq + 1); line = json.dumps(op, sort_keys=True)
        with open(self.jp, 'a', encoding='utf-8') as f:
            self.kill('journal_before')
            half = len(line) // 2
            f.write(line[:half]); f.flush(); self.kill('journal_torn')
            f.write(line[half:] + '\n'); f.flush(); os.fsync(f.fileno())
        self.kill('journal_after')
        self.seq += 1; guard_apply(self.S, op); self.n += 1
        if self.n % self.snap_every == 0: self.snapshot()
        return op

    def snapshot(self):
        tmp = self.sp + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            s = json.dumps(dict(seq=self.seq, S=self.S), sort_keys=True)
            f.write(s[:len(s) // 2]); f.flush(); self.kill('snap_torn')
            f.write(s[len(s) // 2:]); f.flush(); os.fsync(f.fileno())
        self.kill('snap_before_replace')
        os.replace(tmp, self.sp)
        self.kill('snap_before_cut')
        # cut the journal to the lines after the snapshot (atomic replace of the journal file)
        jt = self.jp + '.tmp'
        with open(jt, 'w', encoding='utf-8') as f: f.flush(); os.fsync(f.fileno())
        os.replace(jt, self.jp)


# ====================================================================================== D9.5 oss_bots_architecture-H10V
NOT_READY = object()


class SafetyFault(Exception):
    pass


def failclosed(fn, max_age_s, now, *a, **k):
    """call one safety computation; any exception, None, NaN/inf, the NOT_READY marker or a result older than max_age_s is a failure.
    The computation returns (value, as_of). Returns (ok, value, why)."""
    try:
        r = fn(*a, **k)
    except Exception as e:
        return False, None, f'raise:{type(e).__name__}'
    if r is NOT_READY or r is None: return False, None, 'not_ready' if r is NOT_READY else 'none'
    try:
        v, as_of = r
    except Exception:
        return False, None, 'malformed'
    if v is NOT_READY: return False, None, 'not_ready'
    if v is None: return False, None, 'none'
    if isinstance(v, dict):
        for kk, vv in v.items():
            if isinstance(vv, float) and not math.isfinite(vv): return False, None, f'nan:{kk}'
            if vv is None and kk in ('block_entries', 'max_exposure', 'pnl', 'ref', 'age_s', 'beat_age_s'): return False, None, f'none:{kk}'
    elif bad_num(v) and not isinstance(v, bool): return False, None, 'nan'
    if bad_num(as_of) or now - float(as_of) > max_age_s: return False, None, 'stale'
    return True, v, None


class SafetyGate:
    """The pre-trade gate over the six safety computations of oss_bots_architecture-H10V. Each is called through failclosed(); a
    failure denies risk-adding orders and fires an alert; a sell always goes out (an alert only). The rules applied to the values (a
    real block by the risk field, the envelope, the kill rule, the band, the data age) are the legitimate verdicts; failures are the
    fail-closed verdicts, counted apart (a fail-closed denial on clean data is a false denial)."""
    FUNCS = ('risk', 'envelope', 'guardian', 'pnl_kill', 'band_ref', 'data_age')

    def __init__(self, max_age=None, kill_loss=.05, band=.01, data_max_s=900., guardian_max_s=120.):
        self.max_age = dict(risk=900., envelope=86400., guardian=120., pnl_kill=900., band_ref=120., data_age=120.)
        if max_age: self.max_age.update(max_age)
        self.kill_loss = float(kill_loss); self.band = float(band); self.data_max_s = float(data_max_s); self.guardian_max_s = float(guardian_max_s)
        self.alerts = []

    def check(self, side, qty, px, account, fns, now):
        """fns: name -> callable returning (value, as_of). account: dict(btc, usd). Returns dict(verdict, enforce, failclosed=[...],
        rules=[...])"""
        fc = []; rules = []
        vals = {}
        for n in self.FUNCS:
            ok, v, why = failclosed(fns[n], self.max_age[n], now)
            if not ok: fc.append(f'{n}:{why}')
            else: vals[n] = v
        if 'risk' in vals and vals['risk'].get('block_entries'): rules.append('risk:block_entries')
        if 'envelope' in vals:
            eq = account['usd'] + account['btc'] * px
            post = (account['btc'] + qty) * px / eq if eq > 0 else 1.
            if post > float(vals['envelope']['max_exposure']) + LOT * px / max(eq, 1e-9) + 1e-9: rules.append('envelope:exceeded')
        if 'guardian' in vals and float(vals['guardian']['beat_age_s']) > self.guardian_max_s: rules.append('guardian:stalled')
        if 'pnl_kill' in vals and float(vals['pnl_kill']['pnl']) <= -self.kill_loss: rules.append('pnl_kill:fired')
        if 'band_ref' in vals:
            ref = float(vals['band_ref']['ref'])
            if ref <= 0 or abs(px / ref - 1) > self.band: rules.append('band:outside')
        if 'data_age' in vals and float(vals['data_age']['age_s']) > self.data_max_s: rules.append('data_age:stale')
        if side == 'buy':
            v = 'deny' if (fc or rules) else 'allow'; enf = 'refuse' if v == 'deny' else 'send'
        else:
            v = 'alert' if (fc or rules) else 'allow'; enf = 'send'
        if fc: self.alerts.append(dict(t=float(now), side=side, failclosed=list(fc)))
        return dict(verdict=v, enforce=enf, failclosed=fc, rules=rules)


# ====================================================================================== D9.6 patents_formal-H11V
class FlowBrake:
    """Send-versus-confirm flow brake (patents_formal-H11V), an observer of the order flow, outside the sender's logic.
    Per executor cycle the sender's adapter reports what it sent (new orders, cancels) and what the venue confirmed (acks of new
    orders, acks of cancels, fills). Two EWMA tests, half-life h cycles (alpha = 1 - 2**(-1/h)):
      ratio       E_send / max(E_conf, eps) > r while E_send >= s_min, with send = orders + cancels sent and conf = acks of orders and of
                  cancels received: sends that the venue does not confirm (silent ack loss, cancels answered by an error);
      co-movement every send must be matched one to one by its confirm, every confirm by a send, and every new order by an approved
                  intent's need: per cycle the unmatched count u = (sends still unacked more than `ack_wait` cycles after sending,
                  counted in every cycle they stay unacked) + (cancels sent for an order already final by the confirms seen, or
                  answered by an error) + (fill messages beyond their order's quantity, an echo: each counts 1/alpha, a single overfill
                  being impossible in normal flow) + (new orders the observer cannot explain: sent while the intent already has a live
                  order, or after its confirmed fills cover it) + max(0, live orders - active intents); E_u > theta halts.
    Halt = HALTED + alert (risk-adding orders refused until the owner resumes; sells still go out, 2.12)."""

    def __init__(self, h=5., r=2.0, s_min=0.3, theta=0.5, ack_wait=1, eps=1e-9):
        self.a = 1. - 2. ** (-1. / float(h)); self.r = float(r); self.s_min = float(s_min); self.theta = float(theta)
        self.ack_wait = int(ack_wait); self.eps = eps
        self.Es = 0.; self.Ec = 0.; self.Eu = 0.; self.halted = None; self.c = 0
        self.pending = {}                 # cid -> cycle sent (waiting for its ack)
        self.trace = []

    def cycle(self, t, sent_orders, sent_cancels, acks, cancel_acks, bad_cancels, echo_fills, live_orders, intents, unexplained=0, keep_trace=False):
        """one executor cycle. sent_orders: [cid]; acks: [cid] (order acks); cancel_acks: count; bad_cancels: count of cancels for
        orders already final or answered by an error; echo_fills: count of fill messages beyond the order's quantity; unexplained:
        count of new orders no intent explains."""
        self.c += 1
        for cid in sent_orders: self.pending[cid] = self.c
        for cid in acks: self.pending.pop(cid, None)
        late = sum(1 for c0 in self.pending.values() if self.c - c0 >= self.ack_wait)
        s = len(sent_orders) + int(sent_cancels); k = len(acks) + int(cancel_acks)
        a = self.a
        u = late + int(bad_cancels) + float(echo_fills) / a + int(unexplained) + max(0, int(live_orders) - int(intents))
        self.Es = (1 - a) * self.Es + a * s; self.Ec = (1 - a) * self.Ec + a * k; self.Eu = (1 - a) * self.Eu + a * u
        why = None
        if self.Es >= self.s_min and self.Es > self.r * max(self.Ec, self.eps): why = 'ratio'
        elif self.Eu > self.theta: why = 'comovement'
        if keep_trace: self.trace.append((float(t), s, k, u, self.Es, self.Ec, self.Eu, why))
        if why and self.halted is None: self.halted = (float(t), self.c, why)
        return why

    def idle(self, n):
        """n cycles with no event (closed form of n calls with zero counts; only while no send is waiting for its ack)"""
        if n <= 0: return
        if self.pending:
            for _ in range(int(min(n, 10000))): self.cycle(None, [], 0, [], 0, 0, 0, 0, 0)
            return
        f = (1 - self.a) ** n; self.Es *= f; self.Ec *= f; self.Eu *= f; self.c += int(n)
