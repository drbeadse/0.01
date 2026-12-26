"""V0.11 stage 2, the fix round FIND: the findings of the independent last check about what leaves the computer, the guardian and the export (S2D-D0 to D14).
P = D0 the pair test (the same made-up accounts three times, every amount times 1, 1.37 and 0.31: no number that leaves may follow the factor, but
capital.equity in the supervisor's file), G = D1 the guardian tells every movement that nobody told, A = D2, D3, D4, D5, D8 the AI texts, the families and the
ranges of a real account, F = D6 the open files by their names, N = D7 folders with the owner's words, S = D9, D13 the last sweep, O = D10 every place that
sends, L = D11 lines that no test covered, T = D12 sentences, R = D14 rules and settings, K = the documents.
Synthetic amounts in throwaway folders, a simulated exchange, fake cloud openers: nothing leaves this computer, no keys, no real orders. Each section stands alone."""
import os, sys, ast, json, time, io, re, shutil, tempfile, traceback, zipfile, random, gzip
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ.update(BOT_NO_CONTINUE='1', BOT_CEX_PUBLIC='http://127.0.0.1:9/none'); os.environ.setdefault('BOT_HALT_MODE', 'warn')
import s2d_marked as MK
os.fsync = lambda fd: None                      # thousands of state writes; the durability itself is stage 0's test
import privacy as PR
FAILED = []; TMP = []; T0 = 1_800_000_000.; PX = MK.PX; X = PR.MASK


def check(name, ok, info=None):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)[:1500]), flush=True)
    if not ok: FAILED.append(name)


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1800:])


def home():
    h = tempfile.mkdtemp(prefix='find_'); TMP.append(h); os.makedirs(f'{h}/state'); return h


def scrub(**k): return PR.Privacy(home(), **dict(dict(price=lambda: PX), **k))
def J(P, rel, x): return json.loads(P.file(rel, json.dumps(x, ensure_ascii=False)))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
def doc(f): return open(os.path.join(APP, '..', f), encoding='utf-8').read()


W = {}
def world():
    """the engine with three accounts in marked money, once for the file"""
    if not W:
        E, h, b, sim, x = MK.world(); TMP.append(h); W['srv'] = MK.serve(E); MK.play(E, h, b, sim, x); W.update(E=E, h=h, b=b, marks=dict(MK.M, **MK.derived(E, h)))
    return W['E'], W['h'], W['b'], W['marks']


class Sw:
    """enforce values for the length of a block"""
    def __init__(self, E, **k): self.E = E; self.k = k
    def __enter__(self): self.old = dict(self.E.conf.get('enforce') or {}); self.E.conf['enforce'] = dict(self.old, **self.k); return self
    def __exit__(self, *a): self.E.conf['enforce'] = self.old


# ---------------------------------------------------------------- P: the pair test
def p_harness():
    """the harness itself, on hand-made worlds: it names what follows, also when a step of the exchange rounds it, and nothing else"""
    def w(k): return dict(k=k, T={'x': json.dumps(dict(a=1234.567 * k, share=.4321, fixed=88000.5, t=1800000000 + k, deep=[dict(pct=1.25, own=round(.0123456 * k, 4))], s=f'נשאר {27182.81 * k:.2f} ועוד 12%')).encode()})
    F, n = MK.followers([w(k) for k in MK.FACTORS]); check('P0. the search names every number that follows the factor (a field, a rounded quantity inside a list, a sentence), and none that does not', {f[1].split('#')[0] for f in F} == {'.a', '.deep[0].own', '.s'} and n >= 6 and not any(MK.allowed(f) for f in F) and MK.allowed(('dossier', '.capital.equity', [])) and not MK.allowed(('brain', '.capital.equity', [])), (F, n))

    # second fix round (FIND-R3): what is masked, or there, in only some of the worlds
    def z(k, **q): return dict(k=k, T={'x': json.dumps(dict(dict(left=X if k == 1.37 else 57.25 * k, share=.4321, zero=X if k == 1. else 0, deep=[dict(px=88000.5, own=X)], s=f'נשאר {X if k == .31 else round(9.25 * k, 2)} ועוד 12%', log=f'10:00 a {X if k == 1. else round(4321.5 * k, 1)} b\n10:01 c 5', n='e18aea5d.7' if k == 1. else f'{X}bb.7'), **q)).encode(), **({'state/new_file.json': b'{}'} if k == 1. else {})})
    V = [z(k) for k in MK.FACTORS]; S, N = MK.sides(V); u = MK.unlisted(S, N, V); old = [f for f in MK.followers(V)[0] if '.left' in f[1]]
    check('P7. a planted leak of each kind: a number that is masked in one world and open in another (in a field, a sentence, a line of a log), and a file that only one world has; the comparison of the sizes alone does not see them, the search for them does', not old and {p for _, p, _ in S} == {'.left', '.s#0', '.log<text>.#clock a 9 b |1#0', '.n#'} and N == {'state/new_file.json': [1.]} and u == (S, N), (S, N))
    V = [z(k, core_idx=dict(n=f'{X}a.7' if k == 1. else 'e1ba5d.7')) for k in MK.FACTORS]; V2 = [z(k, core_idx=dict(n=X if k == 1. else 57.25 * k)) for k in MK.FACTORS]; r = [[p for _, p, _ in MK.unlisted(*MK.sides(v), v)[0] if 'core_idx' in p] for v in (V, V2)]
    check('P8. a name on the reviewed list is left out, but not when the number that stands open there follows the size of the account', r == [[], ['.core_idx.n']], r)
    BK = dict(bal_n=lambda n: dict(orders=dict(o1=dict(bal_n=n))), k=lambda n: dict(usd_carry=dict(k=n)), bal=lambda n: dict(_usd_noown=dict(bal=n)))
    r = {q: [len([1 for _, p, _ in MK.unlisted(*MK.sides(v), v)[0] if re.search(rf'\.{q}(?:#\d*)?$', p)]) for v in ([z(k, **g(f'{X}aa2a4b{X}' if k == 1. else 'f9d8eedd.7')) for k in MK.FACTORS], [z(k, **g(X if k == 1. else 57.25 * k)) for k in MK.FACTORS])] for q, g in BK.items()}
    check('P8b. the id of a balance read is on the list under every name the books keep it (an order, the dollars carried over, the dollars with no owner), and an amount under the same names is still found', r == {q: [0, 1] for q in BK}, r)
    def f(*v): w = [z(k, q=u) for k, u in zip(MK.FACTORS, v)]; return [p for _, p, _ in MK.unlisted(*MK.sides(w), w)[0] if p == '.q']
    r = [f(*v) for v in ((X, 12000, 12000), (12000, 12000, X), (X, 12000, 12001), (X, X, 12000), (X, 1200, 1200), (X, 'abc', 'abc'))]
    check('P12. a constant of five digits that is masked by chance in one world (the other two show the same number) passes under any name; one that differs, one that only a single world shows, a shorter one and a word do not', r == [[], []] + [['.q']] * 4, r)
    J = lambda c: [dict(k=k, T={'state/live/journal.csv': '\n'.join(f'{d},live,fill,core,buy,{c(k, d)},88000.5,#{h}{d:03d}' for d in range(9)).encode()}) for k, h in zip(MK.FACTORS, ('b6c', '5e7', '7b5'))]
    a, b = J(lambda k, d: round(.0123456 * k * (d + 1), 5)), J(lambda k, d: X if d != 4 or k == 1.37 else round(.0123456 * k, 5))
    check('P13. the rows of a table are compared by their columns, also when each holds an id (six other letters in every world): an amount in each of them, and an amount that one world masks in one of them', len({f[1] for f in MK.followers(a)[0]}) == 9 and len(MK.sides(b)[0]) == 1 and len(MK.unlisted(*MK.sides(b), b)[0]) == 1, (MK.followers(a)[0][:2], MK.sides(b)[0][:3]))
    C = [dict(k=k, T={'x.log': f'2027-01-15 19:50:{s} started\n2027-01-15T19:50:{s}.25 {round(57.25 * k, 2)} left'.encode()}) for k, s in zip(MK.FACTORS, ('36', '50', '11'))]; r = [f[2] for f in MK.followers(C)[0]]
    check('P14. the seconds of a time of day are no amount, also when they stand by chance in the ratio of the sizes (36, 50 and 11); an amount beside such a time is found', r == [[f'{round(57.25 * k, 2)}' for k in MK.FACTORS]], r)
    L = MK.ONE_SIDED + MK.ONLY_SOME; check('P9. the reviewed lists are short, every line has its reason, and none of them opens a whole view or folder', len(L) <= 8 and sum(p is MK.SAME for p, _ in L) == 1 and all(len(w) > 40 and (p is MK.SAME or not any(re.search(p, q) for q in ('export!views/live.json .equity', 'export!files/state/live/state.json', 'dossier .account.x', 'export!files/config.json .live.max_equity_usd'))) for p, w in L), L)


def p_pair():
    t = time.time(); R = MK.pair(); took = time.time() - t; U = {}
    for k, r in R.items():
        bad = [f for f in r['followers'] if not MK.allowed(f)]; own = [f for f in r['followers'] if MK.allowed(f)]
        check(f'P1. [{k}] of all the numbers that leave the computer (the exports, the weekly copy, the snapshot, the diagnostics, every tool and message of the supervisor, the brain, the analyst, the call for new ideas; the messages to the owner\'s own phone are not compared) none follows the size of the account, but its value now in the supervisor\'s file', not bad and r['numbers'] > 150000 and any(f[0] == 'dossier' for f in own),
              f"{len(bad)} of {r['numbers']} numbers follow: " + '; '.join(f'{f[0]} {f[1][-140:]} {f[2]}' for f in bad[:8]))
        check(f'P10. [{k}] no number is masked in one world and open in another, and no file is there in only some of the worlds, but those of the reviewed lists (s2d_marked.ONE_SIDED and ONLY_SOME, each with its reason)', not r['one_new'] and not r['some_new'],
              f"{len(r['one_new'])} places: " + '; '.join(f'{f[0]} {f[1][-140:]} {f[2]}' for f in r['one_new'][:8]) + f" files: {r['some_new']}. Read what stands there: money of the account is a leak (clean it), digits that are an amount's by chance get a line with the reason")
        print(f"     [{k}] masked in some of the worlds: {len(r['one'])} places, files of some worlds: {sorted(r['some'])}", flush=True)
        check(f'P2. [{k}] every text was built in every world, and nothing tried to reach an address outside this computer', not r['err'] and not r['outside'], (r['err'][:4], r['outside'][:4]))
        w = r['W'][0]; U[k] = {}; [MK.unpack(n, b, U[k]) for n, b in w['T'].items()]
    T = U['two']; q = lambda n: json.loads(T[n]); f = q('export!views/tm_future.json'); real = [a for z in f['ranges'] for a in z['accounts'] if a['kind'] == 'אמיתי']
    check('P3. (D8) the range of a real account leaves in percent of its value now, without the dollars, and it is there (the made-up world has a price history)', len(real) >= 6 and all(a['low_usd'] == a['high_usd'] == X and 0 < a['low_pct'] <= a['high_pct'] < 500 for a in real), real[:3])
    a = json.loads(next(v for n, v in T.items() if n.startswith('tool_attribution'))); check('P4. (D5) the tool attribution, with two days of pictures: percents under names that say so', a['days'] >= 1 and {'gap_pts', 'exposure_pts', 'x_real_pct'} <= set(a['rows'][0]) and all(isinstance(a['rows'][0][z], float) for z in ('gap_pts', 'x_real_pct')), a.get('rows'))
    L = q('export!files/state/loop.json')['ledger']; r = [x for n, x in L.items() if PR.real_family(n)]; g = [json.loads(v) for n, v in T.items() if n.startswith('tool_loop_family')]; g = [x for x in g if PR.real_family(x.get('key'))]
    check('P5. (D5) the days of a real account leave as an index that begins at 100, in the loop\'s file and in the tool; a year of them', len(r) >= 2 and all(x[0][1] == 100. and all(isinstance(d[1], (int, float)) for d in x) for x in r) and max(map(len, r)) >= 60 and len(g) >= 2 and all(x['last'][0][1] == 100. and 'index' in x['last_unit'] for x in g), (len(r), [x[:2] for x in r], [x['last'][:2] for x in g]))
    b = T['brain']; check('P6. (D4) the brain\'s message and the analyst\'s message are the real bodies of the calls, with something in them', '"messages"' in b and len(b) > 20000 and '"messages"' in T['analyst'] and 'price_effect_pct' in T['analyst'], (len(b), len(T['analyst'])))
    b = T['ideas']; check('P11. (FIND-R2) so is the call for new ideas, with what a paper arena on the invented history knows', '"messages"' in b and 'What the arena knows now' in b and len(b) > 3000 and 'best_hold_t' in b, (len(b), b[-300:]))
    print(f'     pair test: {took:.0f} s', flush=True)


# ---------------------------------------------------------------- G: the guardian
class Two:
    """the engine's look and the guardian's own look at one simulated exchange, minute by minute. saw: what each of them saw change, (reader, second, coin, from, to);
    said: every message, (reader, second, text)"""
    def __init__(self, engine, guardian=lambda s: s % 600 == 300, until=4 * 3600, on=True):
        import security as SE, guardian as GU
        self.SE = SE; self.h = h = home(); os.makedirs(f'{h}/state/live'); os.makedirs(f'{h}/secrets'); json.dump({}, open(f'{h}/config.json', 'w')); json.dump(dict(mode='live'), open(f'{h}/state/live/state.json', 'w')); json.dump(dict(key='K' * 20, secret='S' * 20, account_id='main'), open(f'{h}/secrets/cex_keys.json', 'w'))
        self.engine = engine; self.guardian = guardian; self.until = until; self.now = [T0 - 1800.]; self.bal = dict(BTC=1.); self.orders = []; self.said = []; self.saw = []; self.last = dict(engine={}, guardian={}); me = self
        class A:
            def all_balances(s): return dict(main=me.cop())
            def balances(s, a=None): return me.cop()
            def orders(s, a=None, archived=False, **k): return list(me.orders) if archived else []
        self.G = GU.Guardian(h, api_factory=lambda k, s: A(), clock=lambda: me.now[0]); self.G._tg = lambda t, **k: me.said.append(('guardian', round(me.now[0] - T0), t)); self.E = SE.Trip(h, 'engine')
    def cop(self): return {c: dict(balance=v) for c, v in self.bal.items()}
    def see(self, who):
        o = self.last[who]; n = {c: v for c, v in self.bal.items() if c != 'BTC'}
        self.saw += [(who, round(self.now[0] - T0), c, o.get(c, 0.), n.get(c, 0.)) for c in sorted({*o, *n}) if o.get(c, 0.) != n.get(c, 0.)]; self.last[who] = n
    def look(self):
        for r in self.E.look('main', dict(main=self.cop()), [('main', o) for o in self.orders], self.now[0]):
            if r.get('tell'): self.said.append(('engine', round(self.now[0] - T0), self.SE.trip_text('main', r)))
        self.see('engine')
    def guard(self): self.G.tripwire(); self.see('guardian')
    def run(self, ev):
        """ev: {second: {coin: balance} or an order}"""
        self.look(); self.guard(); self.saw.clear()
        for s in range(0, self.until, 60):
            self.now[0] = T0 + s
            for v in ([ev[s]] if s in ev else []):
                if 'orderId' in v: self.orders.append(v)
                else: self.bal.update(v)
            if self.engine(s): self.look()
            if self.guardian(s): self.guard()
        return self
    def untold(self):
        """the movements that a reader saw and that no message covers: a message about that coin, from a reader that saw the same change, not before it saw it"""
        out = []
        for w, t, c, a, b in self.saw:
            up = b > a; same = [(w2, t2) for w2, t2, c2, a2, b2 in self.saw if c2 == c and (b2 > a2) == up and (b2 == b or min(a2, b2) <= min(a, b) and max(a2, b2) >= max(a, b)) and t2 >= t - 900]
            if not any(q[0] == w2 and q[1] >= t2 and f'{c}: ' in q[2] for w2, t2 in same for q in self.said): out.append((w, t, c, a, b))
        return out


class Same(Two):
    """one coin that jumps between a few equal amounts (second fix round): every look with the balance it saw, every message with the balance when it was said"""
    def __init__(self, *a, **k):
        class Said(list):
            def append(s, x): list.append(s, (*x, me.bal.get('DOGE', 0.)))
        me = self; self.L = []; super().__init__(*a, **k); self.said = Said()
    def look(self): self.L.append((0, round(self.now[0] - T0), self.bal.get('DOGE', 0.))); super().look()
    def guard(self): self.L.append((1, round(self.now[0] - T0), self.bal.get('DOGE', 0.))); super().guard()
    def run(self, ev): self.ev = sorted((t, x['DOGE']) for t, x in ev.items()); return super().run(ev)
    def count(self, runs=False):
        """(how many movements the looks of both readers saw together, how many the messages count). A change that both saw is one. runs: whole one-way runs (one told fall covers two
        falls that follow each other, when there are more than two amounts)"""
        L = sorted((x for x in self.L if x[1] >= 0), key=lambda x: (x[1], x[0])); U = set(); g = r = way = 0; v = 0.
        for w in (0, 1):
            b = 0.
            for _, t, q in (x for x in L if x[0] == w): U |= {max(e for e, _ in self.ev if e <= t)} if q != b else set(); b = q
        for _, t, q in L:
            if q != v: g += 1; r += (q > v) != (way > 0) or not way; way = 1 if q > v else -1; v = q
        return r if runs else min(g, len(U)), sum(int((re.search(r'\((\d+) תנועות', x[2]) or (0, 1))[1]) for x in self.said)
    def wrong(self):
        """the messages whose direction or size is not the one from the balance at the last message (the engine knows its own, the guardian both) to the balance now"""
        out = []; last = {}
        for who, t, text, now in self.said:
            a = max((x for w, x in last.items() if w == who or who == 'guardian'), default=None); q = text[text.index('DOGE'):]; m = re.search(r'היתרה (עלתה|ירדה) ב-([\d.,]*\d) מאז', q); d = now - a[1] if a else 0.
            if a and not (abs(d) > 1e-6 and (d > 0) == (m[1] == 'עלתה') and abs(abs(d) - float(m[2].replace(',', ''))) < .01 if m else abs(d) < 1e-6 and ('שוב' in q or 'כמו בהודעה הקודמת' in q)): out.append((who, t, a[1], now, q[:120]))
            last[who] = (t, now)
        return out


def g_guard():
    of = lambda x, w: [y for y in x.said if y[0] == w]; D = 'DOGE'; dead = lambda s: s == 0; ten = lambda s: s % 600 == 0
    a = Two(dead).run({0: {D: 5.}, 240: {D: 90005.}, 1500: {D: 5.}}); g = of(a, 'guardian')
    check('G1. case A: the engine tells of 5 DOGE and dies; 90,000 more come at 4 minutes and leave at 25: the guardian tells it at the first allowed moment, in one message that says that it came and left', len(of(a, 'engine')) == 1 and len(g) == 1 and 3600 <= g[0][1] <= 4500 and 'עלתה ב-90,005' in g[0][2] and 'וירדה שוב' in g[0][2] and '2 תנועות' in g[0][2] and not a.untold(), a.said)
    b = Two(ten).run({0: {D: 5.}, 720: {D: 90005.}, 1080: {D: 5.}}); g = of(b, 'guardian')
    check('G2. case B: the engine lives and looks every 10 minutes; 90,000 stand between two of its looks and only the guardian sees them: they are told', len(of(b, 'engine')) == 1 and len(g) == 1 and 'עלתה ב-90,000 וירדה שוב' in g[0][2] and not b.untold(), b.said)
    c = Two(lambda s: s in (0, 240)).run({0: {D: 5.}, 180: {D: 90005.}, 300: {D: 5.}})
    check('G3. (F03) a movement that still waits in the engine\'s memory when it dies, and that no look of the guardian saw: the guardian tells it, with its size and that the balance stands where the last message left it (since FIND-R1 the arrival, which the guardian itself saw only after the engine saw the next one, is counted once more)', not [x for x in c.saw if x[0] == 'guardian' and x[4] == 90005.] and len(of(c, 'guardian')) == 1 and 'היתרה עכשיו כמו בהודעה הקודמת, ובדרך עלתה וירדה, בתנועות של עד 90,000' in of(c, 'guardian')[0][2], (c.said, c.saw))
    d = Two(lambda s: s in (0, 240)).run({0: {D: 5.}, 180: {D: 90005.}}); check('G4. (F03) the same when the coin stays: told by the guardian after the hour, once', len(of(d, 'guardian')) == 1 and 3600 <= of(d, 'guardian')[0][1] <= 4500 and 'עלתה ב-90,000 מאז ההודעה הקודמת' in of(d, 'guardian')[0][2] and not d.untold(), d.said)
    e = Two(lambda s: s % 120 == 0).run({0: {D: 5.}, 240: {D: 90005.}, 1500: {D: 5.}, 9000: {D: 8.}}); check('G5. an engine that lives and tells everything: the guardian says nothing', not of(e, 'guardian') and len(of(e, 'engine')) == 3 and not e.untold(), e.said)
    O = lambda i: dict(pair='DOGE-USD', orderId=i, side='BUY'); f = Two(lambda s: s in (0, 240)).run({0: O('1'), 240: O('2')}); check('G6. an order that waits in the memory of a dead engine is told by its number, the first one is not told again', len(of(f, 'guardian')) == 1 and 'DOGE-USD' in of(f, 'guardian')[0][2] and '2 תנועות' not in of(f, 'guardian')[0][2], f.said)
    k = {0: {D: 5.}, 720: {D: 90005.}, 1080: {D: 5.}}; k.update({3540 * i: {D: 5. + i} for i in range(1, 7)}); y = Two(ten, until=7 * 3600).run(k); g = of(y, 'guardian')
    check('G11. an engine that tells about the same coin every hour does not keep the guardian silent for ever: what only the guardian saw is told within two hours and a look', len(of(y, 'engine')) >= 5 and g and g[0][1] <= 900 + 2 * 3600 + 600, y.said)
    for name, live in (('the engine lives', 1), ('the engine dies after its message', 0)):
        r = random.Random(5); n = 0; bad = []; m = 0
        for i in range(40):
            x = r.randrange(120, 2700, 60); z = x + r.randrange(120, 1560, 60); ph = r.randrange(0, 600, 60); y = Two((lambda s, p=ph: s % 600 == p) if live else (lambda s, p=ph: s == p), until=3 * 3600).run({ph: {D: 5.}, ph + x: {D: 90005.}, ph + z: {D: 5.}})
            k = [q for q in y.saw if q[4] == 90005.]; n += bool(k); m += len(y.said)
            if k and (y.untold() or not any(q[1] >= ph + x and ('עלתה' in q[2] or 'מטבע שלא' in q[2]) for q in y.said)): bad.append((ph, x, z, y.said))
        check(f'G7. 40 random times, {name}: every movement that a reader saw is told (0 that nobody tells), with few messages', n > 25 and not bad and m <= 40 * 4, (n, len(bad), m, bad[:2]))
    r = random.Random(11); bad = []; n = 0; m = 0
    for i in range(40):
        ev = {}; t = 0; v = dict(DOGE=0., ETH=0.)
        for _ in range(r.randrange(2, 8)):
            t += r.randrange(60, 4000, 60); c = r.choice(sorted(v)); v[c] = 0. if v[c] and r.random() < .4 else round(v[c] + r.uniform(1, 900), 3); ev[t] = {c: v[c]}
        up = [(r.randrange(0, 9000), r.randrange(300, 20000)) for _ in range(3)]; p = r.choice((60, 300, 900)); y = Two(lambda s: s % p == 0 and any(a <= s < a + b for a, b in up), until=t // 60 * 60 + 3 * 3600).run(ev); n += len(y.saw); m += len(y.said); u = y.untold()
        if u: bad.append((i, u, y.said))
    check('G8. 40 random worlds with two coins and an engine that goes down and comes back: 0 seen movements that nobody tells', n > 200 and not bad, (n, m, len(bad), bad[:1]))
    import security as SE; t = Two(ten); t.run({0: {D: 5.}}); A = json.load(open(f'{t.h}/state/security_trip_engine.json'))['main']; k = A['done'][-1]
    check('G9. the engine\'s own list of told movements holds the coin, from which balance to which, and when it was seen and told', k['k'] == 'main|DOGE' and (k['w'], k['v']) == (0., 5.) and k['t'] == round(T0) and k['told'] >= k['t'] and len(A['done']) <= 300, k)
    old = dict(k); check('G10. "the balance is the same now" is no proof: a told movement of another direction, of another balance or from before this look leaves nothing out; the very same one does',
          [len(SE.untold([dict(k='main|DOGE', w=5., v=9., p=T0, t=T0 + 60)], [z])) for z in (dict(k='main|DOGE', w=9., v=5., t=T0 + 60), dict(k='main|DOGE', w=5., v=8., t=T0 + 60), dict(k='main|DOGE', w=5., v=9., t=T0 - 900), dict(k='main|ETH', w=5., v=9., t=T0 + 60), dict(k='main|DOGE', w=5., v=9., t=T0 + 60))] == [1, 1, 1, 1, 0] and SE.untold([dict(k='a', w=0., v=1., p=0, t=1)], None), old)


def g_same():
    """second fix round (FIND-R1): one told movement proves one movement"""
    D = 'DOGE'; ten = lambda s: s % 600 == 0; of = lambda x, w: [y[2] for y in x.said if y[0] == w]; ok = lambda x: x.count()[1] >= x.count()[0] and not x.wrong(); show = lambda x: (x.count(), x.wrong(), [y[:3] for y in x.said])
    a = Same(lambda s: ten(s) and (s == 0 or s >= 1740)).run({0: {D: 5.}, 120: {D: 90005.}, 720: {D: 5.}, 1320: {D: 90005.}, 3120: {D: 5.}}); g = of(a, 'guardian')
    check('G12. 90,000 come and go twice; the engine was down for the first time and tells the second: the guardian tells the first one, so the phone hears of 5 movements', a.count() == (5, 5) and len(g) == 1 and 'וירדה שוב' in g[0] and '2 תנועות שעוד לא נאמרו' in g[0] and not a.wrong(), show(a))
    b = Same(lambda s: ten(s) and (s == 0 or s >= 2340)).run({0: {D: 5.}, 120: {D: 90005.}, 720: {D: 5.}, 1320: {D: 90005.}, 1920: {D: 5.}, 2280: {D: 90005.}}); g = of(b, 'guardian')
    check('G13. the balance ends high after the engine told the last rise: the guardian tells the cycles before it, and does not say that the balance fell', b.count()[0] <= b.count()[1] and len(g) == 1 and 'עכשיו כמו בהודעה הקודמת, ובדרך עלתה וירדה' in g[0] and 'היתרה ירדה' not in g[0] and not b.wrong(), show(b))
    c = Same(lambda s: s % 1800 == 0).run({0: {D: 5.}, 120: {D: 90005.}, 720: {D: 5.}, 1320: {D: 90005.}, 3120: {D: 5.}}); g = of(c, 'guardian')
    check('G14. an engine that lives and looks every half hour sees one of the two cycles: the guardian tells the other', c.count() == (5, 5) and len(g) == 1 and 'וירדה שוב' in g[0] and not c.wrong(), show(c))
    for name, live in (('the engine lives', 1), ('the engine dies after its message', 0)):
        r = random.Random(5); n = m = 0; bad = []
        for i in range(150):
            ph = r.randrange(0, 600, 60); ev = {ph: {D: 5.}}; t = ph
            for j in range(r.choice((2, 2, 4))): t += r.randrange(120, 1800, 60); ev[t] = {D: 90005. if j % 2 == 0 else 5.}
            y = Same((lambda s, p=ph: s % 600 == p) if live else (lambda s, p=ph: s == p), until=t + 3 * 3600).run(ev); n += y.count()[0]; m += len(y.said)
            if not ok(y): bad.append((ph, ev, show(y)))
        check(f'G15. 150 phases, the same 90,000 once or twice, {name}: no movement that a look saw is told by nobody, and every text says the right direction and size', n > 400 and not bad and m < n, (n, m, len(bad), bad[:1]))
    r = random.Random(77); bad = []; n = 0
    for i in range(100):
        lev = [5., 90005., 60005.][:2 + i % 2]; ev = {0: {D: 5.}}; t = 0; cur = 5.
        for _ in range(r.randrange(2, 9)): t += r.randrange(60, 2400, 60); cur = r.choice([x for x in lev if x != cur]); ev[t] = {D: cur}
        p = r.choice((60, 300, 600, 900, 1800)); up = [(0, r.choice((60, 1200, 99999)))] + [(q, q + r.randrange(300, 9000)) for q in (r.randrange(0, 12000) for _ in range(2))]
        y = Same(lambda s: s % p == 0 and any(q <= s < z for q, z in up), until=t + 5 * 3600).run(ev); k = y.count(i % 2 == 1); n += k[0]
        if k[1] < k[0] or y.wrong(): bad.append((i, k, ev, show(y)))
    check('G16. 100 random worlds with two or three amounts and an engine that goes down and comes back: the same', n > 300 and not bad, (n, len(bad), bad[:1]))
    import security as SE; u = lambda w, v, t, **k: dict(dict(k='main|DOGE', w=w, v=v, p=T0 + t - 600, t=T0 + t), **k); up = u(5., 9., 600); q = [u(5., 9., 600), u(9., 5., 1200), u(5., 9., 1800)]
    check('G17. one told movement is used up by the one it proves: of two rises one is left, the earlier one; with two told none is left; one that was told before the other reader could see it proves nothing', [x['t'] - T0 for x in SE.untold(q[::2], [u(5., 9., 1500)])] == [600] and [x['t'] - T0 for x in SE.untold(q[::2], [u(5., 9., 900), u(5., 9., 1500)])] == [] and len(SE.untold([up], [u(5., 9., -900)])) == 1, SE.untold(q[::2], [u(5., 9., 1500)]))
    w = lambda L, D: [x['t'] - T0 for x in SE.untold(L, D)]; far = lambda t, p, a=5., b=9.: u(a, b, t, p=T0 + p)
    r = [w(q[::2], [far(1500, 500)]), w(q[:2], [far(1500, 500)]), w(q[:1], [far(1260, 1200)]), w(q[:1], [far(300, 0, 5., 7.), far(1260, 1200, 7., 9.)]), w(q[:1], [far(1260, 500)]), w(q[:1], [far(300, 0, 5., 7.), far(1260, 500, 7., 9.)])]
    check('G20. two looks prove the same movement only when both could have seen it: one long look of the other reader does not prove two rises; a rise that it saw after this reader saw the balance move on, and one from a look that began after this one, are other rises', r == [[600], [600, 1200], [600], [600], [], []], r)
    check('G18. the dust: a balance that differs by less is the same balance', not SE.untold([up], [u(5. + 4e-7, 9. - 4e-7, 700)], 1e-6) and len(SE.untold([up], [u(5., 9.01, 700)], 1e-6)) == 1, 0)
    e = json.load(open(f'{a.h}/state/security_trip_engine.json'))['main']['done'][-1]; check('G19. the balance at the message, which the engine keeps, has a name that an export masks', e.get('bal') in (5., 90005.) and J(scrub(), 'state/security_trip_engine.json', dict(main=dict(done=[e])))['main']['done'][0]['bal'] == X, e)


# ---------------------------------------------------------------- A: what the cloud reads, the families, the ranges
def a_ai():
    E, h, b, marks = world(); import inspect
    v = E.analyst_digest(); E.ANA.st['cfg']['max_calls_day'] = 99; os.makedirs(f'{h}/secrets', exist_ok=True); E.ANA.save_key('sk-ant-' + 'x' * 40); say = []; E.ANA.opener = MK.fake_opener(say)
    p = json.loads(__import__('urllib.request').request.urlopen(f'http://127.0.0.1:{E.PORT}/api/analyst/preview', timeout=120).read()); r = __import__('urllib.request').request
    r.urlopen(r.Request(f'http://127.0.0.1:{E.PORT}/api/analyst/ask', data=b'{}', method='POST', headers={'Content-Type': 'application/json', 'X-Bot-Token': E.TOKEN}), timeout=120).read(); E.ANA.ask(E.analyst_digest(), force=True)
    body = [json.loads(x)['messages'][0]['content'] for x in say]; real = json.loads(json.dumps(E.analyst_view().get('attribution'), default=str)); flat = lambda z: json.dumps(z, ensure_ascii=False)
    check('A1. (D2) the analyst\'s digest is cleaned before the daily call, before the button\'s call and before the preview: no amount of the account in any of them', len(body) == 2 and not MK.hits({'digest': flat(v), 'preview': flat(p), 'a': body[0], 'b': body[1]}, marks) and 'price_effect_usd' in body[0], ([x[:3] for x in MK.hits({'digest': flat(v), 'preview': flat(p), 'a': body[0], 'b': body[1]}, marks)][:6], len(body)))
    import analyst as AN; f = f'{home()}/equity.csv'; g = lambda k: time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(time.time() - k * 86400)); open(f, 'w').write(f't,equity,usd,btc,price,start_equity\n{g(8)},1618.25,1100.25,.0074,70000,1500\n{g(0)},1699.75,1100.25,.0074,81013.5,1500\n'); view = E.analyst_view; at = AN.attribution(f, [], [], windows=(30,)); raw = at['30d']
    try: E.analyst_view = lambda: dict(view(), attribution=at); d = E.analyst_digest()['real_account_change']['30d']
    finally: E.analyst_view = view
    check('A2. (D3) the dollars of the price\'s effect are masked, the percents beside them stay', raw['price_effect_usd'] == 81.5 and d['price_effect_usd'] == d['change'] == d['start'] == X and d['change_pct'] == d['price_effect_pct'] == round(81.5 / 1618.25 * 100, 2) and d['trading_pct'] == 0., (raw, d))
    def bones(z): return {k: bones(q) for k, q in z.items()} if isinstance(z, dict) else [bones(q) for q in z] if isinstance(z, list) else 0
    q = p.get('digest') if isinstance(p.get('digest'), dict) else p; check('A3. (D2) the preview shows what is sent: the same fields', bones(q) == bones(v) or bones(v).items() <= bones(q).items(), (list(q)[:9], list(v)[:9]))
    with Sw(E, privacy='off'): o = E.analyst_digest(); check('A4. enforce.privacy off: the digest as it was, with its amounts and its old names', MK.hits({'x': flat(o)}, marks) and 'ret_pct' not in flat(o.get('families_28d')), list(o)[:8])
    check('A5. (D3) the names of the analyst\'s table: the dollars say dollars (masked), the shares say percent (open)', {k: PR.kind(k) for k in ('price_effect', 'price_effect_usd', 'price_effect_pct', 'trading_pct', 'change_pct')} == dict(price_effect='amount', price_effect_usd='amount', price_effect_pct='ratio', trading_pct='ratio', change_pct='ratio'), 0)
    keep = E.plan_view; pv = keep(); plant = lambda q: dict(q or {}, spare_note=57.25, reserve_usd=1618.25)          # the box is made of the plan's view: the levels, the core, the harvest's ladder (its lots) and the protection
    lad = dict(pv.get('ladder') or {}); lad.update(sells=[dict(px=90125.5, qty=.00731234, left=57.25)] + list(lad.get('sells') or []), buys=[dict(px=80125.5, usd=57.25)] + list(lad.get('buys') or []))
    try:
        E.plan_view = lambda: dict(pv, core=plant(pv.get('core')), protection=plant(pv.get('protection')), ladder=lad); s = flat(E.ai_ctx()['plan'])
        check('A6. (D4) the whole plan box of the brain is cleaned with the account rule: an amount in it goes, whatever its name is, also one too short for the sweep; the prices stay', not [q for q in ('57.25', '1618.25', '00731234') if q in s] and '90125.5' in s and '80125.5' in s and 'spare_note' in s, re.findall(r'.{60}(?:57\.25|1618\.25|00731234).{20}', s)[:4])
    finally: E.plan_view = keep
    f = {'real': [['2027-01-10', 1618.25], ['2027-01-11', 1699.1625]], 'real_second': [['2027-01-10', 57.25]], 'v7ns': [['2027-01-10', 1100.5]]}; P = scrub(); y = J(P, 'state/loop.json', dict(ledger=f, note='נשאר 1618.25'))
    check('A7b. (D5) the loop\'s file before it has a ledger, or with none of a real account, is cleaned like any other and not lost', [J(P, 'state/loop.json', q) for q in (dict(left=57.25), dict(ledger=None, n=3), dict(ledger=dict(v7ns=[['2027-01-10', 1100.5]])))] == [dict(left=X), dict(ledger=None, n=3), dict(ledger=dict(v7ns=[['2027-01-10', X]]))], 0)
    check('A7. (D5) the loop\'s file: a real family as an index, its first day = 100; the rest by the account rule', y['ledger']['real'] == [['2027-01-10', 100.], ['2027-01-11', 105.]] and y['ledger']['real_second'] == [['2027-01-10', 100.]] and '1618' not in flat(y), y)
    k = [n for n in E.LOOP.st.get('ledger') or {} if PR.real_family(n)]; E.LOOP.st.setdefault('ledger', {}).setdefault('real', [[f'2027-01-{i:02d}', 1618.25 + i] for i in range(1, 15)]); E.LOOP.st.setdefault('verdicts', {}).setdefault('real', dict(label='x', verdict='y')); g = E.aisuper_tool('loop_family', dict(key='real'))
    check('A8. (D5) the tool loop_family says the same for a real account, and that it is an index', g['last'][0][1] == 100. and len(g['last']) > (0 if k else 5) and 'index' in g['last_unit'] and all(20 < x[1] < 500 for x in g['last']), g.get('last'))
    # the ranges
    snap = dict(px=100., ranges={'1d': {q: (100. - w, 100. + w) for q, w in (('20', 1.), ('50', 2.), ('80', 4.))}}, paper=dict(v7=dict(cash=500., btc=5.)), real=dict(main=dict(usd=1618.25, btc=3.5)), horizons={}, plan={}); old = E.snap_payload
    try: E.snap_payload = lambda: snap; r = E.tm_future()
    finally: E.snap_payload = old
    m = [a for z in r['ranges'] for a in z['accounts'] if a['acct'] == 'main']; n = 1618.25 + 350.; w = J(P, 'views/tm_future.json', r); u = [a for z in w['ranges'] for a in z['accounts'] if a['acct'] == 'main']
    check('A9. (D8) the page on this computer shows a real account\'s range in dollars; what leaves holds only the percents of its value now', m[0]['low_usd'] == round(1618.25 + 3.5 * 99, 2) and m[2]['high_pct'] == round((1618.25 + 3.5 * 104) / n * 100, 2) and all(a['low_usd'] == a['high_usd'] == X and isinstance(a['low_pct'], float) for a in u) and 'low_usd' in src('timemachine.html'), (m, u))
    check('A10. (D5) the attribution\'s table has names that say percent or points for a reader outside, the same numbers, and nothing else changes', (lambda z: z['rows'][0] == dict(day='2027-01-10', gap_pts=1.5, x_real_pct=40., hv_share_pct=3., core_too_small=False) and z['windows']['7']['gap_pts'] == 1.5 and z['ok'] is True)(E.ATR.named(dict(ok=True, rows=[dict(day='2027-01-10', gap=1.5, x_real=40., hv_share=3., core_too_small=False)], windows={'7': dict(days=1, gap=1.5)}, he={}))), 0)
    view = E.attrib_view; t = dict(ok=True, days=1, rows=[dict(day='2027-01-10', gap=1.5, x_real=40.25, costs=.31)], windows={}, he={})
    try: E.attrib_view = lambda: t; q = E.aisuper_tool('attribution', {})
    finally: E.attrib_view = view
    check('A12. (D5) the tool attribution answers with those names, so its points and percents are not taken for dollars', q['rows'] == [dict(day='2027-01-10', gap_pts=1.5, x_real_pct=40.25, costs_pts=.31)], q)
    with Sw(E, privacy='off'): check('A11. enforce.privacy off: the tool attribution is the view as it is', E.aisuper_tool('attribution', {}) == json.loads(json.dumps(E.attrib_view(), ensure_ascii=False, default=str)) or E.aisuper_tool('attribution', {}) == E.attrib_view(), 0)


# ---------------------------------------------------------------- F: the open files
def f_files():
    import forward as FW
    check('F1. the streams that the list names are the ones the forward recorder has', set(PR.STREAMS) == set(FW.STREAMS if not isinstance(FW.STREAMS, dict) else FW.STREAMS.keys()), (set(PR.STREAMS) ^ set(FW.STREAMS)))
    ok = '''data/hist/btc.sqlite data/historical/btcusd_bitstamp_1min_2012-2025.csv.gz data/updates/btcusd_bitstamp_1min_latest.csv data/collect/fear_greed.csv data/collect/fred_SP500.csv data/pit/2027-01-15.json data/pit/streams/fred.jsonl data/raw/fred/2027-01/2027-01-15_0123456789abcdef01234567.gz
            data/record/cex/2027-01-15_book10s.csv.gz data/record_agg/cex/2027-01.csv data/coins/BTCUSDT_1h.csv data/ranges/log.jsonl data/bandpid/scores.jsonl data/horizons/bands.jsonl data/tfsim/latest.json data/steps/f2.json data/targets/plans.jsonl data/factory/prereg.jsonl data/factory/results.jsonl data/forward/f4.jsonl
            state/lab.json state/lab/registry.json state/swings/live.json state/forecasts/swq.csv state/surprise/log.jsonl state/analog/meta.json state/candlex/h4.json state/learn28/d1.json state/measure/summary.json state/replay_arena/state/arena.json state/minmove/2027-01.jsonl state/history_all_2027-01-15.json learn/latest.json'''.split()
    no = [r for r in ok if PR.is_account(r)]; check('F2. the files of the market, the models and the paper accounts, by the names their writers use, are still open', not no, no)
    pat = PR.PUBLIC.pattern; D = sorted({'data/' + d for d in 'hist historical updates official collect pit raw record record_agg quarantine coins eth ranges bandpid horizons tfsim steps targets factory forward'.split()} | {'state/' + d for d in 'lab swings forecasts surprise analog candlex learn28 measure replay_arena replay_arena/state minmove'.split()} | {'data/collect/_seen', 'data/collect/options', 'data/pit/streams', 'data/raw/fred', 'data/raw/fred/2027-01', 'data/record/cex', 'data/record_agg/cex', 'data/hist/export', 'learn', 'state', 'data'})
    named = {m for m in re.findall(r'(?<![\w/\\])([a-z_0-9]+)/', pat)}; miss = sorted(n for n in named if n not in {p for d in D for p in d.split('/')} and n not in ('streams', 'export', 'options', '_seen'))
    P = scrub(); bad = []
    for d in D:
        for f in ('wallet.json', 'state.json', 'my_account.jsonl', 'x2.csv'):
            r = f'{d}/{f}'; b = dict(cash_left=57.25, hold=1618.0339); t = 'who,money_kept\nmain,57.25\n' if f.endswith('.csv') else json.dumps(b)
            y = P.file(r, t)
            if not PR.is_account(r) or '57.25' in y or '1618' in y or PR.way(r) == 'copy': bad.append(r)
    check('F3. a new file that nobody named, planted in every folder of the list, is an account\'s: its amounts are masked and the weekly copy cleans it', not bad and not miss and len(D) > 38, (bad[:8], miss))
    check('F4. the factory\'s state (the owner\'s experiments in dollars) is an account\'s file, its registers of tests are open', PR.is_account('data/factory/state.json') and PR.is_account('data/factory/state.json.bak') and not PR.is_account('data/factory/prereg.jsonl'), 0)
    s = J(P, 'data/factory/state.json', dict(ideas=dict(R07x=dict(budget_usd=57.25, spent=12.5, paper=dict(value=1001.5), trials=3)))); check('F5. and the dollars in it go', '57.25' not in json.dumps(s) and '12.5' not in json.dumps(s) and s['ideas']['R07x']['trials'] == 3, s)
    import tools as TL; h = home(); os.makedirs(f'{h}/data/record/cex'); z = lambda n, t: gzip.open(f'{h}/data/record/cex/{n}', 'wt').write(t); z('2027-01-15_book10s.csv.gz', 't,bid\n1,88123.5\n'); z('2027-01-15_wallet.csv.gz', 'who,kept\nmain,1618.0339\n'); P = PR.Privacy(h, price=lambda: PX); f = lambda t: P.out(t); f.file = P.file
    Z = zipfile.ZipFile(io.BytesIO(TL.export_for_claude(h, 'test', f, {})[0])); n = [x for x in Z.namelist() if x.startswith('record_sample/')]; check('F8. the export\'s sample of the recordings goes as it is, so it takes only a file that a recorder is known to write, and says what it left out', n == ['record_sample/cex/2027-01-15_book10s.csv.gz'] and 'record_sample/cex/2027-01-15_wallet.csv.gz' in [x['path'] for x in json.loads(Z.read('README_FOR_CLAUDE.json'))['not_included']], (n, Z.namelist()[:12]))
    check('F6. the weekly copy: a market recording is copied as it is, an unknown file in the same folder is cleaned', PR.way('data/record/cex/2027-01-15_book10s.csv.gz') == 'copy' and PR.way('data/record/cex/wallet.json') == 'clean' and PR.way('data/hist/btc.sqlite') == 'copy' and PR.way('data/hist/wallet.sqlite') == 'leave', 0)
    check('F9. (D6) the dates of the public calendar that the bot fetched (data/collect/macro_extra.json) are a public file: only the file of that name', 'data/collect/macro_extra.json' in src('macro.py') and not PR.is_account('data/collect/macro_extra.json') and PR.is_account('data/collect/macro_extra2.json') and J(P, 'data/collect/macro_extra.json', dict(CPI=['2027-01-13'])) == dict(CPI=['2027-01-13']), 0)
    dirs = re.findall(r'\w+/\.[*+]|/\[\^|\.\*', pat); check('F7. no entry of the list opens a whole folder', not dirs, dirs)


# ---------------------------------------------------------------- N: names of folders
def n_names():
    import upgrade as UP, lineage as LN, drills as DR
    US, HO, CU = '/' + 'Users', '/' + 'home', 'C:' + '\\Users\\'          # (put together here: the privacy scanner of the repository stops a written path of a person)
    W_ = f'{home()}{US}/Dana Private/work for Acme'; me = f'{W_}/BTC_Bot_Live_0.11/BTC_Bot_Live'; two = f'{W_}/Old Bots/BTC_Bot_Live'; three = f'{W_}/BTC_Bot_Live_0.9'
    for d, v in ((me, '0.11'), (two, '0.10'), (three, '0.09')):
        os.makedirs(f'{d}/state/live'); os.makedirs(f'{d}/app'); open(f'{d}/app/engine.py', 'w').write(f"PKG='BTC_Bot_Live_v{v}.zip'\n"); json.dump({}, open(f'{d}/config.json', 'w')); json.dump(dict(mode='live'), open(f'{d}/state/live/state.json', 'w'))
    L = UP.find_installs(me); nm = {x['folder'].replace('\\', '/').split('/work for Acme/')[-1]: x['name'] for x in L}
    check('N1. the name of an install is its last folder only (the folder above it can hold the owner\'s name)', nm == {'Old Bots/BTC_Bot_Live': 'BTC_Bot_Live', 'BTC_Bot_Live_0.9': 'BTC_Bot_Live_0.9'}, nm)
    tag = lambda d: LN._tag(__import__('types').SimpleNamespace(path=d)); q = tag(f'{two}/state/decisions'); q2 = tag(two); check('N2. the folder of an imported record is called by the last folder of its source, and stays one of a kind', 'Dana' not in q + q2 and 'Acme' not in q + q2 and 'Old' not in q2 and re.search(r'_[0-9a-f]{8}$', q2) and tag(two) == q2 != tag(me), (q, q2))
    P = scrub(); T = {CU + r'Dana\work\BTC_Bot_Live\state\x.json': CU + r'***\***\BTC_Bot_Live\state\x.json', 'D:/Dana Private/bots/BTC_Bot_Live/app/x.py': 'D:/***/***/BTC_Bot_Live/app/x.py', r'\\Dana-NAS\family\backup.zip': r'\\***\***\backup.zip', f'{HO}/dana/acme/BTC_Bot_Live/state/x.json': f'{HO}/***/***/BTC_Bot_Live/state/x.json', '/Volumes/DanaDisk/x.zip': '/Volumes/***/x.zip',
        'state/live/state.json': 'state/live/state.json', 'https://example.org/a/b': 'https://example.org/a/b', 'מחיר/כמות 1/2': 'מחיר/כמות 1/2'}
    g = {k: P.secrets_(k) for k in T}; check('N3. a full path in any text keeps its drive, the bot\'s own folders and the last name, and loses every other folder; a relative path and an address stay', g == T, {k: v for k, v in g.items() if v != T[k]})
    j = json.loads(P.file('views/api_x.json', json.dumps(dict(p=CU + r'Dana\Acme\BTC_Bot_Live\config.json')))); check('N4. the same inside a JSON file, where every backslash is written twice', 'Dana' not in j['p'] and 'Acme' not in j['p'] and j['p'].endswith('config.json'), j)
    f = 'state/decisions/imported/work_for_Acme_BTC_Bot_Live_1a2b3c4d/x.json'; check('N5. a folder that an older version named by its parent leaves under its number only, in the names of the files too', PR.Privacy.outname(f) == 'state/decisions/imported/src_1a2b3c4d/x.json' and 'Acme' not in P.secrets_('קובץ ' + f), PR.Privacy.outname(f))
    y = src('control.html'); e = src('engine.py'); u = src('upgrade.py')
    check('N6. on this computer a sentence about another install says its whole folder, and the control page chooses an install by its folder, not by a name that two installs can share', 'x.folder==r.folder' in y and 'x.name==r.name' not in y and "folder" in u and 'os.path.basename(os.path.dirname' not in u, 0)
    o = __import__('health').other_bots; from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer; import threading
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(dict(bot='BTC_Bot_Live', version='BTC_Bot_Live_v0.10.zip', home_id='a' * 10, folder='Dana Private/BTC_Bot_Live')).encode())
    z = ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=z.serve_forever, daemon=True).start(); k = o(me, ports=[z.server_address[1]]); z.shutdown()
    check('N7. another bot on this computer (its line goes to the phone and to the exports): only its last folder, also when an older version answers with the folder above it, and this version answers with one name', len(k) == 1 and k[0]['folder'] == 'BTC_Bot_Live' and "'folder':os.path.basename(HOME.rstrip(" in e, k)
    N = [(f_, n.lineno) for f_ in sorted(os.listdir(APP)) if f_.endswith('.py') for n in ast.walk(ast.parse(src(f_))) if isinstance(n, ast.Call) and getattr(n.func, 'attr', '') == 'basename' and n.args and isinstance(n.args[0], ast.Call) and getattr(n.args[0].func, 'attr', '') == 'dirname']
    print('     basename(dirname(...)) in', N, flush=True); check('N8. no module builds a name from the folder above (the two places that read it compare it with a fixed word)', {x[0] for x in N} == {'ready.py', 'tools.py'} and "os.path.basename(os.path.dirname(root)) == 'twins'" in src('tools.py') and "== '_seen'" in src('ready.py'), N)


# ---------------------------------------------------------------- C: cleaned first, then cut
SL = '\\'; WHO = ('Qzywix Vrukjho', 'Gjubqex bots of Qzywix', 'Kxuzwyj')          # (invented names: no piece of them stands in another word)
PIECE = {w[i:i + 3].lower() for n in WHO for w in n.split() if w[0].isupper() for i in range(len(w) - 2)}
FAR = SL.join(['C:', 'Users', WHO[0], 'Documents', WHO[1], WHO[2], 'BTC_Bot_Live_v0.10'])
TWIN = f'עותק נוסף של הבוט רץ עכשיו במחשב הזה עם מפתח של אותו חשבון: {FAR} (גרסה V0.09). סגור אותו או העבר את המפתחות שלו להסגר.'


def named(t):
    """the pieces of the invented names in a text: three letters anywhere, or the first one or two of a folder at its end"""
    t = str(t); return sorted({x for x in PIECE if x in t.lower()} | set(re.findall(r'[\\\\/]([QGK][a-z]?)$', t)))


def c_cut():
    """second fix round (FIND-R5)"""
    E, h, b, marks = world(); P = scrub(amounts=lambda: [74045.34]); m = E.ACCTS.get('main') or E.LVB; T = f'{TWIN} נשאר 74045.34 ועוד 57.25'; cut = getattr(P, 'cut', lambda t, n, acct=False: P.acct_text(str(t)[:n]))
    bad = [(n, k, cut(T, n, k)[-40:]) for n in range(1, len(T) + 1) for k in (True, False) if named(cut(T, n, k)) or re.search('7404|4045', cut(T, n, k))]; e = [(-n, cut(T, -n, True)[:40]) for n in range(1, len(T) + 1) if named(cut(T, -n, True))]
    check('C1. a text cut at any letter, from its beginning or its end: no piece of a folder\'s name and no half of a balance', not bad and not e and cut(T, 9999, True).endswith(f'נשאר {X} ועוד {X}') and all(len(cut(T, n)) <= n for n in range(1, len(T))), (len(bad), bad[:3], len(e), e[:3]))
    off = PR.Privacy(home(), on=lambda: False); check('C2. enforce.privacy off: the plain cut, as before', hasattr(off, 'cut') and all(off.cut(T, n, k) == T[:n] and off.cut(T, -n, k) == T[-n:] for n in (1, 90, 160, 9999) for k in (True, False)), 0)
    # texts that were cut where they were written: a trace, the letters of an error, a reason in the books
    own = SL.join(['C:', 'Users', WHO[0], 'Desktop', WHO[1], 'BTC_Bot_Live']); lib = SL.join(['D:', WHO[2], 'Python311', 'Lib']); Q = PR.Privacy(own, **(dict(folders=lambda: [FAR, lib]) if 'folders' in PR.Privacy.__init__.__code__.co_varnames else {})); L = dict(twin=TWIN,
        error=f"PermissionError: [Errno 13] Permission denied: '{own}{SL}state{SL}live{SL}state.json'", double=f"PermissionError: [Errno 13] '{own}{SL}state{SL}x.json'".replace(SL, SL * 2), trace=f'File "{own}{SL}app{SL}engine.py", line 5, in go\n  File "{lib}{SL}urllib{SL}request.py", line 1348, in do_open\nURLError: <urlopen error>')
    bad = [(k, n, y[-50:]) for k, t in L.items() for n in range(3, len(t) + 1) for a in (t[:n], t[-n:], t[n // 3:n]) for y in [Q.secrets_(a)] if named(y)]
    check('C3. a text that was cut inside a path before it was kept (the end of a trace, the first letters of an error): no piece of a folder that the bot knows, whichever way it was cut, also with every backslash twice', not bad, (len(bad), bad[:4]))
    # the last independent look (RULES-8): the same folder as Git Bash and WSL write it, with a user name of two words
    Z = PR.Privacy(home()); bad = [(t, y) for r_ in ('/c/Users/', '/mnt/c/Users/', '/d/users/', '/C/USERS/') for t in (f'{r_}Qarnel Vostrikov/Desktop/BTC_Bot_Live/app/x.py', f'cd "{r_}Qarnel Vostrikov/BTC_Bot_Live" && python x.py') for y in [Z.secrets_(t)] if re.search('Qarnel|Vostrikov', y) or 'BTC_Bot_Live' not in y]
    keep = {t: Z.secrets_(t) for t in ('GET /api/users/list/all', 'a/c/Users of the bot', 'state/live/state.json')}; check('C13. a user name of two words in a path as Git Bash or WSL write it leaves whole; an address of the bot and a relative path stay', not bad and all(k == v for k, v in keep.items()), (bad, keep))
    low = SL.join(['C:', 'Users', WHO[0], WHO[1], WHO[2], 'BTC_Bot_Live']); Q2 = PR.Privacy(low); t = f"PermissionError: [Errno 13] Permission denied: '{low}{SL}state{SL}state.json'"; bad = [(n, y[-50:]) for n in range(3, len(t) + 1) for a in (t[:n], t[-n:]) for y in [Q2.secrets_(a)] if named(y)]
    check('C12. the same when the folder stands right below the user\'s own one, whose name another rule has masked by then', not bad, (len(bad), bad[:4]))
    K = {f'{own}{SL}app{SL}x.py': f'C:{SL}Users{SL}{X}{SL}Desktop{SL}{X}{SL}BTC_Bot_Live{SL}app{SL}x.py', f'File "{lib}{SL}urllib{SL}request.py", line 3': f'File "D:{SL}{X}{SL}Python311{SL}Lib{SL}{X}{SL}request.py", line 3', 'state/live/state.json וגם data/collect/x.csv': 'state/live/state.json וגם data/collect/x.csv', 'Desktop/BTC_Bot_Live': 'Desktop/BTC_Bot_Live', 'מחיר/כמות 1/2, urllib/request.py': 'מחיר/כמות 1/2, urllib/request.py'}
    g = {k: Q.secrets_(k) for k in K}; check('C4. a whole path, a relative one and a sentence with a slash come out as they did', g == K, {k: v for k, v in g.items() if v != K[k]})
    # the supervisor's real path: the reasons and the events of the account at every place of the cut, the engine's log, a tool that fails
    say = []; ask = [('account_events', dict(kind='all', n=80)), ('account_events', dict(kind='problems', n=80)), ('log_search', dict(pattern='zz-cut', n=60))]; A = E.AISUP; old = dict(f=A.client_factory, cfg=dict(A.cfg), st=json.dumps(m.st.get('halts')), ev=m.st.get('events'), brief=E._brief, tool=A.tool_fn, logx=E.LOGX['off']); F = f'{h}/state/engine.log'
    at = TWIN.index('Users'); end = TWIN.index(' (גרסה'); pads = lambda n, k, z=0: [('·' * (n - q + z) + TWIN[z:]) for q in range(at, end + 1)][k]; W_ = end + 1 - at; now = time.strftime('%Y-%m-%d %H:%M'); E.log('x'); q0 = open(F, encoding='utf-8').read(); send = lambda: '\n'.join(say)
    try:
        A.client_factory = lambda: MK.FakeSDK(say, ask); A._client = None; A.cfg.update(on=True, tools=True, budget_usd_month=1e6); A.save_key('sk-ant-' + 'x' * 40) if hasattr(A, 'save_key') else None; E._brief = lambda x, n=1500: x
        m.st['halts'] = [dict(kind='twin', t=now, reason=pads(n, k), entry_only=True) for n in (120, 160) for k in range(W_)]
        m.st['events'] = [dict(t=now, kind='halt', text=pads(240, k)) for k in range(0, W_, 2)] + [dict(t=now, kind='halt', text=pads(160, k)) for k in range(0, W_, 4)][:25]; E.LOGX['off'] = os.path.getsize(F)
        with open(F, 'a', encoding='utf-8') as f: [f.write(f'{now} zz-cut Error {k:03d} ' + pads(300 - 32, k) + '\n') for k in range(W_)]
        r = [A.ask('מה קרה', E.aisuper_dossier()), A.triage(E.log_new_problems(), E.aisuper_dossier())]; y = send(); D = [json.loads(z) for z in say]; one = E.aisuper_tool('account_events', dict(kind='all', n=80)); lines = E.aisuper_tool('log_search', dict(pattern='zz-cut', n=60))
        check('C5. the supervisor (its file, its tools and the log\'s new problems), with the reason of a second bot cut at every letter of its folder: no piece of a name leaves', len(D) >= 3 and y.count('Users') > 200 and not named(y) and not [z for z in one['events'] + one['halts'] if named(z.get('text') or z.get('reason'))] and not [z for z in lines['lines'] if named(z)] and lines['matches'] == W_ and len(lines['lines']) == 60 and all(len(z) <= 300 for z in lines['lines']), (named(y), len(D), y.count('Users'), [z for z in lines['lines'] if named(z)][:2]))
        check('C6. what is not a folder\'s name is still told', 'עותק נוסף של הבוט רץ עכשיו במחשב הזה' in json.dumps(D, ensure_ascii=False) and 'BTC_Bot_Live_v0.10' in json.dumps(D, ensure_ascii=False), 0)
        say.clear(); n = [0]
        def broken(*a): n[0] += 1; raise PermissionError(13, '·' * (n[0] * 7 % 60) + 'Permission denied', FAR + SL + 'state' + SL + 'x.json')
        A.tool_fn = broken; A.ask('ועוד', dict(x=1)); s1 = send(); say.clear(); keep = E.ai_tool; op = E.AIB.opener; c0 = dict(E.AIB.st['cfg'])
        try: E.AIB.opener = MK.fake_opener(say); E.AIB.st['cfg'].update(on=True, mode='auto', max_calls_day=99, tools=True); os.makedirs(f'{h}/secrets', exist_ok=True); json.dump(dict(key='sk-ant-' + 'x' * 40), open(E.AIB.key_path, 'w')); E.ai_tool = broken; E.ai_decide(True); s2 = send()
        finally: E.ai_tool = keep; E.AIB.opener = op; E.AIB.st['cfg'] = c0
        check('C7. the error of a tool that failed names a file by its whole path: cleaned before it is cut, for the supervisor and for the brain', n[0] >= 6 and 'Permission denied' in s1 and 'Permission denied' in s2 and not named(s1) and not named(s2), (n[0], named(s1), named(s2), re.findall(r'.{60}Permission.{160}', s2)[:2]))
        with Sw(E, privacy='off'):
            E._brief = old['brief']; E.LOGX['off'] = len(q0.encode()); z = E.log_new_problems(); w = E.aisuper_tool('account_events', dict(kind='all', n=80)); l = E.aisuper_tool('log_search', dict(pattern='zz-cut', n=60))
            check('C8. enforce.privacy off: the same letters as before', w['events'][0]['text'] == m.st['events'][-80:][0]['text'][:240] and w['halts'][3]['reason'] == m.st['halts'][3]['reason'][:160] and all(len(k) <= 300 for k in z) and any(named(k) for k in z) and l['lines'] == [k.rstrip()[:300] for k in open(F, encoding='utf-8') if 'zz-cut' in k][-60:], (w['events'][0], l['lines'][:1]))
    finally:
        A.client_factory = old['f']; A._client = None; A.cfg.clear(); A.cfg.update(old['cfg']); m.st['halts'] = json.loads(old['st']) if old['st'] != 'null' else []; m.st['events'] = old['ev']; E._brief = old['brief']; A.tool_fn = old['tool']; E.LOGX['off'] = old['logx']; open(F, 'w', encoding='utf-8').write(q0)
    k = [z.get('text') for z in (m.st.get('events') or [])]; v = [(z, E.scrub_ai('t', dict(text=z)), E.scrub_ai('t', dict(text=E.PRV.cut(z, 9999, True)))) for z in k] if hasattr(E.PRV, 'cut') else [(0, 0, 1)]; check('C9. a text that is not cut leaves as it did before: cleaning it twice changes nothing more', len(v) > 3 and all(p == q for _, p, q in v), [x for x in v if x[1] != x[2]][:3])
    keep = E.TWX['res']; t = TWIN[:TWIN.index(WHO[1]) + 4]
    try: E.TWX['res'] = dict(t=time.time(), rows=[dict(folder=FAR)], twins=[], dormant=[]); y = E.scrub(t); w = E.PRV.line('x ' + FAR[20:]); check('C10. the engine tells the cleaner which other installs it found, so a reason that was kept half is known too', not named(y) and not named(w), (y, w))
    finally: E.TWX['res'] = keep
    # a view that shortens a sentence for the page on this computer and then leaves with the export; the text of a view that failed; no scan of the installs yet (after a start)
    keep = E.TWX['res']; H0 = m.st.get('halts'); cuts_ = [('·' * (n - q) + TWIN) for n in (160,) for q in range(at, end + 1)]
    try:
        E.TWX['res'] = None; m.st['halts'] = [dict(kind='twin', t=now, reason=z, entry_only=True) for z in cuts_]; page = E.control_view(); y = E.prv_leave('views/api_control.json', json.dumps(page, ensure_ascii=False))
        box = lambda d: d if 'twin' in d else next(z for z in d.values() if isinstance(z, dict) and 'twin' in z); p1 = [z['reason'] for z in box(page)['twin']['active']]; p2 = [z['reason'] for z in box(json.loads(y))['twin']['active']]
        check('C13. the control page shows the first 160 letters of a halt as they are, and the same view in the export holds no piece of a folder\'s name, wherever the page cut it', p1 == [z[:160] for z in cuts_] and len(p2) == W_ and not [z for z in p2 if named(z)] and 'עותק נוסף של הבוט רץ עכשיו' in p2[0], [z[-50:] for z in p2 if named(z)][:3])
        m.st['halts'] = []; e = ['·' * (200 - q) + TWIN for q in range(at, end + 1)]; bad = [z[-50:] for t in e for z in [json.loads(E.scrub(json.dumps(E.UNI.view_state({'error': t})[1], ensure_ascii=False)))] if named(z) or len(z) > 200]; bad += [z[-50:] for t in e for z in [json.loads(E.scrub(json.dumps(E.UNI.view_state(dict(building=True, why='·' * 100 + t))[1], ensure_ascii=False)))] if named(z)]
        with Sw(E, privacy='off'): same = [E.UNI.view_state({'error': t}) for t in e] == [('error', t[:200]) for t in e] and E.UNI.view_state({'error': e[0]}, False) == ('error', None)
        check('C14. the error of a view, in the snapshot\'s check: cleaned, then cut; enforce.privacy off: the same letters as before', not bad and same, (len(bad), bad[:3], same))
        # the log's lines, with no halt and no scan that names the folder: only the order (cleaned, then cut) protects here
        q1 = open(F, encoding='utf-8').read(); lx = E.LOGX['off']; E.LOGX['off'] = os.path.getsize(F)
        with open(F, 'a', encoding='utf-8') as f: [f.write(f'{now} zz-far Error {k:03d} ' + pads(300 - 32, k) + '\n') for k in range(W_)]
        one = E.aisuper_tool('log_search', dict(pattern='zz-far', n=60))['lines']; two = [z for z in E.log_new_problems() if 'zz-far' in z]; E.LOGX['off'] = lx; open(F, 'w', encoding='utf-8').write(q1)
        check('C15. the lines of the engine\'s log, for the supervisor\'s tool and for its triage, when nothing else names the folder: no piece of a name', len(one) == 60 and len(two) > 60 and 'Users' in one[-1] and not [z for z in one + two if named(z)] and max(len(z) for z in one + two) <= 300, (len(one), len(two), [z[-50:] for z in one + two if named(z)][:3]))
    finally: E.TWX['res'] = keep; m.st['halts'] = H0
    G = {n.name: n for f in ('unified.py', 'engine.py') for n in ast.walk(ast.parse(src(f))) if isinstance(n, ast.FunctionDef)}; W2 = [(n, ast.unparse(z)[:80]) for n in ('aisuper_dossier', 'aisuper_tool', 'log_new_problems', 'analyst_digest', 'ai_ctx', 'export_extra', 'unified_job', 'view_state', 'completeness') for z in ast.walk(G[n]) if isinstance(z, ast.Subscript) and isinstance(z.slice, ast.Slice) and (isinstance(z.value, ast.JoinedStr) or isinstance(z.value, ast.Call) and ast.unparse(z.value.func) == 'str' and 'inp.get' not in ast.unparse(z.value))]
    check('C11. no function that builds what leaves shortens a text by itself (Privacy.cut does it: cleaned first, then cut)', not W2, W2)


# ---------------------------------------------------------------- S: the last sweep
def i_sleeves():
    """V0.11 integration: 'bid' is a price and also the name of the range buy. What the range buy planned today (flow.day.sl.bid) is dollars, and left the computer as a price
    whenever it was between a tenth of the price and ten times the price; the pair test saw it only at some hours of the day"""
    P = scrub(); big = round(PX * .21, 2); q = J(P, 'state/live/state.json', dict(flow=dict(day=dict(d='2027-01-15', sl=dict(bid=big))), a=dict(core=round(PX * 1.1, 2), bid=big), b=dict(bid=[big, 3.], swing=0.), c=dict(lab=str(big), bid=str(big)),
              n=dict(core=3, bid=2, lab=0), z=dict(sl=dict(bid=0.)), at=dict(core=1800000000.5, bid=1800000000.5), quote=dict(bid=PX - 4.5, ask=PX + 4.5, mid=PX), row=dict(sleeve='bid', bid=PX - 4.5), stop=dict(sl=PX * .97)))
    check('I1. the dollars of the range buy are masked in a box of the sleeves (its name is sl, or another sleeve stands in it), as a number, a list or a text; a count, nothing and a time stay there',
          q['flow']['day']['sl']['bid'] == q['a']['bid'] == q['c']['bid'] == X and q['b']['bid'] == [X, X] and q['n'] == dict(core=3, bid=2, lab=0) and q['z']['sl']['bid'] == 0. and q['at']['bid'] == 1800000000.5, q)
    check('I2. the exchange\'s own prices stay: a quote, the row of an order of the range buy, a stop', q['quote'] == dict(bid=PX - 4.5, ask=PX + 4.5, mid=PX) and q['row']['bid'] == PX - 4.5 and q['stop']['sl'] == PX * .97, q)
    t = P.file('state/live/state.json', '{"flow": {"day": {"sl": {"bid": %s}}}, "a": {"swing": 0, "bid": %s}, "quote": {"bid": %s, "ask"' % (big, big, PX - 4.5)); check('I3. so in a file that was cut in the middle', str(big) not in t and str(PX - 4.5) in t, t)


def s_sweep():
    v = 1828.1653100945; sw = PR.Sweep(PX).add([v, 77285.969613377, .0123456789012, 6.698356015000005]); F = {'6.698356015000005': 1, '1828.1653100945': 1, '1,828.1653100945': 1, '1828.16531009': 1, '1828.1653': 1, '1828.165310094512': 1, '77285.969613377': 1, '77285.9696133771': 1, '0.0123456789012': 1, '0.01234568': 1, '1828.2653100945': 0, '77286.969613377': 0}
    # (6.698356015000005: rounded to ten decimals and then to eight it is another number than rounded to eight at once, so only its full spelling finds it)
    r = {k: X in sw.text('views/x.txt', f'א {k} ב') for k in F}; check('S1. (D9) an amount is found with every digit it was stored with, with more of them, and rounded to eight decimals', r == {k: bool(z) for k, z in F.items()}, {k: z for k, z in r.items() if z != bool(F[k])})
    m = {'eq': v, 'q': .0123456789012}; t = lambda k: [h[1] for h in MK.hits({'x': f'a {k} b'}, m)]; check('S2. (D9) the search of the tests knows the same forms', all(t(k) == ['eq'] for k in ('1828.1653100945', '1828.16531009', '1828.165310094512', '1,828.17')) and t('0.0123456789012') == ['q'] and not t('1829.1653100945') and '1828.1653100945' in MK.forms(v), {k: t(k) for k in F})
    a = 88123.4567; sw = PR.Sweep(PX).add([a, 1618.0339, 412.123456]); js = sw.text('views/a.json', json.dumps(dict(price=a, px=str(a), mid=a, worth=a, exec_px=[a], price_of_all=1618.0339, price_effect_usd=412.123456, price_low=1618.0339, note=f'שווי {a}'))); y = json.loads(js)
    check('S3. (D13) in JSON a number that can be a price stays under a name that says price; under any other name, in a sentence, and under such a name when it cannot be a price of Bitcoin, it goes', y == dict(price=a, px=str(a), mid=X, worth=X, exec_px=[a], price_of_all=X, price_effect_usd=X, price_low=X, note=f'שווי {X}'), y)
    c = sw.text('state/live/fills.csv', f't,price,usd,note\n1800000000,{a},{a},"x, {a}"\n1800000060,{a},1618.0339,\n').split('\n'); check('S4. (D13) in a table the column that says price stays, also in the account\'s own table, and every other cell is swept', c[1] == f'1800000000,{a},{X},"x, {X}"' and c[2] == f'1800000060,{a},{X},', c)
    s2 = PR.Sweep(PX).add([a]); s2.text('views/b.txt', f'מחיר {a} ועוד {a}'); s2.text('views/c.txt', 'x 5 y'); p = s2.report(); check('S5. (D13) the report says how many hits can be chance (a number as large as the price of a coin)', p['hits'] == 2 and p['hits_near_the_price'] == 2 and p['files'] == {'views/b.txt': 2}, p)
    p = sw.report(); check('S6. (D13) the report always says how many numbers were looked for and how many were not', {'numbers', 'numbers_not_looked_for', 'hits', 'hits_near_the_price', 'files'} <= set(p) and p['numbers_not_looked_for'] == 0 and p['numbers'] == 3, p)
    # a year of tables: the newest of each first, and the count of the rest
    P = scrub(); row = lambda i, z: f'{1767225600 + i * 600},{z + i * 1.0101:.7f}\n'; n = 3000; T = {'state/live/equity.csv': ('t,equity\n' + ''.join(row(i, 20000.) for i in range(n))), 'state/live_second/equity.csv': ('t,equity\n' + ''.join(row(i, 60000.) for i in range(n)))}; keep = PR.Sweep.MOST
    try:
        PR.Sweep.MOST = 5000; S = P.sweep()
        for r, x in T.items(): P.collect(S, r, x)
        g = lambda z, i: X in S.text('views/x.txt', f'א {z + i * 1.0101:.7f} ב'); q = {(z, i): g(z, i) for z in (20000., 60000.) for i in (0, n - 2400, n - 1500, n - 1)}; p = S.report()
    finally: PR.Sweep.MOST = keep
    check('S7. (D13) when there are more numbers than are looked for, the newest of every table go first and the oldest stay out, evenly', q == {(z, i): i >= n - 2400 for z in (20000., 60000.) for i in (0, n - 2400, n - 1500, n - 1)}, q); check('S8. and how many were not looked for is shown', p['numbers'] == 5000 and p['numbers_not_looked_for'] == 1000, p)
    import tools as TL, inspect, drills as DR; check('S9. the note in the export, the snapshot and the weekly copy says that a match can be chance and what each count is', all(w in TL.SWEEP_HE for w in ('מקרית', 'hits_near_the_price', 'numbers_not_looked_for')) and 'SWEEP_HE' in inspect.getsource(DR), 0)
    sw = PR.Sweep(PX).add([1618.0339]); t0 = time.time(); big = 't,price,close,vol\n' + ''.join(f'{1800000000 + i},{PX + i % 97:.1f},{PX - i % 89:.1f},{i % 13}.25\n' for i in range(120000)); u = sw.text('state/live/big.csv', big); check('S10. a table of 120,000 lines without a match is not changed, in a few seconds', u == big and time.time() - t0 < 30, time.time() - t0)


# ---------------------------------------------------------------- O: every place that sends
NET = {'urlopen', 'Request', 'create_connection', 'HTTPSConnection', 'HTTPConnection', 'connect', 'Anthropic', 'AsyncAnthropic', 'opener', 'socket', 'SMTP', 'SMTP_SSL', 'FTP', 'FTP_TLS', 'Session', 'request', 'sendto', 'build_opener', 'install_opener', 'open_connection', 'urlretrieve', 'WebSocketApp', 'ClientSession'}
LIBS = {'urllib.request', 'http.client', 'requests', 'websocket', 'websockets', 'socket', 'ssl', 'smtplib', 'ftplib', 'anthropic', 'aiohttp', 'httpx', 'telnetlib', 'paramiko', 'openai', 'urllib3', 'pycurl', 'socketserver', 'xmlrpc.client', 'asyncio', 'boto3', 'telegram', 'ccxt'}


def senders(files):
    """{file:function: the calls}, {file: the network libraries it imports}, {file: the outside hosts that stand in it}"""
    C, I, H = {}, {}, {}
    for f, s in files.items():
        def go(n, at):
            for c in ast.iter_child_nodes(n):
                q = at + [c.name] if isinstance(c, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)) else at
                if isinstance(c, ast.Call):
                    a = c.func.attr if isinstance(c.func, ast.Attribute) else c.func.id if isinstance(c.func, ast.Name) else ''
                    if a in NET: C.setdefault(f"{f}:{'.'.join(q) or 'module'}", set()).add(a)
                for m in [x.name for x in c.names] if isinstance(c, ast.Import) else [c.module or ''] if isinstance(c, ast.ImportFrom) else []:
                    if m in LIBS or m.split('.')[0] in LIBS: I.setdefault(f, set()).add(m)
                if isinstance(c, ast.Constant) and isinstance(c.value, str): [H.setdefault(f, set()).add(h) for h in re.findall(r'(?:https?|wss?)://([\w-]+(?:\.[\w-]+)+)', c.value) if h != '127.0.0.1']
                go(c, q)
        go(ast.parse(s), [])
    return C, I, H


def o_senders():
    R = json.load(open(os.path.join(here, 'fixtures', 'privacy_senders.json'), encoding='utf-8')); files = {os.path.relpath(os.path.join(d, f), APP).replace('\\', '/'): open(os.path.join(d, f), encoding='utf-8').read() for d, _, F in os.walk(APP) for f in F if f.endswith('.py')}
    C, I, H = senders(files); S = R['senders']
    check('O1. every place in app/ that opens a connection is on the reviewed list (tests/fixtures/privacy_senders.json), with what it sends and which rule cleans it', set(C) <= set(S) and len(C) > 40,
          'not reviewed: ' + str({k: sorted(C[k]) for k in sorted(set(C) - set(S))}) + '. Read what each one sends. Something of the account: clean it first (Privacy.report, scrub_ai, prv_leave), then add the place to the list')
    check('O2. and the list holds no place that is gone', not set(S) - set(C), sorted(set(S) - set(C))); check('O3. every line of it is complete', all(set(v) == {'to', 'sends', 'rule'} and all(v.values()) for v in [*S.values(), *R['by_other_means'].values()]), [k for k, v in S.items() if set(v) != {'to', 'sends', 'rule'}])
    check('O4. the network libraries of each module and the outside hosts that stand in it are the reviewed ones', {k: sorted(v) for k, v in I.items()} == R['libraries'] and {k: sorted(v) for k, v in H.items()} == R['hosts'], ({k: sorted(set(v) ^ set(R['libraries'].get(k, []))) for k, v in I.items() if sorted(v) != R['libraries'].get(k)}, {k: sorted(set(v) ^ set(R['hosts'].get(k, []))) for k, v in H.items() if sorted(v) != R['hosts'].get(k)}))
    for k, v in R['by_other_means'].items(): f, n = k.split(':'); check(f'O5. a way out that opens no connection of its own ({k}) is still there', re.search(rf'def {n}\b', files[f]) is not None, k)
    new = dict(files, **{'engine.py': files['engine.py'] + "\ndef ask_cloud(b):\n    return urllib.request.urlopen(urllib.request.Request('https://api.anthropic.com/v1/messages',json.dumps(b.status).encode()),timeout=60).read()\n"}); c2, i2, h2 = senders(new)
    check('O6. the search works: a new call to a cloud planted in the engine is not on the list, and its host is new there', 'engine.py:ask_cloud' in set(c2) - set(S) and 'api.anthropic.com' in h2['engine.py'] - set(R['hosts']['engine.py']), 0)
    T = ast.parse(files['engine.py']); N = {n.name: ast.get_source_segment(files['engine.py'], n) for n in ast.walk(T) if isinstance(n, ast.FunctionDef) and n.name in ('tg_send', 'tg_now', 'aisuper_tool', 'ai_tool_out', 'analyst_digest', 'ops_ping', 'offsite_job')}
    check('O7. the messages to the phone pass the scrubber in the function that sends them; the heartbeat has no body', 'PRV.report(t)' in N['tg_send'] and 'PRV.report(t)' in N['tg_now'] and 'self._clean(text' in files['guardian.py'] and 'data=' not in N['ops_ping'], 0)
    # a new tool of the supervisor and a new view: the default is the account's rule
    E, h, b, marks = world(); old = E.AB if hasattr(E, 'AB') else None; P = E.PRV; w = P.file('views/api_a_new_view.json', json.dumps(dict(price_of_all=1618.0339, worth=57.25, pct=4.5)))
    check('O8. a view that nobody has seen yet is an account\'s from its first day', json.loads(w)['worth'] == X and json.loads(w)['pct'] == 4.5, w)
    y = E.scrub_ai('tool_a_new_one', dict(left=57.25, eq=marks['usd'], pct=4.5)); check('O9. and so is the answer of a new tool', y == dict(left=X, eq=X, pct=4.5), y)


# ---------------------------------------------------------------- L: lines that no test covered
def l_lines():
    P = scrub(); y = P.file('state/z.csv', 'hello,price,foo\n1618.03,57.25,0.0124\n'); z = P.file('state/z2.csv', 'main,57.25,price\nsecond,412.5,99.25\n'); check('L1. (F13) a table whose first line is mostly unknown names is read as a text: one name that says price opens no column', not [w for w in ('1618', '57.25', '0.0124', '412.5', '99.25') if w in y + z], (y, z))
    t = J(P, 'state/x.json', dict(prices=[['2027-01-15', 57.25, 1618.03], ['2027-01-16', 58.5, 1619.5]], ret_pct=[[1800000000, 57.25]], px=[57.25])); check('L2. (F22) the name of a list says nothing about the columns of the rows inside it', t['prices'][0][1:] == [X, X] and t['ret_pct'][0][1] == X and t['px'] == [57.25], t)
    E, h, b, marks = world(); import tools as TL; f = f'{h}/state/lab.json'; old = open(f, encoding='utf-8').read() if os.path.exists(f) else None; own = f'{h}/state/live_old'; amt = 4321.98765          # an account whose keys were removed: its books are not in memory any more
    os.makedirs(own, exist_ok=True); json.dump(dict(kept_usd=amt), open(f'{own}/state.json', 'w')); json.dump(dict(made=[amt], s=f"x {MK.M['tr1']:.8f} y"), open(f, 'w'))
    try:
        r = MK.outgoing(E, h, only=('weekly', 'export')); q = json.loads(next(v for k, v in r.items() if k.startswith('weekly!') and k.endswith('state/lab.json'))); g = json.loads(r['export!files/state/lab.json'])
        check('L3. (F14) a number that stands only in the books of an account that is not in memory any more, whose folder never goes to the weekly copy, is looked for in what does go there', q['made'] == [X] and g['made'] == [X], (q, g))
    finally:
        shutil.rmtree(own)
        if old is None: os.remove(f)
        else: open(f, 'w', encoding='utf-8').write(old)
    d = f'{h}/state/decisions/imported/work_for_Acme_BTC_Bot_Live_1a2b3c4d'; os.makedirs(d); json.dump(dict(n=1), open(f'{d}/x.json', 'w'))
    cal, reg = f'{h}/data/collect/macro_extra.json', f'{h}/data/factory/state.json'; was = {p: open(p, encoding='utf-8').read() if os.path.exists(p) else None for p in (cal, reg)}; T = {cal: dict(CPI=['2027-01-13', '2027-02-12']), reg: dict(ideas=dict(R07x=dict(id='R07x', budget_usd=57.25, trials=3)))}; [(os.makedirs(os.path.dirname(p), exist_ok=True), json.dump(x, open(p, 'w'))) for p, x in T.items()]
    try: r = MK.outgoing(E, h, only=('weekly', 'export')); n = [k for k, v in r.items() if 'Acme' in k or 'Acme' in v]; check('L8. (D7) a folder that an older version named by the owner\'s own folder: its name is in no name and in no text of the export and of the weekly copy, the record itself is there', not n and sum('imported/src_1a2b3c4d/x.json' in k for k in r) >= 2, (n[:5], [k for k in r if 'imported' in k][:4]))
    finally:
        shutil.rmtree(d); full = zipfile.ZipFile(io.BytesIO(TL.make_backup(h, E.PKG)[0])); full = {n: full.read(n).decode() for n in full.namelist() if n in ('data/collect/macro_extra.json', 'data/factory/state.json')}
        for p, x in was.items(): os.remove(p) if x is None else open(p, 'w', encoding='utf-8').write(x)
    g = lambda n: json.loads(r[n]) if n in r else None; q = g('weekly!cleaned/data/factory/state.json') or {}; check('L9. (D6, FIND-R4) the weekly copy holds the fetched dates of the calendar in their place, so a restore brings them back; the register of ideas holds budgets, so it stands there cleaned, for reading only, and the full backup holds it whole', g('weekly!data/collect/macro_extra.json') == T[cal] and 'weekly!data/factory/state.json' not in r and q.get('ideas', {}).get('R07x', {}).get('budget_usd') == X and json.loads(full.get('data/factory/state.json', '0')) == T[reg], ([k for k in r if 'macro_extra' in k or 'factory/state' in k], sorted(full), q))
    f = f'{h}/state/measure'; new = not os.path.isdir(f); os.makedirs(f, exist_ok=True); json.dump(dict(made=MK.M['tr1'], n=3), open(f'{f}/h4.json', 'w'))
    try: r = MK.outgoing(E, h, only=('snapshot',)); q = json.loads(r['snapshot!parts/state/measure/h4.json']); w = json.loads(r['snapshot!SWEEP.json']); check('L4. (F15) the snapshot is swept too: an amount of the account inside a market file goes, and it says so', q == dict(made=X, n=3) and w['hits'] >= 1 and any('h4.json' in k for k in w['files']), (q, w))
    finally: os.remove(f'{f}/h4.json'); new and shutil.rmtree(f)
    s = PR.Sweep(PX).add([1618.0339]); z = TL.swept(s, 'files/state/live/x.json.gz', gzip.compress(json.dumps(dict(a=1618.0339, b=5)).encode())); check('L5. (F16) a packed file of the export is opened, swept and packed again', json.loads(gzip.decompress(z)) == dict(a=X, b=5) and s.report()['hits'] == 1, z[:40])
    # F20: the harvest's box of the brain's facts, with amounts that the sweep would not look for (fewer than five digits)
    m = E.ACCTS.get('main') or E.LVB; st = m.status; h_ = dict((st or {}).get('harvest') or {}); r_ = dict(h_.get('real') or {}); r_['stats'] = dict(r_.get('stats') or {}, net_usd=57.25, kept=27.5, trades=3, win_pct=62.5); h_['real'] = r_
    try: m.status = dict(st or {}, harvest=h_); q = E.ai_ctx()['harvest']; check('L6. (F20) no amount of the harvest in the brain\'s facts, also one too short for the sweep; its counts and percents stay', q['real']['net_usd'] == q['real']['kept'] == X and q['real']['trades'] == 3 and q['real']['win_pct'] == 62.5, q)
    finally: m.status = st
    D = [f'2027-01-{i:02d}' for i in range(1, 9)]; y = E.ATR.build([dict(day=d, equity=1618.25 * (1 + i / 100), btc=.012, x_real=.38, x_v7=.4, price=PX * (1 + i / 300), hv_btc=.001, hv_cash=57.25, hv_share=.03, fees_usd=.5) for i, d in enumerate(D)], {d: 1618.25 * (1 + i / 100) for i, d in enumerate(D)}, {d: 1000. + i for i, d in enumerate(D)}, {d: 1000. + i for i, d in enumerate(D)})
    s = json.dumps(E.ATR.named(y), ensure_ascii=False, default=str); check('L7. (F09) the attribution\'s own table holds ratios of the account and no amount, so its tool lets nothing out under any rule', y['rows'] and not [w for w in ('1618', '57.25', '0.012', '0.001') if w in s] and not re.search(r'_usd"|"equity"', s), s[:500])


# ---------------------------------------------------------------- T: sentences
def t_text():
    P = scrub(); Q = {'גרש': "'", 'גרשיים': '"', 'U+05F4': '\u05f4', 'U+2033': '\u2033', 'U+201D': '\u201d'}; bad = {}
    for n, q in Q.items():
        if n == 'גרש': continue
        for s in (f'עלות 12.5 נ{q}ב', f'עלות 0.42 נק{q}ב', f'תגובה 350.5 מ{q}ש', f'נשאר 57.25 ועוד 12.5 נ{q}ב'):
            y = P.acct_text(s); w = s.replace('57.25', X)
            if y != w: bad[(n, s)] = y
    for q in ("'", '\u05f3', '\u2032', '\u2019'):
        for s in (f'אחרי 4.5 ש{q}', f'אחרי 12.5 דק{q}'):
            if P.acct_text(s) != s: bad[s] = P.acct_text(s)
    check('T1. (D12) a unit is known in every spelling of the sign inside a Hebrew short word', not bad, bad)
    keep = ['3 פוזיציות', '40 שכנים', '365 ימים', '128 עסקאות', '7 חתיכות', '3 positions', '40 neighbours', '128 trades', '7 pieces', 'positions: 3', 'שכנים: 40', 'עסקאות 128', 'ימים: 365', '12 days']; r = {s: P.acct_text(f'נשאר 57.25, {s}') for s in keep}
    check('T2. (D12) a count beside a counting word stays, before it or after it', all(v == f'נשאר {X}, {s}' for s, v in r.items()), {s: v for s, v in r.items() if v != f'נשאר {X}, {s}'})
    F = {'מתחת ל-90000$ אין קניות בחשבון': f'מתחת ל-{X}$ אין קניות בחשבון', 'החשבון מתחת ל-90000$, אין קניות': f'החשבון מתחת ל-{X}$, אין קניות', 'מעל 95,000$ בחשבון הקניות נחתכות': f'מעל {X}$ בחשבון הקניות נחתכות', 'מתחת ל-90000$ קונים שוב. החשבון בסדר': 'מתחת ל-90000$ קונים שוב. החשבון בסדר',
         'ההון של החשבון מתחת ל-90000$, אין קניות': f'ההון של החשבון מתחת ל-{X}$, אין קניות', 'ההון המרבי: מעל 95,000$ הקניות נחתכות בתקציב': f'ההון המרבי: מעל {X}$ הקניות נחתכות בתקציב', 'balance below 91,000 USD, buys stop': f'balance below {X} USD, buys stop', 'קנייה במחיר מתחת ל-90000$': 'קנייה במחיר מתחת ל-90000$', 'המחיר מעל 95,000$. היתרה בסדר': 'המחיר מעל 95,000$. היתרה בסדר', 'מחיר מתחת ל-90000$': 'מחיר מתחת ל-90000$'}
    r = {k: P.acct_text(k) for k in F}; check('T3. (D12) a border after above or below, as large as a price, is an amount when its sentence names the account, the budget or the balance, and a price when it does not', r == F, {k: v for k, v in r.items() if v != F[k]})
    S = [m for f_ in ('livebot.py', 'loop.py') for m in re.findall(r"f'[^'\n]*(?:הון|חשבון|תקציב)[^'\n]*מתחת ל[^'\n]*'", src(f_))]; check('T4. such sentences exist in the bot (what this protects)', len(S) >= 1, len(S)); print('     sentences with a border of the account:', len(S), flush=True)


# ---------------------------------------------------------------- R: the rules and the settings
def r_rules():
    import policy as POL
    ex = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); h = home(); json.dump(ex, open(f'{h}/config.example.json', 'w', encoding='utf-8'), ensure_ascii=False); P = PR.Privacy(h, price=lambda: PX)
    cf = json.loads(json.dumps(ex)); cf['live'] = dict(cf.get('live') or {}, max_equity_usd=123456., max_order_usd=4321.5, chase_minutes=17, stop_arm_pct=3.25); cf['risk'] = dict(cf.get('risk') or {}, max_btc_usd=54321.); cf['monthly_deposit'] = 777.; cf['my_own_number'] = 612.5; cf['fee_taker'] = .0021
    T = lambda c: json.loads(json.dumps(POL.table(c['live'], dict(max_btc_usd=(c.get('risk') or {}).get('max_btc_usd'))), ensure_ascii=False, default=str)); rows = T(cf); y = J(P, 'views/api_rules.json', dict(ok=True, n=len(rows), rows=rows, by_scope={}, note='x')); by = {r['key']: r for r in y['rows']}; o = {r['key']: r for r in rows}
    q = [k for k in o for f in ('lo', 'hi', 'default', 'values', 'type', 'he') if by[k].get(f) != o[k].get(f)]; check('R1. (D14) in the rules view the borders, the default and the text of every rule are constants and stay', len(o) > 200 and not q, q[:8])
    N = {k: by[k].get('now') for k in o}; same = [k for k in o if o[k].get('now') == o[k].get('default') and N[k] != o[k].get('now')]; check('R2. (D14) a value now that equals the default stays', not same, same[:8])
    want = {'live.max_equity_usd': X, 'live.max_order_usd': X, 'live.chase_minutes': 17, 'live.stop_arm_pct': 3.25}; g = {k: N.get(k) for k in want if k in N}; check('R3. (D14) dollars that the owner set are masked; a percent and a time that he set stay', len(g) >= 3 and all(g[k] == want[k] for k in g), g)
    C = json.loads(P.file('config.json', json.dumps(cf, ensure_ascii=False))); check('R4. (D14) the same rule for the copy of config.json', C['live']['max_equity_usd'] == C['live']['max_order_usd'] == C['risk']['max_btc_usd'] == C['monthly_deposit'] == C['my_own_number'] == X and C['live']['chase_minutes'] == 17 and C['live']['stop_arm_pct'] == 3.25 and C['live'].get('poll_sec') == cf['live'].get('poll_sec'), {k: C['live'].get(k) for k in ('max_equity_usd', 'max_order_usd', 'chase_minutes', 'stop_arm_pct')})
    S = PR.Privacy.setting; A = {('max_equity_usd', 100., 0.): False, ('core_band_min_usd', 25., 10.): False, ('cap_btc', .25, 0.): False, ('budget', 57., 100.): False, ('state_gen_hold_min', 30, 5): True, ('drop_pct', 7.5, 5.): True, ('w1_floor_bp', 40, 25): True, ('gone_reads', 4, 3): True, ('max_equity_usd', 0., 0.): True, ('some_number', 57., 1.): False}
    r = {k: S(k[0], k[1], k[2]) for k in A}; bad = {k: v for k, v in r.items() if v != A[k]}; check('R5. (D14) the unit at the end of a setting\'s name decides, and a name that says nothing is masked', not bad, bad)
    f = set().union(*(set(r) for r in rows)); unk = sorted(n for n in PR.RULE_OPEN if n not in f and not re.search(rf"\b{n}\b", src('policy.py') + src('engine.py'))); check('R6. every field that the rule calls a constant is a field of the registry', not unk, unk)
    z = J(P, 'views/api_rules.json', dict(ok=False, error='לא נקרא', left_usd=57.25)); check('R8. an answer of the rules view that holds no rows (an error) is cleaned by the account rule, not lost', z == dict(ok=False, error='לא נקרא', left_usd=X), z)
    d = [r['key'] for r, s in zip(T(dict(live={})), rows) for n in PR.RULE_OPEN if r.get(n) != s.get(n)]; check('R7. and none of them changes with the owner\'s settings', not d, d[:6])

    # second fix round (FIND-R6): the owner's own words in config.json
    S = 'יש לי 77123.45$ בחשבון ו-0.4321 ביטקוין'; W2 = f'יש לי {X}$ בחשבון ו-{X} ביטקוין'; cf = json.loads(json.dumps(ex)); cf['my_note'] = S; cf['live']['my_line'] = S; cf['my_box'] = dict(a=S, deep=[S, dict(b=S, pct=1.25, t='2027-01-15 10:00')]); cf['my_plan'] = 'קונה רק מתחת לממוצע, 0.15% בכל פעם, אחרי 3 ימים'; known = next(k for k, v in ex['_doc_V0.11'].items() if re.search(r'\d{3,}', str(v)))
    cf['_doc_V0.11'][known] = ex['_doc_V0.11'][known] + ' '; cf['multi'] = dict(cf['multi'], symbols=dict(why=S)); y = json.loads(P.file('config.json', json.dumps(cf, ensure_ascii=False)))
    check('R9. (D12) a text under a key that the example does not know is read like a note: the amounts in it go, at any depth and inside a list, and its words, percents, dates and counts stay', y['my_note'] == y['live']['my_line'] == W2 and y['my_box'] == dict(a=W2, deep=[W2, dict(b=W2, pct=1.25, t='2027-01-15 10:00')]) and y['my_plan'] == cf['my_plan'] and y['multi']['symbols'] == dict(why=W2), {k: y.get(k) for k in ('my_note', 'my_box', 'my_plan')})
    check('R10. a text under a key of the example stays as it is, and the example itself leaves unchanged', y['_doc_V0.11'][known] == cf['_doc_V0.11'][known] and json.loads(P.file('config.json', json.dumps(ex, ensure_ascii=False))) == ex, y['_doc_V0.11'][known][:200])


# ---------------------------------------------------------------- K: the documents
def k_docs():
    P, K = doc('PRIVACY.txt'), doc('KNOWN_LIMITS.txt'); C = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))['_doc_V0.11']; p, s = C['enforce.privacy'], C['enforce.security']
    check('K1. PRIVACY says what the sweep can and cannot say, that a real account\'s days leave as an index, and that folders lose their names', all(w in P for w in ('מקרית', 'מדד', 'שם התיקייה', 'numbers_not_looked_for')), [w for w in ('מקרית', 'מדד', 'שם התיקייה', 'numbers_not_looked_for') if w not in P])
    check('K2. KNOWN_LIMITS says what a number under a name of a price can still hide, and when the guardian tells', 'שדה ששמו אומר מחיר' in K and 'השומר' in K, 0)
    check('K3. the switches\' texts say the same', 'קבצים בשמם' in p and 'רשימת התנועות' in s, (p[-200:], s[-200:]))
    k = ' '.join(K.split()); g = {w: w in t for w, t in {'הודעות לטלפון': k, 'יכול להיות בהן סכום (הפקדה, משיכה, מילוי של פקודה': k, 'data/factory/state.json) לא חוזר ממנו בשחזור': k, 'הגיבוי המלא מחזיק אותו': k, 'וכל תנועה ברשימה מכסה תנועה אחת בלבד': k, 'קודם ניקוי ורק אחר כך קיצור': k, 'הודעה יכולה להכיל סכום': P, 'נקרא כמו הערה שכתבת': P, 'קודם ניקוי ואז קיצור': p, 'מכסה אחת בלבד': s}.items()}
    check('K4. (second fix round) KNOWN_LIMITS says that a phone message can hold an amount, that the register of ideas does not come back from the weekly copy, and that one told movement covers one; PRIVACY and the switches say their part', all(g.values()), [w for w, z in g.items() if not z])


sect('P_harness', p_harness)
sect('G_guard', g_guard)
sect('G_same', g_same)
sect('A_ai', a_ai)
sect('F_files', f_files)
sect('N_names', n_names)
sect('C_cut', c_cut)
sect('I_sleeves', i_sleeves)
sect('S_sweep', s_sweep)
sect('O_senders', o_senders)
sect('L_lines', l_lines)
sect('T_text', t_text)
sect('R_rules', r_rules)
sect('K_docs', k_docs)
sect('P_pair', p_pair)

for d in TMP: shutil.rmtree(d, ignore_errors=True)
print('FAILED ' + str(len(FAILED)) + ': ' + str(FAILED) if FAILED else 'FAILED: 0', flush=True)
sys.stdout.flush(); os._exit(1 if FAILED else 0)
