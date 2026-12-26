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
