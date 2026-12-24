"""V0.11 stage 2, batch S2D (B5), the fix round: the fifteen points of the batch's verifier, each with the decision of the owner's session.
A1.. = point 1 (foreign activity goes on to the phone until the owner says "this was me"), B = 2 (the credentials' file is always read), C = 3 (what
leaves the computer: every file is an account's file unless a list names it), D = 4 (an integrity breach freezes what raises risk), E = 5 (backup and
restore of secrets/ops.json), F = 6 (late streams), G = 7 (the outbox and the budget's note), H = 8 (a line leaves the digest only when delivered),
I = 9 (the drill reads every state file), J = 10 (leftovers, three failures), K = 11 (the guardian's switches), L = 12 (the guardian's texts), M = 13 (the
look-back and the memory file), N = 14 (a cut line of the forward store), O = 15 (what is not covered, and the lines without the day's summary).
Synthetic data in throwaway folders, a simulated exchange, no internet, no keys, no real orders. Each section stands alone."""
import os, sys, json, time, gzip, io, re, shutil, subprocess, tempfile, traceback, types, zipfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none'); os.environ.setdefault('BOT_HALT_MODE', 'warn')
real_fsync = os.fsync; os.fsync = lambda fd: None                      # thousands of state writes; the durability itself is stage 0's test
import s2d_scen as S2
FAILED = []; TMP = []; T0 = 1_800_000_000.                             # 2027-01-15 08:00 UTC: every clock of this file starts at a fixed hour


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1800:])


def home(*sub):
    h = tempfile.mkdtemp(prefix='s2df_'); TMP.append(h)
    for d in ('state', 'secrets', 'data', 'backups') + sub: os.makedirs(f'{h}/{d}', exist_ok=True)
    return h


def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
def doc(f): return open(os.path.join(APP, '..', f), encoding='utf-8').read()
def put(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: f.write(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))


ENG = {}
def engine():
    """the real engine module, imported once from a throwaway copy of the package"""
    if not ENG:
        import eng993 as EE
        h = EE.make_home({}); TMP.append(h); ENG['E'] = EE.import_engine(h); ENG['h'] = h
    return ENG['E'], ENG['h']


class Sw:
    """enforce values for the length of a block"""
    def __init__(self, E, **k): self.E = E; self.k = k
    def __enter__(self): self.old = dict(self.E.conf.get('enforce') or {}); self.E.conf['enforce'] = dict(self.old, **self.k); return self
    def __exit__(self, *a): self.E.conf['enforce'] = self.old


def clean(E):
    """the records of the alerts and of the day's summary, empty"""
    E.OB.st['unsent'].clear()
    for k in ('pages', 'digest', 'frozen', 'incidents', 'told', 'weekly'): E.SLOX.st[k].clear()


class Api:
    """an exchange that only answers: several sub-accounts, their balances and their orders"""
    def __init__(s, bal=None, ords=None): s.bal = bal or {'m': {'BTC': dict(balance=.5), 'USD': dict(balance=900.)}}; s.ords = ords or []; s.since = []
    def all_balances(s): return json.loads(json.dumps(s.bal))
    def balances(s, a=None): return s.bal.get(a) or {}
    def orders(s, a=None, archived=False, **k):
        if archived: s.since.append(k.get('since_ms'))
        return [] if archived else list(s.ords)


# ================================================================ A. foreign activity (S3)
DAY = [T0 + 600 * i for i in range(145)]                              # a day of looks, one every ten minutes


def day_of(ans, only=False, restart=False):
    """a day on which another coin moves between every two looks: [(when, what the reader returned)]"""
    import security as SE
    h = home(); T = SE.Trip(h, 'engine'); bal = lambda v: {'m': {'BTC': dict(balance=.5), 'USD': dict(balance=900.), 'DOGE': dict(balance=v)}}; out = []
    if only: SE.attest(h, 'main', now=T0, btc_only=True)
    for i, t in enumerate(DAY):
        if i == 1 and ans: SE.answer(h, 'main', 'DOGE', ans, now=t)
        if restart and i % 20 == 5: T = SE.Trip(h, 'engine')
        out += [(t, r) for r in T.look('main', bal(100. + i), [], t)]
    return out


def a_trip():
    R = {k: day_of(k) for k in (None, 'not_me', 'me')}; told = {k: [t for t, r in v if r.get('tell')] for k, v in R.items()}
    gap = {k: min([b - a for a, b in zip(v, v[1:])] or [9e9]) for k, v in told.items()}
    check('A1. another coin moves every ten minutes for a day. With no answer, and after "not me", the phone is told all day, at most once an hour (24 messages); after "me" the phone is never told and every movement is a line of the summary',
          len(told[None]) == len(told['not_me']) == 24 and min(gap[None], gap['not_me']) >= 3600 and not told['me'] and all(r['level'] == 'digest' for _, r in R['me']) and len(R['me']) >= 144, {k: (len(v), gap[k]) for k, v in told.items()})
    late = [r for t, r in R[None] if r.get('tell')][3]; n = sum(int(x) for x in re.findall(r'\((\d+) תנועות', ' '.join(str(r.get('say')) for _, r in R[None])))
    check('A2. what moved inside the hour is not lost: the next message says how many movements it stands for', '(6 תנועות' in str(late.get('say')) and n >= 23 * 6, (late, n))
    b = day_of(None, only=True); c = day_of('me', only=True); d = day_of(None, restart=True)
    check('A3. on an account attested as bitcoin and dollars only the same movements are the ones that would stop it, all day; the owner\'s "me" sends that coin to the summary there too; a restart begins no new hour and loses none',
          {r['level'] for _, r in b if r['asset']} == {'halt'} and len([1 for _, r in b if r.get('tell')]) == 24 and not [1 for _, r in c if r.get('tell')] and len([1 for _, r in d if r.get('tell')]) == 24, (len(b), len(d)))
    import security as SE
    h = home(); T = SE.Trip(h, 'x'); m = lambda **k: {'m': {'BTC': dict(balance=.5), **{c: dict(balance=v) for c, v in k.items()}}}; T.look('main', m(DOGE=9.), [], T0)
    x = T.look('main', m(DOGE=10., XMR=1.), [('m', dict(orderId='7', pair='ETH-USD', side='sell'))], T0 + 600); y = T.look('main', m(XMR=1.), [], T0 + 5000)
    check('A4. the hour is counted for each asset and pair apart, and a coin that left the account altogether is a movement', sorted(r['asset'] for r in x if r['tell']) == ['DOGE', 'ETH-USD', 'XMR'] and [(r['asset'], r['tell']) for r in y] == [('DOGE', True)] and 'ירדה' in y[0]['what'], (x, y))


def a_engine():
    """the same in the engine, with the promises' switch on and off"""
    E, h = engine(); import security as SE
    put(f'{h}/secrets/cex_keys.json', dict(key='K' * 24, secret='S' * 40, account_id='m')); b = S2.fake_live(E, time.time()); A = Api(); f0, ac, tm = b.api_factory, b.account, E.time.time; b.api_factory = lambda k, s: A; b.account = lambda: 'm'; out = {}; c = [T0]
    try:
        E.time.time = lambda: c[0]
        for slo in ('on', 'off'):
            for ans in (None, 'not_me', 'me'):
                clean(E); E.SECT.st.clear(); E.SECT.save(); put(f'{h}/state/security.json', {}); n = 0; A.bal['thief'] = {'SHIB': dict(balance=1.)}; c[0] = T0
                with Sw(E, security='on', security_act='shadow', slo=slo):
                    E.security_accounts()
                    if ans: SE.answer(h, 'main', 'SHIB', ans, now=T0)
                    for i in range(1, 145):
                        c[0] = T0 + 600 * i; A.bal['thief']['SHIB'] = dict(balance=1. + i); k0 = sum(r['n'] for r in E.OB.st['unsent']); E.security_accounts(); n += sum(r['n'] for r in E.OB.st['unsent']) - k0
                out[slo, ans] = (n, sum(r['n'] for d in E.SLOX.st['digest'].values() for r in d if r['key'] == 's3:mainSHIB'))
    finally: E.time.time = tm; b.api_factory = f0; b.account = ac; b.st['mode'] = 'off'; clean(E); E.SECT.st.clear(); E.SECT.save(); os.remove(f'{h}/secrets/cex_keys.json'); put(f'{h}/state/security.json', {})
    check('A5. in the engine, over the same day: no answer or "not me" = 24 phone messages, "me" = none and 144 lines of the summary; the same with enforce.slo on and off',
          all(out[s, a][0] == 24 for s in ('on', 'off') for a in (None, 'not_me')) and all(out[s, 'me'] == (0, 144) for s in ('on', 'off')), out)


# ================================================================ B. the credentials' file
CHILD = '''
import sys, os, json, types, time
sys.path[:0] = [r"%(tests)s", r"%(app)s"]; os.fsync = lambda fd: None
import eng993 as EE, s2d_scen as S2, datetime as dt
E = EE.import_engine(r"%(home)s"); sent = []
E.urllib.request.urlopen = lambda r, timeout=None: sent.append(r.full_url if hasattr(r, "full_url") else r) or types.SimpleNamespace(read=lambda k=0: b'{"ok":true}')
class Th:
    def __init__(s, target=None, args=(), **k): s.f = target; s.a = args
    def start(s): s.f(*s.a)
T = E.threading.Thread; E.HBP["t"] = 0; E.S["decision_time"] = dt.datetime.now(dt.timezone.utc).replace(tzinfo=None).isoformat()
E.threading.Thread = Th
try: E.ops_ping()
finally: E.threading.Thread = T
ok = E.tg_now("x")[0]; print("OUT" + json.dumps(dict(sec=E.EN("security"), tg=E.tg_configured(), ok=ok, sent=sent, setup=None)))
'''


def b_creds():
    import security as SE, eng993 as EE
    TOK = '123456789:' + 'AbC_-9' * 5 + 'xyzab'; HB = 'https://hc-ping' + '.com/11111111-2222'
    E, h0 = engine(); c0 = json.load(open(f'{h0}/config.json', encoding='utf-8')); keep = dict(E.conf.get('ops') or {})
    try:
        c = json.loads(json.dumps(c0)); c.update(telegram_token=TOK, telegram_chat_id='7700'); c.setdefault('ops', {})['heartbeat_url'] = HB; put(f'{h0}/config.json', c)
        with Sw(E, security='on'): mv = E.security_act(dict(op='move'))
        moved = json.load(open(f'{h0}/config.json', encoding='utf-8')); ops = SE.ops_load(h0)
        with Sw(E, security='off'): E.tg_now = (lambda f: (lambda t: (True, None)))(E.tg_now); s = E.tg_setup(TOK[:-1] + 'c', '7800'); after = json.load(open(f'{h0}/config.json', encoding='utf-8')); ops2 = SE.ops_load(h0)
    finally: put(f'{h0}/config.json', c0); os.path.exists(f'{h0}/secrets/ops.json') and os.remove(f'{h0}/secrets/ops.json'); E.conf.update(telegram_token='', telegram_chat_id=''); E.conf['ops'] = keep; clean(E)
    check('B1. the button moves the three credentials out of config.json', mv['ok'] and moved['telegram_token'] == '' and moved['ops']['heartbeat_url'] == '' and ops == dict(telegram_token=TOK, telegram_chat_id='7700', heartbeat_url=HB), (mv, ops))
    check('B2. a new Telegram setup after that, with enforce.security off, goes to the same file: the old details there do not win over the new ones at the next start', s.get('ok') and after['telegram_token'] == '' and ops2['telegram_chat_id'] == '7800' and ops2['heartbeat_url'] == HB, (s, after.get('telegram_token'), ops2))
    h = EE.make_home({}); TMP.append(h); c = json.load(open(f'{h}/config.json', encoding='utf-8')); c.update(telegram_token='', telegram_chat_id=''); c.setdefault('ops', {})['heartbeat_url'] = ''; c['enforce'] = dict(c.get('enforce') or {}, security='off')
    put(f'{h}/config.json', c); SE.ops_save(h, ops)
    q = subprocess.run([sys.executable, '-X', 'utf8', '-c', CHILD % dict(tests=here, app=APP, home=h)], capture_output=True, text=True, encoding='utf-8', timeout=600); o = next((json.loads(x[3:]) for x in q.stdout.splitlines() if x.startswith('OUT')), None)
    check('B3. after the move, enforce.security off and a restart (an engine in a process of its own): Telegram is configured and sends, and the heartbeat leaves', o and o['sec'] == 'off' and o['tg'] and o['ok'] and any(HB in x for x in o['sent']) and any(TOK in x for x in o['sent']), (o, q.stderr[-600:]))


# ================================================================ C. what leaves the computer (X6)
SUB, OTHER = 'up' + '999888777', 'up' + '111222333'
BL = 'blcore' + '18000001230' + 'ab'                                    # an order of the bot itself
OID = 'A7F3' + '99120' + 'BX77'                                       # an order's id
AM = dict(equity=98765.43, btc=1.23456789, usd=2345.67, coin=12345.678, fee=3.21, old=43210.98, old_btc=.87654321, new=5151.51)      # amounts of an account: now (equity, btc) and of other days
KEEP = ['88123.5', '"ret_pct": 1.25', '"target": 0.35', '"ratio": 0.9977', '1800000123.0', '2027-01-15']                                      # prices, percents, ratios and times
SEED = [f'{v}' for v in AM.values()] + ['98,765.43', '43,210.98', SUB, OTHER, OID]


def row(i=0):
    """what an account's record may hold: amounts under names of today and under one nobody has used yet, ids as values and as keys, and the numbers that stay"""
    return {'t': 1800000123. + i, 'day': '2027-01-15', 'px': 88123.5, 'ret_pct': 1.25, 'target': .35, 'ratio': .9977, 'n': 7, 'equity': AM['equity'], 'btc': AM['btc'], 'hv_cash': AM['usd'], 'fees_usd': AM['fee'], 'fees_day': AM['fee'],
            'zz_new_thing': AM['new'], 'target_usd': AM['old'], 'oid': OID, 'account_id': SUB, 'seen': {f'{OTHER}|DOGE': AM['coin'], f'{SUB}|ETH': 12.}, 'bal': {'USD': str(AM['usd']), 'BTC': str(AM['btc'])}, 'hist': [[1800000123., AM['old'], AM['old_btc']]],
            'text': f"שווי החשבון 98,765.43$ (אתמול 43,210.98$), קנייה {AM['btc']} BTC ב-88,123.5$, equity={AM['old']}, פקודה {OID} בחשבון {SUB}"}


def seed(p):
    """an account's file of the kind its name says"""
    n = re.sub(r'\.(gz|1|2|bak)$', '', p); r = row()
    if n.endswith('.json'): b = json.dumps(dict(r, inner=[row(1), dict(books=row(2))]), ensure_ascii=False, indent=1)
    elif n.endswith('.jsonl'): b = ''.join(json.dumps(row(i), ensure_ascii=False) + '\n' for i in range(3)) + json.dumps(row(3), ensure_ascii=False)[:-80]            # the last line was cut
    elif n.endswith('.csv'): k = ['t', 'day', 'px', 'ret_pct', 'target', 'ratio', 'n', 'equity', 'btc', 'hv_cash', 'fees_usd', 'fees_day', 'zz_new_thing', 'target_usd', 'oid', 'text']; q = lambda v: '"' + str(v).replace('"', '""') + '"'; b = ','.join(k) + '\n' + ''.join(','.join(q(row(i)[x]) for x in k) + '\n' for i in range(3))
    else: b = ''.join(f"2027-01-15 08:00:0{i} live {row(i)['text']} px=88123.5 ret 1.25% {row(i)['seen']}\n" for i in range(3))
    b = b.encode(); return gzip.compress(b) if p.endswith('.gz') else b


def written():
    """every path under state/ and data/ that the package's code names (the engine, the executors, the guardian and everything else): the text of each
    module is read, so a file that a later version adds is in this test from its first day"""
    out = set()
    for f in sorted(os.listdir(APP)):
        if not f.endswith('.py'): continue
        t = src(f)
        for m in re.findall(r'''(?:state|data)/[A-Za-z0-9_{}./-]+?\.(?:jsonl|json|csv|txt|log)(?:\.gz)?(?![A-Za-z0-9])''', t): out.add(m)
        for m in re.findall(r"""os\.path\.join\((?:self\.)?home, ('state'(?:, '[\w.-]+')*, '[\w-]+\.(?:jsonl|json|csv|txt|log)')\)""", t): out.add('/'.join(re.findall(r"'([^']+)'", m)))
        for m in re.findall(r"""\{(?:self\.dir|b_\.dir|self\.d|LVB\.dir|d)\}/([a-z0-9_]+\.(?:jsonl|json|csv|txt|log))""", t): out.add('state/live/' + m); out.add('state/live_two/' + m)
    out = {re.sub(r'\{[^}]*\}|YYYY-MM-DD|DAY', '2027-01-15', p) for p in out}
    return sorted(p for p in out if '{' not in p and '//' not in p and '..' not in p and ' ' not in p and p.count('/') >= 1 and '/daily/' not in p and '/monthly/' not in p)


def account_home():
    """a bot folder where every account's file the code can write holds seeded values, and the market's and the paper accounts' files hold their own"""
    import privacy as PR
    h = home('data/collect'); W = written() + ['state/a_file_of_next_year.json', 'state/new_folder/x.jsonl', 'data/new_folder/y.csv', 'state/live/state.json', 'state/live/state.json.1', 'state/live_two/state.json', 'state/margin_a/state.json', 'state/security_trip_engine.json', 'state/guardian.jsonl', 'state/outbox_in.jsonl',
                                               'state/attrib_days.jsonl', 'state/alloc.json', 'state/decisions/2027-01.jsonl', 'state/snapshots/2027-01-15.jsonl', 'state/snapshots/2027-01-14.jsonl.gz', 'data/portfolio/decisions.jsonl', 'data/scen/decisions.jsonl']; acc = []; pub = []
    for p in sorted(set(W)):
        if p.endswith(('token.txt', 'port.txt', 'privacy_salt.txt')): continue
        q = f'{h}/{p}'
        if os.path.isdir(q) or any(os.path.isfile('/'.join(q.split('/')[:k])) for k in range(3, q.count('/') + 1)): continue
        os.makedirs(os.path.dirname(q), exist_ok=True); own = is_acc(p); (acc if own else pub).append(p)
        open(q, 'wb').write(seed(p) if own else (gzip.compress(b'a\n1\n') if p.endswith('.gz') else b'[1000.0, 97.25]'))
    open(f'{h}/state/ledger_v7.csv', 'w').write('t,side,btc,usd\n2027-01-15,BUY,0.5,44061.75\n2027-01-16,SELL,0.5,1000.0\n'); json.dump(dict(telegram_token='', live=dict(monthly_deposit_usd=4321.5, note='x'), helper=dict(month_cap_usd=4321.5), port=8765), open(f'{h}/config.json', 'w')); shutil.copyfile(os.path.join(APP, '..', 'config.example.json'), f'{h}/config.example.json'); return h, acc, pub


def is_acc(p):
    """the module's rule; on the code before this round (no such rule) the market's and the paper accounts' plain names"""
    import privacy as PR
    f = getattr(PR, 'is_account', None); return f(p) if f else p.split('/')[0] in ('state', 'data') and not re.match(r'state/(?:ledger|history|lab|swings|forecasts|analog)|data/(?:collect|hist|record|raw|pit|updates|official|live_1min)', p)


def scrub(h, **k):
    import privacy as PR
    P = PR.Privacy(h, **dict(dict(known=lambda: [SUB], amounts=lambda: [AM['equity'], AM['btc'], 1000.], price=lambda: 88000.), **k)); f = lambda t: P.out(t); f.file = P.file; return P, f


def leaks(body, seeds=None):
    """[(member, seed)] of a dict of members' bytes; a packed member is opened"""
    out = []
    for n, b in body.items():
        try: b = gzip.decompress(b) if n.endswith('.gz') else b
        except Exception: pass
        out += [(n, s) for s in (seeds or SEED) if s.encode() in b]
    return out


def c_export():
    import tools as TL, unified as UN, privacy as PR
    h, acc, pub = account_home(); P, f = scrub(h); view = {'live': row(), 'attrib': row(), 'state': dict(price=88123.5, live=row(), acc=dict(v7ns=dict(equity=1100.25))), 'something_new': [row()], 'account_v7ns': dict(equity=1100.25)}
    b, man = TL.export_for_claude(h, 'test', f, view); Z = zipfile.ZipFile(io.BytesIO(b)); body = {n: Z.read(n) for n in Z.namelist()}; got = [n[6:] for n in body if n.startswith('files/state') or n.startswith('files/data')]
    check(f'C1. seeded amounts, ids and ids that are keys in every one of the {len(acc)} account files the code can write (the executors\', the guardian\'s, the engine\'s, and names nobody has used yet): none is in the export, in a file, a view, a packed day of the time machine or the index',
          len(acc) > 120 and not leaks(body) and not [p for p in acc if p.endswith(('.json', '.csv', '.jsonl')) and not p.startswith('state/snapshots') and p not in got], (len(acc), leaks(body)[:6], [p for p in acc if p not in got][:5]))
    kept = {p: [k for k in KEEP if k not in body['files/' + p].decode()] for p in ('state/live/state.json', 'state/attrib_days.jsonl', 'state/alloc.json', 'state/a_file_of_next_year.json')}
    lg = body['files/state/engine.log'].decode() if 'files/state/engine.log' in body else P.file('state/engine.log', seed('state/engine.log').decode())
    check('C2. the export still says what the bot did: prices, percents, ratios to the equity, times and counts are all there, and the reason in words with its price', not [p for p, m in kept.items() if m] and 'px=88123.5' in lg and '1.25%' in lg and 'ב-88,123.5$' in lg and 'קנייה' in lg, (kept, lg[:400]))
    check('C3. a paper account keeps its numbers, also when one of them is as round as the owner\'s own (1,000$), in its file and in a view', b'44061.75' in body['files/state/ledger_v7.csv'] and b'1000.0' in body['files/state/ledger_v7.csv'] and b'1100.25' in body['views/state.json'] and b'1100.25' in body['views/account_v7ns.json'], body['files/state/ledger_v7.csv'])
    check('C4. the settings: an amount the owner set himself is masked, the package\'s own defaults stay', b'4321.5' not in body['files/config.json'] and b'8765' in body['files/config.json'], body['files/config.json'][:300])
    for n, v in (('latest', dict(views=view)),): put(f'{h}/state/unified/{n}.json', v)
    u = UN.zip_bytes(h, dict(ok=True, rest=row(), completeness=dict(counts=dict(routes=146, page_views=171), missing=[f'order:{BL}: {SUB}']), views=view), f); U = zipfile.ZipFile(io.BytesIO(u)); ub = {n: U.read(n) for n in U.namelist()}; tp = json.loads(ub['UNIFIED_SNAPSHOT.json']); check('C5. the picture of the system, the second way out: the same; the counts of its own check stay', not leaks(ub, SEED + [BL]) and b'88123.5' in ub['views/live.json'] and tp['completeness']['counts'] == dict(routes=146, page_views=171), (leaks(ub, SEED + [BL])[:6], tp.get('completeness')))
    m = man['removed']; check('C6. the file\'s own text promises what the code does: every file of an account, unless a list names it, and what is not recognized', 'כל קובץ של state' in m and 'לא מזוהה' in m, m)


def c_offsite():
    import tools as TL, drills as DR
    h, acc, pub = account_home(); put(f'{h}/secrets/cex_keys.json', dict(key='K' * 24)); open(f'{h}/state/model.pkl', 'wb').write(b'\x80' + str(AM['equity']).encode()); os.makedirs(f'{h}/learn', exist_ok=True); open(f'{h}/learn/oos.pkl', 'wb').write(b'\x80paper')
    z = TL.make_backup(h, 'test')[0]; open(f'{h}/backups/auto_2027-01-15.zip', 'wb').write(z); d = home(); P, _ = scrub(h, on=lambda: False)
    try: o = DR.offsite(h, d, now=T0, clean=P)
    except TypeError: o = DR.offsite(h, d, now=T0)                    # the code before this round has no filter to give it
    Z = zipfile.ZipFile(os.path.join(d, o['file'])); body = {n: Z.read(n) for n in Z.namelist()}; raw = zipfile.ZipFile(io.BytesIO(z))
    check('C7. the weekly copy to another disk goes through the same filter, also with enforce.privacy off: no seeded amount or id in any member, no key, no settings, no account\'s folder; an account\'s file that is not a text stays here',
          o['ok'] and not leaks(body) and not [n for n in body if 'secrets' in n or 'config.json' in n or re.search(r'state/(live[_/]|margin_|twins)', n) or n.endswith('model.pkl')] and leaks({n: raw.read(n) for n in raw.namelist()}) and 'learn/oos.pkl' in body, (o, leaks(body)[:6], [n for n in body if 'secrets' in n or 'config.json' in n or re.search(r'state/(live[_/]|margin_|twins)', n) or n.endswith('model.pkl')], 'learn/oos.pkl' in body))
    n = 'cleaned/state/attrib_days.jsonl'; check('C8. an account\'s file stands in it cleaned and apart, still readable; the market\'s and the paper accounts\' files stand in their place, as they were', n in body and '"ret_pct": 1.25' in body[n].decode() and 'state/attrib_days.jsonl' not in body and body['state/ledger_v7.csv'] == raw.read('state/ledger_v7.csv'), list(body)[:8])
    t = home(); put(f'{t}/state/live/state.json', dict(mode='live', core=dict(btc=.5))); put(f'{t}/state/keep.json', dict(a=1)); s = TL.stage_restore(t, open(os.path.join(d, o['file']), 'rb').read()); a = TL.apply_pending_restore(t, 'test', log=lambda *x: None)
    L = {os.path.relpath(os.path.join(r, x), t) for r, _, F in os.walk(t) for x in F}
    check('C9. a restore from that copy takes the market\'s, the models\' and the paper accounts\' files only: nothing cleaned enters the folder, and nothing of the account that stands there is deleted', s['ok'] and a and a['ok'] and 'state/ledger_v7.csv' in L and not [x for x in L if 'cleaned' in x] and 'state/keep.json' in L
          and json.load(open(f'{t}/state/live/state.json'))['core']['btc'] == .5 and not [x for x in L if x.startswith('state/') and x.endswith(('.json', '.jsonl', '.csv')) and b'***' in open(f'{t}/{x}', 'rb').read()], (s, a))


def c_rules():
    import privacy as PR
    P, _ = scrub(home()); J = lambda p, x: json.loads(P.file(p, json.dumps(x)))
    a = J('state/x.json', dict(price=88123.5, target_usd=11.5, price_usd=87000.25, usd_pct=4.5, fees_day=1.5, hold_h=36.5, equity_t=1800000001.5, loss_n=3, bid=.0123, mid=88001.5, qty=0, name='v7ns', what=77.7, DOGE=5, share_usd=6.5, stages=dict(V3=2.5, prep=11.7), budget=dict(t=1800000002, x=7, pct=4.5)))
    check('C10. a number stays or goes by the name of its field: a price, a percent, a time, a duration and a count stay; an amount goes also under a name that holds "target", "day" or "share", under the code of a coin, under a sleeve\'s name, inside a box of amounts, and under a name nobody knows',
          a == dict(price=88123.5, target_usd='***', price_usd=87000.25, usd_pct=4.5, fees_day='***', hold_h=36.5, equity_t=1800000001.5, loss_n=3, bid='***', mid=88001.5, qty=0, name='v7ns', what='***', DOGE='***', share_usd='***', stages=dict(V3=2.5, prep=11.7), budget=dict(t=1800000002, x='***', pct=4.5)), a)
    k = J('state/x.json', {f'{OTHER}|DOGE': 1.5, 'list': [f'{OTHER}|DOGE', OID, 'auto_20270115_0800.zip', '2027-01-15']}); r = P.ref(OTHER); check('C11. an id is the same short name as a key of a dictionary and as a value, in every file; dates and file names stay', list(k)[0] == f'{r}|DOGE' and k['list'][0] == f'{r}|DOGE' and k['list'][1] == P.ref(OID) and k['list'][2:] == ['auto_20270115_0800.zip', '2027-01-15'], k)
    Q, _ = scrub(home(), known=lambda: [SUB, OTHER]); j = {SUB: dict(ret_pct=1.5), OTHER: dict(ret_pct=2.5)}; a, b = json.loads(Q.file('state/x.json', json.dumps(j))), Q.walk(j); check('C11b. two ids that are masked to the same text do not swallow one another: both lines of the dictionary are there', [x['ret_pct'] for x in a.values()] == [x['ret_pct'] for x in b.values()] == [1.5, 2.5] and SUB not in str((a, b)) and OTHER not in str((a, b)), (a, b))
    x = P.file('state/engine.log', f"live equity 97,111.22 now 98765.43, sold 0.5 BTC @ 88,010$ limit 88,100.5, 2 BTC, filled so far .5 0.41234567 of 7,654.5, took 123.4 s, הון 95,000$, מחיר 95,000$, balance BTC 1.5 USD 90000.5")
    check('C12. in a sentence of an account: an amount near the price is still an amount (after a word that says so, or with its unit first), whole coins too; a price keeps its word', not [s for s in ('97,111.22', '98765.43', '0.41234567', '7,654.5', '0.5 BTC', '2 BTC', 'הון 95', '1.5 USD', '90000.5') if s in x] and all(s in x for s in ('@ 88,010$', 'limit 88,100.5', '123.4 s', 'מחיר 95,000$')), x)
    y = [P.file(p, t) for p, t in (('state/x.jsonl', '{"equity": 98111.25, "px": 88000.5}\n{"px": 88000.5, "equity": 98111.2'), ('state/x.json', '[1.5, 98111.25], "pct": 3.5, "a": "' + SUB + '"}'), ('state/x.csv', '1800000000,98111.25,buy\n1800000060,98222.25,sell\n'))]
    check('C13. a file that was cut (its last part, half a line) and a table without a header are read number by number: the amounts go, the price and the percent stay', not [s for t in y for s in ('98111', '98222', SUB) if s in t] and '88000.5' in y[0] and '3.5' in y[1] and 'sell' in y[2], y)
    B, _ = scrub(home(), amounts=lambda: [88000.12]); l = B.line('equity 88000.12 price 88000.5'); check('C14. in a log line, today\'s balance is masked also when it stands near the price', '88000.12' not in l and '88000.5' in l, l)
    q = [p for p in ('state/attrib_days.jsonl', 'state/x.json', 'data/x/y.csv', 'state/live/state.json.1', 'state/alloc_log.jsonl', 'state/verify.json', './state/../state/y.json') if not is_acc(p)]; w = [p for p in ('state/ledger_v7ns.csv', 'data/collect/dvol.csv', 'data/pit/2027-01-15.json', 'state/gbm28.json', 'app/x.json') if is_acc(p)]
    check('C15. every file under state/ and data/ is an account\'s unless the list names it', not q and not w, (q, w))
    bad = scrub(home())[0]; bad.acct_walk = lambda *a, **k: 1 / 0; bad.acct_text = lambda *a, **k: 1 / 0; z = [bad.file(p, 'x 1') for p in ('state/a.json', 'state/a.csv', 'state/a.log')]; check('C16. a file that cannot be cleaned does not leave', z[2] == PR.REFUSED and bad.pack('state/a.log', b'x 1') is None and P.pack('state/a.json', b'\xff\xfe') is None, z)


def c_list():
    """the allow-list against the code: what the modules that hold an account's numbers write is not on it"""
    import privacy as PR
    own = ['livebot', 'accounts', 'allocator', 'attrib', 'risk', 'guardian', 'security', 'outbox', 'slo', 'auditlog', 'decisions', 'tradeplan', 'portfolio', 'scenlive', 'twins', 'snapshots', 'loop', 'consent', 'marginbot', 'verify']; bad = []
    for f in own:
        if os.path.exists(os.path.join(APP, f + '.py')): bad += [(f, p) for p in re.findall(r'(?:state|data)/[A-Za-z0-9_./-]+?\.(?:jsonl|json|csv)', src(f + '.py')) if not is_acc(p)]
    allowed = {'state/venue_health.jsonl', 'state/heartbeat.csv', 'state/engine_starts.csv'}
    check('C17. no file on the list is written by a module that holds an account\'s numbers', not [x for x in bad if x[1] not in allowed and not x[1].startswith(('data/live_1min', 'data/hist'))], [x for x in bad if x[1] not in allowed])
    E, h = engine(); import attrib as AT
    b = S2.fake_live(E, time.time()); put(f'{h}/secrets/cex_keys.json', dict(key='K' * 24, secret='S' * 40, account_id=SUB)); b.last_bal = {'USD': dict(total=AM['usd'], free=AM['usd']), 'BTC': dict(total=AM['btc'])}; b.st['core'].update(btc=AM['btc']); b.st['start_equity'] = AM['old']; b.status = dict(b.status or {}, mode='live', equity=AM['equity'], bal=b.last_bal); p0 = E.S.get('price'); E.S['price'] = 88123.5
    try:
        for i in range(3): AT.snapshot(f'{h}/state/attrib_days.jsonl', f'2027-01-1{i}', AM['equity'] + i, AM['btc'], 88123.5, .35, AM['usd'], fees_usd=AM['fee'])
        E.log('equity', AM['equity'], 'btc', AM['btc'], 'account', SUB); T = E.SEC.Trip(h, 'engine'); T.look('main', {OTHER: {'DOGE': dict(balance=1.)}}, [], time.time() - 9999); T.look('main', {OTHER: {'DOGE': dict(balance=AM['coin'])}}, [], time.time()); b.save()
        with Sw(E, privacy='on'): Z = zipfile.ZipFile(io.BytesIO(E.TL.export_for_claude(h, E.PKG, E.scrubber(), E.export_extra())[0])); body = {n: Z.read(n) for n in Z.namelist()}; put(f'{h}/state/guardian.jsonl', json.dumps(row(), ensure_ascii=False) + '\n'); tool = json.dumps(E.aisuper_tool('service_health', {}), ensure_ascii=False); os.remove(f'{h}/state/guardian.jsonl')
        with Sw(E, privacy='off'): off = E.scrubber()
        nm = 'my' + 'subaccount'; put(f'{h}/secrets/cex_keys.json', dict(key='K' * 24, secret='S' * 40, account_id=nm)); put(f'{h}/state/notes_of_the_bot.json', dict(who=f'account {nm} said', bal=[AM['equity']], price=88123.5)); dst = home(); zp = f'{h}/backups/auto_2027-01-15.zip'; os.makedirs(f'{h}/backups', exist_ok=True)
        with open(zp, 'wb') as f: f.write(E.TL.make_backup(h, 'x')[0])
        with Sw(E, privacy='off'): of = E.offsite_job(dst)
        Zo = zipfile.ZipFile(os.path.join(dst, of['file'])); ob = {n: Zo.read(n) for n in Zo.namelist()}; os.remove(zp); os.remove(f'{h}/state/notes_of_the_bot.json'); os.path.exists(f'{h}/state/drills.json') and os.remove(f'{h}/state/drills.json')
    finally: b.st['mode'] = 'off'; b.last_bal = {}; b.status = {}; b.st['core']['btc'] = 0.; b.st['start_equity'] = None; E.S['price'] = p0; os.remove(f'{h}/secrets/cex_keys.json'); os.remove(f'{h}/state/attrib_days.jsonl'); E.SECT.st.clear(); clean(E)
    L = leaks(body); rw = json.loads(body['files/state/attrib_days.jsonl'].decode().splitlines()[0])
    check('C18. in the engine, from its own writers (the attribution\'s day, the foreign-activity list, the account\'s books, the log, every view): nothing of the account is in the export, and the day keeps its price', not L and rw.get('px', rw.get('price')) == 88123.5, (L[:6], rw))
    check('C18b. the engine gives the weekly copy its own scrubber, which knows the ids of the keys\' files and today\'s balances, also with enforce.privacy off', 'cleaned/state/notes_of_the_bot.json' in ob and not leaks(ob, SEED + [nm]) and b'88123.5' in ob['cleaned/state/notes_of_the_bot.json'], (of, leaks(ob, SEED + [nm])[:5]))
    check('C19. what the supervisor\'s tools read from the account\'s records is cleaned like an account\'s file; enforce.privacy off gives the stage-1 export (no filter by path)', '88123.5' in tool and not [s for s in SEED if s in tool] and not hasattr(off, 'file'), tool[:300])


# ================================================================ D. an integrity breach
def d_breach():
    import livebot as LV, slo as SL
    INT = getattr(LV, 'INTEGRITY', {}); C = {k for k, v in LV.CRIT_CODE.items() if v == 'integrity'}; W = {k for k, v in LV.CRIT_WARN.items() if v == 'integrity'}
    check('D1. which alarms are a breach of the books stands in one list, and both kinds of alert read it', INT and C == W == set(INT) and set(INT) >= {'balance', 'unknown', 'twin', 'usd_drift', 'history'}, (list(INT), C, W))
    E, h = engine(); clean(E); b = S2.fake_live(E, time.time()); n0 = b.notify; b.notify = E.live_notify; hv = b.st.get('halts'); b.st['halts'] = []; ev = len(b.st['events']); R = {}
    try:
        with Sw(E, slo='on', slo_freeze='shadow'):
            for k in ('balance', 'unknown', 'twin', 'usd_drift'): b._event('warn', f'{k} test', push=True, crit='integrity', code=k); R[k] = len(E.SLOX.st['frozen'])
            sh = E.gov_request('s2df_1', 'העלאת סיכון', {}, check=lambda: True); fz = list(E.SLOX.freeze())
            b._event('warn', 'balance test', push=True, crit='integrity', code='balance'); same = len(E.SLOX.st['frozen']); kinds = {r['kind'] for r in E.OB.st['unsent']}
        with Sw(E, slo='on', slo_freeze='on'):
            on = E.gov_request('s2df_2', 'העלאת סיכון', {}, check=lambda: True); keys = list(E.SLOX.st['frozen']); no = E.slo_act(dict(op='ack', key=keys[0], note='x')) if keys else {}
            S9 = SL.Slo(E.SLOX.path, clock=time.time, param=lambda k: SL.DEFAULTS[k]) if hasattr(E.SLOX, 'path') else None; again = len(S9.st['frozen']) if S9 else -1
            for k in keys: E.SLOX.act(k, 'בדקתי')
            free = E.SLOX.freeze(); on2 = E.gov_request('s2df_3', 'העלאת סיכון', {}, check=lambda: True)
        hm = b.halt_mode; md = {}
        for m in ('warn', 'entry', 'stop'):
            E.SLOX.st['frozen'].clear(); b.st['halts'] = []; b.st['warnings'] = {}; b.st['warn_snooze'] = {}; b.halt_mode = lambda m=m: m
            with Sw(E, slo='on'): b.halt('balance', 'הפרש של 0.1'); b.halt('expect', 'הפסד'); md[m] = sorted(E.SLOX.st['frozen'])
        b.halt_mode = hm; b.st['halts'] = []; b.st['warnings'] = {}; b._halt_now = None; E.SLOX.st['frozen'].clear()
        with Sw(E, slo='off', slo_freeze='off'): b._event('warn', 'balance test', push=True, crit='integrity', code='balance'); off = len(E.SLOX.st['frozen'])
        with Sw(E, slo='on'): b._event('warn', 'price test', push=True, code='slow'); other = len(E.SLOX.st['frozen'])
        with Sw(E, slo='on'): b.st['mode'] = 'shadow'; b._event('warn', 'balance test', push=True, crit='integrity', code='balance'); copy = len(E.SLOX.st['frozen'])
    finally: b.notify = n0; b.st['mode'] = 'off'; b.st['halts'] = hv; del b.st['events'][ev:]; clean(E); [E.LOOP.st.get('governance', {}).pop(k, None) for k in ()]
    check('D2. each of them, told by an account with real money, freezes what raises risk, and the same one again is counted, not doubled; the alert goes out as before', R == dict(balance=1, unknown=2, twin=3, usd_drift=4) and same == 4 and kinds == {'integrity'} and len(fz) == 4, (R, same, kinds, fz))
    check('D3. in shadow the request goes on (and the record says what would have been refused); in on it is refused until the owner\'s click, which lifts it like the other reasons; it is kept through a restart', sh.get('code') != 'slo_freeze' and on.get('code') == 'slo_freeze' and again == 4 and not free and on2.get('code') != 'slo_freeze', (sh, on, again, free, on2, no))
    check('D3b. the account\'s own stop for a balance that does not match freezes in every halt mode (a warning, a buy block, a full stop); a loss, which is not a breach of the books, does not', all(v == ['balance:main'] for v in md.values()) and len(md) == 3, md)
    check('D4. enforce.slo off, another alarm, or an account that only copies: no freeze', (off, other, copy) == (0, 0, 0), (off, other, copy))
    clean(E); H0 = E.SLOX.st
    er = E.S.get('error')
    with Sw(E, slo='on'): E.integrity_alarms((('V7', 3), ('V3', None), ('V4', 0))); f = E.SLOX.freeze(); v = E.slo_view()
    E.S['error'] = er
    clean(E); check('D5. the engine\'s own alarm about changed decisions of the past is one too, and the page gets the line with its key for the button', f and 'השתנו' in f[0] and [x['key'] for x in (v['budget'].get('frozen') or [])] == ['history:V7'], (f, list(v)))


# ================================================================ E. backup, restore and import of secrets/ops.json
def e_backup():
    import tools as TL, upgrade as UP
    OPS = dict(telegram_token='1:' + 'T' * 35, telegram_chat_id='77', heartbeat_url='https://hc-ping' + '.com/1'); h = home(); put(f'{h}/config.json', dict(telegram_token='', ops=dict(heartbeat_url=''))); put(f'{h}/secrets/cex_keys.json', dict(key='K' * 24)); put(f'{h}/secrets/ops.json', OPS); put(f'{h}/state/a.json', dict(a=1))
    b, man = TL.make_backup(h, 't', include_keys=True); n = zipfile.ZipFile(io.BytesIO(b)).namelist(); c, man2 = TL.make_backup(h, 't'); n2 = zipfile.ZipFile(io.BytesIO(c)).namelist()
    check('E1. a backup with keys holds secrets/ops.json; one without keys does not, and its description says that the alerts and the heartbeat have to be set again', 'secrets/ops.json' in n and not [x for x in n2 if x.startswith('secrets')] and 'טלגרם' in man2['note'] and 'הדופק' in man2['note'] and 'להגדיר שוב' in man2['note'] and 'להגדיר שוב' not in str(man.get('note')), (n, n2, man2.get('note')))
    t = home(); put(f'{t}/config.json', {}); s = TL.stage_restore(t, b); a = TL.apply_pending_restore(t, 't', log=lambda *x: None); got = json.load(open(f'{t}/secrets/ops.json', encoding='utf-8')) if os.path.exists(f'{t}/secrets/ops.json') else None
    check('E2. the restore takes it, readable by the owner only', s.get('ok') and a and a.get('ok') and got == OPS and (os.name == 'nt' or os.stat(f'{t}/secrets/ops.json').st_mode & 0o077 == 0), (s, a, got))
    n = home(); put(f'{h}/state/live/state.json', dict(mode='off')); put(f'{h}/state/run.json', dict(version='x')); r = UP.import_keys(n, h); check('E3. the import of the keys from an earlier folder takes it too', os.path.exists(f'{n}/secrets/ops.json') and json.load(open(f'{n}/secrets/ops.json', encoding='utf-8')) == OPS, r)


# ================================================================ F. late streams
def f_late():
    E, h = engine(); import forward as FW
    D = 86400.; now = time.time(); C0 = E.C[0]; clean(E); E.B5.update(ret=None); out = []
    def look(**silent):
        F = FW.Store(home(), clock=time.time)
        for k in FW.STREAMS: F.pit_append(k, [(1, 1)]); F.st[k].update(first=now - 400 * D, last=now - silent.get(k, 0) * D)
        E.C[0] = types.SimpleNamespace(fwd=F); E.B5['ret'] = None; E.forward_tick(); return [r['kind'] for r in E.OB.st['unsent']], len(E.SLOX.st['pages']), {r['key'] for d in E.SLOX.st['digest'].values() for r in d}
    try:
        with Sw(E, collect='on', slo='on'):
            a = look(okx_funding=60); b = look(okx_funding=75, okx_putcall=60, dvol_1m=100); tx = E.OB.st['unsent'][-1]['text'] if E.OB.st['unsent'] else ''; c = look(okx_funding=76, okx_putcall=61, dvol_1m=101)
            E.SLOX.st['weekly'].get('data', {}).update(t=now - 8 * D); d = look(okx_funding=80)
    finally: E.C[0] = C0; clean(E)
    check('F1. at half of the vendor\'s window a late stream is a line of the summary and nothing rings', a[0] == [] and a[1] == 0 and 'late:okx_funding' in a[2], a)
    check('F2. after three quarters of a window: one phone message for all the late streams together, and it counts in the year\'s budget; not again the next hour', b[0] == ['data'] and b[1] == 1 and all(x in tx for x in (FW.STREAMS['okx_funding'][0], FW.STREAMS['okx_putcall'][0], FW.STREAMS['dvol_1m'][0])) and c[0] == ['data'] and c[1] == 1, (b[:2], c[:2], tx))
    check('F3. a week later, still late: one more', len(d[0]) == 2 or sum(r for r in [d[1]]) == 2, d[:2])
    import policy as PL
    R = PL.registry(); check('F4. the two parts of the window are numbers of the registry, marked as not calibrated', all(R.get('param.collect.' + k, {}).get('uncal') for k in ('alarm_frac', 'alarm_last_frac')) and PL.param('collect.alarm_last_frac') == .75, None)


# ================================================================ G. the outbox and the budget's note
def g_outbox():
    import outbox as OX
    h = home(); sent = []; c = [T0]
    E, _ = engine(); clean(E)
    with Sw(E, slo='on'):
        for i in range(6): E.SLOX.page('halt', f'k{i}', 'x', send=False)
        for _ in range(3): E.alert('halt', 'עצירה: אותו טקסט בדיוק')
        q = [(r['n'], r['text']) for r in E.OB.st['unsent']]; v = json.dumps(E.OB.view(), ensure_ascii=False)
    E.OB.st['unsent'].clear()
    with Sw(E, slo='off'):
        for _ in range(3): E.alert('halt', 'עצירה: אותו טקסט בדיוק')
        o = [(r['n'], r['text']) for r in E.OB.st['unsent']]
    clean(E); check('G1. over the year\'s budget the same alarm three times is one event of the outbox with its count, as with enforce.slo off; the note about the budget is shown beside it', q == o == [(3, 'עצירה: אותו טקסט בדיוק')] and 'מעל התקציב' in v, (q, o))
    B = OX.Outbox(f'{h}/state/outbox.json', send=lambda t: (sent.append(t) or True, None), configured=lambda: True, clock=lambda: c[0]) if 'send' in OX.Outbox.__init__.__code__.co_varnames else None
    if B is None: check('G2. (the outbox takes its sender at its creation)', False, OX.Outbox.__init__.__code__.co_varnames); return
    B.put('halt', 'טקסט', note='\n(הערה 1)'); B.put('halt', 'טקסט', note='\n(הערה 2)'); c[0] += 5; B.pump(limit=5, gap=0); check('G2. the note is added when the message is sent, the newest one', len(sent) == 1 and 'הערה 2' in sent[0] and 'הערה 1' not in sent[0] and sent[0].count('טקסט') == 1, sent)


# ================================================================ H. the day's summary
def h_digest():
    import slo as SL
    c = [T0]; ans = [None]; out = []; s = SL.Slo(f'{home()}/state/slo_state.json', page=lambda k, t: None, tell=lambda t: out.append(t) or ans[0], clock=lambda: c[0], param=lambda k: SL.DEFAULTS[k])
    s.note('gate', 'g', 'שורה אחת'); c[0] += 86400; a = s.flush(); s.note('gate', 'h', 'שורה שתיים'); c[0] += 86400; b = s.flush()                       # nobody said that the first one arrived
    s.delivered() if hasattr(s, 'delivered') else None; c[0] += 86400; n = s.flush(); L = s.lines(14) if hasattr(s, 'lines') else []
    check('H1. a summary that did not arrive is not lost: its lines are in the next one; the ones that were delivered leave it', 'שורה אחת' in a and 'שורה אחת' in str(b) and 'שורה שתיים' in str(b) and n is None and len(out) == 2, (a, b, n))
    s.note('gate', 'z', 'שורה שלוש'); L2 = s.lines(14) if L else []; c[0] += 15 * 86400; L3 = s.lines(14) if L else [1]
    check('H2. the page keeps the lines of the last 14 days, each marked as delivered or not', [(x['text'], bool(x['sent'])) for x in L2] == [('שורה שלוש', False), ('שורה שתיים', True), ('שורה אחת', True)] and L3 == [], (L2, L3))
    E, h = engine(); clean(E); tg0, cf = E.tg_send, dict(E.conf); got = []; tok = '123456789:' + 'A' * 35
    try:
        with Sw(E, slo='on'):
            E.SLOX.note('gate', 'g', 'שורה של אתמול'); d = E.SLOX.st['digest']; d['2027-01-01'] = d.pop(list(d)[0]); y = E._digest_tell if hasattr(E, '_digest_tell') else None
            while not E.tgq.empty(): E.tgq.get_nowait()
            E.conf.update(telegram_token='', telegram_chat_id=''); E.B5['dig'] = None; E.SLOX.st['told'].clear(); g0 = E.time.gmtime
            E.SLOX.clock = lambda: 1799000000.; no = E.SLOX.flush(); left = E.SLOX.waiting() if hasattr(E.SLOX, 'waiting') else []
            E.conf.update(telegram_token=tok, telegram_chat_id='7'); E.SLOX.st['told'].clear(); yes = E.SLOX.flush(); m = E.tgq.get_nowait() if not E.tgq.empty() else None; mid = len(E.SLOX.waiting()) if left else None
            if m is not None and getattr(m, 'on_ok', None): m.on_ok()
            end = len(E.SLOX.waiting()) if left else None; RV = E.ready_view(); dg = (RV or {}).get('digest')
    finally: E.SLOX.clock = time.time; E.conf.update(telegram_token=cf.get('telegram_token'), telegram_chat_id=cf.get('telegram_chat_id')); clean(E)
    check('H3. in the engine: without Telegram the line waits; with it the line leaves only when the message was taken, not when it was put on the queue', no and len(left) == 1 and yes and m is not None and mid == 1 and end == 0, (no, left, yes, m, mid, end))
    r = src('ready.html'); check('H4. the readiness page shows them, with "delivered" or "not yet"', dg is not None and 'D.digest' in r and 'x.sent' in r and '14 הימים' in r and 'on_ok' in src('engine.py').split('def tg_loop')[1][:1500], (dg, list(RV or {})[:20]))


# ================================================================ I, J. the restore drill
def drill_home(**files):
    """a small install with two spot accounts and a margin one, each with its older copies, and its backup"""
    import livebot as LV, tools as TL
    h = home('state/live', 'state/live_two')
    for n in ('main', 'two'):
        b = LV.LiveBot(h, {}, api_factory=lambda *a: None, name=n); b.st['core'].update(btc=.25); b.st['start_equity'] = 1000.; b.save(); b.save()
        d = b.dir
        for g in ('.1', '.2'): shutil.copyfile(f'{d}/state.json', f'{d}/state.json{g}')
    for g in ('', '.1', '.2'): put(f'{h}/state/margin_a/state.json{g}', dict(stage='read', paper=dict(x=1), events=[]))
    put(f'{h}/config.json', {})
    for p, x in files.items():
        with open(f'{h}/{p}', 'wb') as f: f.write(x)
    open(f'{h}/backups/auto_2027-01-15.zip', 'wb').write(TL.make_backup(h, 't')[0]); return h


def i_drill():
    import drills as DR
    h = drill_home(); a = DR.restore_drill(h, 't', now=T0)
    check('I1. the drill reads every state file of every account, the margin one and the older copies too', a['ok'] is True and a.get('state_files') == 9 and a['accounts'] == 2, a)
    out = {}
    for p in ('state/live/state.json.1', 'state/live_two/state.json.2', 'state/margin_a/state.json', 'state/margin_a/state.json.1', 'state/live/state.json'):
        r = DR.restore_drill(drill_home(**{p: b'{"mode": "off", "core": {"btc"'}), 't', now=T0); out[p] = (r['ok'], r.get('why') or '')
    check('I2. a file that does not parse fails the drill, whichever it is, and the reason names it; for an older copy it says that a restore would fall back to it', all(o is False and p.split('/', 1)[1] in w for p, (o, w) in out.items()) and 'השחזור היה נופל' in out['state/live/state.json.1'][1], out)


def j_leftovers():
    import drills as DR
    h = drill_home(); root = home(); old = [f'{root}/btc_restore_drill_{x}' for x in 'ab']; new = f'{root}/btc_restore_drill_now'; other = f'{root}/something_else'
    for p in old + [new, other]: put(f'{p}/BTC_Bot_Live/state/x.json', dict(a=1))
    for p in old + [other]: os.utime(p, (time.time() - 9 * 3600,) * 2)
    r = DR.restore_drill(h, 't', now=T0, tmp_root=root); check('J1. a drill first deletes the folders that an earlier one left, by their name and their age; one that may be running now, and any other folder, stay', r['ok'] and not any(os.path.exists(p) for p in old) and os.path.exists(new) and os.path.exists(other), os.listdir(root))
    t0 = tempfile.tempdir; tempfile.tempdir = root; before = set(os.listdir(root)); run0 = subprocess.run
    def slow(*a, **k): (os.makedirs(os.path.join(a[0][-1], 'btc_restore_drill_child', 'x')) if os.path.isdir(a[0][-1]) else os.makedirs(f'{root}/btc_restore_drill_child/x')); raise subprocess.TimeoutExpired('x', 1)
    subprocess.run = slow
    try: q = DR.run(h, 't')
    finally: subprocess.run = run0; tempfile.tempdir = t0
    check('J2. a drill that was cut by the time limit is a failed one and leaves no folder', q['ok'] is False and set(os.listdir(root)) == before, set(os.listdir(root)) - before)
    g = home(); D = 86400.; bad = lambda t: DR.record(g, dict(kind='restore', t=t, day='x', ok=False, why='x')); bad(T0); a = DR.due(g, T0 + 1.1 * D); bad(T0 + D); b = DR.due(g, T0 + 2.1 * D); bad(T0 + 2 * D); c = (DR.due(g, T0 + 3.1 * D), DR.due(g, T0 + 8.9 * D), DR.due(g, T0 + 9.1 * D))
    DR.record(g, dict(kind='restore', t=T0 + 9 * D, day='x', ok=True)); d = (DR.due(g, T0 + 20 * D), DR.due(g, T0 + 39.1 * D)); check('J3. after one and two failures the next try is a day later; after three in a row a week later; one that passes starts again', a and b and c == (False, False, True) and d == (False, True), (a, b, c, d))
    E, h2 = engine(); clean(E); run, nw = E.DRL.run, E.DRL.newest; E.DRL.newest = lambda hm: 'auto_x.zip'; n = []; p = f'{h2}/state/drills.json'; had = open(p).read() if os.path.exists(p) else None; os.path.exists(p) and os.remove(p)
    try:
        E.DRL.run = lambda hm, v: E.DRL.record(hm, dict(kind='restore', t=round(time.time()), day='x', ok=False, why='אין', files=3))
        with Sw(E, slo='on'):
            for _ in range(6): E.drill_job(); n.append(sum(r['n'] for r in E.OB.st['unsent'] if r['kind'] == 'drill'))
        tx = E.OB.st['unsent'][-1]['text']
    finally: E.DRL.run, E.DRL.newest = run, nw; clean(E); os.path.exists(p) and os.remove(p); had and open(p, 'w').write(had)
    check('J4. the owner is told of the first failure and of the third in a row (which says that the next try is in a week), and of nothing after it', n == [1, 1, 2, 2, 2, 2] and 'שבוע' in tx, (n, tx))


# ================================================================ K, L. the guardian
def guard(**conf):
    import guardian as GU
    h = home('state/live'); put(f'{h}/state/live/state.json', dict(mode='live')); put(f'{h}/secrets/cex_keys.json', dict(key='K' * 24, secret='S' * 40, account_id=SUB)); put(f'{h}/config.json', conf); return h, GU.Guardian(h, api_factory=lambda k, s: Api(), clock=lambda: T0)


def k_switches():
    import policy as PL
    E, h0 = engine(); h, G = guard(enforce=dict(security='on', headroom='shadow', guard_persist='on')); st = f'{h}/state/enforce_set.json'; mode = lambda k: PL.mode(G._conf().get('enforce'), k); a = {k: mode(k) for k in ('security', 'headroom', 'guard_persist')}
    put(st, {k: dict(v='off', at='x') for k in a}); b = {k: mode(k) for k in a}; trip = G.tripwire(); per = G._persist(dict(name='main'), T0, 'x') if hasattr(G, '_persist') else None
    put(st, '{"security": {"v": "of'); c = {k: mode(k) for k in a}; G._conf(); L = [json.loads(x) for x in open(f'{h}/state/guardian.jsonl', encoding='utf-8')] if os.path.exists(f'{h}/state/guardian.jsonl') else []
    check('K1. the guardian reads the enforce switches as the engine does: the page\'s file, then config.json, then the default, for every key it uses (security, headroom, guard_persist); a switch turned off on the page is off for it at once', a == dict(security='on', headroom='shadow', guard_persist='on') and b == dict.fromkeys(a, 'off') and trip is None, (a, b, trip))
    check('K2. a page\'s file that cannot be read means the configured values, and one record', c == a and len([x for x in L if x.get('ev') == 'enforce_set_unreadable']) == 1, (c, L))
    put(st, dict(nothing=dict(v='off'), security='off')); d = G._conf().get('enforce'); check('K3. a key the registry does not know, or a value without its form, changes nothing', d.get('security') == 'on' and 'nothing' not in d, d)


def l_texts():
    import guardian as GU
    TOK = '123456789:' + 'AbC_-9' * 5 + 'xyzab'; h, G = guard(telegram_token='', telegram_chat_id='', ops=dict(heartbeat_url='')); put(f'{h}/secrets/ops.json', dict(telegram_token=TOK, telegram_chat_id='555' + '666777')); put(f'{h}/state/live/state.json', dict(mode='live', start_equity=AM['equity'], core=dict(btc=AM['btc']))); got = []
    G.notify = got.append; G._tg(f"⚠️ חשבון {SUB}: שווי {AM['equity']}$ {TOK} {h}/state במחיר 88000$"); G.notify = None; import urllib.request as U; u0 = U.urlopen; U.urlopen = lambda *a, **k: 1 / 0
    try: G._tg(f'⚠️ עצירה {SUB} {TOK}')
    finally: U.urlopen = u0
    box = open(f'{h}/state/outbox_in.jsonl', encoding='utf-8').read(); bad = [s for s in (SUB, TOK, str(AM['equity']), h) for t in got + [box] if s in t]
    check('L1. a text of the guardian, sent or kept for the engine\'s outbox, carries no token, account id, balance or folder', not bad and '⚠️' in got[0] and 'עצירה' in box, (bad, got, box))
    import builtins; i0 = builtins.__import__
    def no(name, *a, **k):
        if name == 'privacy': raise ImportError('x')
        return i0(name, *a, **k)
    keep = sys.modules.pop('privacy', None); builtins.__import__ = no; got.clear(); G.notify = got.append
    try: G._tg(f'⚠️ עצירה {SUB}')
    finally: builtins.__import__ = i0; keep and sys.modules.__setitem__('privacy', keep)
    check('L2. when the scrubber cannot be loaded a critical message still goes out: a fixed sentence without details', len(got) == 1 and SUB not in got[0] and len(got[0]) > 20 and got[0] == getattr(GU, 'FIXED_TEXT', None), got)
    put(f'{h}/config.json', dict(enforce=dict(privacy='off'))); got.clear(); G._tg(f'⚠️ {SUB}'); check('L3. enforce.privacy off: the text as it was', got == [f'⚠️ {SUB}'], got)


# ================================================================ M. how far back, and the memory
def m_memory():
    import security as SE
    h = home(); T = SE.Trip(h, 'engine'); A = Api({'m': {'BTC': dict(balance=.5), 'DOGE': dict(balance=5.)}}); H = 3600.; back = []
    def look(t): n = len(A.since); s, o = SE.read_all(A, 'm', t, T.since('main', t)) if hasattr(T, 'since') else SE.read_all(A, 'm', t); back.append(round((t * 1000 - A.since[n]) / 1000 / H, 2)); return T.look('main', s, o, t)
    look(T0); look(T0 + 600); look(T0 + 600 + 50 * H); look(T0 + 600 + 50 * H + 30 * 24 * H)
    check('M1. finished orders are read from the last look on (with ten minutes to spare), and at most seven days back: what was bought and sold while the bot was off for two days is seen', back[0] == 168. and .16 < back[1] < .5 and 50 < back[2] < 50.5 and back[3] == 168., back)
    f = f'{h}/state/security_trip_engine.json'; good = open(f + '.bak', encoding='utf-8').read() if os.path.exists(f + '.bak') else ''; put(f, '{"main": {"allow"'); U = SE.Trip(h, 'engine'); A.bal['m']['XMR'] = dict(balance=1.); t = T0 + 90 * 24 * H; r = U.look('main', A.all_balances(), [], t)
    check('M2. a memory file that cannot be read: the last good copy is used (what was in the account is not new, what came since is told), and the owner is told about the file', good and [x['asset'] for x in r if x['level'] != 'memory'] == ['XMR'] and [x['tell'] for x in r if x['level'] == 'memory'] == [True], r)
    r2 = U.look('main', A.all_balances(), [], t + 600); put(f, 'x'); put(f + '.bak', 'x'); V = SE.Trip(h, 'engine'); r3 = V.look('main', A.all_balances(), [], t + 1200); r4 = V.look('main', A.all_balances(), [], t + 1800)
    check('M3. when the copy cannot be read either, the new list is taken and told to the phone with what stands in it, once; the message about the file is not repeated', not r2 and [x['tell'] for x in r3] == [True] and 'DOGE' in r3[0]['what'] and 'XMR' in r3[0]['what'] and not r4, (r2, r3, r4))
    n = SE.Trip(home(), 'engine').look('main', A.all_balances(), [], T0); check('M4. a first look with no file at all is a line of the summary, with the list', [(x['tell'], x['level']) for x in n] == [(False, 'digest')] and 'XMR' in n[0]['what'], n)


# ================================================================ N. the forward store
def n_store():
    import forward as FW
    k = 'okx_funding'; h = home(); c = [T0]; S = FW.Store(h, clock=lambda: c[0]); S.pit_append(k, [(1, .1), (2, .2)])
    f = next(os.path.join(d, x) for d, _, F in os.walk(f'{h}/data') for x in F if x.startswith(k) and x.endswith('.jsonl')); b = open(f, 'rb').read(); open(f, 'wb').write(b[:-9])                              # the power went out inside the last row
    R = FW.Store(h, clock=lambda: c[0]); R.pit_append(k, [(1, .1), (2, .2), (3, .3)]); rows = []
    for x in open(f, encoding='utf-8'):
        try: rows.append(json.loads(x))
        except ValueError: rows.append(None)
    val = [x for x in rows if x]; s = json.dumps(val); check('N1. a row that was cut does not swallow the next one: the next append begins on a line of its own', len(val) == 3 and rows.count(None) == 1, rows)
    check('N2. the row that was cut is written again while the source still has it, and the one that was whole is not doubled', s.count('0.1') == 1 and s.count('0.2') == 1 and s.count('0.3') == 1, val)
    q = FW.Store(h, clock=lambda: c[0]); q.pit_append(k, [(1, .1), (2, .2), (3, .3)]); check('N3. a store whose file is whole changes nothing at a start', open(f, encoding='utf-8').read().count('\n') == len(rows), None)


# ================================================================ O. what is not covered
def o_scope():
    import security as SE
    i, k = doc('INSTALL.txt'), doc('KNOWN_LIMITS.txt')
    check('O1. INSTALL and KNOWN_LIMITS say that the heartbeat\'s condition, the key\'s statement and the foreign-activity check cover spot accounts only', "חשבון מרג'ין" in i and any("מרג'ין" in x and 'S1' in x and 'S3' in x and 'ספוט' in x for x in k.split('\n')), None)
    E, h = engine(); m0 = dict(E.MARG); clean(E)
    try:
        E.MARG['x'] = types.SimpleNamespace(st=dict(stage='live')); E.MARG['y'] = types.SimpleNamespace(st=dict(stage='paper'))
        with Sw(E, security='on'): v = [r for r in E.security_view()['rows'] if 'x' in r['name'] or r.get('covered') is False]
        E.MARG['x'].st['stage'] = 'paper'
        with Sw(E, security='on'): w = [r for r in E.security_view()['rows'] if r.get('covered') is False]
    finally: E.MARG.clear(); E.MARG.update(m0)
    check('O2. the security table shows a margin account in its live stage as "not covered", and only then', len(v) == 1 and v[0].get('covered') is False and 'לא מכוסה' in v[0]['detail'] and not w and 'לא מכוסה' in src('control.html'), (v, w))
    import scorecard as SC
    put(f'{h}/secrets/cex_keys.json', dict(key='K' * 24, secret='S' * 40, account_id='m')); os.utime(f'{h}/secrets/cex_keys.json', (time.time() - 3 * 86400,) * 2); b = S2.fake_live(E, time.time()); A = Api({'m': {'BTC': dict(balance=.5), 'DOGE': dict(balance=5.)}}); f0, ac = b.api_factory, b.account; b.api_factory = lambda k, s: A; b.account = lambda: 'm'; E.SECT.st.clear()
    try:
        with Sw(E, security='on', slo='off'): E.security_accounts(); L = [x[1] for x in E.SLOX.waiting(kind='security')] if hasattr(E.SLOX, 'waiting') else []
    finally: b.api_factory = f0; b.account = ac; b.st['mode'] = 'off'; os.remove(f'{h}/secrets/cex_keys.json'); E.SECT.st.clear(); clean(E)
    try: t = SC.report_text(dict(day='2027-01-15'), dict(security=L), None)
    except TypeError: t = SC.report_text({}, dict(security=L))
    e = src('engine.py').split('def report_loop')[1][:6000]
    check('O3. with enforce.slo off the lines of the key\'s statement and of the foreign-activity check go out in the daily report of stage 1', len(L) >= 2 and all(x[:30] in t for x in L) and "waiting(kind='security')" in e and "EN('slo')=='off'" in e, (L, t[:600]))


sect('A1_trip', a_trip)
sect('A5_engine', a_engine)
sect('B1_creds', b_creds)
sect('C1_export', c_export)
sect('C7_offsite', c_offsite)
sect('C10_rules', c_rules)
sect('C17_list', c_list)
sect('D1_breach', d_breach)
sect('E1_backup', e_backup)
sect('F1_late', f_late)
sect('G1_outbox', g_outbox)
sect('H1_digest', h_digest)
sect('I1_drill', i_drill)
sect('J1_leftovers', j_leftovers)
sect('K1_switches', k_switches)
sect('L1_texts', l_texts)
sect('M1_memory', m_memory)
sect('N1_store', n_store)
sect('O1_scope', o_scope)
for h in TMP: shutil.rmtree(h, ignore_errors=True)
print('FAILED ' + str(len(FAILED)) + ': ' + str(FAILED) if FAILED else 'FAILED: 0', flush=True)
sys.stdout.flush(); os._exit(1 if FAILED else 0)
