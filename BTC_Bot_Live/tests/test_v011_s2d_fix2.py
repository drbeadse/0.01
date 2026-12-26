"""V0.11 stage 2, batch S2D (B5), the second fix round: the six points of the re-check, each with the decision of the owner's session.
A = 1a (a view belongs to an account unless its handler reads none), B = 1b (marked money: every outgoing thing the real engine builds is searched for every
seeded amount), C = 1c (the last sweep, and that it tells what it caught), D = 2 (the paper accounts' names open nothing inside a real account's box),
E = 3 (events.csv and other tables), F = 4 (a number in a sentence of an account), G = 5 (dollars under names that read as a time or a ratio, and the
reviewed list of open names), H = 6 (the guardian keeps what it did not tell), I = what the AI brain's tools send, J = the documents.
Synthetic amounts in throwaway folders, a simulated exchange, nothing leaves this computer (s2d_marked.loopback), no keys, no real orders. Each section stands alone."""
import os, sys, ast, json, time, io, re, shutil, tempfile, traceback, zipfile
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none'); os.environ.setdefault('BOT_HALT_MODE', 'warn')
import s2d_marked as MK
real_fsync = os.fsync; os.fsync = lambda fd: None                      # thousands of state writes; the durability itself is stage 0's test
import privacy as PR
FAILED = []; TMP = []; T0 = 1_800_000_000.; PX = MK.PX; M = MK.M; OPEN = os.path.join(here, 'fixtures', 'privacy_open_names.json')


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1800:])


def home():
    h = tempfile.mkdtemp(prefix='s2d2_'); TMP.append(h); os.makedirs(f'{h}/state'); return h


def scrub(**k): return PR.Privacy(home(), price=lambda: PX, **k)
def J(P, rel, x): return json.loads(P.file(rel, json.dumps(x, ensure_ascii=False)))
def doc(f): return open(os.path.join(APP, '..', f), encoding='utf-8').read()


W = {}
def world():
    """the engine with three accounts in marked money, once for the file"""
    if not W:
        E, h, b, sim, x = MK.world(); TMP.append(h); W['srv'] = MK.serve(E); MK.play(E, h, b, sim, x); W.update(E=E, h=h, b=b, marks=dict(M, **MK.derived(E, h)))
    return W['E'], W['h'], W['b'], W['marks']


class Sw:
    """enforce values for the length of a block"""
    def __init__(self, E, **k): self.E = E; self.k = k
    def __enter__(self): self.old = dict(self.E.conf.get('enforce') or {}); self.E.conf['enforce'] = dict(self.old, **self.k); return self
    def __exit__(self, *a): self.E.conf['enforce'] = self.old


# ---------------------------------------------------------------- A: the views
def a_views():
    """every view on the short list: its own handler is run on the engine with the seeded accounts, with a trap on everything that is an account"""
    E, h, b, marks = world(); import urllib.request as U, builtins; seen = set()
    class Trap(dict):
        def _t(s): seen.add('accounts')
        def __getitem__(s, k): s._t(); return dict.__getitem__(s, k)
        def get(s, *a): s._t(); return dict.get(s, *a)
        def __iter__(s): s._t(); return dict.__iter__(s)
        def items(s): s._t(); return dict.items(s)
        def values(s): s._t(); return dict.values(s)
        def keys(s): s._t(); return dict.keys(s)
    class One:
        def __getattr__(s, k): seen.add('LVB.' + k); return getattr(b, k)
    get = lambda u: json.loads(U.urlopen(f'http://127.0.0.1:{E.PORT}{u}', timeout=120).read())
    import unified as UNI          # fix round FIND (S2D-D10): the names come from the engine's own routes and from the export's own list, so a view that a later version puts on VIEW_PUBLIC is run too
    src = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read(); x = src[src.index('def export_extra():'):]; x = x[:x.index('\ndef ', 9)]; X = set(re.findall(r"\('(\w+)',(?:lambda|\w+[,)])", x)); V = {UNI.view_name(u): u for u in UNI.routes_of(src)}
    names = sorted({re.sub(r'^api_', '', n) for n in set(V) | X if PR.VIEW_PUBLIC.match(n)}); words = {w for w in re.sub(r'account_\(\?:[^)]*\)', '', PR.VIEW_PUBLIC.pattern).replace('api_', '').split('history')[0].replace('(?:', '|').replace(')?', '|').strip('^|').split('|') if w}
    H = {n: (lambda n=n: get('/api/' + n)) for n in names if n not in ('research', 'tm_info')}; H['research'] = lambda: json.load(open(f'{h}/app/research.json', encoding='utf-8')); H['tm_info'] = lambda: dict(E.SNAP.info(), last=E.TMC.get('last'), error=E.TMC.get('err'))
    for k in E.ACC: H[f'account_{k}'] = lambda k=k: E.jclean(E.account(k))
    keep = (E.ACCTS, E.MARG, E.LVB, builtins.open); op = builtins.open; bad = {}; out = {}
    def opened(f, *a, **k):
        r = os.path.relpath(str(f), h).replace('\\', '/') if isinstance(f, (str, os.PathLike)) else ''
        if PR.ACCT_DIR.match(r): seen.add(r)
        return op(f, *a, **k)
    try:
        E.ACCTS, E.MARG, E.LVB, builtins.open = Trap(E.ACCTS), Trap(E.MARG), One(), opened
        for n, f in H.items():
            seen.clear(); out[n] = json.dumps(f(), ensure_ascii=False, default=str)
            if seen: bad[n] = sorted(seen)[:4]
        seen.clear(); E.modules_api(); c1 = bool(seen); seen.clear(); E.factory_view(); c2 = bool(seen)
    finally: E.ACCTS, E.MARG, E.LVB, builtins.open = keep
    hit = MK.hits(out, marks); check('A1. every view on the list of open views is made by a handler that reads no account, and holds none of the seeded amounts', not bad and not hit and len(out) >= 25, (bad, [x[:3] for x in hit][:5], len(out)))
    check('A1b. every name on that list is a view that the engine serves or exports, so nothing on it was left out of A1', len(V) > 80 and len(X) > 20 and words == set(names) - set(n for n in names if n.startswith('history_')), (sorted(words ^ set(names)), len(V), len(X)))
    check('A2. the same trap sees the accounts in the views that do read them (modules, factory)', c1 and c2, (c1, c2))
    T = ast.parse(open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()); N = {n.name: {x.id for x in ast.walk(n) if isinstance(x, ast.Name)} for n in T.body if isinstance(n, ast.FunctionDef)}
    def reach(f, was=None):
        was = set() if was is None else was
        if f in was or f not in N: return set()
        was.add(f); r = N[f] & {'ACCTS', 'LVB', 'MARG'}
        for g in N[f]: r |= reach(g, was)
        return r
    fn = 'account swings_view forecasts_view tf_view steps_view horizons_view tfsim_view ranges_view magnitude_view frozen_view'.split(); r = {f: reach(f) for f in fn if f in N}
    check('A3. and in the code: no function those handlers call names the accounts, on any path', len(r) == len(fn) and not any(r.values()) and reach('factory_view') and reach('agg_view'), r)
    acc = [n for n in 'modules factory rules switches api_modules api_factory aggregates system health scorecard api_research execlearn api_books api_v7ns something_new account_main account_second account_live v7ns history_x research_live'.split() if PR.VIEW_PUBLIC.match(n)]
    P = scrub(); v = {n: J(P, f'views/{n}.json', dict(note='נשאר 1618.03 בקופה', cash_left=1618.0339, x=dict(btc=.31234567), pct=4.5)) for n in ('api_modules', 'api_factory', 'api_rules', 'something_new')}
    check('A4. every other view, also one that a later version adds, is an account\'s: its amounts go, its percents stay', not acc and all('1618' not in json.dumps(x) and '3123' not in json.dumps(x) and x['pct'] == 4.5 for x in v.values()), (acc, v))


# ---------------------------------------------------------------- B: marked money
def b_marked():
    E, h, b, marks = world(); t = MK.outgoing(E, h); fail = [k for k in t if k.endswith('!failed')]
    with Sw(E, privacy='off'): raw = MK.outgoing(E, h)
    group = lambda H: {k: sum(1 for x in H if x[0].split('!')[0].split('_')[0] == k) for k in {x[0].split('!')[0].split('_')[0] for x in H}}
    R = MK.hits(raw, marks); g = group(R); check('B1. the search works: with the scrubber off the same files hold the marked amounts, in every kind of file that leaves', len(R) > 800 and set(g) >= {'export', 'snapshot', 'diagnostics', 'dossier', 'tool', 'aitool'} and len({x[1] for x in R}) > 50, (len(R), g))
    H = MK.hits(t, marks); d = json.loads(t['dossier']); one = [x for x in H if x[0] == 'dossier' and x[2] == str(d['capital'].get('equity'))]
    check('B2. everything the engine lets out (the export, the snapshot, the weekly copy, the diagnostics, the AI supervisor\'s tools and file, the AI brain\'s facts and tools) is built, and no marked amount stands in it in any printed form, but the account\'s value in the supervisor\'s file (capital.equity), once',
          not fail and len(t) > 300 and len(one) == 1 and len(H) == 1, (fail, len(t), [x[:3] for x in H][:12]))
    P = {(x[1], os.path.basename(x[0].split('!')[-1])) for x in R if x[1] in ('glide', 'glide2')}; J_ = lambda o, f: next((v for k, v in o.items() if k.startswith('export!') and k.endswith('/' + f)), ''); gv = json.loads(J_(t, 'governance.json') or '{}'); st = json.loads(J_(t, 'live/state.json') or '{}')
    check('B2b. the owner\'s deposit plan is among them in every place that holds it: its own file, the request that waits and the list of what was done (state/governance.json), and the books (st["glide"]); the export has the names and no amount', {('glide', 'glide.json'), ('glide', 'governance.json'), ('glide2', 'governance.json'), ('glide', 'state.json')} <= P
          and len(gv.get('done') or []) == 2 and all(isinstance(q['args']['monthly_deposit'], str) for q in gv['done'] + list(gv['pending'].values())) and isinstance((st.get('glide') or {}).get('monthly_deposit'), str), (sorted(P), str(gv)[:300], st.get('glide')))
    n = json.dumps(d, ensure_ascii=False).count(str(d['capital']['equity'])); check('B3. nothing tried to reach an address outside this computer', not MK.OUT and n == 1, (MK.OUT[:5], n))
    s = json.loads(t['export!README_FOR_CLAUDE.json'])['sweep']; z = json.loads(t['snapshot!SWEEP.json']); w = json.loads(t['weekly!backup_manifest.json'])['sweep']
    check('B4. the rules alone are enough: the last sweep looked for the accounts\' numbers in all three and found none', all(x['numbers'] > 60 and x['hits'] == 0 and not x['files'] for x in (s, z, w)), (s, z, w))
    a = json.loads(t['export!views/aggregates.json']); L = json.loads(t['export!views/live_state.json']); q = json.dumps(L)
    check('B5. what is left is still a picture of the account: exposure, percents, prices, times and states', a['accounts'][0]['exposure'] is not None and 0 <= a['accounts'][0]['harvest_share'] <= 1 and str(PX)[:5] in q and '"live"' in q and re.search(r'_pct": -?\d', q), a['accounts'][0])
    ev = t['export!files/state/events.csv']; check('B6. the file of the pushed messages left with its times and prices, without the amounts', '88,000.0$' in ev and '88,100.0$' in ev and ev.count(PR.MASK) >= 6 and re.search(r'^20\d\d-\d\d-\d\d \d\d:\d\d:\d\d\t1\t', ev, re.M), ev[:500])


# ---------------------------------------------------------------- C: the last sweep
def c_forms():
    v = 1618.03399; S = PR.Sweep(PX).add([v, .31234567, 84776.91, 1.8e9]); F = ['1618.0340', '1,618.03', '1618.034', '1618.03', '1.61803e3', '1618.0339', '0.312346', '0.31234567', '0.31234', '0.3123', '84776.91', '84,776.91', '84776.9']
    r = {f: PR.MASK in S.text('views/x.txt', f'א {f} ב') for f in F}
    check('C1. an amount is found in every printed form with five digits: 2 to 8 decimals, rounded or cut, with commas, as an exponent; a number near today\'s price only with seven digits', r == {f: f not in ('0.3123', '84776.9') for f in F}, r)
    x = S.text('views/x.json', json.dumps(dict(a=.31234567, b='x 1,618.03 y', c=[1618.034, 5], h='c0161803e', t=1800000000))); y = json.loads(x)
    check('C2. a JSON file stays a JSON file; digits inside a hash and a time stamp stay', y == dict(a=PR.MASK, b=f'x {PR.MASK} y', c=[PR.MASK, 5], h='c0161803e', t=1800000000), y)
    m = S.text('data/hist/export/btcusd_m1.csv', '1618.03,1618.0340,0.31234567\n'); rep = S.report(); check('C3. in a recording of the market only a number of seven digits is looked for, and the report says how many were found and where', m == f'1618.03,1618.0340,{PR.MASK}\n' or m == f'1618.03,{PR.MASK},{PR.MASK}\n', m)
    check('C3b. the report: numbers, hits, files', rep['numbers'] == 3 and rep['files']['views/x.json'] == 3 and rep['hits'] == sum(rep['files'].values()), rep)
    P = scrub(); S = P.sweep(); L = ''.join(f'{1800000000 + i},{i + 1000.123:.3f},{i}.5\n' for i in range(2500)); P.collect(S, 'state/live/equity.csv', 't,equity_usd,pnl_pct\n' + L)
    a, b = S.text('views/a.txt', '3499.123'), S.text('views/a.txt', '1000.123 1005.12'); check('C4. of a table that grows for years the last numbers are looked for in every form, the old ones only by seven digits', a == PR.MASK and b == f'{PR.MASK} 1005.12', (a, b))


def c_leaks():
    """a place the rules do not cover: an amount of the account inside a file that is on the list of the market's files"""
    E, h, b, marks = world(); f = f'{h}/state/lab.json'; old = open(f, encoding='utf-8').read() if os.path.exists(f) else None
    json.dump(dict(note='x', made=[M['tr1'], 7], s=f"נשאר {M['tr2']:.8f} שם"), open(f, 'w', encoding='utf-8'), ensure_ascii=False)
    try:
        t = MK.outgoing(E, h, only=('export', 'weekly')); s = json.loads(t['export!README_FOR_CLAUDE.json'])['sweep']; w = json.loads(t['weekly!backup_manifest.json'])['sweep']; x = json.loads(t['export!files/state/lab.json'])
        check('C5. a number of the account that a rule missed is masked by the sweep in the export and in the weekly copy, and both say how many and in which file', x == dict(note='x', made=[PR.MASK, 7], s=f'נשאר {PR.MASK} שם') and s['files'] == {'state/lab.json': 2} and s['hits'] == 2 and w['files'].get('state/lab.json') == 2
              and not MK.hits(t, marks), (x, s, w))
        with Sw(E, privacy='off'): r = MK.outgoing(E, h, only=('export',)); check('C6. enforce.privacy off: the export as it was, with no sweep in it', 'sweep' not in json.loads(r['export!README_FOR_CLAUDE.json']) and str(M['tr1']) in r['export!files/state/lab.json'], 0)
    finally:
        if old is None: os.remove(f)
        else: open(f, 'w', encoding='utf-8').write(old)
    v0 = E.modules_api; k = E.PRV.file; n0 = len(E.LOGQ) if hasattr(E, 'LOGQ') else 0
    try:
        E.PRV.file = lambda rel, t: t if 'diagnostics' in rel or 'tool_' in rel else k(rel, t)          # a rule that lets everything through
        a = MK.outgoing(E, h, only=('diagnostics', 'tool_cost_report_2')); H = MK.hits(a, {q: M[q] for q in ('core', 'hv1', 'start', 'hv_cash')}); lg = [str(x) for x in list(E.LOGQ) if 'privacy sweep' in str(x)]
        check('C7. a text that leaves by itself (the diagnostics, an answer of a tool) passes the same sweep with the numbers of the accounts\' books, and what only the sweep caught is a line in the log', not H and lg, ([x[:3] for x in H][:5], lg[-1:]))
    finally: E.PRV.file = k
    t = MK.outgoing(E, h, only=('snapshot',)); check('C8. the snapshot says what its sweep found', json.loads(t['snapshot!SWEEP.json'])['numbers'] > 60, 0)


# ---------------------------------------------------------------- D: the control accounts' names
def d_names():
    P = scrub(); names = 'v7 v7s v7v v7n v7q v7z v7ns s1 v6c v6 v5 v4 v3 d pf'.split(); box = lambda: {n: dict(equity=1618.25, btc=.0123, usd=27.5, ret_pct=1.5) for n in names + ['ctl', 'ctl2', 'v7x', 'harvest', 'R07x']}; bad = {}
    for rel in ('state/live/state.json', 'state/live_second/state.json', 'state/margin_mrg/state.json', 'views/live_state.json', 'views/live.json', 'views/spot_accounts.json', 'views/margin_accounts.json', 'views/api_control.json', 'state/attrib_days.jsonl', 'state/snapshots/2027-01-15.jsonl'):
        x = J(P, rel, dict(mode='live', ctl=dict(sl=box(), eq0=1618.25, hist=dict(v7ns=[['2027-01-14', 27.5, 1618.25]])), sleeves=box(), accounts=box(), main=box()))
        s = json.dumps(x); q = [w for w in ('1618.25', '0.0123', '27.5') if w in s]
        if q or s.count('1.5') < 40: bad[rel] = q or 'the percents are gone'
    check('D1. inside a real account\'s box no name opens an exception: ctl, the sleeves and the names of the paper accounts lose their amounts and keep their percents', not bad, bad)
    s = J(P, 'views/state.json', dict(price=PX, v7ns=dict(equity=1100.25, btc=.0111), ctl=dict(sl=dict(harvest=dict(dd=27.5, eq=1618.25)), eq0=1618.25), v7x=dict(equity=1618.25), live=dict(equity=1618.25, v7ns=dict(equity=1618.25)), acc=dict(v7=dict(equity=1200.5), ctl=dict(equity=1618.25))))
    check('D2. where the paper accounts stand (the page\'s state) they keep their numbers, by their exact names only', s['v7ns'] == dict(equity=1100.25, btc=.0111) and s['acc']['v7'] == dict(equity=1200.5) and '1618.25' not in json.dumps(s) and '27.5' not in json.dumps(s) and s['price'] == PX, s)
    r = J(P, 'views/scorecard.json', dict(paper=[dict(key='v7ns', equity=1100.25), dict(key='ctl', equity=1618.25)], accounts=[dict(key='main', equity=1618.25), dict(key='v7ns', equity=1618.25)])); check('D3. in a table: the paper table\'s rows by their exact names, the table of real accounts none', r['paper'][0]['equity'] == 1100.25 and '1618.25' not in json.dumps(r), r)
    check('D4. the rule for the names is a closed list', not [n for n in ('ctl', 'ctl_harvest', 'v7x', 'v77', 'v7ns2', 'v8', 'main', 'dd', 'spf') if PR.PAPER.match(n)] and all(PR.PAPER.match(n) for n in names), 0)


# ---------------------------------------------------------------- E: tables
def e_tables():
    P = scrub(); h = home(); import aware as AW, inspect
    a = f'2027-01-15 08:00:01\t1\tהועברו 0.02236068 BTC מ-0.06412096 ל-0.31234567, שווי 27,182.81$\n2027-01-15 08:01:01\t0\tליבה: קנייה 0.0124 BTC ב-88,000.0$ (1.25%)\n2027-01-15 08:02:01\t1\tיתרה 1,618.03 ועוד 12\n'
    x = P.file('state/events.csv', a); L = x.split('\n')
    check('E1. events.csv (tabs, no header) is read line by line as an account\'s text: the time, the yes/no column, the price and the percent stay, every amount goes', not [w for w in ('0.0', '0.3', '27,', '27', '1,618', '618', ' 12') if w in re.sub(r'(?m)^\S+ \S+|88,000\.0', '', x)] and all(l[:19] == s[:19] for l, s in zip(L, a.split('\n'))) and '\t1\t' in L[0] and '\t0\t' in L[1] and 'ב-88,000.0$ (1.25%)' in L[1] and len(L) == 4, x)
    check('E2. and that is the shape the writer writes', "f'{t}\\t{1 if major else 0}\\t{text}\\n'" in inspect.getsource(AW), 0)
    y = P.file('state/x.csv', 't\tequity\tpx\tret_pct\tnote\n1800000000\t1618.03\t88000.5\t1.25\tנשאר 27.5\n'); z = P.file('state/y.csv', 't;side;qty;price\n1800000000;buy;0.0124;88000.5\n')
    check('E3. another table: its separator comes from the file and its columns from known names', y.split('\n')[1] == f'1800000000\t{PR.MASK}\t88000.5\t1.25\tנשאר {PR.MASK}' and z.split('\n')[1] == f'1800000000;buy;{PR.MASK};88000.5', (y, z))
    w = P.file('state/z.csv', 'hello,world,foo\n1618.03,12,0.0124\n'); v = P.file('state/w.csv', 't,equity,px,side\n1800000000,27,182.81,88000.5,buy\n1800000060,98.5,88000.5,sell\n')
    check('E4. a first line that is not clearly a header, or a line with more cells than columns (a sum with commas and no quotes): read as a text, and no part of an amount is left', not [s for s in ('1618', '12', '0.0124') if s in w] and not [s for s in ('27', '182', '98.5') if s in v] and '1800000060' in v and 'sell' in v, (w, v))
    t = [P.acct_text(f'x {s} y') for s in ('1,234,567.89', '27,182.81', '1,234')]; check('E5. a number with thousands commas is one number everywhere', t == [f'x {PR.MASK} y'] * 3, t)


# ---------------------------------------------------------------- F: sentences
def f_text():
    P = scrub(amounts=lambda: [84776.91]); X = PR.MASK
    T = {'עבר מ-0.06412096 ל-0.31234567': f'עבר מ-{X} ל-{X}', 'עבר מ\u05be0.0641 ל\u05be0.3123': f'עבר מ\u05be{X} ל\u05be{X}', 'נשאר 1618.03 בקופה': f'נשאר {X} בקופה', 'נשאר 1618 בקופה': f'נשאר {X} בקופה', 'תקציב של 193,374.18': f'תקציב של {X}', 'ב-0.0124 BTC': f'ב-{X} BTC',
         'qty 0.0124': f'qty {X}', 'qty=0.0124': f'qty={X}', 'cash:27.5': f'cash:{X}', 'lots .5 and 1.61803e-3': f'lots .{X} and {X}', '$27.5': f'${X}', '27.5$': f'{X}$', 'BTC0.5': f'BTC{X}', 'הון 95,000$': f'הון {X}$', 'equity 84776.91': f'equity {X}', 'שווי מעל 90,000$': f'שווי מעל {X}$', 'mid 84776.91': f'mid {X}',
         'קנייה ב-88,000.0$': 'קנייה ב-88,000.0$', 'מחיר 87,500.5': 'מחיר 87,500.5', 'px=88001.5': 'px=88001.5', '@ 88,010$': '@ 88,010$', 'עלה 1.25%': 'עלה 1.25%', 'ב-12.5 נ"ב': 'ב-12.5 נ"ב', 'פי 2': 'פי 2', 'took 123.4 s': 'took 123.4 s', 'אחרי 4 שעות': 'אחרי 4 שעות', '3 פקודות': '3 פקודות',
         '2027-01-15 08:00:01 x': '2027-01-15 08:00:01 x', 'ב-15.01.2027': 'ב-15.01.2027', 'v7ns R51 V0.11': 'v7ns R51 V0.11', 'ret_pct=4.5': 'ret_pct=4.5', 'שלב 3/7': 'שלב 3/7', 'נוצל 27/130$': f'נוצל {X}/{X}$', '27 מתוך 130$': f'{X} מתוך {X}$', 'spent 27 of 130 USD': f'spent {X} of {X} USD', '0.0124 x 88,000.0$': f'{X} x {X}$', 'מינוף 2x': 'מינוף 2x', '3 מתוך 14': '3 מתוך 14', 't=1800000000': 't=1800000000'}
    g = {k: P.acct_text(k) for k in T}; check('F1. in a sentence of an account a number stays only when what stands next to it says a price, a percent, a ratio, a time, a date or a count; every other one goes, with or without a unit, also after a Hebrew letter and a hyphen or a maqaf', g == T, {k: v for k, v in g.items() if v != T[k]})
    e = J(P, 'state/x.json', dict(events=[dict(t='2027-01-15 08:00:00', text='עבר מ-0.0641 ל-0.3123')], text='נשאר 1618', raw='{"note": "\\u05de-0.0641 \\u05dc63"}')); s = json.dumps(e, ensure_ascii=False); check('F2. the same in the texts inside a file, also when a Hebrew letter is written as \\u05de', not [w for w in ('0641', '3123', '1618', '63') if w in s] and '2027-01-15 08:00:00' in s, e)
    b = P.file('state/engine.log', '2027-01-15 08:00:01 live ליבה: מ-0.0641 ל-0.3123\n2027-01-15 08:00:02 http 200 in 0.35 s\n'); check('F3. and in the log', b == f'2027-01-15 08:00:01 live ליבה: מ-{X} ל-{X}\n2027-01-15 08:00:02 http 200 in 0.35 s\n', b)


# ---------------------------------------------------------------- G: the names
MODULES = sorted(f[:-3] for f in os.listdir(APP) if f.endswith('.py'))          # fix round FIND (S2D-D10): every module of app/, not a list of some
PROBES = (1618.0339, .01234567, 57.25, 412, 8.5, 84776.91, 27182)          # amounts of an account, large and small


def written(f):
    """the names of the fields a module writes: the keys of its dictionaries, dict(...), update(...), setdefault('...') and x['...'] = """
    out = set()
    for n in ast.walk(ast.parse(open(os.path.join(APP, f + '.py'), encoding='utf-8').read())):
        if isinstance(n, ast.Dict): out |= {k.value for k in n.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}
        elif isinstance(n, ast.Call):
            c = n.func.id if isinstance(n.func, ast.Name) else n.func.attr if isinstance(n.func, ast.Attribute) else ''
            if c in ('dict', 'update'): out |= {k.arg for k in n.keywords if k.arg}
            if c == 'setdefault' and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str): out.add(n.args[0].value)
        elif isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Store) and isinstance(n.slice, ast.Constant) and isinstance(n.slice.value, str): out.add(n.slice.value)
    return {x for x in out if re.fullmatch(r'[\w.:-]{1,60}', x)}


def is_open(P, n): return any(P._keep(n, v) for v in PROBES)


def g_names():
    P = scrub(); x = dict(governance=dict(day_start=8775.83, dd=57.25, day='2027-01-15', max_dd_pct=12.5), loss_stop=dict(dd=618.0341, limit=9000.25, cum=-271.83, mode='on'), ctl=dict(sl=dict(harvest=dict(dd=57.25, spent=787.1), v7ns=dict(dd=8.5)), eq0=8775.83), day_start=57.25, live=dict(day_start=8.5, realized=173.2))
    y = J(P, 'state/live/state.json', x); s = json.dumps(y); check('G1. the day\'s first value (day_start) and a fall in dollars (dd), also inside ctl.sl and governance, and the loss stop\'s limit are amounts; a percent and a date stay', not re.search(r'\d{3}\.\d|57\.25|8\.5|787|173', s) and y['governance']['max_dd_pct'] == 12.5 and y['governance']['day'] == '2027-01-15', y)
    t = J(P, 'state/x.json', dict(since=57.25, day=1618.0339, at=27182.81, week=8775.8256, hold_h=36.5, t=1800000000.5, day_n=20270115, d_minutes=10080, timeout_s=30.5, month=202701)); check('G2. a name that reads as a time keeps only a value that can be a time', t['day'] == t['at'] == t['week'] == PR.MASK and t['hold_h'] == 36.5 and t['t'] == 1800000000.5 and t['day_n'] == 20270115 and t['d_minutes'] == 10080 and t['timeout_s'] == 30.5 and t['month'] == 202701, t)
    import random; r = random.Random(7); L = ['%012x' % r.getrandbits(48) for _ in range(3000)]; L = [v for v in L if not v.isdigit()]; out = [z['id'] for z in J(P, 'state/governance.json', dict(done=[dict(kind='hv_release:main', id=v, asked=1800000000) for v in L]))['done']]
    check('G3b. the random id of a waiting request always leaves as a short name, also with few digits or with a piece that looks like a date; no part of it stays open', all(re.fullmatch('#[0-9a-f]{6}', z) for z in out), [(v, z) for v, z in zip(L, out) if not re.fullmatch('#[0-9a-f]{6}', z)][:6])
    R = json.load(open(OPEN, encoding='utf-8')); ok = {n for k, v in R.items() if k != '_doc' for n in v}; A = {}          # from_the_plan: what the engine's plan writes into the books (its candles and shares)
    for f in MODULES:
        for n in written(f): A.setdefault(n, set()).add(f)
    new = {n: sorted(v)[:3] for n, v in sorted(A.items()) if n not in ok and is_open(P, n)}
    check('G3. every name an account\'s module writes is on the reviewed list of open names, or its numbers are masked', len(A) > 1500 and not new,
          'names whose numbers would leave this computer and that nobody reviewed: ' + str(new) + '. Read what each one holds. An amount of the account: add its word to MONEY, UNIT or AMOUNT_N in app/privacy.py. A price, percent, ratio, time or count: add the name to tests/fixtures/privacy_open_names.json')
    bad = sorted(n for n in ok if not is_open(P, n)); gone = sorted(n for n in ok if n not in A and n not in R['from_the_plan']); check('G4. the list holds no name that is masked anyway, and none that no module writes', not bad and not gone, (bad[:10], gone[:10]))
    trap = [n for n in 'day_start dd peak_dd usd_day lo_left open_usd equity eq0 cash dep spent realized hist_usd cum_pnl fees_day loss_usd budget_left hwm notional'.split() if is_open(P, n) or n in ok]; check('G5. the amounts of the books are not on it', not trap, trap)
    E, h, b, marks = world(); K = {}
    def walk(v, k):
        if isinstance(v, dict): [walk(q, str(n)) for n, q in v.items()]
        elif isinstance(v, (list, tuple)): [walk(q, k) for q in v]
        elif isinstance(v, (int, float)) and not isinstance(v, bool): K.setdefault(k, v)
    for q in list(E.ACCTS.values()) + list(E.MARG.values()): walk(json.loads(json.dumps(q.st, default=str)), ''); walk(json.loads(json.dumps(q.status, default=str)), '')
    m = sorted(n for n in K if is_open(P, n) and n not in ok and not re.fullmatch(r'[\d.:-]+|t\d?', n)); check('G6. and so is every name that the books of the running accounts hold', len(K) > 150 and not m, m[:40])


# ---------------------------------------------------------------- H: the guardian
def h_guard():
    import security as SE, guardian as GU
    def run(moves, engine, hours=3):
        """moves: {second: balance of DOGE}; engine: the seconds at which the engine looks. What each of the two told"""
        h = home(); os.makedirs(f'{h}/state/live'); os.makedirs(f'{h}/secrets'); json.dump({}, open(f'{h}/config.json', 'w')); json.dump(dict(mode='live'), open(f'{h}/state/live/state.json', 'w')); json.dump(dict(key='K' * 20, secret='S' * 20, account_id='main'), open(f'{h}/secrets/cex_keys.json', 'w'))
        now = [T0 - 1800.]; bal = dict(BTC=dict(balance=1.)); said = []; cop = lambda: json.loads(json.dumps(bal)); orders = []
        class A:
            def all_balances(s): return dict(main=cop())
            def balances(s, a=None): return cop()
            def orders(s, a=None, archived=False, **k): return list(orders) if archived else []
        G = GU.Guardian(h, api_factory=lambda k, s: A(), clock=lambda: now[0]); G._tg = lambda t, **k: said.append(('guardian', round(now[0] - T0), t)); EN = SE.Trip(h, 'engine')
        def look():
            for r in EN.look('main', dict(main=cop()), [('main', o) for o in orders], now[0]):
                if r.get('tell'): said.append(('engine', round(now[0] - T0), SE.trip_text('main', r)))
        look(); G.tripwire()
        for s in range(0, int(hours * 3600), 60):
            now[0] = T0 + s
            if s in moves:
                if isinstance(moves[s], dict): orders.append(moves[s])
                else: bal['DOGE'] = dict(balance=moves[s])
            if s in engine: look()
            if s % 600 == 300: G.tripwire()
        return said
    a = run({0: 5., 240: 90000.}, {0}); g = [x for x in a if x[0] == 'guardian']
    check('H1. the engine told of a first movement and died; a second one before the guardian\'s next look is kept, and told at the first look after the hour', len(a) == 2 and len(g) == 1 and 3600 <= g[0][1] <= 3600 + 900 and 'DOGE' in g[0][2], a)
    b = run({0: 5., 240: 90000., 1500: 7., 2400: 70000.}, {0}); g = [x for x in b if x[0] == 'guardian']; check('H2. what came after it is told with it, in one message that says how many', len(g) == 1 and '3 תנועות' in g[0][2] and 'ירדה' in g[0][2] and 'עלתה' in g[0][2], b)
    c = run({0: 5.}, set(range(0, 10800, 120))); d = run({0: 5., 240: 90000.}, set(range(0, 10800, 120)))
    check('H3. an engine that is alive and told the very same movements: the guardian does not tell them again', [x[0] for x in c] == ['engine'] and len([x for x in d if x[0] == 'engine']) == 2 and len([x for x in d if x[0] == 'guardian']) <= 1, (c, d))
    o = lambda i: dict(pair='DOGE-USD', orderId=i, side='BUY'); e = run({0: o('1'), 240: o('2')}, {0}); f = run({0: o('1')}, {0, 60}); check('H4. the same for orders in another pair: the second order, which the engine never saw, is told; the first alone is not', [x[0] for x in e] == ['engine', 'guardian'] and 'DOGE-USD' in e[1][2] and [x[0] for x in f] == ['engine'], (e, f))
    q = run({0: 5.}, set()); check('H5. an engine that never told: the guardian tells at its next look, as before', [x[0] for x in q] == ['guardian'] and q[0][1] == 300, q)


# ---------------------------------------------------------------- I: the AI brain's tools, the execution study's file
def i_tools():
    E, h, b, marks = world(); import inspect
    raw = json.dumps(E.ai_tool('factory', {}), ensure_ascii=False, default=str); out = json.dumps(E.ai_tool_out('factory', {}), ensure_ascii=False, default=str); m = {'x': M['exp_budget'], 'y': M['exp_start'], 'z': M['exp_lost']}
    check('I1. what a tool of the AI brain reads from an account is cleaned before a cloud model sees it (the page on this computer still shows it)', len(MK.hits({'r': raw}, m)) >= 3 and not MK.hits({'r': out}, m) and 'tool_fn=ai_tool_out' in inspect.getsource(E.ai_decide), (raw[:300], out[:300]))
    r = E.ai_tool('research', dict(query='R3')); check('I2. a tool that reads no account answers as it did', E.ai_tool_out('research', dict(query='R3')) == json.loads(json.dumps(r, ensure_ascii=False, default=str)) and len(json.dumps(r)) > 200, 0)
    with Sw(E, privacy='off'): check('I3. enforce.privacy off: as it was', E.ai_tool_out('factory', {}) == E.ai_tool('factory', {}), 0)
    T = ast.parse(open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()); N = {n.name: n for n in T.body if isinstance(n, ast.FunctionDef)}; ids = lambda n: {x.id for x in ast.walk(n) if isinstance(x, ast.Name)}
    def reach(ns, was):
        r = ns & {'ACCTS', 'LVB', 'MARG'}
        for g in ns:
            if g in N and g not in was: was.add(g); r |= reach(ids(N[g]), was)
        return r
    bad = {}; seen = set()
    for x in ast.walk(N['ai_tool']):          # the branch of each tool: if name=='x'
        if isinstance(x, ast.If) and isinstance(x.test, ast.Compare) and isinstance(x.test.left, ast.Name) and x.test.left.id == 'name' and isinstance(x.test.ops[0], ast.Eq):
            t = x.test.comparators[0].value; seen.add(t); q = set().union(*(ids(y) for y in x.body)); r = reach(q, {'ai_tool'})
            if r and t in PR.TOOL_PUBLIC and t != 'plan_outcomes': bad[t] = r
    for t, f in dict(horizons='horizons_view', tfsim='tfsim_view', liqmap='liq_view', family_split='family_split_view', pathwin='pathwin_view', playbook='playbook_view', ranges='ranges_view').items(): seen.add(t); bad.update({t: r for r in [reach({f}, set())] if r})
    check('I4. the tools that are not cleaned read no account in the code either (plan_outcomes reads only the fee)', not bad and PR.TOOL_PUBLIC <= seen, (bad, PR.TOOL_PUBLIC - seen))
    check('I5. the execution study\'s file and view hold the dollars of the account\'s own orders: an account\'s file', PR.is_account('state/execlearn.json') and not PR.VIEW_PUBLIC.match('execlearn') and not PR.VIEW_PUBLIC.match('api_research'), 0)
    d = E.aisuper_dossier(); c = d['capital']; check('I6. the AI supervisor\'s file holds one amount of the account, its value now (the prompt points at it); the deposits, the plan and every other amount go', c['equity'] == round(marks['st_equity'], 2) or abs(c['equity'] - marks['st_equity']) < 1., (c, marks['st_equity'])); check('I6b. the money that came in is not in it', c.get('deposits') in (PR.MASK, 0, None) and c.get('monthly_deposit') in (PR.MASK, 0, None), c)


# ---------------------------------------------------------------- J: the documents
def j_docs():
    P, K, I = doc('PRIVACY.txt'), doc('KNOWN_LIMITS.txt'), doc('INSTALL.txt'); C = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); t = json.dumps(C, ensure_ascii=False); import inspect, tools as TL
    check('J1. no document says any more that a whole number without a unit is not recognized; only an amount in words is not', not [n for n, x in (('PRIVACY', P), ('KNOWN_LIMITS', K), ('tools', inspect.getsource(TL)), ('config', t)) if 'מספר שלם בלי יחידה' in x] and 'סכום שכתוב במילים' in P and 'סכום שכתוב במילים' in K, 0)
    check('J2. INSTALL says in one sentence that only the full local backup restores the account and that the weekly copy is for reading', 'רק הגיבוי המלא המקומי' in I and 'לקריאה בלבד' in I, 0)
    check('J3. the last sweep is described where the owner reads (PRIVACY, KNOWN_LIMITS, the switch\'s text)', 'sweep' in P and 'sweep' in K and 'מעבר אחרון' in t, 0)


sect('A_views', a_views)
sect('B_marked', b_marked)
sect('C_forms', c_forms)
sect('C_leaks', c_leaks)
sect('D_names', d_names)
sect('E_tables', e_tables)
sect('F_text', f_text)
sect('G_names', g_names)
sect('H_guard', h_guard)
sect('I_tools', i_tools)
sect('J_docs', j_docs)

for d in TMP: shutil.rmtree(d, ignore_errors=True)
print('FAILED ' + str(len(FAILED)) + ': ' + str(FAILED) if FAILED else 'FAILED: 0', flush=True)
sys.stdout.flush(); os._exit(1 if FAILED else 0)
