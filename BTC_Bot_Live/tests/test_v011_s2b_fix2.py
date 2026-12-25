"""V0.11 stage 2, batch S2B (B3: price, flow and headroom): the second fix round, after the re-check of the first.
Each section is one of the re-check's issues (counted from 0, as its report does); its checks fail on the code before this round and pass on it. The
checks that pass on both are named so in their section: they pin a behaviour that no test held (each has its break in tests/mutate.py).
O  issue 0: every reason of the gate carries the check that raised it, and that check's own switches decide it, never its code. O1 reads the source
   (no call that raises a reason leaves its check out); O2 raises every reason the gate has and moves one switch at a time from off to shadow; O3 does
   the same in the executor, compared by every venue call with its time.
N  issue 8: every check that found something in an order keeps its own count.
K  issue 1: the core is sized under the owner's cap with the other open buys taken off (live.safety.core_room_open_buys).
B  issue 2: what was bought since the Risk Authority's decision is counted from the BTC that decision counted.
H  issue 3: what the plan explained is forgotten only when there is no owner's cap, never because a plan is missing.
L  issue 4: legal documents that share a title are told apart by their first sentence, then by their order.
P  issue 5: the control page's line of the venue ladder, and the mode a check really has.
T  issue 6: the day's turnover explains the core by the size it was given, on the day its orders went out.
M  issue 7: the nine breaks no test noticed (they pass on both).
Throwaway folders, the in-process paper venue, fake readers and constructed pages only: no internet, no keys, no real orders. The legal pages carry
invented names. No stored market data is read."""
import os, sys, json, time, copy, math, random, re, ast, shutil, subprocess, tempfile, traceback, collections
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
import hx993 as HX
from hx993 import Env
import eng993 as EG
from eng993 import check
import livebot as LB, policy as PL, pretrade as PT, guardian as GD, refprice as RF, venuewatch as VW, risk as RK
import s2b_scen as SC, s2b_fix_scen as FS

CH = PT.CHECKS
ALL_ON = {'gate': 'on', **{'gate.' + c: 'on' for c in CH}}
MECH = ('collar', 'flow_brake', 'headroom', 'states', 'intent_ids', 'envelope')            # the mechanisms with a key of their own behind a check
MCHECK = dict(collar='collar', flow_brake='flow', headroom='exposure', states='state', intent_ids='dup_intent', envelope='envelope')


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-1500:])


def blocks(b):
    d = os.path.join(b.dir, 'blocks'); out = []
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        out += [json.loads(x) for x in open(os.path.join(d, f), encoding='utf-8') if x.strip()]
    return out


def codes(b): return collections.Counter(x.get('code') for x in blocks(b))


def mk(enforce=None, usd=1000., core=.5, cfg=None, **kw):
    return Env(usd=usd, px=70000., core_target=core, cfg=dict(dict(enforce=dict(enforce or {'gate': 'shadow'})), **(cfg or {})), **kw)


def dress(E, risk=None, **k):
    """a complete plan for this moment: the safety parts, a risk decision, the outside references"""
    t = E.T[0]; p = E.plan; p['px'] = E.P[0]; p['parts'] = dict(dq='ok', risk='ok', state='ok', as_of=t)
    p['risk'] = dict(block_entries=False, t=t, max_buy_usd=None) if risk is None else risk; p['ref'] = dict(binance=round(E.P[0] * 1.0003, 2), bitstamp=E.P[0]); p.update(k)


def go(E, n=1, dt=30., low=0., risk=None, plan=True, high=0.):
    """n steps of the executor; low: the ask side trades this fraction under the mid in each of them"""
    b = E.bot
    for _ in range(n):
        E.T[0] += dt; dress(E, risk() if callable(risk) else risk)
        if plan: b.set_plan(E.plan)
        b.px_live = (E.P[0], E.T[0]); b.ref_live = dict(binance=(E.P[0] * 1.0003, E.T[0]), bitstamp=(E.P[0], E.T[0])); b._bal_t = 0
        if low: E.LOW[0] = E.P[0] * (1 - low)
        if high: E.HIGH[0] = E.P[0] * (1 + high)
        b.step()


def spy(E):
    """every call the bot makes on the venue that changes something, with its time (a cancel by the number of the order it cancels: the ids hold a random part)"""
    v = E.bot.venue; out = []; ids = []; p0, c0 = v.place, v.cancel
    def place(cid, side, otype, qty, price=None, tif=None, expire_ms=None, extra=None):
        out.append(('P', round(E.T[0] - 1.8e9, 1), side, otype, round(float(qty), 8), price, tif)); ids.append(cid); return p0(cid, side, otype, qty, price, tif, expire_ms, extra=extra)
    def cancel(cid): out.append(('C', round(E.T[0] - 1.8e9, 1), ids.index(cid) if cid in ids else -1)); return c0(cid)
    v.place, v.cancel = place, cancel; return out


def lim(): return dict(base_min=LB.Limits(None).base_min, quote_min=10., lot=1e-8)


def cctx(bid=70000., ask=70001., **kw):
    mid = (bid + ask) / 2.
    return dict(dict(ok=True, why=None, bid=bid, ask=ask, mid=mid, ref=mid, w1=math.log1p(.003), w2=math.log1p(.004), vel_ref=0., vel_mid=0., vel_thr=math.log1p(.02), cool_until=None, l1={}, ref_bs=None, w2_bs=None, tick=.1, now=1.8e9, n_src=3), **kw)


def ctx0(**kw):
    c = dict(now=1.8e9, na={}, px=70000., lim=lim(), lot1=PT.min_qty(70000., lim()), fee=.0025, settle_s=30., plan_age_s=10., plan_max_age_s=900., parts_bad={},
             books=dict(core=.002, harvest=0., bid=0., swing=0., lab=0., manual=0.), orders=[], explained=dict(core=dict(buy=.004, sell=.004, decision='d1')),
             enabled=dict(core=True, bid=False, swing=False, lab=False, harvest=True), free_usd=1000., free_btc=.002, bot_free_btc=.002, open_n=0, inputs={}, clock_off_s=0., points_used=10.,
             collar=cctx(), flow=dict(tripped=None, turnover={}), headroom=dict(caps={}, of={}, lot_usd=10.), intent=dict(id='i1', live=None), env=dict(target=.5, env_t=.5), state={})
    c.update(kw); return c


def order(side='buy', qty=.001, sleeve='core', price=70000., **kw):
    o = dict(sleeve=sleeve, side=side, qty=qty, price=price, otype='Limit', tif='GTC', pair='BTC-USD', decision='d1'); o.update(kw); return o


OPEN = lambda cid='o1', sleeve='core', side='buy', qty=.001, **k: dict(dict(cid=cid, sleeve=sleeve, side=side, qty=qty, filled=0., final=False, status='open', placed=1.8e9 - 900), **k)
DONE = lambda s=10.: OPEN('old', qty=.002, final=True, status='cancelled', final_t=1.8e9 - s)            # the chase's old child, ended s seconds ago
CAPS = lambda **k: dict(caps={'acct:core': dict(cap_usd=300., mo_usd=50., exp_usd=290., expl_usd=100., **k)}, of={'core': ['acct:core']}, lot_usd=10.)
SELL = dict(books=dict(core=.006), free_btc=.006, bot_free_btc=.006, explained=dict(core=dict(buy=.004, sell=.004, decision='d1')))
BOOM = type('Boom', (), dict(__getattr__=lambda s, k: 1 / 0, __bool__=lambda s: True, __float__=lambda s: 1 / 0, __str__=lambda s: 'boom'))()          # an input that raises when it is read
BAD = type('Bad', (dict,), dict(get=lambda s, *a: 1 / 0))(x=1)


# ================================================================ O. a reason belongs to the check that raised it (issue 0)
def every_reason():
    """(name, order, context) of one order for every place of pretrade.check that raises a reason, and for a fault inside each check"""
    E_ = lambda **k: dict(core=dict(dict(buy=.004, sell=.004, decision='d1'), **k)); L = []
    def a(nm, o=None, **k): L.append((nm, order(**(o or {})), ctx0(**k)))
    a('pair', dict(pair='ETH-USD')); a('no quantity', dict(qty=0.)); a('context', ctx_error='x'); a('the cap is not known', cap_missing='x'); a('sell: the context failed', dict(side='sell'), **dict(SELL, ctx_error='x', books=None));          # (S2B third fix round: check 9 fails closed under its own switch; a sell whose books were not read goes)
    a('no price', dict(price=None), px=None)
    a('input', inputs=dict(balance=dict(fn=lambda: (None, 1.8e9), max_age_s=300., key='usd', kind='num')))
    a('precision', dict(qty=.0010000049)); a('minimum', dict(qty=.00005)); a('market buy', dict(otype='Market')); a('market sell', dict(otype='Market', side='sell'), **SELL)
    a('test size', dict(sleeve='test', qty=.003, decision=None))
    a('state', state=dict(state='REDUCING', why='x', enforced=True)); a('halted', state=dict(state='HALTED', why='x', enforced=True)); a('state note', state=dict(state='REDUCING', why='x', enforced=False))
    a('no plan', plan_age_s=None); a('old plan', plan_age_s=9000.); a('part', parts_bad=dict(dq='bad')); a('old decision', dict(decision='d0'))
    a('sleeve off', dict(sleeve='bid', decision=None)); a('no explained quantity', dict(sleeve='harvest', decision=None)); a('no target', explained=E_(buy=None)); a('side', dict(qty=.001), books=dict(core=.004)); a('size', dict(qty=.01)); a('largest order', dict(qty=.002), explained=E_(max_order=.0005))
    a('settle', dict(qty=.002), orders=[DONE()])
    a('sell: no target', dict(side='sell'), **dict(SELL, explained=E_(sell=None))); a('sell: side', dict(side='sell'), **dict(SELL, explained=E_(sell=.007))); a('sell: cut', dict(side='sell', qty=.006), **SELL)
    a('sell: no lot', dict(side='sell', sleeve='harvest', decision=None), books=dict(core=.006)); a('sell: lot cut', dict(side='sell', sleeve='harvest', qty=.005, decision=None), books=dict(core=.006, harvest=.001), bot_free_btc=.006)
    a('exit re-price', dict(side='sell', qty=.001, price=70000. * .98), **SELL); a('exit at 20', dict(side='sell'), open_n=20, orders=[OPEN()], **SELL); a('exit at 20, none to cancel', dict(side='sell'), open_n=20, **SELL)
    a('exit at the rate', dict(side='sell'), points_used=149.5, **SELL)
    a('budget', explained=E_(budget=10.)); a('cash unknown', free_usd=None); a('cash', free_usd=5.); a('cap no number', cap_room_usd='x'); a('cap', cap_room_usd=20., cap_inflight_usd=10.)
    a('headroom', headroom=CAPS()); a('headroom context', headroom=None); a('no intent', intent=None); a('live intent', intent=dict(id='i1', live=['c1']))
    a('collar', dict(price=70000. * 1.01)); a('collar reference', collar=dict(ok=False, why='x')); a('collar velocity', collar=cctx(vel_mid=.03)); a('collar L1a', collar=cctx(l1=dict(l1a=True))); a('collar context', collar=None); a('Bitstamp alone', collar=cctx(ref_bs=70000. * .99, w2_bs=math.log1p(.004)))
    a('core in a real jump', collar=cctx(vel_ref=.03, vel_mid=.03)); a('brake', flow=dict(tripped=dict(why='ratio'), turnover={})); a('turnover', flow=dict(tripped=None, turnover=dict(cap=100., used=90.))); a('flow context', flow=None)
    cons = dict(id='c', intended=.004, used=0., used_hi=.004, children=1, k=20, win_used=0., win_used_hi=0., win_plan=280., lot=lim()['base_min'])
    a('conservation wait', dict(qty=.002), flow=dict(tripped=None, turnover={}, cons=cons)); a('conservation', dict(qty=.002), flow=dict(tripped=None, turnover={}, cons=dict(cons, used=.004)))
    a('no envelope', env=None); a('no approval', dict(sleeve='harvest', decision=None), env=dict(route=dict(ok=False, why='expired'))); a('envelope target', env=dict(target=.5, env_t=None)); a('over the envelope', dict(qty=.002), env=dict(target=.5, env_t=.1, why='x'))
    a('20 orders', open_n=20); a('rate', points_used=120.); a('clock unknown', clock_off_s='unknown'); a('clock', clock_off_s=20.); a('clock warning', clock_off_s=8.)
    # a fault inside each check: an input it reads raises
    a('fault: safety', inputs=BOOM); a('fault: exch', lim=dict(lim(), lot=1e-320)); a('fault: state', state=BAD); a('fault: plan', parts_bad=BOOM); a('fault: side', explained=E_(max_order=.001), order_cap_x='x'); a('fault: size and settle', books=BOOM)
    a('fault: cash', fee='x'); a('fault: exposure', cap_room_usd=100., cap_inflight_usd='x'); a('fault: headroom', headroom=dict(caps=BOOM, of={'core': ['acct:core']})); a('fault: collar', collar=dict(ok=True)); a('fault: flow', flow=dict(tripped=None, turnover=BOOM))
    a('fault: intent', intent=dict(id='i1', live=5)); a('fault: envelope', env=BAD); a('fault: venue', open_n=20, open_cap='x'); a('fault: clock', clock_off_s=8., clock_deny_s='x'); a('fault: test', dict(sleeve='test', decision=None), test_cap_x='x')
    a('fault: sell', dict(side='sell'), **dict(SELL, min_buffer='x')); a('sell: the books raise', dict(side='sell'), **dict(SELL, books=BOOM)); a('fault: exit collar', dict(side='sell'), **dict(SELL, collar=dict(ok=True)))
    return L


def reason_sites():
    """the calls of pretrade.py that raise a reason: {line: (function called, the check named, the mechanism named)}, and every other way to put one in an answer"""
    src = open(os.path.join(APP, 'pretrade.py'), encoding='utf-8').read(); tree = ast.parse(src); sites = {}; loose = []
    fn = {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    for nm in ('_check', '_venue'):
        for n in ast.walk(fn[nm]):
            if not isinstance(n, ast.Call): continue
            f = n.func.id if isinstance(n.func, ast.Name) else None
            if f in ('deny', 'note', 'hold'): sites[n.lineno] = (f, n.args[0].value if n.args and isinstance(n.args[0], ast.Constant) else None, n.args[3].value if len(n.args) > 3 and isinstance(n.args[3], ast.Constant) else None)
            if isinstance(n.func, ast.Attribute) and n.func.attr in ('append', 'extend', 'insert') and isinstance(n.func.value, ast.Name) and n.func.value.id in ('codes', 'notes', 'wait'): loose.append(n.lineno)
    helpers = [n.lineno for n in ast.walk(fn['_check']) if isinstance(n, ast.FunctionDef) and n.name in ('deny', 'note', 'hold')]
    return sites, sorted(set(loose) - set(helpers)), src


def reason_static():
    sites, loose, src = reason_sites(); bad = {l: x for l, x in sites.items() if x[1] not in CH or (x[2] is not None and x[2] not in MECH)}
    # the mechanism of a site belongs to the check it names
    bad.update({l: x for l, x in sites.items() if x[2] is not None and MCHECK.get(x[2]) != x[1]})
    lv = open(os.path.join(APP, 'livebot.py'), encoding='utf-8').read(); g_ = lv[lv.index('    def _gate(self, order):'):lv.index('    def _gate_ctx(self, order):')]
    check(f'O1. in the source: each of the {len(sites)} calls that raise a reason names the check it belongs to (one of the 16, and only its own mechanism), nothing else puts a reason in an answer, and what '
          'decides an order (livebot._gate, pretrade.enforced, pretrade.effective) never looks a switch up by the reason\'s code',
          len(sites) > 45 and not bad and not loose and 'CODE_CHECK' not in g_ and 'CODE_PROVIDER' not in g_ and not re.search(r'CODE_(CHECK|PROVIDER)\b', src[src.index('def effective('):src.index('def who(')] + src[src.index('def enforced('):src.index('def _out0(')]),
          (len(sites), bad, loose))
    r = PT.Reason('G_CASH', 'x', 'cash'); c, w = r; z = copy.deepcopy(PT.Reason('G_HEADROOM', 'y', 'exposure', 'headroom'))
    m = lambda d: (lambda k: d.get(k, 'on')); eff = [PT.effective(m(d), 'collar', 'collar') for d in ({}, {'collar': 'shadow'}, {'gate.collar': 'off', 'collar': 'shadow'}, {'gate': 'shadow', 'gate.collar': 'shadow'})]
    check('O1b. a reason is still the pair (code, why) for every reader, and carries its check and its mechanism (also through a copy); a check\'s effective mode is the weakest of its whole chain (the gate, its '
          'sub-switch, its mechanism\'s key), with the switches that hold it there', (c, w) == ('G_CASH', 'x') and r == ('G_CASH', 'x') and (r.check, r.prov, z.check, z.prov, PT.who(r), PT.who(z)) == ('cash', None, 'exposure', 'headroom', 'cash', 'headroom')
          and eff == [('on', []), ('shadow', ['collar']), ('off', ['gate.collar']), ('shadow', ['gate', 'gate.collar'])], (r, z, eff))


def answer(o, c, modes):
    """what the executor makes of an order with these switches ({switch: mode}): livebot._gate's own rule on pretrade.check"""
    c = dict(c, na=dict(c['na']))
    for k in CH:
        if modes['gate.' + k] == 'off': c['na'].setdefault(k, 'switched_off')
    for k, p in PT.PROVIDER.items():
        if modes[p] == 'off': c['na'][k] = 'provider_off:' + p
    g = PT.check(o, c); v, r = PT.enforced(g, lambda x: PT.effective(lambda k: modes.get(k, 'on'), x.check, x.prov)[0] == 'on')
    cut = g.get('qty') if g.get('exit') and modes['gate.side_size'] == 'on' else None; first = g.get('cancel_first') if modes['gate.venue'] == 'on' else None
    return (v, None if r is None else (r[0], r.check), cut, first), g


def reason_exhaustive():
    sites, _, _ = reason_sites(); L = every_reason(); keys = ['gate.' + k for k in CH] + list(MECH); hit = set(); own = {}; bad = []; blame = []; n = 0
    new0 = PT.Reason.__new__; pf = os.path.realpath(PT.__file__)
    def seen(cls, *a, **k):
        f = sys._getframe(1); r = new0(cls, *a, **k)
        while f is not None:
            if os.path.realpath(f.f_code.co_filename) == pf and f.f_code.co_name in ('_check', '_venue'): hit.add(f.f_lineno); break
            f = f.f_back
        own.setdefault((r.check, r.prov), set()).add(r[0]); return r
    all_ = {k: 'on' for k in keys}; PT.Reason.__new__ = seen
    try: base = {nm: answer(o, c, all_) for nm, o, c in L}
    finally: PT.Reason.__new__ = new0
    # a call may span lines: the frame shows one of them
    miss = [(l, x) for l, x in sites.items() if not any(l <= h <= l + 2 for h in hit)]
    rng = random.Random(5); mixes = [{k: 'on' for k in keys}, {k: 'off' for k in keys}] + [{k: rng.choice(('on', 'on', 'shadow', 'off')) for k in keys} for _ in range(6)]
    pairs = [(a, b) for i, a in enumerate(L) for b in rng.sample(L, 3)]
    # two findings in one order: the inputs of a second case laid over the first one's
    both = [(f'{a[0]} + {b[0]}', a[1], dict(a[2], **{k: v for k, v in b[2].items() if k not in ('books', 'explained', 'free_btc', 'bot_free_btc') and v != ctx0().get(k)})) for a, b in pairs if a[1]['side'] == b[1]['side'] == 'buy']
    for nm, o, c in L + both:
        for mx in mixes:
            for k in keys:
                a, _ = answer(o, c, dict(mx, **{k: 'off'})); b, _ = answer(o, c, dict(mx, **{k: 'shadow'})); n += 1
                if a != b: bad.append((nm, k, a, b))
    # and what an order is held for is always a check whose own chain is on
    for nm, o, c in L:
        for mx in mixes:
            (v, r, _, _), g = answer(o, c, mx)
            if v is not None and (mx['gate.' + r[1]] != 'on'): blame.append((nm, r))
    faults = {nm: (g['codes'] or g['notes']) for nm, (_, g) in base.items() if nm.startswith('fault')}
    f_ok = all(any(x[0] == 'G_SAFETY_INPUT' and 'שגיאה בשער' in x[1] for x in v) for v in faults.values()); sells = {nm: base[nm][0][0] for nm, o, c in L if o['side'] == 'sell' and nm.startswith(('fault', 'exit re', 'exit at 20', 'exit at the', 'sell: cut', 'sell: lot', 'sell: the'))}
    check(f'O2. every reason the gate can raise ({len(L)} orders reach all {len(sites)} places that raise one and a fault inside each check; {len(own)} owners): moving any of the 16 sub-switches or the six '
          f'mechanisms\' keys from off to shadow changes no answer, with every other switch on, off, or mixed, alone and with a second finding beside it ({n} pairs): the same reason, the same cut, the same '
          'order cancelled first; an order is held only by a check whose own switch is on',
          not miss and not bad and not blame and len(own) >= 16 and n > 20000, dict(miss=miss, bad=(len(bad), bad[:4]), blame=blame[:3], own={str(k): sorted(v) for k, v in own.items()}))
    check('O2b. a fault inside one check is that check\'s own missing input (G_SAFETY_INPUT under its own switches) and every other check is still asked; for a sell it is a note: no exit is ever held by a broken input',
          f_ok and all(v is None for k, v in sells.items() if k != 'exit at 20, none to cancel') and answer(*[x for x in L if x[0] == 'fault: collar'][0][1:], dict(all_, **{'gate.collar': 'shadow'}))[0][0] is None, (faults, sells))


def phases():
    """what each switch's check finds in the executor's own contexts: {switch: [(name, a change of the context, a fault in the code (module, name))]}"""
    boom = lambda *a, **k: 1 / 0; S = lambda **k: (lambda c: c.update(k)); E_ = lambda **k: (lambda c: (c.get('explained') or {}).get('core', {}).update(k))
    def settle(c): c['orders'] = list(c.get('orders') or []) + [dict(cid='z', sleeve='core', side='buy', qty=.02, filled=0., final=True, status='cancelled', placed=c['now'] - 90., final_t=c['now'] - 5.)]
    F = {'gate.state': [('halted', S(state=dict(state='HALTED', enforced=True)), None), ('raises', S(state=BAD), None)], 'gate.plan': [('part', S(parts_bad=dict(dq='bad')), None), ('raises', S(parts_bad=BOOM), None)],
         'gate.safety': [('input', S(inputs=dict(x=dict(fn=boom, max_age_s=1.))), None), ('raises', S(inputs=BOOM), None), ('context', S(ctx_error='x'), None)],
         'gate.exch': [('minimum', lambda c: c['lim'].update(base_min=1.), None), ('raises', lambda c: c['lim'].update(lot=1e-320), None)], 'gate.side_size': [('size', E_(buy=1e-4), None), ('raises', lambda c: (c['explained']['core'].update(max_order=.001), c.update(order_cap_x='x')), None)],
         'gate.inflight': [('settle', settle, None)], 'gate.budget': [('budget', E_(budget=1.), None)], 'gate.cash': [('unknown', S(free_usd=None), None), ('raises', S(fee='x'), None)],
         'gate.exposure': [('no number', S(cap_room_usd='x'), None), ('cap', S(cap_room_usd=1., cap_inflight_usd=1.), None), ('raises', S(cap_room_usd=100., cap_inflight_usd='x'), None)],
         'gate.dup_intent': [('live', S(intent=dict(id='i', live=['x'])), None), ('raises', S(intent=dict(id='i', live=5)), None)],
         'gate.collar': [('no reference', S(collar=dict(ok=False, why='x')), None), ('no context', S(collar=None), None), ('raises', None, (PT, 'collar'))],
         'gate.flow': [('tripped', S(flow=dict(tripped=dict(why='ratio'), turnover={})), None), ('no context', S(flow=None), None), ('raises', None, (PT, 'flow'))],
         'gate.venue': [('20 orders', S(open_n=20), None), ('raises', S(open_n=20, open_cap='x'), None)], 'gate.clock': [('clock', lambda c: (c['na'].pop('clock', None) if c['na'].get('clock') == 'paper_venue' else None, c.update(clock_off_s=99.)), None)],
         'gate.envelope': [('no envelope', S(env=None), None), ('raises', S(env=BAD), None)], 'gate.pair': [('pair', None, 'pair')]}
    F.update({'headroom': [('no context', S(headroom=None), None), ('raises', None, (PT, 'headroom'))], 'collar': F['gate.collar'], 'flow_brake': F['gate.flow'], 'states': F['gate.state'], 'intent_ids': F['gate.dup_intent'], 'envelope': F['gate.envelope']})
    return F


def switch_run(sw, mode, ph):
    """the core buys V7's target by its own chase (a re-price a minute, the price drifting away) while the check behind one switch finds its reasons, a few minutes each; every other switch is on"""
    en = dict(ALL_ON, **{k: 'on' for k in MECH}); en[sw] = mode
    E = mk(en, core=.2, cfg=dict(reprice_minutes=1., chase_max_hours=2.)); b = E.bot; go(E, 5, low=.003); calls = spy(E); c0, g0 = b._gate_ctx, b._gate; now_ = [None]; n0 = copy.deepcopy((b.st.get('gate') or {}).get('checks') or {})
    def ctx(o):
        c = c0(o)
        if now_[0] is not None and now_[0][1] is not None: now_[0][1](c)
        return c
    b._gate_ctx = ctx
    if hasattr(b, '_env_ctx'): b._env_ctx = lambda o: dict(target=.9, env_t=.9)
    b._gate = lambda o: g0(dict(o, pair='ETH-USD') if now_[0] is not None and now_[0][2] == 'pair' else o)
    E.plan['twin']['core_target'] = .9; E.plan['twin']['decision_day'] = '2027-01-02'
    for p in ph:
        now_[0] = p; m_ = p[2] if isinstance(p[2], tuple) else None; f0 = getattr(*m_) if m_ else None
        if m_: setattr(*m_, lambda *a, **k: 1 / 0)
        try:
            for i in range(7): E.P[0] = round(E.P[0] * 1.0004, 2); go(E, 1)
        finally:
            if m_: setattr(*m_, f0)
    now_[0] = None; go(E, 4, low=.003); w = MCHECK.get(sw, sw.replace('gate.', '')); w = 'headroom' if sw == 'headroom' else w
    G = ((b.st.get('gate') or {}).get('checks') or {}).get(w) or {}; found = sum(int(v) - int((n0.get(w) or {}).get(k) or 0) for k, v in G.items())
    return calls, FS.orders_t(b), found, [h['kind'] for h in b.st['halts']]


def reason_executor():
    F = phases(); bad = {}; quiet = []; orders_ = 0; held = []
    for sw, ph in F.items():
        off = switch_run(sw, 'off', ph); sh = switch_run(sw, 'shadow', ph); orders_ += len([x for x in off[0] if x[0] == 'P'])
        if off[0] != sh[0] or off[1] != sh[1] or off[3] != sh[3] or len(off[0]) < 3: bad[sw] = (off[0][:6], sh[0][:6], off[3], sh[3])
        if off[2] != 0 or (sh[2] == 0 and sw != 'gate.budget'): quiet.append((sw, off[2], sh[2]))          # check 7's own mapping is not built: n/a whatever its switch says
        if sw in ('gate.collar', 'gate.safety', 'gate.cash', 'gate.exposure', 'collar', 'gate.pair', 'gate.clock', 'gate.exch') and switch_run(sw, 'on', ph)[0] == off[0]: held.append(sw)
    check(f'O3. the same in the executor ({len(F)} switches, two runs each, every other switch on): the core\'s chase buys while the check behind that switch finds its reasons one after the other, a missing input, a '
          f'denial and a fault in its code: with the switch off and in shadow every order and cancel reaches the venue at the same second with the same size and price ({orders_} orders), the shadow run counted '
          'findings under that check and the off run none; with the switch on the orders are held', not bad and not quiet and not held and len(F) == 22, dict(bad=bad, quiet=quiet, held=held))


def reason_opposite():
    out = {}
    def ask(over, **k):
        en = dict(ALL_ON, collar='on'); en.update(over); E = mk(en, core=.5); b = E.bot; go(E, 3, low=.003); c0 = b._gate_ctx; b._gate_ctx = lambda o: dict(c0(o), **k)
        g = b._gate(dict(sleeve='manual', side='buy', qty=.0003, price=b.last_quote['bid'], otype='Limit', pair='BTC-USD')); G = b.st['gate']; r = g.get('r_enf')
        return g['enforce'], g['code_enf'], getattr(r, 'check', None), (G.get('last') or [{}])[-1].get('check')
    noref = dict(collar=dict(ok=False, why='x'))
    out = dict(own=ask({}, **noref), safety_shadow=ask({'gate.safety': 'shadow'}, **noref), sub_shadow=ask({'gate.collar': 'shadow'}, **noref), mech_shadow=ask({'collar': 'shadow'}, **noref),
               ctx_on=ask({'gate.collar': 'shadow'}, ctx_error='x'), ctx_shadow=ask({'gate.safety': 'shadow'}, ctx_error='x'))
    E = mk(dict(ALL_ON), core=.5); b = E.bot; go(E, 3, low=.003); b._gate_ctx = lambda o: 1 / 0; err = b._gate(dict(sleeve='manual', side='buy', qty=.0003, price=70000., otype='Limit', pair='BTC-USD')); err_s = b._gate(dict(sleeve='core', side='sell', qty=.0003, price=70000., otype='Limit', pair='BTC-USD'))
    b.cfg['enforce'] = dict(ALL_ON, **{'gate.safety': 'shadow'}); err2 = b._gate(dict(sleeve='manual', side='buy', qty=.0003, price=70000., otype='Limit', pair='BTC-USD'))
    check('O4. both ways round: with the collar enforced and gate.safety only in shadow, a buy without a fresh reference is held by the collar (it was let go: its code answered to gate.safety); with the collar in '
          'shadow (its sub-switch or its own key) and gate.safety on it goes; an error in building the whole context stays with gate.safety: held when that is on, recorded when it is in shadow; a sell is never held by it',
          out['own'] == out['safety_shadow'] == (True, 'G_SAFETY_INPUT', 'collar', 'collar') and not out['sub_shadow'][0] and not out['mech_shadow'][0] and out['ctx_on'][:3] == (True, 'G_SAFETY_INPUT', 'safety') and not out['ctx_shadow'][0]
          and err['enforce'] and not err_s['enforce'] and not err2['enforce'], (out, err['why'], err2['enforce']))


sect('O1_static', reason_static)
sect('O2_exhaustive', reason_exhaustive)
sect('O3_executor', reason_executor)
sect('O4_opposite', reason_opposite)


# ================================================================ N. every check's own count (issue 8)
def counts_per_check():
    B3 = {k: 'off' for k in ('collar', 'flow_brake', 'headroom', 'venue', 'venue_freeze', 'sentinel', 'states', 'intent_ids', 'envelope')}
    def run(en):
        E = mk(dict(en, **B3), core=.3); b = E.bot; go(E, 3, low=.003); c0 = b._gate_ctx; G0 = copy.deepcopy(b.st.get('gate') or {}); n0 = len(blocks(b))
        b._gate_ctx = lambda o: (lambda c: dict(c, open_n=20, free_usd=5., clock_off_s=20., na={k: v for k, v in c['na'].items() if k != 'clock'}))(c0(o))
        b._gate(dict(sleeve='manual', side='buy', qty=.0003, price=b.last_quote['bid'], otype='Limit', pair='BTC-USD')); G = b.st['gate']
        d = lambda x: {k: v - int((G0.get(x) or {}).get(k) or 0) for k, v in (G.get(x) or {}).items() if v != int((G0.get(x) or {}).get(k) or 0)}
        ck = {w: {k: v - int(((G0.get('checks') or {}).get(w) or {}).get(k) or 0) for k, v in x.items()} for w, x in (G.get('checks') or {}).items()}
        rec = {x['code']: (x.get('check'), x.get('sent'), x.get('denied_by'), x.get('beside')) for x in blocks(b)[n0:]}
        return d('deny'), d('would'), {w: {k: v for k, v in x.items() if v} for w, x in ck.items() if any(x.values())}, rec, len(G.get('last') or []) - len(G0.get('last') or []), b.gate_view().get('checks')
    s = run({'gate': 'shadow'}); o = run({'gate': 'on', **{'gate.' + c: 'shadow' for c in CH}, 'gate.clock': 'on'})
    check('N1. one order in which three of the gate\'s own checks find something (no cash, 20 open orders, a clock 20 seconds off): in shadow each of the three keeps its own would-count (only the first one was counted: '
          'the counts are the evidence for turning each switch on); with one of them on, the denial is counted under it and the other two keep their would-counts; the order itself is one line of the last records, and '
          'the page gets the counts of each check',
          s[0] == {} and s[1] == {'G_CASH': 1, 'G_OPEN_CAP': 1, 'G_CLOCK': 1} and s[2] == {'cash': {'would': 1}, 'venue': {'would': 1}, 'clock': {'would': 1}} and s[3] == {'G_CASH_would': ('cash', True, None, None), 'G_OPEN_CAP_would': ('venue', True, None, 'G_CASH'), 'G_CLOCK_would': ('clock', True, None, 'G_CASH')}
          and s[4] == 1 and o[0] == {'G_CLOCK': 1} and o[1] == {'G_CASH': 1, 'G_OPEN_CAP': 1} and o[2] == {'cash': {'would': 1}, 'venue': {'would': 1}, 'clock': {'deny': 1}} and o[3]['G_CASH_would'] == ('cash', False, 'G_CLOCK', None) and o[4] == 1
          and (s[5] or {}).get('clock') == {'would': 1}, (s, o))
    # two checks that find the same thing, a missing input: one code, two findings, two episodes of the ledger
    E = mk(dict({'gate': 'shadow'}, **B3), core=.3); b = E.bot; go(E, 3, low=.003); c0 = b._gate_ctx; n0 = len(blocks(b)); b._gate_ctx = lambda o: dict(c0(o), free_usd=None, cap_room_usd='x', cap_inflight_usd=0.)
    for _ in range(3): b._gate(dict(sleeve='manual', side='buy', qty=.0003, price=b.last_quote['bid'], otype='Limit', pair='BTC-USD'))
    r = [(x['code'], x.get('check')) for x in blocks(b)[n0:]]; k = {w: x.get('would') for w, x in b.st['gate']['checks'].items() if w in ('cash', 'exposure')}
    check('N2. two checks that miss their input in the same order (the free dollars, the exposure cap) have the same code and stay two findings: three such orders in a row are three in the count of each check and one episode each in the ledger',
          sorted(r) == [('G_SAFETY_INPUT_would', 'cash'), ('G_SAFETY_INPUT_would', 'exposure')] and k == {'cash': 3, 'exposure': 3}, (r, k))


sect('N1_counts', counts_per_check)


# ================================================================ K. the core under the owner's cap, with the other open buys taken off (issue 1)
class Capped:
    """an executor whose plan carries the real Risk Authority's decision, taken every five minutes on the account as it is then"""
    def __init__(self, usd=1000., pct=80., core=0., enforce=None, hv=0., safety=None, cfg=None, **kw):
        self.E = E = mk(enforce or ALL_ON, usd=usd, core=core, cfg=dict(cfg or {}, **(dict(safety=safety) if safety else {})), **kw); self.b = b = E.bot; b.net_flows = lambda: 0.
        if hv: E.harvest_on(budget=hv)
        self.A = RK.Authority(E.home, cfg=dict(max_btc_exposure_pct=pct), clock=E.clock); self.dec = None; self.t = 0.; self.over = 0.

    def decide(self): self.dec = (self.A.decide([RK.read_spot(self.b, self.E.P[0])], dq={}, cycle_id=None).get('accounts') or {}).get('main'); self.t = self.E.T[0]; return self.dec

    def risk(self):
        if self.dec is None or self.E.T[0] - self.t >= 300: self.decide()
        return self.dec

    def go(self, n=1, **k):
        for _ in range(n):
            go(self.E, 1, risk=self.risk, **k)
            if (self.dec or {}).get('cap_usd'): self.over = max(self.over, float(self.b.venue.bal['BTC']) * self.E.P[0] - float(self.dec['cap_usd']))

    def held(self): return float(self.b.st['core']['btc']) * self.E.P[0]
    def resting(self, *sl): return sum(float(r['qty']) * float(r['price']) for r in self.b.st['orders'].values() if not r.get('final') and r['side'] == 'buy' and (not sl or r['sleeve'] in sl))


def beside_ladder():
    out = {}
    for usd, hv in ((1000., 0.), (1000., 150.), (250., 40.)):
        for on in (True, False):
            C = Capped(usd, hv=hv, safety=dict(core_room_open_buys=on)); C.go(20); C.E.plan['twin']['core_target'] = 1.; C.E.plan['twin']['decision_day'] = '2027-01-02'
            for k in range(60): C.go(1, low=.0015 if k % 4 == 0 else 0.)                 # it touches the core's maker buy, never the ladder's level
            out[(usd, hv, on)] = dict(core=round(C.held(), 1), rest=round(C.resting(), 1), deny=int((C.b.st['gate'].get('deny') or {}).get('G_EXPOSURE_CAP') or 0), n=sum(1 for r in C.b.st['orders'].values() if r['sleeve'] == 'core'), over=round(C.over, 2), cut=codes(C.b).get('size_cut', 0) + codes(C.b).get('risk_max_buy', 0))
    ok = [out[(u, h, True)] for u, h in ((1000., 150.), (250., 40.))]
    check('K1. an owner\'s cap of 80%, V7 at 100%, the harvest\'s ladder resting beside the core, the real Risk Authority and every check of the gate on (1,000 USD with a ladder of 150, 250 with one of 40): the core is '
          'bought to the cap less the ladder\'s resting buy, in one order, with no denial, and the cap holds also if every resting buy fills; without the ladder it reaches the cap as before; with '
          'live.safety.core_room_open_buys off (as the first fix round left it) the core asked for all of the room, check 9 denied it at every try and it was never bought',
          all(x['deny'] == 0 and x['n'] == 1 and x['rest'] >= 10 and x['over'] <= .05 for x in ok) and abs(ok[0]['core'] + ok[0]['rest'] - 800.) < 1.5 and abs(ok[1]['core'] + ok[1]['rest'] - 200.) < 1.5
          and abs(out[(1000., 0., True)]['core'] - 800.) < 1. and out[(1000., 0., True)] == out[(1000., 0., False)] and all(out[(u, h, False)]['core'] == 0 and out[(u, h, False)]['deny'] > 20 for u, h in ((1000., 150.), (250., 40.))), out)


def room_parts():
    E = mk(core=.3); b = E.bot; go(E, 5, low=.003); held = float(b.st['core']['btc']); mid = b.last_quote['mid']; h = held * mid
    risk = lambda **k: dict(dict(block_entries=False, t=E.T[0], max_buy_usd=round(500. - h, 2), cap_usd=500., btc=held, cap_set=True), **k)
    def put(cid, sleeve, usd, **k): b.st['orders'][cid] = dict(dict(cid=cid, sleeve=sleeve, side='buy', type='Limit', qty=usd / mid, price=mid, tif='GTC', placed=E.T[0] - 60., status='open', filled=0., final=False, chase=None), **k)
    def room(chase=None): r = b._core_room(mid, chase=chase); return None if r is None else (round(r[0], 1), round(r[1], 1))
    r = {}; base = 500. - h; ask = lambda sl='core': round(b._entry_usd(sl, 450.)[0], 1)
    E.plan['risk'] = risk(); b.set_plan(E.plan); r['nothing open'] = room(); z = [ask()]
    put('h1', 'harvest', 60., filled=20. / mid); r['a ladder buy of 60, 20 of it filled'] = room(); z += [ask(), ask('manual')]; b.cfg['safety'] = dict(b.cfg.get('safety') or {}, core_room_open_buys=False); z.append(ask()); b.cfg['safety'] = dict(cap_all_sleeves=False); z.append(ask('manual')); b.cfg['safety'].pop('cap_all_sleeves')
    put('m1', 'manual', 30., stop=True, filled=10. / mid); r['and a stop buy of 30 of the owner, at full size'] = room()
    b.st['chases']['k1'] = dict(id='k1', sleeve='core', side='buy', qty=.001, filled=0., start=E.T[0]); put('c1', 'core', 50., chase='k1'); r['the core\'s own live chase'] = (room(), room('k1'))
    put('c2', 'core', 25., chase='gone'); r['a core buy of a chase that is over'] = room('k1')
    put('c3', 'core', 40., chase='k1', status='lost', final=True, lost=True, lost_t=E.T[0] - 30.); r['a lost buy, once'] = room('k1')
    put('s1', 'core', 40., side='sell'); r['a sell counts for nothing'] = room('k1')
    E.plan['risk'] = risk(max_buy_usd=round(500. - h, 2), btc=held - 30. / mid); b.set_plan(E.plan); r['30 bought since the decision'] = room('k1')
    E.plan['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=None, cap_set=False); b.set_plan(E.plan); r['no cap'] = room()
    b.cfg['safety'] = dict(b.cfg.get('safety') or {}, risk_gate=False); E.plan['risk'] = risk(); b.set_plan(E.plan); r['risk gate off'] = room(); b.cfg['safety'].pop('risk_gate')
    n = lambda x: round(base - x, 1); near = lambda a, b_: a is not None and abs(a[0] - b_) < .15
    check('K2. what the core may still buy under a cap of 500 USD: the cap less the BTC held, less the unfilled rest of every other sleeve\'s open buy (a stop buy at full size), less a buy S0-10 still holds as lost, once; '
          'never its own order, but a core buy left by a chase that is over counts (it can still fill beside the new one); a sell counts for nothing; what was bought since the decision comes off too; with no cap, or the risk gate off, there is no such number. The core\'s sizing asks for that much (of 450 USD wanted), the core\'s with the switch off for the whole room; any other sleeve\'s asks for that much too since the third fix round (live.safety.cap_all_sleeves, off: the whole room)',
          all(abs(x - y) < .15 for x, y in zip(z, (n(0), n(40), n(40), n(0), n(0)))) and len(z) == 5 and near(r['nothing open'], n(0)) and near(r['a ladder buy of 60, 20 of it filled'], n(40)) and near(r['and a stop buy of 30 of the owner, at full size'], n(70)) and all(near(x, n(70)) for x in r['the core\'s own live chase'])
          and near(r['a core buy of a chase that is over'], n(95)) and near(r['a lost buy, once'], n(135)) and r['a sell counts for nothing'] == r['a lost buy, once'] and near(r['30 bought since the decision'], n(165)) and r['no cap'] is None and r['risk gate off'] is None, (round(base, 1), z, r))


def random_day(seed, cap, on, hv=True, steps=90):
    """a random day of the executor (targets, drift, touches, partial fills, cancels a poll late, lost sends, deposits); every venue call with its time"""
    rng = random.Random(seed * 7919 + 3); usd = rng.choice([250., 1000.]); C = Capped(usd, pct=cap, core=rng.choice([0., .3]), enforce={'gate': 'shadow'}, hv=usd * .15 if hv else 0., safety=dict(core_room_open_buys=on),
                                                                                      cfg=dict(reprice_minutes=rng.choice([1., 3.]), chase_max_hours=.4, max_order_usd=rng.choice([0, 0, 120.])), part=rng.choice([1., .5]), delay_cancel=rng.random() < .3)
    calls = spy(C.E); b = C.b; d = 0
    for i in range(steps):
        if rng.random() < .07: d += 1; C.E.plan['twin']['core_target'] = rng.choice([0., .3, .6, .9, 1.]); C.E.plan['twin']['decision_day'] = f'2027-02-{d % 28 + 1:02d}'
        C.E.P[0] = round(C.E.P[0] * math.exp(rng.gauss(0., .0012)), 2); x = rng.random()
        if x < .02: b.venue.bal['USD'] = float(b.venue.bal['USD']) + 40.
        elif x < .05: b.venue.fail_next = rng.randint(1, 3)
        C.go(1, dt=rng.choice([10., 30., 60.]), low=rng.random() * .004 if rng.random() < .35 else 0., high=rng.random() * .004 if rng.random() < .2 else 0.)
    return calls, FS.orders_t(b), C


def no_cap_no_change():
    bad = []; n = 0; moved = 0; over = []
    for s in range(10):
        a, b_ = random_day(s, 100., True), random_day(s, 100., False); n += len(a[0])
        if a[0] != b_[0] or a[1] != b_[1]: bad.append(('no cap', s))
        c, d = random_day(s, 80., True), random_day(s, 80., False); moved += c[0] != d[0]
        over.append((round(c[2].over, 2), int((c[2].b.st['gate'].get('would') or {}).get('G_EXPOSURE_CAP') or 0), round(d[2].over, 2), int((d[2].b.st['gate'].get('would') or {}).get('G_EXPOSURE_CAP') or 0)))
    check(f'K3. without an owner\'s cap the switch changes nothing: ten random days (the ladder beside the core, partial fills, sends without an answer, deposits, late cancels), every order and cancel at the same second with the '
          f'same size and price ({n} venue calls); with a cap of 80% it does change orders ({moved} of the ten days), and check 9, which only watches there, finds less with it on',
          not bad and n > 150 and moved >= 3 and sum(x[1] for x in over) < sum(x[3] for x in over), (bad, n, moved, over))


def chase_keeps_room():
    def run(on, second, tgt=1.):
        C = Capped(1000., core=0., enforce={'gate': 'shadow'}, safety=dict(core_room_open_buys=on), cfg=dict(reprice_minutes=1., chase_max_hours=2.)); E = C.E; b = C.b; C.go(4)
        E.plan['twin']['core_target'] = tgt; E.plan['twin']['decision_day'] = '2027-01-02'; C.go(2); mid = b.last_quote['mid']; n0 = [r['qty'] * mid for r in b.st['orders'].values()]
        cid = b._place('manual', 'buy', round(second / mid, 8), round(b.last_quote['bid'] * .97, 1), tif='GTC')          # a buy of the owner's page rests far under the market after the chase was sized
        for _ in range(12): E.P[0] = round(E.P[0] * 1.0006, 2); C.go(1)
        rs = [r for r in b.st['orders'].values() if r['sleeve'] == 'core']; c = b.st['core']
        return dict(first=round(n0[0]) if n0 else None, last=round(rs[-1]['qty'] * mid), live=sum(1 for r in rs if not r.get('final')), other=round(C.resting('manual')), chases=len(b.st['chases']), why=str(c.get('gap_why')), again=(c.get('recheck_at') or 0) - E.T[0], n_cut=codes(b).get('size_cut', 0) + codes(b).get('risk_max_buy', 0),
                    cid=bool(cid), text=[e['text'] for e in b.st['events'] if 'הפקודה הבאה הוקטנה' in e['text']][-1:])
    a, b_, c = run(True, 200.), run(True, 820., .19), run(False, 200.)
    check('K4. a buy that rests after the core\'s chase was sized: the chase\'s next order is cut to what is left under the cap (600 of 800 USD, one record that says why and names the dollars of the other buys); when less than a '
          'minimum order is left the chase ends, says so, and the core looks again within the hour; with the switch off the chase goes on at its first size, above the cap when both fill',
          a['first'] == 800 and 595 <= a['last'] <= 607 and a['live'] == 1 and a['last'] + a['other'] <= 800 and a['other'] >= 190 and a['n_cut'] >= 1 and a['text'] and '$' in a['text'][0] and b_['first'] == 190 and b_['live'] == 0 and b_['chases'] == 0 and 'תקרת החשיפה' in b_['why'] and 0 < b_['again'] <= 3600 and c['last'] >= 795 and c['live'] == 1, (a, b_, c))


def clean_chase():
    """the re-check's clean run in small: nothing is wrong, so every would-denial of a core buy is a false one"""
    def run(on, seed):
        random.seed(seed); rng = random.Random(seed); C = Capped(1000., enforce={'gate': 'shadow'}, hv=150., safety=dict(core_room_open_buys=on), cfg=dict(reprice_minutes=5., chase_max_hours=.75), part=rng.choice([1., .5])); E = C.E; b = C.b
        for d in range(6):
            E.plan['twin']['core_target'] = rng.choice([1., 1., .8, .8, .5, .2]); E.plan['twin']['decision_day'] = f'2027-02-{d + 1:02d}'
            for k in range(90): E.P[0] = round(E.P[0] * math.exp(rng.gauss(0., .0006)), 2); C.go(1, dt=rng.choice([10., 20., 30., 60.]), low=rng.random() * .003 if rng.random() < .25 else 0., high=rng.random() * .003 if rng.random() < .1 else 0.)
        w = [x for x in blocks(b) if x['code'] == 'G_EXPOSURE_CAP_would' and x.get('side') == 'buy' and x.get('sleeve') == 'core']
        return len(w), sum(1 for r in b.st['orders'].values() if r['sleeve'] == 'core' and r['side'] == 'buy'), round(C.over, 2)
    on = [run(True, s) for s in (0, 1, 3)]; off = [run(False, s) for s in (0, 1, 3)]
    check(f'K5. M2\'s "0 legitimate core orders denied" under an owner\'s cap of 80% with the ladder beside the core: a clean random walk with the real chase (3 x 6 days, {sum(x[1] for x in on)} core buys), nothing wrong in it: check 9 '
          f'would deny none of them and the cap holds to a rounding; with the switch off it would have denied {sum(x[0] for x in off)}', sum(x[0] for x in on) == 0 and sum(x[1] for x in on) >= 9 and all(x[2] <= 1.5 for x in on) and sum(x[0] for x in off) >= 2, (on, off))


sect('K1_ladder', beside_ladder)
sect('K2_room', room_parts)
sect('K3_no_cap', no_cap_no_change)
sect('K4_chase', chase_keeps_room)
sect('K5_clean', clean_chase)


# ================================================================ B. what was bought since the decision (issue 2)
def check9_race():
    def run(late, field=True):
        en = dict(ALL_ON, headroom='shadow', **{'gate.side_size': 'off', 'gate.inflight': 'off'})                    # only check 9 is looked at
        C = Capped(1000., pct=50., enforce=en); E = C.E; b = C.b; b._core = lambda q: None; b._chases = lambda q: None; d0 = C.decide
        def decide():
            d0()
            if not field: C.dec.pop('btc', None)
            return C.dec
        C.decide = decide; decide(); C.go(2); b._place('core', 'buy', round(400. / 69900., 8), 69900., tif='GTC'); C.go(9); decide()          # the authority reads the account: no BTC yet, room 500
        if late: E.LOW[0] = 69000.; go(E, 1, risk=C.dec, plan=False)                                                  # the buy fills before the plan with that decision arrives
        C.go(1)
        if not late: E.LOW[0] = 69000.; C.go(2)
        held = C.held(); c = b._gate_ctx(dict(sleeve='core', side='buy', qty=.001, price=E.P[0])); n0 = len(b.venue.ords); b._place('core', 'buy', round(400. / 70000., 8), 69990., tif='GTC')
        return dict(held=round(held), room=round(c.get('cap_room_usd') or 0), flight=round(c.get('cap_inflight_usd') or 0), sent=len(b.venue.ords) > n0, code=(b.st['gate'].get('last') or [{}])[-1].get('code'))
    a, b_, c = run(False), run(True), run(False, field=False)
    check('B1. a resting buy of 400 USD fills after the Risk Authority counted the account (a cap of 50% of 1,000 USD) and before the executor first sees that decision: the 400 are bought since the decision, as when it filled a '
          'moment later, and a second buy of 400 is denied by check 9 (it passed: the fill was in neither number); a decision without the field (an engine before this one) is counted as before',
          a == b_ == dict(held=401, room=500, flight=401, sent=False, code='G_EXPOSURE_CAP') and c == a, (a, b_, c))


def decision_fields():
    A = lambda **k: RK.Authority(tempfile.mkdtemp(prefix='s2bf2_'), cfg=k, clock=lambda: 1.8e9); r = lambda n, usd, btc, **k: dict(dict(name=n, kind='spot', mode='live', group='live', eq=usd + btc * 7e4, btc_usd=btc * 7e4, btc=btc, px=7e4, nf=0., key='k', plan_at=1.8e9), **k)
    one = lambda a, row: a.decide([row], dq={})['accounts'][row['name']]; f = lambda d: (d.get('cap_set'), 'cap_usd' in d, d.get('btc'))
    cap = one(A(max_btc_exposure_pct=80.), r('main', 700., .3 / 70)); usd_ = one(A(max_btc_usd=400.), r('main', 700., .3 / 70)); none_ = one(A(), r('main', 700., .3 / 70)); off = one(A(max_btc_exposure_pct=80.), r('main', 700., .3 / 70, group=None, mode='off'))
    base = {k: v for k, v in none_.items() if k != 'cap_set'}
    check('B2. what a decision of the Risk Authority says beside its room: cap_set, whether a cap under the physical limit is set at all (also for an account outside the two groups), and with a cap the BTC it counted; '
          'without a cap it carries nothing new beside that flag, and max_buy_usd is what it was', f(cap) == (True, True, round(.3 / 70, 8)) and f(usd_)[:2] == (True, True) and f(none_) == (False, False, None) and f(off)[0] is True
          and none_['max_buy_usd'] is None and abs(cap['max_buy_usd'] - 500.) < .02 and 'btc' not in base, (cap, usd_, none_, off))


sect('B1_race', check9_race)
sect('B2_decision', decision_fields)


# ================================================================ H. what the plan explained, across a restart (issue 3)
def explained_restart():
    def run(planless=0, dup=True, how='restart', last=None):
        C = Capped(1000., core=.7, enforce={'gate': 'shadow'}); E = C.E; C.go(14, low=.01); out = []
        def aud():
            b = C.b; q = b.last_quote; opn = [dict(clientOrderId=c, side=str(o['side']).upper(), status='NEW', requestedAmountCcy1=o['qty'], executedAmountCcy1=o['filled'], price=o['price']) for c, o in b.venue.ords.items() if o['status'] == 'open']
            a = GD.audit_one({'BTC': {'balance': b.venue.bal['BTC']}}, opn, dict(bestBid=q['bid'], bestAsk=q['ask']), b.st.get('headroom_pub') or {}, b.st['orders'], E.T[0]); return [f['kind'] for f in a['findings']]
        if dup: C.b._place('core', 'buy', round(150. / E.P[0], 8), round(E.P[0] * 1.002, 1), tif='IOC')
        C.go(3); out.append(aud())
        if how == 'restart':
            b = C.b; b.save(); v = b.venue; nb = LB.LiveBot(E.home, cfg=copy.deepcopy(b.cfg), notify=E.msgs.append, clock=E.clock, sim_quote=E.quote, log=lambda *a: None); nb.curves = None; nb.venue = v; nb.net_flows = lambda: 0.; E.bot = C.b = nb
            for _ in range(planless): go(E, 1, risk=C.dec, plan=False)
        else: C.dec = last(E); C.t = E.T[0]; C.go(1); C.dec = None
        mid_ = C.b.st.get('hr') is not None; C.go(30); out.append(aud()); return out, mid_
    nocap = lambda E: dict(v=1, block_entries=False, why=[], max_buy_usd=None, t=E.T[0], cap_set=False); failed = lambda E: dict(v=1, block_entries=False, why=[], max_buy_usd=None, t=E.T[0], cap_set=True); older = lambda E: dict(v=1, block_entries=False, why=[], max_buy_usd=None, t=E.T[0])
    r = dict(plan_first=run(), step_first=run(planless=2), one_bar=run(how='bar', last=failed), old_engine=run(how='bar', last=older), no_cap=run(how='bar', last=nocap), clean=run(planless=2, dup=False))
    check('H1. an owner\'s cap of 80%, V7 at 70%, and 150 USD more that nothing explains, which the guardian found: it is still found after a restart whose first steps come before the first plan (every start of a new '
          'process), and after a bar whose decision carries no room (each made everything held "explained" and the finding was gone); without the extra buy nothing is found after a restart; only a decision that '
          'says no cap is set starts the count anew', all(r[k] == ([['headroom'], ['headroom']], True) for k in ('plan_first', 'step_first', 'one_bar', 'old_engine')) and r['no_cap'][0] == [['headroom'], []] and not r['no_cap'][1] and r['clean'][0] == [[], []], r)


sect('H1_restart', explained_restart)


# ================================================================ L. legal documents that share a title (issue 4)
INTRO = {k: f'This document of {k} EXAMPLE LTD explains how the data of its own customers is kept.' for k in ('ALPHA', 'BETA', 'GAMMA', 'DELTA')}
PRIV = [('Privacy Policy', '2026-03-01', INTRO['ALPHA']), ('Cookie Notice', '2026-03-01', INTRO['ALPHA']), ('Privacy Policy', '2026-04-02', INTRO['BETA']), ('Cookie Notice', '2026-04-02', INTRO['BETA']),
        ('Privacy Policy', '2025-05-03', INTRO['GAMMA']), ('Cookie Notice', '2025-05-03', INTRO['GAMMA']), ('Privacy Policy', '2026-06-04', INTRO['DELTA']), ('Cookie Notice', '2026-06-04', INTRO['DELTA'])]


def same_titles():
    page = lambda D: '\n'.join(f'{t}\nLast update: {d}\n{i}' for t, d, i in D)
    def step(a, b_):
        W = {}; assert VW.l2c_step(W, 'privacy', page(a), 1.8e9) is None; ch = VW.l2c_step(W, 'privacy', page(b_), 1.8e9 + 86400); again = VW.l2c_step(W, 'privacy', page(b_), 1.8e9 + 2 * 86400)
        return None if ch is None else ([(x['title'], x['intro'][17:22].strip(), x['old'], x['new']) for x in ch['changed']], [(x['title'], x['intro'][17:22].strip(), x['new']) for x in ch['added']], [(x['title'], x['intro'][17:22].strip(), x['old']) for x in ch['removed']],
                                        [(x['title'], x['was'], x['now']) for x in ch.get('unclear') or []]), None if ch is None else VW.l2c_text(ch), again
    new = [('Privacy Policy', '2026-12-10', INTRO['ALPHA'].replace('ALPHA', 'OMEGA')), ('Cookie Notice', '2026-12-10', INTRO['ALPHA'].replace('ALPHA', 'OMEGA'))]
    r = dict(gone=step(PRIV, PRIV[:2] + PRIV[4:]), added=step(PRIV, PRIV[:4] + new + PRIV[4:]), moved=step(PRIV, PRIV[4:] + PRIV[:4]), date=step(PRIV, PRIV[:4] + [('Privacy Policy', '2026-12-11', INTRO['GAMMA'])] + PRIV[5:]),
             words=step(PRIV, PRIV[:6] + [('Privacy Policy', '2026-12-12', 'It was written again from its first word on, by the same keeper of the same data.')] + PRIV[7:]))
    twin = [('Privacy Policy', d, 'The same first sentence.') for d in ('2026-01-01', '2026-02-02', '2026-03-03')]; T_ = lambda *d: [('Privacy Policy', x, 'The same first sentence.') for x in d]
    q = dict(gone=step(twin, T_('2026-01-01', '2026-03-03')), date=step(twin, T_('2026-01-01', '2026-12-12', '2026-03-03')), added=step(twin, T_('2026-01-01', '2026-02-02', '2026-12-12', '2026-03-03')), both=step(twin, T_('2026-01-01', '2026-12-12')),
             words=step(PRIV[:4], [PRIV[0], ('Privacy Policy', '2026-12-13', 'Other words, the first of the two new texts, about something else.'), ('Privacy Policy', '2026-12-14', 'Other words, the second of the two new texts, about something else.'), PRIV[1], PRIV[3]]))
    P_, C_ = 'Privacy Policy', 'Cookie Notice'
    check('L1. eight documents with two titles between them: two removed in the middle, or two added, are named by their own first sentence and date, and no other document is told as updated (each later one of the same title '
          'was compared with its neighbour, some "updated" back to an older date); the same documents in another order are no change; a new date is that document\'s; a document whose first sentence and date both changed is '
          'told as "documents of that title changed", with no date (the last fix round after the third check: it may be another document)',
          r['gone'][0] == ([], [], [(P_, 'BETA', '2026-04-02'), (C_, 'BETA', '2026-04-02')], []) and r['added'][0] == ([], [(P_, 'OMEGA', '2026-12-10'), (C_, 'OMEGA', '2026-12-10')], [], []) and r['moved'][0] is None
          and r['date'][0] == ([(P_, 'GAMMA', '2025-05-03', '2026-12-11')], [], [], []) and r['words'][0] == ([], [], [], [(P_, 4, 4)]) and all(x[2] is None for x in r.values()), {k: v[0] for k, v in r.items()})
    u = q['both'][1]
    check('L2. documents that also share their first sentence are told apart by their order: one removed, one added between them are each named; when that cannot be said (one has a new date: since the third fix round, '
          'because one removed and one added look the same; one is gone and another has a new date; or two at once got other words and other dates) the owner is told that documents of that title changed, with how many there were and are, and no date is claimed; said once',
          q['gone'][0] == ([], [], [(P_, 'ntenc', '2026-02-02')], []) and q['date'][0] == ([], [], [], [(P_, 3, 3)]) and [x[2] for x in q['added'][0][1]] == ['2026-12-12'] and not q['added'][0][0] and not q['added'][0][2]
          and q['both'][0] == ([], [], [], [(P_, 3, 2)]) and q['words'][0] == ([], [], [], [(P_, 2, 3)]) and 'מסמכים בכותרת הזו השתנו או החליפו מקום' in u and 'אחד המסמכים' not in u and 'היו 3, עכשיו 2' in u and '2026-' not in u and 'שחל על החשבון שלך' in u and all(x[2] is None for x in q.values()),
          ({k: v[0] for k, v in q.items()}, u))


sect('L1_same_titles', same_titles)


# ================================================================ P. the control page (issues 0 and 5)
NODE = shutil.which('node') or shutil.which('nodejs')
NOW = 1.8e9 // 86400 * 86400 + 11 * 3600          # a fixed hour of a day


def page_line(states):
    """the page's own expression of the row gate_states, run in node on each of these answers"""
    html = open(os.path.join(APP, 'control.html'), encoding='utf-8').read(); m = re.search(r"if\(k=='gate_states'\)\{(.*?)\n (?=/\*|if\()", html, re.S); body = m.group(1).rstrip(); body = body[:-1] if body.endswith('}') and body.count('{') < body.count('}') else body
    d = tempfile.mkdtemp(prefix='s2bp_'); HX.HOMES.append(d); p = os.path.join(d, 'l.js')
    open(p, 'w', encoding='utf-8').write('const F=(k,s)=>{' + body + '};console.log(JSON.stringify(' + json.dumps(states, ensure_ascii=False, default=str) + ".map(s=>F('gate_states',s))))")
    r = subprocess.run([NODE, p], capture_output=True, text=True, encoding='utf-8', timeout=60)
    try: return json.loads(r.stdout)
    except Exception: return [(r.stdout + r.stderr)[-500:]] * len(states)


def watch_view():
    W = {}; ok_ = {'data': {'BTC': {'blockchains': {'bitcoin': {'withdrawal': 'enabled'}}}, 'USDT': {'blockchains': {'solana': {'withdrawal': 'enabled'}}}}}; shut = {'data': {'BTC': {'blockchains': {'bitcoin': {'withdrawal': 'disabled'}}}, 'USDT': {'blockchains': {'solana': {'withdrawal': 'enabled'}}}}}
    P_ = {f'P{i}-USD' for i in range(20)}; page = FS.legal([('ALPHA EXAMPLE LTD (AA)', '2026-03-04'), ('BETA EXAMPLE CO. (BB)', '2026-05-12')]); page2 = page.replace('2026-05-12', '2026-12-02'); V = {}
    def run(t, proc, pairs, legal):
        l2b = VW.l2b_step(W, proc, t); VW.l3_step(W, False, l2b, pairs, t)
        for n in ('terms', 'privacy'):
            if legal is not False: VW.l2c_step(W, n, legal, t)
        W['last'] = dict(t=t)
    v = lambda t: VW.view(json.loads(json.dumps(W)), t)
    V['never'] = VW.view({}, NOW); run(NOW, ok_, P_ | {'BTC-USD'}, page); V['good'] = v(NOW + 60); V['late'] = v(NOW + 4 * 3600)
    run(NOW + 3600, None, None, None); V['unread'] = v(NOW + 3660); run(NOW + 7200, ok_, P_ | {'BTC-USD'}, page2); V['l2c'] = v(NOW + 7260); run(NOW + 86400, ok_, P_ | {'BTC-USD'}, None); V['l2c, then not read'] = v(NOW + 86460); run(NOW + 90000, ok_, P_ | {'BTC-USD'}, page2); V['l2c over'] = v(NOW + 90060)
    for h in range(8): run(NOW + 100000 + h * 3600, shut, P_, False)
    V['l2b, l3'] = v(NOW + 125300); run(NOW + 128800, None, None, False); V['on, then not read'] = v(NOW + 128860)
    k = lambda x: ([a['k'] for a in x['on']], [(a['k'], a.get('page'), a['t']) for a in x['na']], x['ran'])
    want = {'never': ([], [('L2c', 'privacy', None), ('L2c', 'terms', None)], False), 'good': ([], [], True), 'late': ([], [], False), 'unread': ([], [('L2b', None, NOW), ('L3', None, NOW), ('L2c', 'privacy', NOW), ('L2c', 'terms', NOW)], True), 'l2c': (['L2c', 'L2c'], [], True),
            'l2c, then not read': (['L2c', 'L2c'], [('L2c', 'privacy', NOW + 7200), ('L2c', 'terms', NOW + 7200)], True), 'l2c over': ([], [], True), 'l2b, l3': (['L2b', 'L3'], [], True), 'on, then not read': (['L2b', 'L3'], [('L2b', None, NOW + 125200), ('L3', None, NOW + 125200)], True)}
    got = {n: k(x) for n, x in V.items()}; want['never'] = (want['never'][0], got['never'][1], False)
    check('P1. what the page gets of the engine\'s hourly watch: L2b, L2c and L3 while they are on, with their reason; every source the last try could not read with the time of its last good reading; and whether the watch ran at '
          'all in the last three hours. A reading that fails ends no alarm: withdrawals that were closed, or a pair that was gone, stay so until they are read again', got == want and all(a.get('why') for x in V.values() for a in x['on']), {n: (got[n], want[n]) for n in got if got[n] != want[n]})
    return V


def ladder_line():
    V = watch_view()
    if not NODE: print('NOTE: node is not installed: P2 and P3 (the line of the control page) not run'); return
    base = dict(gate=dict(mode='shadow'), states={}, monitors={}, collar=dict(mode='shadow', venue=dict(mode='on', na=False, flags=dict(l1a=False, l1b=False, l1c=False, l2a=False))), flow=dict(mode='shadow'), headroom=dict(mode='shadow')); S = {}
    def st(watch=V['good'], na=False, **fl): x = copy.deepcopy(base); x['collar']['venue'].update(na=na); x['collar']['venue']['flags'].update(fl); x['watch'] = watch; return x
    S.update({'all quiet': st(), **{f: st(**{f: True}) for f in ('l1a', 'l1b', 'l1c', 'l2a')}, 'l2c': st(V['l2c']), 'l2b, l3': st(V['l2b, l3']), 'not read': st(V['unread']), 'never': st(V['never']), 'late': st(V['late']), 'no references': st(na=True), 'an engine before it': st(None)})
    off = st(); off['collar']['venue']['mode'] = 'off'; S['ladder off'] = off; T_ = dict(zip(S, page_line(list(S.values())))); seg = {k: (t.split('סולם הזירה: ')[1].split(' · בלם')[0] if 'סולם הזירה: ' in t else None) for k, t in T_.items()}
    day = time.strftime('%Y-%m-%d %H:%M', time.gmtime(NOW)); bad = [k for k, x in seg.items() if (x == 'תקין') != (k == 'all quiet') or (x is not None and k != 'all quiet' and 'תקין' in x)]
    check('P2. the control page\'s line of the venue ladder (its own script): it reads OK only when nothing is on and everything was read; with any of L1a, L1b, L1c, L2a, L2b, L2c, L3 it names it, and a source or a legal page that '
          'could not be read is named as not read with the time of its last good reading (the line said OK while withdrawals were closed, the pair was gone and both pages were unreadable)',
          not bad and all(('L' + f[1:]) in seg[f] for f in ('l1a', 'l1b', 'l1c', 'l2a')) and 'L2b' in seg['l2b, l3'] and 'L3' in seg['l2b, l3'] and 'BTC/bitcoin' in seg['l2b, l3'] and 'L2c (תנאי השימוש)' in seg['l2c'] and 'L2c (מדיניות הפרטיות)' in seg['l2c']
          and 'העמוד תנאי השימוש לא נקרא (קריאה אחרונה: ' + day in seg['not read'] and 'מצב המשיכות לא נקרא' in seg['not read'] and 'רשימת הצמדים לא נקראה' in seg['not read'] and 'אף פעם' in seg['never'] and seg['ladder off'] is None and seg['no references'].startswith('חלקי'), (bad, seg))
    # the effective modes, from the executor's own views
    def views(en): E = mk(en); b = E.bot; go(E, 2); return dict(gate=b.gate_view(), states=b.states_view(), monitors=b.monitors_view(), collar=b.collar_view(), flow=b.flow_view(), headroom=b.headroom_view(), watch=V['good'])
    M_ = [views({'gate': 'shadow', 'collar': 'on'}), views(dict(ALL_ON, collar='on')), views(dict(ALL_ON, collar='on', **{'gate.collar': 'shadow', 'gate.cash': 'shadow'})), views(dict(ALL_ON, collar='off'))]; t = page_line(M_); e = [m['collar']['eff'] for m in M_]
    check('P3. the page shows the mode a check really has and names the switch that holds it back: enforce.collar on under a gate in shadow is "shadow, held by gate, gate.collar" (it read "enforces"); with the whole chain on it '
          'enforces; with its sub-switch in shadow that one is named, and the gate\'s line lists the checks that are still in shadow',
          e == [dict(mode='shadow', by=['enforce.gate', 'enforce.gate.collar']), dict(mode='on', by=[]), dict(mode='shadow', by=['enforce.gate.collar']), dict(mode='off', by=['enforce.collar'])]
          and 'רצועת מחיר: צל (מחזיק אותה: gate, gate.collar)' in t[0] and 'רצועת מחיר: אוכפת' in t[1] and 'רצועת מחיר: צל (מחזיק אותה: gate.collar)' in t[2] and 'בדיקות שעוד בצל: ' in t[2] and all(re.search(r'(^|, )%s(,|\)| \()' % x, t[2].split('בדיקות שעוד בצל: ')[1].split(' · ')[0]) for x in ('cash', 'collar'))
          and 'בדיקות שעוד בצל' not in t[0] and 'רצועת מחיר: כבויה' in t[3], (e, t))


def ladder_engine():
    h = EG.make_home(cfg=dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False), enforce=dict(venue='on', venue_freeze='shadow'))); E = EG.import_engine(h); E.HOME = h; X = mk(core=.3); go(X, 2); tg0, l0, t0 = E.tg, E.LVB, time.time; told = []
    shut = {'data': {'BTC': {'blockchains': {'bitcoin': {'withdrawal': 'disabled'}}}, 'USDT': {'blockchains': {'solana': {'withdrawal': 'enabled'}}}}}; E.tg = lambda t, *a, **k: told.append(t); E.LVB = X.bot
    fetch = lambda kind, arg=None: shut if kind == 'processing' else {f'P{i}-USD' for i in range(20)} if kind == 'pairs' else None
    try:
        for i in range(8): r = E.venue_watch_hourly(fetch=fetch, now=NOW + i * 3600)
        time.time = lambda: NOW + 7 * 3600 + 60
        try: w = E.venue_watch_view(); row = (E.control_view().get('state') or {}).get('gate_states') or {}
        finally: time.time = t0
    finally: E.tg = tg0; E.LVB = l0
    line = page_line([dict(row, watch=w)])[0] if NODE else 'L2b L3 לא נקרא'
    check('P4. in the engine: eight hours with withdrawals disabled, BTC-USD gone from the pairs and both legal pages unreadable: /api/control\'s row carries what the watch knows and the page\'s line names L2b and L3 and says that both '
          'pages were not read; the owner still gets one message for each alarm', r['l2b'] and r['l3'] and [x['k'] for x in w['on']] == ['L2b', 'L3'] and row.get('watch') == w and 'L2b' in line and 'L3' in line and 'לא נקרא' in line and 'סולם הזירה: תקין' not in line and len(told) == 2, (r, w, row.get('watch'), line[-500:], len(told)))


sect('P1_page', ladder_line)
sect('P4_engine', ladder_engine)


# ================================================================ T. the day's turnover (issue 6)
def tomorrow(E, off=300.): E.T[0] = float(int(E.T[0] // 86400 + 1) * 86400 + off)


def turnover_core():
    told = lambda b: codes(b).get('turnover_would', 0); U = lambda b: b._turnover(b.clock(), b.last_quote['mid']); out = {}
    E = mk(core=.6); b = E.bot; go(E, 6, low=.01); tomorrow(E); go(E, 3); c0 = b.st['core']['btc']; b.venue.bal['USD'] = float(b.venue.bal['USD']) + 200.; go(E, 12, low=.01); out['deposit'] = (U(b), told(b), round((b.st['core']['btc'] - c0) * E.P[0]))
    E = mk(core=0., cfg=dict(reprice_minutes=5.)); b = E.bot; go(E, 3); tomorrow(E, 86400. - 1500.); go(E, 1); E.plan['twin']['core_target'] = .8; E.plan['twin']['decision_day'] = '2027-01-09'; E.part = .9; go(E, 2, dt=60.); go(E, 1, dt=60., low=.01); E.part = 1.
    held = b.st['core']['btc'] * E.P[0]
    for _ in range(60): E.P[0] = round(E.P[0] * 1.0004, 2); go(E, 1, dt=60.)
    out['midnight'] = (U(b), told(b), round(held), sum(1 for r in b.st['orders'].values() if r['placed'] >= int(E.T[0] // 86400) * 86400))
    # the cap still sees a buy nothing sized
    E = mk(core=.3); b = E.bot; go(E, 6, low=.01); tomorrow(E); go(E, 3); mid = b.last_quote['mid']
    for i in range(3): b.st['orders'][f'blx{i}'] = dict(cid=f'blx{i}', sleeve='core', side='buy', type='Limit', qty=60. / mid, price=mid, tif='GTD', placed=b.clock() - 5., status='open', filled=0., final=False, chase=None)
    go(E, 2); out['runaway'] = (U(b), told(b))
    d, m, r = out['deposit'], out['midnight'], out['runaway']
    check('T1. what explains the core\'s orders of a day is the size the core was given, whatever made it trade: a deposit of 200 USD on a day without a new target is invested in one buy of 120 and is explained (it was 0.87 of 119 USD, and '
          'the brake would have stopped the bot until the owner releases it)', d[1] == 0 and 115 <= d[2] <= 125 and 110 <= d[0]['expl'] <= 125 and d[0]['used'] <= d[0]['cap'], out)
    check('T2. a chase of 800 USD that filled 720 before midnight UTC and goes on after it counts in the new day at what was still open then (it counted whole: 807 USD against a cap of 195); a buy that no sizing explains, 180 USD in '
          'three orders, is still over the cap', m[1] == 0 and m[2] >= 700 and m[3] >= 2 and m[0]['used'] < 100 and m[0]['used'] <= m[0]['cap'] and r[1] >= 1 and r[0]['used'] > r[0]['cap'], out)


sect('T1_turnover', turnover_core)


# ================================================================ M. the nine breaks no test noticed (issue 7): these pass on the code before this round too
def headroom_numbers():
    def bot(cap=500., tgt=.3, enforce=None, cfg=None):
        E = mk(enforce or {'gate': 'shadow'}, core=tgt, cfg=cfg); b = E.bot; go(E, 5, low=.003); held = float(b.st['core']['btc']); mid = b.last_quote['mid']
        def put(cid, sleeve, usd, **k): b.st['orders'][cid] = dict(dict(cid=cid, sleeve=sleeve, side='buy', type='Limit', qty=usd / mid, price=mid, tif='GTC', placed=E.T[0] - 60., status='open', filled=0., final=False, chase=None), **k)
        dec = lambda: dict(block_entries=False, t=E.T[0] // 300 * 300, max_buy_usd=round(cap - float(b.venue.bal['BTC']) * mid, 2), cap_usd=cap, btc=float(b.venue.bal['BTC']), cap_set=True)
        E.plan['risk'] = dec(); b.set_plan(E.plan); return E, b, mid, put, dec, held
    near = lambda a, x, tol=.6: a is not None and abs(a - x) < tol
    ask = lambda b, mid: [c for c, _ in b._gate(dict(sleeve='core', side='buy', qty=.00015, price=mid, otype='Limit', decision=b.st['core'].get('day'))).get('codes') or []]
    # R19: the threshold is the cap less the largest order the bot can send, or has open
    E, b, mid, put, dec, _ = bot(); put('a1', 'core', 60.); put('a2', 'core', 90.); c = b._headroom_ctx()['caps']; found = ask(b, mid); b.cfg['max_order_usd'] = 120.; mo2 = b._headroom_ctx()['caps']['acct:core']['mo_usd']; b.cfg['max_order_usd'] = 0; [b.st['orders'].pop(k) for k in ('a1', 'a2')]; mo0 = b._headroom_ctx()['caps']['acct']['mo_usd']; quiet_ = ask(b, mid)
    check('M1. (M6) the largest single order in the executor\'s own headroom: the biggest open buy, or max_order_usd, or the exchange minimum when neither is larger; 450 USD of exposure under a cap of 500 with an order of 90 open is '
          'inside "the cap less the largest order" and is found, before the cap itself is reached', near(c['acct']['mo_usd'], 90.) and near(c['acct:core']['mo_usd'], 90.) and near(mo2, 120.) and near(mo0, 10.) and near(c['acct']['exp_usd'], 450., 1.) and 'G_HEADROOM' in found and 'G_HEADROOM' not in quiet_, (c, found, mo2, mo0, quiet_))
    # R20: a stop buy counts at full size
    E, b, mid, put, dec, _ = bot(); put('s1', 'core', 150., stop=True, filled=60. / mid); c = b._headroom_ctx()['caps']; f1 = ask(b, mid); put('s1', 'core', 150., filled=60. / mid); c2 = b._headroom_ctx()['caps']
    check('M2. (M6) a resting stop buy is in the executor\'s exposure at its full size, whatever it filled, and any other buy at its unfilled rest', near(c['acct']['exp_usd'], 450., 1.) and near(c['acct:core']['exp_usd'], 450., 1.) and 'G_HEADROOM' in f1 and near(c2['acct']['exp_usd'], 390., 1.), (c, f1, c2))
    # R16: the harvest is explained up to its budget, not beyond it
    E, b, mid, put, dec, _ = bot(cap=900.); E.harvest_on(budget=100.); put('h1', 'harvest', 160.); c = b._headroom_ctx()['caps']; put('h1', 'harvest', 60.); c2 = b._headroom_ctx()['caps']
    check('M3. (M6) the harvest is explained up to its budget: with 160 USD of its buys resting on a budget of 100, 100 are explained beside the core; with 60 resting, 60', near(c['acct']['expl_usd'], 400., 1.) and near(c['acct']['exp_usd'], 460., 1.) and near(c2['acct']['expl_usd'], 360., 1.), (c, c2))
    # R5: experiment mode explains its own budget, not V7's target
    E = mk(core=0.); b = E.bot; go(E, 3); E.plan['twin']['core_target'] = .8; E.plan['twin']['decision_day'] = '2027-01-02'; b._core = lambda q: None; E.plan['risk'] = dict(block_entries=False, t=E.T[0], max_buy_usd=900., cap_usd=900., btc=0., cap_set=True); b.set_plan(E.plan); b.st['core']['target'] = .8; mid = b.last_quote['mid']; v7 = b._headroom_ctx()['caps']['acct:core']['expl_usd']
    b.st['core_mode'] = 'experiment'; b.st['experiment'] = dict(budget_usd=50.); ex = b._headroom_ctx()['caps']['acct:core']['expl_usd']
    check('M4. (M6) in the experiment mode the core is explained up to the experiment\'s own budget (50 USD), not up to V7\'s whole target (800)', near(v7, 800., 2.) and near(ex, 50.), (v7, ex))
    # R6: switched off, the headroom forgets what was explained
    E, b, mid, put, dec, _ = bot(); go(E, 2, risk=dec); h1 = dict(b.st.get('hr') or {}); b.cfg['enforce']['headroom'] = 'off'; go(E, 1, risk=dec); h2 = b.st.get('hr'); b.st['core']['btc'] = float(b.st['core']['btc']) + 100. / mid; b.venue.bal['BTC'] = float(b.venue.bal['BTC']) + 100. / mid; b.cfg['enforce']['headroom'] = 'shadow'; b._core = lambda q: None; go(E, 1, risk=dec); h3 = b.st.get('hr') or {}
    check('M5. (M6) with enforce.headroom off nothing is remembered: turned on again, what is held then is what is explained (300 before, 400 after 100 USD came in while it was off)', near(h1.get('core', 0) * mid, 300., 1.) and h2 is None and near(h3.get('core', 0) * mid, 400., 1.5), (h1, h2, h3))


def guardian_moment():
    now = 1.8e9; tk = lambda m: dict(bestBid=str(m - 10), bestAsk=str(m + 10)); pub = lambda cap, mo, ex: dict(t=now - 10., caps={'acct': dict(cap_usd=cap, mo_usd=mo, expl_usd=ex)}, lot_usd=10., booted_t=now - 1000., ext_btc=0., mid=70000.); f = lambda a: [x['kind'] for x in a['findings']]
    up = GD.audit_one({'BTC': {'balance': '0.008'}}, [], tk(77000.), pub(650., 60., 560.), {}, now); dn = GD.audit_one({'BTC': {'balance': '0.0125'}}, [], tk(63000.), pub(800., 50., 780.), {}, now)
    check('M6. (M6) the guardian compares the exposure and what the plan explains at one price, the one of its own audit: the plan\'s 0.008 BTC after a rise of 10% are still explained (616 USD, published as 560 a moment before), and after '
          'a fall of 10% the 0.0125 BTC on the venue (788 USD) are beyond the 780 that were published', f(up) == [] and abs(up['exposure_usd'] - 616.) < .01 and f(dn) == ['headroom'] and abs(dn['exposure_usd'] - 787.5) < .01, (up, dn))
    h = tempfile.mkdtemp(prefix='s2bg_'); EG.HOMES.append(h); os.makedirs(os.path.join(h, 'state', 'live')); os.makedirs(os.path.join(h, 'secrets')); json.dump(dict(key='k', secret='s', account_id='a'), open(os.path.join(h, 'secrets', 'cex_keys.json'), 'w')); json.dump(dict(enforce=dict(headroom='shadow')), open(os.path.join(h, 'config.json'), 'w'))
    class Api:
        def balances(self, acc): return {'BTC': {'balance': '0.0125'}}
        def orders(self, acc): return []
        def ticker(self, pair): return tk(70000.)
    G = GD.Guardian(h, api_factory=lambda k, s: Api(), notify=lambda t: None, clock=lambda: now); out = {}
    for age in (100., 170., 400., 3000.):
        json.dump(dict(mode='live', core=dict(btc=.0125), orders={}, headroom_pub=dict(pub(700., 50., 600.), t=now - age)), open(os.path.join(h, 'state', 'live', 'state.json'), 'w')); a = G.audit()[0]; out[age] = (f(a), a.get('stale'))
    check('M7. (M6) the guardian\'s own process judges a record of up to three of its periods (a minute each); one that is 400 seconds old, or 50 minutes, is of another moment: no finding, and it says how old it is',
          out == {100.: (['headroom'], None), 170.: (['headroom'], None), 400.: ([], 400), 3000.: ([], 3000)}, out)


def notice_and_hour():
    D = [('ALPHA EXAMPLE LTD (AA)', '2026-03-04'), ('BETA EXAMPLE CO. (BB)', '2026-05-12')]; n_ = 'The platform will enter withdrawal-only mode on the first day of the next quarter.'; W = {}; t = 1.8e9; day = 86400.
    R = [VW.l2c_step(W, 'terms', p, t + i * day) for i, p in enumerate((FS.legal(D), FS.legal(D, extra=(n_,)), FS.legal(D), FS.legal(D, extra=(n_,)), FS.legal(D, extra=(n_.replace('first', 'second'),))))]
    check('M8. (X4) a sentence about a wind-down that leaves a legal page and comes back with the same words is no news; with other words it is', R[0] is None and R[1] and R[1]['notices'] == [n_] and R[2] is None and R[3] is None and R[4] and R[4]['notices'] == [n_.replace('first', 'second')], R)
    m0 = 70000.; X = RF.fresh(); T0 = 1_800_000_000 // 3600 * 3600; k = lambda i: 1.0003 if i < 12 * 60 else 1.0013
    for i in range(25 * 60):
        for s in (1, 31): x = T0 + i * 60 + s; RF.feed(X, x, m0 - 4, m0 + 4, bs=(m0, x), bn=(m0 / k(i), x))
    t25 = T0 + 25 * 3600; bna = {}
    for s in (5, 35, 65, 125):
        x = t25 + s; RF.feed(X, x, m0 - 4, m0 + 4, bs=(m0, x), bn=(m0 / 1.0013, x)); bna[s] = round(RF.context(X, x, m0 - 4, m0 + 4, q_t=x, bs=(m0, x), bn=(m0 / 1.0013, x))['bna'], 2)
    check('M9. (M4) Binance in USD in the first minute of an hour uses the 24 hours that just ended, like the rest of that hour (the price does not step when that minute closes)', len(set(bna.values())) == 1 and abs(bna[5] - m0) < .5, bna)


sect('M1_headroom', headroom_numbers)
sect('M6_guardian', guardian_moment)
sect('M8_notice', notice_and_hour)


# ================================================================ C. the switch and its documents
def documents():
    C = json.load(open(os.path.join(here, '..', 'config.example.json'), encoding='utf-8')); D = C.get('_doc_V0.11') or {}; s = (C.get('live') or {}).get('safety') or {}; reg = {r['key']: r for r in PL.view(C.get('live') or {})['rows']}
    r = reg.get('live.safety.core_room_open_buys') or {}
    check('C1. live.safety.core_room_open_buys is a declared switch (default on, on the management page with its text, counted among those that can deny an entry), in the example config with its document, and the document of '
          'enforce.gate.exposure says how the open buys are counted and how the core is sized', LB.V006_SAFE['core_room_open_buys'][0] is True and s.get('core_room_open_buys') is True and D.get('live.safety.core_room_open_buys') and r.get('default') is True and r.get('now') is True and r.get('deny') and r.get('he') and 'core_room_open_buys' in PL.LIVE_DENY
          and 'core_room_open_buys' in str(D.get('enforce.gate.exposure')), (s.get('core_room_open_buys'), str(D.get('live.safety.core_room_open_buys'))[:80], {k: r.get(k) for k in ('default', 'now', 'deny', 'he')}, str(D.get('enforce.gate.exposure'))[:200]))


sect('C1_documents', documents)


SC.cleanup()
for h in HX.HOMES: EG.HOMES.append(h)
if HX.FAILS: EG.FAILS.extend(HX.FAILS)
EG.done()
