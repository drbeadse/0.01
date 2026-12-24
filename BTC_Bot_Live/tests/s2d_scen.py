"""V0.11 stage 2, batch S2D: the scenarios of the equivalence tests (not a test itself; tests/test_v011_s2d.py runs them and compares with
tests/fixtures/s2d_equiv.json, which `python3 tests/s2d_scen.py --record` wrote on the code BEFORE this batch).

executor()   what the executor does with a plan whose data-quality record is blocked (the clock, a failed check, old candles, two at once), with
             the two stage-1 switches on and off, when a new decision of the core buys or sells: every order, the pauses, the entry hold and the events; a refused key (401); a late daily decision;
engine(E)    what the engine writes and answers: a log line, a scrubbed text, alerts, the Telegram setup, the heartbeat, the self-check, a request
             that raises risk, a backup's content, the forwarded headline;
target(E)    V7ns' raw and confirmed target on the daily closes of the frozen on-chain file to 2025-12-08 (a hash of the exact numbers).
Synthetic data and the package's own frozen file only: no internet, no keys, no orders."""
import os, sys, io, json, time, hashlib, shutil, zipfile, types
HERE = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(HERE, '..', 'app')
KEYS = ('slo', 'slo_freeze', 'dq', 'decision_feed', 'asof', 'collect', 'drills', 'privacy', 'security', 'security_act')
OFF = {k: 'off' for k in KEYS}
T0 = 1_800_000_000.                                                       # a fixed simulated moment (2027-01-15 08:00 UTC)
BL = dict(none=[], clock=[dict(k='clock', why='שעון המחשב סוטה 31 שניות')], error=[dict(k='dq_error', why='הבדיקה נכשלה')], old=[dict(k='age', why='נר ישן')], two=[dict(k='clock', why='שעון'), dict(k='age', why='נר ישן')])


class Note:
    """the executor's messages, by channel"""
    def __init__(self): self.sent = []; self.critical_ = []; self.digest_ = []
    def __call__(self, t): self.sent.append(str(t))
    def critical(self, k, t): self.critical_.append((k, str(t)))
    def digest(self, k, t): self.digest_.append((k, str(t)))


def dq_case(bl, side, eo=True, gate=True, enforce=None, n=6, crash=False):
    """a new daily decision of the core (buy to 50%, or sell all) comes while the plan carries the blocked causes bl; then the causes end.
    crash: the step's own guards raise from then on (_guards_sell_ok alone says whether a sale may go)"""
    import s2c_scen as SC
    LB, sim, x = SC.world(3, flat=True, btc=.5, usd=100000.); nt = Note()
    b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=1., chase_minutes=15, max_capital=1e9), enforce=enforce, safety=dict(kill_switch=False, dq_clock_entry_only=eo, plan_parts_gate=gate)); b.notify = nt
    b.st['core'].update(btc=.5, target=.2, day='2027-01-14', pending=False); b.save(); E0 = len(b.st['events'])
    def go(k, blocked, tg, day):
        for _ in range(k):
            sim.advance(10.); p = SC.full_plan(sim, dq=dict(ok=not blocked, blocked=[dict(q) for q in blocked]), twin=SC.twin(tg, day, sim, bid=dict(state=0))); b.set_plan(p); b.px_live = (sim.mid(), sim.t); b.step()
    tg = .5 if side == 'buy' else 0.; go(3, [], .2, '2027-01-14'); s0 = len(x.orders_)
    if crash:
        def boom(q): raise ValueError('a guard that fails')
        b._guards = boom
    go(n, bl, tg, '2027-01-15')
    snap = lambda: dict(pauses=sorted(b.st['pauses']), entry=b.st.get('dq_entry'), sent=[(o['side'], round(o['qty'], 6)) for o in x.orders_[s0:]]); mid = snap()
    go(n, [], tg, '2027-01-15'); return dict(held=not mid['sent'], during=mid, after=snap(), events=[(e.get('kind'), e.get('text')) for e in b.st['events'][E0:] if e.get('kind') in ('pause', 'resume')], notes=nt.sent)


def refused_key(enforce=None):
    """the exchange answers 401 to everything for a while"""
    import s2c_scen as SC, cexapi as CX
    LB, sim, x = SC.world(3, flat=True, btc=.5, usd=1000.); nt = Note(); b = SC.bot(LB, sim, x, enforce=enforce, safety=dict(kill_switch=False)); b.notify = nt
    e = CX.CexError('unauthorized'); e.http = 401; e.retry = False
    for _ in range(12): sim.advance(10.); b._api_fail(e)
    n1 = list(nt.critical_); sim.advance(86400.); b._api_fail(e); return dict(critical=n1, next_day=len(nt.critical_) - len(n1), sent=nt.sent, pauses=sorted(b.st['pauses']))


def late(mode='live', stop=False, enforce=None):
    """a core decision (buy to 80%) that is never executed: what is written and what is told; stop: under the owner's own stop"""
    import hx993 as HX
    E = HX.Env(usd=800., btc=0., px=70000., core_target=.2, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), enforce=enforce or {})); b = E.bot; nt = Note(); b.notify = nt
    if mode != 'live': b.st['mode'] = mode
    pl = lambda tg, day: dict(px=E.P[0], twin=dict(core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False), risk=dict(v=1, block_entries=False, why=[], size_factor=1.))
    def go(tg, day, dt): E.T[0] += dt; b.set_plan(pl(tg, day)); b.px_live = (E.P[0], E.T[0]); b._monitors_step(dict(mid=E.P[0], bid=E.P[0] * .9999, ask=E.P[0] * 1.0001, t=E.T[0]))
    b.st['core'].update(btc=round(.2 * 800. / 70000., 8), day='2027-01-14', target=.2, pending=False); go(.2, '2027-01-14', 10.)
    if stop: b.halt('manual', 'מבחן', cancel=False)
    # V0.11 S2A third fix round: this scenario never runs the core's own step, so after five minutes the watchdog also says, once, that the core does not
    # compute itself (tests/test_v011_third.py, G10): that is not the late decision's message, and it is left out here
    late_ = lambda: [x for x in nt.critical_ if 'לא הצליחה לחשב' not in x[1]]
    nt.sent.clear(); nt.critical_.clear(); go(.8, '2027-01-15', 10.); go(.8, '2027-01-15', 600.); early = len(late_()) + len(nt.digest_)
    go(.8, '2027-01-15', float(b._wait_h()) * 3600 + 6 * 3600 + 60); go(.8, '2027-01-15', 60.)
    d = f'{b.dir}/blocks'; L = [json.loads(x) for f in sorted(os.listdir(d)) for x in open(f'{d}/{f}', encoding='utf-8')] if os.path.isdir(d) else []
    return dict(rows=[(r['code'], r.get('kind')) for r in L if r['code'] == 'mon_decision_late'], critical=late_(), digest=nt.digest_, early=early)


def executor(enforce=None):
    out = {}
    for eo in (True, False):
        for gate in (True, False):
            for nm, bl in BL.items():
                for side in ('buy', 'sell'): out[f'dq|{int(eo)}{int(gate)}|{nm}|{side}'] = dq_case(bl, side, eo, gate, enforce)
    out['401'] = refused_key(enforce)
    for m, s in (('live', False), ('live', True), ('off', False)): out[f'late|{m}|{int(s)}'] = late(m, s, enforce)
    return json.loads(json.dumps(out))


SAMPLE = dict(tok='123456789:' + 'A' * 35, cid='bl' + 'co' + '1800000123456abcdef1', path='C:' + '\\Us' + 'ers\\someone')          # made at run time: no text of the package looks like a secret
name = lambda s: s.replace(SAMPLE['tok'], '<token>').replace(SAMPLE['cid'], '<order id>').replace(SAMPLE['path'], '<folder>')


def home_engine(E): return os.environ['BOT_HOME']


def fake_live(E, stamp=None):
    """the main account as a real-money one, for the readers that ask which accounts have real money on (nothing is ever sent: no key exists)"""
    b = E.ACCTS['main']; b.st['mode'] = 'live'; os.makedirs(b.dir, exist_ok=True); p = f'{b.dir}/step_ok'
    if stamp is None: os.path.exists(p) and os.remove(p)
    else: open(p, 'w').write('x'); os.utime(p, (stamp, stamp))
    return b


def ping(E, step_age=None, live=True):
    """how many heartbeats leave when the decision is fresh and the executor's last good step is step_age seconds old (None: it has none)"""
    import datetime as dt
    n = []; b = fake_live(E, None if step_age is None else time.time() - step_age); b.st['mode'] = 'live' if live else 'off'
    old = E.urllib.request.urlopen, E.threading.Thread; E.conf['ops'] = dict(E.conf.get('ops') or {}, heartbeat_url='https://example.invalid/ping'); E.HBP['t'] = 0
    E.S['decision_time'] = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat()
    class Th:
        def __init__(s, target=None, args=(), **k): s.f = target; s.a = args
        def start(s): s.f(*s.a)
    E.urllib.request.urlopen = lambda r, timeout=None: n.append(r.full_url) or types.SimpleNamespace(read=lambda k=0: b'OK'); E.threading.Thread = Th
    try: E.ops_ping()
    finally: E.urllib.request.urlopen, E.threading.Thread = old; b.st['mode'] = 'off'
    return len(n)


def engine(E):
    h = home_engine(E); out = {}; json.dump(dict(key='K' * 24, secret='S' * 40, account_id='acc-77'), open(f'{h}/secrets/cex_keys.json', 'w'))
    E.log('ordinary line', SAMPLE['cid'], 'price 88000.5', 'token', SAMPLE['tok'], SAMPLE['path'] + '\\bot', 'balance 1234.56 USD'); out['log'] = name(E.LOGQ[-1].split(' ', 1)[1])
    out['scrub'] = name(E.scrub(json.dumps(dict(a=SAMPLE['cid'], s='S' * 40, k='x' + 'K' * 24, usd=1234.56))))
    E.OB.st['unsent'].clear()
    for i in range(8): E.alert(('halt', 'engine')[i % 2], f'אירוע {"אבגדהוזח"[i]}')
    out['alerts'] = [r['text'] for r in E.OB.st['unsent']]; E.OB.st['unsent'].clear()
    out['pings'] = [ping(E, None), ping(E, 10.), ping(E, 4000.), ping(E, None, live=False)]
    old = E.tg_now; E.tg_now = lambda t: (True, None); out['tg'] = E.tg_setup(SAMPLE['tok'], '555')['ok']; E.tg_now = old
    c = json.load(open(f'{h}/config.json', encoding='utf-8')); out['tg_file'] = [c['telegram_token'] == SAMPLE['tok'], c['telegram_chat_id']]; out['secrets'] = sorted(os.listdir(f'{h}/secrets'))
    c['ops']['heartbeat_url'] = 'https://example.invalid/ping'; json.dump(c, open(f'{h}/config.json', 'w', encoding='utf-8'), ensure_ascii=False)
    z = zipfile.ZipFile(io.BytesIO(E.TL.make_backup(h, 'test')[0]))
    k = json.loads(z.read('config.json')); out['backup'] = [bool(k.get('telegram_token')), k['ops']['heartbeat_url'], 'secrets/cex_keys.json' in z.namelist()]
    for f in ('cex_keys.json',): os.remove(f'{h}/secrets/{f}')
    E.conf['telegram_token'] = E.conf['telegram_chat_id'] = ''; E.conf['ops']['heartbeat_url'] = ''
    out['gov'] = {k_: v_ for k_, v_ in E.gov_request('s2d_test', 'בקשת מבחן', {}, check=lambda: True).items() if k_ in ('ok', 'pending', 'code')}; out['slo'] = [k_ for k_ in ('ok', 'rows', 'heartbeat') if k_ in E.slo_view()]
    r = E.selfcheck_now(); out['selfcheck'] = [x['name'] if isinstance(x, dict) else x[0] for x in (r.get('rows') or r.get('checks') or [])]
    return json.loads(json.dumps(out))


def daily(E, end='2025-12-08'):
    """the frozen on-chain file's daily closes (a frame like the engine's daily one), from 2014 to `end`"""
    import pandas as pd
    cm = E.cm_frozen(); p = cm.PriceUSD.dropna(); p = p[(p.index >= '2014-01-01') & (p.index <= end)]; return cm, pd.DataFrame(dict(close=p.astype(float), volume=1000.))


def target(E, end='2025-12-08'):
    cm, d = daily(E, end); px, vx = E.px_of(d, cm, d.index); R = E.core_E(px, vx, cm, d.index)[4]; C = E.V.confirm(R, 5)
    return dict(days=len(R), raw=hashlib.sha256(R.values.astype('<f8').tobytes()).hexdigest(), confirmed=hashlib.sha256(C.values.astype('<f8').tobytes()).hexdigest())


if __name__ == '__main__':
    os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none', BOT_HALT_MODE='warn'); sys.path[:0] = [HERE, APP]; out_ = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(HERE, 'fixtures', 's2d_equiv.json')
    R = dict(executor=executor())
    import eng993 as EE
    hm = EE.make_home({}); E_ = EE.import_engine(hm); R.update(engine=engine(E_), target=target(E_))
    json.dump(R, open(out_, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True); shutil.rmtree(hm, ignore_errors=True); print('recorded', out_)
