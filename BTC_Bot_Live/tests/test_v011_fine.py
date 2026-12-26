"""V0.11, the independent last check of the moves between shadow and real money, the starts on older or lost books and the automatic acts (batch FINE): one part for each finding. No internet,
no keys, no real orders; synthetic prices only (no stored market data is read; nothing here computes on a day after 2025-12-08).

Each section stands alone. W = the owner's last word on what waits, the full table through the pages' own POSTs, and the second line of defence when a request comes due (S2E-E1); L = the bot's own
stops after a start on older or lost books (S2E-E2); N = who leads the core next, in the words the owner approves (S2E-E3, S2E-E6); A = "sell all" and a crash (S2E-E4); P = an emergency sale and a
start (S2E-E5); M = lots that older books do not have, the first line, the release's clock (S2E-E7, S2E-E8); K = the list of the writes (S2E-E9); F = one check for each planted fault that no test
caught (S2E-E10); Z = the switches off and the frozen core. The second fix round (the findings of its re-check, as the owner's session decided them): W3 and W15 = the stop from the phone; R = books that
are lost altogether; P6 = the harvest's mode on older books; B = "sell all" that waits for the orders the books do not have; C = the price of "sell all" (live.safety.sell_now_chase)."""
import os, sys, json, time, shutil, re, io, copy, email.message, contextlib
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
# the helpers of the batch's own file (check, sect, rig, due...), without its sections
_p = os.path.join(here, 'test_v011_s2e.py'); _s = open(_p, encoding='utf-8').read(); _g = {'__file__': _p, '__name__': 's2e_helpers'}
exec(compile(_s[:_s.index("\nsect('")], _p, 'exec'), _g)
globals().update({k: v for k, v in _g.items() if not k.startswith('__')})


def post(E, path, body=None):
    """one POST of a page, through the engine's own handler (the token, the origin and the body as the pages send them)"""
    h = E.H.__new__(E.H); m = email.message.Message(); raw = json.dumps(dict(body or {})).encode(); out = {}
    for k, v in {'Host': '127.0.0.1', 'Content-Type': 'application/json', 'Content-Length': str(len(raw)), 'X-Bot-Token': E.TOKEN}.items(): m[k] = v
    h.headers = m; h.path = path; h.command = 'POST'; h.rfile = io.BytesIO(raw); h.wfile = io.BytesIO(); h.send_response = lambda c, *a: out.update(code=c); h.send_header = lambda *a: None; h.end_headers = lambda: None; h.send_error = lambda c, *a: out.update(code=c)
    h.do_POST(); r = json.loads(h.wfile.getvalue().decode() or 'null'); return dict(r if isinstance(r, dict) else dict(raw=r), code=out.get('code'))


# ================================================================ W. the owner's last word (S2E-E1)
ROUTES = ('ai_authority', 'champion', 'one_real', 'experiment', 'harvest_real', 'swing', 'lab_rule', 'envelope_step')
HV = ['harvest_real:main', 'raise:main', 'loop:hv1', 'module:harvest:main', 'sleeve:harvest:main', 'route:harvest_real:main']
CORE = ['module:core:main', 'hv_release:main', 'route:ai_authority:main', 'route:champion:main', 'route:one_real:main', 'route:envelope_step:main', 'ai_authority', 'ai_off', 'one_real', 'authority:follow', 'authority:follow_step',
        'authority:follow_off', 'authority:cons_on', 'authority:cons_off', 'authority:experiment', 'authority:release_cash:main']
SUB = ['harvest_real:sub', 'raise:sub', 'loop:hv2', 'module:core:sub', 'route:experiment:sub', 'risk:sub']


def asks(E):
    """every kind of request that waits its 24 hours, in the account the acts are about and in another one: kind -> (what it says, its args)"""
    A = {'harvest_real:main': dict(acct='main', mode='real', budget=230., max_loss_pct=30., depth=.02), 'raise:main': dict(acct='main', step=2, mode='real', budget=230.), 'loop:hv1': dict(acct='main', id='hv1'), 'hv_release:main': dict(acct='main', usd=50.),
         'ai_authority': dict(on=True), 'ai_off': dict(next='v7'), 'one_real': dict(max_stake=.5, cap_pts=5.), 'exec_wait:main': dict(acct='main', hours=9., was=6.), 'glide:plan': dict(monthly_deposit=900.),
         'safety:live:main:swing_max_share': dict(scope='live', acct='main', key='swing_max_share', value=.3), 'safety:enforce:main:harm': dict(scope='enforce', acct='main', key='harm', value='off'), 'safety:engine:main:ops_isolated': dict(scope='engine', acct='main', key='ops_isolated', value=False),
         'rules:main:live.max_order_usd': dict(key='live.max_order_usd', value=900., acct='main'), 'risk:main': dict(acct='main', values=dict(risk_dial=.9)), 'loss_stop:main:mode': dict(acct='main', op='shadow'), 'loss_stop:main:reset': dict(acct='main', op='reset'),
         'harvest_real:sub': dict(acct='sub', mode='real', budget=230.), 'raise:sub': dict(acct='sub', step=2, mode='real', budget=230.), 'loop:hv2': dict(acct='sub', id='hv2'), 'module:core:sub': dict(acct='sub', module='core'), 'route:experiment:sub': dict(acct='sub', route='experiment'), 'risk:sub': dict(acct='sub', values=dict(risk_dial=.9))}
    A.update({f'module:{m}:main': dict(acct='main', module=m) for m in ('core', 'bid', 'harvest', 'swing', 'lab')}); A.update({f'sleeve:{m}:main': dict(acct='main', sleeve=m) for m in ('harvest', 'swing', 'lab')}); A.update({f'route:{r}:main': dict(acct='main', route=r) for r in ROUTES})
    A.update({'authority:' + k: dict(kind=k) for k in ('follow', 'follow_step', 'follow_off', 'cons_on', 'cons_off', 'experiment', 'gates_on', 'gates_off', 'hv_variant', 'hv_variant_off', 'lesson:L1', 'lesson:L2')}); A['authority:release_cash:main'] = dict(kind='release_cash:main', acct='main', usd=5.)
    return A


SETS = ['exec_wait:main', 'glide:plan', 'safety:live:main:swing_max_share', 'safety:enforce:main:harm', 'safety:engine:main:ops_isolated', 'rules:main:live.max_order_usd', 'risk:main', 'loss_stop:main:mode', 'loss_stop:main:reset', *SUB]
AUTHS = lambda A: [k for k in A if k.startswith('authority:')]
EXPS = ['authority:experiment', 'route:experiment:main']


def world_w(**kw):
    """the engine with a main account whose every module is in real money, the loop with a candidate that waits, the authority on"""
    E, b, sim, x = rig(target=.5, **kw); E.log = lambda *a, **k: None; E.WTG = []; E.tg = lambda t, *a, **k: E.WTG.append(str(t)); E.conf.setdefault('engine_safety', {}).pop('route_last_word', None); C = E.CNSN.CLICK; _loop0(E); _sw(E, b, raise_by_owner='on', demote_by_owner='shadow')
    f0 = (E.x28_extra, E.LOOP.route_check, E.x28_loop, E.X7.get('ai_b')); k0 = copy.deepcopy((b.st, b.cfg, b.last_bal)); m0 = (x.btc, x.usd)

    def reset(mode='v7', budget=200., wait=True):
        with E.GOV_LK: G = E._gov_load(); G['pending'].clear(); E._gov_save(G)
        s_, c_, l_ = copy.deepcopy(k0); b.st.clear(); b.st.update(s_); b.cfg.clear(); b.cfg.update(c_); b.last_bal = l_; x.btc, x.usd = m0; b._halt_now = None          # (the books, the settings and the exchange of the start)
        _loop0(E); _ladder_ok(E); b.st['experiment'] = dict(id='i1', state='on', budget_usd=20., loss_cap_pct=20.)
        b.set_core_mode(mode); r = b.hv_owner_real(mode='real', budget=budget, max_loss_pct=25., confirm=C); assert r.get('ok') and b._hv()['mode'] == 'real' and b._hv()['real']['budget_in'] == budget, r; b.set_swing(True, E.LV.SWING_CONFIRM if hasattr(E.LV, 'SWING_CONFIRM') else C); b.cfg['lab_rules'] = [SE.LAB]; b.cfg['sleeves']['bid'] = True; b.cfg['risk_dial'] = 1.; b.cfg['max_order_usd'] = 500.
        E.LOOP.st['pending'] = {i: dict(id=i, state='waiting', route='harvest', family='hv_shadow', account=a, budget=230., t=time.time(), day=time.strftime('%Y-%m-%d'), text='x', why='x') for i, a in (('hv1', 'main'), ('hv2', 'sub'))}
        E.LOOP.st['authority'] = dict(on=True, at='x', peak=None, prev=None, last_day=None, frozen=None, strikes={}, demoted={}, actions=[], champion=None, proposals={}); E.AIB.st['authority'] = dict(on=True, at='x'); b.save()
        A = asks(E)
        if wait:
            for k, a in A.items(): r = E.gov_request(k, 'בקשה ' + k, a); assert r.get('pending'), (k, r)
            assert sorted(pend(E)) == sorted(A), sorted(set(A) ^ set(pend(E)))
        E.WTG.clear(); return A

    def bye_(): E.x28_extra, E.LOOP.route_check, E.x28_loop, E.X7['ai_b'] = f0; b.st['halts'] = []; b._halt_now = None
    return E, b, sim, x, reset, bye_


def state_w(E, b):
    """what is in force: (the core's mode, the harvest's mode and budget, the modules in real money, the AI's authority, the swing's approval, the laboratory's rules, the experiment, the settings)"""
    h = b._hv(); R = h.get('real') or {}
    return dict(mode=b.st.get('mode'), core=b.st.get('core_mode'), hv=h.get('mode'), budget=round(float(R.get('budget_in') or 0.), 2), mods={m: b.module_state(m) for m in E.LV.MODULES}, ai=bool((E.AIB.st.get('authority') or {}).get('on')), swing=bool((b.st.get('swing_ok') or {}).get('on')),
                lab=list(b.cfg.get('lab_rules') or []), dial=b.cfg.get('risk_dial'), order=b.cfg.get('max_order_usd'), champ=(E.AUTH.A.get('champion') or {}).get('name'))


def acts(E, b, A):
    """every act of the owner that lowers, ends or sets something, by its page's POST: name -> (the line of the table in the code, before it, the path, the body, the requests that end). A page's click is
    'אישור בלחיצה', a critical one the action's own words"""
    C = E.CNSN.CLICK; live = '/api/live/'; none = lambda: None; K = lambda *k: [x for x in A if any(x.startswith(p) for p in k)]
    allm = [k for k in A if k not in SETS]; v8 = lambda: (E.LOOP.st['authority'].update(proposals=dict(cons_on=dict(kind='cons_on', dir='lower', he='x', text='x', since='2026-01-01'))), setattr(E, 'auth_recheck', lambda k: 'lower'), setattr(E, 'authority_apply', lambda k, a: b.set_core_mode('conservative', by='authority'))); sub = lambda *k: [x for x in SUB if x.startswith(k)]; core0 = [k for k in CORE]
    T = {
        'harvest off': ('harvest_off', none, live + 'harvest', dict(mode='off'), HV), 'harvest paper': ('harvest_shadow', none, live + 'harvest', dict(mode='shadow'), HV), 'harvest paused': ('harvest_paused', none, live + 'harvest', dict(mode='paused'), HV),
        'a budget below today\'s': ('harvest_less', none, live + 'harvest', dict(budget=100.), HV), 'a budget below the requests\' own': ('harvest_less', none, live + 'harvest', dict(budget=210.), ['harvest_real:main', 'raise:main', 'loop:hv1']),
        'a max loss below the request\'s': ('harvest_less', none, live + 'harvest', dict(max_loss_pct=20.), ['harvest_real:main']), 'sell all': ('harvest_sell_all', none, live + 'harvest_sell_all', dict(confirm='מכור'), HV),
        'the core to V8': ('core_mode', none, live + 'core_mode', dict(mode='conservative'), ['authority:cons_off', *EXPS]), 'the core to V7 (it is V7 already)': ('core_mode', none, live + 'core_mode', dict(mode='v7'), ['authority:cons_on', *EXPS]),
        'swing off': ('swing_off', none, live + 'swing', dict(on=False), ['module:swing:main', 'sleeve:swing:main', 'route:swing:main']), 'the laboratory\'s rules off': ('lab_less', none, live + 'risk', dict(lab_rules=[]), ['module:lab:main', 'sleeve:lab:main', 'route:lab_rule:main']),
        'the dial lower': ('setting', none, live + 'risk', dict(risk_dial=.5), ['risk:main']), 'the experiment stopped': ('', none, live + 'experiment_stop', {}, EXPS),
        'the AI\'s authority off': ('ai_off', none, '/api/aibrain/authority', dict(on=False), ['ai_authority', 'ai_off', 'route:ai_authority:main']),
        'the authority off': ('authority_off', none, '/api/loop/authority', dict(action='off'), AUTHS(A) + ['route:champion:main']),
        'the one decision not approved': ('one_off', none, '/api/one', dict(approve=False), ['one_real', 'route:one_real:main']), 'the one decision on paper': ('one_off', none, '/api/one', dict(mode='paper'), ['one_real', 'route:one_real:main']),
        'real money off': ('account_off', none, live + 'mode', dict(mode='off'), allm), 'the account to paper': ('account_off', none, live + 'mode', dict(mode='shadow'), allm), 'a stop of the account': ('halt', none, live + 'halt', {}, allm),
        'everything stopped': ('stop', none, live + 'halt_all', {}, allm + sub('harvest_real', 'raise', 'loop', 'module', 'route')),
        'the loop\'s envelope off': ('envelope_off', none, '/api/loop/envelope', dict(on=False), ['raise:main', 'raise:sub', 'loop:hv1', 'loop:hv2']), 'the envelope without the harvest': ('envelope_off', none, '/api/loop/envelope', dict(on=True, total_usd=1000., per_family_usd=1000., allowed=['margin'], confirm=C), ['raise:main', 'raise:sub', 'loop:hv1', 'loop:hv2']),
        'the envelope smaller': ('envelope_less', none, '/api/loop/envelope', dict(on=True, total_usd=1000., per_family_usd=220., allowed=['harvest'], confirm=C), ['raise:main', 'raise:sub', 'loop:hv1', 'loop:hv2']),
        'the ladder off': ('ladder_off', none, '/api/loop/autonomy', dict(level=0), ['raise:main', 'raise:sub']), 'one promotion rejected': ('loop_reject', none, '/api/loop/reject', dict(id='hv1'), ['loop:hv1']),
        'one lesson off': ('lesson_off', none, '/api/lessons/off', dict(id='L1'), ['authority:lesson:L1']), 'the lessons to shadow': ('lessons_shadow', none, '/api/lessons/mode', dict(mode='c'), ['authority:lesson:L1', 'authority:lesson:L2']),
        'a rule set': ('setting', none, '/api/rules/set', dict(key='live.max_order_usd', value=300., confirm=C), ['rules:main:live.max_order_usd']), 'a rule kept as it is': ('setting', none, '/api/rules/set', dict(key='live.max_order_usd', value=500., confirm=C), ['rules:main:live.max_order_usd']),
        'a switch set on the control page': ('setting', none, '/api/switch_set', dict(scope='live', key='swing_max_share', value=.1, reason='ההחלטה שלי'), ['safety:live:main:swing_max_share']), 'the loss stop on': ('loss_stop_on', none, live + 'loss_stop', dict(mode='on', confirm=C), ['loss_stop:main:mode', 'loss_stop:main:reset']),
        'the waiting time back': ('', none, '/api/exec_auto', dict(clear=True), ['exec_wait:main']), 'the plan of deposits lower': ('', none, '/api/glide/plan', dict(monthly=1., confirm=C), ['glide:plan']),
        'yes to V8 (a reduction)': ('authority_less', v8, '/api/loop/authority', dict(action='approve', kind='cons_on', confirm=C), ['authority:cons_off']),
    }
    for m, w in dict(core=core0, bid=['module:bid:main'], harvest=HV, swing=['module:swing:main', 'sleeve:swing:main', 'route:swing:main'], lab=['module:lab:main', 'sleeve:lab:main', 'route:lab_rule:main']).items(): T['to shadow: ' + m] = ('', none, '/api/module/shadow', dict(module=m, confirm=C), w)
    for m, w in dict(harvest=HV, swing=['module:swing:main', 'sleeve:swing:main', 'route:swing:main'], lab=['module:lab:main', 'sleeve:lab:main', 'route:lab_rule:main']).items(): T['stop: ' + m] = ('', none, '/api/sleeve/stop', dict(sleeve=m, confirm=C), w)
    for r, w in dict(ai_authority=['ai_authority'], champion=['authority:follow', 'authority:follow_step'], one_real=['one_real'], experiment=['authority:experiment'], harvest_real=[k for k in HV if not k.startswith('route')], swing=['module:swing:main', 'sleeve:swing:main'], lab_rule=['module:lab:main', 'sleeve:lab:main'], envelope_step=[]).items():
        T['route: ' + r] = ('', none, '/api/envelope/route', dict(route=r, revoke=True, confirm=C), w + [f'route:{r}:main'])
    return T


def lessons_stub(E):
    """the error loop with one lesson that is ready: its own file, its own doors"""
    import types
    L = types.SimpleNamespace(st=dict(mode='a', lessons={}), log=[], set_mode=lambda mode, by='user': (L.log.append(('mode', mode)), dict(ok=True, mode=mode))[1], off=lambda i, by=None: (L.log.append(('off', i)), dict(ok=True))[1], promote=lambda i, by=None: dict(ok=True), on=lambda i, by=None: dict(ok=True), seen=lambda: dict(ok=True), authority_on=True, rows=lambda *a, **k: [])
    return L


def phone(E, mode, text='/kill'):
    """one message in the owner's own chat, through the phone's reader (the engine's stop; what it fetches and answers stay here)"""
    said = []; msg = [dict(update_id=5, message=dict(chat=dict(id=1), date=int(time.time()), text=text))]; p = os.path.join(__import__('tempfile').mkdtemp(), 'phone.json')
    was = set(pend(E)); E.PHN.Phone(p, mode=lambda: mode, allow=lambda: ['1'], fetch=lambda off: msg.pop() and [dict(update_id=5, message=dict(chat=dict(id=1), date=int(time.time()), text=text))] if msg else [], reply=lambda c, t: said.append(t), status_fn=lambda: '', kill_fn=E.phone_kill, clock=time.time).poll_once()
    shutil.rmtree(os.path.dirname(p), ignore_errors=True); return dict(ok=any('העצירה הופעלה' in t for t in said), note=' '.join(said), ended=sorted(was - set(pend(E))), code=200)


def halt_doors():
    """who calls the halt (and the emergency sale, which halts): file and function, read from the code"""
    import ast; out = set()
    for f in ('engine', 'livebot'):
        t = ast.parse(src(f + '.py')); D = [n for n in ast.walk(t) if isinstance(n, ast.FunctionDef)]
        for n in ast.walk(t):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ('halt', 'liquidate', 'phone_kill'): out.add(f + '.' + max((d for d in D if d.lineno <= n.lineno <= d.end_lineno), key=lambda d: d.lineno).name)
    return out


def w_doors():
    """the stops that are no POST: the list, and the phone's in its other modes"""
    E, b, sim, x, reset, bye_ = world_w()
    try:
        L = halt_doors(); his = {'engine.phone_kill', 'engine.do_POST', 'engine.halt_all', 'engine.one'}; bot = {'engine.run_', 'livebot._twin_of', 'livebot._sync', 'livebot._guards', 'livebot._own_decide'}; inner = {'livebot.set_mode', 'livebot.liquidate', 'livebot._liq_parts'}          # (inner: his POSTs account_off and liquidate, and the same sale going on after the program died in the press; _own_decide: his emergency sale that the older books forgot, found again at the start)
        check('W15. the places that stop an account are the ones this test knows: his page, his phone and the stop of everything (each ends what waits, W3), and the bot\'s own acts: a new one fails here until it is put on one of the lists', L == his | bot | inner, sorted(L ^ (his | bot | inner)))
        reset(); a = pend(E); r1 = phone(E, 'shadow'); s1 = (pend(E) == a, bool(b.st['halts']), r1['ok']); ES_ = E.conf.setdefault('engine_safety', {}); ES_['route_last_word'] = False; r2 = phone(E, 'on'); s2 = (pend(E) == a, bool(b.st['halts']), r2['ok'], 'שהמתינו' in r2['note']); ES_.pop('route_last_word')
        check('W16. enforce.phone in shadow: /kill stops nothing and ends no request; with engine_safety.route_last_word off it stops the account and ends no request, as before', s1 == (True, False, False) and s2 == (True, True, True, False), (s1, s2, r1['note'][:200], r2['note'][:200]))
        reset(); f = b.halt; b.halt = lambda *a_, **k: 1 / 0; r3 = phone(E, 'on'); b.halt = f; s3 = pend(E) == a; reset(); g = E.last_word; E.last_word = lambda *a_, **k: 1 / 0; r4 = phone(E, 'on'); E.last_word = g
        check('W17. a stop that did not happen ends nothing; an error while the requests are ended does not take the stop back', s3 and not r3['ok'] and r4['ok'] and any(h['kind'] == 'manual' for h in b.st['halts']), (s3, r3['note'][:120], r4['note'][:120]))
    finally: E.conf.setdefault('engine_safety', {}).pop('route_last_word', None); bye_()


def w_table():
    """(a), (c), (d): every act of the owner through its page's own POST, while every kind of request waits: what ends, what the answer says, what the page lists, and what is in force a day later"""
    E, b, sim, x, reset, bye_ = world_w(); src_e = src('engine.py'); L = lessons_stub(E); E.x28_loop = lambda *a, **k: L; E.x28_extra = lambda *a, **k: None; E.LOOP.route_check = lambda r: dict(ok=True); keep = E.auth_recheck, E.authority_apply
    try:
        A = reset(wait=False); TB, WD = getattr(E, 'WAITS', {}), getattr(E, 'WORDS', {})
        # the kinds are read from the code: where a request is made, and where one that came due is applied
        made = set(re.findall(r"gov_request\(f?['\"]([a-z_0-9]+)", src_e)) | {'loop', 'exec_wait', 'loss_stop'} & {m for m in re.findall(r"id_\.partition|'(loop|exec_wait)'", src_e) if m} | set(re.findall(r'gov_request\(f"([a-z_0-9]+)', src_e))
        t0 = src_e[src_e.index('\ndef gov_tick'):]; t0 = t0[:t0.index('\ndef capital_view')]; ap = set(re.findall(r"k_=='([a-z_0-9]+)", t0)) | {y for g in re.findall(r'k_\.startswith\((\([^)]*\)|\'[^\']*\')\)', t0) for y in re.findall(r"'([a-z_0-9]+):", g)}
        heads = {k.split(':')[0] for k in A}
        check('W1. every kind of request that the code makes or applies has its line in the one table (WAITS) and waits in this test, and every line of the table is one of them: a new kind with no entry fails here', made | ap == heads == set(TB) and len(heads) >= 16, dict(made=sorted(made ^ heads), applied=sorted(ap - heads), table=sorted(set(TB) ^ heads)))
        # the acts are read from the code too: every line of WORDS and every call that names one
        T = acts(E, b, A); used = set(re.findall(r"last_word\([^\n]*?act='([a-z_]+)'", src_e)) - {'harvest_'} | {'harvest_off', 'harvest_shadow', 'harvest_paused'}; mine = {t[0] for t in T.values()} - {''}
        check('W2. every act of the table (WORDS) has its POST in this test, and every act that the code names is in the table', set(WD) == mine == used, (sorted(set(WD) ^ mine), sorted(used ^ set(WD))))
        # The doors that are not POST routes, by hand. His own: /kill in his phone's chat, and no other one. By reading who calls the halt (W15 holds the list): the page's stop, the stop of everything and the
        # emergency sale are POSTs of this table; the twin, the balance, the unknown order and the expectation floor are the bot's own acts, and end nothing that he approved
        T['a stop from the phone (/kill)'] = ('halt', lambda: None, lambda: phone(E, 'on'), None, T['a stop of the account'][4])
        bad, day, say, tm = {}, {}, {}, {}
        for name, (_, prep, path, body, want) in T.items():
            reset(); prep(); s0 = state_w(E, b); r = post(E, path, body) if isinstance(path, str) else path(); left = pend(E); s1 = state_w(E, b); gone = sorted(set(A) - set(left))
            if gone != sorted(set(want)) or not r.get('ok'): bad[name] = dict(ended_not_wanted=sorted(set(gone) - set(want)), stayed=sorted(set(want) - set(gone)), r={k: str(v)[:160] for k, v in r.items() if k in ('ok', 'error', 'code')})
            t = str(r.get('note') or ''); one = len(gone) == 1
            if gone and not (sorted(r.get('ended') or []) == gone and all(E.gov_of(k)['last']['result'] == 'בוטל' for k in gone) and (all('בקשה ' + k in t for k in gone if not (k == 'harvest_real:main' and 'קציר הטווח לכסף אמיתי בוטלה' in t)) or name in ('everything stopped', ) or 'phone' in name and f'שהמתינו ובוטלו: {len(gone)}.' in t)) and 'נוסף' not in t: say[name] = (r.get('ended'), t[:300])
            # a day later: everything that still waits comes due; nothing that he lowered is above his last act
            with E.GOV_LK:
                G = E._gov_load()
                for p in G['pending'].values(): p['at'] = 0
                E._gov_save(G)
            E.gov_tick(); s2 = state_w(E, b); up = above(name, body, s1, s2)
            if up: day[name] = up
            tm[name] = (s0, s1, s2)
        check(f'W3. {len(T)} acts of the owner, each through its own page\'s POST or, for the stop from the phone, the message itself, while {len(A)} requests of every kind wait in two accounts: each act ends every request that would raise the same thing, and no other one', not bad, bad)
        check('W4. the answer of each click names the requests it ended, in words, and the list of what waits has them as cancelled', not say, say)
        check('W5. a day later, with everything that was left coming due: nothing that he lowered or set is above his last act', not day, day)
        return tm
    finally: E.auth_recheck, E.authority_apply = keep; bye_()


RANK = dict(off=0, shadow=1, paused=2, real=3)


def above(name, body, s1, s2):
    """what is above his act a day later: only the thing the act was about is asked"""
    o = {}
    if name.startswith(('harvest', 'sell all', 'a budget', 'to shadow: harvest', 'stop: harvest', 'route: harvest', 'real money off', 'the account', 'a stop', 'everything')):
        if RANK.get(s2['hv'], 9) > RANK.get(s1['hv'], 9): o['harvest'] = (s1['hv'], s2['hv'])
        if s2['budget'] > s1['budget'] + .01: o['budget'] = (s1['budget'], s2['budget'])
    if name.startswith(('the core to', 'yes to V8')) and s2['core'] != s1['core']: o['core'] = (s1['core'], s2['core'])
    if name.startswith('to shadow: ') and s2['mods'][name.split(': ')[1]] == 'real': o['module'] = s2['mods']
    if name in ('swing off', ) and s2['swing']: o['swing'] = True
    if name.startswith('the laboratory') and s2['lab']: o['lab'] = s2['lab']
    if name.startswith(('the AI', 'the authority off')) and s2['ai'] and not s1['ai']: o['ai'] = True
    if name == 'the dial lower' and s2['dial'] > s1['dial']: o['dial'] = s2['dial']
    if name.startswith('a rule') and s2['order'] > s1['order']: o['order'] = s2['order']
    if name in ('real money off', 'the account to paper') and s2['mode'] == 'live': o['mode'] = s2['mode']
    return o


# what each act ended in the code before this batch with engine_safety.route_last_word off (recorded on it); an act that is not here ended nothing
WAS_OFF = {
    'harvest off': ['harvest_real:main'],
    'harvest paper': ['harvest_real:main'],
    'harvest paused': ['harvest_real:main'],
    "the AI's authority off": ['ai_authority'],
    'the authority off': 'authority:',
    'the one decision not approved': ['one_real'],
    'the one decision on paper': ['one_real'],
    'everything stopped': None,
    'the waiting time back': ['exec_wait:main'],
    'the plan of deposits lower': ['glide:plan'],
    'to shadow: core': ['module:core:main'],
    'to shadow: bid': ['module:bid:main'],
    'to shadow: harvest': ['harvest_real:main', 'loop:hv1', 'module:harvest:main', 'raise:main', 'sleeve:harvest:main'],
    'to shadow: swing': ['module:swing:main', 'sleeve:swing:main'],
    'to shadow: lab': ['module:lab:main', 'sleeve:lab:main'],
    'stop: harvest': ['harvest_real:main', 'loop:hv1', 'module:harvest:main', 'raise:main', 'sleeve:harvest:main'],
    'stop: swing': ['module:swing:main', 'sleeve:swing:main'],
    'stop: lab': ['module:lab:main', 'sleeve:lab:main'],
    'route: ai_authority': ['route:ai_authority:main'],
    'route: champion': ['route:champion:main'],
    'route: one_real': ['route:one_real:main'],
    'route: experiment': ['route:experiment:main'],
    'route: harvest_real': ['route:harvest_real:main'],
    'route: swing': ['route:swing:main'],
    'route: lab_rule': ['route:lab_rule:main'],
}


def w_off():
    """engine_safety.route_last_word off: each act ends exactly what it ended before this batch, its answer has no word of it, a request keeps no state, and nothing is asked when it comes due"""
    E, b, sim, x, reset, bye_ = world_w(); L = lessons_stub(E); E.x28_loop = lambda *a, **k: L; E.x28_extra = lambda *a, **k: None; keep = E.auth_recheck, E.authority_apply; E.conf['engine_safety']['route_last_word'] = False
    try:
        A = reset(wait=False); bad = {}; said = {}; was = []
        for name, (_, prep, path, body, _w) in acts(E, b, A).items():
            reset(); was += [k for k, p in E._gov_load()['pending'].items() if 'was' in p]; prep(); r = post(E, path, body); gone = sorted(set(A) - set(pend(E))); E.auth_recheck, E.authority_apply = keep; w = WAS_OFF.get(name, [])
            w = [k for k in A if k.startswith('authority:')] if w == 'authority:' else [k for k in A if k not in SETS or k in ('harvest_real:sub', 'raise:sub', 'module:core:sub', 'route:experiment:sub')] if w is None else w
            if name == 'everything stopped': w = [k for k in w if k != 'ai_authority']          # (the AI's authority stayed waiting then)
            if gone != sorted(w): bad[name] = (sorted(set(gone) ^ set(w)))
            if 'ended' in r or 'הבקשה שהמתינה' in str(r) or 'בקשות שהמתינו' in str(r): said[name] = r
        reset(wait=False); b.auto_raise('loop', 'test', step=2, budget=230.); a = E.proposal_answer(dict(id='raise:main', accept=True, confirm=E.CNSN.CLICK)); post(E, '/api/live/harvest', dict(budget=100.)); p = pend(E); due(E, 'raise:main') if 'raise:main' in p else None
        check('W12. with engine_safety.route_last_word off: every act ends what it ended before this batch, and only that; the answers and the requests have nothing new in them; a raise of before a smaller budget comes into force, as before', not bad and not said and not was and a.get('ok') and p == ['raise:main'] and b._hv()['real']['budget_in'] == 230., (bad, said, was, a, p, b._hv()['real'].get('budget_in')))
    finally: E.auth_recheck, E.authority_apply = keep; E.conf['engine_safety'].pop('route_last_word', None); bye_()


def w_second():
    """(b): a request that comes due after an act that did not end it: another door, a cancel that failed, an older governance.json that came back"""
    E, b, sim, x, reset, bye_ = world_w(); C = E.CNSN.CLICK; E.LOOP.route_check = lambda r: dict(ok=True); es = E.conf['engine_safety']; out = {}; keep = E.gov_cancel
    G_ = lambda: open(E.GOVP, encoding='utf-8').read()

    def up():          # a step of the ladder that he approved
        b.auto_raise('loop', 'test', step=2, budget=230.); assert E.proposal_answer(dict(id='raise:main', accept=True, confirm=C)).get('ok')
    ask = lambda k: (lambda: E.gov_request(k, 'בקשה ' + k, asks(E)[k])); sh = lambda s: b.module_shadow(s, 'מבחן')

    def go(name, prep, req, act, kind, look=None):
        reset(wait=False); prep(); req(); assert kind in pend(E), (name, pend(E)); s0 = state_w(E, b); act(); left = kind in pend(E); s1 = state_w(E, b); E.WTG.clear()
        if left: due(E, kind)
        s2 = state_w(E, b); l = E.gov_of(kind)['last'] or {}; out[name] = dict(left=left, same=s1 == s2, res=l.get('result'), why=str(l.get('why')), told=any('בוטל' in t and str(l.get('why')) in t for t in E.WTG), now=s2, asked=s0)
    def back(f=lambda: post(E, '/api/live/harvest', dict(mode='off'))): g = G_(); f(); open(E.GOVP, 'w', encoding='utf-8').write(g)          # an older copy of the file
    none = lambda: None; real1 = lambda: b.set_harvest(mode='shadow')
    go('a step, the harvest off', none, up, lambda: b.set_harvest(mode='off'), 'raise:main'); go('a step, paused', none, up, lambda: b.set_harvest(mode='paused'), 'raise:main'); go('a step, a smaller budget', none, up, lambda: b.set_harvest(budget=100.), 'raise:main')
    go('a step, sell all', none, up, lambda: b.hv_sell_all('מכור'), 'raise:main'); go('a promotion, off', real1, ask('loop:hv1'), lambda: b.set_harvest(mode='off'), 'loop:hv1'); go('real money, shadow once more', real1, ask('harvest_real:main'), lambda: b.set_harvest(mode='shadow'), 'harvest_real:main')
    go('the harvest back, off', lambda: sh('harvest'), ask('module:harvest:main'), lambda: b.set_harvest(mode='off'), 'module:harvest:main'); go('the swing back, off', lambda: sh('swing'), ask('module:swing:main'), lambda: b.set_swing(False), 'module:swing:main')
    go('the laboratory back, its rules off', lambda: sh('lab'), ask('module:lab:main'), lambda: b.set_risk(lab_rules=[]), 'module:lab:main')
    go('the end of V8, V8 once more', lambda: b.set_core_mode('conservative'), ask('authority:cons_off'), lambda: b.set_core_mode('conservative'), 'authority:cons_off'); go('an experiment, it was stopped', lambda: b.st.update(core_mode='experiment'), ask('route:experiment:main'), lambda: b.stop_experiment('מבחן'), 'route:experiment:main')
    go('a route, its approval ended', lambda: E.route_approval('swing', 'main', 'page'), ask('route:swing:main'), lambda: back(lambda: E.route_approval('swing', 'main', 'page', revoke=True)), 'route:swing:main')
    go('a limit up, the limit down', none, ask('rules:main:live.max_order_usd'), lambda: E.rules_apply('live.max_order_usd', 300., 'main'), 'rules:main:live.max_order_usd')
    go('an older governance.json came back after his click', none, up, back, 'raise:main')

    def broken():
        def f(*a, **k): raise OSError('disk')
        E.gov_cancel = f
        try: r = post(E, '/api/live/harvest', dict(budget=100.)); assert r.get('ok') and b._hv()['real']['budget_in'] == 100., r
        finally: E.gov_cancel = keep
    go('the cancel itself failed', none, up, broken, 'raise:main')
    bad = {k: v for k, v in out.items() if not (v['left'] and v['same'] and v['res'] == 'בוטל' and v['told'] and v['why'] not in ('None', ''))}
    check(f'W6. {len(out)} requests that no click ended (the act came by another door, the cancel failed, an older governance.json came back) come due: the journal, the approvals and the state it was asked in show his later act: not applied, ended, and he is told why', not bad and len(out) >= 15, bad)
    # the journal is off: the state it was asked in
    j = {}; a0 = E.conf['enforce'].get('audit'); _sw(E, b, audit='off')
    try:
        for nm, act in dict(off=lambda: b.set_harvest(mode='off'), smaller=lambda: b.set_harvest(budget=100.)).items(): go('no journal: ' + nm, none, up, act, 'raise:main'); j[nm] = out['no journal: ' + nm]
    finally: _sw(E, b, audit=a0 or 'on')
    check('W7. the same with the audit journal off: the state kept in the request shows that the harvest is lower than when he asked', all(v['left'] and v['same'] and v['res'] == 'בוטל' for v in j.values()), j)
    # what does not lower it, and what is not his act, stops nothing
    ok = {}
    for nm, act in {'other modules': lambda: (b.set_swing(False), b.set_risk(lab_rules=[]), b.set_core_mode('conservative')), 'a larger limit': lambda: b.set_harvest(max_loss_pct=28.), 'an act of the bot': lambda: b._mod_line('harvest', by='bot', budget=150., budget_set=150.), 'nothing': none, 'an act before he asked': none}.items():
        go('stays: ' + nm, (lambda: b.set_harvest(budget=150.)) if nm.startswith('an act before') else none, up, act, 'raise:main'); v = out['stays: ' + nm]; ok[nm] = (v['res'], v['now']['budget'], v['why'])
    check('W8. an act on another module, a larger limit, an act of the bot itself and an act of before the request stop nothing: the step he approved comes into force', all(v[0] == 'הופעל' and v[1] == 230. for v in ok.values()), ok)
    # an approval that he ended just before he asked again ('asked' is a whole second and can lie before that); and one that he ended once more after he asked
    rv = lambda: E.route_approval('swing', 'main', 'page', revoke=True); ap = lambda: (E.route_approval('swing', 'main', 'page'), rv())
    def early():
        with E.GOV_LK: G = E._gov_load(); p = G['pending']['route:swing:main']; p['asked'] = p['asked'] - 2; E._gov_save(G)
    go('same second: ended, then asked', ap, ask('route:swing:main'), early, 'route:swing:main'); s1 = (E.env_approvals('main').get('swing') or {}).get('state')
    go('same second: ended, asked, ended again', ap, ask('route:swing:main'), lambda: back(ap), 'route:swing:main'); s2 = (E.env_approvals('main').get('swing') or {}).get('state'); q = [out['same second: ' + k] for k in ('ended, then asked', 'ended, asked, ended again')]
    check('W6b. a route whose approval he ended a moment before he asked for it again comes into force after its 24 hours; the approval that he ended once more after he asked does not come back', q[0]['left'] and q[0]['res'] == 'הופעל' and s1 == 'ok' and q[1]['left'] and q[1]['res'] == 'בוטל' and s2 == 'revoked', (q, s1, s2))
    # a click between the check and the change: asked once more under the account's lock
    class Lk:
        def __init__(s, l, f): s.l, s.f = l, f
        def __enter__(s):
            s.l.acquire(); f, s.f = s.f, None
            if f: f()
            return s
        def __exit__(s, *a): s.l.release(); return False
        def acquire(s, *a, **k): return s.l.acquire(*a, **k)
        def release(s): s.l.release()
    race = {}; l0 = b.lock
    for nm, prep, req, k, look in (('a module', lambda: sh('swing'), ask('module:swing:main'), 'module:swing:main', lambda: b.module_state('swing') == 'shadow'), ('a step', none, up, 'raise:main', lambda: b._hv()['real']['budget_in'] == 200.), ('a promotion', real1, ask('loop:hv1'), 'loop:hv1', lambda: b._hv()['mode'] == 'shadow'),
                                   ('the core\'s mode', lambda: b.set_core_mode('conservative'), ask('authority:cons_off'), 'authority:cons_off', lambda: b.st['core_mode'] == 'conservative')):
        reset(wait=False); prep(); req()
        if k == 'authority:cons_off': E.authority_apply, a1 = (lambda q, a: E.auth_routes(b)['core_mode']('v7')), E.authority_apply
        lw = E.later_word if hasattr(E, 'later_word') else None
        def arm(k_, p_, lw=lw): r = lw(k_, p_) if lw else None; b.lock = Lk(l0, lambda: E.gov_cancel(k, 'הלחיצה שלך')); return r
        if lw: E.later_word = arm
        else: b.lock = Lk(l0, lambda: E.gov_cancel(k, 'הלחיצה שלך'))
        try: due(E, k)
        finally:
            b.lock = l0
            if lw: E.later_word = lw
            if k == 'authority:cons_off': E.authority_apply = a1
        race[nm] = (look(), (E.gov_of(k)['last'] or {}).get('result'), k in pend(E))
    check('W9. a click that ends the request in the same second in which it is applied stays the last word: the request is asked for once more under the account\'s lock, right before the change', all(v == (True, 'בוטל', False) for v in race.values()), race)
    bye_()


def w_again():
    """a second request for the harvest in real money, on the live page and on the control page, while one waits"""
    E, b, sim, x, reset, bye_ = world_w(); C = E.CNSN.CLICK; out = {}; H = lambda **k: post(E, '/api/live/harvest', dict(mode='real', confirm=C, **k)); P = lambda: E._gov_load()['pending'].get('harvest_real:main') or {}
    def old():
        with E.GOV_LK: G = E._gov_load(); G['pending']['harvest_real:main'].update(asked=round(time.time()) - 7200, at=round(time.time()) + 79200); E._gov_save(G)
    for nm, kw in dict(smaller=dict(budget=100.), larger=dict(budget=190.), mixed=dict(budget=100., depth=.03), same=dict()).items():
        reset(wait=False); b.set_harvest(mode='shadow'); r0 = H(budget=150., max_loss_pct=20., depth=.02); assert r0.get('pending'), r0
        old(); a0 = P()['at']; r = H(**kw); p = P(); out[nm] = (p['args']['budget'], p['args']['max_loss_pct'], p['args']['depth'], round((p['at'] - a0) / 3600), round(b.hv_reserve(), 2))
    check('W10. a second request for real money: a smaller budget takes the place of the one that waits and keeps its clock (what he did not name stays); a smaller one with a larger depth starts 24 hours of its own; a larger one, or the same, changes nothing, as before',
          out == dict(smaller=(100., 20., .02, 0, 100.), larger=(150., 20., .02, 0, 150.), mixed=(100., 20., .03, 2, 100.), same=(150., 20., .02, 0, 150.)), out)
    # the same on the control page, for a harvest he had moved to shadow; and the raise that waits beside it ends when it asks for more
    reset(wait=False); b.module_shadow('harvest', 'מבחן'); r0 = post(E, '/api/module/real', dict(module='harvest', budget=250., confirm=C)); assert r0.get('pending'), r0; old(); a0 = P()['at']; E.gov_request('raise:main', 'צעד', dict(acct='main', step=2, budget=230.)); r = post(E, '/api/module/real', dict(module='harvest', budget=210., confirm=C)); p = P()
    check('W11. the control page does the same; and a step of the ladder that asks for more than he asks now ends', p['args']['budget'] == 210. and p['at'] == a0 and pend(E) == ['harvest_real:main'] and r.get('ended') == ['raise:main'] and 'צעד' in r['note'], (p, r, pend(E)))
    bye_()


def w_cases():
    """the checker's own cases, end to end: approved in the list of proposals, then his click, then a day later"""
    E, b, sim, x, reset, bye_ = world_w(); C = E.CNSN.CLICK; rc = lambda r: dict(ok=True); R = {}
    S = lambda: (b._hv()['mode'], round(float((b._hv().get('real') or {}).get('budget_in') or 0.), 2)); pl = SE.plan(sim, .5, 1)
    for nm, kw, first, act in (('step 2, a smaller budget', dict(step=2, budget=230.), None, ('harvest', dict(budget=100.))), ('step 2, off', dict(step=2, budget=230.), None, ('harvest', dict(mode='off'))), ('step 2, paused', dict(step=2, budget=230.), None, ('harvest', dict(mode='paused'))),
                               ('step 1, off', dict(step=1, mode='real', budget=150.), 'shadow', ('harvest', dict(mode='off'))), ('step 1, sell all', dict(step=1, mode='real', budget=150.), 'paused', ('harvest_sell_all', dict(confirm='מכור'))), ('step 1, paused', dict(step=1, mode='real', budget=150.), 'shadow', ('harvest', dict(mode='paused')))):
        reset(wait=False)
        if first: b.set_harvest(mode=first)
        b.auto_raise('loop', 'test', **kw); a = E.proposal_answer(dict(id='raise:main', accept=True, confirm=C)); r = post(E, '/api/live/' + act[0], act[1]); run(b, sim, 2, 60., pl); s1 = S(); p1 = pend(E)
        if 'raise:main' in p1: due(E, 'raise:main')
        run(b, sim, 3, 60., pl); R[nm] = (a.get('ok'), r.get('ok'), p1, s1, S(), r.get('ended'))
    for m in ('off', 'paused', 'shadow'):
        reset(wait=False); b.set_harvest(mode='shadow'); E.LOOP.route_check = rc; a = E.proposal_answer(dict(id='loop:hv1', accept=True, confirm=C)); r = post(E, '/api/live/harvest', dict(mode=m)); s1 = S(); p1 = pend(E)
        if 'loop:hv1' in p1: due(E, 'loop:hv1')
        run(b, sim, 3, 60., pl); R['a promotion, ' + m] = (a.get('ok'), r.get('ok'), p1, s1, S(), r.get('ended'))
    check('W13. the checker\'s nine cases of the harvest (a step of the ladder or a promotion that he approved, then a smaller budget, off, paused, paper or "sell all" on the live page): the approval ends with his click, the answer says so, and a day later the harvest is what he left', all(v[0] and v[1] and v[2] == [] and v[3] == v[4] and v[5] for v in R.values()), R)
    Q = {}
    for clicks in (['conservative'], ['v7', 'conservative']):
        reset(wait=False); E.LOOP.st['authority'].update(cons=dict(since='2026-01-01', off=13)); E.AIB.st['authority'] = dict(on=False, at=None); E.LOOP.st['pending'] = {}; b.set_core_mode('conservative'); E.auth_sync(); E.LOOP.st['verdicts'] = {}; E.authority_daily(time.strftime('%Y-%m-%d')); a = E.proposal_answer(dict(id='auth:cons_off', accept=True, confirm=C)); p0 = pend(E)
        r = [post(E, '/api/live/core_mode', dict(mode=m)) for m in clicks]; p1 = pend(E)
        if 'authority:cons_off' in p1: due(E, 'authority:cons_off')
        Q['>'.join(clicks)] = (a.get('ok'), p0, p1, b.st['core_mode'], [bool(z.get('ended')) for z in r])
    check('W14. the end of V8 that he approved, and then he chooses V8 himself (also by V7 and back): the approval ends, and a day later the core is on V8', all(v[0] and v[1] == ['authority:cons_off'] and v[2] == [] and v[3] == 'conservative' and any(v[4]) for v in Q.values()), Q)
    # the pages show the sentence, each where its click answers
    pages = dict(live=("$('core_msg').textContent=r.ok?'נשמר'+(r.ended", "+' מנות'+(r.ended", "(r.note?'. '+r.note:'')"), loop=("'נדחה'+(j.ended", "$('amsg').textContent=j.ok?'נשמר'+(j.ended", "$('msg').textContent=j.ok?'נשמר'+(j.ended"), ai=("'הסמכות חזרה ל-V7'+(j.ended",), learning=("(j.ended&&j.note?'. '+j.note:'')",), rules=("(j.ended&&j.note?'. '+j.note:'')",), risk=("'נשמר'+(j.ended",), lessons=("(r.ended&&r.note",), factory=("(r.ended&&r.note",))
    miss = [(k, w) for k, ws in pages.items() for w in ws if w not in src(k + '.html')] + ([] if 'r.ended && r.note' in src('auth.js') else ['auth.js']); check('W15. every page that sends one of these clicks shows the sentence of the answer', not miss, miss)
    bye_()


# ================================================================ L. the bot's own stops after a start on older or lost books (S2E-E2)
def fall(ml, seed=7):
    """a harvest with 200$ in real money (its cap: ml%), its books from before the fall, and then prices that fall until its loss cap stops its buys"""
    LB, sim, x, b = SE.real(seed, 'warn', budget=200., flat=False, vol=.8, usd=1000., **K2); settle(b, sim, SE.plan(sim, 0., 0, lab=.5)); pl = SE.plan(sim, 0., 1, lab=.5); assert b.set_harvest(max_loss_pct=ml)['ok']; run(b, sim, 20, 60., pl); old = _jbooks(b); n = 0
    while not b._hv().get('stop_buys') and n < 40: n += 1; sim.shift(-(450 if ml < 10 else 1500)); run(b, sim, 6, 60., pl)
    assert b._hv().get('stop_buys'), 'the cap was not reached'; return LB, sim, x, b, pl, old


def hbuys(x, n0): return [o for o in x.orders_[n0:] if o['side'] == 'BUY' and str(o['cid']).startswith('blha')]
def told(b): return ' '.join(e['text'] for e in b.st['events'] if 'יומן' in e['text'])
def row(b, m='harvest'): return next(r for r in b.modules_view()['rows'] if r['module'] == m)


def l_cap():
    """the harvest's own loss cap (the checker's losscap2): lived on, the same books, older books, no books"""
    O = {}
    for ml in (5., 20.):
        for case in ('lived', 'same', 'older', 'lost'):
            LB, sim, x, b, pl, old = fall(ml); R = b._hv()['real']; cash = round(R['cash'], 2); val = b.hv_value(sim.mid()); said = ''
            b2 = b if case == 'lived' else _jback(b, sim, x, LB, dict(same=_jbooks(b), older=old, lost=None)[case])
            if case == 'lost': said = told(b2); b2.set_mode('live', confirm=LB.CONFIRM)
            if case == 'older': said = told(b2)
            h = b2._hv(); R2 = h.get('real') or {}; at = (h['mode'], round(float(R2.get('cash') or 0.), 2), R2.get('budget_in')); n0 = len(x.orders_); w0 = str(row(b2)); run(b2, sim, 300, 60., pl)
            O[ml, case] = dict(at=at, cash=cash, val=round(val, 2), buys=len(hbuys(x, n0)), stop=bool(b2._hv().get('stop_buys')), mode=b2._hv()['mode'], say=said, row=w0, cap=b2._hv().get('max_loss_pct'))
    B = {k: v for k, v in O.items() if k[1] in ('older', 'lost')}
    check('L1. (the checker\'s losscap2) the harvest reached its loss cap (5%, 20%) and its buys stopped: living on, and a start on the same, older or no books: not one buy of it leaves in the five hours after', all(v['buys'] == 0 and v['stop'] for v in O.values()), {k: (v['buys'], v['stop'], v['mode']) for k, v in O.items()})
    check('L2. on older and on no books it comes back paused, with the cap he set and the cash that the journal\'s line of the stop has: what it lost is not filled up from the core\'s money; the start\'s message and the row on the rules page say why',
          all(v['at'][0] == 'paused' and v['at'][1] <= v['cash'] + .02 and v['at'][1] < 199. and v['cap'] == k[0] and 'תקרת ההפסד' in v['say'] and 'כפי שאישרת' not in v['say'] and 'רק באישור' in v['say'] and 'לקנות שוב: רק באישור שלך' in v['row'] for k, v in B.items()), {k: (v['at'], v['cash'], v['say'], v['row'][:500]) for k, v in B.items()})
    # the way back: only his own request; and the stop's line is one line, by the bot, before the stop
    import auditlog as AL
    LB, sim, x, b, pl, old = fall(5.); J = [o['data'] for o in AL.entries(b.home, kinds=('sleeve',)) if o['data'].get('stop')]; b2 = _jback(b, sim, x, LB, old); r = b2.hv_owner_real(mode='real', budget=200., max_loss_pct=50., confirm=LB.HV_CONFIRM); m1 = (b2._hv()['mode'], bool(b2._hv().get('stop_buys'))); b2.save(); b3 = _jback(b2, sim, x, LB, old); m2 = (b3._hv()['mode'], bool(b3._hv().get('stop_buys')))
    check('L3. the stop has one line in the journal, by the bot, with the stop, the cash and the budget; his new request ends it, and a later start on the same older books ends as his request did', len(J) == 1 and J[0]['by'] == 'bot' and J[0]['mode'] == 'real' and J[0]['cash'] is not None and J[0]['budget'] == 200. and r['ok'] and m1 == ('real', False) and m2 == m1, (len(J), J[:1], r.get('error'), m1, m2))
    LB, sim, x, b, pl, old = fall(5.); cur = _jbooks(b); q = b.override('hv_stop', 24.); b2 = _jback(b, sim, x, LB, cur); check('L3b. his click that lifts this stop for a day is in the journal too: books from before it do not bring the stop back', q.get('ok') and not b2._hv().get('stop_buys') and b2._hv()['mode'] == 'real', (q, b2._hv().get('stop_buys'), b2._hv()['mode']))


LOST_ = 'ספרי החשבון אבדו'
def l_lost():
    """S2E-E2 and S2E-E7, as the owner's session decided: with no books at all a harvest whose last line says 'real' waits, always. A lot writes no line when it is bought or sold"""
    def world(fell=True, **k):
        LB, sim, x, b = SE.real(7, 'warn', budget=0., flat=not fell, vol=.8, usd=1000., **{**K2, **k}); settle(b, sim, SE.plan(sim, 0., 0, lab=.5)); pl = SE.plan(sim, 0., 1, lab=.5); r = b.hv_owner_real(mode='real', budget=200., max_loss_pct=20., confirm=LB.HV_CONFIRM); assert r.get('ok'), r; n = 0
        run(b, sim, 20, 60., pl); old = _jbooks(b)
        while fell and b.hv_value(sim.mid()) > 172 and not b._hv().get('stop_buys') and n < 80: n += 1; sim.shift(-700); run(b, sim, 6, 60., pl)
        return LB, sim, x, b, pl, old
    def back(b, sim, x, LB, pl, old=None, **k):          # (cash: with the lot of a buy that rested at the exchange when the books were lost and filled after the start: live.safety.own_rest_counts books it, and the money stays the harvest's)
        b2 = _jback(b, sim, x, LB, old, **k); t = told(b2); b2.set_mode('live', confirm=LB.CONFIRM); n0 = len(x.orders_)
        for i in range(12): run(b2, sim, 6, 60., pl); sim.shift(-600)
        w = [e['text'] for e in b2.st['events'] if 'כסף אמיתי' in e['text'] and 'קציר' in e['text']]; R = b2._hv().get('real') or {}; return b2, dict(mode=b2._hv()['mode'], cash=round(float(R.get('cash') or 0.) + sum(float(l.get('amt') or 0.) for l in R.get('lots') or []), 2), gap=round(x.btc - b2._books_btc(), 8), budget=R.get('budget_in'), keep=b2._hv_keep(), state=b2.module_state('harvest'), buys=len(hbuys(x, n0)), t=t, row=str(row(b2)), stop=bool(b2._hv().get('stop_buys')))
    LB, sim, x, b, pl, old = world(); lots = len(b._hv()['real']['lots']); v0 = b.hv_value(sim.mid()); up = sum(1 for o in x.orders_ if str(o['cid']).startswith('blha') and o['status'] in ('NEW', 'PARTIALLY_FILLED')); b.save(); b2, a = back(b, sim, x, LB, pl)
    LB, sim, x, bn, pl, _ = world(False); had = len(bn._hv()['real']['lots']) + len(bn._hv()['real'].get('closed') or []); bn2, n = back(bn, sim, x, LB, pl); want = lambda v: v['mode'] == 'paused' and v['cash'] == v['budget'] == 200. and v['keep'] == 'mod' and v['state'] == 'shadow' and v['buys'] == 0 and v['gap'] == 0.
    check('R1. (the checker\'s a_lost) approved in real money, lots bought after that line, a fall to near its loss cap (20%), and the books are lost: it waits paused, with the line\'s money set aside, and not one buy leaves while the price goes on falling; the same for a harvest that never bought', lots >= 2 and v0 < 173 and want(a) and had == 0 and want(n), dict(lots=lots, value=v0, a=a, had=had, n=n))
    say = lambda t: LOST_ in t and 'לא ידועות' in t and 'נספר עם הליבה' in t and 'CEX.IO' in t
    check('R2. the start\'s message and the row on the rules page say that the books were lost, that lots bought after the last line are not known and count with the core, and where to look; the message says that only his request, and 24 hours, turn it on again; and nothing says how much is missing', all(say(v['t']) and say(v['row']) and '24 שעות' in v['t'] and 'כפי שאישרת' not in v['t'] and '200.00$' not in v['t'].split(LOST_)[1] for v in (a, n)), (a['t'], a['row'][:900], n['t']))
    nt = [z for z in row(b2).get('notes') or [] if 'שלא רשומות בספרים' in str(z)]; nn = [z for z in row(bn2).get('notes') or [] if 'שלא רשומות בספרים' in str(z)]
    check('R3. the exchange shows open orders with the harvest\'s own id that no book has: the row gives their number, and no amount', up >= 2 and len(nt) == 1 and f' {up} פקודות' in str(nt[0]) and '$' not in str(nt[0]) and 'BTC' not in str(nt[0]) and len(nn) <= 1, (up, nt, nn))
    b2.save(); b3 = _jback(b2, sim, x, LB, _jbooks(b2)); m3 = (b3._hv()['mode'], b3.module_state('harvest')); r = b3.hv_owner_real(mode='real', budget=200., max_loss_pct=20., confirm=LB.HV_CONFIRM); m4 = (b3._hv()['mode'], b3.module_state('harvest'), LOST_ in str(row(b3)), 'שלא רשומות' in str(row(b3)))
    check('R4. the next start on its own books leaves it waiting; his own approval turns it on again, and the words of the lost books go', m3 == ('paused', 'shadow') and r.get('ok') and m4 == ('real', 'real', False, False), (m3, r.get('error'), m4))
    LB, sim, x, b, pl, old = world(); _, o = back(b, sim, x, LB, pl, old=old); LB, sim, x, b, pl, old = world(); _, u = back(b, sim, x, LB, pl, old='{not a file of books')
    check('R5. older books, which are not lost, keep the rule of before (his approval is the last line: real money); books that cannot be read are lost books', o['mode'] == 'real' and LOST_ not in o['t'] + o['row'] and want(u) and say(u['t']), dict(older=(o['mode'], o['state'], o['t']), unread=u))
    Z = {}
    for nm, act in dict(shadow=lambda b: b.module_shadow('harvest', 'x'), off=lambda b: b.set_harvest('off'), paused=lambda b: b.set_harvest('paused')).items():
        LB, sim, x, b, pl, old = world(); act(b); run(b, sim, 3, 60., pl); lived = _jsig(b); b2 = _jback(b, sim, x, LB, None); s_ = _jsig(b2); Z[nm] = ({k: (lived[k], s_[k]) for k in ('mode', 'budget') if lived[k] != s_[k]}, LOST_ in told(b2) + str(row(b2)), b2._hv().get('lost_books'))
    k = dict(safety=dict(hv_real=True, module_moves=False)); LB, sim, x, b, pl, old = world(**k); b2 = _jback(b, sim, x, LB, None, **k); w = (b2._hv()['mode'], b2._hv_keep(), LOST_ in told(b2) + str(b2._hv()))
    check('R6. a harvest whose last line says shadow, off or paused comes back as before; with live.safety.module_moves off so does one in real money', all(v == ({}, False, None) for v in Z.values()) and w == ('real', None, False), (Z, w))


def l_line():
    """a line with its open lots gives the money of that moment; one without them, as the build before wrote it, is not trusted with books that do not fit"""
    LB, sim, x, b, pl = _jrig(); old = json.loads(_jbooks(b)); old['harvest']['real']['cash'] = -90.; old['harvest']['real']['budget_in'] = 100.; b.module_shadow('harvest', 'x'); assert b.hv_owner_real(mode='real', budget=200., confirm=LB.HV_CONFIRM)['ok']; lived = _jsig(b); b2 = _jback(b, sim, x, LB, json.dumps(old)); s = _jsig(b2)
    check('L4. books whose cash does not fit the journal\'s budget: the line has the harvest\'s cash after its last act, and that is what it gets, no more and no less', {k: s[k] for k in ('mode', 'budget', 'cash', 'ok')} == {k: lived[k] for k in ('mode', 'budget', 'cash', 'ok')} and s['cash'] == 200., (lived, s))


def l_sleeves():
    """the other stops that the bot makes by itself: the controller of a sleeve (faults, the cost limit, the spent budget), the experiment's cap, the account's loss stop, the loop's pause, the harm monitor's demotion"""
    import tradestate as TS; O = {}
    for case in ('older', 'lost'):
        for nm in ('faults', 'cost', 'budget', 'back'):
            LB, sim, x, b, pl = _jrig(enforce=dict(sleeve_ctl='on')); run(b, sim, 3, 30., pl); old = _jbooks(b)
            for s in ('bid', 'swing', 'lab'):
                if nm in ('faults', 'back'):
                    for _ in range(int(b._cp('exc_n'))): b._ctl_exc(s, KeyError('x'))
                elif nm == 'cost': c = b._ctl(s); assert TS.sleeve_cost(c, 9., b._cp('cost_sr'), b.clock()); b._ctl_state(s) if hasattr(b, '_ctl_state') else None
                else: c = b._ctl(s); assert TS.sleeve_pnl(c, -99., 5., b.clock()); b._ctl_op(op='budget', sleeve=s, spent=c['spent'], why=c['why'], mode='on')
            if nm == 'back': run(b, sim, 4, float(b._cp('clear_s')) / 2, pl)
            b.save(); lived = {s: b._ctl(s).get('state') for s in ('bid', 'swing', 'lab')}; b2 = _jback(b, sim, x, LB, old if case == 'older' else None, enforce=dict(sleeve_ctl='on')); got = {s: b2._ctl(s).get('state') for s in lived}; O[nm, case] = (lived, got, [bool(b2._ctl_gate(s, 10.)) for s in lived], told(b2))
    check('L5. a sleeve that its controller stopped (its own faults, its cost, its spent budget) is stopped after a start on older and on no books, with a word in the start\'s message; one that came back by itself is back', all(a == g and all(q) == (k[0] != 'back') and any(q) == (k[0] != 'back') and (k[0] == 'back' or 'לא' in t or t) for k, (a, g, q, t) in O.items()) and all(set(v[0].values()) == {'REDUCING'} for k, v in O.items() if k[0] == 'faults'), O)
    # the account's loss stop in 'on': a breach; his reset
    Q = {}
    for case in ('older', 'lost'):
        for act in ('breach', 'reset'):
            k = dict(safety=dict(hv_real=True, loss_stop='on')); LB, sim, x, b, pl = _jrig(**k); run(b, sim, 4, 60., pl); old = _jbooks(b); b.st['loss_stop'].update(cum=-500., peak=0.); run(b, sim, 3, 60., pl); was = bool(b.st['loss_stop'].get('breached'))
            if act == 'reset': assert b.loss_stop_reset(confirm=CLK).get('ok')
            b.save(); b2 = _jback(b, sim, x, LB, old if case == 'older' else None)          # (the settings of the next start do not have the switch: the journal's line says that it enforced)
            t = told(b2); b2.set_mode('live', confirm=LB.CONFIRM) if case == 'lost' else None; run(b2, sim, 3, 60., pl); Q[act, case] = (was, b2._ls_mode(), bool((b2.st.get('loss_stop') or {}).get('breached')), [bool(b2._loss_stop_gate(s)) for s in LB.LS_SLEEVES], (b2.st.get('loss_stop') or {}).get('resets'), t[-300:])
    check('L6. the account\'s loss stop: a breach under enforcement still stops the sleeves\' entries after a start on older and on no books, and the message says so; after his reset it is not breached, and still enforces', all(v[0] and v[1] == 'on' and v[2] == (k[0] == 'breach') and all(v[3]) == v[2] and any(v[3]) == v[2] for k, v in Q.items()) and all('עצירת ההפסד בחשבון נשארת בתוקף' in v[5] for k, v in Q.items() if k[0] == 'breach') and all(v[4] == 1 for k, v in Q.items() if k[0] == 'reset'), Q)
    # the experiment's cap, the loop's and the authority's pause, the harm monitor's demotion that the owner answered
    P = {}
    for case in ('older', 'lost'):
        for nm in ('experiment', 'loop', 'authority'):
            LB, sim, x, b, pl = _jrig(budget=0. if nm == 'experiment' else 200.); old = _jbooks(b)
            if nm == 'experiment': b.name = 'main2'; assert b.set_experiment('f1', 100., 20., CLK)['ok']; b.name = 'main'; b.plan = dict(pl() if callable(pl) else pl, experiment=dict(id='f1', target=.5, day='d1')); b._experiment_target(1000.); b._experiment_target(970.); _acct(b)
            else: b.auto_pause(nm, 'x')
            lived = _jsig(b); s = _jsig(_jback(b, sim, x, LB, old if case == 'older' else None)); P[nm, case] = {k: (lived[k], s[k]) for k in ('mode', 'budget', 'cash', 'core', 'ex') if lived[k] != s[k]}
    check('L7. the experiment\'s loss cap and the pauses of the loop and of the authority: the same after a start on older and on no books', not any(P.values()), P)
    # the authority's own freeze (a fall from the peak, the day's loss) is not in the account's books at all: it lives in the loop's file, and only the owner ends it
    import authority as AU, datetime as dt
    Z = {}
    for lim in ('max_day_loss_pct', 'max_dd_pct'):
        A, l, b, sim, pl, R, ro, N, T = _auth('on', 'shadow'); A.lim.update({lim: 1., 'max_dd_pct' if lim != 'max_dd_pct' else 'max_day_loss_pct': 99.}); A.daily({'main': b}, '2027-02-01', ratio=1., routes=ro); A.daily({'main': b}, '2027-02-02', ratio=.95, routes=ro); f0 = bool(A.A.get('frozen'))
        back = AU.Authority(type(l)(), clock=lambda: sim.t); back.loop.st.update(json.loads(json.dumps(l.st))); Z[lim] = (f0, bool(back.A.get('frozen')))
    check('L8. the authority\'s freeze by a day\'s loss or a fall from the peak is in the loop\'s own file and not in the account\'s books, so older or lost books of the account do not end it', all(v == (True, True) for v in Z.values()) and "frozen" not in src('livebot.py').split('def _load(')[1][:4000], Z)


def _acct(b):
    """the journal's lines of the act above under this account's name (an experiment runs in a separate account only)"""
    import auditlog as AL; p = AL.jpath(b.home); L = [json.loads(l) for l in open(p, encoding='utf-8')]; os.remove(p); AL._TAIL.clear()
    for o in L: AL.append(b.home, o['kind'], o['data'], acct='main', t=o['t'])


# ================================================================ N. who leads the core after an end, in the words the owner approves (S2E-E3, S2E-E6)
def n_lead():
    """the three places (the row, the click, the moment it comes due) ask one function who leads next; the checker's leads_cases"""
    E, b, sim, x, bar, end, dec, now, T, day = _prig(.5); E.log = lambda *a, **k: None; E.AUTH.log = lambda *a, **k: None; tg0 = E.tg; E.tg = lambda *a, **k: None; C = E.CNSN.CLICK; L = lambda: {r['id']: r for r in E.modules_api()['proposals']}; ck0 = E.AUTH.clock; E.AUTH.clock = lambda: now[0]
    ans = lambda i, **k: E.proposal_answer(dict(id=i, accept=True, confirm=C, gov=(L().get(i) or {}).get('gov'), **k)); champ = lambda **k: dict(dict(f='v7q', t=2.6, step=3, since=day(-30), off=0, approved=True), **k)

    def unk(on):
        T['oc'] = dict(on=True, source='live', mode='reduced', age_days=3.2, why='mock') if on else {}; E.OCHM.update(H=None, alert_day=None, rel={})
        if on: open(E.OCH_PATH(), 'w').write('{')
        elif os.path.exists(E.OCH_PATH()): os.remove(E.OCH_PATH())

    def reset(ch=None, low='on'):
        _loop0(E); _sw(E, b, demote_by_owner=low, raise_by_owner='on', envelope='shadow'); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=False)
        E.LOOP.st['authority'] = dict(on=True, at='x', peak=None, prev=None, last_day=None, frozen=None, strikes={}, demoted={}, actions=[], champion=ch)
        for k in ('authority:follow_off', 'ai_off'): E.gov_cancel(k, 'x')
    V = lambda ai=False, ch=False: E.LOOP.st.update(verdicts=dict(ai=dict(CAND, verdict=CAND['verdict'] if ai else 'נייר'), **(dict(v7q=dict(CAND)) if ch else {})))
    try:
        # the AI's end with an approved champion behind it
        reset(champ()); E.loop_exposure = lambda f: .9; V(ai=True, ch=True); E.AIB.st['authority'] = dict(on=True, at='x'); dec(.3); a = [bar(.5, 80)]; V(ch=True); a.append(bar(.5, 80)); r0 = L()['auth:ai_off']; r = ans('auth:ai_off'); w = pend(E); a.append(bar(.5, 81)); due(E, 'ai_off')
        for i in range(4): now[0] += 86400; a.append(bar(.5, 82 + i))
        y = r0['why']; check('N1. (the checker\'s last case) the AI holds the core at 30%, V7 wants 50%, an approved champion at 90% waits behind it: the row names the champion, the 90% and the rise of 60 points to it with its ramp, not 20 and not "back to V7"; his yes waits 24 hours, and the core then goes where the row said', a[:3] == [.3, .3, .3] and a[-1] == .9 and max(a) == .9 and r.get('pending') and w == ['ai_off'] and all(s in y for s in ('והיעד שלו עכשיו 90%', '60 נקודות', 'האלוף')) and '20 נקודות' not in y and 'לחזור ליעד של V7' not in y, (a, y, r))
        # the champion's end with an AI behind it that decides
        reset(champ()); E.loop_exposure = lambda f: .3; V(ch=True); b0 = bar(.5, 100); V(ai=True); E.LOOP.st['authority']['champion']['off'] = 14; E.authority_daily(day(100)); bar(.5, 100); r1 = L()['auth:follow_off']['why']; E.AIB.st['authority'] = dict(on=True, at='x'); dec(.9); r2 = str((L().get('auth:follow_off') or {}).get('why')); nx = E.lead_after('champion', .5) if hasattr(E, 'lead_after') else {}
        check('N2. the champion\'s end: with nobody behind it the row says V7 and the points to it; when the AI has authority and decides, it names the AI', 'V7' in r1 and 'AI' not in r1 and nx.get('key') == 'ai' and 'AI' in E.AUTH._off_text(E.LOOP.st['authority']['champion'], E.AUTH._follow_dir(E.LOOP.st['authority']['champion'])), (b0, r1, r2, nx))
        # another one leads by the time it comes due: what he approved is not what would happen
        reset(champ()); E.loop_exposure = lambda f: .9; V(ai=True, ch=True); E.AIB.st['authority'] = dict(on=True, at='x'); dec(.3); bar(.5, 110); V(ch=True); bar(.5, 110); ans('auth:ai_off'); E.LOOP.st['authority']['champion'] = None; said = []; E.tg = lambda t, *a, **k: said.append(str(t)); due(E, 'ai_off'); on = E.AIB.st['authority']['on']; c0 = bar(.5, 111); g = next(d_ for d_ in reversed(E._gov_load().get('done') or []) if d_.get('kind') == 'ai_off')
        check('N3. he approved an end after which the champion leads, and by the time it comes due V7 leads: it is not done with the old words, he is told why, and the core stays where it is', on and c0 == .3 and pend(E) == [] and 'auth:ai_off' in L() and g.get('code') == 'next' and any('השתנה מאז האישור' in t for t in said), (on, c0, pend(E), g, said[-2:]))
        E.tg = lambda *a, **k: None
        reset(champ()); E.loop_exposure = lambda f: .3; V(ch=True); bar(.5, 114); bar(.5, 115); V(); E.LOOP.st['authority']['champion']['off'] = 14; E.authority_daily(day(115)); bar(.5, 115); h0 = E.LOOP.st['authority']['champion']['applied']; r = ans('auth:follow_off'); nx0 = (E._gov_load()['pending'].get('authority:follow_off') or {}).get('args', {}).get('next'); nf = getattr(E.AUTH, 'next_fn', None); E.AUTH.next_fn = lambda v7_: dict(key='ai', he='מוח ה-AI', now=.9, full=.9, ramp='')
        try: due(E, 'authority:follow_off')
        finally: E.AUTH.next_fn = nf
        g = next(d_ for d_ in reversed(E._gov_load().get('done') or []) if d_.get('kind') == 'authority:follow_off'); check('N3b. the same for the champion\'s end: he approved it when V7 was to lead, and by then the AI would', r.get('pending') and nx0 == 'v7' and h0 < .5 and g.get('code') == 'next' and bool(E.LOOP.st['authority']['champion']), (r, nx0, h0, g))
        # not known: the champion's exposure, and V7's own target
        reset(champ()); E.loop_exposure = lambda f: None; V(ai=True, ch=True); E.AIB.st['authority'] = dict(on=True, at='x'); dec(.7); bar(.5, 120); V(ch=True); bar(.5, 120); q = L()['auth:ai_off']; check('N4. the one who leads next has no target that is known: the row says so, and it counts as a raise', q['kind'] == 'promote' and q['gov'] and 'לא ידוע' in q['why'], (q['kind'], q['why']))
        O = {}
        for who, lv, v7 in (('champion', .5, .3), ('champion', .2, .5), ('ai', .5, .3), ('ai', .2, .5)):
            reset(champ() if who == 'champion' else None); E.loop_exposure = lambda f: lv; k = 140 + 10 * len(O); i = 'auth:follow_off' if who == 'champion' else 'auth:ai_off'
            if who == 'champion': V(ch=True); bar(v7, k); bar(v7, k + 1); bar(v7, k + 2); now[0] += 86400; V(); E.LOOP.st['authority']['champion']['off'] = 14; E.authority_daily(day(k + 2))
            else: E.AIB.st['authority'] = dict(on=True, at='x'); V(ai=True); dec(lv); bar(v7, k); V()
            bar(v7, k + 3); unk(True); bar(.9, k + 4); q = L()[i]; r = ans(i); bar(.9, k + 5); t1 = b.st['core']['target']; unk(False); t2 = bar(.9, k + 6); O[who, lv] = (q['kind'], q['gov'], 'היעד של V7 לא ידוע עכשיו' in q['why'], 'V7 רוצה עכשיו' in q['why'], bool(r.get('pending')), t1, t2)
        check('N5. (S2E-E6, the checker\'s directed case) V7\'s target is not known when he answers: the champion\'s row says so and shows no older number of V7 as if it were now, as the AI\'s does; his yes waits 24 hours, and the next bar with V7 at 90% does not lift the core', all(v[:3] == ('promote', True, True) and not v[3] and v[4] and v[5] <= max(k[1], .25) and v[6] <= max(k[1], .25) for k, v in O.items()), O)          # (25%: the champion's first day, a quarter from V7)
        reset(champ()); E.loop_exposure = lambda f: .5; V(ch=True); bar(.3, 190); bar(.3, 191); V(); C = E.LOOP.st['authority']['champion']; C['off'] = 14; E.authority_daily(day(191)); bar(.3, 191); v0 = C.get('v7'); h = E.AUTH.champion_target(None, E.loop_exposure) or {}; q = L()['auth:follow_off']
        check('N5b. the same when the plan itself has no target of V7 in this bar (the champion is asked with none): his row keeps no older number', v0 == .3 and C.get('end') and C.get('v7') is None and h.get('target') is not None and h['target'] <= .3 and 'היעד של V7 לא ידוע עכשיו' in q['why'] and q['kind'] == 'promote' and q['gov'], (v0, C.get('v7'), h, q['kind'], q['why'][:200]))
    finally: E.tg = tg0; E.AUTH.clock = ck0; unk(False); end()


def n_one():
    """the direction, the words and the check when it comes due are one function's: no number of a leader that is not the next one"""
    import authority as AU; X = dict(level=.3, now=.3, led=None); X.pop('led'); O = []
    for v7 in (None, .1, .3, .5, 1.):
        for nx in (None, dict(key='v7', he='V7', now=v7, full=v7, ramp=''), dict(key='champion', he='האלוף (v7q)', now=.55, full=.9, ramp='עד 25 נקודות ביום'), dict(key='champion', he='האלוף (v7q)', now=None, full=None, ramp=''), dict(key='champion', he='האלוף (v7q)', now=.1, full=.05, ramp='')):
            if v7 is None and nx and nx['key'] != 'v7' and nx['now'] is not None: continue          # (the engine gives no target of a next leader without V7's own)
            to = AU.lead_to(v7, nx); d = AU.lead_dir(X, v7, nx); tx = AU.lead_he(X, v7) + AU.lead_ask(d, X, v7, nx); O.append((v7, nx and nx['key'], to, d, tx, .3 if v7 is None else min(.3, v7)))
    bad = [o for o in O if (o[3] == 'lower') != (o[2] is not None and o[2] < .3 - 1e-9 and o[2] <= o[5] + 1e-9) or (o[2] is None and 'לא ידוע' not in o[4]) or (o[2] is not None and o[2] > o[5] + 1e-9 and f'{round((o[2] - o[5]) * 100)} נקודות' not in o[4])]
    check('N6. over the targets of V7 and of the next leader: a reduction only when the highest target the core comes to is known and under the level, and nothing rises; the rise in the words is from what the core holds to that target; not known is said', len(O) == 23 and not bad, bad[:3] or O[:4])


# ================================================================ A. "sell all" and a process that ends (S2E-E4)
def a_sell():
    """the owner's "sell all the lots now", and the process ends before, between or after the orders; the start reads books from before the press, or none (the checker's sell_all)"""
    def world(mode0, wait, lots=3):
        LB, sim, x, b = SE.real(7, 'warn', budget=200., flat=False, vol=.3, usd=2000., **K2); pl = SE.plan(sim, .5, 0, lab=0.); run(b, sim, 40, 60., pl); pl = SE.plan(sim, .5, 1, lab=0.); k = 0
        while len(b._hv()['real']['lots']) < lots and k < 40: k += 1; sim.shift(-160); run(b, sim, 6, 60., pl)
        if mode0 == 'paused': b.set_harvest('paused')
        run(b, sim, 4, 60., pl); old = _jbooks(b); lots_ = [dict(l) for l in b._hv()['real']['lots']]; n0 = len(x.orders_); r = b.hv_sell_all('מכור'); assert r.get('ok') and len(lots_) >= 2, (r, len(lots_))
        if wait == 'between':          # the first sell of the sale is filled, the others are not out yet
            c = [0]; f = b._place

            def one(sleeve, side, *a, **k_):
                if sleeve == 'harvest' and side == 'sell':
                    c[0] += 1
                    if c[0] > 1: return None
                return f(sleeve, side, *a, **k_)
            b._place = one; run(b, sim, 4, 60., pl)
        elif wait: run(b, sim, 12, 60., pl)
        return LB, sim, x, b, pl, old, lots_, n0
    sold = lambda x, n0: round(sum(o['true'] for o in x.orders_[n0:] if o['side'] == 'SELL' and str(o['cid']).startswith('blha')), 8); O = {}
    for m in ('real', 'paused'):
        for wait in ('', 'between', 'after'):
            LB, sim, x, b, pl, old, L, n0 = world(m, wait); q = round(sum(l['q'] for l in L), 8); mid = sold(x, n0); b2 = _jback(b, sim, x, LB, old); s1 = told(b2); run(b2, sim, 30, 60., pl); cash = round(float(b2._hv()['real']['cash']), 1); run(b2, sim, 60, 60., pl); R = b2._hv()['real']; n1 = len(x.orders_)
            b2.save(); b3 = _jback(b2, sim, x, LB, _jbooks(b2)); run(b3, sim, 20, 60., pl); O[m, wait] = dict(n=len(L), q=q, mid=mid, all=sold(x, n0), left=len(R['lots']), mode=b2._hv()['mode'], buys=len(hbuys(x, n0)), say=s1, again=sold(x, n1), row=str(row(b2)['why']), core=round(b2.st['core']['btc'], 7), cash=cash)
    tol = 3e-8
    check('A1. (the checker\'s sell_all) "sell all" in a harvest in real money and in a paused one, and a crash before the orders, between them and after them; the start is on books from before the press: every lot is sold once, and only once; the lot that is under the exchange\'s minimum goes to the core as it did, and the harvest\'s cash and the core end the same in all of them', all(abs(v['all'] - O[k[0], 'after']['mid']) <= tol and v['left'] == 0 and v['again'] == 0 and v['buys'] == 0 for k, v in O.items()) and all(O[m, '']['mid'] == 0 and 0 < O[m, 'between']['mid'] < O[m, 'after']['mid'] - tol and O[m, 'after']['mid'] > .5 * O[m, 'after']['q'] for m in ('real', 'paused')) and max(v['cash'] for v in O.values()) - min(v['cash'] for v in O.values()) <= .1 and max(v['core'] for v in O.values()) - min(v['core'] for v in O.values()) <= 3e-5, {k: {q: v[q] for q in ('n', 'q', 'mid', 'all', 'left', 'again', 'buys', 'mode', 'core', 'cash')} for k, v in O.items()})
    lived = {}
    for m in ('real', 'paused'): LB, sim, x, b, pl, old, L, n0 = world(m, 'after'); run(b, sim, 18, 60., pl); lived[m] = round(float(b._hv()['real']['cash']), 1)
    check('A1b. and the cash is that of living through it', all(abs(v['cash'] - lived[k[0]]) <= .1 for k, v in O.items()), (lived, {k: v['cash'] for k, v in O.items()}))
    check('A2. the start\'s message says that the sale goes on and how many lots are left (nothing of it when the sale was done), and the harvest does not buy again', all(('המכירה של כל המנות שביקשת ממשיכה' in v['say'] and f"נשארו {v['n']} מנות" in v['say']) == (k[1] != 'after') and v['mode'] != 'real' for k, v in O.items()), {k: (v['say'], v['mode']) for k, v in O.items()})
    # no books: the lots are not in them
    Z = {}
    for m in ('real', 'paused'):
        LB, sim, x, b, pl, old, L, n0 = world(m, ''); b2 = _jback(b, sim, x, LB, None); t = told(b2); b2.set_mode('live', confirm=LB.CONFIRM); run(b2, sim, 60, 60., pl); r_ = str(row(b2)); Z[m] = (len(L), sold(x, n0), t, r_, b2._hv()['mode'])
    check('A3. with no books the bot does not sell bitcoin it has no record of: the message and the row say how many lots he has to sell by hand, and how', all(v[1] == 0 and f'ביקשת למכור {v[0]} מנות' in v[2] and 'מכור אותן שם ידנית' in v[2] and 'מכור אותן שם ידנית' in v[3] and v[4] != 'real' for v in Z.values()), Z)
    # the sells were filled, and the exchange's own record cannot be booked (adopt_external off): the bitcoin is gone, so nothing is sold a second time
    LB, sim, x, b, pl, old, L, n0 = world('paused', 'after'); q0 = sold(x, n0); b2 = _jback(b, sim, x, LB, old, cfg=dict(adopt_external=False)); b2._mod_line('harvest', by='bot', sell=[l['id'] for l in b2._hv()['real']['lots']]); b2 = _jback(b2, sim, x, LB, old, cfg=dict(adopt_external=False)); hs = lambda: [e['text'] for e in b2.st['events'] if 'לא המשיכה' in e['text']]; run(b2, sim, 30, 60., pl)
    check('A5. the lots were sold already and the record of the exchange cannot book it: the exchange has less bitcoin than the books, so the start sells nothing a second time, and tells him to look', sold(x, n0) == q0 and len(hs()) == 1 and 'מכור אותן שם ידנית' in hs()[0], (q0, sold(x, n0), hs(), [e['text'][:120] for e in b2.st['events'][-6:]]))
    # a later act of his that put it back to buying: the sale is over
    LB, sim, x, b, pl, old, L, n0 = world('paused', 'between'); r = b.hv_owner_real(mode='real', budget=200., confirm=LB.HV_CONFIRM); b.save(); q1 = [bool(l.get('sell_now')) for l in b._hv()['real']['lots']]; b2 = _jback(b, sim, x, LB, old); t = told(b2); run(b2, sim, 5, 60., pl)
    check('A4. he put the harvest back to real money after "sell all": a start does not go on with the sale by its own line', r.get('ok') and 'המכירה של כל המנות' not in t and not b2._hv().get('sell_back'), (r.get('error'), t, q1))


# ================================================================ B, C. "sell all" on a thin book: the start that waits, and the price (the second fix round)
hsells = lambda x, n0=0: [o for o in x.orders_[n0:] if o['side'] == 'SELL' and str(o['cid']).startswith('blha')]
filled = lambda L: round(sum(o['true'] for o in L), 8)


def thin(x, frac):
    """the book holds only a part of what a sell of the harvest asks for; the rest of it rests. Returned: the end of that"""
    rc = x._receive

    def part(t, a):
        if a['side'] != 'SELL' or not str(a['cid']).startswith('blha'): return rc(t, a)
        f0 = x._fill; x._fill = lambda o, q, px, record=True: f0(o, round(q * frac, 8), px, record=record)
        try: return rc(t, a)
        finally: x._fill = f0
    x._receive = part; return lambda: setattr(x, '_receive', rc)


def b_wait():
    """(the checker's a_part4) "sell all": the first sells fill in part and rest, the price falls 1%, the process ends, and the start reads books from before the last lot was bought"""
    def world():
        LB, sim, x, b = SE.real(7, 'warn', budget=200., flat=False, vol=.3, usd=2000., **K2); pl = SE.plan(sim, .5, 0, lab=0.); run(b, sim, 40, 60., pl); pl = SE.plan(sim, .5, 1, lab=0.); k = 0; old = None
        while len(b._hv()['real']['lots']) < 4 and k < 60:
            k += 1; sim.shift(-160); run(b, sim, 6, 60., pl)
            if len(b._hv()['real']['lots']) == 3: old = _jbooks(b)
        run(b, sim, 4, 60., pl); q = round(sum(l['q'] for l in b._hv()['real']['lots']), 8); assert len(b._hv()['real']['lots']) == 4; n0 = len(x.orders_); un = thin(x, .4); assert old and b.hv_sell_all('מכור')['ok']; run(b, sim, 1, 60., pl); un(); sim.shift(-100); return LB, sim, x, b, pl, old, n0, q
    O = {}
    for how in ('lived', 'older'):
        LB, sim, x, b, pl, old, n0, q = world(); part = filled(hsells(x, n0)); b2 = b if how == 'lived' else _jback(b, sim, x, LB, old); had = len(b2._hv()['real']['lots']); n1 = len(b2.st['events']) if how == 'lived' else 0; run(b2, sim, 45, 60., pl)
        O[how] = dict(had=had, q=q, part=part, sold=filled(hsells(x, n0)), left=len(b2._hv()['real']['lots']), buys=len(hbuys(x, n0)), diff=round(b2._books_btc() - x.btc, 8), gave=[e['text'][:90] for e in b2.st['events'][n1:] if 'לא המשיכה' in e['text']])
    L, V = O['lived'], O['older']; tol = 3e-8
    check('B1. all four lots end sold, each once, after a start on books that miss the last of them, as in the process that lived; nothing is bought and nobody is asked to sell by hand', V['had'] == 3 and 0 < V['part'] < V['q'] - tol and L['left'] == V['left'] == 0 and abs(L['sold'] - V['sold']) <= tol and V['sold'] <= V['q'] + tol and L['buys'] == V['buys'] == 0 and abs(V['diff']) <= tol and not V['gave'], O)
    # the list of finished orders is answered only a minute and a half after the start: the lot comes into the books in a step of the running bot, beside its own sell that rests at the exchange
    LB, sim, x, b, pl, old, n0, q = world(); part = filled(hsells(x, n0)); o0 = x.orders; T0 = sim.t; late_ = []

    def orders(account, archived=False, **k):
        if archived and sim.t < T0 + 90.: late_.append(sim.t); raise x.CX.CexError('get_my_orders: timeout', action='get_my_orders', retry=True)
        return o0(account, archived=archived, **k)
    x.orders = orders; b2 = _jback(b, sim, x, LB, old); had = len(b2._hv()['real']['lots']); most = 0; twice = 0
    for i in range(270):
        run(b2, sim, 1, 10., pl); lots = b2._hv()['real']['lots']; most = max(most, len(lots)); live = [o for o in hsells(x, 0) if o['status'] in ('NEW', 'PARTIALLY_FILLED')]; twice = max(twice, len(live) - max(len(lots), 1))
    check('B1c. ...also when the exchange lists the last buy only a minute and a half after the start: the lot is linked to its own sell in the step that finds it, and is sold once', late_ and had == 3 and most == 4 and not b2._hv()['real']['lots'] and filled(hsells(x, n0)) <= q + tol and abs(b2._books_btc() - x.btc) <= tol and twice <= 0, (len(late_), had, most, len(b2._hv()['real']['lots']), filled(hsells(x, n0)), q, round(b2._books_btc() - x.btc, 8), twice))
    # an order of the bot that the books do not have and that the exchange shows for ever: it answers every cancel, and the order stays
    LB, sim, x, b, pl, n0, C = c_world(press=False); old = _jbooks(b); cid = f'blha{int(sim.t)}000099'; x._receive(sim.t, dict(cid=cid, side='SELL', otype='Limit', qty=.00123, price=52000., tif='GTC', exp=None, extra={}, stamp=sim.t)); assert x.by_cid[cid][0]['status'] == 'NEW' and b.hv_sell_all('מכור')['ok']
    x.btc -= .004; c0 = x.cancel; x.cancel = lambda c, oid=None: {} if c == cid else c0(c, oid); b2 = _jback(b, sim, x, LB, old); T0 = sim.t; n1 = len(x.orders_); at = None; hold = float(b2.safe('stale_hold_s', 900)); seen = []
    for i in range(80):
        run(b2, sim, 1, 30., pl); told_ = [e for e in b2.st['events'] if 'לא המשיכה' in e['text']]
        if told_ and at is None: at = round((sim.t - T0) / 60., 1); seen = [(round((o['t'] - T0) / 60., 1), o['price'], o['status']) for o in hsells(x, n1) if o['price'] < 51000.]          # (the lots rest at their targets, 5% up)
    check('B2. an order of the bot that rests at the exchange for ever and is in no book: nothing is sold while it waits, and he is told to sell by hand half an hour after the start, once: not after ten minutes, and not at the end of the time in which such orders are left alone', x.by_cid[cid][0]['status'] == 'NEW' and at is not None and 29.5 <= at <= 31.5 and hold + 120 < 1700 and not seen and len(told_) == 1 and filled(hsells(x, n1)) == 0, (at, hold, seen, len(told_), [(round((o['t'] - T0) / 60., 1), o['status'], o['qty']) for o in hsells(x, n1)][:6]))
    # the bitcoin really is missing, and no order of the bot rests: the time in which such orders are left alone, and two minutes
    LB, sim, x, b, pl, old, n0, q = world(); [x.cancel(o['cid']) for o in hsells(x, 0) if o['status'] in ('NEW', 'PARTIALLY_FILLED')]; x.btc -= q; b2 = _jback(b, sim, x, LB, old, safety=dict(hv_real=True, stale_hold_s=1200)); T0 = sim.t; n1 = len(x.orders_); at = None
    for i in range(60):
        run(b2, sim, 1, 30., pl)
        if at is None and any('לא המשיכה' in e['text'] for e in b2.st['events']): at = round((sim.t - T0) / 60., 1)
    check('B3. bitcoin that is missing with no such order: he is told when stale_hold_s and two minutes have passed (the time is read from the setting: 1200 seconds here, later than the ten minutes that begin after the first five), and nothing is sold', at is not None and 21.5 <= at <= 23.5 and filled(hsells(x, n1)) == 0, (at, filled(hsells(x, n1)), [e['text'][:100] for e in b2.st['events'] if 'מנות' in e['text']][-3:]))
    # the switch of these replays off: the ten minutes of before, and a lot that was just found is not linked to its order here
    LB, sim, x, b, pl, old, n0, q = world(); [x.cancel(o['cid']) for o in hsells(x, 0) if o['status'] in ('NEW', 'PARTIALLY_FILLED')]; x.btc -= q; b2 = _jback(b, sim, x, LB, old, safety=dict(hv_real=True, module_moves=False, own_fill_book=False)); T0 = sim.t; at = None
    for i in range(60):
        run(b2, sim, 1, 30., pl)
        if at is None and any('לא המשיכה' in e['text'] for e in b2.st['events']): at = round((sim.t - T0) / 60., 1)
    check('B4. with live.safety.module_moves (and own_fill_book) off he is told after the ten minutes of before', at is not None and 10. <= at <= 11.5, at)
    O = {}
    for on in (True, False):
        LB, sim, x, b, pl, n0, C = c_world(press=False, safety=dict(hv_real=True, module_moves=on)); l = b._hv()['real']['lots'][-1]; c = l['sell_cid']; o = b.st['orders'].pop(c); l['sell_cid'] = None; b._own_open = {c: dict(cid=c, side='sell', type='limit', qty=l['q'], price=o['price'], filled=0.)}; b._own_link(); O[on] = (b._hv()['real']['lots'][-1]['sell_cid'] == c, c in b.st['orders'], c in b._own_open)
    check('B5. a lot that was just put in the books is linked to its own sell that rests at the exchange; with the switch off it is left as it is', O == {True: (True, True, False), False: (False, False, True)}, O)


def c_world(seed=7, frac=.4, press=True, **k):
    """three lots of 0.002 BTC on a flat price, the core settled beside them; "sell all" on a thin book: each sell fills `frac` of its size and the rest of it rests"""
    LB, sim, x, b = SE.real(seed, 'warn', budget=400., lots=[(.002, 50000. * (1 - .01 * i), 50000. * 1.05) for i in range(3)], btc=.006, flat=True, usd=3000., **{**K2, **k}); pl = SE.plan(sim, .5, 0, lab=0.); settle(b, sim, pl); pl = SE.plan(sim, .5, 1, lab=0.); settle(b, sim, pl); n0 = len(x.orders_); C = []; c0 = x.cancel

    def cancel(cid, oid=None):
        if str(cid).startswith('blha'): C.append((sim.t, cid))
        return c0(cid, oid)
    x.cancel = cancel
    if press:
        un = thin(x, frac); assert b.hv_sell_all('מכור')['ok']; j = 0
        while len(hsells(x, n0)) < 3 and j < 20: j += 1; run(b, sim, 1, 10., pl)
        un(); assert [o['status'] for o in hsells(x, n0)] == ['PARTIALLY_FILLED'] * 3; C.clear()
    return LB, sim, x, b, pl, n0, C


def c_chase():
    """live.safety.sell_now_chase: a "sell now" order that the market left above it"""
    left = lambda b: [round(l['q'], 6) for l in b._hv()['real']['lots']]; diff = lambda b, x: round(b._books_btc() - x.btc, 8); tol = 3e-8
    LB, sim, x, b, pl, n0, C = c_world(); core = b.st['core']['btc']; sim.shift(-100); T0 = sim.t; gone = None
    for i in range(60):
        run(b, sim, 1, 10., pl)
        if not left(b) and gone is None: gone = sim.t - T0
    L = hsells(x, n0); N = L[3:]; bid = sim.book()[0]; ca = [round(t - T0) for t, c in C]
    check('C1. "sell all" fills in part and the price falls 1%: after a minute above the bid each order is cancelled once, and what is left goes out at the bid of now: all the lots are sold within three minutes, each once, and the core is as it was', gone is not None and gone <= 180 and filled(L) == .006 and len(ca) == 3 and all(60 <= t <= 80 for t in ca) and len(N) == 3 and all(abs(o['price'] / bid - .998) < 1e-3 and abs(o['qty'] - .0012) < 1e-9 for o in N) and b.st['core']['btc'] == core and abs(diff(b, x)) <= tol, dict(gone=gone, cancels=ca, sold=filled(L), new=[(o['qty'], o['price'], o['status'], round(o['t'] - T0)) for o in N], left=left(b), diff=diff(b, x)))
    # a fill of the moment before the cancel, that the record of the order says only later
    O = {}
    for seed, late, dt in ((4, 20., 10.), (4, 20., 60.), (2, 45., 10.), (4, 120., 10.), (1, 400., 10.), (4, 400., 60.)):
        LB, sim, x, b, pl, n0, C = c_world(seed=seed); core = b.st['core']['btc']; sim.shift(-100); x.p_late = 1.; x.late_max_s = late; x.rng = random.Random(seed + 1); run(b, sim, int(1500 / dt), dt, pl); O[seed, late, dt] = (filled(hsells(x, n0)), left(b), diff(b, x), round(b.st['core']['btc'] - core, 6), round(.006 - filled(hsells(x, n0)), 6))
    check('C2. a fill that shows late, 20 seconds to 7 minutes after the cancel: nothing is sold twice, the books end as the exchange, and the core\'s books are not cut meanwhile (only what is under the exchange\'s minimum goes to it)', all(v[0] <= .006 + tol and not v[1] and abs(v[2]) <= tol and abs(v[3] - v[4]) <= 2e-6 for v in O.values()), O)
    O = {}
    for seed, late, dt in ((4, 20., 10.), (2, 45., 10.), (4, 120., 10.), (4, 400., 60.)):          # (the exchange's list of ended orders, the other way to such a fill, is not read here)
        LB, sim, x, b, pl, n0, C = c_world(seed=seed); b.cfg['adopt_external'] = False; core = b.st['core']['btc']; sim.shift(-100); x.p_late = 1.; x.late_max_s = late; x.rng = random.Random(seed + 1); run(b, sim, int(1500 / dt), dt, pl); O[seed, late, dt] = (filled(hsells(x, n0)), left(b), diff(b, x), round(b.st['core']['btc'] - core, 6), round(.006 - filled(hsells(x, n0)), 6))
    check('C2b. ...also when only the record of the order itself can tell it (adopt_external off)', all(v[0] <= .006 + tol and not v[1] and abs(v[2]) <= tol and abs(v[3] - v[4]) <= 2e-6 for v in O.values()), O)
    # the exchange does not answer the cancel: it never came, or it did and only the answer is lost
    Q = {}
    for how in ('never came', 'came'):
        LB, sim, x, b, pl, n0, C = c_world(); sim.shift(-100); T0 = sim.t; c1 = x.cancel; end = T0 + 330.; CX = x.CX

        def silent(cid, oid=None):
            if sim.t >= end or not str(cid).startswith('blha'): return c1(cid, oid)
            C.append((sim.t, cid)) if how != 'came' else c1(cid, oid); raise CX.CexError('do_cancel_my_order: timeout', action='do_cancel_my_order', retry=True)
        x.cancel = silent; two = 0
        for i in range(90):
            run(b, sim, 1, 10., pl); open_ = [o for o in hsells(x, n0) if o['status'] in ('NEW', 'PARTIALLY_FILLED')]; two = max(two, len(open_), sum(o['qty'] - o['true'] for o in open_) > .0036 + tol and 99 or 0)
        by = collections.defaultdict(list); [by[c].append(t) for t, c in C]; Q[how] = dict(sold=filled(hsells(x, n0)), left=left(b), two=two, n=len(hsells(x, n0)), per=[len(v) for v in by.values()], gap=min([b_ - a_ for v in by.values() for a_, b_ in zip(v, v[1:])] or [60.]), diff=diff(b, x))
    check('C3. an exchange that does not answer the cancel, whether it did it or not: no second order of a lot while the first one can still rest, one cancel a minute at most, and each lot is sold once when it answers', all(v['sold'] == .006 and not v['left'] and v['two'] == 3 and v['n'] == 6 and v['gap'] >= 60 and abs(v['diff']) <= tol for v in Q.values()) and min(Q['never came']['per']) >= 4 and max(Q['came']['per']) == 1, Q)
    # a price that swings around the bid
    LB, sim, x, b, pl, n0, C = c_world(); f0 = x._fill; x._fill = lambda *a_, **k_: None          # (others are first in line: the price touches the order and nothing of it fills)
    for i in range(20): sim.shift(-60); run(b, sim, 5, 10., pl); sim.shift(61); run(b, sim, 1, 10., pl)
    a = (len(C), len(hsells(x, n0)), [bool(l.get('sell_now')) for l in b._hv()['real']['lots']]); x._fill = f0
    LB, sim, x, b, pl, n0, C = c_world(); f0 = x._fill; x._fill = lambda o, q, px, record=True: f0(o, round(q * .3, 8), px, record=record) if o['t'] == sim.t else None; W = collections.defaultdict(list)          # (three tenths at once, and no more)
    for i in range(24): sim.shift(-40 if i % 4 != 3 else 10); run(b, sim, 9 if i % 4 != 3 else 2, 10., pl)
    x._fill = f0; lot = {r['cid']: r.get('hv_lot') for r in b.st['orders'].values()}; [W[lot.get(c)].append(t) for t, c in C]; g = min([b_ - a_ for v in W.values() for a_, b_ in zip(v, v[1:])] or [0.])
    check('C4. a price that goes under the order and comes back within 50 seconds, twenty times: no cancel at all. A price that keeps falling on a thin book, with short rises: no more than one cancel a minute for each lot, and nothing is sold twice', a == (0, 3, [True] * 3) and len(W) == 3 and min(map(len, W.values())) >= 4 and g >= 60 and filled(hsells(x, n0)) <= .006 + tol and abs(diff(b, x)) <= tol, (a, {k: [round(t - v[0]) for t in v] for k, v in W.items()}, g, filled(hsells(x, n0)), diff(b, x)))
    # an order that nobody asked to sell now is not touched, and the switch off is the build before
    LB, sim, x, b, pl, n0, C = c_world(press=False); o0 = [(o['cid'], o['status'], o['price']) for o in hsells(x)]; sim.shift(-100); run(b, sim, 60, 20., pl); s_ = ([(o['cid'], o['status'], o['price']) for o in hsells(x)] == o0 and len(o0) == 3, len(C))
    k = dict(safety=dict(hv_real=True, sell_now_chase=False)); LB, sim, x, b, pl, n0, C = c_world(**k); o1 = [(o['cid'], o['price']) for o in hsells(x, n0)]; sim.shift(-100); run(b, sim, 90, 20., pl); m1 = (len(C), [(o['cid'], o['price']) for o in hsells(x, n0)] == o1, left(b)); sim.shift(105); run(b, sim, 6, 20., pl); m2 = (left(b), filled(hsells(x, n0)), len(hsells(x, n0)))
    check('C5. the sells that rest at their targets stay where they are; with live.safety.sell_now_chase off a "sell now" order waits at its old price until the price comes back to it, and no order is cancelled or sent', s_ == (True, 0) and m1 == (0, True, [.002] * 3) and m2 == ([], .006, 3), (s_, m1, m2))
    # what is missing is not told at all: an exit is not held for good
    LB, sim, x, b, pl, n0, C = c_world(); sim.shift(-100); run(b, sim, 7, 10., pl); T0 = sim.t; x.btc -= .0005; run(b, sim, 48, 10., pl); h0 = len(hsells(x, n0)); run(b, sim, 60, 10., pl); h1 = len(hsells(x, n0)); w = codes(b).get('exit_resend_wait')
    check('C6. bitcoin that leaves the exchange in that minute for another reason: the sale waits ten minutes at most, with its record, and then goes on by the rules of before', h0 == 3 and h1 > 3 and w and not left(b), (h0, h1, w, left(b)))


# ================================================================ P. a stop that is over, a stop with money set aside, and the words of the start (S2E-E5)
def p_stop():
    def go(case, w=.5, **k):
        LB, sim, x, b = SE.real(7, 'warn', budget=200., flat=True, usd=1000., **dict(K2, **k)); pl = SE.plan(sim, w, 0, lab=0.); settle(b, sim, pl); pl = SE.plan(sim, w, 1, lab=0.); settle(b, sim, pl); old = _jbooks(b); return LB, sim, x, b, pl, old
    f = lambda b, sim: dict(mode=b._hv()['mode'], cash=round(float((b._hv().get('real') or {}).get('cash') or 0.), 2), value=round(b.hv_value(sim.mid()), 2), keep=b._hv_keep(), stopping=bool(b._ctl('harvest').get('stopping'))); O = {}
    for case in ('older', 'lost'):
        LB, sim, x, b, pl, old = go(case); r = [b.stop_sleeve('harvest').get('ok')]; run(b, sim, 6, 60., pl); b.restart_sleeve('harvest', via='governance'); r.append(b.hv_owner_real(mode='real', budget=200., confirm=LB.HV_CONFIRM).get('ok')); run(b, sim, 3, 60., pl); lived = f(b, sim); b2 = _jback(b, sim, x, LB, old if case == 'older' else None); t = told(b2)
        if case == 'lost': b2.set_mode('live', confirm=LB.CONFIRM)
        run(b2, sim, 30, 60., pl); O[case] = (r, lived, f(b2, sim), t, [e['text'] for e in b2.st['events'] if 'עברו לליבה' in e['text']])
    check('P1. (the checker\'s stop_real) stopped, the controller released, approved in real money again, and a start on books from before the stop: the stop is not done a second time, and the harvest is as he left it; with no books at all it has his 200$ and waits for his request (the owner session\'s decision on S2E-E2 and S2E-E7)',
          all(all(v[0]) and v[1]['mode'] == 'real' and v[2] == dict(v[1], **({} if k == 'older' else dict(mode='paused', keep='mod'))) and not v[4] and ('כפי שאישרת' in v[3]) == (k == 'older') for k, v in O.items()), O)
    Q = {}
    for case in ('older', 'lost'):
        for acts in ('stop', 'pause+stop'):
            k = dict(enforce=dict(hv_move_cash='on')); LB, sim, x, b, pl, old = go(case, w=1., **k)
            if acts != 'stop': b.set_harvest('paused'); run(b, sim, 3, 60., pl)
            b.stop_sleeve('harvest'); run(b, sim, 6, 60., pl); lived = f(b, sim); b2 = _jback(b, sim, x, LB, old if case == 'older' else None, **k)
            if case == 'lost': b2.set_mode('live', confirm=LB.CONFIRM)
            run(b2, sim, 60, 60., pl); Q[case, acts] = (lived, f(b2, sim), [e['text'] for e in b.st['events'] + b2.st['events'] if 'עברו לליבה' in e['text']])
    check('P2. (the checker\'s stop_held) the harvest\'s 200$ are set aside by enforce.hv_move_cash and he stops the harvest: after a start on older or on no books they are still set aside, and no text says that 0.00$ moved', all(v[0]['value'] == v[1]['value'] == 200. and v[1]['mode'] == 'paused' and not any(' 0.00$ מזומן' in t for t in v[2]) and any('נשארים שמורים בצד' in t for t in v[2]) for v in Q.values()), Q)
    LB, sim, x, b, pl, old = go('x'); b.stop_sleeve('harvest'); run(b, sim, 6, 60., pl); t = [e['text'] for e in b.st['events'] if 'עברו לליבה' in e['text']]
    check('P3. a stop whose cash becomes the core\'s says the amount that moved', len(t) == 1 and '200.00$ מזומן' in t[0], t)
    # the words "as you approved": only where this very line is his approval
    W = {}
    for by in ('owner', 'loop', 'bot'):
        LB, sim, x, b, pl = _jrig(); old = _jbooks(b); b.set_harvest(budget=180., by=by) if by != 'bot' else b._mod_line('harvest', by='bot'); b2 = _jback(b, sim, x, LB, old); W[by] = (b2._hv()['mode'], told(b2))
    check('P4. "as you approved" stands in the start\'s message only when the last line is his own act; a line of the loop or of the bot itself says "as before the start"', all(v[0] == 'real' for v in W.values()) and 'כפי שאישרת' in W['owner'][1] and all('כפי שאישרת' not in W[k][1] and (not W[k][1] or 'כמו לפני ההפעלה' in W[k][1]) for k in ('loop', 'bot')), W)
    # an emergency sale: its line has the price, so the sold lots close at it on older books
    Z = {}
    for case in ('older', 'lost'):
        LB, sim, x, b, pl = SEfall(); old = _jbooks(b); r = b.liquidate('מכור הכול'); run(b, sim, 3, 30., pl); lived = _money(b); b2 = _jback(b, sim, x, LB, old if case == 'older' else None); Z[case] = (r.get('ok'), lived, _money(b2), b2.st['core'].get('btc'))
    check('P5. the emergency sale and a start on older books: the harvest\'s lots are closed at the price of the sale, with the result they had, and none of them comes back', Z['older'][0] and Z['older'][1] == Z['older'][2] and Z['older'][2]['lots'] == 0 and Z['lost'][2]['lots'] == 0, Z)


def p_mode():
    """(the checker's a_off_books) switched off, paused, and moved to shadow with its money set aside; books of the moment when it was off"""
    O = {}
    for how in ('lived', 'older', 'lost'):
        LB, sim, x, b = SE.real(7, 'warn', budget=200., flat=True, usd=1000., **K2); pl = SE.plan(sim, 1., 0, lab=0.); settle(b, sim, pl); pl = SE.plan(sim, 1., 1, lab=0.); r = [b.set_harvest('off').get('ok')]; old = _jbooks(b); r += [b.set_harvest('paused').get('ok'), b.module_shadow('harvest', 'x').get('ok')]
        b2 = b if how == 'lived' else _jback(b, sim, x, LB, old if how == 'older' else None)
        if how == 'lost': b2.set_mode('live', confirm=LB.CONFIRM)
        run(b2, sim, 40, 60., pl); O[how] = (r, b2._hv()['mode'], round(b2.hv_value(sim.mid()), 2), b2._hv_keep(), round(b2.st['core']['btc'] * sim.mid()))
    check('P6. (the checker\'s a_off_books) the harvest off, then paused, then to shadow with its 200$ set aside; a start on books of the moment when it was off, or on none: it is paused with its money, and the core does not buy with it', all(all(v[0]) and v[1:4] == ('paused', 200., 'mod') for v in O.values()) and max(v[4] for v in O.values()) - min(v[4] for v in O.values()) <= 1, O)
    k = dict(safety=dict(hv_real=True, module_moves=False)); LB, sim, x, b = SE.real(7, 'warn', budget=200., flat=True, usd=1000., **K2); pl = SE.plan(sim, 1., 0, lab=0.); settle(b, sim, pl); b.set_harvest('off'); old = _jbooks(b); r = [b.set_harvest('paused').get('ok'), b.module_shadow('harvest', 'x').get('ok')]; b2 = _jback(b, sim, x, LB, old, **k)
    check('P7. with live.safety.module_moves off the mode stays the one of the books, as before', all(r) and (b2._hv()['mode'], b2._hv_keep()) == ('off', 'mod'), (r, b2._hv()['mode'], b2._hv_keep()))


def SEfall():
    """a harvest with open lots on a price that fell"""
    LB, sim, x, b = SE.real(7, 'warn', budget=200., flat=False, vol=.3, usd=2000., **K2); pl = SE.plan(sim, .5, 0, lab=0.); run(b, sim, 40, 60., pl); pl = SE.plan(sim, .5, 1, lab=0.); k = 0
    while len(b._hv()['real']['lots']) < 3 and k < 40: k += 1; sim.shift(-160); run(b, sim, 6, 60., pl)
    assert len(b._hv()['real']['lots']) >= 2; run(b, sim, 3, 60., pl); return LB, sim, x, b, pl
def _money(b):
    R = b._hv().get('real') or {}; return dict(mode=b._hv()['mode'], lots=len(R.get('lots') or []), cash=round(float(R.get('cash') or 0.), 1), n=len(R.get('closed') or []), pnl=round(sum(float(c.get('usd') or 0.) for c in R.get('closed') or []), 1))


# ================================================================ M. the coins of lots that the books miss, the first line, the release's clock (S2E-E7, S2E-E8)
def m_lots():
    import auditlog as AL; O = {}
    for act in ('shadow', 'paused', 'real'):
        LB, sim, x, b, pl = SEfall(); r = b.module_shadow('harvest', 'x') if act == 'shadow' else b.set_harvest('paused') if act == 'paused' else b.set_harvest(budget=190.); run(b, sim, 2, 60., pl) if act != 'real' else None; R = b._hv()['real']; n = len(R['lots']); q = sum(l['q'] for l in R['lots']); cash = R['cash']
        b2 = _jback(b, sim, x, LB, None); t = told(b2); b2.set_mode('live', confirm=LB.CONFIRM); run(b2, sim, 2, 60., pl); w = str(row(b2)['why']) + str(row(b2).get('doubt')) + str(row(b2)); O[act] = (r.get('ok'), n, w, f'{q:.8f} BTC' in w, f'{cash:.2f}$, המזומן שלו' in w, 'נספר מעכשיו עם הליבה' in w, 'הכסף שלו שמור בצד' in w, t)
    check('M1. (the checker\'s lots_lost) the books are lost and the harvest held lots: the row says what is set aside (its cash) and what the core has from now on (the bitcoin of those lots), each with its amount, and not that all its money is set aside; the start\'s message, which leaves the computer, has no amount of bitcoin', all(v[0] and v[1] >= 2 and v[3] and v[4] and v[5] and not v[6] and f'{v[1]} מנות' in v[2] and 'BTC' not in v[7] for v in O.values()), O)
    # the first line of this build
    LB, sim, x, b, pl = _jrig(); p = AL.jpath(b.home); os.remove(p) if os.path.exists(p) else None; AL._TAIL.clear(); b.save(); bk = json.loads(_jbooks(b)); bk.get('ctl', {}).pop('op', None); b1 = _jback(b, sim, x, LB, json.dumps(bk)); J = [o['data'] for o in AL.entries(b.home, kinds=('sleeve',)) if o['data'].get('first')]; ev = told(b1); bx = _jback(b1, sim, x, LB, json.dumps(bk)); ex_ = told(bx); sx = _jsig(bx); b1.save()
    n1 = len(AL.entries(b.home, kinds=('sleeve',))); b1 = _jback(b1, sim, x, LB, _jbooks(b1)); n2 = len(AL.entries(b.home, kinds=('sleeve',))); b2 = _jback(b1, sim, x, LB, None); s = _jsig(b2); v = b2.hv_value(sim.mid())
    check('M2. the first start of this build writes one line for each module with its present state (by the bot, "the first line of this build"), once and with no message; a harvest that went to real money before this build is then known on lost books: its money stays its own', sorted(o['sleeve'] for o in J) == sorted(LB.MODULES) and all(o['by'] == 'bot' and 'השורה הראשונה' in o['why'] for o in J) and not ev and n1 == n2 and s['budget'] == 200. and v == 200. and s['mode'] in ('real', 'paused'), ([o['sleeve'] for o in J], ev, n1, n2, s, v))
    check('M2b. the process ended before the books of that first start were saved: the next start reads the same lines, nothing changes, and it says nothing', not ex_ and sx['mode'] == 'real' and sx['budget'] == 200., (ex_, sx))
    off = {}
    for nm, k in dict(switch=dict(safety=dict(hv_real=True, module_moves=False)), audit=dict(enforce=dict(audit='off'))).items():
        LB, sim, x, b, pl = _jrig(**k); off[nm] = [o['data'] for o in AL.entries(b.home, kinds=('sleeve',)) if o['data'].get('first')]
    LB, sim, x, b, pl = _jrig(); b.st['mode'] = 'off'; b.save(); os.remove(AL.jpath(b.home)); AL._TAIL.clear(); b2 = _jback(b, sim, x, LB, _jbooks(b)); off['no money'] = [o['data'] for o in AL.entries(b.home, kinds=('sleeve',)) if o['data'].get('first')]
    check('M3. with live.safety.module_moves off, with the journal off, and for an account that is not in real money: no first line', not any(off.values()), off)


def m_clock():
    """S2E-E8 (the checker's release_stuck): pause, off, pause"""
    O = {}
    for seq in (('paused',), ('paused', 'off', 'paused'), ('paused', 'real', 'paused')):
        LB, sim, x, b, pl = _jrig(w=.5); logs = []; b.log = lambda *a: logs.append(' '.join(map(str, a))[-300:])
        for i, m in enumerate(seq): r = b.set_harvest(mode=m, **(dict(confirm=LB.HV_CONFIRM) if m == 'real' else {})); assert r.get('ok'), r; run(b, sim, 2, 60., pl) if i < len(seq) - 1 else None
        run(b, sim, 20, 60., pl); c1 = round(b._hv()['real']['cash'], 2); run(b, sim, 60, 60., pl); O[seq] = (c1, round(b._hv()['real']['cash'], 2), sum('KeyError' in l or 'Traceback' in l for l in logs), logs[:1])
    check('M4. pause, off, pause: the hour of the release starts again and the free cash is the core\'s after it, as after one pause; no error in the log', all(v[0] == 200. and v[1] == 0. and v[2] == 0 for v in O.values()), O)
    LB, sim, x, b, pl = _jrig(w=.5); logs = []; b.log = lambda *a: logs.append(' '.join(map(str, a))[-300:]); b.set_harvest(mode='paused'); b._hv()['blocked_kind'] = 'paused'; b._hv().pop('blocked_since', None); run(b, sim, 20, 60., pl); c1 = round(b._hv()['real']['cash'], 2); run(b, sim, 60, 60., pl)
    check('M5. books that an earlier build left with the kind of the hold and without its time: the same hour, no error', c1 == 200. and round(b._hv()['real']['cash'], 2) == 0. and not [l for l in logs if 'KeyError' in l or 'Traceback' in l], (c1, b._hv()['real']['cash'], logs[:2]))


# ================================================================ K. the list of the writes (S2E-E9)
def k_list():
    """the checker's lines (e14), each in a function of its own in one copy of the app: what the list sees; and what it says it does not see"""
    import s2e_writers as WR, tempfile
    P = {"b.st['core_mode']='v7'": 'write_core_mode', "b.set_harvest(budget=900.)": 'call_set_harvest', "H=b.st['harvest'];H.update(mode='real')": 'write_harvest_mode', "b.st['modules'].pop('swing',None)": 'write_modules', "b.st['core']['target']=1.0": 'write_core_target',
         "b.st['harvest']['rel']=dict(usd=100.)": 'write_harvest_rel', "b.st['harvest'].pop('held',None)": 'write_harvest_held', "b.st['harvest'].pop('stop_buys',None)": 'write_harvest_stop_buys', "b.st['harm']['demoted']={}": 'write_demoted', "b.st['ctl']['harvest']['stopped']=None": 'write_ctl_stopped',
         "b.cfg['enforce']['raise_by_owner']='off'": 'write_raise_by_owner', "b._place('core','buy',.01,1e5)": 'call__place', "f=b.set_harvest;f(mode='real')": 'ref_set_harvest', "f=getattr(b,'set_swing');f(True)": 'ref_set_swing', "b.st['halt']=None": 'write_halt', "b.st['halts'].clear()": 'write_halts', "b.resume('x')": 'call_resume',
         "b.halt('manual','x')": 'call_halt', "b.st['lab']['share']=.5": 'write_lab_share', "b._ctl('swing').pop('stopping',None)": 'write_ctl_stopping', "b._hv()['cut']=None": 'write_harvest_cut'}
    d = tempfile.mkdtemp(prefix='app_'); [shutil.copy(os.path.join(APP, f), d) for f in os.listdir(APP) if f.endswith('.py')]
    with open(os.path.join(d, 'monitors.py'), 'a', encoding='utf-8') as fh: fh.write('\n' + ''.join(f'def zz{i}(b):\n    {l}\n' for i, l in enumerate(P)))
    o, T = WR.scan(d), WR.table(); shutil.rmtree(d); miss = {l: w for i, (l, w) in enumerate(P.items()) if ('monitors.py', f'zz{i}') not in o.get(w, set()) - T.get(w, set())}
    check('K1. every line that the checker put where it does not belong is seen by the list of E14, with the name of what it writes or calls: orders, halts and their end, the core\'s target, the release, the held money and the stops of the harvest, a stopped sleeve, a demoted route, an enforce switch in memory, a function under another name', not miss, miss)
    n = open(os.path.join(here, 'test_v011_s2e.py'), encoding='utf-8').read(); n = n[n.index("check('E14."):][:2500]; check('K2. the name of E14 says what it covers and what it does not', all(x in n for x in ('It covers functions, not lines', 'It does not see:', 'built at run time', 'one more line inside a function that is allowed', 'an order, a halt and its end')), n[-600:])


# ================================================================ F. one check for each planted fault that nothing caught (S2E-E10)
def f_lead():
    """P1, P3, P4, P5, P7: the end of a lead"""
    import authority as AU
    E, b, sim, x, bar, end, dec, now, T, d = _prig(); E.log = lambda *a, **k: None; tg0 = E.tg; E.tg = lambda *a, **k: None; cand = lambda on: E.LOOP.st.update(verdicts=dict(ai=dict(verdict=CAND['verdict'] if on else 'נייר')))
    try:
        core = lambda: b.st['core']['target']; E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.3); bar(.5, 0); cand(False); o = []
        for v in (.5, .2, .1, .5): bar(v, 1); o.append(core())          # one decision day
        bar(.5, 2); o.append(core())
        check('F1. (P1) inside one decision day the core follows V7 down under a held level, each time it falls; up again only with the next day\'s decision', o == [.3, .2, .1, .1, .3], o)
        _loop0(E); E.AIB.st.update(rt_hist=[], decisions=[]); E.AIB.st['authority'] = dict(on=True, at='x'); cand(True); dec(.2); bar(.5, 10); cand(False); bar(.5, 10); h0 = isinstance(E.AIB.st['authority'].get('end'), dict); w0 = 'auth:ai_off' in {r['id'] for r in E.modules_api()['proposals']}; cand(True); now[0] += 3600; dec(.4); g = [bar(.5, 11)]; now[0] += 86400; dec(.6); g += [bar(.5, 12), bar(.5, 13)]
        check('F5. (P5) an AI that is a candidate again leads again with its new decisions; its end and the row are gone', h0 and w0 and 'end' not in E.AIB.st['authority'] and 'auth:ai_off' not in {r['id'] for r in E.modules_api()['proposals']} and g[0] == .4 and g[-1] == .6, (h0, w0, g))
        # P7: a request of such an act that has no direction (a row of an earlier build, or with the switches off) is the 24 hours that he was told
        _loop0(E); _sw(E, b, demote_by_owner='on', raise_by_owner='on'); E.LOOP.st['authority'] = dict(on=True, at='x', peak=None, prev=None, last_day=None, frozen=None, strikes={}, demoted={}, actions=[], proposals={}); E.LOOP.st['verdicts'] = dict(hv_h_dir4e=dict(CAND)); E.auth_sync(); Q = {}
        for nm, a in dict(none={}, up=dict(dir='raise')).items():
            E.AUTH.A['hv_variant'] = None; r = E.gov_request('authority:hv_variant', 'x', dict(kind='hv_variant', f='hv_h_dir4e', **a)); assert r.get('pending'), r; E.gov_tick(); Q[nm] = (pend(E), E.AUTH.A.get('hv_variant')); E.gov_cancel('authority:hv_variant', 'x')
        check('F7. (P7) only a request that was approved as a raise and that lowers now is done at once; one with no direction in it waits its 24 hours', Q == dict(none=(['authority:hv_variant'], None), up=([], 'hv_h_dir4e')), Q)
    finally: E.tg = tg0; end()
    # the champion: the record of its end on the disk, and a candidate again on the same day
    day = lambda i: f'2027-02-{1 + i:02d}'; A, l, b2, sim2, pl, R, ro, N, T2 = _auth('on', 'shadow'); disk = []; l.save = lambda: disk.append(json.dumps(l.st)); A.A['champion'] = dict(f='v7q', t=2.6, step=3, since=day(0), off=14, approved=True, applied=.3, applied_day=day(0), base=.3); f = lambda v, e=1., a=A: (a.champion_target(v, lambda _: e, now=sim2.t) or {}).get('target')
    g0 = f(.5); n = len(disk); rec = json.loads(disk[-1])['authority']['champion'].get('end') if disk else None; A.A['champion'].update(applied=.05); back = AU.Authority(type(l)(), clock=lambda: sim2.t); back.loop.st.update(json.loads(disk[-1]) if disk else dict(authority=dict(A.A, champion=dict(A.A['champion'], end=None)))); back.mode_fn = A.mode_fn; g1 = f(.5, a=back)
    check('F3. (P3) the record of the champion\'s end is on the disk when it is made, before anything else saves: a process that ends in that minute starts with the same level', g0 == .3 and n == 1 and (rec or {}).get('level') == .3 and g1 == .3, (g0, n, rec, g1))
    A, l, b2, sim2, pl, R, ro, N, T2 = _auth('on', 'shadow'); l.st['verdicts'] = dict(v7q=dict(CAND)); A.A['champion'] = dict(f='v7q', t=2.6, step=3, since=day(0), off=0, approved=True); C = A.A['champion']; f = lambda v, e=.8: (A.champion_target(v, lambda _: e, now=sim2.t) or {}).get('target')
    q = [f(.8)]; C['off'] = 14; q += [f(.8), f(.1)]; C['off'] = 0; q += [f(.1), f(.1)]
    check('F4. (P4) a champion that is a candidate again on the day in which V7 brought the core down starts from what the core holds: a quarter at most, not back to its old target', q[:3] == [.8, .8, .1] and q[3:] == [.35, .35], q)


def f_books():
    """P9 (P5 above), P11, P12, P14, P15, P16, P17: the journal's lines and a start on older books"""
    import auditlog as AL
    # P11: dollars taken out of the exchange: the harvest's claim is cut to what is there
    O = {}
    for case in ('older', 'lost'):
        LB, sim, x, b, pl = _jrig(); old = _jbooks(b); x.usd -= max(x.usd - 120., 0.); run(b, sim, 6, 60., pl); lived = _jsig(b); s = _jsig(_jback(b, sim, x, LB, old if case == 'older' else None)); O[case] = {k: (lived[k], s[k]) for k in ('mode', 'budget', 'cash')}
    check('F11. (P11) a withdrawal that cut the harvest\'s money is in the journal: a start on older or on no books does not give it back the dollars that are gone (with no books real money waits, paused: the owner session\'s decision on S2E-E2 and S2E-E7)', O['lost'].pop('mode') == ('real', 'paused') and all(a == g for v in O.values() for a, g in v.values()) and O['older']['cash'][0] < 121., O)
    # P12: a stop with open lots: the stop does the hand-over, once, when the exchange has no order of the lots any more
    S_ = {}
    for case in ('lived', 'older'):
        LB, sim, x, b, pl = SEfall(); old = _jbooks(b); n = len(b._hv()['real']['lots']); r = b.stop_sleeve('harvest'); run(b, sim, 6, 60., pl)
        if case == 'older': b = _jback(b, sim, x, LB, old); n1 = len(b._hv()['real']['lots']); run(b, sim, 6, 60., pl)
        else: n1 = n
        S_[case] = (bool(r.get('ok')), n1 == n, len((b._hv().get('real') or {}).get('lots') or []), b._hv()['mode'], [re.sub(r'[\d.,]+', '#', e['text']) for e in b.st['events'] if 'עברו לליבה' in e['text'] and '(0.00$)' not in e['text']][-1:])
    check('F12. (P12) a stop that a start carries out again hands over the lots itself, after the orders are gone, and says how much, as it did the first time; its own line is not replayed beside it', S_['lived'][0] and S_['lived'] == S_['older'] and S_['older'][2] == 0 and len(S_['older'][4]) == 1, S_)
    # P14, P15: the consent is the line's
    Q = {}
    for nm in ('shadow', 'paused', 'off'):
        for case in ('older', 'lost'):
            LB, sim, x, b, pl = _jrig(); b._hv()['confirmed'] = False; b.save(); old = json.loads(_jbooks(b)); old['harvest']['confirmed'] = True; r = b.module_shadow('harvest', 'x') if nm == 'shadow' else b.set_harvest(nm); b2 = _jback(b, sim, x, LB, json.dumps(old) if case == 'older' else None); Q[nm, case] = (r.get('ok'), bool(b2._hv().get('confirmed')), b2._hv()['mode'] != 'real')
    check('F14. (P14, P15) a start gives the harvest no consent that the line does not have: after a move to shadow, a pause and a switch-off, on older books (also when they say it was given) and on no books', all(v == (True, False, True) for v in Q.values()), Q)
    # P16: an approved release that ended
    LB, sim, x, b, pl = SEfall(); b.module_shadow('harvest', 'x'); run(b, sim, 2, 60., pl); r = b.hv_move_release(195.); run(b, sim, 2, 60., pl); b.save(); old = _jbooks(b); has = bool(json.loads(old)['harvest'].get('rel')); q = b.hv_owner_real(mode='real', budget=100., confirm=LB.HV_CONFIRM)
    lived = _jsig(b); b2 = _jback(b, sim, x, LB, old); s0 = _jsig(b2); run(b2, sim, 12, 60., pl); s1 = b2._hv(); v = float(s1['real']['budget_in'])
    check('F16. (P16) a release of the harvest\'s money that was approved, and that ended when he put the harvest back in real money: a start on books in which it still runs does not go on with it', r.get('ok') and has and q.get('ok') and not lived['rel'] and s0 == lived and not s1.get('rel') and v == lived['budget'], (r, has, q.get('error'), lived, s0, s1.get('rel'), v))
    # P17: books that say the loss cap was reached, and a line of an earlier build that does not say anything about it
    LB, sim, x, b, pl, old = fall(5.); f0 = b._mod_facts; b._mod_facts = lambda s: {k: v for k, v in f0(s).items() if k not in ('stop', 'open', 'sell')}; mid = _jbooks(b); b.set_harvest('paused'); b2 = _jback(b, sim, x, LB, mid)
    check('F17. (P17) a start does not forget the harvest\'s loss cap that the loaded books have, also when the journal\'s line (an earlier build\'s) does not mention it', b2._hv()['mode'] == 'paused' and bool(b2._hv().get('stop_buys')), (b2._hv()['mode'], b2._hv().get('stop_buys')))


# ================================================================ Z. the frozen core, and the switches off
def z_core():
    """V7ns's own target through the engine's plan is the frozen code's, with no authority; and nothing of this batch in the frozen folder"""
    E, b, sim, x, bar, end, dec, now, T, d = _prig()
    try:
        o = [(v, bar(v, 200 + i), b.st['core']['target']) for i, v in enumerate((0., .125, .37, .5, .6251, 1., .25))]; check('Z1. with no authority over it the core\'s target is V7\'s own number, bit for bit, in the plan and in the executor', all(v == p == t for v, p, t in o), o)
        for w in (True, False):
            E.conf.setdefault('engine_safety', {})['route_last_word'] = w; u = [bar(v, 220 + i) for i, v in enumerate((.3, .9))]; check(f'Z2. the same with engine_safety.route_last_word {"on" if w else "off"}', u == [.3, .9], u)
    finally: E.conf['engine_safety'].pop('route_last_word', None); end()


def w_look():
    """the last independent look (RULES-1 to RULES-3): a restored backup, a second request with more resting buys, a stop from the phone that could not be saved"""
    E, b, sim, x, reset, bye_ = world_w(); C = E.CNSN.CLICK; import tools as TL; RP = os.path.join(E.HOME, 'state', 'restored.json'); ES_ = E.conf.setdefault('engine_safety', {}); iso = lambda t: time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(t))
    try:
        def restored(ask_age, off=False, sw=None, **rec):
            reset(wait=False); E.WTG.clear(); G = E._gov_load(); G['done'] = []; E._gov_save(G); r = E.gov_request('risk:main', 'סיכון', dict(acct='main', values=dict(risk_dial=.95))); assert r.get('pending'), r; b.cfg['risk_dial'] = .5
            with E.GOV_LK: G = E._gov_load(); G['pending']['risk:main'].update(asked=round(time.time()) - ask_age, was=None); E._gov_save(G)
            json.dump(dict(dict(applied=iso(time.time() - 60), backup_created=iso(time.time() - 7200)), **rec), open(RP, 'w'))
            if sw is not None: ES_['route_last_word'] = sw
            E.gov_tick(); ES_.pop('route_last_word', None); os.remove(RP); d = [z for z in E._gov_load().get('done') or [] if z['kind'] == 'risk:main'][-1:]
            return pend(E) == [], bool(d and d[0]['result'] == 'בוטל' and 'שוחזר גיבוי' in str(d[0].get('why')) and 'בקש שוב' in str(d[0].get('why')))
        R = dict(before=restored(3600), after=restored(10), weekly=restored(3600, offsite=True), off=restored(3600, sw=False))
        check('W18. a restored backup brings a request that waited back: it ends in the next minute and he is told to ask again; one he asked for after the restore, and one beside a weekly copy (it brings no account), go on; engine_safety.route_last_word off: as before', R == dict(before=(True, True), after=(False, False), weekly=(False, False), off=(False, False)), R)
        # the whole way: made with a request that waits, cancelled, restored
        reset(wait=False); E.gov_request('risk:main', 'סיכון', dict(acct='main', values=dict(risk_dial=.95))); json.dump(dict(engine_safety={}), open(f'{E.HOME}/config.json', 'w')); z, _ = TL.make_backup(E.HOME, 'x'); post(E, '/api/governance/cancel', dict(kind='risk:main')); a = pend(E); time.sleep(1.1)
        h = __import__('tempfile').mkdtemp(); os.makedirs(h + '/state'); TL.stage_restore(h, z); r = TL.apply_pending_restore(h, 'x', log=lambda *k: None); g = json.load(open(h + '/state/governance.json', encoding='utf-8')); rec = json.load(open(h + '/state/restored.json', encoding='utf-8')); shutil.rmtree(h, ignore_errors=True)
        json.dump(rec, open(RP, 'w'))
        with E.GOV_LK: E._gov_save(g)
        E.gov_tick(); os.remove(RP); check('W19. the same through a real backup and a real restore: the request he had cancelled stands in the restored file, and does not come into force', a == [] and r['ok'] and list(g['pending']) == ['risk:main'] and 'offsite' not in rec and pend(E) == [], (a, r.get('error'), list(g['pending']), rec, pend(E)))
        def again(d0, **kw):
            reset(wait=False); b.set_harvest(mode='shadow'); b.st['harvest'].pop('depth', None); b.st['harvest']['max_loss_pct'] = None if 'max_loss_pct' in kw else b.st['harvest'].get('max_loss_pct'); r0 = post(E, '/api/live/harvest', dict(mode='real', confirm=C, budget=180., **d0)); assert r0.get('pending'), r0
            with E.GOV_LK: G = E._gov_load(); G['pending']['harvest_real:main'].update(asked=round(time.time()) - 7200, at=round(time.time()) + 79200); G['pending']['harvest_real:main']['args'].update({k: None for k in kw if k not in d0}); E._gov_save(G)
            a0 = E._gov_load()['pending']['harvest_real:main']['at']; post(E, '/api/live/harvest', dict(mode='real', confirm=C, budget=170., **kw)); return round((E._gov_load()['pending']['harvest_real:main']['at'] - a0) / 3600)
        D = dict(deeper=again({}, depth=3), one=again({}, depth=1), cap=again({}, max_loss_pct=90.), cap_less=again({}, max_loss_pct=20.))
        check('W20. a second request with a smaller budget and a number that nobody had set before: more resting buys than one, or a loss cap over the usual 50%, start 24 hours of their own; the usual one, or a smaller one, keeps the clock', D == dict(deeper=2, one=0, cap=2, cap_less=0), D)
        def stop(**f):
            reset(); sv = b.save; ht = b.halt
            if f.get('save'): b.save = lambda *a, **k: 1 / 0
            if f.get('halt'): b.halt = lambda *a, **k: 1 / 0
            if f.get('mode'): b.st['mode'] = f['mode']
            try: r = phone(E, 'on')
            finally: b.save, b.halt = sv, ht; b.st['mode'] = 'live'
            return r, any(h_['kind'] == 'manual' for h_ in b.st['halts'])
        (r1, s1), (r2, s2), (r3, s3) = stop(save=1), stop(halt=1), stop(mode='off')
        check('W21. /kill when the file of the account cannot be written: the stop is in force, he is told so and that it was not saved, and the requests that wait end; a stop that failed says so and sends him to the page; "no account to stop" only when none is in real money',
              s1 and 'העצירה הופעלה: main' in r1['note'] and 'לא נשמרה בקובץ: main' in r1['note'] and len(r1['ended']) > 20 and not s2 and 'העצירה נכשלה: main' in r2['note'] and 'אין חשבון' not in r2['note'] and not r2['ended'] and not s3 and r3['note'] == 'אין חשבון בכסף אמיתי לעצור', (s1, r1['note'], len(r1['ended']), s2, r2['note'], s3, r3['note']))
    finally: ES_.pop('route_last_word', None); os.path.exists(RP) and os.remove(RP); bye_()


sect('the table of the last word', w_table)
sect('the last word: the doors', w_doors)
sect('the last word, the last look', w_look)
sect('the last word, second line', w_second)
sect('the last word, asked again', w_again)
sect('the last word, the cases', w_cases)
sect('the last word, switch off', w_off)
sect('stops: the cap of the harvest', l_cap)
sect('stops: the lost books', l_lost)
sect('stops: the line', l_line)
sect('stops: the others', l_sleeves)
sect('who leads next', n_lead)
sect('who leads next: the words', n_one)
sect('sell all', a_sell)
sect('sell all: the start waits', b_wait)
sect('sell all: the price', c_chase)
sect('a stop that is over', p_stop)
sect('the mode on older books', p_mode)
sect('lots the books miss', m_lots)
sect('the clock of the release', m_clock)
sect('the list of the writes', k_list)
sect('planted: the leads', f_lead)
sect('planted: the books', f_books)
sect('the frozen core', z_core)
SC.cleanup()
print('FAILED:', len(FAILED), flush=True)
sys.exit(1 if FAILED else 0)
