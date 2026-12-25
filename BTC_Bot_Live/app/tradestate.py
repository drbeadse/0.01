#!/usr/bin/env python3
"""V0.11 stage 1, batch MB1A (M7 of the rule-enforcement design): the persisted guard state of an account.

A crash or a reboot must never re-enable something a guard had stopped. The guard state is a section, 'guard_state' (the design calls it
'guard'; stage 0 already uses st['guard'] for the expectation floor's status), of the account's own
state.json, so it reaches the disk in the same durable write as the books (S0-17's fsync and generations, S0-01's write-ahead before
every real order): the books and the guard state can never come from different moments. It holds what the mechanisms of V0.11 keep
between steps: the causes of a REDUCING state (M3), holds with their absolute end time (M4), override and approval expiries, EWMAs with
the time of their last update (M5), the restart counter, and the last demand applied from each raiser. Stage 0's own guards (halts,
pauses, the kill episode, the daily counters, the loss stop's peak, the overrides) already live in state.json and stay where they are.

Restoring (restore()):
  first start       no 'guard_state' section and no 'guard_since' stamp: stage 0 wrote the file. A section is initialised from what stage 0
                    persists (a list of its armed guards, for the journal) with no cause at all: no REDUCING, orders as stage 0.
  older generation  the books came from state.json.1/.2 (S0-17), or the section is missing or broken while 'guard_since' says V0.11 wrote
                    it: the section is rebuilt from that copy plus the audit journal (auditlog.py) from the copy's saved_at on, and the
                    owner-only cause guard_fallback is added (the journal does not hold everything). While the trading states (M3) are not
                    built it is a would-transition record and an alert; S0-17's own path decides. The halts the journal shows after the
                    copy are listed (lost) for the owner and the page; they are not put back into trading here (that is M3's).
  unreadable        no copy could be read: S0-17's manual stop applies; the section starts empty.
  time while down   holds, overrides and approvals keep their absolute end times and expire on schedule; EWMAs decay by the elapsed time
                    as if the process had run with no events; owner-only and money-rule causes never decay or expire; an integrity
                    cause clears only when its raiser stopped refreshing it for its TTL while the raiser itself is alive.

One writer per file: only the executor writes state.json. The guardian and the engine append to their own demands file in the account's
folder (demands_guardian.jsonl, demands_engine.jsonl). A demand only adds a restriction; one that tries to lift one is refused. The
executor applies new demands at the start of every step, before any order, and records the last one applied.
Switch: enforce.guard_persist (default on: records and keeps blocks; it cannot deny an entry while M3 is not built). Off = stage 0."""
import copy, json, math, os, secrets, time

V = 1
SRCS = ('guardian', 'engine')
KINDS = ('integrity', 'money', 'owner')        # integrity: clears when its raiser stops refreshing it (raiser alive); money, owner: only the owner
OWNER_ONLY = ('money', 'owner')


def fresh(now, how, found=None):
    return dict(v=V, since=round(float(now), 3), init=dict(how=how, t=round(float(now), 3), found=found or {}), boots=0, boot_t=None, at=None,
                causes={}, holds={}, ewma={}, overrides={}, approvals={}, demands={s: dict(n=0, id=None) for s in SRCS}, lost=[], cleared=[])


def valid(g):
    try:
        return (isinstance(g, dict) and g.get('v') == V and all(isinstance(g.get(k), dict) for k in ('causes', 'holds', 'ewma', 'overrides', 'approvals', 'demands'))
                and all(isinstance(c, dict) and c.get('kind') in KINDS for c in g['causes'].values()))
    except Exception: return False


def stage0_found(st):
    """what stage 0 persisted that is armed now (for the journal line of the first start; nothing is moved)"""
    s = st or {}
    return dict(halts=[dict(kind=h.get('kind'), entry_only=bool(h.get('entry_only'))) for h in (s.get('halts') or []) if isinstance(h, dict)],
                pauses=sorted((s.get('pauses') or {}).keys()) if isinstance(s.get('pauses'), dict) else [],
                overrides=sorted((s.get('overrides') or {}).keys()) if isinstance(s.get('overrides'), dict) else [],
                loss_stop_breached=bool(((s.get('loss_stop') or {}) if isinstance(s.get('loss_stop'), dict) else {}).get('breached')))


# ---------------------------------------------------------------- changes (each returns the journal op it made, or None)
def set_cause(g, name, src, kind, ttl_s=None, t=None, why=None, did=None):
    """add a cause, or refresh one (its last time); returns the op ('cause' when new, 'refresh' otherwise)"""
    if kind not in KINDS: return None
    t = float(t if t is not None else time.time()); C = g.setdefault('causes', {}); c = C.get(name)
    if c is None:
        C[name] = dict(src=src, kind=kind, ttl_s=None if kind in OWNER_ONLY or ttl_s is None else float(ttl_s), t=round(t, 3), last=round(t, 3), why=str(why or '')[:200], id=did)
        return dict(op='cause', name=name, src=src, kind=kind, ttl_s=C[name]['ttl_s'], t=round(t, 3), why=C[name]['why'], id=did)
    c['last'] = round(max(float(c.get('last') or 0), t), 3); c['id'] = did or c.get('id'); c.pop('stale', None)
    if kind in OWNER_ONLY and c.get('kind') == 'integrity': c['kind'] = kind; c['ttl_s'] = None      # a stricter kind wins
    return dict(op='refresh', name=name, t=round(t, 3))


def owner_clear(g, name, t=None, by='user'):
    """the owner's consent ends a cause (the only way a money-rule or owner-only cause ends)"""
    if by != 'user' or name not in (g.get('causes') or {}): return None
    c = g['causes'].pop(name); t = round(float(t if t is not None else time.time()), 3)
    g.setdefault('cleared', []).append(dict(name=name, t=t, by='user')); del g['cleared'][:-50]
    return dict(op='clear', name=name, t=t, by='user', kind=c.get('kind'))


def set_hold(g, name, until, t=None, why=None):
    g.setdefault('holds', {})[name] = dict(t=round(float(t if t is not None else time.time()), 3), until=round(float(until), 3), why=str(why or '')[:200])
    return dict(op='hold', name=name, until=round(float(until), 3), t=g['holds'][name]['t'])


def set_override(g, name, until, t=None):
    g.setdefault('overrides', {})[name] = dict(t=round(float(t if t is not None else time.time()), 3), until=round(float(until), 3))
    return dict(op='override', name=name, until=round(float(until), 3), t=g['overrides'][name]['t'])


def set_approval(g, aid, until, kind=None, t=None):
    g.setdefault('approvals', {})[aid] = dict(t=round(float(t if t is not None else time.time()), 3), until=round(float(until), 3), kind=kind)
    return dict(op='approval', name=aid, until=round(float(until), 3), kind=kind, t=g['approvals'][aid]['t'])


def ewma_update(g, name, x, t, hl_s):
    """an EWMA with half-life hl_s seconds: decayed to t, then the event x added"""
    E = g.setdefault('ewma', {}); e = E.get(name) or dict(v=0., t=float(t), hl_s=float(hl_s))
    _decay(e, float(t)); e['v'] = float(e['v']) + float(x); E[name] = e
    return e['v']


def _decay(e, now):
    dt = max(0., float(now) - float(e.get('t') or now)); hl = float(e.get('hl_s') or 0)
    if hl > 0 and dt > 0: e['v'] = float(e.get('v') or 0.) * math.pow(.5, dt / hl)
    e['t'] = float(now)


def advance(g, now, alive=None):
    """the guard state at time now, with no event in between: expiries on schedule, EWMAs decayed, integrity causes cleared when their
    raiser stopped refreshing them for their TTL while it is alive. Returns the journal ops it made. The same function runs at every
    step and at a restart, so a restart after a delay equals a run in which the same time passed without the crash."""
    ops = []; now = float(now)
    for sec, op in (('holds', 'hold_end'), ('overrides', 'override_end'), ('approvals', 'approval_end')):
        for k, h in list((g.get(sec) or {}).items()):
            if now >= float(h.get('until') or 0): g[sec].pop(k, None); ops.append(dict(op=op, name=k, t=round(now, 3)))
    for e in (g.get('ewma') or {}).values(): _decay(e, now)
    for k, c in list((g.get('causes') or {}).items()):
        if c.get('kind') in OWNER_ONLY or c.get('ttl_s') is None: continue
        if now - float(c.get('last') or 0) <= float(c['ttl_s']): continue
        ok = False
        try: ok = bool(alive(c.get('src'))) if alive is not None else False
        except Exception: ok = False
        if ok:
            g['causes'].pop(k, None); g.setdefault('cleared', []).append(dict(name=k, t=round(now, 3), by='ttl')); del g['cleared'][:-50]
            ops.append(dict(op='clear', name=k, t=round(now, 3), by='ttl', kind=c.get('kind')))
        elif not c.get('stale'): c['stale'] = True; ops.append(dict(op='stale', name=k, t=round(now, 3), src=c.get('src')))
    return ops


def apply_op(g, o):
    """one journal op applied again (the rebuild after a fallback); an op never lifts an owner-only cause unless it was the owner's"""
    op = o.get('op'); t = o.get('t')
    if op == 'cause': set_cause(g, o.get('name'), o.get('src'), o.get('kind'), o.get('ttl_s'), t, o.get('why'), o.get('id'))
    elif op == 'refresh' and o.get('name') in (g.get('causes') or {}): g['causes'][o['name']]['last'] = max(float(g['causes'][o['name']].get('last') or 0), float(t or 0))
    elif op == 'clear':
        c = (g.get('causes') or {}).get(o.get('name'))
        if c is not None and (c.get('kind') not in OWNER_ONLY or o.get('by') == 'user'): g['causes'].pop(o['name'], None)
    elif op == 'hold': set_hold(g, o['name'], o['until'], t)
    elif op == 'override': set_override(g, o['name'], o['until'], t)
    elif op == 'approval': set_approval(g, o['name'], o['until'], o.get('kind'), t)
    elif op in ('hold_end', 'override_end', 'approval_end'): (g.get({'hold_end': 'holds', 'override_end': 'overrides', 'approval_end': 'approvals'}[op]) or {}).pop(o.get('name'), None)


def restore(st, now, restored=None, unreadable=None, journal=None, alive=None):
    """(guard section, how, notes) for a LiveBot that has just loaded st. st itself is not changed.
    restored: LiveBot._restored (a copy other than state.json was used); journal(since) -> this account's journal lines from since."""
    now = float(now); s = st or {}; g0 = s.get('guard_state'); since = s.get('guard_since')
    if unreadable: return fresh(now, 'unreadable'), 'unreadable', dict(files=list(unreadable))
    if g0 is None and since is None:
        how = 'stage0' if (s.get('saved_at') is not None or s.get('orders') or s.get('started_at')) else 'fresh'
        f_ = stage0_found(s); return fresh(now, how, found=f_), how, dict(found=f_)
    older = bool(restored) and restored.get('name') not in (None, 'state.json')
    if older or not valid(g0):
        base = copy.deepcopy(g0) if valid(g0) else fresh(now, 'rebuilt')
        t_from = float(s.get('saved_at') or 0) if valid(g0) else float(since or 0)
        n_ops = 0; lost = []
        for x in (journal(t_from) if journal is not None else []):
            d = x.get('data') or {}
            if x.get('kind') == 'guard' and isinstance(d, dict) and d.get('op'): apply_op(base, d); n_ops += 1
            elif x.get('kind') == 'state' and isinstance(d, dict) and d.get('ev') == 'halt': lost.append(dict(t=x.get('t'), code=d.get('code'), text=str(d.get('text') or '')[:160]))
        why = ('הספרים נקראו מעותק קודם של קובץ המצב' if older else 'החלק של מצב השומרים חסר או פגום') + f': נבנה מחדש מהעותק ומ-{n_ops} רשומות ביומן'
        set_cause(base, 'guard_fallback', 'executor', 'owner', None, now, why)
        base['lost'] = (base.get('lost') or []) + lost; del base['lost'][:-30]
        base['init'] = dict(how='fallback', t=round(now, 3), found=dict(copy=(restored or {}).get('name'), ops=n_ops, lost=len(lost)))
        advance(base, now, alive)
        return base, 'fallback', dict(copy=(restored or {}).get('name'), ops=n_ops, lost=lost, valid=valid(g0))
    g = copy.deepcopy(g0); ops = advance(g, now, alive)
    return g, 'restored', dict(ops=ops)


# ---------------------------------------------------------------- the demands files (the guardian's and the engine's; the executor reads)
ROTATE_B = 256 * 1024
def dpath(d, src): return os.path.join(d, f'demands_{src}.jsonl')


def demand(d, src, cause, ttl_s=None, kind='integrity', op='add', why='', now=None):
    """append one demand of src for the account in folder d (never raises; returns its id or None)"""
    if src not in SRCS: return None
    t = float(now if now is not None else time.time()); did = f'{src}-{int(t * 1000)}-{secrets.token_hex(3)}'
    rec = dict(id=did, src=src, cause=str(cause), kind=kind, op=op, t=round(t, 3), ttl_s=ttl_s, why=str(why or '')[:200])
    try:
        os.makedirs(d, exist_ok=True); p = dpath(d, src)
        try:
            if os.path.getsize(p) > ROTATE_B: os.replace(p, p + '.1')       # the writer rotates its own file (a raiser re-appends while its cause holds)
        except OSError: pass
        with open(p, 'a', encoding='utf-8') as f: f.write(json.dumps(rec, ensure_ascii=False) + '\n')
        return did
    except Exception: return None


def apply_demands(g, d, now=None):
    """the new demands of each raiser applied to g (before any order of the step). Returns (applied ops, refused records). A demand may
    only add or refresh a cause; one that lifts, or names an unknown kind, is refused (recorded, never applied)."""
    applied, refused = [], []
    D = g.setdefault('demands', {})
    for src in SRCS:
        p = dpath(d, src); m = D.setdefault(src, dict(n=0, id=None))
        try: sz = os.path.getsize(p)
        except OSError: continue
        if m.get('size') == sz: continue
        try:
            with open(p, encoding='utf-8') as f: lines = f.read().splitlines()
        except OSError: continue
        n0 = int(m.get('n') or 0)
        if n0 > len(lines): n0 = 0                    # the file was replaced: read it again (a demand applied twice only refreshes its cause)
        for ln in lines[n0:]:
            try: r = json.loads(ln)
            except Exception: refused.append(dict(src=src, why='שורה פגומה')); continue
            if r.get('src') != src or r.get('op') != 'add' or r.get('kind') not in KINDS or not r.get('cause') or str(r.get('cause')) == 'guard_fallback':
                refused.append(dict(r, why='דרישה רק מוסיפה הגבלה: לא מסירה ולא מחליפה')); continue
            o = set_cause(g, str(r['cause']), src, r['kind'], r.get('ttl_s'), r.get('t'), r.get('why'), r.get('id'))
            if o is not None: applied.append(dict(o, new=o['op'] == 'cause'))
            m['id'] = r.get('id')
        m['n'] = len(lines); m['size'] = sz
    return applied, refused


def alive_by_files(home, now=None, guardian_s=300., engine_s=300.):
    """a raiser is alive when its own liveness stamp is fresh: the guardian's lock (touched every loop), the engine's heartbeat"""
    def f(src):
        t = float(now if now is not None else time.time())
        p = os.path.join(home, 'state', 'guardian.lock' if src == 'guardian' else 'heartbeat.csv')
        try: return t - os.path.getmtime(p) <= (guardian_s if src == 'guardian' else engine_s)
        except OSError: return False
    return f


def summary(g):
    """what the page shows"""
    if not isinstance(g, dict): return None
    return dict(since=g.get('since'), init=(g.get('init') or {}).get('how'), boots=g.get('boots'), at=g.get('at'),
                causes={k: {x: c.get(x) for x in ('src', 'kind', 't', 'last', 'why', 'stale')} for k, c in (g.get('causes') or {}).items()},
                holds=g.get('holds'), overrides=g.get('overrides'), approvals=len(g.get('approvals') or {}), ewma={k: round(float(e.get('v') or 0), 6) for k, e in (g.get('ewma') or {}).items()},
                lost=g.get('lost') or [], enforced=False)


# ================================================================ V0.11 stage 2, batch S2A (M3 of the design): the trading states, a record only
"""ACTIVE / REDUCING / HALTED / STOPPED with cause codes. Every existing halt, pause and kill of stage 0 maps onto a cause; the state is the
pure function assign() of the causes, and transition() is the exhaustive transition table. While enforce.states is 'shadow' (the default;
'on' waits for the owner's decision C9(a)) and enforce.integrity_mode is 'stage0', nothing here decides an order: LiveBot._states_step
records the state the policy would assign (a would_transition record, kind 'would'), and the stage-0 halt, pause, kill-switch, S0-11 and
S0-17 paths decide every order exactly as before. RestartBudget is D9.2's restart budget (R restarts in T seconds per loop; the failure that
would need restart R + 1 escalates to a data-integrity REDUCING, exits allowed; the cause is gone when the loop completes a step again);
resume_allowed() is the automatic-resume cap (N_resume per rolling 24 h after the cause cleared for T_clear; the next resume needs the
owner). Money-rule causes never resume by themselves. record_step() is the record itself with those time rules: a cause that stage 0
no longer names stays held until the policy would release it (T_clear and the cap for a data-integrity cause, the owner's resume for a
money-rule or halt cause), so the record shows what the policy would hold, not only what stage 0 names at this moment."""
ACTIVE, REDUCING, HALTED, STOPPED = 'ACTIVE', 'REDUCING', 'HALTED', 'STOPPED'
STATES = (ACTIVE, REDUCING, HALTED, STOPPED)
RANK = {ACTIVE: 0, REDUCING: 1, HALTED: 2, STOPPED: 3}
# cause -> (kind, state). integrity: data causes (resume by themselves within the cap); money: only a consent ticket; halt: HALTED; owner: STOPPED
CAUSES = dict(
    feed=('integrity', REDUCING), plan=('integrity', REDUCING), dq=('integrity', REDUCING), price=('integrity', REDUCING), api=('integrity', REDUCING),
    guards=('integrity', REDUCING), sync=('integrity', REDUCING), restart_budget=('integrity', REDUCING), l1a=('integrity', REDUCING), l1b=('integrity', REDUCING),
    l2=('integrity', REDUCING),
    balance=('money', REDUCING), unknown=('money', REDUCING), kill=('money', REDUCING), flow=('money', REDUCING), conservation=('money', REDUCING),
    turnover=('money', REDUCING), headroom=('money', REDUCING), collar=('money', REDUCING), pnl=('money', REDUCING), envelope=('money', REDUCING),
    exposure=('money', REDUCING), loss_stop=('money', REDUCING), guard_fallback=('money', REDUCING), manifest_pending=('owner_approval', REDUCING),
    demand_integrity=('integrity', REDUCING), demand_money=('money', REDUCING),
    twin=('twin', REDUCING), manifest=('halt', HALTED), tripwire=('halt', HALTED), manual=('owner', STOPPED), exit=('owner', STOPPED), unreadable=('owner', STOPPED))
HE_STATE = {ACTIVE: 'פעיל', REDUCING: 'הקטנה בלבד', HALTED: 'עצור (רק יציאות)', STOPPED: 'עצור בידיך'}


def assign(causes):
    """the state for a set of cause names: the most restrictive of their states (an unknown cause is a money-rule REDUCING: fail closed).
    Returns (state, [the causes of that state])."""
    best = ACTIVE; why = []
    for c in sorted(set(causes or ())):
        k, s = CAUSES.get(c, ('money', REDUCING))
        if RANK[s] > RANK[best]: best, why = s, [c]
        elif s == best and s != ACTIVE: why.append(c)
    return best, why


def kind_of(c): return CAUSES.get(c, ('money', REDUCING))[0]


def transition(state, event, cause=None, owner=False):
    """the transition table: the next state for (state, event). Events: 'cause' (a cause appears), 'clear' (a cause cleared; an automatic
    resume only for an integrity cause and for another copy, whose REDUCING ends by S0-11's own rule: owner=False), 'owner_resume' (a
    consent ticket), 'owner_stop', 'owner_kill'. An automatic transition never moves toward more risk except the bounded automatic
    resume of a data-integrity REDUCING and the end of a twin episode; HALTED and STOPPED never end by themselves."""
    if state not in STATES: return state
    if event == 'owner_stop': return STOPPED
    if event == 'owner_kill': return STOPPED          # until C9(a) maps /kill to HALTED, the owner's kill is today's stop
    if event == 'owner_resume': return ACTIVE if owner else state
    if event == 'cause':
        s = CAUSES.get(cause, ('money', REDUCING))[1]
        return s if RANK[s] > RANK[state] else state
    if event == 'clear':
        if state == REDUCING and kind_of(cause) in ('integrity', 'twin') and not owner: return ACTIVE
        if state == REDUCING and owner: return ACTIVE
        return state
    return state


def allows(state, order_kind):
    """what a state lets out: exits, protective orders, cancels and the emergency sale in every state (HALTED never blocks an exit, the
    F24 lesson); a risk-adding order only in ACTIVE. STOPPED keeps the stage-0 meaning of the owner's stop: only the emergency sale and
    cancels (exits are held there by the owner's choice, not by a mechanism)."""
    if order_kind in ('cancel', 'liq'): return True
    if state == STOPPED: return False
    if order_kind in ('exit', 'protective'): return True
    return state == ACTIVE


class RestartBudget:
    """D9.2: an OTP-style restart budget per supervised loop. failed(loop, t) counts a failure (an exception escaping a step, a restart of
    the loop's thread, or a hang that watch() found); while fewer than R restarts happened within T seconds the loop is restarted
    ('restart'); the failure that would need restart R + 1 inside T escalates ('escalate': the account would go to a data-integrity
    REDUCING, exits allowed) and the loop is left as it is (a later failure is 'escalated'). ok(loop, t) records a completed step; a
    completed step of the escalated loop ends the escalation (the cause is gone: the loop works again; M3's T_clear and its cap on
    automatic resumes decide when the state follows), and so does the owner (owner_clear). started(t) is a process start: every loop's
    hang clock starts then, and the start itself is no failure (the time stamps of the process before say nothing about this one).
    State is a plain dict, persisted with the guard state."""

    def __init__(self, R=3, T=600., hang_s=90., state=None):
        self.R = int(R); self.T = float(T); self.hang_s = float(hang_s)
        self.s = state if isinstance(state, dict) else {}
        self.s.setdefault('loops', {}); self.s.setdefault('escalated', None)

    def _L(self, n): return self.s['loops'].setdefault(str(n), dict(last_ok=None, restarts=[], fails=0))

    def started(self, t, loops=None):
        """a process start, or the whole process woke after standing still: the hang clocks start now. loops (given): the supervised
        loops of this build; a loop of any other name in a persisted state is dropped, with its escalation (nothing reports its steps, so it
        could only ever look hung, and nothing could end what it escalated)."""
        if loops is not None:
            for n in [n for n in self.s['loops'] if n not in loops]: self.s['loops'].pop(n, None)
            if (self.s.get('escalated') or {}).get('loop') not in (None, *loops): self.s['escalated'] = None      # its escalation ends with it: no step of that name can end it
            for n in loops: self._L(n)
        for L in self.s['loops'].values(): L['last_ok'] = float(t)

    def ok(self, loop, t):
        self._L(loop)['last_ok'] = float(t)
        e = self.s.get('escalated')
        if e and str(e.get('loop')) == str(loop):
            self.s['escalated'] = None; self.s['cleared'] = dict(t=round(float(t), 3), loop=str(loop), by='ok', since=e.get('t'))

    def failed(self, loop, t, why='exception'):
        L = self._L(loop); t = float(t); L['fails'] = int(L.get('fails') or 0) + 1; L['last_fail'] = round(t, 3)
        L['restarts'] = [x for x in L.get('restarts') or [] if x > t - self.T]
        if len(L['restarts']) >= self.R:
            if self.s.get('escalated') is None:
                self.s['escalated'] = dict(t=round(t, 3), loop=str(loop), why=str(why)[:120], n=len(L['restarts'])); return 'escalate'
            return 'escalated'
        L['restarts'].append(t); L['last_ok'] = t
        return 'restart'

    def watch(self, t):
        """the hang check, run outside the supervised loops: [(loop, action)] for each loop with no completed step for more than hang_s"""
        out = []
        for n, L in list(self.s['loops'].items()):
            if L.get('last_ok') is None: continue
            if float(t) - float(L['last_ok']) > self.hang_s: out.append((n, self.failed(n, t, 'hang')))
        return out

    def owner_clear(self, t=None):
        """the owner's resume ends an escalation and gives every loop a full budget again"""
        e = self.s.get('escalated'); self.s['escalated'] = None
        for L in self.s['loops'].values(): L.update(restarts=[])
        if e: self.s['cleared'] = dict(t=None if t is None else round(float(t), 3), loop=e.get('loop'), by='owner', since=e.get('t'))

    def escalated(self): return self.s.get('escalated')


def resume_allowed(resumes, now, cleared_since, n_resume=2, t_clear=900., window_s=86400.):
    """the automatic-resume cap (M3, the NYSE re-enable cap): a data-integrity REDUCING may resume by itself only when its cause has been
    clear for t_clear seconds, and only n_resume times in any rolling window_s; the next one needs the owner. Returns (ok, why)."""
    recent = [x for x in (resumes or []) if float(now) - float(x) < float(window_s)]
    if cleared_since is None or float(now) - float(cleared_since) < float(t_clear): return False, 'wait_clear'
    if len(recent) >= int(n_resume): return False, 'needs_owner'
    return True, None


def stage0_causes(st, pauses=None, entry_fresh=None):
    """the causes stage 0's own state names now (the halts, the pauses, the kill switch's entry block): a pure reading of the books, nothing
    is moved. The expectation floor is not a cause (it is a drawdown entry brake: M3)."""
    s = st or {}; out = set()
    for h in s.get('halts') or []:
        if not isinstance(h, dict): continue
        k = h.get('kind')
        if k == 'expect': continue
        if k == 'kill':
            if entry_fresh is None or entry_fresh(h): out.add('kill')
            continue
        if h.get('entry_only') and k not in ('twin',) and entry_fresh is not None and not entry_fresh(h): continue
        if k in CAUSES: out.add(k)
    for k in (pauses if pauses is not None else (s.get('pauses') or {})):
        if k in ('feed', 'plan', 'dq', 'price', 'api', 'guards'): out.add(k)
    return out


SELF_END = ('owner', 'owner_approval', 'twin')      # kinds whose end stage 0 itself carries (see record_step)


def record_step(R, present, now, n_resume=2, t_clear=900., owner_resume=False, owner_cleared=(), window_s=86400.):
    """M3's record, one step (enforce.states 'shadow'): the state the policy would assign, with the policy's own time rules. The stage-0
    paths decide every order; this is what would be decided. R is the record's plain dict, kept by the caller and persisted with the books:
      held     {cause: dict(kind, since, cleared)}: every cause the policy still holds: the ones named now (cleared None) and the ones
               that are gone in stage 0 but not yet released
      resumes  [t] of the automatic resumes (a REDUCING ended with no owner) inside the rolling window
      wait     None, or dict(since, why, causes): the record waits for the owner. why 'resume_cap': the automatic resumes of the window
               are spent; 'owner_ticket': a money-rule or halt cause ended in stage 0 with no consent of the owner
    present: the causes named now (stage 0's halts and pauses, the persisted guard state, the restart budget). owner_resume: the owner
    gave his consent ticket since the last step (the record's own button, or the page's resume). owner_cleared: guard causes the owner himself lifted.
    A cause that is no longer named is released by the rule of its kind (transition() is the rule book):
      integrity              by itself once it has been gone for t_clear seconds. When that release ends the REDUCING (nothing else is
                             held) it is an automatic resume: at most n_resume in any window_s; the next one waits for the owner, and
                             keeps waiting (held, marked denied) whatever else comes and goes, until the owner resumes
      twin                   with stage 0: S0-11's own rule (30 minutes after the other copy's last new order, or the owner's phrase)
      owner, owner_approval  with stage 0: the end is the owner's own act (his resume after his stop, his orderly exit's window, his
                             approval of a manifest)
      money, halt            only by the owner (owner_resume, or owner_cleared naming it)
    Returns this step's events [(ev, [causes], extra)]: 'cause' (named now), 'clear' (gone in stage 0), 'release' (no longer held),
    'auto_resume', 'owner_resume', 'needs_owner'; sets R['state'] and R['why_c'] (the held causes of that state)."""
    now = float(now); ev = []
    H = R.get('held')
    if not isinstance(H, dict): H = R['held'] = {}
    pres = set(present or ())
    for c in sorted(pres):
        h = H.get(c)
        if h is None: H[c] = dict(kind=kind_of(c), since=round(now, 3), cleared=None); ev.append(('cause', [c], {}))
        elif h.get('cleared') is not None: h['cleared'] = None; ev.append(('cause', [c], dict(again=True)))
    for c in sorted(set(H) - pres):
        if H[c].get('cleared') is None: H[c]['cleared'] = round(now, 3); ev.append(('clear', [c], {}))
    gone = sorted(c for c in H if c not in pres)
    if owner_resume:
        for c in gone: H.pop(c, None)
        if gone or R.get('wait'): ev.append(('owner_resume', gone, {}))
        R['wait'] = None; gone = []
    for c in gone:
        if H[c].get('kind') in SELF_END or c in (owner_cleared or ()):
            k = H.pop(c).get('kind'); ev.append(('release', [c], dict(by='stage0' if k in SELF_END else 'owner')))
    ready = sorted(c for c in H if c not in pres and H[c].get('kind') == 'integrity' and not H[c].get('denied') and now - float(H[c].get('cleared') or now) >= float(t_clear))
    if ready:
        if all(c in ready for c in H):
            R['resumes'] = [x for x in (R.get('resumes') or []) if now - float(x) < float(window_s)]
            ok, _ = resume_allowed(R['resumes'], now, max(float(H[c]['cleared']) for c in ready), n_resume, t_clear, window_s)
            if ok and all(transition(REDUCING, 'clear', c, owner=False) == ACTIVE for c in ready):
                for c in ready: H.pop(c, None)
                R['resumes'].append(round(now, 3)); ev.append(('auto_resume', ready, dict(n=len(R['resumes']))))
            else:
                for c in ready: H[c]['denied'] = True
        else:
            for c in ready: H.pop(c, None); ev.append(('release', [c], dict(by='t_clear')))
    # a cause the cap denied waits for the owner from then on: no later step resumes it by itself (not another cause coming and going beside
    # it, not the rolling window making room again, not a restart of the bot)
    denied = sorted(c for c in H if c not in pres and H[c].get('denied'))
    stuck = sorted(c for c in H if c not in pres and H[c].get('kind') not in ('integrity',) + SELF_END)
    if stuck or denied:
        why = 'owner_ticket' if stuck else 'resume_cap'; cz = sorted(set(stuck) | set(denied)); w = R.get('wait')
        if not isinstance(w, dict): R['wait'] = dict(since=round(now, 3), why=why, causes=cz); ev.append(('needs_owner', cz, dict(why=why)))
        else:
            fresh_ = [c for c in cz if c not in (w.get('causes') or [])]
            w.update(why=why, causes=cz)
            if fresh_: ev.append(('needs_owner', fresh_, dict(why='owner_ticket' if any(c in stuck for c in fresh_) else 'resume_cap')))
    else: R['wait'] = None
    st, why_c = assign(list(H))
    R['state'] = st; R['why_c'] = sorted(why_c)
    return ev


# ================================================================ V0.11 stage 2, batch S2C (T1): one controller per sleeve
# A sleeve's own state, kept in the account's books (st['ctl']['sl'][name]), so a restart cannot lift it; what the owner did after the books' last write
# comes back from the audit journal (sleeve_replay). ACTIVE; REDUCING (no new entries of this
# sleeve; its exits, the core and every other sleeve go on) after n exceptions of its step in window_s; SHADOW (its measured cost is over the speed
# limit: no new real entries); HALTED (its loss budget is spent, or the owner stopped it: only the owner starts it again, never a timer). The
# core is V7's own floor: its exceptions are counted and shown, and never change its state here.
SLEEVE_STATES = ('ACTIVE', 'REDUCING', 'SHADOW', 'HALTED')
SLEEVE_HE = dict(ACTIVE='פעיל', REDUCING='הקטנה בלבד', SHADOW='צל (בלי כניסות בכסף אמיתי)', HALTED='עצור')


def sleeve_new(): return dict(state='ACTIVE', why=None, t=None, exc=[], n_exc=0, last_exc=None, cum=0., peak=0., dd=0., spent=None, stopped=None, resumes=[], cost=None)


def _sleeve_to(c, state, why, now):
    if c.get('state') == state: return False
    c.update(state=state, why=str(why)[:200], t=round(float(now), 1)); return True


def sleeve_exc(c, now, err='', n=3, window_s=600., core=False):
    """one exception of the sleeve's step. True when it moves the sleeve to REDUCING now (n of them within window_s); the core never moves"""
    now = float(now); c['exc'] = [t for t in c.get('exc') or [] if now - float(t) <= float(window_s)] + [round(now, 1)]; del c['exc'][:-50]
    c['n_exc'] = int(c.get('n_exc') or 0) + 1; c['last_exc'] = str(err)[:160]
    if core or c.get('state') != 'ACTIVE' or len(c['exc']) < int(n): return False
    return _sleeve_to(c, 'REDUCING', f"{len(c['exc'])} תקלות ב-{float(window_s) / 60:.0f} דקות: {str(err)[:80]}", now)


def sleeve_pnl(c, usd, budget=None, now=0.):
    """the sleeve's result of one interval (USD against holding cash). budget (USD, None or 0: not set): the drop from the best point that stops the sleeve;
    True when it is spent now. A spent budget stays spent (no automatic restart), also after a restart of the program."""
    c['cum'] = round(float(c.get('cum') or 0.) + float(usd), 6); c['peak'] = round(max(float(c.get('peak') or 0.), c['cum']), 6); c['dd'] = round(c['peak'] - c['cum'], 6)
    if not budget or float(budget) <= 0 or c.get('spent') or c['dd'] < float(budget): return False
    c['spent'] = dict(t=round(float(now), 1), dd=c['dd'], budget=float(budget)); _sleeve_to(c, 'HALTED', f"תקציב ההפסד נגמר: ירידה של {c['dd']:.2f}$ מתוך {float(budget):.2f}$", now); return True


def sleeve_tick(c, now, clear_s=900., n_resume=2):
    """once a step: a sleeve that went to REDUCING for exceptions comes back by itself after clear_s with none, at most n_resume times in 24 hours (then the
    owner's click); nothing else ends by itself. True when it is ACTIVE again now"""
    now = float(now)
    if c.get('state') != 'REDUCING' or c.get('spent') or c.get('stopped'): return False
    if c.get('exc') and now - float(c['exc'][-1]) < float(clear_s): return False
    if now - float(c.get('t') or now) < float(clear_s): return False
    c['resumes'] = [t for t in c.get('resumes') or [] if now - float(t) < 86400.]
    if len(c['resumes']) >= int(n_resume): c['wait'] = True; return False
    c['resumes'].append(round(now, 1)); c['exc'] = []; c.pop('wait', None); return _sleeve_to(c, 'ACTIVE', 'חזר לבד: אין תקלות', now)


def sleeve_cost(c, sr_cost, limit=.13, now=0.):
    """the cost speed limit: a sleeve whose measured cost is over limit Sharpe points a year takes no new real entries (SHADOW); back when it is under it"""
    c['cost'] = None if sr_cost is None else round(float(sr_cost), 4)
    if sr_cost is None or c.get('state') not in ('ACTIVE', 'SHADOW'): return False
    if float(sr_cost) > float(limit): return _sleeve_to(c, 'SHADOW', f'העלות הנמדדת {float(sr_cost):.2f} נקודות שארפ בשנה, מעל {float(limit):.2f}', now)
    return _sleeve_to(c, 'ACTIVE', 'העלות הנמדדת מתחת לגבול', now) if c.get('state') == 'SHADOW' else False


def sleeve_stop(c, now, why='עצרת את המסלול'):
    c['stopped'] = dict(t=round(float(now), 1)); return _sleeve_to(c, 'HALTED', why, now)


def sleeve_restart(c, now):
    """the owner's click (a ticket): the only way out of a spent loss budget or a stop; the budget counts from here"""
    c.update(spent=None, stopped=None, exc=[], peak=c.get('cum') or 0., dd=0.); c.pop('wait', None); return _sleeve_to(c, 'ACTIVE', 'הפעלת מחדש', now)


def sleeve_replay(c, d, t):
    """one act on a sleeve from the audit journal that the loaded books do not have (op 'stop', 'restart', 'budget' or 'state'), applied as it was; True when it is one"""
    op = d.get('op')
    if op == 'stop': sleeve_stop(c, t, d.get('why') or 'עצרת את המסלול')
    elif op == 'restart': sleeve_restart(c, t)
    elif op == 'budget': c['spent'] = d.get('spent') or dict(t=round(float(t), 1)); _sleeve_to(c, 'HALTED', d.get('why') or 'תקציב ההפסד נגמר', t)
    elif op == 'state':          # V0.11 last checks (S2E-E2): the controller's own change (faults, the cost limit, its return); never over a stop or a spent budget
        if c.get('spent') or c.get('stopped') or d.get('state') not in ('ACTIVE', 'REDUCING', 'SHADOW'): return False
        c.update({k: d[k] for k in ('exc', 'resumes', 'cost') if d.get(k) is not None}); return _sleeve_to(c, d['state'], d.get('why') or '', t)
    else: return False
    return True


def sleeve_blocks(c):
    """does the controller hold new entries of this sleeve now"""
    return isinstance(c, dict) and c.get('state') in ('REDUCING', 'SHADOW', 'HALTED')
