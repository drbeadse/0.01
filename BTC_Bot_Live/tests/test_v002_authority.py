"""V0.02: the authority (authority.py). The user's choice of 12.12: full authority to improve the real money and the range harvest,
inside an envelope of the whole account, frozen at a 20% drawdown (or 5% in a day). The case it was built for: a
harvest in real money whose test R3 no longer passes at today's price and that stands behind V7 (t=-2.11); the money here is invented."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hx993 import *
import loop as LP, lessons as LSN, authority as AUT


class AIStub:
    def __init__(s): s.st = dict(authority=dict(on=False)); s.calls = []
    def set_authority(s, on, confirm=None, loop_verdict=None):
        s.calls.append((on, confirm, loop_verdict)); s.st['authority'] = dict(on=bool(on)); return dict(ok=True)


def world(route_ok=False, t=-2.11, limits=dict(expand_auto=True)):
    # V0.11 (S0-21): sections 1-5 are V0.02's authority that raises by itself (expand_auto True = engine_safety.authority_reduce_only off,
    # V0.10 exactly); section 6 is the default since V0.11 (limits=None: it lowers risk by itself, a raise is a proposal you approve)
    E = Env(usd=120., px=65000.); b = E.bot; E.harvest_on(91.); E.step(3)
    L = LP.Loop(E.home, log=lambda *a: None, notify=lambda t: None, clock=E.clock)
    L.st['verdicts']['hv_shadow'] = dict(verdict='אוסף נתונים', route='harvest', start=dict(t=t, days=364))
    L.route_check = lambda route: dict(ok=route_ok, why=None if route_ok else 't=-0.01 < 2.4')
    ls = LSN.Loop(E.home); msgs = []
    A = AUT.Authority(L, notify=msgs.append, log=lambda *a: None, clock=E.clock, limits=limits)
    return E, b, L, ls, A, msgs


def days(A, b, L, ls, n, start=1, ratio=1., aib=None):
    out = []
    for i in range(n): out += A.daily({'main': b}, f'2026-12-{start + i:02d}', ratio=ratio, equity=120., lessons=ls, aib=aib, route_ok=L._route_ok)
    return out


# ---- 1. the click
E, b, L, ls, A, msgs = world()
r = A.set(True, equity=120., lessons=ls)
Ev = L.st['envelope']
check('1a. one click: the envelope is the whole account, 20% drawdown, 5% a day; the ladder at level 2; the lessons in mode a',
      r['ok'] and Ev['on'] and Ev['total_usd'] == 120. and Ev['per_family_usd'] == 120. and Ev['max_dd_pct'] == 20. and abs(Ev['max_day_loss_usd'] - 6.) < 1e-9 and L.level() == 2 and ls.st['mode'] == 'a', (r, Ev, L.level(), ls.st['mode']))
check('1b. it says what it may do, in a message', msgs and 'הסמכות פעילה' in msgs[-1])
check('1c. without it, the authority cannot set the lesson mode or promote', LSN.Loop(E.home).set_mode('a', by='authority').get('ok') is False)

# ---- 2. lowering: 3 days in a row, then the harvest is paused and its free cash goes to the core
acts = days(A, b, L, ls, 2)
check('2a. days 1 and 2: counted, the harvest still in real money', b.st['harvest']['mode'] == 'real' and A.A['strikes']['main'] == 2 and any(a['action'] == 'strike' for a in acts), (b.st['harvest']['mode'], A.A['strikes']))
before = float(b.st['harvest']['real']['budget_in']); acts = days(A, b, L, ls, 1, start=3)
h = b.st['harvest']
check('2b. day 3: paused (lots keep their sells), the free cash taken off its budget, the core sized again', h['mode'] == 'paused' and float(h['real']['budget_in']) < before
      and b.st['core'].get('pending') and L.st['loop_paused'].get('main') == '2026-12-03' and any(a['action'] == 'demote' and a['done'] for a in acts), (h['mode'], before, h['real'].get('budget_in'), acts))
check('2c. it is in the loop\'s decisions and was sent to you', any(d.get('family') == 'authority' and d.get('action') == 'demote' for d in L.st['decisions']) and any('הושהה' in m for m in msgs))
E2, b2, L2, ls2, A2, _ = world(); A2.set(True, equity=120., lessons=ls2); days(A2, b2, L2, ls2, 2)
L2.route_check = lambda route: dict(ok=True); days(A2, b2, L2, ls2, 1, start=3)
L2.route_check = lambda route: dict(ok=False, why='x'); days(A2, b2, L2, ls2, 2, start=4)
check('2d. a day on which the test holds again resets the count (no pause after 4 days with a break)', b2.st['harvest']['mode'] == 'real' and A2.A['strikes']['main'] == 2, (b2.st['harvest']['mode'], A2.A['strikes']))
E3, b3, L3, ls3, A3, _ = world(t=.5); A3.set(True, equity=120., lessons=ls3); days(A3, b3, L3, ls3, 5)
check('2e. a harvest whose test fails but that stands ahead of V7 (t>0) is not paused', b3.st['harvest']['mode'] == 'real')
E4, b4, L4, ls4, A4, _ = world(); days(A4, b4, L4, ls4, 5)
check('2f. authority off: nothing happens, ever', b4.st['harvest']['mode'] == 'real' and not L4.st.get('decisions'))

# ---- 3. lessons and the AI
L5 = ls.st['lessons']; L5['Lx'] = dict(id='Lx', key='t', src='gap', kind='tighten', effect='block_entry', value=None, status='ready', text='בדיקה', sleeve='harvest', tf=None, code=None,
                                     created=0, samples={}, evidence={}, shadow={}, repeat={}, events=[], seen=1)
L5['Ly'] = dict(L5['Lx'], id='Ly', status='shadow'); ai = AIStub()
L.st['verdicts']['ai'] = dict(verdict='מועמד לקידום'); acts = days(A, b, L, ls, 1, start=6, aib=ai)
check('3a. a lesson that finished its shadow (ready) is promoted by the authority; one still in shadow is not', L5['Lx']['status'] == 'promoted' and L5['Ly']['status'] == 'shadow', (L5['Lx']['status'], L5['Ly']['status']))
check('3b. the AI the loop calls a candidate gets its authority (with every lock of its own)', ai.st['authority']['on'] and ai.calls[-1][2] == 'מועמד לקידום' and A.A.get('ai_by_authority'))
L6 = LSN.Loop(E.home); L6.st['lessons']['Lz'] = dict(L5['Lx'], id='Lz', status='ready')
check('3c. without the authority on, by="authority" is refused (only the user\'s click)', L6.promote('Lz', by='authority').get('ok') is False)

# ---- 4. the freeze
E7, b7, L7, ls7, A7, m7 = world(); A7.set(True, equity=120., lessons=ls7)
days(A7, b7, L7, ls7, 1, ratio=1.); days(A7, b7, L7, ls7, 1, start=2, ratio=1.05); acts = days(A7, b7, L7, ls7, 1, start=3, ratio=.83)
check('4a. 21% under the peak: frozen, no raise (the ladder down to 0), a message', A7.A.get('frozen') and L7.level() == 1 and any('קפואה' in m for m in m7), (A7.A.get('frozen'), L7.level()))
ls7.st['lessons']['Lq'] = dict(L5['Lx'], id='Lq', status='ready'); ai7 = AIStub(); L7.st['verdicts']['ai'] = dict(verdict='מועמד לקידום'); days(A7, b7, L7, ls7, 1, start=4, ratio=.83, aib=ai7)
check('4b. frozen: no promotion and no AI authority', ls7.st['lessons']['Lq']['status'] == 'ready' and not ai7.st['authority']['on'])
check('4c. frozen: lowering still goes on (the harvest paused on its 3rd day)', b7.st['harvest']['mode'] == 'paused', b7.st['harvest']['mode'])
E8, b8, L8, ls8, A8, _ = world(); A8.set(True, equity=120., lessons=ls8); days(A8, b8, L8, ls8, 1, ratio=1.); days(A8, b8, L8, ls8, 1, start=2, ratio=.94)
check('4d. a 6% loss in one day freezes too', bool(A8.A.get('frozen')) and 'ביום' in A8.A['frozen']['why'], A8.A.get('frozen'))
r = A7.release()
check('4e. only your click lifts the freeze; the ladder back to level 2', r['ok'] and not A7.A.get('frozen') and L7.level() == 2)

# ---- 5. off
r = A.set(False, lessons=ls, aib=ai)
check('5a. one click turns all of it off: envelope, ladder, lessons back to c, the AI authority it gave', r['ok'] and not L.st['envelope']['on'] and L.level() == 0 and ls.st['mode'] == 'c' and not ai.st['authority']['on'])
check('5b. nothing is sold by that: the paused harvest stays paused, its lots keep their sells', b.st['harvest']['mode'] == 'paused')

# ---- 6. V0.11 (S0-21): the default: the authority lowers risk by itself; what raises it is a proposal you approve (through the governance
# delay in the engine: tests/test_v011_stage0.py, B6). V0.10 turned on the AI brain's authority over the core with the AI's consent phrase it
# supplied itself, promoted expanding lessons (a rule gate lifted) and raised the ladder to level 2, with no click and no 24 hours.
E9, b9, L9, ls9, A9, m9 = world(limits=None); r = A9.set(True, equity=120., lessons=ls9)
check('6a. on: the envelope and the lessons in mode a, but the ladder is NOT raised to level 2 (V0.10: level 2 with the phrase it supplied); the message says raises are proposed to you',
      r['ok'] and AUT.LIMITS['expand_auto'] is False and A9.lim['expand_auto'] is False and L9.st['envelope']['on'] and L9.level() == 1 and ls9.st['mode'] == 'a' and 'תוצע לך' in m9[-1], (L9.level(), m9[-1:]))
LT = ls9.st['lessons']; LT['L91'] = dict(L5['Lx'], id='L91', status='ready'); LT['L92'] = dict(L5['Lx'], id='L92', kind='expand', effect='gate_relax', value='event_window', sleeve='*', status='ready')
ai9 = AIStub(); L9.st['verdicts']['ai'] = dict(verdict='מועמד לקידום'); n9 = len(m9); acts = days(A9, b9, L9, ls9, 1, start=6, aib=ai9)
check('6b. the AI the loop calls a candidate does NOT get its authority by itself: set_authority is never called; one "ai_proposed" record, one message, on the card (V0.10: on, with the phrase it supplied)',
      ai9.calls == [] and not ai9.st['authority']['on'] and not A9.A.get('ai_by_authority') and [a['action'] for a in acts].count('ai_proposed') == 1 and 'ai' in A9.A['proposals']
      and sum('מוח ה-AI' in m for m in m9[n9:]) == 1 and any(p['kind'] == 'ai' for p in A9.view()['proposals']), (ai9.calls, [a['action'] for a in acts], m9[n9:]))
check('6c. a ready TIGHTENING lesson is still promoted by the authority; a ready EXPANDING one (a rule gate lifted) stays ready and is proposed (V0.10: promoted, the gate lifted in real money)',
      LT['L91']['status'] == 'promoted' and LT['L92']['status'] == 'ready' and 'lesson:L92' in A9.A['proposals'] and 'event_window' not in ls9.plan()['relax'], (LT['L91']['status'], LT['L92']['status'], list(A9.A['proposals'])))
acts = days(A9, b9, L9, ls9, 1, start=7, aib=ai9)
check('6d. the next day the same proposals stand, with no second message (told again after 7 days)', not [a for a in acts if a['action'].endswith('_proposed')] and set(A9.A['proposals']) == {'ai', 'lesson:L92'}, [a['action'] for a in acts])
r_ = A9.apply('lesson:L92', lessons=ls9)
check('6e. your approval (apply, once the governance delay has passed) promotes the expanding lesson; the proposal leaves the list', r_['ok'] and LT['L92']['status'] == 'promoted' and 'lesson:L92' not in A9.A['proposals']
      and 'event_window' in ls9.plan()['relax'], (r_, LT['L92']['status']))
A9.A['frozen'] = dict(t='x', why='בדיקה'); rf_ = A9.apply('lesson:L91', lessons=ls9); days(A9, b9, L9, ls9, 1, start=8, aib=ai9)
check('6f. frozen: an approval that comes due is not applied, and the proposals are withdrawn', not rf_['ok'] and not A9.A.get('proposals'), (rf_, A9.A.get('proposals')))
L9.st['autonomy']['level'] = 0; rr_ = A9.release()
check('6g. lifting a freeze does not raise the ladder to level 2 (V0.10 did)', rr_['ok'] and L9.level() == 1, L9.level())
days(A9, b9, L9, ls9, 1, start=9, aib=ai9); A9.set(False, lessons=ls9, aib=ai9)
check('6h. turned off: its proposals go with it', 'proposals' not in A9.A and not A9.view().get('proposals'))
E10, b10, L10, ls10, A10, _ = world(); A10.set(True, equity=120., lessons=ls10); ai10 = AIStub(); L10.st['verdicts']['ai'] = dict(verdict='מועמד לקידום'); days(A10, b10, L10, ls10, 1, start=6, aib=ai10)
check('6i. expand_auto True (engine_safety.authority_reduce_only off): V0.10 exactly: level 2, the AI on with the phrase it supplies, no proposals on the card',
      L10.level() == 2 and ai10.st['authority']['on'] and ai10.calls and not A10.A.get('proposals') and 'proposals' not in A10.view() and 'reduce_only' not in A10.view())

eng = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', 'engine.py'), encoding='utf-8').read()
check('5c. the engine: the route, the daily call before the weekly decision, the lessons flag after a restart, the card on the live and loop pages',
      "self.path.startswith('/api/loop/authority')" in eng and 'authority_daily(day)' in eng and eng.find('authority_daily(day)  ') < eng.find('LOOP.decide(bots=ACCTS,day=day)')
      and "X28['loop'].authority_on=" in eng and all('id="authcard"' in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app', f), encoding='utf-8').read() for f in ('live.html', 'loop.html')))
done()
