"""V0.11 stage 2, the fix round of batch S2C (B4): one part for each finding of its check. The executor itself (LiveBot on its own RealVenue) against the
in-process CEX.IO of s2c_scen.py on a simulated clock, and the engine's own plan builder in a throwaway folder. No internet, no keys, no real orders;
synthetic prices only (no stored market data is read).

Each section stands alone. R = the send path, W = the chances that only waited, S = the stop of a sleeve, X = the experiment and the envelope, G = the
approvals, P = the preview of a stop, T = what the page and the documents say, H = the crash harness."""
import os, sys, json, time, random, traceback, collections
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'; os.environ['BOT_HALT_MODE'] = 'warn'
os.fsync = lambda fd: None                                             # thousands of state writes; the durability itself is stage 0's test
import s2c_scen as SC
FAILED = []


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def blocks(b, code=None):
    out = []; d = f'{b.dir}/blocks'
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(f'{d}/{f}', encoding='utf-8') if x.strip()]
    return [r for r in out if code is None or r['code'] == code]


def lone(sleeve='lab', btc=.5, seed=3, enforce=None, safety=None, cfg=None, manual=0., usd=100000.):
    """a real-money executor with no sleeve of its own running: the test makes the chases"""
    LB, sim, x = SC.world(seed, flat=True, btc=btc + manual, usd=usd)
    b = SC.bot(LB, sim, x, cfg=dict(dict(chase_max_hours=1., chase_minutes=15), **(cfg or {})), enforce=enforce, safety=dict(dict(kill_switch=False), **(safety or {})))
    b.st['core']['btc'] = btc if sleeve == 'core' else 0.; b.st['lab']['lot'] = btc if sleeve == 'lab' else 0.
    if manual: b.st['manual'].update(lot=manual, keep=manual)
    b.save(); SC.step(b, sim); return LB, sim, x, b


def sent(x, side=None, pre=None, since=0.): return [o for o in x.orders_ if (side is None or o['side'] == side) and (pre is None or o['cid'].startswith(pre)) and o['t'] >= since]
def tt(t): return time.strftime('%Y-%m-%d %H:%M', time.gmtime(t))


# ================================================================ R1. an exit is never held for good: BTC of the owner's own lot that was withdrawn (issue 1)
def r_withdrawn():
    def go(out, sleeve='core', first='lost', enforce=None):
        """books: the sleeve 0.15, the owner's own 0.2; he withdrew `out` of his. V7 goes to 0% (or the sleeve sells) and the first request is lost"""
        LB, sim, x, b = lone(sleeve, btc=.15, manual=.2, enforce=enforce)
        for _ in range(12): SC.step(b, sim)
        x.btc -= out
        for _ in range(60): SC.step(b, sim, dt=30.)
        n0 = len(x.orders_); x.next_send = [first] if first else []; t0 = sim.t; b._new_chase(sleeve, 'sell', .15, urgent=True); at = None
        for _ in range(120):
            SC.step(b, sim); got = sum(o['true'] for o in x.orders_[n0:] if o['side'] == 'SELL')
            if got > .15 - 1e-9 and at is None: at = sim.t - t0
        return dict(at=at, sold=round(sum(o['true'] for o in x.orders_[n0:]), 8), left=round(x.btc, 8), lot=b.st['manual']['lot'], n=len(x.orders_) - n0, why=sorted({h['kind'] for h in b.st['halts']}))
    T = {(s, o): go(o, s) for s in ('core', 'lab') for o in (.2, .1, 0.)}
    check('R1a. the owner withdrew all of his own 0.2 BTC, half of it, or nothing, while the books still hold it (halt mode warn), and the first request of a sale of 0.15 is lost: the whole 0.15 is sold in under three minutes in every case, by the core and by the lab',
          all(v['at'] is not None and v['at'] <= 180 and v['sold'] == .15 for v in T.values()), T)
    check('R1b. what is still his stays: 0, 0.1 and 0.2 BTC are left at the exchange, and the books\' lot is not changed by the sale', all(abs(v['left'] - (.2 - o)) < 1e-9 and v['lot'] == .2 for (s, o), v in T.items()), T)
    # a part of his was withdrawn and the rest of it is there: the sleeve's sale leaves that rest
    LB, sim, x, b = lone('lab', btc=.15, manual=.2); x.btc -= .05
    for _ in range(60): SC.step(b, sim, dt=30.)
    n0 = len(x.orders_); x.next_send = ['lost']; b._new_chase('lab', 'sell', .15, urgent=True); m = []
    for _ in range(40): SC.step(b, sim); m.append(round(x.btc, 8))
    check('R1c. BTC that is missing is taken from the owner\'s lot first (as when a deposit basis is rebuilt): of 0.3 at the exchange the lab sells its 0.15 and 0.15 of his stay; no sale of it is sent twice', min(m) == .15 and round(sum(o['true'] for o in x.orders_[n0:]), 8) == .15, (min(m), [(o['qty'], o['true']) for o in x.orders_[n0:]]))
    # half of his was withdrawn; the lab's sale fills in full while it is cancelled, and the exchange shows that fill only 25 s later
    LB, sim, x, b = lone('lab', btc=.15, manual=.2); x.btc -= .1
    for _ in range(60): SC.step(b, sim, dt=30.)
    n0 = len(x.orders_); b._new_chase('lab', 'sell', .15); SC.step(b, sim); o = x.orders_[-1]; x._fill(o, o['qty'], float(o['price']), record=False); x.late.append((sim.t + 25., o, o['qty'])); b._cancel(b.st['orders'][o['cid']], why='test'); SC.step(b, sim)
    b._new_chase('lab', 'sell', .15, urgent=True); m = []
    for _ in range(20): SC.step(b, sim); m.append(round(x.btc, 8))
    check('R1e. half of his withdrawn, and a sale that filled in full while it was cancelled (the exchange shows the fill 25 s later): the next sale of the lab does not take the 0.1 BTC of his that is still there', min(m) == .1 and b.st['lab']['lot'] < 1e-9 and round(sum(o['true'] for o in x.orders_[n0:]), 8) == .15, (min(m), b.st['lab'], [(o['qty'], o['true']) for o in x.orders_[n0:]]))
    # an ended sale with a rest that nobody can read again: the next sale waits ten minutes at most
    LB, sim, x, b = lone('lab', btc=.15, manual=.2); x.btc -= .2; r = b._place('lab', 'sell', .15, sim.mid() * 1.05, 'Limit', 'GTC'); SC.step(b, sim); x.by_cid[r['cid']][0]['status'] = 'CANCELLED'; SC.step(b, sim); x.hide[r['cid']] = sim.t + 9e9; t0 = sim.t; b._new_chase('lab', 'sell', .15, urgent=True); at = None
    for _ in range(100):
        SC.step(b, sim)
        if at is None and sum(o['true'] for o in x.orders_) > .15 - 1e-9: at = sim.t - t0
    check('R1d. the same after an earlier sale that ended with a rest and is not found again: the whole sale is out within ten minutes', at is not None and at <= 700, at)


# ================================================================ R2. a mark that says "done" is written only after the booking (issue 3)
def r_booked():
    def bad_books(b, n):
        a0 = b._apply_fill; k = [n]
        def f(*a, **kw):
            r = a0(*a, **kw)
            if k[0] > 0: k[0] -= 1; raise OSError(28, 'injected: the disk is full')
            return r
        b._apply_fill = f; return k
    def ended(n, fail_at='settle'):
        """a lab sale of 0.01 cancelled at the exchange that had filled just before; its record says so 20 s later, and the booking of that fill fails n times"""
        LB, sim, x, b = lone('lab'); r = b._place('lab', 'sell', .01, 60000., 'Limit', 'GTC'); SC.step(b, sim); o = x.by_cid[r['cid']][0]; o['status'] = 'CANCELLED'; x._fill(o, .01, 60000., record=False); o['status'] = 'CANCELLED'; t0 = sim.t; k = bad_books(b, n)
        for _ in range(30):
            if sim.t >= t0 + 20 and not o['filled']: o['filled'] = .01; o['quote'] = 600.
            SC.step(b, sim)
        rec = b.st['orders'].get(r['cid']) or {}; return dict(gap=round(x.btc - b._books_btc(), 9), left=k[0], ev_q=rec.get('ev_q'), settled=rec.get('settled'), sold=round(sum(q['true'] for q in x.orders_), 8))
    A = {n: ended(n) for n in (0, 1, 3)}
    check('R2a. a sale that had filled just before its cancel, and the booking of the fill fails (0, 1 and 3 times: the disk is full): it is read again and booked, the books equal the exchange, the order is settled only then', all(v['gap'] == 0. and v['left'] == 0 and v['settled'] and not v['ev_q'] and v['sold'] == .01 for v in A.values()), A)
    def lost(side, n):
        LB, sim, x, b = lone('lab'); x.next_send = ['noanswer']; k = b._new_chase('lab', side, .01, urgent=True); SC.step(b, sim); o = x.orders_[-1]; x.hide[o['cid']] = sim.t + 1000; t0 = sim.t; f = bad_books(b, n); at = None
        for _ in range(220):
            SC.step(b, sim); r = b.st['orders'].get(o['cid']) or {}
            if at is None and float(r.get('filled') or 0) > 0: at = sim.t - t0
        return dict(gap=round(x.btc - b._books_btc(), 9), at=at, traded=round(sum(q['true'] for q in x.orders_ if q['side'] == side.upper()), 8), left=f[0])
    B = {(s_, n): lost(s_, n) for s_ in ('buy',) for n in (0, 1, 2)}
    check('R2b. a lost buy that is found after 1,000 seconds, and its booking fails once or twice: booked by one of the next steps (it was the next hourly read), and bought once', all(v['gap'] == 0. and v['at'] and v['at'] <= 1400 and v['traded'] == .01 and v['left'] == 0 for v in B.values()), B)
    # the run before wrote the fill to journal.csv and ended before its books were saved; the booking of the fill now fails once
    import csv
    LB, sim, x, b = lone('lab'); r = b._place('lab', 'sell', .01, 60000., 'Limit', 'GTC'); SC.step(b, sim); b.save(); st = open(f'{b.dir}/state.json', 'rb').read(); o = x.by_cid[r['cid']][0]; x._fill(o, .01, 60000.)
    for _ in range(3): SC.step(b, sim)
    open(f'{b.dir}/state.json', 'wb').write(st); sim.advance(30); b = SC.bot(LB, sim, x, home=b.home, safety=dict(kill_switch=False)); k = bad_books(b, 1)
    for _ in range(12): SC.step(b, sim)
    J = [q for q in csv.DictReader(open(f'{b.dir}/journal.csv', encoding='utf-8')) if q['kind'] == 'fill' and q['cid'] == r['cid']]; rec = b.st['orders'].get(r['cid']) or {}
    check('R2d. a fill the run before wrote to the journal but not to its books, and whose booking fails once now: in the books, and one line in the journal', k[0] == 0 and abs(b.st['lab']['lot'] - .49) < 1e-9 and round(sum(abs(float(q['qty'])) for q in J), 8) == .01, (k, b.st['lab'], J, rec.get('filled')))
    # the same in the crash harness: the booking of an event fails in a third of the cases, mixed with late and lost fills; one, two and three sleeves
    MIX = [{}, dict(p_late=.3), dict(p_noanswer=.3, lag_s=45.), dict(p_late=.3, p_noanswer=.3, lag_s=45., transit=(0., 29.), p_stale=.2)]; bad = []; n = f = 0; W = list(SC.DEDUP)
    for sd in [90017, 90054] + list(range(90100, 90124)):
        cls = (SC.Run, SC.Pair, SC.Trio)[sd % 3]; w = W[(sd // 3) % 4]; r = cls(SC.make_schedule(sd), SC.DEDUP[w], fast=True, p_book=.35, **MIX[(sd // 12) % 4]).run(); n += 1; f += r.get('book_faults', 0)
        if isbad(r): bad.append((cls.__name__, sd, w, {k: r[k] for k in ('dup_excess', 'sell_excess', 'orphans', 'unknown', 'done', 'gap')}))
    check(f'R2c. a sample of the crash harness with bookings that fail ({n} runs, {f} failed bookings; the core, the lab and the ladder; four windows): nothing twice, no orphan, the books equal the exchange', not bad and f >= 40, bad[:4])


def isbad(r): return bool(r['dup'] or r['orphans'] or r['unknown'] or not r['done'] or abs(r['gap']) > 1e-7 or r['sell_excess'] > 1e-7)


def r_older():
    """an answer about another order that is older than the balance (found by the long run with failed bookings: Trio 90761)"""
    def run(stale, undone=False, filled=True, n=14, opn=True):
        LB, sim, x = SC.world(3, flat=True, btc=.7, usd=100000.); kw = dict(cfg=dict(chase_max_hours=1., chase_minutes=15), safety=dict(kill_switch=False))
        b = SC.bot(LB, sim, x, **kw); b.st['manual'].update(lot=.2, keep=.2); b.st['core']['btc'] = .3; b.st['lab']['lot'] = .2; b.save()
        for _ in range(20): SC.step(b, sim)
        b._new_chase('core', 'buy', .003); b._new_chase('lab', 'sell', .001); SC.step(b, sim); B, S = x.orders_; B['exp'] = None if opn else B['exp']; snap = dict(B)
        x._fill(S, S['qty'], float(S['price']))
        if undone: x.btc += S['qty']
        if filled: x._fill(B, B['qty'], float(B['price']))
        sim.advance(3 * 86400); b = SC.bot(LB, sim, x, home=b.home, **kw); t0 = sim.t; f0 = x.orders; at = {}
        def orders(*a, **k):
            if k.get('client_id') == B['cid'] and sim.t < t0 + stale:
                now = dict(B); B.clear(); B.update(snap)
                try: return f0(*a, **k)
                finally: B.clear(); B.update(now)
            return f0(*a, **k)
        x.orders = orders
        for i in range(n):
            SC.step(b, sim); r = b.st['orders'].get(S['cid']) or {}
            if r.get('final') and 't' not in at: at['t'] = round(sim.t - t0)
        return dict(sold=len(sent(x, 'SELL')), bought=len(sent(x, 'BUY')), lab=round(b.st['lab']['lot'], 8), core=round(b.st['core']['btc'], 8), gap=round(x.btc - b._books_btc(), 8), refused=sum('מילוי ישן' in e['text'] for e in b.st['events'])), at.get('t'), [sum(w in e['text'] and S['cid'] in e['text'] for e in b.st['events']) for w in ('רק הרישום ממתין', 'היתרה לא אישרה אותו')]
    r = [run(35., opn=o)[0] for o in (True, False)]; check("R4a. after three days off the lab's sale and the core's buy had both filled, and for 35 s the exchange's answer about the buy is older than its balance (still open, or expired, with nothing filled): the sale waits, both are booked and neither is sent again", all(z == dict(sold=1, bought=1, lab=.199, core=.303, gap=0., refused=0) for z in r), r)
    # V0.11 last checks, second fix round (the owner's decision on FINA-R1): only the booking waits; it ends by the exchange's own word about the order, not by leaving the fill out (until then: refused after a minute or two, and sent again)
    r, t, w = run(0., undone=True, filled=False); r2, t2, w2 = run(0., undone=True, filled=False, n=200); check("R4b. the buy is really still open and the sale's BTC is still there (another copy of the bot bought it back): the sale is over at once and only its booking waits; after thirty minutes, not for good, it is booked by what the exchange says of the order, with a message that the balance did not confirm it. It is never sent again", t == t2 and t <= 20 and r['sold'] == r2['sold'] == 1 and r['refused'] == r2['refused'] == 0 and r['lab'] == .2 and w == [1, 0] and r2['lab'] == .199 and w2 == [1, 1] and abs(r2['gap'] - .001) < 1e-8, (r, t, w, r2, t2, w2))


# ================================================================ R3. the reads of ended orders leave the key's points to the exits (issue 10)
def r_points():
    def go(n_end, enforce=None, safety=None):
        LB, sim, x, b = lone('lab', enforce=enforce, safety=safety); ids = [b._place('lab', 'sell', .0005, 60000. + i, 'Limit', 'GTC')['cid'] for i in range(n_end)]; SC.step(b, sim)
        for c in ids: x.by_cid[c][0]['status'] = 'CANCELLED'
        SC.step(b, sim); x.points = 200.; x.pt_t = sim.t
        for c in ids: x.hide[c] = sim.t + 900                                  # the archive does not answer about them for a quarter of an hour
        t0 = sim.t; W = []; c0 = x.calls; ask = {}; f0 = x.orders
        def orders(*a, **k):
            if k.get('client_id') in ids: ask.setdefault(k['client_id'], [t0]).append(sim.t)
            return f0(*a, **k)
        x.orders = orders
        for i in range(60):
            if i in (12, 24, 36): b._new_chase('lab', 'sell', .01, urgent=True); W.append([sim.t, None])
            SC.step(b, sim); S = [o['t'] for o in x.orders_ if o['qty'] == .01]
            for j, q in enumerate(W):
                if q[1] is None and len(S) > j: q[1] = S[j] - q[0]
        return dict(wait=[None if q[1] is None else round(q[1], 1) for q in W], blocked=x.pt_wait, refused=x.pt_refused, low=round(x.pt_low), took=round(sim.t - t0), calls=round((x.calls - c0) / 10., 1), asked=[len(ask), round(max((q - p for L in ask.values() for p, q in zip(L, L[1:] + [sim.t])), default=0.))])
    A = {n: go(n) for n in (2, 4, 8, 16)}
    check('R3a. 2 to 16 ended orders whose last read is not answered, with the key\'s real budget (200 points a minute, 5 a read, a call waits up to 20 s): an exit goes out in the step it was asked in, no call ever waits for points, and a third of the budget stays free at the worst moment',
          all(all(q is not None and q <= 10.5 for q in v['wait']) and v['blocked'] == 0 and v['refused'] == 0 and v['low'] >= 66 for v in A.values()), A)
    check('R3e. what does not fit into a minute waits its turn, the one asked longest ago first: over the ten minutes none of the 16 orders goes unread for more than five', A[16]['asked'][0] == 16 and A[16]['asked'][1] <= 300, A[16])
    # the reads grow rarer
    LB, sim, x, b = lone('lab'); r = b._place('lab', 'sell', .0005, 60000., 'Limit', 'GTC'); SC.step(b, sim); x.by_cid[r['cid']][0]['status'] = 'CANCELLED'; SC.step(b, sim); x.hide[r['cid']] = sim.t + 9e9; t0 = sim.t; T = []; k0 = 0
    for _ in range(360):
        SC.step(b, sim); k = int((b.st['orders'].get(r['cid']) or {}).get('settle_n') or 0)
        if k != k0: T.append(sim.t - t0); k0 = k
    G = [b_ - a for a, b_ in zip(T, T[1:])]; check('R3b. the read of an ended order that is never found grows rarer: twice within a minute, once a minute, and every five minutes after thirty', len([t for t in T if t <= 100]) <= 4 and 28 <= len(T) <= 50 and max(G[-3:]) >= 290 and G == sorted(G), (len(T), T[:6], G[-4:]))
    MIX = [dict(p_late=.3), dict(p_noanswer=.3, lag_s=45.), dict(p_late=.3, p_noanswer=.3, lag_s=45., transit=(0., 29.), p_stale=.2)]; bad = []; mx = 0.; n = 0; W = list(SC.DEDUP)
    for sd in range(92000, 92018):
        cls = (SC.Run, SC.Pair, SC.Trio)[sd % 3]; r = cls(SC.make_schedule(sd), SC.DEDUP[W[(sd // 3) % 4]], fast=True, points=True, **MIX[(sd // 6) % 3]).run(); n += 1; mx = max(mx, r['exit_wait'])
        if isbad(r) or r['exit_refused']: bad.append((cls.__name__, sd, {k: r[k] for k in ('dup_excess', 'sell_excess', 'orphans', 'unknown', 'done', 'gap', 'exit_refused')}))
    check(f'R3c. a sample of the crash harness with the key\'s real budget ({n} runs): none bad, and no exit waited for points (the longest wait {mx:g} s)', not bad and mx == 0., (bad[:3], mx))
    import policy as POL
    try: v = POL.param('send.lookup_points', {}); lo = POL.param('send.lookup_points', dict(params={'send.lookup_points': 1.})); hi = POL.param('send.lookup_points', dict(params={'send.lookup_points': 900.}))
    except Exception as e: v = lo = hi = repr(e)
    check('R3d. the share of a minute that lookups may use is a parameter of the registry: a third of the 200 points, never under 20 and never over 150', v == 66. and not isinstance(lo, str) and 20 <= lo and hi <= 150, (v, lo, hi))


# ================================================================ H. the harness: BTC of the owner's that was withdrawn, as a start state
def h_withdrawn():
    MIX = [{}, dict(p_late=.3), dict(p_noanswer=.3, lag_s=45.), dict(p_late=.3, p_noanswer=.3, lag_s=45., transit=(0., 29.), p_stale=.2)]; bad = []; n = 0; W = list(SC.DEDUP)
    for sd in range(91000, 91024):
        cls = (SC.Run, SC.Pair, SC.Trio)[sd % 3]; w = W[(sd // 3) % 4]; r = cls(SC.make_schedule(sd), SC.DEDUP[w], fast=True, gone=.2 if sd % 2 else .1, **MIX[(sd // 6) % 4]).run(); n += 1
        if isbad(r): bad.append((cls.__name__, sd, w, {k: r[k] for k in ('dup_excess', 'sell_excess', 'orphans', 'unknown', 'done', 'gap')}))
    check(f'H1. the crash schedules when the books still hold BTC of the owner that he withdrew, all of it or half ({n} runs): nothing twice, every leg finished, the bot\'s own books equal its own BTC', not bad, bad[:4])


def h_long():
    """tests/s2c_long.py, the long run that is repeated for every version (issue 12)"""
    import subprocess, tempfile, shutil
    d = tempfile.mkdtemp(); run = lambda *a: subprocess.run([sys.executable, '-X', 'utf8', os.path.join(here, 's2c_long.py'), *a], capture_output=True, text=True, encoding='utf-8', timeout=300)
    try:
        a = run('run', f'{d}/r', '--each', '2', '--jobs', '2', '--arms', 'book3,points3', '--app', APP); b = run('run', f'{d}/r', '--each', '2', '--arms', 'book3,points3', '--app', APP); os.makedirs(f'{d}/x'); shutil.copy(f'{d}/r/code.json', f'{d}/x/code.json'); c = json.load(open(f'{d}/x/code.json')); c['app/livebot.py'] = 'other'; json.dump(c, open(f'{d}/x/code.json', 'w')); e = run('run', f'{d}/x', '--each', '2', '--app', APP)
        ok = a.returncode == 0 and '2 pieces to run' in a.stdout and '4 runs, 4 schedules, 0 bad' in a.stdout and b.returncode == 0 and '0 pieces to run' in b.stdout and e.returncode != 0 and 'other code' in e.stderr
        check('H2. the long run as a program: two arms of two schedules each, none bad; started again it runs nothing twice; a folder made with other code is refused', ok, (a.stdout[-600:], a.stderr[-300:], b.stdout[:80], e.stderr[-200:]))
    finally: shutil.rmtree(d, ignore_errors=True)


# ================================================================ S. the stop of a sleeve
TIMEOUT = lambda x: x.CX.CexError('get_my_orders: timeout', action='get_my_orders', retry=True)


def s_hold():
    """issue 11: the longest an exit of a stopped sleeve waits"""
    def go(urgent, down=1200.):
        LB, sim, x, b = lone('lab'); o = b._place('lab', 'sell', .001, 60000., 'Limit', 'GTC'); SC.step(b, sim); c0 = x.cancel
        def nocancel(cid, oid=None): raise x.CX.CexError('do_cancel_my_order: timeout', action='do_cancel_my_order', retry=True)
        x.cancel = nocancel; b.stop_sleeve('lab'); t0 = sim.t; b._new_chase('lab', 'sell', .02, urgent=urgent); at = None
        for _ in range(int(down // 10)):
            SC.step(b, sim)
            if at is None and [q for q in x.orders_ if q['qty'] == .02]: at = sim.t - t0
        x.cancel = c0
        for _ in range(6): SC.step(b, sim)
        return at, b._ctl('lab').get('stopping'), round(b.st['lab']['lot'], 6), b.st['ctl']['sl']['lab']['state']
    u, n = go(True), go(False)
    check('S1. a stop whose cancels time out for 20 minutes: an urgent exit of the sleeve goes out in the next step and any other after 120 seconds at most (send.n_unknown_exit_s; it was ten minutes for both); the stop then finishes by itself', u[0] is not None and u[0] <= 20 and n[0] is not None and 100 <= n[0] <= 140 and not u[1] and not n[1] and u[3] == n[3] == 'HALTED', (u, n))


def harvest_world(budget=300., cfg=None, safety=None, enforce=None, tgt=0., core=True, p0=70000.):
    LB, sim, x = SC.world(9, flat=True, btc=0., usd=1000., p0=p0); b = SC.bot(LB, sim, x, cfg=dict(dict(sleeves=dict(core=core, bid=False, swing=False, lab=False), chase_max_hours=.1), **(cfg or {})), safety=safety, enforce=enforce); b.st['core'].update(btc=0.); SC.ladder(b, sim, budget=budget); b.save()
    S = dict(t=tgt, day='d1'); P = lambda: dict(twin=SC.twin(S['t'], S['day'], sim), harvest=dict(SC.HV_PLAN)); go = lambda n, dt=10.: [SC.step(b, sim, dt=dt, plan=P()) for _ in range(n)]
    go(4)
    for _ in range(60):
        if b.st['harvest']['real']['lots']: break
        sim.shift(-60); go(3)
    assert b.st['harvest']['real']['lots']; go(3); return LB, sim, x, b, S, go


def s_loop():
    """issue 14: the call for the open orders is down for some minutes while a stop is under way; then the core has a new decision"""
    def go(down, lim, halt):
        os.environ['BOT_HALT_MODE'] = halt; pages = []
        try:
            LB, sim, x, b, S, run = harvest_world(cfg=dict(params={'send.n_unknown_exit_s': float(lim)}), safety=dict(kill_switch=True)); b.halt_mode_ = halt
            class N:
                def __call__(s, t): pages.append(str(t))
                def critical(s, k, t): pages.append(f'CRITICAL {k} {t}')
            b.notify = N(); o0 = x.orders; dn = [down > 0]
            def orders(account, archived=False, client_id=None, **k):
                if dn[0] and not archived and not client_id: x.settle(); raise TIMEOUT(x)
                return o0(account, archived=archived, client_id=client_id, **k)
            x.orders = orders; c0 = x.cancel; Q = []; st0 = x.settle              # a cancel is accepted at once and takes effect three seconds later: the list of this step still shows the order

            def settle():
                for q in [q for q in Q if q[0] <= sim.t]: Q.remove(q); c0(q[1])
                return st0()

            def cancel(cid, oid=None): x._call('do_cancel_my_order'); Q.append((sim.t + 3., cid)); return {}
            x.cancel = cancel; x.settle = settle; t = sim.t; b.stop_sleeve('harvest'); fin = None
            for i in range(down * 6): run(1)
            dn[0] = False; ans = sim.t
            for i in range((20 - down) * 6):
                run(1)
                if fin is None and not b._ctl('harvest').get('stopping'): fin = i + 1
            if fin is None and not b._ctl('harvest').get('stopping'): fin = 0
            S.update(t=.5, day='d2'); t1 = sim.t; run(360); hs = sent(x, 'SELL', 'blha', t + 1); cb = [o for o in sent(x, 'BUY', 'blco', t1) if o['true'] > 0]
            return dict(steps=fin, sells=len(hs), halts=[h['kind'] for h in b.st['halts'] if h['kind'] in ('kill', 'orders', 'churn')], mode=b.st['harvest']['mode'], core=round(b.st['core']['btc'] * sim.mid()), crit=sum(q.startswith('CRITICAL') and 'kill' in q for q in pages))
        finally: os.environ['BOT_HALT_MODE'] = 'warn'
    T = {(lim, d): go(d, lim, 'warn') for lim in (600, 120) for d in (0, 1, 3, 5, 12, 18)}; T.update({(h, 12): go(12, 120, h) for h in ('entry', 'stop')})
    ok = lambda v: v['steps'] is not None and v['steps'] <= 3 and v['sells'] <= 1 and not v['halts'] and not v['crit'] and v['mode'] == 'off' and v['core'] >= 440
    check('S2. a stop of the harvest while the exchange does not answer for 0, 1, 3, 5, 12 and 18 minutes, with an exit limit of 600 and of 120 seconds, and in the three halt modes: finished within three steps of the first answer, at most one take-profit was sent meanwhile, no order-count halt, and the core buys for its new decision',
          all(ok(v) for v in T.values()), {k: v for k, v in T.items() if not ok(v)})

    def two(down, late):
        """two lots; the list of open orders is down for so many steps, and every second cancel takes effect `late` seconds after the other"""
        LB, sim, x = SC.world(9, flat=True, btc=.0016, usd=1000., p0=70000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), params={'send.n_unknown_exit_s': 120.}), safety=dict(kill_switch=True)); b.st['core'].update(btc=0.)
        SC.ladder(b, sim, budget=300., lots=[(.0008, 69000., 74000.), (.0008, 69500., 74500.)]); b.save(); P = lambda: dict(twin=SC.twin(0., 'd1', sim), harvest=dict(SC.HV_PLAN)); go = lambda n: [SC.step(b, sim, plan=P()) for _ in range(n)]; go(4)
        n_tp = len([o for o in x.orders_ if o['side'] == 'SELL' and o['status'] == 'NEW']); o0 = x.orders; c0 = x.cancel; st0 = x.settle; dn = [True]; Q = []; k = [0]

        def orders(account, archived=False, client_id=None, **q):
            if dn[0] and not archived and not client_id: x.settle(); raise TIMEOUT(x)
            return o0(account, archived=archived, client_id=client_id, **q)

        def settle():
            for q in [q for q in Q if q[0] <= sim.t]: Q.remove(q); c0(q[1])
            return st0()

        def cancel(cid, oid=None): k[0] += 1; Q.append((sim.t + (late if k[0] % 2 else 0.), cid)); x.settle(); return {}
        x.orders = orders; x.cancel = cancel; x.settle = settle; b.stop_sleeve('harvest'); go(down); dn[0] = False; n1 = len(sent(x, 'SELL', 'blha')); fin = None; bf_ = b._stopping('harvest'); held = []
        for i in range(30):
            go(1)
            if i == 0: held = [bf_, b._stopping('harvest'), b._stopping('harvest', urgent=True)]
            if fin is None and not b._ctl('harvest').get('stopping'): fin = i + 1
        return dict(lots=n_tp, held=held, steps=fin, new=len(sent(x, 'SELL', 'blha')) - n1, btc=round(sum(o['true'] for o in sent(x, 'SELL', 'blco')) + b.st['core']['btc'], 8))
    T = {(d, w): two(d, w) for d in (13, 14, 18) for w in (12., 22.)}
    check('S2b. the same with two lots, when one of each two cancels takes effect 12 or 22 seconds later: the hold that had run out starts once more with the first answer (never for an urgent exit), no take-profit is sent after it and the stop is finished in a few steps (without it the two take-profits took turns, for good)',
          all(v == dict(lots=2, held=[False, True, False], steps=v['steps'], new=0, btc=.0016) and v['steps'] is not None and v['steps'] <= 4 for v in T.values()), T)


def s_switch():
    """issue 15: the owner pressed stop, and then a switch goes off"""
    def go(off, rise=0., minutes=30):
        LB, sim, x, b, S, run = harvest_world(cfg=dict(enforce=dict(gate='off', sleeve_ctl='shadow'))); o0 = x.orders; dn = [True]
        def orders(account, archived=False, client_id=None, **k):
            if dn[0] and not archived and not client_id: x.settle(); raise TIMEOUT(x)
            return o0(account, archived=archived, client_id=client_id, **k)
        x.orders = orders; r = b.stop_sleeve('harvest'); t = sim.t; b.cfg['enforce'] = dict(gate='off', **{k: 'off' for k in off}); stop_ok = r.get('ok') and not r.get('done'); dn[0] = False; first = None
        for m in range(minutes):
            if rise and m == 1: sim.shift(rise * 1e4)
            if rise and m == 5: sim.shift(-rise * 1e4)
            run(6)
            if first is None and not b._ctl('harvest').get('stopping'): first = m
        return dict(ok=stop_ok, done_min=first, mode=b.st['harvest']['mode'], buys=len(sent(x, 'BUY', 'blha', t + 1)), lots=len(b.st['harvest']['real']['lots']), state=b.st['ctl']['sl']['harvest']['state'], live=len([o for o in x.orders_ if o['cid'].startswith('blha') and o['status'] == 'NEW']))
    T = {(n, r): go(o, r) for n, o in dict(shadow=(), ctl=('sleeve_ctl',), both=('sleeve_ctl', 'harm')).items() for r in (0., .04)}
    check('S3. the owner stops the harvest while the exchange does not answer, and then enforce.sleeve_ctl goes off (alone, or with harm), with and without a rise of 4% above the target: the stop is finished in the next minute, not one buy after the press, the harvest is off, no lot and no order is left',
          all(v['ok'] and v['done_min'] == 0 and v['mode'] == 'off' and v['buys'] == 0 and v['lots'] == 0 and v['live'] == 0 for v in T.values()), T)
    # a switch that is off holds no exit, also when the exchange never confirms the stop
    LB, sim, x, b = lone('lab'); b._place('lab', 'sell', .001, 60000., 'Limit', 'GTC'); SC.step(b, sim)
    def nocancel(cid, oid=None): raise x.CX.CexError('do_cancel_my_order: timeout', action='do_cancel_my_order', retry=True)
    x.cancel = nocancel; b.stop_sleeve('lab'); b.cfg['enforce'] = dict(gate='off', sleeve_ctl='off', harm='off'); t0 = sim.t; b._new_chase('lab', 'sell', .02); at = None; b._new_chase('lab', 'buy', .03)
    for _ in range(12):
        SC.step(b, sim)
        if at is None and [q for q in x.orders_ if q['qty'] == .02]: at = sim.t - t0
    check('S4. with the controllers off the exit of a stopped sleeve waits for nothing, and its buy still does not go out', at is not None and at <= 20 and not [q for q in x.orders_ if q['qty'] == .03], (at, [(q['side'], q['qty']) for q in x.orders_]))


def s_kill():
    """issue 14, the kill switch: the orders a stop cancels are the owner's act; activity without a plan still counts"""
    def go(n, stop):
        LB, sim, x, b = lone('lab', safety=dict(kill_switch=True), usd=1e6); ids = [b._place('lab', 'buy', .001, 40000. - i, 'Limit', 'GTC')['cid'] for i in range(n)]
        if stop: b.stop_sleeve('lab')
        for _ in range(4): SC.step(b, sim)
        return [h['kind'] for h in b.st['halts']], len([o for o in x.orders_ if o['status'] == 'NEW'])
    a, c, d = go(12, True), go(14, False), go(12, False)
    LB, sim, x, b = lone('lab', safety=dict(kill_switch=True), usd=1e6); [b._place('lab', 'buy', .001, 40000. - i, 'Limit', 'GTC') for i in range(9)]; b.stop_sleeve('lab'); [b._place('core', 'buy', .001, 39000. - i, 'Limit', 'GTC') for i in range(6)]
    for _ in range(3): SC.step(b, sim)
    check('S5. the kill switch: nine orders that the owner\'s stop cancelled and six of the core in the same hour are no alarm (15 orders, the limit is 12); 14 orders with no stop still are, and so are more cancelled by a stop than the limit',
          a == ([], 0) and c[0] == ['kill'] and d[0] == [] and not b.st['halts'], (a, c, d, b.st['halts']))
    LB, sim, x, b = lone('lab', safety=dict(kill_switch=True), usd=1e6)
    for r in [b._place('lab', 'buy', .001, 40000. - i, 'Limit', 'GTC') for i in range(12)]: r['stop_x'] = True
    for i in range(2): b._place('lab', 'buy', .001, 39000. - i, 'Limit', 'GTC')['stop_x'] = True
    b._kill_check(); check('S5b. a loop of a stop is still caught: 14 orders cancelled by one stop in an hour are the alarm', [h['kind'] for h in b.st['halts']] == ['kill'], b.st['halts'])


# ================================================================ X. the experiment behind the envelope (issue 4), and its end (issue 13)
_E = {}


def engine():
    """the engine in a throwaway folder (once for this file)"""
    if 'E' in _E: return _E['E']
    from eng993 import make_home, import_engine
    h = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False))); E = import_engine(h); E.tg = lambda *a, **k: None; _E['E'] = E; return E


def rig(name='main', v7=.25, sleeves=None):
    """the engine's own plan builder (live_plan_one) with V7ns' daily targets given and an experiment whose target is T['x'], and a real-money executor on the fake exchange"""
    import numpy as np, pandas as pd
    E = engine(); LB, sim, x = SC.world(6, flat=True, btc=.01, usd=500., p0=50000.); sim.t = time.time(); sim.t0 = sim.t - 100; x.last_t = sim.t; sim.hs = 1e-5
    b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(dict(core=True, bid=False, swing=False, lab=False), **(sleeves or {})), chase_max_hours=.02), safety=dict(kill_switch=False)); b.name = name; b.st['core']['btc'] = .01; b.st['started_at'] = sim.t - 86400 * 40; b.st['start_equity'] = 1000.; SC.step(b, sim)
    ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('min') - pd.Timedelta(minutes=1), periods=3 * 1440, freq='1min'); c = np.full(len(ix), 50000.); M = pd.DataFrame(dict(open=c, high=c, low=c, close=c, volume=1.), index=ix)
    dd = pd.DataFrame(dict(close=np.full(40, 50000.)), index=pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('D') - pd.Timedelta(days=1), periods=40, freq='1D'))
    T = dict(v=[v7, v7], x=1.); D0 = [time.strftime('%Y-%m-%d', time.gmtime(time.time() - 86400 * k)) for k in (1, 0)]
    def stub(m, pr, I_, F, start, capital, short=0., roll=0., pcost=.001, bot=None):
        return dict(order=dict(state=0, level=0., notional=0., placed_or_filled=0, setting={}), days=pd.DataFrame(dict(target=T['v']), index=pd.to_datetime(D0).tz_localize('UTC')), cash=500., btc=.01, bid_btc=0., short_btc=0., short_entry=None, gate=True, L=pd.DataFrame(columns=['time', 'track', 'side', 'price', 'usd']))
    fc = E.__dict__.setdefault('_fac_real', E.fac)
    class F:
        def __getattr__(s, k): return getattr(fc(), k)
        def experiment_target(s, i, C): return T['x']
    E.fac = lambda: F(); E.decide_rt = stub; E.harvest_inputs = lambda pr: None; pr = dict(day=D0[1], onchain={}, d=dd); E.ACCTS.clear(); E.ACCTS[name] = b; E.LVB = b; E.OCHM.update(H=None, alert_day=None, rel={}); E.ENVM['S'] = {}
    E.conf.setdefault('enforce', {}); [E.conf['enforce'].pop(k, None) for k in ('envelope', 'gate', 'gate.envelope')]; E.conf.pop('params', None); E.gov_delay_on = lambda: True
    p_ = os.path.join(E.HOME, 'state', 'approvals.jsonl'); os.makedirs(os.path.dirname(p_), exist_ok=True); open(p_, 'w').close()
    with E.GOV_LK: G = E._gov_load(); G['pending'].clear(); E._gov_save(G)
    def plan(): E.live_plan_one(b, M, pr, dict(b5=M), None, 50000., int(ix[-1].timestamp()), labt=[], extra=dict(cycle_id='c', parts=dict(dq='ok', risk='ok', state='ok'))); return b.plan
    return E, b, sim, x, plan, T, D0


def mode(E, b, v, **k):
    for d in (E.conf.setdefault('enforce', {}), b.cfg.setdefault('enforce', {})): d.update(envelope=v, **k)


def x_experiment():
    import auditlog as ALG
    def go(case, m):
        E, b, sim, x, plan, T, D0 = rig('sub'); b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=200., loss_cap_pct=20.)
        if case == 'approved': E.route_approval('experiment', 'sub', 'click')
        if case == 'revoked': E.route_approval('experiment', 'sub', 'click'); E.route_approval('experiment', 'sub', 'page', revoke=True)
        if case == 'expired': E.route_approval('experiment', 'sub', 'click'); q = os.path.join(E.HOME, 'state', 'approvals.jsonl'); real = ALG.approvals; ALG.approvals = lambda *a, **k: [dict(r, expires=time.time() - 5) for r in real(*a, **k)]
        if case == 'budget': E.route_approval('experiment', 'sub', 'click'); b.st['experiment']['budget_usd'] = 400.              # his approval names 200$
        try:
            mode(E, b, m); p = plan()
            for _ in range(30): SC.step(b, sim, plan=lambda: p, dt=20.)
        finally:
            if case == 'expired': ALG.approvals = real
        ev = (p.get('envelope') or {}).get('experiment') or {}
        return dict(btc=round(b.st['core']['btc'], 5), target=(p.get('experiment') or {}).get('target'), refused=(p.get('experiment') or {}).get('refused'), why=ev.get('why'), ok=ev.get('ok'), core=b.st['core'].get('target'), code=[c for c in (p.get('envelope') or {}).get('codes') or [] if c[0] == 'experiment'])
    T = {(c, m): go(c, m) for c in ('approved', 'expired', 'revoked', 'none', 'budget') for m in ('off', 'shadow', 'on')}; own = lambda c: .008 if c == 'budget' else .004          # 100% of its budget at 50,000$
    check('X1. an experiment (its rule says 100%, V7ns says 25%, a budget of 200$ in an account of 1,000$) with an approval in force, expired, revoked, never given and with a budget above the approved one: with the envelope off and in shadow the core holds the experiment\'s position',
          all(abs(T[c, m]['btc'] - own(c)) < 3e-5 and not T[c, m]['refused'] for c in ('approved', 'expired', 'revoked', 'none', 'budget') for m in ('off', 'shadow')), {k: v for k, v in T.items() if k[1] != 'on'})
    check('X2. shadow writes what the envelope would refuse and why', T['approved', 'shadow']['ok'] is True and all(T[c, 'shadow']['ok'] is False and T[c, 'shadow']['why'] == w and ['experiment', w] in T[c, 'shadow']['code'] for c, w in (('expired', 'expired'), ('revoked', 'revoked'), ('none', 'no_approval'), ('budget', 'budget'))), {k: v for k, v in T.items() if k[1] == 'shadow'})
    check('X3. on: the approved one goes on; the four others get V7ns\' target of the day, on no more than the experiment\'s own dollars (25% of 200$, and of 400$)',
          abs(T['approved', 'on']['btc'] - .004) < 3e-5 and all(abs(T[c, 'on']['btc'] - w) < 3e-5 and T[c, 'on']['target'] == .25 and T[c, 'on']['refused'] for c, w in (('expired', .001), ('revoked', .001), ('none', .001), ('budget', .002))), {k: v for k, v in T.items() if k[1] == 'on'})
    # stale input, a demotion, and an approval that ends in the middle of the day
    E, b, sim, x, plan, T, D0 = rig('sub'); b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=200., loss_cap_pct=20.); E.route_approval('experiment', 'sub', 'click'); mode(E, b, 'on'); p = plan()
    for _ in range(20): SC.step(b, sim, plan=lambda: p, dt=20.)
    a = b.st['core']['btc']; E.route_approval('experiment', 'sub', 'page', revoke=True); p = plan()
    for _ in range(20): SC.step(b, sim, plan=lambda: p, dt=20.)
    c = b.st['core']['btc']; mode(E, b, 'shadow'); E.route_approval('experiment', 'sub', 'click'); b.st['harm'] = dict(s={}, cards={}, pages=[], demoted=dict(experiment=dict(t=1))); q = plan()
    check('X4. the approval ends in the middle of the day: the core goes to V7ns\' target within that day (a decision id of its own); a demotion for harm refuses the experiment in shadow too', abs(a - .004) < 3e-5 and abs(c - .001) < 3e-5 and q['experiment'].get('refused') == 'harm' and q['experiment']['target'] == .25, (a, c, q.get('experiment')))
    # the gate asks the same answer
    b.st.pop('harm'); E.route_approval('experiment', 'sub', 'click'); q = plan(); s1 = (q['envelope'].get('sleeves') or {}).get('experiment') or {}; X = b.st['experiment']; X['lost_usd'] = 41.; q = plan(); s2 = (q['envelope'].get('sleeves') or {}).get('experiment') or {}
    check('X5. the loss cap is a number of the approval: 41$ lost of 200$ at 20% is over it (loss_budget)', s1.get('ok') is True and s2.get('ok') is False and s2.get('why') == 'loss_budget', (s1, s2))
    # the rule itself (envelope.budgeted, no clock and no file): one thing wrong at a time
    import envelope as EV
    P0 = dict(route='experiment', idea='i1', target=1., as_of=1000., max_age_s=3600., ok=True, budget_usd=200., lost_usd=0.); A0 = dict(expires=9e9, state='ok', src='approval', idea='i1', budget_usd=200., loss_cap_pct=20.); C0 = dict(now=2000., manifest_ok=True)
    f = lambda p={}, a={}, c={}, none=False: EV.budgeted(dict(P0, **p), {} if none else dict(experiment=dict(A0, **a)), dict(C0, **c))
    G = dict(right=f(), renewal=f(a=dict(idea=None, budget_usd=None, loss_cap_pct=None)), other=f(p=dict(idea='i2')), none=f(none=True), past=f(a=dict(expires=1999.)), no_target=f(p=dict(target=None)), old=f(c=dict(now=1000. + 3601.)), broken=f(p=dict(ok=False)),
             code=f(c=dict(manifest_ok=False)), harm=f(c=dict(harmed=['experiment'])), spent=f(c=dict(spent=['experiment'])), lost=f(p=dict(lost_usd=40.1)), at_cap=f(p=dict(lost_usd=40.)), short=f(p=dict(target=-.1)), lever=f(p=dict(target=1.2)), more=f(p=dict(budget_usd=400.)), half=f(p=dict(budget_usd=400., target=.5)))
    want = dict(right=None, renewal=None, other='no_approval', none='no_approval', past='expired', no_target='bad_target', old='stale', broken='stale', code='manifest', harm='harm', spent='loss_budget', lost='loss_budget', at_cap=None, short='budget', lever='budget', more='budget', half=None)
    check('X13. the rule of the experiment\'s proposal: right only with an approval in force of this very idea, fresh inputs, the approved code, no harm, a loss within the cap and no more than the approved dollars; anything else is refused, each with its own reason', {k: v[1] for k, v in G.items()} == want and all(v[0] == (v[1] is None) for v in G.values()), {k: v for k, v in G.items() if v[1] != want[k]})
    # overrides off: V7's plan is the same bit for bit in every mode, with and without an experiment on another account
    S = {}
    for m in ('off', 'shadow', 'on'):
        E, b, sim, x, plan, T, D0 = rig('main', v7=1 / 3); mode(E, b, m); S[m] = json.dumps(plan()['twin'], sort_keys=True, default=str)
    check('X6. with no override the core\'s plan is V7ns\' own, bit for bit, in off, shadow and on', S['off'] == S['shadow'] == S['on'] and json.loads(S['on'])['core_target'] == 1 / 3, S)


def x_ends():
    """the executor: an experiment at 100% on a day V7 says 0%, and it ends in the middle of the day"""
    def world(env=None, sf=None, budget=400., v7=0.):
        LB, sim, x = SC.world(6, flat=True, btc=0., usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=.02), enforce=dict(envelope=env) if env else None, safety=dict(kill_switch=False, **(sf or {})))
        b.st['core'].update(btc=0.); b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=budget, loss_cap_pct=20.); b.save(); d = '2027-01-15'
        go = lambda n=30, day=d, v=None: [SC.step(b, sim, dt=20., plan=dict(twin=SC.twin(v7 if v is None else v, day, sim), experiment=dict(id='i1', target=1., day=day))) for _ in range(n)]
        go(); return sim, x, b, go
    usd = lambda b, sim: round(b.st['core']['btc'] * sim.mid())
    sim, x, b, go = world(); a = usd(b, sim); b.stop_experiment(); b.set_core_mode('v7'); go(); c = usd(b, sim); t1 = b.st['core'].get('target')
    check('X7. the owner stops an experiment (100% of its 400$) and sets V7\'s core back on the same day, when V7 says 0%: the core goes to 0% at once; it kept the experiment\'s 100%, now of the WHOLE account, until the next day', abs(a - 400) < 6 and c == 0 and t1 == 0., (a, c, t1))
    sim, x, b, go = world(v7=.5); b.stop_experiment(); go(); c = usd(b, sim); go(10, '2027-01-16', .25); d_ = usd(b, sim); b.set_core_mode('v7'); go(30, '2027-01-16', .25); e = usd(b, sim)
    check('X8. an experiment that ended: V7\'s target of the day on the experiment\'s own dollars (50% of 400$), and its next day\'s too (25%); the whole account follows V7 only when the owner sets the core mode', abs(c - 200) < 6 and abs(d_ - 100) < 6 and abs(e - 250) < 6, (c, d_, e))
    sim, x, b, go = world(v7=.5, sf=dict(exp_end_v7ns=False)); b.stop_experiment(); go(); c = usd(b, sim); check('X9. with the switch off (live.safety.exp_end_v7ns) it goes to 0%, as before', c == 0, c)
    R = {}
    for env in ('shadow', 'on'):
        sim, x, b, go = world(env, v7=.5); b.st['experiment']['start_equity'] = 1200.; go(40); R[env] = (b.st['experiment']['state'], usd(b, sim))
    check('X10. the loss cap ends the experiment: to V7\'s target on its dollars when the envelope is on, to 0% as before when it is not', R['shadow'] == ('off', 0) and R['on'][0] == 'off' and abs(R['on'][1] - 200) < 6, R)
    sim, x, b, go = world(v7=.5); b.st['experiment'].update(id='i2', state='on'); b.st['core'].update(day=None); n = len(x.orders_); go(6); check('X11. a new experiment whose plan has not arrived yet: the core waits, it does not trade on the old one\'s target', len(x.orders_) == n, [(o['side'], o['qty']) for o in x.orders_[n:]])
    sim, x, b, go = world(); b.st['experiment'].update(state='off', stopped='x'); b.st['experiment'].pop('to', None); go(30, '2027-01-16', .5); check('X12. an experiment that had ended before this version stays at 0%', usd(b, sim) == 0, usd(b, sim))


# ================================================================ G. approvals: a larger number waits (issue 6), a revoked or demoted route waits on every button (issue 7)
def pend(E): return E._gov_load()['pending']


def due(E, k):
    with E.GOV_LK: G = E._gov_load(); G['pending'][k]['at'] = 0; E._gov_save(G)
    E.gov_tick()


def g_larger():
    import consent as CN
    E, b, sim, x, plan, T, D0 = rig(v7=.1); C = CN.CLICK; mode(E, b, 'on'); E.route_approval('one_real', 'main', 'click'); A = lambda r='one_real': E.env_approvals('main')[r]; exp0 = A()['expires']
    r0 = E.env_route_set(dict(route='one_real', confirm=C)); n0 = list(pend(E)); E.conf['params'] = {'envelope.delta_lots': 50.}; r1 = E.env_route_set(dict(route='one_real', confirm=C)); k = 'route:one_real:main'; g = pend(E).get(k) or {}
    E.one_route = lambda t: dict(target=1., v7=t, stake=.1); E.CNB['t'] = time.time(); p1 = plan(); lot = p1['envelope']['lot']; a1 = A().get('delta_lots')
    check('G1. renewing a route in force with the same numbers is at once; with a deviation of 50 minimum orders in place of 1 it is a new approval: it waits its 24 hours, one lot stays in force, and the core stays within one lot of V7ns',
          r0.get('renewed') and not n0 and r1.get('pending') and not r1.get('renewed') and 23.9 < (float(g.get('at') or 0) - time.time()) / 3600 <= 24.01 and a1 == 1. and abs(p1['twin']['core_target'] - (.1 + lot)) < 1e-9, (r0, r1, a1, p1['twin']['core_target'], lot))
    v = [z for z in E.env_view('main')['routes'] if z['route'] == 'one_real'][0]; say = v.get('say') or ''
    check('G2. the page shows the number in force, and the confirm text the number that will be: 1, 50, and when the request that waits comes into force', '50 מנות מינימום' in say and '1 מנות מינימום' in say and str(v.get('wait')) in say and '1 מנות' in (v.get('limits_he') or '') and v.get('wait'), v)
    E.conf['params'] = {'envelope.delta_lots': 80.}
    if k in pend(E): due(E, k)
    a2 = A().get('delta_lots'); E.conf['params'] = {'envelope.delta_lots': 2.}; r3 = E.env_route_set(dict(route='one_real', confirm=C)); a3 = A().get('delta_lots')
    check('G3. what comes into force after the wait is the number he was shown (50, also when the parameter is 80 by then); a renewal to a smaller one is at once', a2 == 50. and r3.get('renewed') and a3 == 2. and k not in pend(E), (a2, r3, a3))
    E.conf['params'] = {'envelope.delta_lots': 2., 'envelope.turn_max': .5}; E.env_route_set(dict(route='one_real', confirm=C)); t0 = A().get('turn_max'); E.conf['params'] = {'envelope.delta_lots': 2., 'envelope.turn_max': 2.}; r4 = E.env_route_set(dict(route='one_real', confirm=C))
    check('G4. the move a day is a number of the approval too: from half the account to twice it waits', t0 == .5 and r4.get('pending') and A().get('turn_max') == .5, (t0, r4))
    import envelope as ENVL
    ev = lambda tm, moved: ENVL.evaluate(.5, [dict(route='one_real', target=.52, as_of=100., max_age_s=50., ok=True)], {'one_real': dict(state='ok', delta_lots=2., expires=1e9, turn_max=tm)}, dict(now=110., lot=.05, constraints={}, hard_max=1., manifest_ok=True, turn_max=2., turned=dict(one_real=moved)))['codes']
    check('G5. a parameter that grows does not widen what was approved: a route that moved 60% of the account today is stopped by its approval of 50%, also when the parameter says 200%', [c[1] for c in ev(.5, .6)] == ['throttle'] and ev(.5, .4) == [] and ev(None, .6) == [], (ev(.5, .6), ev(.5, .4), ev(None, .6)))
    E.conf.pop('params', None); E.one_route = lambda t: None
    # an experiment: the numbers are its dollars and its loss cap
    b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(id='i1', state='on', budget_usd=200., loss_cap_pct=20.); q = lambda: E.route_clicked(b, 'experiment', {}, dict(ok=True)); q(); a = dict(A('experiment')); b.st['experiment'].update(budget_usd=500.); r5 = q(); a5 = A('experiment').get('budget_usd'); b.st['experiment'].update(id='i2', budget_usd=300.); r6 = q(); a6 = A('experiment')
    check('G6. an experiment\'s approval names its idea, its budget and its loss cap; the same experiment with a larger budget waits; another one is approved by its own click', a.get('budget_usd') == 200. and a.get('loss_cap_pct') == 20. and a.get('idea') == 'i1' and (r5 or {}).get('pending') and a5 == 200. and a6.get('idea') == 'i2' and a6.get('budget_usd') == 300., (a, r5, a5, a6))


def g_revoked():
    import consent as CN
    def go(how, route, act, body, before=lambda b: None, after=lambda b: None):
        E, b, sim, x, plan, T, D0 = rig(); before(b); E.route_approval(route, 'main', 'click')
        if how == 'revoked': E.env_route_set(dict(route=route, revoke=True))
        else: b.st['harm'] = dict(s={}, cards={}, pages=[], demoted={route: dict(t=1)})
        r_ = dict(ok=True); after(b); g = E.route_clicked(b, act, body, r_, []); note = (E.route_note(dict(r_), g) if hasattr(E, 'route_note') else r_).get('note') or ''; k = f'route:{route}:main'; A = E.env_approvals('main').get(route) or {}
        w = (A.get('state'), route in ((b.st.get('harm') or {}).get('demoted') or {}), k in pend(E), 23.9 < (float((pend(E).get(k) or {}).get('at') or 0) - time.time()) / 3600 <= 24.01, 'ממתין' in note)
        if k in pend(E): due(E, k)
        A = E.env_approvals('main').get(route) or {}; return w, (A.get('state'), route in ((b.st.get('harm') or {}).get('demoted') or {}))
    X = dict(swing=('swing', 'swing', dict(on=True)), lab=('lab_rule', 'risk', dict(lab_rules=['r1']), lambda b: b.cfg.update(lab_rules=['r1'])), exp=('experiment', 'experiment', {}, lambda b: b.st.update(core_mode='experiment', experiment=dict(id='i1', state='on', budget_usd=200., loss_cap_pct=20.))))
    R = {(h, n): go(h, *v) for h in ('revoked', 'demoted') for n, v in X.items()}
    check('G7. a route the owner ended, or demoted for harm, is asked for again by its own button (the swing, a rule of the lab, an experiment): the approval waits its 24 hours there too, the demotion stays until then, and the answer to the page says so',
          all(w == ('revoked' if h == 'revoked' else 'ok', h == 'demoted', True, True, True) and e == ('ok', False) for (h, n), (w, e) in R.items()), R)
    E, b, sim, x, plan, T, D0 = rig(); r_ = dict(ok=True); g = E.route_clicked(b, 'swing', dict(on=True), r_, []); check('G8. a first approval by the click that turns a route on is at once, as before', E.env_approvals('main')['swing']['state'] == 'ok' and not pend(E) and 'note' not in E.route_note(dict(r_), g), (g, r_))
    b.st['harvest'] = dict(b._hv(), mode='real', budget=100., real=dict(cash=100., lots=[], seq=0)); E.route_approval('harvest_real', 'main', 'click'); E.env_route_set(dict(route='harvest_real', revoke=True)); E.route_clicked(b, 'harvest', dict(mode='real'), dict(ok=True), []); check('G9. the harvest\'s own button (with its governance off) does not end the wait either', E.env_approvals('main')['harvest_real']['state'] == 'revoked' and 'route:harvest_real:main' in pend(E), E.env_approvals('main')['harvest_real'])

    # the same from the page: the engine's own POST handler
    def post(path, **body):
        import io, email.message
        raw = json.dumps(body).encode(); h = object.__new__(E.H); m = email.message.Message(); m['Content-Type'] = 'application/json'; m['X-Bot-Token'] = E.TOKEN; m['Content-Length'] = str(len(raw)); out = []
        h.path = path; h.headers = m; h.rfile = io.BytesIO(raw); h.send_ = lambda b_, *a, **k: out.append(json.loads(b_)); h.send_response = lambda *a, **k: out.append(a); h.end_headers = lambda: None; h.do_POST(); return out[-1]
    E, b, sim, x, plan, T, D0 = rig(); E.route_approval('swing', 'main', 'click'); E.env_route_set(dict(route='swing', revoke=True)); r = post('/api/live/swing', acct='main', on=True, confirm=CN.CLICK)
    check('G10. the button of the page itself (POST /api/live/swing) after the owner revoked the swing: the swing is on, and the answer says that its approval waits 24 hours and until when', r.get('ok') is True and 'ממתין 24 שעות' in str(r.get('note')) and (r.get('route_wait') or {}).get('at') and E.env_approvals('main')['swing']['state'] == 'revoked', r)


# ================================================================ P. what a stop does, before the click (issue 8)
def p_preview():
    def world(tgt=1.):
        LB, sim, x = SC.world(6, flat=True, btc=.01, usd=1000., p0=50000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False), chase_max_hours=.02), safety=dict(kill_switch=False)); b.st['core']['btc'] = .01; SC.ladder(b, sim, budget=600.); b.save()
        P = lambda: dict(twin=SC.twin(tgt, 'd1', sim), harvest=dict(SC.HV_PLAN)); go = lambda n: [SC.step(b, sim, dt=20., plan=P()) for _ in range(n)]
        go(30); return sim, x, b, go
    sim, x, b, go = world(); p = b.stop_preview('harvest'); c0 = b.st['core']['btc']; say = b.stop_say('harvest'); b.stop_sleeve('harvest'); go(60); c1 = b.st['core']['btc']
    check('P1. 1,000$ and 0.01 BTC, 600$ of them the harvest\'s, V7 at 100%: the preview says 600$ and the core\'s BTC before and after, and that is what the core holds an hour after the stop (0.0179 -> 0.0299 at 50,000$)',
          p and abs(p['usd'] - 600) < 1 and abs(p['before'] - c0) < 1e-9 and abs(p['after'] - c1) < 1.2e-4 and c1 - c0 > .011, (p, c0, c1))
    check('P2. the confirm text carries the dollars, the core\'s BTC now and after, and that it buys BTC with them', f"{p['usd']:.2f}$" in say and f"{p['before']:.8f}" in say and f"{p['after']:.8f}" in say and 'תקנה ביטקוין' in say, say)
    sim, x, b, go = world(0.); s0 = b.stop_say('harvest'); p0 = b.stop_preview('harvest'); check('P3. with V7 at 0% the same money goes to the core and it buys nothing with it, and the text says no purchase', p0['usd'] > 599 and p0['after'] == 0. and 'תקנה' not in s0, (p0, s0))
    b.last_quote = None; check('P4. without a price it says that the sums are unknown, and never a wrong number', b.stop_preview('harvest') is None and 'לא ידועים' in b.stop_say('harvest'), b.stop_say('harvest'))
    sim, x, b, go = world(); v = b.sleeve_ctl_view()
    check('P5. the text goes to the page with each sleeve, and to the harm card when it proposes to stop one', all('stop_say' in r_ for r_ in (v.get('rows') or v.get('sleeves') or {}).values()) if isinstance(v.get('rows') or v.get('sleeves'), dict) else any('stop_say' in str(k) for k in [json.dumps(v, default=str)]), list(v))
    b.st['harm'] = dict(s={}, cards=dict(harvest=dict(stream='harvest', route='harvest_real', act='stop', state='waiting', he='x', id='h', t=sim.t)), pages=[], demoted={}); h = json.dumps(b.harm_view(), default=str, ensure_ascii=False); check('P6. the harm card of a stop carries the same sums', 'הפקודות שלו מבוטלות' in h and '600' in h, h[:600])
    E, b2, *_ = rig(); r = E.sleeve_set('stop', dict(sleeve='lab', confirm=__import__('consent').CLICK)); check('P7. the answer of the stop button carries the preview', r.get('ok') and 'preview' in r, r)


# ================================================================ T. the documents and the pages say what the code does (issues 5 to 8)
def t_texts():
    import policy as POL, consent as CN, gapaudit as GA
    app = APP; d = json.load(open(os.path.join(app, '..', 'config.example.json'), encoding='utf-8')); doc = d['_doc_V0.11']['enforce.envelope']; src = open(os.path.join(app, 'policy.py'), encoding='utf-8').read(); pages = {f: open(os.path.join(app, f), encoding='utf-8').read() for f in ('control.html', 'factory.html', 'consent.js')}
    i = src.index("'envelope': (("); reg = src[i:src.index("'sleeve_ctl': ((", i)]; three = ('enforce.gate', 'enforce.gate.envelope', 'enforce.envelope')
    check('T1. the rules page and the example say which three switches together hold a sleeve\'s buy without an approval, and that the envelope alone records it', all(t in doc and t in reg for t in three) and 'רק רושמת' in doc and 'רק רושמת' in reg, (doc[-900:], reg))
    check('T2. the control page shows the numbers in force, what waits and until when, and the sums of a stop, in the row and in the confirm window', all(t in pages['control.html'] for t in ('limits_he', 'stop_say', '.say', '.wait')) and 'note' in pages['factory.html'], [t for t in ('limits_he', 'stop_say', '.say', '.wait') if t not in pages['control.html']])
    check('T3. the new record of a missed chance is a gate of the ledger, the new switches are in the example with their explanation', 'wait_missed' in GA.GATES and all(d['live']['safety'].get(k) is True and ('live.safety.' + k) in d['_doc_V0.11'] for k in ('chance_kept', 'exp_end_v7ns')) and 'lookup_points' in d['_doc_V0.11']['param.*'])


# ================================================================ the switches off: nothing of this round is written to the books (issue 9)
def z_off():
    OFF = dict(enforce={k: 'off' for k in ('lookup_before_resend', 'intent_ids', 'order_fsm', 'envelope', 'sleeve_ctl', 'harm')}, safety=dict(event_order=False, late_fill_book=False, net_hold_cycle=False, old_fill_set=False, chance_kept=False, exp_end_v7ns=False, liq_parts=False, exit_cash_check=False, exit_backoff=False, balance_confirm=False, module_moves=False))          # (module_moves: the journal's lines of the modules, S2E)
    def keys(o, p=''):
        out = set()
        if isinstance(o, dict):
            for k, v in o.items(): out |= {p + '.' + ('*' if any(c.isdigit() for c in str(k)) else str(k))} | keys(v, p + '.' + ('*' if any(c.isdigit() for c in str(k)) else str(k)))
        elif isinstance(o, list): out = set().union(*[keys(v, p + '[]') for v in o[:50]]) if o else set()
        return out
    base = json.load(open(os.path.join(here, 'fixtures', 's2c_off_paths.json'), encoding='utf-8')); got = {}
    for flt in (False, True):
        out, b, x = SC.native('warn', faults=flt, **OFF); st = json.load(open(f'{b.dir}/state.json', encoding='utf-8')); got[flt] = sorted(keys(st))
    if os.environ.get('S2C_KEYS'): json.dump({str(k): v for k, v in got.items()}, open(os.environ['S2C_KEYS'], 'w'), indent=0)
    later = ('.core.sized', '.flow.', '.mon.', '.bal_lag', '.lock', '.orders.*.fill_t')                             # the records that batch S2B's second fix round added after this batch (M10's sizing, the flow book, the monitors), and the records of live.safety.own_fill_book (how late the balance is, whether it shows locks, the time of the last fill)
    got = {k: [z for z in v if not z.startswith(later)] for k, v in got.items()}; base = {k: [z for z in v if not z.startswith(later)] for k, v in base.items()}
    more = {k: [z for z in v if z not in set(base[str(k)])] for k, v in got.items()}; less = {k: [z for z in base[str(k)] if z not in set(v)] for k, v in got.items()}
    check('Z1. with every switch of the batch off, state.json after four days of the executor\'s own sleeves (with and without faults) has exactly the fields of the code before the batch (tests/fixtures/s2c_off_paths.json, recorded on it; without the records of the flow book, the monitors and the core\'s sizing, which came later)', not any(more.values()) and not any(less.values()), (more, less))
    # and each field only with its own switch
    r = {}
    for nm, en in (('off', dict(lookup_before_resend='off', intent_ids='off')), ('on', None)):
        LB, sim, x, b = lone('lab', enforce=en); b._new_chase('lab', 'sell', .01, urgent=True); SC.step(b, sim); r[nm] = any('sent_t' in o for o in b.st['orders'].values())
    e = {}
    for m in ('off', 'shadow'):
        LB, sim, x = SC.world(6, flat=True, btc=.004, usd=800.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=False, swing=False, lab=False)), enforce=dict(envelope=m)); b.st['core']['btc'] = .004
        for _ in range(3): SC.step(b, sim, plan=dict(twin=SC.twin(.5, 'd1', sim), envelope=dict(v=1, mode=m, t=1, target=.5, F=.5, v7=.5, accepted=[], codes=[], sleeves={})))
        e[m] = 'env_t' in b.st['core']
    check('Z2. sent_t is written only with enforce.lookup_before_resend, and core.env_t only with enforce.envelope', r == dict(off=False, on=True) and e == dict(off=False, shadow=True), (r, e))


# ================================================================ W. a chance that only waited is not used (issue 2): one check for every place that sends
def nopoints(x, n=1):
    """the next n orders find no points left in the key's minute: the request is never sent"""
    o0 = x.new_order; k = [n]
    def new_order(*a, **kw):
        if k[0] > 0: k[0] -= 1; raise x.CX.CexError('rate budget exhausted (the request was not sent)', action='do_my_new_order', retry=True, not_sent=True)
        return o0(*a, **kw)
    x.new_order = new_order; return k


def w_bid():
    def world(**k):
        LB, sim, x = SC.world(3, flat=True, btc=.004, usd=1000.)
        b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=True, bid=True, swing=False, lab=False), chase_max_hours=6., chase_minutes=600, **k), safety=dict(kill_switch=False)); b.st['core']['btc'] = .004; b.save()
        w = tt(sim.t - 600); P = lambda tg=.2, st=1: dict(twin=dict(core_target=tg, v7_target=tg, decision_day=w[:10], value=1000., bid=dict(state=st, placed=w, notional=300., level=45000., hold_days=2))); return sim, x, b, w, P
    sim, x, b, w, P = world(); k = nopoints(x, 2)
    for _ in range(6): SC.step(b, sim, plan=P())
    B = sent(x, 'BUY', 'blbi'); check('W1. the range buy\'s window opens while the key has no points left (twice): the window is not used, and the buy rests with its first size as soon as they are back', k[0] == 0 and len(B) == 1 and B[0]['status'] == 'NEW' and b.st['bid']['state'] == 'resting' and not b.st['bid'].get('wait'), (k, [(o['qty'], o['status']) for o in B], b.st['bid']))
    # the exchange ends the resting range buy and a core buy in the same seconds; the core's had filled just before, and its record says so 25 s later
    sim, x, b, w, P = world()
    for _ in range(6): SC.step(b, sim, plan=P(.5))
    B = [o for o in sent(x, 'BUY', 'blbi') if o['status'] == 'NEW']; Q = [o for o in sent(x, 'BUY', 'blco') if o['status'] == 'NEW']; assert len(B) == len(Q) == 1, (B, Q)
    for o in B + Q: o['status'] = 'CANCELLED'
    c = Q[0]; f = .003; x.btc += f; x.usd -= f * float(c['price']); c['true'] = f; t0 = sim.t; seen = None
    for i in range(60):
        if sim.t >= t0 + 25 and c['filled'] == 0: c['filled'] = f; c['quote'] = f * float(c['price'])
        SC.step(b, sim, plan=P(.5)); seen = seen or (b.st['bid'].get('wait') and dict(b.st['bid']['wait']))
    N = [o for o in sent(x, 'BUY', 'blbi') if o is not B[0]]
    check('W2. the exchange cancelled the resting range buy, and its one replacement waits for the read of another ended order (whose fill is it?): it goes out seconds after the answer, with the same size, and the wait was on record with its dollars', len(N) == 1 and N[0]['qty'] == B[0]['qty'] and N[0]['t'] - t0 <= 70 and N[0]['status'] == 'NEW' and seen and seen['why'] == 'lookup' and abs(seen['usd'] - B[0]['qty'] * 45000) < 1, ([(o['qty'], round(o['t'] - t0)) for o in N], seen, b.st['bid']))
    # the wait lasts to the end of the window: not sent late, and written once with its dollars
    sim, x, b, w, P = world()
    for _ in range(4): SC.step(b, sim, plan=P())
    B = [o for o in sent(x, 'BUY', 'blbi') if o['status'] == 'NEW']; B[0]['status'] = 'CANCELLED'; nopoints(x, 10 ** 9); sim.advance(max(b.st['bid']['expire'] - sim.t - 900, 0))
    for _ in range(80): SC.step(b, sim, plan=P(st=0))
    L = blocks(b, 'wait_missed'); check('W3. a replacement that waits until five minutes before the window\'s end is not sent late: one record (wait_missed) with its dollars', len(L) == 1 and abs(L[0]['want_usd'] - B[0]['qty'] * 45000) < 1 and L[0]['sleeve'] == 'bid' and b.st['bid']['state'] == 'idle' and len(sent(x, 'BUY', 'blbi')) == 1, (L, b.st['bid']))
    # final reasons use the window as before
    sim, x, b, w, P = world(rules=dict(bid_no_buy_core0=True))
    for _ in range(3): SC.step(b, sim, plan=P(0.))
    check('W4. a final reason (rule A1: no range buy on a day the core\'s target is 0%) uses the window as before', b.st['bid'].get('last_window') == w and not b.st['bid'].get('wait'), b.st['bid'])


def w_final():
    """a denial that is final does not wait"""
    out = {}
    for k in ('daycap', 'feed'):
        LB, sim, x, b = lone('core'); b.st['pauses'][k] = 'test'; n = len(x.orders_); b._step_i = getattr(b, '_step_i', 0) + 1; r = b._place('swing', 'buy', .001, 49000., 'Limit', 'GTC'); out[k] = (r, b._waits('swing'), len(x.orders_) - n)
    check('W17. a buy the cap of orders a day denies is denied, not waiting (its chance is used, as before); one a short pause holds waits', out == dict(daycap=(None, None, 0), feed=(None, 'pause', 0)), out)


def w_swing():
    def world(sf=None):
        LB, sim, x = SC.world(3, flat=True, btc=0., usd=1000.); b = SC.bot(LB, sim, x, cfg=dict(sleeves=dict(core=False, bid=False, swing=True, lab=False), swing_entry_hours=1.), safety=dict(kill_switch=False, swing_real=True, swing_needs_confirm=False, **(sf or {}))); b.st['core']['btc'] = 0.; b.save()
        for _ in range(3): SC.step(b, sim)
        return sim, x, b, lambda at: dict(swing=dict(at=at, p=.9, theta=.65))
    sim, x, b, P = world(); s1 = tt(sim.t); x.next_send = ['lost']; x.fail_lookups = True
    for _ in range(300): SC.step(b, sim, dt=30., plan=P(s1))              # 2.5 hours: the hold is over, no lookup was ever answered
    s2 = tt(sim.t); n0 = len(x.orders_)
    for _ in range(6): SC.step(b, sim, plan=P(s2))
    w = dict(b.st['swing'].get('wait') or {}); x.fail_lookups = False
    for _ in range(8): SC.step(b, sim, plan=P(s2))
    N = x.orders_[n0:]; check('W5. a new signal of the swing while the lookup of its lost predecessor is not answered: the signal is not used; the entry goes out when the lookup is answered', len(N) == 1 and N[0]['side'] == 'BUY' and b.st['swing']['state'] == 'entry' and w.get('why') == 'lookup' and w.get('usd', 0) > 90, (len(N), w, b.st['swing']))
    sim, x, b, P = world(); s1 = tt(sim.t); nopoints(x, 3)
    for _ in range(8): SC.step(b, sim, plan=P(s1))
    check('W6. the same with no points left in the minute: one entry, at the first step that has them', len(sent(x, 'BUY')) == 1 and b.st['swing']['state'] == 'entry', b.st['swing'])
    sim, x, b, P = world(); s1 = tt(sim.t); nopoints(x, 10 ** 9)
    for _ in range(4): SC.step(b, sim, plan=P(s1))
    sim.advance(3 * 3600)
    for _ in range(6): SC.step(b, sim, plan=P(s1))
    L = blocks(b, 'wait_missed'); check('W7. the signal\'s own age limit (three hours) still holds: an entry that is too old when the wait ends is not sent, and is written once with its dollars as missed because of the wait', len(L) == 1 and L[0]['want_usd'] > 90 and L[0]['sleeve'] == 'swing' and not x.orders_ and b.st['swing']['state'] == 'idle' and b.st['swing']['last_at'] == s1, (L, b.st['swing']))
    sim, x, b, P = world(); s1 = tt(sim.t); b.st.setdefault('pauses', {})['feed'] = dict(t=sim.t, reason='mock'); b._feed0 = 0; n = []
    pa = b._pauses; b._pauses = lambda *a, **k: dict(pa(*a, **k), feed='mock: no price')
    for _ in range(4): SC.step(b, sim, plan=P(s1))
    n.append(len(x.orders_)); b._pauses = pa; b.st['pauses'].pop('feed', None)
    for _ in range(4): SC.step(b, sim, plan=P(s1))
    check('W8. a short pause (no fresh price) does not use the signal either', n == [0] and len(sent(x, 'BUY')) == 1, (n, b.st['swing'], len(x.orders_)))
    # the swing's own exits: the target order and the stop for the exchange are asked again until they are sent
    sim, x, b, P = world(); x.btc = .01; b.st['swing'].update(state='holding', lot=.01, entry=50000., tp=52000., sl=47500., until=sim.t + 9e5, tp_cid=None); b.save(); k = nopoints(x, 2)
    for _ in range(5): SC.step(b, sim, plan={})
    S = sent(x, 'SELL'); check('W9. the swing\'s target order: asked again in every step until it is sent, once', k[0] == 0 and len(S) == 1 and S[0]['price'] == 52000. and b.st['swing']['tp_cid'] == S[0]['cid'], ([(o['price'], o['status']) for o in S], b.st['swing']))
    sim, x, b, P = world(); x.btc = .01; b.st['order_types'] = dict(stop_limit=True); b.st['swing'].update(state='holding', lot=.01, entry=50000., tp=52000., sl=49500., until=sim.t + 9e5, tp_cid=None); b.save(); k = nopoints(x, 2)
    for _ in range(5): SC.step(b, sim, plan={})
    S = sent(x, 'SELL'); check('W10. ...and its stop for the exchange', k[0] == 0 and len(S) == 1 and S[0]['stop'] and b.st['swing'].get('sl_cid') == S[0]['cid'], ([(o['price'], o.get('stop'), o['status']) for o in S], b.st['swing']))


def w_harvest():
    def world(lots=0, depth=1, n=1):
        LB, sim, x = SC.world(9, flat=True, btc=.0008 * lots, usd=3000.); b = SC.bot(LB, sim, x, safety=dict(kill_switch=False)); m = sim.mid(); b.st['core']['btc'] = 0.; SC.ladder(b, sim, budget=400., lots=[(.0008, m, m * 1.05)] * lots); b.st['harvest']['depth'] = depth; b.save(); k = nopoints(x, n)
        return sim, x, b, k
    day = lambda b, sim: int((b.st.get('hv_day') or {}).get(time.strftime('%Y-%m-%d', time.gmtime(sim.t)), 0))
    P = lambda: dict(harvest=dict(SC.HV_PLAN))
    sim, x, b, k = world(n=3)
    for _ in range(7): SC.step(b, sim, plan=P())
    B = sent(x, 'BUY'); check('W11. the harvest\'s buy: not on record as resting while it only waits, sent once, and the day\'s counter counts it once', k[0] == 0 and len(B) == 1 and (b.st['harvest'].get('buy') or {}).get('cid') == B[0]['cid'] and day(b, sim) == 1, (len(B), b.st['harvest'].get('buy'), b.st.get('hv_day')))
    sim, x, b, k = world(depth=3, n=0)
    for _ in range(1): SC.step(b, sim, plan=P())
    n1 = len(sent(x, 'BUY')); k = nopoints(x, 3)
    for _ in range(10): SC.step(b, sim, plan=P())
    B = sent(x, 'BUY'); D = b.st['harvest'].get('deep') or []; check('W12. ...and its deeper buys (depth 3): each level once', k[0] == 0 and len(D) == len({d['cid'] for d in D}) == len(B) - 1 >= 1 and len({o['price'] for o in B}) == len(B) and day(b, sim) == len(B), (n1, [(o['price'], o['qty']) for o in B], D, b.st.get('hv_day')))
    sim, x, b, k = world(lots=1, n=2)
    for _ in range(6): SC.step(b, sim, plan=P())
    S = sent(x, 'SELL'); check('W13. the harvest\'s sale of a lot: the lot names its order only once there is one; sent once', k[0] == 0 and len(S) == 1 and b.st['harvest']['real']['lots'][0].get('sell_cid') == S[0]['cid'], (len(S), b.st['harvest']['real']['lots']))


def w_chases():
    R = {}
    for sl, side, urg in [('core', 'buy', False), ('core', 'sell', True), ('lab', 'buy', False), ('lab', 'sell', False), ('swing', 'sell', True), ('bid', 'sell', False)]:
        LB, sim, x, b = lone('lab' if sl == 'lab' else 'core', btc=.5)
        if sl in ('swing', 'bid'): b.st['core']['btc'] = .4; b.st[sl].update(lot=.1, state='exiting'); b.save()
        k = nopoints(x, 3); key = b._new_chase(sl, side, .01, urgent=urg); SC.step(b, sim); ch = dict(b.st['chases'].get(key) or {}); m = {q: ch.get(q) for q in ('cid', 'last', 'reprices', 'ioc_tries')}
        for _ in range(8): SC.step(b, sim)
        O = [o for o in x.orders_ if o['qty'] == .01]; R[sl, side] = (k[0], len(O), m.get('cid'), int(m.get('reprices') or 0), int(m.get('ioc_tries') or 0))
    check('W14. a chase (the core, the lab, the exits of the range buy and of the swing) that finds no points three times: it stays, none of its tries is counted, and exactly one order goes out', all(v[0] == 0 and v[1] == 1 and not v[2] and v[3] == 0 and v[4] == 0 for v in R.values()), R)


def w_liq():
    import consent as CN
    def go(parts):
        LB, sim, x, b = lone('lab', btc=.02); b.cfg['safety']['liq_parts'] = parts; o = b._place('lab', 'sell', .01, sim.mid() * 1.05, 'Limit', 'GTC'); SC.step(b, sim); CN.CFG['min_wait_s'] = 0.
        h0 = x.holds; x.holds = lambda: (h0()[0], .01)                    # the hold of a cancelled order is released a little later: that BTC is sold by the next steps
        r = b.liquidate(CN.ticket('liquidate', {})['ticket']) if hasattr(CN, 'ticket') else b.liquidate(); x.holds = h0; k = nopoints(x, 6); T = []
        for _ in range(12): SC.step(b, sim); T.append(int((b.st.get('liq_pending') or {}).get('n') or 0))
        return r.get('ok'), k[0], round(x.btc, 8), max(T), T
    W = {p: go(p) for p in (True, False)}
    check('W15. the emergency sale\'s later parts: six steps without points use none of its five tries; what was left is sold (with live.safety.liq_parts on, and off: the way before it)', all(v[0] and v[1] == 0 and v[2] < 1e-6 and v[3] <= 1 for v in W.values()), W)
    LB, sim, x, b = lone('core', btc=.02); k = nopoints(x, 1); r1 = b.manual_order('sell', 'market', btc=.005); r2 = b.manual_order('sell', 'market', btc=.005)
    check('W16. an order from the page that was not sent says so and leaves nothing behind; the owner\'s second click sells once', not r1.get('ok') and r1.get('error') and r2.get('ok') and len([o for o in x.orders_ if o['qty'] == .005]) == 1 and abs(b.st['core']['btc'] - .015) < 1e-9, (r1, r2, b.st['core']['btc']))


sect('withdrawn', r_withdrawn)
sect('booked', r_booked)
sect('older', r_older)
sect('points', r_points)
sect('gone', h_withdrawn)
sect('long', h_long)
sect('hold', s_hold)
sect('loop', s_loop)
sect('switch', s_switch)
sect('kill', s_kill)
sect('experiment', x_experiment)
sect('ends', x_ends)
sect('larger', g_larger)
sect('revoked', g_revoked)
sect('preview', p_preview)
sect('texts', t_texts)
sect('off', z_off)
sect('bid', w_bid)
sect('final', w_final)
sect('swing', w_swing)
sect('harvest', w_harvest)
sect('chases', w_chases)
sect('liq', w_liq)
if __name__ == '__main__':
    SC.cleanup(); print('\n' + ('ALL PASS' if not FAILED else f'{len(FAILED)} FAILED: ' + '; '.join(FAILED)[:2000])); sys.exit(1 if FAILED else 0)
