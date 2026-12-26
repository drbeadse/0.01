"""V0.11 stage 2, batch S2D, second fix round: marked money (not a test itself; tests/test_v011_s2d_fix2.py runs it).

world()      the real engine in a throwaway folder, with three accounts in real money on a simulated exchange: the main spot account, a second one and a
             margin account. Every amount in them is a made-up number that stands nowhere else: the balances, the core, the harvest's lots and cash, a swing, a
             lab sleeve, the sleeve controllers (eq0, pos, hist), transfers and fills, a factory experiment, a loss stop, orders, pushes;
outgoing()   everything that leaves the computer, built by the engine itself and its own server, and unpacked: the export for Claude, the system snapshot, the
             weekly copy, the diagnostics file, what the AI supervisor's tools return, its file and what goes to the AI brain;
hits()       every place where a seeded amount, or one that the bot derived from it (its dollar value, a sum, an equity, a result), stands in
             any printed form: 0 to 8 decimals, rounded or cut, with commas, as an exponent, with a unit or a name glued to it.
Synthetic numbers only: no internet, no keys, no orders."""
import bisect, csv, gzip, io, json, os, re, shutil, sys, threading, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
PX = 88123.5
# made-up amounts (nobody's): eight digits or more, so that a printed form is not a market number by chance
M = dict(usd=27182.8137, core=.31234567, hv1=.12345678, hv2=.07654329, hv_cost1=10741.3183, hv_cost2=6693.4271, hv_cash=1618.0339, hv_budget=19337.4181, swing=.06412096, lab=.05773502, manual=.01936491, exp_budget=7389.0561,
         exp_start=71457.1289, exp_eq=98217.3461, exp_lost=413.6187, dep=4242.6407, wd=1732.0508, tr1=.02236068, tr2=.03316625, start=90453.2719, flows=2510.5899, cut=.00893147, ls_pnl=-271.8317, ls_dd=618.0341, day_pnl=-141.4217, hist1=223.6068, hist2=-331.6625,
         usd2=13591.4159, core2=.20710678, start2=55128.9117, m_dep=8414.7098, m_start=8660.2541, m_day=8775.8256, m_pos=.04531927, m_real=173.2051, m_paper=966.0917, glide=1234.5678, glide2=3419.2837, fill=.12399331, push=.23606797)
M.update(btc=round(sum(M[k] for k in ('core', 'hv1', 'hv2', 'swing', 'lab', 'manual')), 8), btc2=M['core2'])


def digits(s): return len(re.sub(r'\D', '', s).lstrip('0'))


def forms(v, least=5):
    """the printed forms of an amount, as numbers without their sign: rounded and cut at 0 to 8 decimals, with at least `least` significant digits, and its own full spelling"""
    import decimal
    a = abs(decimal.Decimal(repr(float(v)))); s = format(a, 'f'); s = s.rstrip('0').rstrip('.') if '.' in s else s; out = {s} if digits(s) >= least else set()
    for d in range(9):
        q = decimal.Decimal(1).scaleb(-d)
        for r in (decimal.ROUND_HALF_EVEN, decimal.ROUND_DOWN, decimal.ROUND_HALF_UP):
            x = a.quantize(q, rounding=r); s = format(x, 'f'); s = s.rstrip('0').rstrip('.') if '.' in s else s
            if digits(s) >= least: out.add(s)
    return out


NUM = re.compile(r'\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d{1,2}(?![\da-fA-F]))?')


def canon(tok):
    """a number of a text in the same spelling as forms()"""
    import decimal
    t = tok.replace(',', '').rstrip('.')
    try: d = decimal.Decimal(t)
    except Exception: return ''
    s = format(d, 'f') if 'e' in t.lower() else t
    if '.' in s: s = s.rstrip('0').rstrip('.')
    return s.lstrip('0') if s.startswith('00') else ('0' + s if s.startswith('.') else s)


def unpack(name, b, out):
    """every text inside: a ZIP's members and a .gz's content, as deep as they go"""
    if b[:2] == b'PK':
        z = zipfile.ZipFile(io.BytesIO(b))
        for m in z.namelist(): unpack(f'{name}!{m}', z.read(m), out)
    elif b[:2] == b'\x1f\x8b':
        try: unpack(name + '!gz', gzip.decompress(b), out)
        except Exception: out[name] = b.decode('utf-8', 'replace')
    else: out[name] = b.decode('utf-8', 'replace')
    return out


def hits(texts, marks, skip=()):
    """[(file, mark, the number, what stands around it)]: every place where a printed form of a mark stands. marks: {name: amount}; skip: numbers that stood
    in the same places before any account was seeded (a market number that begins with the same digits)"""
    F = {}
    for k, v in marks.items():
        for f in forms(v): F.setdefault(f, k)
    out = []
    for n, t in texts.items():
        for m in NUM.finditer(t):
            c = canon(m.group(0))
            if '.' in c and len(c.partition('.')[2]) > 8 and c not in F: c = canon(f'{float(c):.8f}')          # fix round FIND (S2D-D9): a number printed with every digit that it has (1828.1653100945)
            a, z = m.span(); w = m.group(0)
            if '.' not in w and ',' not in w and (re.match(r'[A-Za-z]', t[a - 1:a] if a else '') or re.match(r'[A-Za-z]', t[z:z + 1])) and t[max(0, a - 3):a] not in ('BTC', 'USD') and t[z:z + 3] not in ('BTC', 'USD'): continue          # digits inside a hash
            if c in F and c not in skip: out.append((n, F[c], m.group(0), re.sub(r'\s+', ' ', t[max(0, m.start() - 70):m.end() + 25])))
    return out


def tokens(texts):
    """every number of the texts, in the spelling of forms()"""
    return {canon(m.group(0)) for t in texts.values() for m in NUM.finditer(t) if digits(m.group(0)) >= 5}


# ---------------------------------------------------------------- nothing goes out
OUT = []          # every address outside this computer that something tried to reach


def loopback():
    """from here on this process reaches 127.0.0.1 only: no address of the exchange, no proxy, and a socket that refuses the rest (OUT keeps what was tried). The
    engine builds its accounts when it is imported, so this comes first"""
    import socket
    os.environ.update({k: 'http://127.0.0.1:9/none' for k in ('BOT_CEX_PUBLIC', 'BOT_CEX_PRIVATE', 'BOT_CEX_LEGACY', 'BOT_CEX_MARGIN', 'BOT_CEX_MARGIN_PUBLIC')}, BOT_NO_CONTINUE='1')
    for k in [k for k in os.environ if k.lower() in ('http_proxy', 'https_proxy', 'all_proxy')]: del os.environ[k]
    if getattr(socket.socket, 's2dm', None): return
    c0 = socket.socket.connect
    def connect(self, a):
        if isinstance(a, tuple) and str(a[0]) not in ('127.0.0.1', 'localhost', '::1'): OUT.append(str(a[0])); raise OSError('no outside address in a test')
        return c0(self, a)
    g0 = socket.getaddrinfo
    def info(host, *a, **k):
        if str(host) not in ('127.0.0.1', 'localhost', '::1', 'None', ''): OUT.append(str(host)); raise socket.gaierror('no outside address in a test')
        return g0(host, *a, **k)
    socket.socket.connect = connect; socket.getaddrinfo = info; socket.socket.s2dm = True


# ---------------------------------------------------------------- the accounts
def _put(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: f.write(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))


def seed_home(h, t0):
    """the folder before the engine starts: three accounts and their books"""
    key = lambda n: dict(key=n * 20, secret=n * 30, account_id='up' + str(700000000 + ord(n)))
    _put(f'{h}/secrets/cex_keys.json', key('K')); _put(f'{h}/secrets/cex_keys_second.json', key('Q')); _put(f'{h}/secrets/cex_keys_mrg.json', dict(margin_key='R' * 20, margin_secret='R' * 30))
    _put(f'{h}/state/accounts.json', dict(accounts=[dict(name='main', label='ראשי', kind='spot'), dict(name='second', label='שני', kind='spot'), dict(name='mrg', label="מרג'ין", kind='margin', settings=dict(deposit_usd=M['m_dep']))]))
    day = time.strftime('%Y-%m-%d', time.gmtime(t0))
    book = lambda core, start: dict(mode='live', halt_mode='warn', started_at=t0 - 9e5, start_equity=start, start_price=PX, flows_v80=True, core=dict(btc=core, target=.35, day=day, pending=False), fees=[.0, .0], saved_at=t0 - 5)
    _put(f'{h}/state/live/state.json', dict(book(M['core'], M['start']), flows=[dict(id=f'f{int(t0 - 8e5)}0', t=int(t0 - 8e5), when='2027-01-05 08:00', usd=round(M['dep'], 2), kind='הפקדה', how='זוהתה', note='', eq_before=M['start']),
                                                                                  dict(id=f'f{int(t0 - 7e5)}1', t=int(t0 - 7e5), when='2027-01-06 08:00', usd=-round(M['wd'], 2), kind='משיכה', how='זוהתה', note='', eq_before=round(M['start'] + M['dep'], 4))],
         manual=dict(lot=M['manual'], keep=M['manual']), lab=dict(lot=M['lab'], lots={'R07x': dict(lot=M['lab'], entry=86990., tp=90100., t=t0 - 6e4)})))
    _put(f'{h}/state/live_second/state.json', book(M['core2'], M['start2']))
    _put(f'{h}/state/margin_mrg/state.json', dict(stage='live', confirmed=True, actions_verified=True, events=[dict(t='2027-01-14 08:00:00', kind='live', text=f"שורט נפתח: {M['m_pos']} BTC ב-{PX:,.1f}$ (לפי V7)")],
         live=dict(pos=dict(btc=M['m_pos'], entry=PX, t=t0 - 9e4, raw=f"{{'amount': '{M['m_pos']}'}}", cid='mgmrgo' + str(int(t0 * 1000))), start_equity=M['m_start'], day=day, day_start=M['m_day'], realized=M['m_real'], halted=None),
         paper=dict(start=M['m_paper'], usd=M['m_paper'], short_btc=0., fees=0., rollover=0., trades=[], equity=[], entry=None, opened=None, day=day)))


def mark_books(b, now):
    """the seeded parts of the main account's books, in the shapes the bot writes"""
    st = b.st; day = lambda k: time.strftime('%Y-%m-%d', time.gmtime(now - k * 86400))
    hv = st.setdefault('harvest', {}); hv['mode'] = 'real'; hv['budget'] = M['hv_budget']; R = hv['real'] = dict(hv.get('real') or {})
    R.update(lots=[dict(id=1, t=now - 9e4, q=M['hv1'], ent=87000., lv=87010., tp=89990., amt=M['hv_cost1'], vol=.021), dict(id=2, t=now - 8e4, q=M['hv2'], ent=87450., lv=87460., tp=90210., amt=M['hv_cost2'], vol=.021)], cash=M['hv_cash'], budget_in=M['hv_budget'], seq=2)
    st['swing'].update(state='long', lot=M['swing'], entry=87100., tp=89900., sl=85000., t=now - 7e4)
    st['experiment'] = dict(id='R07x', budget_usd=M['exp_budget'], loss_cap_pct=20., state='on', start_value=M['exp_start'], start_equity=M['exp_eq'], lost_usd=M['exp_lost'], confirmed_at='2027-01-10 08:00:00')
    st['loss_stop'] = dict(st.get('loss_stop') or {}, cum=M['ls_pnl'], peak=M['ls_dd'] + M['ls_pnl'], dd=M['ls_dd'], limit=M['hist1'] * 4, hist=[[round(now - 4e3), M['ls_pnl'], M['ls_dd']]], breached=dict(t=now - 4e3, ts='2027-01-14 08:00', dd=M['ls_dd'], limit=round(M['hist1'] * 4, 2), cum=M['ls_pnl'], mode='shadow'))
    C = b._ctl(); C.setdefault('hist', {}).update(harvest=[[day(3), M['hist1'], 91723.4471], [day(2), M['hist2'], 91533.7719]], swing=[[day(2), M['day_pnl'], 91533.7719]])
    for s in ('harvest', 'swing'): b._ctl(s).update(dd=M['ls_dd'], spent=M['cut'] * PX)
    C['transfers'] = [dict(t=round(now - 5e4 * k), sleeve=s, btc=M[t], px=PX, usd=round(M[t] * PX, 2), cash=round(M['hv_cash'] / k, 2), why='מבחן') for k, s, t in ((1, 'harvest', 'tr1'), (2, 'swing', 'tr2'))]


def world(cfg=None):
    """(engine, home, main bot, sim, exchange): the engine imported from a folder that was seeded, its accounts run by hand on the simulated clock"""
    loopback(); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
    import eng993 as EE, s2c_scen as SC
    t0 = float(int(time.time())); h = EE.make_home(dict(dict(sleeves=dict(core=True, bid=False, swing=False, lab=False)), **(cfg or {}))); seed_home(h, t0); E = EE.import_engine(h)
    sim = SC.Sim(3, t0=t0, p0=PX, flat=True); SC.Cex.CX = E.LV.CX; x = SC.Cex(sim, usd=M['usd'], btc=M['btc'], seed=5); x2 = SC.Cex(sim, usd=M['usd2'], btc=M['btc2'], seed=6); E.LV.time = SC.WallClock(time, sim); E.S['price'] = PX
    for n, y in (('main', x), ('second', x2)):
        b = E.ACCTS[n]; b.clock = lambda: sim.t; b.api_factory = (lambda y_: lambda k, s: y_)(y); b.curves = b.public = None; b._build_venue()
    m = E.MARG['mrg']; m.clock = lambda: sim.t
    return E, h, E.ACCTS['main'], sim, x


def play(E, h, b, sim, x, n=14):
    """the accounts live a little: the core buys and sells, the day closes, the margin account is read, money moves and the bot tells about it"""
    import s2c_scen as SC
    day = lambda k: time.strftime('%Y-%m-%d', time.gmtime(sim.t + k * 86400)); b2 = E.ACCTS['second']
    def go(k, tg, d, dt=10.):
        for _ in range(k):
            sim.advance(dt); E.S['price'] = PX; p = SC.full_plan(sim, twin=SC.twin(tg, d, sim, bid=dict(state=0)))
            for a in (b, b2):
                a.set_plan(p); a.px_live = (sim.mid(), sim.t)
                try: a.step()
                except Exception as e: print('step', a.name, repr(e)[:200])
    go(n, .35, day(0)); mark_books(b, sim.t); go(3, .35, day(0)); go(n, .55, day(1)); go(n, .2, day(2)); sim.advance(86400.); go(4, .2, day(0)); mark_books(b, sim.t); go(2, .2, day(0))
    m = E.MARG['mrg']; m.set_plan(dict(px=PX, short=dict(window=False)))
    try: m._publish(); m.save()
    except Exception as e: print('margin', repr(e)[:200])
    for t in (f"ליבה: קנייה {M['fill']:.6f} BTC ב-88,000.0$", f"ליבה: מכירה {M['push']:.6f} BTC ב-88,100.0$, שווי {M['push'] * PX:,.2f}$", f"הפקדה: {M['dep']:,.2f}$ נכנסו, היתרה {M['usd']:,.2f}$ ו-{M['btc']:.8f} BTC"): E.A.cool.clear(); E.live_notify(t)
    b._event('warn', f"העברה: {M['tr1']:.8f} BTC עברו מ-{M['swing']:.8f} ל-{M['core']:.8f}, תקציב {M['hv_budget']:,.2f}$, נשאר {M['hv_cash']:.2f}", push=True)
    b._journal(kind='transfer', sleeve='swing', side='to_core', qty=M['tr1'], price=PX, usd=round(M['tr1'] * PX, 2), cid='', note=f"עצירת מסלול: עבר לליבה (ועוד {M['cut'] * PX:.2f}$ מזומן)")
    b._event('flow', f"הפקדה של {M['dep']:.2f}$ נרשמה (זוהתה). הרווח מחושב בלעדיה", push=True)
    try: b._audit('sleeve', dict(op='budget', sleeve='swing', spent=M['ls_dd'], why='מבחן'), fsync=True)
    except Exception as e: print('audit', repr(e)[:160])
    E.log('live', 'main', f"equity {M['start']} cash {M['hv_cash']:.2f} lots {M['hv1']}"); E.log('live', 'main', f"order failed: qty {M['core']} of {M['btc']}, balance {M['usd']} USD"); _put(f'{h}/state/glide.json', dict(monthly_deposit=M['glide'], t='2027-01-14 08:00'))
    # (S2F second fix round: the other places of the deposit plan: the request that waits, the list of what was done, and the books of the glide)
    q = lambda v, **k: dict(kind='glide:plan', he='חוגת הגלישה: תוכנית הפקדות גבוהה יותר (חשיפה גבוהה יותר)', args=dict(monthly_deposit=v), asked=sim.t, at=sim.t + 86400, **k)
    _put(f'{h}/state/governance.json', dict(pending={'glide:plan': q(M['glide2'])}, done=[q(M['glide2'], result='בוטל', why='מבחן', t='2027-01-13 08:00'), q(M['glide'], result='הופעל', t='2027-01-14 08:00')]))
    b.st['glide'] = dict(day=day(0), g=.91, equity=M['start'], monthly_deposit=M['glide'], t=round(sim.t), less_usd=M['ls_dd'], mode='shadow', why=None, used=1., used_day=day(0), would=[dict(day=day(0), mode='shadow', g=.91, less_usd=M['ls_dd'])])
    for a in (b, b2):
        try: a._publish(a.last_quote)
        except Exception as e: print('publish', repr(e)[:160])
        a.save()
    for k in ('1', '2'): shutil.copy(f'{b.dir}/state.json', f'{b.dir}/state.json.{k}')          # the two older copies of the books
    E.XL.save(h, dict(ok=True, made='2027-01-14 08:00', reality=E.XL.reality(b.st.get('orders') or {})))          # the execution study's file, with what the account's own orders were worth
    try: E.SNAP.minute(time.time(), E.snap_payload())
    except Exception as e: print('snap', repr(e)[:160])


# ---------------------------------------------------------------- what leaves
def serve(E):
    from http.server import ThreadingHTTPServer
    H = [c for n, c in vars(E).items() if isinstance(c, type) and hasattr(c, 'do_GET') and c.__module__ == E.__name__]
    srv = ThreadingHTTPServer(('127.0.0.1', 0), H[0]); E.PORT = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv


TOOLS = [('decision_records', dict(days=14)), ('orders_life', dict(days=30)), ('cost_report', {}), ('account_events', dict(kind='all', n=80)), ('account_events', dict(kind='problems', n=80)), ('loop_family', dict(key='hv_real')), ('loop_family', dict(key='real')), ('attribution', {}),
         ('service_health', {}), ('data_health', {}), ('trials_register', {}), ('log_search', dict(pattern='live', n=60)), ('log_search', dict(pattern='BTC', n=60)), ('safety_state', {}), ('research_registry', dict(query='R3'))]


AITOOLS = [('factory', {}), ('books', {}), ('execution', {}), ('ready', {}), ('stress', {}), ('learning', {}), ('portfolio', {}), ('lessons', {}), ('errors', dict(part='execution')), ('errors', {}), ('gap', {}), ('experience', {}), ('targets', {}), ('research', dict(query='R3')), ('horizons', {})]


def outgoing(E, h, only=None):
    """{name: text}: everything that leaves, unpacked. only: some of the names below"""
    out = {}; get = lambda u: __import__('urllib.request').request.urlopen(f'http://127.0.0.1:{E.PORT}{u}', timeout=600).read()
    def weekly():
        import shutil, tempfile
        d = tempfile.mkdtemp(prefix='s2dm_'); os.makedirs(f'{h}/backups', exist_ok=True); b, _ = E.TL.make_backup(h, E.PKG); open(f'{h}/backups/auto_20270101_0000.zip', 'wb').write(b); r = E.offsite_job(d)
        try: return open(f"{d}/{r['file']}", 'rb').read()
        finally: shutil.rmtree(d, ignore_errors=True); [os.remove(f'{h}/{x}') for x in ('backups/auto_20270101_0000.zip', 'state/drills.json') if os.path.exists(f'{h}/{x}')]
    J = lambda v: json.dumps(v, ensure_ascii=False, default=str).encode()
    todo = dict(export=lambda: get('/api/tools/export'), snapshot=lambda: get('/api/tools/unified'), weekly=weekly, diagnostics=lambda: get('/api/diagnostics'), dossier=lambda: J(E.aisuper_dossier()), problems=lambda: J(E.log_new_problems()), brain=lambda: J(E.ai_ctx()), analyst=lambda: J(E.analyst_digest()), analyst_preview=lambda: get('/api/analyst/preview'), relay=lambda: get('/api/aibrain/relay'),
                **{f'aitool_{n}': (lambda n_=n, a_=a: J(getattr(E, 'ai_tool_out', E.ai_tool)(n_, a_))) for n, a in AITOOLS},
                **{f'tool_{n}_{i}': (lambda n_=n, a_=a: J(E.aisuper_tool(n_, a_))) for i, (n, a) in enumerate(TOOLS)})
    for k, f in todo.items():
        if only and k not in only: continue
        try: unpack(k, f(), out)
        except Exception as e: out[k + '!failed'] = f'{type(e).__name__}: {e}'
    return out


def derived(E, h, x=None):
    """the amounts the bot itself made from the marks: the dollar values at the price, the sums, the equity, and every order and fill of the exchange"""
    b = E.ACCTS['main']; b2 = E.ACCTS['second']; D = {}
    for k in ('btc', 'core', 'hv1', 'hv2', 'swing', 'lab', 'manual', 'tr1', 'tr2', 'btc2', 'core2', 'm_pos', 'fill', 'push'): D[k + '_usd'] = M[k] * PX
    D.update(hv_btc=M['hv1'] + M['hv2'], hv_cost=M['hv_cost1'] + M['hv_cost2'], hv_usd=(M['hv1'] + M['hv2']) * PX, equity=M['usd'] + M['btc'] * PX, equity2=M['usd2'] + M['btc2'] * PX, eq_total=M['usd'] + M['btc'] * PX + M['usd2'] + M['btc2'] * PX, m_equity=M['m_dep'] + M['m_real'], pnl=M['usd'] + M['btc'] * PX - M['start'])
    for a, n in ((b, ''), (b2, '2')):
        s = a.status or {}; C = a.st.get('ctl') or {}
        for k, v in (('eq0', C.get('eq0')), ('st_equity', s.get('equity')), ('core_now', (a.st.get('core') or {}).get('btc')), ('start_now', a.st.get('start_equity'))): D[k + n] = v
        for k, v in (C.get('pos') or {}).items(): D[f'pos{n}:{k}'] = v; D[f'pos_usd{n}:{k}'] = float(v) * PX
        for c, y in (getattr(a, 'last_bal', None) or {}).items():
            for f in ('total', 'free', 'hold'):
                if isinstance(y, dict): D[f'bal{n}:{c}:{f}'] = y.get(f)
        for i, o in enumerate((a.st.get('orders') or {}).values()): D[f'order{n}:{i}:qty'] = o.get('qty'); D[f'order{n}:{i}:usd'] = float(o.get('qty') or 0) * float(o.get('avg') or o.get('price') or 0)
    D['exec_usd'] = E.XL.reality(b.st.get('orders') or {}).get('usd')
    return {k: float(v) for k, v in D.items() if isinstance(v, (int, float)) and abs(float(v)) > 1e-7}


# ---------------------------------------------------------------- the pair test (fix round FIND, S2D-D0)
# The general rule: no number that leaves the computer may change when every amount of the account is multiplied by one factor; the only one that does is
# capital.equity in the supervisor's file (the owner's decision). The same made-up world is built three times, with every amount times 1, 1.37 and 0.31, each in a
# process of its own, with a simulated exchange and fake openers for every cloud call; followers() names every number that follows the factor, whatever its name is.
FACTORS = (1., 1.37, .31); MASK = '***'
PAIR_ASK = [('decision_records', dict(days=14)), ('orders_life', dict(days=30)), ('cost_report', {}), ('account_events', dict(kind='all', n=80)), ('account_events', dict(kind='problems', n=80)), ('attribution', {}), ('service_health', {}), ('data_health', {}),
            ('trials_register', {}), ('safety_state', {}), ('research_registry', dict(query='R3'))] + [('log_search', dict(pattern=p, n=60)) for p in ('live', 'BTC', '$', 'equity')] + [('loop_family', dict(key=k)) for k in ('real', 'hv_real', 'real_second', 'hv_shadow', 'v7ns')]


def pair_amounts(kind_, k):
    """the made-up amounts of one world, times the factor. 'two': a main account of more than 0.1 BTC and a second spot account beside a margin account; 'small': one
    small account alone"""
    import random
    R = random.Random(41 if kind_ == 'two' else 42); s = k * (1. if kind_ == 'two' else .02); px = round(R.uniform(61000, 119000), 1)
    def b(lo, hi): return round(R.uniform(lo, hi) * s, 8)
    def d(lo, hi): return round(R.uniform(lo, hi) * s, 4 if kind_ == 'two' else 2)
    A = dict(usd=d(21000, 29000), core=b(.2, .4), hv1=b(.1, .19), hv2=b(.05, .09), hv_cash=d(1200, 1900), hv_budget=d(14000, 19000), swing=b(.04, .08), lab=b(.04, .07), manual=b(.012, .03), exp_budget=round(R.uniform(110, 330) * k, 2), dep=d(3000, 6000), wd=d(1100, 2300), start=d(88000, 99000),
             tr1=b(.011, .03), tr2=b(.031, .05), ls_pnl=-d(200, 400), ls_dd=d(500, 800), hist1=d(200, 300), hist2=-d(300, 400), usd2=d(9000, 15000), core2=b(.1, .3), start2=d(40000, 60000), m_dep=d(7000, 9000), m_start=d(7000, 9000), m_day=d(7000, 9000), m_pos=b(.03, .06), m_real=d(120, 300), eq0=d(60000, 99000),
             exp_start=d(60000, 90000), exp_eq=d(60000, 90000), exp_lost=d(200, 500), glide=round(R.uniform(500, 900) * k, 2), more=d(300, 340))
    A['cap'] = round(A['start'] * 21.3, 2); A['btc'] = round(sum(A[n] for n in ('core', 'hv1', 'hv2', 'swing', 'lab', 'manual')), 8); return A, px


def pair_home(h, A, px, t0, kind_):
    """the folder before the engine starts: the accounts' books, a year of the main account's ledgers (thinned), the earlier days of the loop's ledger"""
    import math, random
    two = kind_ == 'two'; key = lambda n: dict(key=n * 20, secret=n * 30, account_id='up' + str(700000000 + ord(n))); day = lambda k: time.strftime('%Y-%m-%d', time.gmtime(t0 - k * 86400)); T = lambda s: time.strftime('%Y-%m-%d %H:%M', time.gmtime(t0 - s))
    _put(f'{h}/secrets/cex_keys.json', key('K')); _put(f'{h}/secrets/anthropic_key.json', dict(key='sk-ant-' + 'Z' * 40)); L = [dict(name='main', label='ראשי', kind='spot')]
    if two:
        _put(f'{h}/secrets/cex_keys_second.json', key('Q')); _put(f'{h}/secrets/cex_keys_mrg.json', dict(margin_key='R' * 20, margin_secret='R' * 30)); L += [dict(name='second', label='שני', kind='spot'), dict(name='mrg', label="מרג'ין", kind='margin', settings=dict(deposit_usd=A['m_dep']))]
    _put(f'{h}/state/accounts.json', dict(accounts=L))
    book = lambda core, start: dict(mode='live', halt_mode='warn', started_at=t0 - 40 * 86400, start_equity=start, start_price=px * .97, flows_v80=True, core=dict(btc=core, target=.35, day=day(0), pending=False), fees=[.0, .0], saved_at=t0 - 5)
    _put(f'{h}/state/live/state.json', dict(book(A['core'], A['start']), flows=[dict(id=f'f{int(t0 - 8e5)}0', t=int(t0 - 8e5), when=T(8e5), usd=A['dep'], kind='הפקדה', how='זוהתה', note='', eq_before=A['start']),
                                                                                  dict(id=f'f{int(t0 - 7e5)}1', t=int(t0 - 7e5), when=T(7e5), usd=-A['wd'], kind='משיכה', how='זוהתה', note='', eq_before=round(A['start'] + A['dep'], 4))],
         manual=dict(lot=A['manual'], keep=A['manual']), lab=dict(lot=A['lab'], lots={'R07x': dict(lot=A['lab'], entry=px * .98, tp=px * 1.05, t=t0 - 6e4)})))
    if two:
        _put(f'{h}/state/live_second/state.json', book(A['core2'], A['start2']))
        _put(f'{h}/state/margin_mrg/state.json', dict(stage='live', confirmed=True, actions_verified=True, events=[dict(t=T(9e4), kind='live', text=f"שורט נפתח: {A['m_pos']} BTC ב-{px:,.1f}$ (לפי V7)")],
             live=dict(pos=dict(btc=A['m_pos'], entry=px, t=t0 - 9e4, raw=f"{{'amount': '{A['m_pos']}'}}", cid='mgmrgo' + str(int(t0 * 1000))), start_equity=A['m_start'], day=day(0), day_start=A['m_day'], realized=A['m_real'], halted=None),
             paper=dict(start=1000., usd=1000., short_btc=0., fees=0., rollover=0., trades=[], equity=[], entry=None, opened=None, day=day(0))))
    r = random.Random(7); u = A['usd']; b = A['btc']; n = 1200 if two else 300; p = px * .8; E = ['t,equity,usd,btc,price,start_equity']; J = ['t,mode,kind,sleeve,side,qty,price,usd,fee,cid,note,cycle']; O = []; led = {}; led2 = {}
    for i in range(n):
        t = t0 - 365 * 86400 + i * 364.9 * 86400 / n; p *= math.exp(r.gauss(0, .012)); f = r.uniform(.4, .6); w = u + b * p; bt = w * f / p * r.uniform(.98, 1.02); us = w - bt * p; q = r.uniform(.002, .02) * b; o = r.uniform(.9, 1.1)
        E.append(f"{int(t)},{us + bt * p:.4f},{us:.4f},{bt:.8f},{p:.2f},{A['start']:.4f}"); led[time.strftime('%Y-%m-%d', time.gmtime(t))] = (us + bt * p, round(f * 100, 2)); led2[time.strftime('%Y-%m-%d', time.gmtime(t))] = (A['usd2'] + A['core2'] * p * o, 50.)
        if i % 3 == 0:
            s = 'buy' if i % 2 else 'sell'; sl = ('core', 'harvest', 'swing')[i % 9 // 3]; c = f'bl{sl[0]}{int(t * 1000)}'
            J.append(f'{T(t0 - t)}:00,live,fill,{sl},{s},{q:.8f},{p:.2f},{q * p:.2f},{q * p * .0015:.6f},{c},"מנה של {q:.6f} BTC ב-{p:,.1f}$, שווי {q * p:,.2f}$",c{int(t // 300)}')
            O += [dict(t=t, ev=e, cid=c, oid=str(int(t * 10)), sleeve=sl, side=s, type='limit', qty=round(q, 8), price=round(p, 1), status=x, filled=round(q, 8) if x == 'filled' else 0., usd=round(q * p, 2), bid=round(p * .9999, 1), ask=round(p * 1.0001, 1)) for e, x in (('sent', 'new'), ('fill', 'open'), ('final', 'filled'))]
    _put(f'{h}/state/live/equity.csv', '\n'.join(E) + '\n'); _put(f'{h}/state/live/journal.csv', '\n'.join(J) + '\n'); _put(f'{h}/state/live/orders_life.jsonl', '\n'.join(json.dumps(x) for x in O) + '\n')
    row = lambda D, m: [[x, round(v * m, 6), e] for x, (v, e) in sorted(D.items())[-90:] if x < day(2)]; hold = [[x, 60000. * (1 + .001 * i), 100.] for i, (x, *_) in enumerate(row(led, 1.))]
    _put(f'{h}/state/loop.json', dict(ledger=dict(dict(real=row(led, 1.), hold=hold, v7=[[x, 1000. + i, 50.] for i, (x, *_) in enumerate(hold)], v7n=[[x, 1000. + i * .9, 50.] for i, (x, *_) in enumerate(hold)]), **(dict(real_second=row(led2, 1.)) if two else {})), real_t0=dict(main=t0 - 80 * 86400), envelope=dict(on=False, total_usd=A['hv_budget'], per_family_usd=A['hist1'], max_day_loss_usd=A['m_real'], max_dd_pct=20., allowed=[], confirmed_at=None)))
    _put(f'{h}/state/glide.json', dict(monthly_deposit=A['glide'], t=T(9e4)))


def market(E, px, days=420, seed=5, save=None):
    """an invented price history of five-minute bars that ends yesterday at the account's price, the plan of the real V7 on it, and what the day's work makes of
    it (levels, forecasts, plan), so that the views about the future are not empty. save: a file that keeps the computed part for the other worlds of a pair"""
    import pickle
    import numpy as np, pandas as pd
    if save and os.path.exists(save): C = pickle.load(open(save, 'rb'))
    else:
        n = days * 288; ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('D') - pd.Timedelta(minutes=5), periods=n, freq='5min'); r = np.random.default_rng(seed); w = np.cumsum(r.normal(0, .0021, n)); c = px * np.exp(w - w[-1])
        m = pd.DataFrame(dict(open=np.r_[c[0], c[:-1]], high=c * 1.0015, low=c * .9985, close=c, volume=r.uniform(1, 9, n)), index=ix); pr = E.prep(m, '2018-01-01'); I_ = E.light_I(m, pr); F_ = E.W4.forecast(I_['b5'], '1d'); C = dict(m=m, pr=pr, I=I_, F=F_, day=pr['day'], r7=E.decide_v7(m, pr, str(ix[0].date()), I_, F_))
        C['rv'] = {'1d': E.W4.range_view(F_, '1d')}; tail = I_['b5'].iloc[-120 * 288:]
        for q in ('1h', '4h'): C['rv'][q] = E.W4.range_view(E.W4.forecast(tail, q), q)
        for i, q in enumerate(('1d', '1h', '4h')):                                                                            # a level the short history could not fit gets invented borders, so that every list of the future is filled
            v = C['rv'][q] = C['rv'][q] or dict(rule=q, start=str(ix[-1])[:16], ref=round(px, 2), expected_range_pct=2.1, levels={}, calibration={}, n=300)
            for j, l in enumerate(('20', '30', '50', '70', '80')):
                y = v['levels'].setdefault(l, {}); w = .004 * (6 - j) * (3 - i)
                for z, f in (('low', 1. - w), ('high', 1. + w)): y[z] = y[z] if y.get(z) and y[z] == y[z] else round(px * f, 1)
        if save: pickle.dump(C, open(save + '.tmp', 'wb')); os.replace(save + '.tmp', save)
    rv = C['rv']; E.CUR.update({k: v for k, v in C.items() if k != 'rv'}); m = C['m']; r7 = C['r7']; a = dict(cash=r7['cash'], btc=r7['btc'], short_btc=r7['short_btc'], short_entry=r7['short_entry'], actions=[], target=.5, integrity=0, baseline=dict(time=str(m.index[0]), price=float(m.close.iloc[0]), value=1000.), n=len(r7['L']), order=r7['order'], trips=len(r7['RT']), interest=r7['interest'], funding=r7['funding_total'])
    E.set_(v7=a, v7ns=dict(a), v7n=dict(a), phase='רץ', data_until=str(m.index[-1]), ranges=rv, plan=dict(ladder=[dict(level=q, low=rv['1d']['levels'][q]['low'], high=rv['1d']['levels'][q]['high']) for q in ('20', '50', '70')], target=.5)); return C


class FakeSDK:
    """the shape of the official SDK for the AI supervisor: keeps what would be sent and asks for every tool once"""
    def __init__(self, log, asks): self.log = log; self.asks = asks; self.beta = self.messages = self.batches = self; self.n = 0
    def create(self, requests=None): self.log.append(json.dumps(requests, ensure_ascii=False, default=str)); return type('B', (), dict(id='b1'))()
    def stream(self, **p):
        self.log.append(json.dumps({k: v for k, v in p.items() if k != 'betas'}, ensure_ascii=False, default=lambda o: getattr(o, '__dict__', str(o)))); self.n += 1; N = lambda **k: type('N', (), k)()
        msg = N(stop_reason='tool_use', content=[N(type='tool_use', id=f't{i}', name=n, input=a) for i, (n, a) in enumerate(self.asks)], usage=None) if self.n % 2 and p.get('tools') else N(stop_reason='end_turn', content=[N(type='text', text='{"summary":"x","answer":"x","findings":[],"anomalies":[],"proposals":[]}')], usage=None)
        class C:
            def __enter__(s): return s
            def __exit__(s, *a): return False
            def get_final_message(s): return msg
        return C()


def fake_opener(log):
    """an opener for the AI brain, the analyst and the ideas: keeps the body, asks for every tool once, then answers"""
    class R:
        def __init__(s, b): s.b = b
        def read(s): return s.b
    def op(req, timeout=0):
        d = json.loads(req.data.decode()); log.append(req.data.decode()); t = d.get('tools') or []
        c = [dict(type='tool_use', id=f'u{i}', name=x['name'], input=dict(query='R3', part='execution', key='real', price=90000)) for i, x in enumerate(t)] if t and not any(m['role'] == 'assistant' for m in d['messages']) else None
        return R(json.dumps(dict(content=c or [dict(type='text', text='{"exposure": 0.5, "short": 0, "harvest": "keep", "why": "x", "ideas": []}')], stop_reason='tool_use' if c else 'end_turn', model='x', usage={})).encode())
    return op


class Pair:
    """one world of a pair: its accounts live three simulated days on the simulated exchange, the engine's own jobs run, and texts() builds everything that leaves"""
    def __init__(self, kind_, k, t0, save=None):
        loopback(); sys.path[:0] = [p for p in (HERE,) if p not in sys.path]
        import eng993 as EE, s2c_scen as SC
        self.SC = SC; self.kind = kind_; self.err = []; A, px = pair_amounts(kind_, k); self.A = A; self.px = px; self.t0 = t0; self.h = h = EE.make_home(dict(sleeves=dict(core=True, bid=True, swing=True, lab=True), verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False), monthly_deposit=A['glide'], live=dict(max_equity_usd=A['cap'], max_order_usd=A['cap']), futures_test=dict(max_order_usd=A['hist1'], max_gross_usd=A['dep'])))
        pair_home(h, A, px, t0, kind_); self.E = E = EE.import_engine(h); self.sim = sim = SC.Sim(11, t0=t0, p0=px, vol=.7); SC.Cex.CX = E.LV.CX; self.x = SC.Cex(sim, usd=A['usd'], btc=A['btc'], seed=5); self.x2 = SC.Cex(sim, usd=A['usd2'], btc=A['core2'], seed=6)
        E.LV.time = SC.WallClock(time, sim); E.S['price'] = px; self.bots = []
        for n, y in (('main', self.x), ('second', self.x2)):
            if n not in E.ACCTS: continue
            b = E.ACCTS[n]; b.clock = lambda: sim.t; b.api_factory = (lambda y_: lambda *a: y_)(y); b.curves = b.public = None; b._build_venue(); self.bots.append(b)
        for m in E.MARG.values(): m.clock = lambda: sim.t
        self.b = self.bots[0]; market(E, px, save=save)
        ck = E.RDY.check; E.RDY.check = lambda h, c=None: ck(h, dict(c, frame_age_s=312.) if c else c)          # the invented history ends at midnight, so the age of its last candle in seconds is the hour of the day, and at some seconds between 03:00 and 13:30 UTC it has the digits of an amount of one world (measured: up to 5 % of the seconds of half an hour)

    def tryit(self, n, f):
        try: return f()
        except Exception as e: self.err.append(f'{n}: {type(e).__name__}: {e}'[:240]); return None

    def books(self):
        """the parts of the books that three days of trading do not fill, in the shapes the bot writes"""
        import harvest as HV
        b, A, px = self.b, self.A, self.px; now = self.sim.t; st = b.st; day = lambda k: time.strftime('%Y-%m-%d', time.gmtime(now - k * 86400)); L = HV.Ladder(cash=A['hv_cash'], fee=0.); L.mark(px); R = dict(L.dump(), budget_in=A['hv_budget'], started=now - 9e5, peak=A['hv_budget'], seq=2)
        R['lots'] = [dict(id=1, t=now - 9e4, q=A['hv1'], ent=px * .99, lv=px * .99, tp=px * 1.012, amt=round(A['hv1'] * px * .99, 4), vol=.021), dict(id=2, t=now - 8e4, q=A['hv2'], ent=px * .985, lv=px * .985, tp=px * 1.02, amt=round(A['hv2'] * px * .985, 4), vol=.021)]
        R['closed'] = [dict(id=-i, t0=now - 9e5 + 9e3 * i, t1=now - 6e5 + 9e3 * i, ent=px * .97, exit=px * (.985 if i % 4 else .96), pnl=.0125 if i % 4 else -.0121, usd=round(A['hist1'] * (.1 if i % 4 else -.1), 6), amt=round(A['hv1'] * px * .97 / 9, 6)) for i in range(1, 13)]
        st['harvest'] = dict(b._hv(), mode='real', budget=A['hv_budget'], confirmed=True, real=R, max_loss_pct=50.); st['swing'].update(state='long', lot=A['swing'], entry=px * .985, tp=px * 1.03, sl=px * .95, t=now - 7e4)
        st['experiment'] = dict(id='R07x', budget_usd=A['exp_budget'], loss_cap_pct=20., state='on', start_value=A['exp_start'], start_equity=A['exp_eq'], lost_usd=A['exp_lost'], confirmed_at=day(4) + ' 08:00:00')
        st['loss_stop'] = dict(st.get('loss_stop') or {}, cum=A['ls_pnl'], peak=A['ls_dd'] + A['ls_pnl'], dd=A['ls_dd'], limit=A['hist1'] * 4, hist=[[round(now - 4e3), A['ls_pnl'], A['ls_dd']]], breached=None); C = b._ctl()
        C.setdefault('hist', {}).update(harvest=[[day(3), A['hist1'], A['eq0'] * 1.001], [day(2), A['hist2'], A['eq0'] * 1.002]]); C['transfers'] = [dict(t=round(now - 5e4 * k), sleeve=s, btc=A[t], px=px, usd=round(A[t] * px, 2), cash=0., why='מבחן') for k, s, t in ((1, 'harvest', 'tr1'), (2, 'swing', 'tr2'))]
        for s in ('harvest', 'swing'): b._ctl(s).update(dd=A['ls_dd'])

    def go(self, n, dt, tg, bid=None):
        for _ in range(n):
            self.sim.advance(dt); self.E.S['price'] = self.sim.mid(); d = time.strftime('%Y-%m-%d', time.gmtime(self.sim.t)); p = self.SC.full_plan(self.sim, twin=self.SC.twin(tg, d, self.sim, bid=bid or dict(state=0)), harvest=dict(vol=.03, k=1., m=1.2, widen=1., gate=True))
            for a in self.bots: a.set_plan(p); a.px_live = (self.sim.mid(), self.sim.t); self.tryit('step', a.step)

    def publish(self):
        for a in self.bots: self.tryit('publish', lambda: a._publish(a.last_quote)); a.save()
        for m in self.E.MARG.values(): self.tryit('margin', lambda: (m.set_plan(dict(px=self.sim.mid(), short=dict(window=False))), m._publish(), m.save()))

    def live(self):
        """three days: targets up and down, a deposit, a range buy; then the engine's own daily and weekly work, on two day ends"""
        E, A = self.E, self.A; self.go(4, 10., .35); self.books(); self.go(6, 10., .35)
        for k, tg in enumerate((.55, .2, .6)):
            self.go(10, 10., tg); self.go(10, 120., tg)
            if k == 1: self.x.usd += A['dep'] * .31; self.go(5, 60., tg)
            if k == 2: w = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.sim.t)); self.go(8, 60., tg, dict(state=1, placed=w, level=self.sim.mid() * .998, notional=200., hold_days=1))
            self.sim.advance(86400. - 3000)
        self.go(8, 10., .4); self.books(); self.publish(); f = E.fac(); px = E.S['price']
        def experiment():
            f.st['ideas']['R07x'] = dict(id='R07x', text='x', state='candidate', source='s', by='me', trials=1, template=list(E.FAC.TEMPLATES)[0], params={}, added=time.time(), evidence='', paper=dict(value=1000., last=None)); r = f.set_experiment('R07x', A['exp_budget'], 20., getattr(E.CNSN, 'CLICK', 'אני מאשר')); assert r.get('ok'), r
        jobs = dict(experiment=experiment, loop1=lambda: E.loop_job(E.CUR['pr'], E.CUR['r7'], px), money=lambda: setattr(self.x, 'usd', self.x.usd + A['more']), step=lambda: self.go(8, 60., .4), publish=self.publish, move=lambda: E.S.update(price=round(px * 1.011, 1)), loop2=lambda: E.loop_job(dict(E.CUR['pr'], day=time.strftime('%Y-%m-%d')), E.CUR['r7'], round(px * 1.011, 1)), markouts=E.markouts_job, study=E.exec_study,
                    weekly=lambda: E.weekly_report(True), snap=lambda: [E.SNAP.minute(time.time() + 60 * i, E.snap_payload()) for i in range(3)], startup=E.startup_audit, notify=lambda: E.live_notify(f"הפקדה: {A['dep']:,.2f}$ נכנסו, היתרה {A['usd']:,.2f}$"), consensus=lambda: E.consensus_now(True), fut=lambda: E.future_view(True), future=E.tm_future,
                    gov=lambda: E.gov_request('hv_release:main', f"הכסף של הקציר עובר לליבה: עד {A['hv_cash']:.2f}$", dict(acct='main', usd=round(A['hv_cash'], 2))), log=lambda: E.log('live', 'main', f"equity {A['start']} cash {A['hv_cash']:.2f} order failed: qty {A['core']} balance {A['usd']} USD"))
        if self.kind == 'two': jobs['unified'] = E.unified_job
        for n, fn in jobs.items(): self.tryit('job ' + n, fn)
        self.publish()

    def texts(self):
        """{name: bytes}: everything that leaves the computer, but the messages to the phone: they go to the owner's own chat and may hold an amount (a deposit, a fill)"""
        import shutil, tempfile, urllib.request as U
        E, h = self.E, self.h; get = lambda u: U.urlopen(f'http://127.0.0.1:{E.PORT}{u}', timeout=900).read(); T = {}; J = lambda v: json.dumps(v, ensure_ascii=False, default=str).encode(); say = []; sup = []
        def weekly():
            d = tempfile.mkdtemp(prefix='s2dp_'); os.makedirs(f'{h}/backups', exist_ok=True); b, _ = E.TL.make_backup(h, E.PKG); open(f'{h}/backups/auto_20270101_0000.zip', 'wb').write(b); r = E.offsite_job(d)
            try: return open(f"{d}/{r['file']}", 'rb').read()
            finally: shutil.rmtree(d, ignore_errors=True); os.remove(f'{h}/backups/auto_20270101_0000.zip')
        def sent(f):
            say.clear(); f(); assert say, 'nothing was sent'; return '\n'.join(say).encode()
        op = fake_opener(say); E.AIB.opener = E.ANA.opener = op; E.AIB.st['cfg'].update(on=True, mode='auto', max_calls_day=99, tools=True); E.ANA.st['cfg']['max_calls_day'] = 99; E.AISUP.client_factory = lambda: FakeSDK(sup, PAIR_ASK); E.AISUP._client = None; E.AISUP.cfg.update(on=True, tools=True, budget_usd_month=1e6)
        def supervisor(): E.AISUP.ask('מה קרה', E.aisuper_dossier()); E.AISUP.triage(E.log_new_problems() or ['x'], E.aisuper_dossier()); E.AISUP.weekly_submit(E.aisuper_dossier()); return '\n'.join(sup).encode()
        def ideas():                                                                                                          # the call for new ideas, with a paper arena that ran on the invented history
            import ideas as ID; E.arena().step(E.CUR['m'].resample('1h').agg(dict(open='first', high='max', low='min', close='last', volume='sum')).iloc[:-1]); return sent(lambda: ID.Ideas(h, opener=op).ask(E.ARN.GRID['compose'], E.ideas_ctx()))
        todo = dict(export=lambda: get('/api/tools/export'), snapshot=lambda: get('/api/tools/unified'), weekly=weekly, diagnostics=lambda: get('/api/diagnostics'), relay=lambda: get('/api/aibrain/relay'), brain_preview=lambda: get('/api/aibrain/preview'), analyst_preview=lambda: get('/api/analyst/preview'), dossier=lambda: J(E.aisuper_dossier()), problems=lambda: J(E.log_new_problems()),
                    brain=lambda: sent(lambda: E.ai_decide(True)), analyst=lambda: sent(lambda: E.ANA.ask(E.analyst_digest(), force=True)), analyst_button=lambda: sent(lambda: U.urlopen(U.Request(f'http://127.0.0.1:{E.PORT}/api/analyst/ask', data=b'{}', method='POST', headers={'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN}), timeout=300).read()), supervisor=supervisor, ideas=ideas,
                    **{f'tool_{n}_{i}': (lambda n_=n, a_=a: J(E.aisuper_tool(n_, a_))) for i, (n, a) in enumerate(PAIR_ASK)},
                    **{f'aitool_{n}_{i}': (lambda n_=n, a_=a: J(E.ai_tool_out(n_, a_))) for i, (n, a) in enumerate([(t['name'], {}) for t in E.AB.TOOLS] + [('errors', dict(part=p)) for p in ('execution', 'trades')] + [('family_record', dict(key=k)) for k in ('real', 'hv_real')])})
        for k, f in todo.items():
            r = self.tryit('out ' + k, f); T[k] = r if r is not None else b''
        return T


def pair_run(kind_, k, t0, out, save):
    """one world in this process; what leaves, its failures and the amounts go to the file out"""
    import pickle, shutil
    os.fsync = lambda fd: None; t = time.time(); P = Pair(kind_, k, t0, save); a = time.time() - t; srv = serve(P.E); P.E.S['port'] = P.E.PORT; P.live(); b = time.time() - t; T = P.texts()
    pickle.dump(dict(k=k, T={n: v for n, v in T.items()}, err=P.err, out=sorted(set(OUT)), amounts=P.A, s=[round(x, 1) for x in (a, b, time.time() - t)], cpu=round(time.process_time(), 1)), open(out + '.tmp', 'wb')); os.replace(out + '.tmp', out); shutil.rmtree(P.h, ignore_errors=True)


NUM_P = re.compile(r'(?<![\d.\w#])-?\d[\d,]*(?:\.\d+)?(?:[eE][+-]?\d+)?(?!\w)|(?<=[A-Z$])\d+\.\d+')


def _nums(v): return [(m.group(0).replace(',', ''), float(m.group(0).replace(',', ''))) for m in NUM_P.finditer(v)] if isinstance(v, str) else [(repr(v), float(v))] if isinstance(v, (int, float)) and not isinstance(v, bool) else []


REF_P = re.compile(r'(?<![\w#])#[0-9a-f]{6}(?![0-9A-Za-z])')          # an id as it leaves (Privacy.ref): other letters in every world
CLOCK_P = re.compile(r'(?<![\d.:])(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:[.,]\d+)?)?(?![\d:])')          # a time of day: the worlds are made at different seconds, and 36, 50 and 11 stand by chance in the ratio of their sizes


def _lines(t, name=''):
    """a text as {the line's shape and its running number: the line}, or a JSON value as it is. The ids are made alike first: a row that holds one (a fill in the journal,
    an order) had another shape in every world, so it was compared with nothing (second fix round FIND, S2D-D0). A table
    (name: *.csv) is read by its columns, because "5,1234.5" is two numbers there and one in a sentence"""
    s = CLOCK_P.sub('#clock', REF_P.sub('#id', t)).strip()
    if name.endswith('.csv'): s = '\n'.join('\t'.join(r) for r in csv.reader(s.split('\n')))
    if s[:1] in '{[':
        try: return json.loads(s)
        except ValueError: pass
    if '\n' not in s: return s
    c = {}; o = {}
    for x in s.split('\n'): k = re.sub(r'\*\*\*|\d[\d,.]*', '9', x)[:160]; c[k] = c.get(k, 0) + 1; o[f'{k} |{c[k]}'] = x          # (a masked number holds its place)
    return o


def triples(V, path='', out=None):
    """[(path, [(the number as printed, its value) per world])] for the numbers that stand in the same place in every world"""
    out = [] if out is None else out; a = V[0]
    if all(isinstance(v, dict) for v in V):
        for k in a:
            if all(k in v for v in V): triples([v[k] for v in V], f'{path}.{k}', out)
    elif all(isinstance(v, list) for v in V):
        if len({len(v) for v in V}) == 1:
            for i in range(len(a)): triples([v[i] for v in V], f'{path}[{i}]', out)
        else:                                                                                                                 # a list that is longer in one world: its parts by their shape
            D = []
            for v in V:
                c = {}; o = {}
                for x in v: k = re.sub(r'\*\*\*|-?\d[\d,.]*', '9', x if isinstance(x, str) else json.dumps(x, ensure_ascii=False))[:160]; c[k] = c.get(k, 0) + 1; o[f'<{k[:70]}|{c[k]}>'] = x
                D.append(o)
            triples(D, path, out)
    elif all(isinstance(v, str) for v in V):
        L = [_lines(v) for v in V] if len(a) > 2 else V
        if all(not isinstance(x, str) for x in L): triples(L, path + '<text>', out)
        else:
            j = [re.search(r'[{\[]"', v) for v in V]                                                                          # a sentence with a JSON text behind it
            if all(j) and len(a) > 200:
                try: X = [json.JSONDecoder().raw_decode(v[m.start():])[0] for v, m in zip(V, j)]
                except ValueError: X = None
                if X is not None: triples(X, path + '<json>', out)
            n = [_nums(v) for v in V]
            if len({len(x) for x in n}) == 1: out += [(path + (f'#{i}' if len(n[0]) > 1 else ''), list(z)) for i, z in enumerate(zip(*n))]
    elif not any(isinstance(v, (dict, list)) for v in V):
        n = [_nums(v) for v in V]
        if all(n) and len({len(x) for x in n}) == 1: out += [(path, list(z)) for z in zip(*n)]
    return out


def split(V, path='', out=None):
    """[(path, [what stands there per world])] for a place that is masked in one world and open in another (None: a world that does not have it). A 0, a yes or no and
    an empty value say nothing"""
    out = [] if out is None else out; H = [v for v in V if v is not None]; all_ = lambda t: len(H) > 1 and all(isinstance(v, t) for v in H); say = lambda x: x != MASK and not isinstance(x, bool) and bool(x) and str(x).strip('0.') != ''
    sh = lambda v: re.sub(r'\*\*\*|\d[\d,.]*', '9', v)
    if all_(dict):
        for k in dict.fromkeys(k for v in H for k in v): split([None if v is None else v.get(k) for v in V], f'{path}.{k}', out)
    elif all_(list):
        if len({len(v) for v in H}) == 1:
            for i in range(len(H[0])): split([None if v is None else v[i] for v in V], f'{path}[{i}]', out)
        else: split([None if v is None else _lines('\n'.join([x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in v] + ['.', '.'])) for v in V], path, out)          # a longer list in one world: its parts by their shape
    elif MASK in H: out += [(path, V)] if any(say(x) for x in H) else []
    elif all_(str):
        L = [None if v is None else _lines(v) for v in V]
        if not any(isinstance(x, str) for x in L): split(L, path + '<text>', out)
        elif len({v.count(MASK) for v in H}) > 1 or any(MASK in v for v in H) and len({sh(v) for v in H}) == 1:
            if len({sh(v) for v in H}) > 1: out.append((path + '#', [v and v[:200] for v in V]))
            else:
                n = [re.findall(r'\*\*\*|\d[\d,.]*', v or '') for v in V]
                for i in range(max(map(len, n))): split([q[i] if q else None for q in n], f'{path}#{i}', out)
    return out


def _follows(x, y, k, tight):
    """is y = x * k, to the digits both are printed with? tight: only for a number of five digits or more, to a few parts in a hundred thousand"""
    (s, u), (w, v) = x, y
    if not u or not v or u == v or 1.2e9 <= abs(u) <= 2.2e9 or 1.2e12 <= abs(u) <= 2.2e12: return False
    step = lambda q: 10. ** -len(q.partition('.')[2]) if 'e' not in q.lower() else 0.; e = .51 * (step(s) * k + step(w))
    if tight: return digits(s) >= 5 and digits(w) >= 5 and abs(v - u * k) <= min(e + 3e-5 * abs(u * k), 3e-4 * abs(u * k))
    return abs(v - u * k) <= min(e + 1.5e-3 * abs(u * k), .02 * abs(u * k))


def followers(W):
    """[(text, path, printed numbers)]: the numbers that follow the factor in every world, or in one of them to five digits. W: what pair_run() wrote, the world of
    factor 1 first. A failure of the list names the text and the path of each"""
    X = [{} for _ in W]
    for x, w in zip(X, W): [unpack(n, b, x) for n, b in w['T'].items()]
    out = []; n = 0
    for name in X[0]:
        if not all(name in x for x in X): continue
        for path, v in triples([_lines(x[name], name) for x in X]):
            n += 1; q = [_follows(v[0], y, w['k'] / W[0]['k'], False) for y, w in zip(v[1:], W[1:])]
            if all(q) or any(_follows(v[0], y, w['k'] / W[0]['k'], True) for y, w in zip(v[1:], W[1:])): out.append((name, path, [a for a, _ in v]))
    return out, n


def sides(W):
    """what the comparison of followers() cannot see (second fix round FIND, S2D-D0): [(text, path, what stands there per world)] for a place that is masked in one world
    and open in another, and {text: the factors of the worlds that have it} for a text that is not in all of them"""
    X = [{} for _ in W]
    for x, w in zip(X, W): [unpack(n, b, x) for n, b in w['T'].items()]
    N = list(dict.fromkeys(n for x in X for n in x)); return [(n, p, v) for n in N for p, v in split([_lines(x[n], n) if n in x else None for x in X])], {n: [w['k'] for x, w in zip(X, W) if n in x] for n in N if not all(n in x for x in X)}


# the reviewed lists of what sides() finds: a pattern for "text path" and why it says nothing about an account. A new name fails the test: read what stands there. When it is
# money of the account, clean it (its field's name, or its file's place in privacy.PUBLIC). SAME instead of a name: about 30,000 places of a world hold a constant of five digits
# or more, and the last sweep takes one whose digits are an amount's in that world, at another place in every run
SAME = object()
ONE_SIDED = ((r'\.(?:(?:core_idx|loss_stop|ctl)\.n|bal_n|usd_carry\.k|_usd_noown\.bal)#?\d*$', 'the number of a balance read (livebot._bal_key), under each name the books keep it: eight random letters and digits of this process, and a counter'),
             (r'(?:app|views)/research\.json |\.views\.research\.', 'the results of the package\'s own research, the same on every computer; the last sweep takes a constant whose digits are those of an amount'),
             (r'\.(?:price|bid|ask|avg|px)$|/journal\.csv .*\tarr=.*#\d+$', 'the exchange\'s price at the moment of an order, another moment in each world: open by its name (KNOWN_LIMITS says so), and taken by the last sweep when its digits are those of an amount'),
             (r'(?:api_hist28|api_measure)(?:\.json )?\.table\[\d+\]\.minutes$', 'how many minutes the public price history of a table has (14 days are 20,160); masked in two worlds of three it is no SAME'),
             (r'\.id#?$', 'the random id of a waiting request when all its twelve letters are digits (one in 280): it is masked as a number, the others leave as a short name'),
             (r'\.(?:bytes|(?:min_|disk_)?free_mb|port)$', 'a figure of the computer itself: the size of a file, the free memory and disk; the same chance'),
             (SAME, 'one and the same number of five digits or more is open in every other world: money of the account is never the same at 1, 1.37 and 0.31 times the size'))
ONLY_SOME = ((r'[/!]state/(?:walk_cache\.json|harvest_params\.json|pinned_rate\.csv)$', 'written while V7 is computed on the price history: only the first world of a kind computes it, the others read its result (market())'),)


def unlisted(S, N, W):
    """the results of sides() that no list explains. A number that is open in two worlds and follows the factor there fails under any name"""
    def look(v):
        q = [(w['k'], _nums(x)) for x, w in zip(v, W) if x is not None and x != MASK]; m = [(k, n[0]) for k, n in q if len(n) == 1]
        return any(_follows(m[i][1], m[j][1], m[j][0] / m[i][0], False) for i in range(len(m)) for j in range(i + 1, len(m))), len(m) == len(q) == len(W) - 1 and len({n[1] for _, n in m}) == 1 and digits(m[0][1][0]) >= 5
    def why(x): moves, same = look(x[2]); return None if moves else next((r for p, r in ONE_SIDED if (same if p is SAME else re.search(p, f'{x[0]} {x[1]}'))), None)
    return [x for x in S if why(x) is None], {n: k for n, k in N.items() if not any(re.search(p, n) for p, _ in ONLY_SOME)}


def allowed(f):
    """the only number that may follow: the account's value now in the supervisor's file, as the file itself and inside the supervisor's messages"""
    return f[0] in ('dossier', 'supervisor') and re.search(r'(?:^|[.>])capital\.equity(?:#\d+)?$', f[1])


def pair(*a, **k):
    """worlds(), and once more when a new day (UTC) began while they were built: the files and the records of a day bear its date, so a world from before midnight and one
    from after it do not hold the same ones (V0.11 integration)"""
    d = time.time() // 86400; R = worlds(*a, **k); return R if time.time() // 86400 == d else worlds(*a, **k)


def worlds(kinds=('two', 'small'), jobs=2, keep=None, tree=None):
    """{kind: followers, numbers compared, what is masked or missing in some of the worlds, failures, seconds}: every world in a process of its own, `jobs` at a time"""
    import pickle, shutil, subprocess, tempfile
    d = keep or tempfile.mkdtemp(prefix='s2dpair_'); os.makedirs(d, exist_ok=True); t0 = float(int(time.time()))
    me = os.path.join(tree or HERE, 's2d_marked.py'); Q = [(k, f, f'{d}/{k}_{f}.pkl', f'{d}/{k}.market') for f in FACTORS for k in kinds]; R = []; bad = []
    def home(x): p = os.path.join(d, 'world_' + 'abc'[FACTORS.index(x[1])] + '_' + x[0]); os.makedirs(p, exist_ok=True); return p          # a folder of its own: the bot looks for other installs beside it, and must not find the other worlds
    while Q or R:
        for x in [x for x in R if x[1].poll() is not None]:
            R.remove(x)
            if x[1].returncode: bad.append(f'{x[0][:2]}: exit {x[1].returncode} ' + open(x[0][2] + '.log', encoding='utf-8', errors='replace').read()[-600:])
        while Q and len(R) < jobs and not (Q[0][1] != 1. and not os.path.exists(Q[0][3])):                                       # the first world of a kind makes the price history of the others
            x = Q.pop(0); R.append((x, subprocess.Popen([sys.executable, me, '--pair', x[0], repr(x[1]), repr(t0), x[2], x[3]], stdout=open(x[2] + '.log', 'w'), stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=home(x)))))
        if not R and Q: bad.append('no price history'); break
        time.sleep(.2)
    out = {}
    for k in kinds:
        W = [pickle.load(open(f'{d}/{k}_{f}.pkl', 'rb')) for f in FACTORS if os.path.exists(f'{d}/{k}_{f}.pkl')]
        F, n = followers(W) if len(W) == len(FACTORS) else ([], 0); one, some = sides(W); u = unlisted(one, some, W); out[k] = dict(followers=F, numbers=n, one=one, some=some, one_new=u[0], some_new=u[1], err=bad + [f"{w['k']}: {e}" for w in W for e in dict.fromkeys(w['err'])], outside=sorted({o for w in W for o in w['out']}), s=[w['s'] for w in W], cpu=[w['cpu'] for w in W], W=W)
    if not keep: shutil.rmtree(d, ignore_errors=True)
    return out


if __name__ == '__main__':
    if sys.argv[1:2] == ['--pair']: a_ = sys.argv[2:]; os.environ.update(BOT_NO_CONTINUE='1', BOT_HALT_MODE='stop'); pair_run(a_[0], float(a_[1]), float(a_[2]), a_[3], a_[4]); sys.stdout.flush(); os._exit(0)
    os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none', BOT_HALT_MODE='stop'); t_ = time.time(); A_ = sys.argv[1:]
    E, h, b, sim, x = world(); srv = serve(E); play(E, h, b, sim, x); marks = dict(M, **derived(E, h)); print('marks', len(marks), round(time.time() - t_, 1), 's')
    E.conf.setdefault('enforce', {})['privacy'] = 'off' if '--raw' in A_ else E.conf.get('enforce', {}).get('privacy', 'on')
    if '--nosweep' in A_: E.PRVM.Sweep.text = lambda self, rel, t: t          # the rules alone, without the safety net
    t_ = time.time(); T = outgoing(E, h); print('built', len(T), 'texts', round(sum(map(len, T.values())) / 1e6, 2), 'MB', round(time.time() - t_, 1), 's'); H = hits(T, marks)
    print('failed', [(k, v[:200]) for k, v in T.items() if k.endswith('!failed')])
    if A_ and A_[0][:2] != '--': json.dump(dict(marks=marks, hits=H, texts=T if '--texts' in A_ else None), open(A_[0], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('outside', len(OUT), sorted(set(OUT))[:8]); print('HITS', len(H), 'marks seen', len({a[1] for a in H}), 'files', len({a[0] for a in H})); os._exit(0)
