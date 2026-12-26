"""V0.11 stage 1, batch MB1A: the mechanism foundations of the rule-enforcement design (recommendations Part A, batch B1), part I.
M1  the typed switch registry and policy-as-data (app/policy.py, enforce.registry): every switch the code reads is declared (an AST scan of
    livebot, margin, the engine and the guardian), set_safety and the engine's setter refuse a value outside its declaration (closes the
    deferred E45/E46: kill_orders_h=0 blocked every buy for ever, stale_hold_s=0 turned the V0.08 guard off), widening a limit needs a
    reason, the order limits are monotone (a tighter limit set never allows an order the looser one denied), and with enforce.switch_gov on
    turning a safety switch off waits the 24-hour governance while turning one on applies at once (shadow by default: at once + a record).
M7  the persisted guard state (app/tradestate.py, enforce.guard_persist): a section of each account's state.json written in the same write
    as the books; 1,000 kill/restart cycles at random lines with restart delays from 1 s to 24 h match an independent no-crash reference;
    the first start on a stage-0 state.json initialises with no REDUCING and the same orders; a fallback to an older copy is rebuilt from
    the journal; demands of the guardian and the engine only add restrictions; TTL, liveness and decay rules.
T4  the audit journal (a hash chain that verifies), approval records (by user only), the manifest of code, frozen/ and policy settings (a
    record: shadow), and T3's renewal list of the real-money routes (built, nothing enforced).
Each check fails on the stage-0 code (the modules do not exist there, or the behaviour differs) and passes on the change; each switch off
gives stage 0 back. Throwaway folders, the in-process paper venue and mock amounts only: no internet, no keys, no real orders."""
import os, sys, json, time, copy, math, random, re, ast, shutil, tempfile, traceback
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, gapaudit as GA, consent as CNSN
try: import policy as PL
except ImportError: PL = None
try: import tradestate as TS
except ImportError: TS = None
try: import auditlog as AL
except ImportError: AL = None
import guardian as GD

OFF = dict(registry='off', guard_persist='off', audit='off', manifest_guard='off', switch_gov='off')


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


def journal(home): return AL.entries(home) if AL else []


class Stub:
    """the exchange API a restarted executor builds (never called: the test gives it the paper venue back)"""
    expire_mode = None
    def sync_time(self): pass
    def orders(self, *a, **k): return []


def mkenv(enforce=None, usd=1000., core=.5, **kw):
    E = Env(usd=usd, px=70000., core_target=core, cfg=(dict(enforce=enforce) if enforce is not None else None), **kw)
    E.cfg0 = dict(poll_sec=1, sleeves=dict(core=core is not None, bid=False, swing=False, lab=False)); E.cfg0.update(dict(enforce=enforce) if enforce is not None else {})
    return E


def stamps(E, alive):
    """the raisers' own liveness stamps on disk (the guardian's lock, the engine's heartbeat), fresh or old as alive(src) says, at the test's clock"""
    for src_, f_ in (('guardian', 'guardian.lock'), ('engine', 'heartbeat.csv')):
        p_ = os.path.join(E.home, 'state', f_)
        if not os.path.exists(p_): open(p_, 'w').close()
        t_ = E.T[0] if (alive is not None and alive(src_)) else E.T[0] - 100000
        os.utime(p_, (t_, t_))


def restart(E, alive=None, enforce='keep'):
    """the process dies (its memory is gone) and starts again on the same folder; the exchange (the paper venue) is the same"""
    if enforce != 'keep': E.cfg0['enforce'] = enforce
    stamps(E, alive); old = E.bot
    b = LB.LiveBot(E.home, cfg=copy.deepcopy(E.cfg0), notify=E.msgs.append, clock=E.clock, sim_quote=E.quote, log=lambda *a: None, api_factory=lambda k, s: Stub())
    b.curves = None; b.venue = old.venue; b.set_plan(E.plan); b.px_live = (E.P[0], E.T[0]); E.bot = b
    return b


def orders(E): return [(o['side'], round(o['qty'], 8), round(o['price'], 2), o['status']) for o in E.bot.venue.ords.values()]


# ================================================================ M1: the registry
def m1_scan():
    """every key the code reads is declared: self.safe / b.safe (live; margin.py: margin), ES() and cfgv('engine_safety') (engine), the guardian's DEF"""
    R = PL.registry(); live, marg, eng = set(), set(), set()
    for f in sorted(os.listdir(APP)):
        if not f.endswith('.py'): continue
        t = ast.parse(src(f))
        for n in ast.walk(t):
            if not isinstance(n, ast.Call) or not n.args or not isinstance(n.args[0], ast.Constant) or not isinstance(n.args[0].value, str): continue
            if isinstance(n.func, ast.Attribute) and n.func.attr in ('safe', '_lsafe'):
                k = n.args[0].value
                if f == 'margin.py' or (f == 'engine.py' and k in ('auto_down_only',)): marg.add(k)
                else: live.add(k)
            if f == 'engine.py' and isinstance(n.func, ast.Name) and n.func.id == 'ES': eng.add(n.args[0].value)
            if f == 'engine.py' and isinstance(n.func, ast.Name) and n.func.id == 'cfgv' and len(n.args) > 1 and n.args[0].value == 'engine_safety' and isinstance(n.args[1], ast.Constant): eng.add(n.args[1].value)
    miss = sorted(['live.safety.' + k for k in live if 'live.safety.' + k not in R] + ['margin.safety.' + k for k in marg if 'margin.safety.' + k not in R]
                  + ['engine_safety.' + k for k in eng if 'engine_safety.' + k not in R] + ['guardian.' + k for k in GD.DEF if 'guardian.' + k not in R])
    e45 = ('sync_gate', 'sync_isolate', 'fills_monotonic', 'manage_manual', 'own_capital', 'core_retry', 'no_min_flip', 'halt_phrases', 'dq_pause', 'exec_auto', 'hv_reject_backoff',
           'hv_test_alert', 'under_target_alert', 'core_resize_on_budget', 'dd_flow_adjusted', 'scen_shadow', 'test_sell_fallback')
    check(f'M1a. an AST scan finds every switch the code reads ({len(live)} live, {len(marg)} margin, {len(eng)} engine, {len(GD.DEF)} guardian) and every one is declared in the '
          'registry (the 17 the executor read without a declaration, deferred E45, among them)', len(live) >= 150 and len(eng) >= 100 and not miss and all('live.safety.' + k in R for k in e45), miss[:12])
    fields = ('key', 'scope', 'type', 'default', 'lo', 'hi', 'values', 'off_means', 'deny', 'risk', 'since', 'expires')
    bad = [k for k, e in R.items() if not all(f in e for f in fields) or e['type'] not in ('bool', 'int', 'float', 'mode', 'enum', 'json') or not e['off_means']
           or (e['type'] in ('int', 'float') and (e['lo'] is None or e['hi'] is None)) or (e['type'] in ('mode', 'enum') and not e['values'])]
    lim = {k: e for k, e in R.items() if e['scope'] == 'limit'}
    check('M1b. each entry is typed, with its range or values, its default, what off gives back, whether it can deny an entry and the direction of risk; each limit has its written '
          'interpretation; enforce.* (registry, guard_persist, audit: on; manifest_guard, switch_gov: shadow) are new and reviewed by V0.13',
          not bad and len(lim) >= 12 and all(e['interp'] for e in lim.values()) and R['live.safety.kill_switch']['deny'] is True and R['live.safety.orders_life']['deny'] is False
          and {k: R['enforce.' + k]['default'] for k in PL.ENFORCE} == dict(registry='on', guard_persist='on', audit='on', manifest_guard='shadow', switch_gov='shadow', hygiene='on',        # V0.11 MB1B: + hygiene (X2, research only)
                                                                            gate='shadow', states='shadow', integrity_mode='stage0', post_trade='shadow', late_target='shadow', phone='shadow',      # V0.11 stage 2 (S2A): + the gate, the states, the monitors, the phone
                                                                            **{'gate.' + c_: 'shadow' for c_ in ('state', 'plan', 'safety', 'exch', 'side_size', 'inflight', 'budget', 'cash', 'exposure', 'dup_intent', 'collar', 'flow', 'venue', 'clock', 'envelope', 'pair')},
                                                                            collar='shadow', flow_brake='shadow', headroom='shadow', venue='on', venue_freeze='shadow', sentinel='shadow',      # V0.11 stage 2 (S2B): + B3
                                                                            lookup_before_resend='on', intent_ids='shadow', order_fsm='shadow', envelope='shadow', sleeve_ctl='shadow', harm='shadow',      # V0.11 stage 2 (S2C): + B4 (the lookup ships on by the design: it can only delay a buy)
                                                                            slo='on', slo_freeze='shadow', dq='shadow', decision_feed='shadow', asof='on', collect='on', drills='on', privacy='on', security='on', security_act='shadow',      # V0.11 stage 2 (S2D): + B5 (what may refuse or hold ships in shadow)
                                                                            twins='shadow', hv_move_cash='shadow', demote_by_owner='shadow', raise_by_owner='on',      # V0.11 stage 2 (S2E): + the twins, the proposals in place of the automatic moves (raise_by_owner on: the owner's decision in the S2E fix round: it withholds only automatic raises)
                                                                            glide='off', band_pid='shadow')      # V0.11 stage 2 (S2F): + the glide dial (the owner's option, off) and the second 4-hour band (a record, weight 0)
          and all(R['enforce.' + k]['expires'] == 'V0.13' for k in PL.ENFORCE) and R['enforce.manifest_guard']['deny'] and R['enforce.switch_gov']['deny'] and not R['enforce.guard_persist']['deny'], bad[:6])


def m1_validate():
    cases = [('live.safety.kill_orders_h', 0), ('live.safety.kill_orders_h', -3), ('live.safety.kill_orders_h', 2.5), ('live.safety.kill_rejects_30m', 0), ('live.safety.stale_hold_s', 0),
             ('live.safety.min_buffer', .5), ('live.safety.hv_release_h', -1), ('live.safety.quote_policy', 'anything'), ('live.safety.loss_stop', 'maybe'), ('live.max_order_usd', -5),
             ('live.max_equity_usd', -1), ('live.safety.kill_switch', 'perhaps'), ('live.safety.kill_orders_h', True), ('live.safety.plan_max_age_s', float('nan')), ('guardian.every_s', 0)]
    out = {f'{k}={v}': PL.validate(k, v) for k, v in cases}
    good = [PL.validate('live.safety.kill_orders_h', '20'), PL.validate('live.safety.kill_switch', 'false'), PL.validate('live.safety.plan_max_age_s', 0), PL.validate('live.max_order_usd', 0),
            PL.validate('live.safety.quote_policy', 'inside_peg'), PL.validate('enforce.manifest_guard', 'on')]
    check('M1c. out-of-range and mistyped values are refused with a code (bad_value / bad_type): kill_orders_h=0, stale_hold_s=0, min_buffer<1, a negative hv_release_h, '
          'negative caps, NaN, an unknown enum; a value is normalised to its type (the text "false" is off, "20" is 20), 0 = off where declared; enforce.manifest_guard "on" '
          'waits for a later batch (not_yet)', all(not r['ok'] and r['code'] in ('bad_value', 'bad_type') for r in out.values())
          and good[0] == dict(ok=True, value=20) and good[1] == dict(ok=True, value=False) and good[2]['ok'] and good[3]['ok'] and good[4]['ok'] and good[5]['code'] == 'not_yet',
          {k: v.get('code') for k, v in out.items() if v['ok']})


def m1_setsafety():
    E = mkenv(); b = E.bot; k0 = b.safe('kill_orders_h', 12)
    r0 = b.set_safety('kill_orders_h', 0, 'reason given here'); r1 = b.set_safety('stale_hold_s', 0, 'reason given here'); r2 = b.set_safety('hv_release_h', -1)
    E0 = mkenv(enforce=OFF); b0 = E0.bot; s0 = b0.set_safety('kill_orders_h', 0, 'reason given here'); s1 = b0.set_safety('manage_manual', False, 'reason given here')
    check('M1d. E45/E46 closed: set_safety refuses kill_orders_h=0 (stage 0 took it and blocked every buy for ever), stale_hold_s=0 and a negative hv_release_h, with code bad_value, '
          'and nothing changes; enforce.registry off = stage 0 (accepted)', not r0['ok'] and r0.get('code') == 'bad_value' and not r1['ok'] and not r2['ok'] and b.safe('kill_orders_h', 12) == k0
          and b.safe('stale_hold_s', 900) == 900 and s0['ok'] and b0.safe('kill_orders_h') == 0 and not s1['ok'], (r0, r1, r2, s0, s1))
    # stage 0 with kill_orders_h=0: one order in the hour trips the kill switch (the bug); the refused value never reaches the executor
    E0.step(3); kill0 = any(h['kind'] == 'kill' for h in b0.st['halts'])
    a = b.set_safety('manage_manual', False, 'reason given here'); c = b.set_safety('kill_orders_h', 30); d = b.set_safety('kill_orders_h', 30, 'more room for the chase'); e_ = b.set_safety('kill_orders_h', 6)
    check('M1e. a switch the executor read without a declaration (manage_manual) can now be set from the page (stage 0: "unknown switch"); widening a limit (kill_orders_h 12 -> 30) needs '
          'a reason, tightening it does not; with stage 0 kill_orders_h=0 tripped the kill switch at the first orders', a['ok'] and not c['ok'] and d['ok'] and e_['ok'] and b.safe('kill_orders_h') == 6 and kill0,
          (a, c, d, e_, kill0))
    Es = mkenv(enforce=dict(registry='shadow')); bs = Es.bot; rs = bs.set_safety('kill_orders_h', 0, 'reason given here')
    J = [x for x in journal(Es.home) if x['kind'] == 'registry']
    check('M1f. enforce.registry shadow: the invalid value is accepted as in stage 0 and the refusal it would have made is journaled (would_refuse)', rs['ok'] and bs.safe('kill_orders_h') == 0
          and J and J[-1]['data'].get('op') == 'would_refuse' and J[-1]['data'].get('code') == 'bad_value', (rs, J[-1:]))
    Eb = mkenv(safety=dict(kill_orders_h=0, stale_hold_s=0)); bb = Eb.bot
    check('M1g. values already in the settings that fail their declaration are reported once at the start (an event and a journal line) and left as they are (no behaviour change at load)',
          bb.safe('kill_orders_h') == 0 and {x['key'] for x in bb.st.get('bad_settings') or []} == {'kill_orders_h', 'stale_hold_s'}
          and any('ערך לא חוקי' in e['text'] for e in bb.st['events']) and any(x['kind'] == 'registry' and x['data'].get('op') == 'bad_values' for x in journal(Eb.home)), bb.st.get('bad_settings'))


def m1_monotone():
    rng = random.Random(7); viol = []; n_ok = 0
    for i in range(4000):
        L = dict(max_order_usd=rng.choice([0, rng.uniform(5, 500)]), max_equity_usd=rng.choice([0, rng.uniform(50, 5000)]), max_orders_per_day=rng.randint(1, 60), kill_orders_h=rng.randint(1, 40),
                 price_check_pct=rng.uniform(.2, 5), swing_max_share=rng.uniform(.01, .5), lab_share_cap=rng.uniform(.01, .5))
        T = dict(L)
        for k in rng.sample(sorted(L), rng.randint(1, len(L))):            # tighten some limits (a cap of 0 = none becomes a cap)
            if k in ('max_order_usd', 'max_equity_usd'): T[k] = rng.uniform(1, (L[k] or 1000.)) if L[k] == 0 else L[k] * rng.uniform(.1, 1)
            elif k in ('max_orders_per_day', 'kill_orders_h'): T[k] = max(1, int(L[k] * rng.uniform(.1, 1)))
            else: T[k] = L[k] * rng.uniform(.1, 1)
        o = dict(usd=rng.uniform(1, 300), equity_after=rng.uniform(10, 2000), n_today=rng.randint(0, 20), n_hour=rng.randint(0, 8), px_gap_pct=rng.uniform(-1.5, 1.5),
                 sleeve=rng.choice(['core', 'swing', 'lab', 'harvest']), share_after=rng.uniform(0, .3))
        if not PL.tighter(T, L): viol.append(('order', i, L, T)); continue
        if PL.allows(o, T) == [] and PL.allows(o, L) != []: viol.append((i, L, T, o))
        n_ok += PL.allows(o, T) == []
    check('M1h. monotonicity (4,000 random pairs of limit sets, one tighter, and random risk-adding orders): every order the tighter set allows, the looser one allows too, and '
          'tighter() orders the pairs', not viol and n_ok > 100, viol[:2])


def m1_guardian():
    h = tempfile.mkdtemp(prefix='mb1g_'); EG.HOMES.append(h); os.makedirs(h + '/state')
    g = GD.Guardian(h, cfg=dict(every_s=0, stall_min=0))
    rows = [json.loads(x) for x in open(h + '/state/guardian.jsonl', encoding='utf-8')] if os.path.exists(h + '/state/guardian.jsonl') else []
    json.dump(dict(enforce=dict(registry='off')), open(h + '/config.json', 'w')); g0 = GD.Guardian(h, cfg=dict(every_s=0, stall_min=0))
    check('M1i. the guardian\'s config reader checks its settings: every_s=0 (a loop with no pause) takes its default, stall_min=0 is recorded (bad_value) and left as it is; '
          'enforce.registry off = stage 0 (every_s stays 0)', g.cfg['every_s'] == 60 and g.cfg['stall_min'] == 0 and {r.get('key') for r in rows if r.get('ev') == 'bad_value'} == {'every_s', 'stall_min'}
          and g0.cfg['every_s'] == 0, (g.cfg, rows))


sect('M1 scan', m1_scan)
sect('M1 validate', m1_validate)
sect('M1 set_safety', m1_setsafety)
sect('M1 monotone', m1_monotone)
sect('M1 guardian', m1_guardian)


# ================================================================ M7: the persisted guard state
def strip(g): return {k: v for k, v in (g or {}).items() if k not in ('boots', 'boot_t', 'at')}       # 'at': the time of the last write (a start may write too)


def close(a, b, tol=1e-9):
    if isinstance(a, dict) and isinstance(b, dict): return set(a) == set(b) and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list): return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool): return abs(a - b) <= tol * max(1., abs(a), abs(b))
    return a == b


def oracle(g, now, alive):
    """an independent no-crash reference: the persisted section after the same time passed with no event"""
    r = copy.deepcopy(g); now = float(now)
    for sec, op in (('holds', 'hold_end'), ('overrides', 'override_end'), ('approvals', 'approval_end')): r[sec] = {k: v for k, v in r[sec].items() if now < float(v['until'])}
    for e in r['ewma'].values():
        dt = max(0., now - float(e['t']))
        if dt > 0 and e['hl_s'] > 0: e['v'] = float(e['v']) * math.pow(.5, dt / float(e['hl_s']))
        e['t'] = now
    for k, c in list(r['causes'].items()):
        if c['kind'] in ('money', 'owner') or c.get('ttl_s') is None or now - float(c['last']) <= float(c['ttl_s']): continue
        if alive(c['src']): r['causes'].pop(k); r['cleared'] = (r['cleared'] + [dict(name=k, t=round(now, 3), by='ttl')])[-50:]
        elif not c.get('stale'): c['stale'] = True
    return r


class KillNow(BaseException): pass


_APPR = os.path.realpath(APP); _FC = {}


def run_killed(fn, n):
    """fn() with the process killed at its n-th executed line of the bot's own code (an exception nothing in the bot catches)"""
    cnt = [0]

    def local(frame, ev, arg):
        if ev == 'line':
            cnt[0] += 1
            if cnt[0] >= n: raise KillNow()
        return local

    def glob(frame, ev, arg):
        f = frame.f_code.co_filename; x = _FC.get(f)
        if x is None: x = _FC[f] = os.path.dirname(os.path.realpath(f)) == _APPR
        return local if x else None
    sys.settrace(glob)
    try: fn(); return False
    except KillNow: return True
    finally: sys.settrace(None)


def m7_cycles():
    N = 1000; rng = random.Random(20261217); E = mkenv(); E.step(2)
    mism, lost_halt, buys_kill, kills, hows, armed_n, late = [], [], [], 0, {}, 0, 0
    for i in range(N):
        b = E.bot; now = E.T[0]; g = b.st['guard_state']; r = rng.random()
        if r < .2: TS.demand(b.dir, 'guardian', rng.choice(['guardian_stall', 'guardian_exec_stall']), ttl_s=rng.choice([60, 180, 600]), why='test', now=now)
        elif r < .3: TS.demand(b.dir, 'engine', 'l2_freeze', ttl_s=rng.choice([180, 900]), why='test', now=now)
        elif r < .36: TS.demand(b.dir, 'engine', f'money_{i % 3}', kind='money', why='test', now=now)
        elif r < .48: TS.set_hold(g, rng.choice(['collar', 'velocity']), now + rng.uniform(60, 7200), now)
        elif r < .56: TS.set_override(g, 'ov_x', now + rng.uniform(60, 7200), now)
        elif r < .62: TS.set_approval(g, f'ap{i % 4}', now + rng.uniform(600, 86400 * 2), 'test', now)
        elif r < .72: TS.ewma_update(g, 'flow', rng.uniform(0, 5), now, 1800.)
        elif r < .82 and not any(h['kind'] == 'kill' for h in b.st['halts']): b.st['halts'].append(dict(kind='kill', reason='בדיקה', t=now, last=now, entry_only=True))
        if rng.random() < .5: b.save()
        E.P[0] = 70000. * (1 + rng.uniform(-.01, .01))
        k = run_killed(lambda: E.step(rng.randint(1, 3)), rng.randint(1, 12000)); kills += k          # 1 to 3 steps are 2,900 to 11,700 lines in stage 2 (at 4,000 nearly every kill came before the step's own save)
        disk = json.load(open(b.dir + '/state.json', encoding='utf-8')); late += bool(k and float(disk.get('saved_at') or 0) > now)
        E.T[0] += math.exp(rng.uniform(0., math.log(86400.))); t1 = E.T[0]
        fl = dict(guardian=rng.random() < .5, engine=rng.random() < .5); alive = lambda s_, f=fl: bool(f.get(s_))
        ref = oracle(disk['guard_state'], t1, alive)
        b2 = restart(E, alive); got = b2.st['guard_state']
        armed_n += bool(ref['causes'] or ref['holds'])
        if not close(strip(got), strip(ref)) or got['boots'] != int(disk['guard_state'].get('boots') or 0) + 1 or not any(abs(float(got.get('at') or 0) - float(x or 0)) < .002 for x in (disk['guard_state'].get('at'), b2.st.get('saved_at'))):
            sg_, sr_ = strip(got), strip(ref); mism.append((i, k, got['boots'], disk['guard_state'].get('boots'), {x: (str(sg_.get(x))[:160], str(sr_.get(x))[:160]) for x in set(sg_) | set(sr_) if not close(sg_.get(x), sr_.get(x))}))
        bt_ = [x for x in journal(E.home) if x['kind'] == 'guard' and (x['data'] or {}).get('op') == 'boot']; hw_ = (bt_[-1]['data'].get('how') if bt_ else None); hows[hw_] = hows.get(hw_, 0) + 1
        if b2.st['halts'] != disk['halts'] or (b2.st.get('overrides') or {}) != (disk.get('overrides') or {}): lost_halt.append(i)
        kh = [h for h in disk['halts'] if h['kind'] == 'kill' and t1 - float(h.get('last') or h['t']) <= LB.ENTRY_HALT_S - 60]
        if kh:
            nb = sum(1 for o in b2.venue.ords.values() if o['side'] == 'buy'); E.step(1, dt=5.)
            if sum(1 for o in b2.venue.ords.values() if o['side'] == 'buy') != nb or not any(h['kind'] == 'kill' for h in E.bot.st['halts']): buys_kill.append(i)
    check(f'M7a. {N} kill/restart cycles at random lines ({kills} killed inside a step, {late} of them after a save of it), restart delays from 1 s to 24 h, with causes, holds, overrides, approvals, EWMAs and the kill '
          f'switch armed at random ({armed_n} restarts with a guard armed): the restored guard state equals an independent reference of the same elapsed time with no crash, every '
          'cycle; the restart counter grows by one', N == 1000 and kills > 500 and late > 100 and armed_n > 300 and not mism and hows.get('restored') == N, (mism[:3], hows, kills, late, armed_n))
    check('M7b. ... the stage-0 guards (halts, overrides) come back exactly as written, and 0 risk-adding orders come from a kill switch that should have stayed armed after the restart',
          not lost_halt and not buys_kill, (lost_halt[:5], buys_kill[:5]))


def m7_first_and_equiv():
    def run(hm, enforce_after):
        E = mkenv(enforce=OFF); E.bot.st['halt_mode'] = hm; E.harvest_on(100.); E.step(3); E.LOW[0] = 68500.; E.step(2)       # stage 0 writes the books
        disk = json.load(open(E.bot.dir + '/state.json', encoding='utf-8')); b = restart(E, enforce=enforce_after)
        for j in range(6): E.P[0] = 70000. * (1 + .004 * ((-1) ** j)); E.step(2)
        return E, b, disk
    res = {}
    for hm in ('warn', 'entry', 'stop'):
        E1, b1, d1 = run(hm, None); E0, b0, d0 = run(hm, OFF)
        g = b1.st.get('guard_state') or {}
        res[hm] = dict(same=orders(E1) == orders(E0), init=(g.get('init') or {}).get('how'), causes=g.get('causes'), stage0=('guard_state' not in d1 and 'guard_state' not in b0.st),
                       keys=set(b1.st) - set(b0.st))
    check('M7c. the first start on a stage-0 state.json (no guard section, no guard_since): the section is initialised from it (how stage0) with no cause at all (no REDUCING), and the '
          'orders that follow equal stage 0\'s, under each halt_mode (warn, entry, stop); guard_persist off writes no section (stage 0)',
          all(r['same'] and r['init'] == 'stage0' and r['causes'] == {} and r['stage0'] and r['keys'] <= {'guard_state', 'guard_since'} for r in res.values()), res)


def m7_equiv_switches():
    """off- and shadow-equivalence of every enforce key of this batch, under each halt_mode (a demand and a page setting on the way)"""
    def run(hm, en):
        E = mkenv(enforce=en); b = E.bot; b.st['halt_mode'] = hm; E.harvest_on(100.); E.step(2)
        TS.demand(b.dir, 'guardian', 'guardian_stall', ttl_s=180, why='test', now=E.T[0]); TS.demand(b.dir, 'engine', 'money_x', kind='money', why='test', now=E.T[0])
        b.set_safety('kill_orders_h', 20, 'a reason for it'); E.LOW[0] = 68500.; E.step(3)
        for j in range(5): E.P[0] = 70000. * (1 + .005 * ((-1) ** j)); E.step(2)
        return orders(E), b
    out = {}
    for hm in ('warn', 'entry', 'stop'):
        o0, b0 = run(hm, OFF); o1, b1 = run(hm, None)
        out[hm] = dict(same=o0 == o1, off_nothing=('guard_state' not in b0.st and not os.path.exists(os.path.join(b0.home, 'state', 'audit.jsonl'))),
                       on_recorded=bool((b1.st.get('guard_state') or {}).get('causes')) and os.path.exists(os.path.join(b1.home, 'state', 'audit.jsonl')))
    check('M7d. off- and shadow-equivalence: with every enforce key of this batch at its default (records, shadow) the orders equal those with all of them off (stage 0), under '
          'warn, entry and stop, while a guardian and a money-rule demand are recorded; all off writes no guard section and no journal', all(all(v.values()) for v in out.values()), out)


def m7_kill_between():
    E = mkenv(core=None); b = E.bot; E.step(1); seen = {}
    orig = b.venue.place
    TS.demand(b.dir, 'guardian', 'guardian_stall', ttl_s=600, why='test', now=E.T[0])

    def place_and_die(*a, **k):
        st = json.load(open(b.dir + '/state.json', encoding='utf-8')); seen['st'] = st; raise KillNow()
    sv = LB.SimVenue; E.harvest_on(100.)
    LB.SimVenue = type('SV', (), {})               # the write-ahead runs for a real venue only (the paper venue of the harness is both): a real one here
    b.venue.place = place_and_die
    try: E.step(3)
    except KillNow: pass
    finally: LB.SimVenue = sv; b.venue.place = orig
    st = seen.get('st') or {}; g = st.get('guard_state') or {}
    wal = [c for c, r in (st.get('orders') or {}).items() if r.get('sleeve') == 'harvest' and r.get('side') == 'buy']
    E.T[0] += 30; b2 = restart(E); g2 = b2.st['guard_state']
    bt_ = [x for x in journal(E.home) if x['kind'] == 'guard' and (x['data'] or {}).get('op') == 'boot']
    check('M7e. killed between the write-ahead of a real order and its send: the books, the WAL order and the guard state come from the same write (guard.at == saved_at), and after '
          'the restart the guard state is that write\'s (how restored, not a fallback)', st and abs(float(g.get('at') or 0) - float(st.get('saved_at') or -1)) < .002 and bt_ and bt_[-1]['data'].get('how') == 'restored'
          and g2.get('at') == g.get('at') and g2['boots'] == g['boots'] + 1 and b2.st['orders'].keys() == st['orders'].keys() and len(wal) == 1 and 'guardian_stall' in g.get('causes', {})
          and 'guardian_stall' in g2['causes'], (g.get('at'), st.get('saved_at'), len(wal), list(g.get('causes') or {})))


def m7_fallback():
    E = mkenv(); b = E.bot; E.step(2); b.st['_gen_t'] = 0; b.save()          # state.json.1 = this write
    t_copy = json.load(open(b.dir + '/state.json.1', encoding='utf-8'))['saved_at']
    E.T[0] += 60; TS.demand(b.dir, 'engine', 'money_after_copy', kind='money', why='test', now=E.T[0]); E.step(1)
    b.st['halts'].append(dict(kind='kill', reason='בדיקה', t=E.T[0], last=E.T[0], entry_only=True)); b._event('halt', 'מתג עצירה (בדיקה)', code='kill_switch'); E.step(1)
    open(b.dir + '/state.json', 'w').write('{broken')                                                      # the power cut
    E.T[0] += 120; b2 = restart(E); g = b2.st['guard_state']
    bl = [x for x in blocks(b2) if x['code'] == 'guard_fallback_would']
    check('M7f. an unreadable state.json with a readable .1: the guard state is .1\'s plus the journal\'s later changes (a money-rule demand applied after the copy), guard_fallback is '
          'recorded (owner-only; a would-transition line and an alert while M3 is not built), the halt raised after the copy is listed, and S0-17\'s own path decides the books',
          (b2._restored or {}).get('name') == 'state.json.1' and 'money_after_copy' in g['causes'] and g['causes'].get('guard_fallback', {}).get('kind') == 'owner'
          and (g.get('init') or {}).get('how') == 'fallback' and bl and any(x.get('code') == 'kill_switch' for x in g.get('lost') or []) and t_copy and 'kill' not in [h['kind'] for h in b2.st['halts']],
          (g.get('causes'), g.get('lost'), (b2._restored or {}).get('name')))
    E2 = mkenv(); b3 = E2.bot; E2.step(1); TS.demand(b3.dir, 'guardian', 'guardian_stall', ttl_s=600, why='test', now=E2.T[0]); E2.step(1)
    st = json.load(open(b3.dir + '/state.json', encoding='utf-8')); st['guard_state'] = {'v': 1, 'causes': 'garbage'}; json.dump(st, open(b3.dir + '/state.json', 'w'))
    b4 = restart(E2); g4 = b4.st['guard_state']
    check('M7g. a section that fails its schema while guard_since says V0.11 wrote it is rebuilt from the journal (the guardian\'s cause comes back) with guard_fallback, never read as defaults',
          'guardian_stall' in g4['causes'] and 'guard_fallback' in g4['causes'] and (g4.get('init') or {}).get('how') == 'fallback', g4.get('causes'))


def m7_accounts_demands():
    E = mkenv(); b = E.bot
    h = E.home; b2 = LB.LiveBot(h, cfg=dict(poll_sec=1), clock=E.clock, sim_quote=E.quote, log=lambda *a: None, name='acct2'); b2.set_mode('shadow', usd=500.)
    TS.demand(b2.dir, 'guardian', 'guardian_exec_stall', ttl_s=180, why='test', now=E.T[0]); b2.set_plan(E.plan); b2.step(); E.step(1)
    check('M7h. two accounts: each keeps its own guard state in its own state.json (a demand to one account does not reach the other)',
          'guardian_exec_stall' in b2.st['guard_state']['causes'] and 'guardian_exec_stall' not in b.st['guard_state']['causes'] and b2.dir != b.dir, (b.st['guard_state']['causes'], b2.st['guard_state']['causes']))
    TS.demand(b.dir, 'guardian', 'guardian_stall', ttl_s=600, why='test', now=E.T[0])
    with open(TS.dpath(b.dir, 'guardian'), 'a', encoding='utf-8') as f: f.write(json.dumps(dict(id='x', src='guardian', cause='guardian_stall', kind='integrity', op='clear', t=E.T[0])) + '\n')
    with open(TS.dpath(b.dir, 'engine'), 'a', encoding='utf-8') as f: f.write(json.dumps(dict(id='y', src='engine', cause='guard_fallback', kind='owner', op='add', t=E.T[0])) + '\n')
    nb = len(blocks(b)); E.step(1); c1 = dict(b.st['guard_state']['causes']); E.T[0] += 20; b3 = restart(E, alive=lambda s: True); c2 = dict(b3.st['guard_state']['causes'])
    ref = [x for x in journal(E.home) if x['kind'] == 'guard' and x['data'].get('op') == 'refused']
    check('M7i. a guardian demand is applied at the start of the next step, before any order (a would line in the ledger), and survives a restart; a demand that tries to lift a block '
          '(op clear) or to set the owner-only guard_fallback is refused and journaled', 'guardian_stall' in c1 and 'guardian_stall' in c2 and 'guard_fallback' not in c1 and len(ref) >= 2
          and any(x['code'] == 'demand_would' for x in blocks(b)[nb:]), (c1, c2, len(ref)))


def m7_ttl_decay():
    E = mkenv(); b = E.bot; t0 = E.T[0]
    TS.demand(b.dir, 'engine', 'l2_freeze', ttl_s=180, why='test', now=t0); TS.demand(b.dir, 'engine', 'money_rule', kind='money', why='test', now=t0); E.step(1)
    live_ = dict(engine=True); b.alive_fn = lambda s: live_.get(s, False)
    E.T[0] = t0 + 400; live_['engine'] = False; E.step(1); stale = dict(b.st['guard_state']['causes'])
    live_['engine'] = True; E.step(1); fresh = dict(b.st['guard_state']['causes'])
    check('M7j. an engine (L2-like) demand whose refreshes stop while the engine\'s own stamp is fresh clears after its TTL; with a stale engine it stays (a dead raiser is never a '
          'cleared cause); a money-rule demand outlives its TTL (only the owner ends it)', 'l2_freeze' in stale and stale['l2_freeze'].get('stale') and 'l2_freeze' not in fresh and 'money_rule' in fresh
          and any(x['data'].get('op') == 'clear' and x['data'].get('name') == 'l2_freeze' for x in journal(E.home) if x['kind'] == 'guard'), (stale, fresh))
    g = b.st['guard_state']; now = E.T[0]; TS.ewma_update(g, 'flow', 4., now, 1800.); TS.set_hold(g, 'collar', now + 1800, now); TS.set_override(g, 'ov', now + 3600, now); b.save()
    E.T[0] = now + 86400; b2 = restart(E, alive=lambda s: True); g2 = b2.st['guard_state']
    check('M7k. a 24-hour restart: the flow EWMA has decayed by its half-life over the elapsed time (4 x 0.5^48), the 30-minute hold and the 1-hour override have expired, the '
          'money-rule cause is still there', abs(g2['ewma']['flow']['v'] - 4. * .5 ** 48) < 1e-18 and 'collar' not in g2['holds'] and 'ov' not in g2['overrides'] and 'money_rule' in g2['causes'],
          (g2['ewma'], g2['holds'], list(g2['causes'])))
    Eo = mkenv(enforce=dict(guard_persist='off')); Eo.step(2)
    check('M7l. enforce.guard_persist off: no guard section, no demand read (stage 0)', 'guard_state' not in Eo.bot.st and 'guard_since' not in Eo.bot.st)


sect('M7 cycles', m7_cycles)
sect('M7 first start', m7_first_and_equiv)
sect('M7 equivalence', m7_equiv_switches)
sect('M7 kill between', m7_kill_between)
sect('M7 fallback', m7_fallback)
sect('M7 accounts and demands', m7_accounts_demands)
sect('M7 ttl and decay', m7_ttl_decay)


# ================================================================ T4: the journal, approvals, manifest (unit level)
def t4_chain():
    h = tempfile.mkdtemp(prefix='mb1t_'); EG.HOMES.append(h); os.makedirs(h + '/state')
    for i in range(40): AL.append(h, 'guard', dict(op='cause', name=f'c{i}'), acct='main', t=1_800_000_000 + i * 3600)
    v0 = AL.verify(h); p = AL.jpath(h); L = open(p, encoding='utf-8').read().splitlines()
    o = json.loads(L[10]); o['data']['name'] = 'changed'; L2 = list(L); L2[10] = json.dumps(o, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    open(p, 'w', encoding='utf-8').write('\n'.join(L2) + '\n'); v1 = AL.verify(h)
    open(p, 'w', encoding='utf-8').write('\n'.join(L[:5] + L[6:]) + '\n'); v2 = AL.verify(h)
    open(p, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); AL._TAIL.clear()
    with open(p, 'a', encoding='utf-8') as f: f.write('{"seq": 41, "torn')                                      # a crash in the middle of a write
    AL.append(h, 'guard', dict(op='x'), t=1_800_000_000 + 41 * 3600); v3 = AL.verify(h)
    heads = [json.loads(x) for x in open(h + '/state/audit_heads.jsonl', encoding='utf-8')]
    check('T4a. the journal is a hash chain that verifies; editing a past line (not the last) or deleting one breaks verification at that line; a torn last line is moved aside '
          '(audit_torn.jsonl) and the chain goes on; the head of each UTC day is kept apart (day, count, hash: no account data)', v0['ok'] and v0['n'] == 40 and not v1['ok'] and v1['bad'] == 11
          and not v2['ok'] and v3['ok'] and v3['n'] == 41 and os.path.exists(h + '/state/audit_torn.jsonl') and len(heads) >= 1 and set(heads[0]) == {'day', 'n', 'head'}, (v0, v1, v2, v3, heads[:1]))
    a = AL.record_approval(h, 'safety', route='live:main', limits=dict(x=1), by='authority'); b = AL.record_approval(h, 'safety', route='live:main', limits=dict(x=1), by='ai')
    c = AL.record_approval(h, 'safety', route='live:main', limits=dict(x=1), by='user')
    rows = AL.approvals(h)
    check('T4b. an approval written with by other than user (authority, ai) is refused; the owner\'s is kept append-only with its journal line', not a['ok'] and a['code'] == 'not_user' and not b['ok'] and c['ok']
          and len(rows) == 1 and rows[0]['by'] == 'user' and any(x['kind'] == 'approval' for x in AL.entries(h)), (a, b, len(rows)))
    h2 = tempfile.mkdtemp(prefix='mb1m_'); EG.HOMES.append(h2); os.makedirs(h2 + '/state'); shutil.copytree(os.path.join(APP, '..', 'frozen'), h2 + '/frozen', ignore=shutil.ignore_patterns('__pycache__'))
    os.makedirs(h2 + '/app'); open(h2 + '/app/x.py', 'w').write('A = 1\n')
    m0 = AL.manifest(h2, dict(engine=dict(a=1), **{'live:main': dict(b=2)})); r0 = AL.check(h2, m0, 'shadow', version='v1')
    r1 = AL.check(h2, AL.manifest(h2, dict(engine=dict(a=1), **{'live:main': dict(b=3)})), 'shadow', version='v1'); r1b = AL.check(h2, AL.manifest(h2, dict(engine=dict(a=1), **{'live:main': dict(b=3)})), 'shadow', version='v1')
    open(h2 + '/app/x.py', 'w').write('A = 2\n'); m2 = AL.manifest(h2, dict(engine=dict(a=1), **{'live:main': dict(b=3)})); r2 = AL.check(h2, m2, 'shadow', version='v2')
    ap = AL.approve_pending(h2, m2, by='user'); r3 = AL.check(h2, m2, 'shadow', version='v2'); r4 = AL.check(h2, m2, 'off', version='v9')
    r5 = AL.check(h2, m2, 'shadow', version='v2', restore_id='rs1'); W = [x['kind'] for x in AL.entries(h2) if x['kind'].startswith('would_') or x['kind'] == 'manifest_bootstrap']
    check('T4c. the manifest (code, frozen/, each policy part): the first start records the baseline (bootstrap); a change of a part by another path is a would_halt record once (not '
          'again while unchanged); an upgrade (a new version) asks for one approval (would_wait) and after it the state is ok; a restore asks too; off = no check. Nothing is held.',
          r0['state'] == 'bootstrap' and r1['would'] == 'halt' and r1['diff'] == ['part:live:main'] and r1['new'] and not r1b['new'] and r2['would'] == 'wait' and 'code' in r2['diff']
          and ap['ok'] and r3['state'] == 'ok' and r4['state'] == 'off' and r5['would'] == 'wait' and W == ['manifest_bootstrap', 'would_halt', 'would_wait', 'would_wait'], (r0, r1, r2, r3, r5, W))
    L_, X_ = AL.classify_routes([dict(route='harvest_real:main', kind='harvest_real', acct='main'), dict(route='ai_authority', kind='ai_authority', acct='main', by='authority'),
                                 dict(route='swing', kind='swing', acct='main'), dict(route='live_on', kind='live_on', acct='main'), dict(route='one_real', kind='one_real', acct='main')],
                                gov_done=[dict(kind='harvest_real:main', result='הופעל', t='2026-12-01 10:00'), dict(kind='one_real', result='נכשל')],
                                consent_rows=[dict(kind='ai_authority', how='phrase', t='x'), dict(kind='swing', how='click', t='y')])
    check('T4d. T3\'s renewal list: the routes the owner turned on in the UI (the harvest through its 24-hour request, the swing by a click) are listed; the AI authority the authority '
          'turned on with a phrase it supplied itself is excluded; a route with no approval on record is excluded with its reason; the core\'s live consent is not a route',
          [x['route'] for x in L_] == ['harvest_real:main', 'swing'] and [x['route'] for x in X_] == ['ai_authority', 'one_real'], (L_, X_))


sect('T4 chain and manifest', t4_chain)


# ================================================================ the real engine: switch_gov, the manifest's paths, the renewal list, the views
def engine():
    home = EG.make_home()
    d = os.path.join(home, 'state', 'live'); os.makedirs(d, exist_ok=True)        # a stage-0 folder upgraded to V0.11: books written by the earlier code, real money on
    st0 = dict(mode='live', saved_at=1_790_000_000., started_at=1_789_000_000., start_equity=150., halts=[], pauses={}, orders={}, events=[], harvest=dict(LB.HV_DEF, mode='real', budget=50.))
    json.dump(st0, open(os.path.join(d, 'state.json'), 'w'))
    json.dump(dict(pending={}, done=[dict(kind='harvest_real:main', he='קציר', result='הופעל', t='2026-12-01 10:00')]), open(os.path.join(home, 'state', 'governance.json'), 'w'))
    open(os.path.join(home, 'state', 'consent_log.jsonl'), 'w').write(json.dumps(dict(t='2026-12-01 09:00:00', kind='harvest_real', he='קציר', how='click'), ensure_ascii=False) + '\n'
                                                                     + json.dumps(dict(t='2026-12-02 09:00:00', kind='ai_authority', he='AI', how='phrase'), ensure_ascii=False) + '\n')
    E = EG.import_engine(home); b = E.LVB
    E.AIB.st['authority'] = dict(on=True, at='2026-12-02 09:00'); E.LOOP.st.setdefault('authority', {})['ai_by_authority'] = True
    r = E.trail_boot(); M = AL.m_load(home); W = [x for x in AL.entries(home) if x['kind'] in ('would_wait', 'would_halt', 'manifest_bootstrap')]
    bl = [x for x in blocks(b) if x['code'] == 'manifest_would']; R = r.get('renewals') or {}
    check('T4e. a V0.11 upgrade from a stage-0 folder (books of the earlier code, real money live) with manifest_guard in shadow: the bootstrap baseline and exactly one would_wait '
          'record are written, the control page shows the pending approval, and nothing changes in trading: real money stays live, no halt, no pause',
          M.get('origin') == 'bootstrap' and [x['kind'] for x in W] == ['manifest_bootstrap', 'would_wait'] and (r.get('manifest') or {}).get('would') == 'wait' and bl
          and b.st['mode'] == 'live' and not b.st['halts'] and not b.st['pauses'] and E.control_view()['state']['manifest']['pending'] == ['bootstrap'], (r.get('manifest'), [x['kind'] for x in W], b.st['mode']))
    check('T4f. the renewal list is built at the first V0.11 start from the governance and consent logs: the harvest in real money the owner turned on is listed with a 30-day '
          'deadline; the AI authority the authority turned on with its own phrase is not; nothing is enforced', [x['route'] for x in R.get('listed') or []] == ['harvest_real:main']
          and [x['route'] for x in R.get('excluded') or []] == ['ai_authority'] and R.get('enforced') is False and R['deadline'] - R['t'] == 30 * 86400
          and E.trail_boot()['renewals']['t'] == R['t'], R)
    ap = E.trail_approve(dict(confirm=CNSN.CLICK)); E.TRAIL['t'] = 0; r2 = E.trail_tick()
    s1 = E.safety_switch_set(dict(scope='live', key='kill_orders_h', value=8, reason='')); E.TRAIL['t'] = 0; r3 = E.trail_tick()
    A = [x for x in AL.approvals(home) if x['kind'] == 'safety']
    check('T4g. the owner approves on the control page (consent manifest, a record by user); a page setting (kill_orders_h 12 -> 8) writes its approval and the account\'s new '
          'manifest part in one step and never reads as a change by another path', ap.get('ok') and (r2 or {}).get('state') == 'ok' and s1['ok'] and (r3 or {}).get('state') == 'ok'
          and A and A[-1]['limits'].get('kill_orders_h') == 8 and A[-1]['by'] == 'user' and 'live:main' in (A[-1]['manifest'] or {}), (ap, r2, s1, r3))
    b.cfg['safety']['kill_orders_h'] = 99; E.conf.setdefault('engine_safety', {})['one_down_only'] = False; E.TRAIL['t'] = 0; r4 = E.trail_tick(); b.cfg['safety']['kill_orders_h'] = 8; E.conf['engine_safety'].pop('one_down_only')
    check('T4h. a change to a listed key by any other path (a hand edit of an account\'s or the engine\'s settings) trips the guard: a would_halt record in shadow, nothing held',
          (r4 or {}).get('would') == 'halt' and set((r4 or {}).get('diff') or []) == {'part:engine', 'part:live:main'} and b.st['mode'] == 'live' and not b.st['halts'], r4)
    E.trail_approve(dict(confirm=CNSN.CLICK))
    # M1 in the engine: the registry and switch_gov
    e0 = E.safety_switch_set(dict(scope='engine', key='one_down_only', value='false', reason='a reason for it')); v0 = E.ES('one_down_only', True)
    E.safety_switch_set(dict(scope='engine', key='one_down_only', value=True)); e1 = E.safety_switch_set(dict(scope='engine', key='view_workers', value=0, reason='a reason for it'))
    check('M1j. the engine\'s switch setter checks the declaration: the text "false" turns a switch off (stage 0 took bool("false") = on), view_workers=0 (a switch ES() read '
          'without a declaration) is refused', e0['ok'] and v0 is False and e1.get('code') == 'bad_value', (e0, v0, e1))
    s_ = E.safety_switch_set(dict(scope='live', key='one_gate', value=False, reason='a reason for it')); ww = [x for x in AL.entries(home) if x['kind'] == 'would_wait' and (x['data'] or {}).get('what') == 'switch_gov']
    b.set_safety('one_gate', True)
    en = E.safety_switch_set(dict(scope='enforce', key='switch_gov', value='on')); off_ = E.safety_switch_set(dict(scope='live', key='one_gate', value=False, reason='a reason for it'))
    pend = b.safe('one_gate', True); on_ = E.safety_switch_set(dict(scope='live', key='kill_switch', value=True))
    b.set_safety('swing_real', True, 'a reason for it'); dn_ = E.safety_switch_set(dict(scope='live', key='swing_real', value=False, reason='a reason for it')); dn_v = b.safe('swing_real')
    G = json.load(open(os.path.join(home, 'state', 'governance.json'), encoding='utf-8')); p_ = G['pending'].get('safety:live:main:one_gate') or {}
    p_['at'] = time.time() - 1; json.dump(G, open(os.path.join(home, 'state', 'governance.json'), 'w'), ensure_ascii=False); E.gov_tick(); due = b.safe('one_gate', True)
    E.conf['enforce']['switch_gov'] = 'shadow'; b.set_safety('one_gate', True)
    check('M1k. enforce.switch_gov: shadow (the default) turns a safety switch off at once, as stage 0, and records the 24-hour request it would have made; on: turning it off '
          'creates the governance request (nothing changes until it is due, cancellable), turning one on applies at once (and turning off a switch whose ON raises risk, '
          'swing_real, applies at once too), and the due request applies by the same setter',
          s_['ok'] and ww and en['ok'] and off_.get('pending') and pend is True and on_['ok'] and p_.get('kind') == 'safety:live:main:one_gate' and due is False
          and dn_['ok'] and not dn_.get('pending') and dn_v is False, (s_, en, off_, pend, due, dn_))
    v = E.policy_view(); tv = E.trail_view()
    check('T4i. GET /api/policy is the registry with the values now (the management page reads it) and GET /api/trail the journal\'s check, the manifest, the approvals, the '
          'renewal list and each account\'s guard state', v['n'] >= 290 and {r_['key'] for r_ in v['rows']} >= {'enforce.registry', 'live.safety.kill_orders_h', 'engine_safety.one_down_only', 'guardian.stall_min', 'live.max_order_usd'}
          and tv['chain']['ok'] and tv['renewals'] and tv['guards']['main'] and "('/api/policy',policy_view)" in src('engine.py') and "('/api/trail',trail_view)" in src('engine.py'), (v['n'], tv['chain']))


sect('engine', engine)


# ================================================================ the registries and the switches
def registries():
    lb = src('livebot.py')
    lit = set(re.findall(r"(?<![a-z_])code='([a-z0-9_]+)'", lb)) | set(re.findall(r"self\._block\('([a-z0-9_]+)'", lb))
    lit = {c for c in lit if not c.endswith('_')}
    new_ = {'guard_fallback_would', 'demand_would', 'manifest_would'}
    imp = [ln for ln in lb.split('\n') if re.match(r'^(import|from) ', ln)]
    check('R1. the new would-codes are registered in the gap registry (the executor\'s and the engine\'s), and the executor imports what it imported before (policy, tradestate and '
          'auditlog are loaded only inside the functions that use them)', new_ <= set(GA.GATES) and (lit - set(LB.HV_CODES)) <= set(GA.GATES)
          and imp[0] == 'import re, json, os, time, math, threading, traceback, random, csv, calendar, copy' and len(imp) == 4, sorted((lit - set(LB.HV_CODES)) - set(GA.GATES)))
    no_net = all(not re.search(r'^\s*(import|from)\s+[^\n]*\b(urllib|http|socket|requests|cexapi|websockets)\b', src(f), re.M) for f in ('policy.py', 'tradestate.py', 'auditlog.py'))
    check('R2. the three new modules have no network code and place nothing', no_net and all('.place(' not in src(f) for f in ('policy.py', 'tradestate.py', 'auditlog.py')))
    cx = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv = cx.get('_doc_V0.11') or {}; en = cx.get('enforce') or {}
    check('R3. the switches: config.example.json has the enforce section (registry, guard_persist, audit on; manifest_guard, switch_gov shadow; never on by default for what can deny '
          'an entry) with its _doc, each one in _doc_V0.11; the control page has the manifest row and its consent kind', en.get('registry') == 'on' and en.get('guard_persist') == 'on'
          and en.get('audit') == 'on' and en.get('manifest_guard') == 'shadow' and en.get('switch_gov') == 'shadow' and all(k in en.get('_doc', '') for k in PL.ENFORCE)
          and all('enforce.' + k in dv for k in PL.ENFORCE) and 'manifest' in CNSN.KINDS and re.search(r'\bmanifest:\{', src('control.html')), en)


sect('registries', registries)
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
