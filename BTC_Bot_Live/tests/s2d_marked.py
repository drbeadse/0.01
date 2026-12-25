"""V0.11 stage 2, batch S2D, second fix round: marked money (not a test itself; tests/test_v011_s2d_fix2.py runs it).

world()      the real engine in a throwaway folder, with three accounts in real money on a simulated exchange: the main spot account, a second one and a
             margin account. Every amount in them is a made-up number that stands nowhere else: the balances, the core, the harvest's lots and cash, a swing, a
             lab sleeve, the sleeve controllers (eq0, pos, hist), transfers and fills, a factory experiment, a loss stop, orders, pushes;
outgoing()   everything that leaves the computer, built by the engine itself and its own server, and unpacked: the export for Claude, the system snapshot, the
             weekly copy, the diagnostics file, what the AI supervisor's tools return, its file and what goes to the AI brain;
hits()       every place where a seeded amount, or one that the bot derived from it (its dollar value, a sum, an equity, a result), stands in
             any printed form: 0 to 8 decimals, rounded or cut, with commas, as an exponent, with a unit or a name glued to it.
Synthetic numbers only: no internet, no keys, no orders."""
import bisect, gzip, io, json, os, re, shutil, sys, threading, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
PX = 88123.5
# made-up amounts (nobody's): eight digits or more, so that a printed form is not a market number by chance
M = dict(usd=27182.8137, core=.31234567, hv1=.12345678, hv2=.07654329, hv_cost1=10741.3183, hv_cost2=6693.4271, hv_cash=1618.0339, hv_budget=19337.4181, swing=.06412096, lab=.05773502, manual=.01936491, exp_budget=7389.0561,
         exp_start=71457.1289, exp_eq=98217.3461, exp_lost=413.6187, dep=4242.6407, wd=1732.0508, tr1=.02236068, tr2=.03316625, start=90453.2719, flows=2510.5899, cut=.00893147, ls_pnl=-271.8317, ls_dd=618.0341, day_pnl=-141.4217, hist1=223.6068, hist2=-331.6625,
         usd2=13591.4159, core2=.20710678, start2=55128.9117, m_dep=8414.7098, m_start=8660.2541, m_day=8775.8256, m_pos=.04531927, m_real=173.2051, m_paper=966.0917, glide=1234.5678, glide2=3419.2837, fill=.12399331, push=.23606797)
M.update(btc=round(sum(M[k] for k in ('core', 'hv1', 'hv2', 'swing', 'lab', 'manual')), 8), btc2=M['core2'])


def digits(s): return len(re.sub(r'\D', '', s).lstrip('0'))


def forms(v, least=5):
    """the printed forms of an amount, as numbers without their sign: rounded and cut at 0 to 8 decimals, with at least `least` significant digits"""
    import decimal
    a = abs(decimal.Decimal(repr(float(v)))); out = set()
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
    todo = dict(export=lambda: get('/api/tools/export'), snapshot=lambda: get('/api/tools/unified'), weekly=weekly, diagnostics=lambda: get('/api/diagnostics'), dossier=lambda: J(E.aisuper_dossier()), problems=lambda: J(E.log_new_problems()), brain=lambda: J(E.ai_ctx()), relay=lambda: get('/api/aibrain/relay'),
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


if __name__ == '__main__':
    os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none', BOT_HALT_MODE='stop'); t_ = time.time(); A_ = sys.argv[1:]
    E, h, b, sim, x = world(); srv = serve(E); play(E, h, b, sim, x); marks = dict(M, **derived(E, h)); print('marks', len(marks), round(time.time() - t_, 1), 's')
    E.conf.setdefault('enforce', {})['privacy'] = 'off' if '--raw' in A_ else E.conf.get('enforce', {}).get('privacy', 'on')
    if '--nosweep' in A_: E.PRVM.Sweep.text = lambda self, rel, t: t          # the rules alone, without the safety net
    t_ = time.time(); T = outgoing(E, h); print('built', len(T), 'texts', round(sum(map(len, T.values())) / 1e6, 2), 'MB', round(time.time() - t_, 1), 's'); H = hits(T, marks)
    print('failed', [(k, v[:200]) for k, v in T.items() if k.endswith('!failed')])
    if A_ and A_[0][:2] != '--': json.dump(dict(marks=marks, hits=H, texts=T if '--texts' in A_ else None), open(A_[0], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('outside', len(OUT), sorted(set(OUT))[:8]); print('HITS', len(H), 'marks seen', len({a[1] for a in H}), 'files', len({a[0] for a in H})); os._exit(0)
