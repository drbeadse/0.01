"""9.9.24: the error loop (app/lessons.py), the learner over the 28 frames (app/learn28.py), the consensus multiplier, and how the
executor applies a lesson (livebot._lessons, _lesson_block, _entry_usd, the order stamp).
Held here: the kind of a lesson comes from a table, not from judgement; mode c (the default) puts nothing in force; mode a puts only
tightening lessons in force; nothing is ever promoted without a click (1,000 days of strong evidence: zero promotions); shadow
evidence is only what came AFTER the lesson entered shadow; an event counts once; a failure that repeats under a lesson in force is
counted; with lessons a new buy is never larger than without them; the override lifts a lesson's block; sales are never touched;
every switch off = 9.9.23; the learner never reads its own future.
Synthetic data and the mock exchange only: no internet, no keys, no real orders."""
import os, sys, re, json, time, tempfile, random, math
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP); sys.path.insert(0, here)
os.environ['BOT_CEX_PUBLIC'] = 'http://127.0.0.1:9246/api/spot/rest-public'; os.environ['BOT_CEX_PRIVATE'] = 'http://127.0.0.1:9246/api/spot/rest'
os.environ.pop('BOT_HALT_MODE', None)
import mock_cex as MK, livebot as LB, lessons as LS, gapaudit as GA, consensus as CNS, learn28 as L28, costs as CO, stamp as SP, tf28 as TF
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
def src(f): return open(os.path.join(APP, f), encoding='utf-8').read()
DAY = 86400.
def loop(mode=None, **cfg):
    T = [1_800_000_000.]; L = LS.Loop(tempfile.mkdtemp(), cfg=cfg, clock=lambda: T[0])
    if mode: L.set_mode(mode, by='user')
    return L, T
def good(tag, t, n=40, mean=.01, seed=0):
    r = random.Random(seed); return [(f'{tag}{i}', t - (n - i) * 3600., mean + r.uniform(-.004, .004)) for i in range(n)]

# ---------------------------------------------------------------- 1. the kind is a table
check('1a. tighten = an entry block, a size factor from 0 to 1, a higher required edge; everything else is expand or a report', [LS.classify(e, v) for e, v in (('block_entry', None), ('size_mult', .5), ('size_mult', 1.), ('size_mult', 0), ('min_edge', .2),
      ('size_mult', 1.01), ('size_mult', 'x'), ('weight_mult', .5), ('weight_mult', 2.), ('gate_relax', 'rule_a1_core0'), ('target', 'swing'), ('report', None), ('משהו', None))]
      == ['tighten'] * 5 + ['expand'] * 6 + ['report'] * 2)
check('1b. a weight multiplier is expand even below 1 (less weight for a bearish part is more exposure); the gates a lesson may lift are gapaudit\'s four', LS.classify('weight_mult', .1) == 'expand' and LS.RELAXABLE == GA.RELAXABLE and LS.t_required(7) == __import__('measure').t_required(7))

# ---------------------------------------------------------------- 2. mode c: the default. Nothing is in force
L, T = loop()
a = L.observe('errors', 'errors:x:core', 'size_mult', .5, 'core', 'מנות הליבה מפסידות', samples=good('a', T[0])); b = L.observe('gap', 'gap:rule_a1_core0', 'gate_relax', 'rule_a1_core0', '*', 'כלל A1 עולה כסף', samples=good('b', T[0]))
v = L.cycle(); st = {x['id']: x for x in v['lessons']}
check('2a. the default mode is c; with the evidence passed both lessons run in SHADOW, the tightening one too', v['mode'] == 'c' and st[a]['status'] == 'shadow' and st[b]['status'] == 'shadow' and st[a]['kind'] == 'tighten' and st[b]['kind'] == 'expand' and st[a]['passed'] and v['in_force'] == 0, [(x['id'], x['status']) for x in v['lessons']])
p = L.plan(); check('2b. the plan the executor reads is empty and not enforced: real money does exactly what 9.9.23 did', p['enforce'] is False and not p['blocks'] and not p['size'] and not p['relax'] and not p['weights'] and not p['targets'] and not p['ids'] and p['mode'] == 'c')
L2, T2 = loop(); c0 = L2.observe('errors', 'k', 'size_mult', .5, 'core', 'מעט מדי', samples=good('c', T2[0], n=10)); L2.observe('errors', 'k2', 'block_entry', None, 'bid', 'חלש', samples=[(f'd{i}', T2[0] - i * 3600., .0041 if i % 2 else -.004) for i in range(40)]); v2 = L2.cycle()
check('2c. too few events, or a t under the bar for the number of lessons tried: the lesson stays "proposed"', all(x['status'] == 'proposed' for x in v2['lessons']) and v2['bar'] == LS.t_required(1), [(x['status'], x['evidence']) for x in v2['lessons']])

# ---------------------------------------------------------------- 3. mode a: chosen with a click, no phrase
# V0.11 (S0-20): sections 3, 4 and 8a put a lesson on the CORE; they run with lessons.core_exempt off (V0.10: a lesson reached the core).
# With it on (the default) a lesson never touches the core: tests/test_v011_stage0.py, B6.
L, T = loop(core_exempt=False); r_bad = L.set_mode('a', by='engine'); r_x = L.set_mode('b', by='user'); r_ok = L.set_mode('a', by='user')
check('3a. the mode is chosen by the user with one call (no phrase); a wrong value or another caller is refused', r_ok == dict(ok=True, mode='a') and not r_bad['ok'] and not r_x['ok'] and 'confirm' not in LS.Loop.set_mode.__code__.co_varnames and L.view()['mode_by'] == 'בחרת')
a = L.observe('errors', 'errors:x:core', 'size_mult', .5, 'core', 'מנות הליבה מפסידות', samples=good('a', T[0])); b = L.observe('gap', 'gap:rule_a1_core0', 'gate_relax', 'rule_a1_core0', '*', 'כלל A1 עולה כסף', samples=good('b', T[0]))
k = L.observe('gap', 'gap:block', 'block_entry', None, 'bid', 'חסימת קניית טווח', samples=good('k', T[0])); v = L.cycle(); st = {x['id']: x for x in v['lessons']}; p = L.plan()
check('3b. mode a: a tightening lesson is in force at once, an expanding one runs in shadow', st[a]['status'] == 'active' and st[k]['status'] == 'active' and st[b]['status'] == 'shadow' and v['in_force'] == 2)
check('3c. the plan: an entry block for its sleeve, a size factor for its sleeve, nothing that expands', p['enforce'] is True and p['size'] == {'core': .5} and [(x['id'], x['sleeve']) for x in p['blocks']] == [(k, 'bid')] and not p['relax'] and not p['weights'] and not p['targets'] and set(p['ids']) == {a, k})
L.set_mode('c', by='user'); st = {x['id']: x for x in L.view()['lessons']}
check('3d. back to c: the lessons mode a put in force go back to shadow, and the plan is empty again', st[a]['status'] == 'shadow' and st[k]['status'] == 'shadow' and L.plan()['enforce'] is False)

# ---------------------------------------------------------------- 4. 1,000 days without a click
for mode in ('c', 'a'):
    L, T = loop(mode, core_exempt=False); ids = []
    for d in range(1000):
        T[0] += DAY
        ids = [L.observe('gap', 'gap:event_window', 'gate_relax', 'event_window', '*', 'חלון אירוע עולה כסף', samples=[(f'e{d}_{i}', T[0] - i * 600., .01 + .001 * ((d + i) % 5)) for i in range(3)]),
               L.observe('twin', 'twin:target:swing', 'target', 'swing', 'swing', 'יעד נמדד טוב מהקבוע', samples=[(f't{d}', T[0], .005 + .001 * (d % 3))]),
               L.observe('gap', 'w', 'weight_mult', {'tf28_d1': 2.}, '*', 'משקל למקור', samples=[(f'w{d}', T[0], .004 + .001 * (d % 4))]),
               L.observe('errors', 'errors:x:core', 'size_mult', .5, 'core', 'מפסיד', samples=[(f's{d}', T[0], .006 + .001 * (d % 2))])]
        if d % 25 == 0 or d == 999: L.cycle()
    v = L.view(); st = {x['id']: x for x in v['lessons']}; p = L.plan()
    check(f'4{mode}. mode {mode}, 1,000 days of strong evidence and no click: ZERO promotions; the expanding lessons are "ready" and change nothing (no gate lifted, no weight, no measured target in real money)',
          all(st[i]['status'] != 'promoted' for i in ids) and all(st[i]['status'] == 'ready' for i in ids[:3]) and st[ids[3]]['status'] == ('active' if mode == 'a' else 'ready') and not p['relax'] and not p['weights'] and not p['targets']
          and (p['size'] == ({'core': .5} if mode == 'a' else {})), [(st[i]['status'], st[i]['shadow']) for i in ids])
check('4x. nothing in lessons.py sets the status "promoted" but promote(), and only the user (or, V0.02, the authority the user turned on) calls it',
      len(re.findall(r"status='promoted'", src('lessons.py'))) == 1 and "if by != 'user' and not (by == 'authority' and getattr(self, 'authority_on', False)): return dict(ok=False, error='קידום לקח הוא רק בלחיצה של המשתמש')" in src('lessons.py'))

import copy as _cp
_keep = _cp.deepcopy(L.st); _t = [x for x in L.st['lessons'].values() if x['effect'] == 'size_mult' and x['kind'] == 'tighten']
for x in _t: x.update(status='promoted', value=2.5)
_p = L.plan(); L.st = _keep
check('4y. a size lesson can never make a buy larger: a factor of 2.5 that reached the state by any road leaves the plan with 1 at most', len(_t) >= 1 and bool(_p['size']) and all(0. <= f <= 1. for f in _p['size'].values()), _p['size'])

# ---------------------------------------------------------------- 5. the click
r0 = L.promote(ids[0]); r1 = L.promote(ids[0], by='engine'); r2 = L.promote(ids[0], by='user'); r3 = L.promote(ids[1], by='user'); r4 = L.promote(ids[2], by='user'); p = L.plan()
check('5a. promote without by="user" is refused; with it the lesson is promoted', not r0['ok'] and not r1['ok'] and r2['ok'] and r2['lesson']['status'] == 'promoted' and r3['ok'] and r4['ok'])
check('5b. only now the plan carries what expands: the gate lifted, the weight for the consensus, the measured target of the swing', p['relax'] == ['event_window'] and p['weights'] == {'tf28_d1': 2.} and p['targets'] == {'swing': True} and p['enforce'] is True)
r5 = L.off(ids[0]); r6 = L.off(ids[0], by='user'); p2 = L.plan()
check('5c. a lesson is turned off with a click (only the user), and leaves the plan at once', not r5['ok'] and r6['ok'] and r6['lesson']['status'] == 'retired' and p2['relax'] == [])
L.observe('gap', 'gap:event_window', 'gate_relax', 'event_window', '*', 'שוב', samples=[('new1', T[0], .02)]); L.cycle(); st = {x['id']: x for x in L.view()['lessons']}
check('5d. a retired lesson is not proposed again by the loop; on() (the user) sends it back to be judged', st[ids[0]]['status'] == 'retired' and not L.on(ids[0])['ok'] and L.on(ids[0], by='user')['ok'] and L.st['lessons'][ids[0]]['status'] == 'proposed')
Lx, Tx = loop('a'); bad = Lx.observe('gap', 'gap:risk', 'gate_relax', 'risk_block', '*', 'ניסיון להרים שער סיכון', samples=good('r', Tx[0])); Lx.cycle(); Lx.promote(bad, by='user')
rp = Lx.observe('gap', 'rep', 'report', None, '*', 'דיווח'); px = Lx.plan()
check('5e. even promoted, a lesson can lift only the four rule gates: a risk gate never reaches the plan; a report cannot be promoted at all', px['relax'] == [] and not Lx.promote(rp, by='user')['ok'] and Lx.st['lessons'][rp]['status'] == 'advice')

# ---------------------------------------------------------------- 6. shadow evidence is what came after
# V0.11 stage 1 (FB-5): 6c and 6e feed many gap events within the same minute and count each one; they run with lessons.t_cases off (V0.10's
# counting). With it on (the default) the blocks of one gate in one hour are one independent case: tests/test_v011_f2.py, FB-5.
L, T = loop(t_cases=False); a = L.observe('gap', 'gap:rule_a2_cap', 'gate_relax', 'rule_a2_cap', '*', 'A2', samples=good('p', T[0], n=60)); L.cycle(); t_sh = T[0]
T[0] += 30 * DAY; L.cycle(); s1 = L.st['lessons'][a]
check('6a. 30 days in shadow with no new event: still shadow (the 60 events from before the shadow count for nothing there)', s1['status'] == 'shadow' and s1['shadow']['n'] == 0 and s1['evidence']['n'] == 60)
L.observe('gap', 'gap:rule_a2_cap', 'gate_relax', 'rule_a2_cap', '*', 'A2', samples=[(f'n{i}', t_sh + (i + 1) * 3600., .01 + .001 * (i % 4)) for i in range(19)]); L.cycle(); s2 = dict(L.st['lessons'][a])
L.observe('gap', 'gap:rule_a2_cap', 'gate_relax', 'rule_a2_cap', '*', 'A2', samples=[('n19', t_sh + 20 * 3600., .012)]); L.cycle(); s3 = L.st['lessons'][a]
check('6b. ready needs enough events AFTER the shadow began (19 is not 20), enough days and t over the bar', s2['status'] == 'shadow' and s2['shadow']['n'] == 19 and s3['status'] == 'ready' and s3['shadow']['n'] == 20 and s3['shadow']['days'] >= 14)
Lq, Tq = loop(t_cases=False); q = Lq.observe('gap', 'q', 'gate_relax', 'rule_a2_cap', '*', 'A2', samples=good('p', Tq[0], n=60)); Lq.cycle(); Lq.observe('gap', 'q', 'gate_relax', 'rule_a2_cap', '*', 'A2', samples=[(f'n{i}', Tq[0] + i + 1, .01 + .001 * (i % 4)) for i in range(40)]); Tq[0] += 3 * DAY; Lq.cycle()
check('6c. ... 40 good events in 3 days are not 14 days: still shadow', Lq.st['lessons'][q]['status'] == 'shadow' and Lq.st['lessons'][q]['shadow']['n'] == 40)
n0 = len(L.st['lessons'][a]['samples']); L.observe('gap', 'gap:rule_a2_cap', 'gate_relax', 'rule_a2_cap', '*', 'A2', samples=good('p', t_sh, n=60) + [('n19', 0, 9.)])
check('6d. an event id counts once, ever: feeding the same events again changes nothing', len(L.st['lessons'][a]['samples']) == n0 and L.st['lessons'][a]['samples']['n19'][1] == .012)
L.observe('gap', 'gap:rule_a2_cap', 'gate_relax', 'rule_a2_cap', '*', 'A2', samples=[(f'z{i}', T[0] + i, -.02 - .001 * (i % 3)) for i in range(60)]); L.cycle()
check('6e. a ready lesson whose shadow record no longer clears the bar goes back to shadow', L.st['lessons'][a]['status'] == 'shadow')

# ---------------------------------------------------------------- 7. not twice, and retiring
L, T = loop('a'); a = L.observe('errors', 'errors:x:core', 'size_mult', .5, 'core', 'מפסיד', samples=good('a', T[0])); L.cycle(); T[0] += DAY
L.observe('errors', 'errors:x:core', 'size_mult', .5, 'core', 'מפסיד', samples=[('f1', T[0], .02), ('f2', T[0], .03), ('ok1', T[0], -.01), ('old', T[0] - 9 * DAY, .05)]); x = L.st['lessons'][a]; al = [y for y in L.view()['alerts'] if y['id'] == a]
check('7a. a new failure of a signature whose lesson is already in force is counted (2 new ones; a gain and an event from before are not) and raises an alert', x['repeat']['count'] == 2 and len(al) == 1 and 'חזרה על טעות' in al[0]['text'] and L.view()['repeats'] == 2)
L.observe('errors', 'errors:x:core', 'size_mult', .5, 'core', 'מפסיד', samples=[(f'h{i}', T[0] + 60 + i, -.02 - .001 * (i % 3)) for i in range(40)]); T[0] += 20 * DAY; L.cycle(); x = L.st['lessons'][a]
check('7b. a lesson in force whose record since it was measured turns significantly against it: a proposal to retire and an alert; it is NOT turned off by itself', x['status'] == 'active' and x.get('retire_proposed') and any('מזיק' in y['text'] for y in L.view()['alerts']))
L.cycle(block_share=.7); L3, T3 = loop(); L3.cycle(block_share=.2)
check('7c. lessons that blocked entries more than half of the week raise an alert', any('חסמו כניסות ב-70%' in y['text'] for y in L.view()['alerts']) and not L3.view()['alerts'])
Lr = LS.Loop(L.home, clock=lambda: T[0]); va, vb = L.view(), Lr.view()
check('7d. the loop is on disk: a new process sees the same mode, lessons, counters and log', va['mode'] == vb['mode'] and [(y['id'], y['status'], y['repeat'], y['n_samples']) for y in va['lessons']] == [(y['id'], y['status'], y['repeat'], y['n_samples']) for y in vb['lessons']] and len(vb['log']) == len(va['log']))

# ---------------------------------------------------------------- 8. min_edge against the stamp, and the feeds
L, T = loop('a', core_exempt=False); e = L.observe('measure', 'measure:1d:100', 'min_edge', 0., 'core', 'האחוז הנמדד לא מחזיק', samples=good('m', T[0])); L.cycle()
stp = lambda edge: dict(by_sleeve=dict(core=dict(tf='1d', by_size={'100': dict(edge_net=edge, grade='B')})))
p_none = L.plan(stamp=stp(None)); p_neg = L.plan(stamp=stp(-.1)); p_pos = L.plan(stamp=stp(.3)); p_no = L.plan()
check('8a. min_edge: the sleeve is blocked while the stamp has no measured net edge above the minimum, and free when it has one', [bool(x['blocks']) for x in (p_none, p_neg, p_pos, p_no)] == [True, True, False, True] and p_pos['min_edge'] == {'core': 0.} and p_none['blocks'][0]['sleeve'] == 'core')
L, T = loop()
gv = dict(ok=True, ledger=dict(rows=[dict(code='rule_a1_core0', he='כלל A1', value_usd=-12., graded=40, verdict='השער עולה כסף', t=-4.), dict(code='risk_block', he='רשות הסיכון', value_usd=-30., graded=50, verdict='השער עולה כסף', t=-5.),
                                    dict(code='pause_feed', he='אין מחיר', value_usd=9., graded=40, verdict='השער חוסך כסף', t=4.)]),
          samples={'rule_a1_core0': [[T[0] - i * 3600., .01 + .001 * (i % 3)] for i in range(40)]}, opportunities=dict(n=10, by_stage=dict(no_signal=dict(n=7, lost_usd=20.), exit_early=dict(n=3, lost_usd=4.))))
n_g = L.feed_gap(gv); L.cycle(); by = {x['key']: x for x in L.view()['lessons']}
check('8b. the gap feed: a rule gate that may be lifted gets a lesson with its what-ifs as samples (it goes to shadow); a risk gate that costs money is a report, never an effect; a gate that saves money gets nothing; "no part proposed an entry" is a report',
      by['gap:rule_a1_core0']['status'] == 'shadow' and by['gap:rule_a1_core0']['effect'] == 'gate_relax' and by['gap:rule_a1_core0']['n_samples'] == 40 and by['gap:risk_block']['kind'] == 'report' and by['gap:risk_block']['status'] == 'advice'
      and 'gap:pause_feed' not in by and by['gap:no_signal']['kind'] == 'report' and 'gap:exit_early' in by and n_g == 4, sorted(by))
n1 = L.feed_gap(gv); check('8c. the same report fed again is the same lessons (same signatures), not new ones', len(L.view()['lessons']) == 4 and by['gap:rule_a1_core0']['n_samples'] == 40 and L.st['lessons'][by['gap:no_signal']['id']]['seen'] == 2)
ev_ = dict(trades=dict(real_main=dict(label='אמיתי main', by_cause=[dict(title='העלות אכלה את הרווח')], last=[dict(track='CORE', t0=f'2026-11-{d:02d} 10:00', t1=f'2026-11-{d:02d} 18:00', net_pct=-.4 - .01 * (d % 3)) for d in range(1, 29)] + [dict(track='BID', t0='2026-11-01 10:00', t1='2026-11-02 10:00', net_pct=1.)],
                                      worst=[dict(track='CORE', t0='2020-01-01 00:00', t1='2020-01-02 00:00', net_pct=-50.)])), where=[dict(what='כיוון 7 ימים', state='תנודתיות גבוהה', significant=True, worse_pct=12, t=3.1, n=80)], execution=dict(causes=[dict(code='fee_gap', title='העמלה ששולמה שונה', size='0.3%')]))
L.feed_errors(ev_); by = {x['key']: x for x in L.view()['lessons']}; ec = L.st['lessons'][by['errors:real_main:core']['id']]
check('8d. the errors feed: the evidence is every recent closed lot of the track (28 of the core, 1 of the range buy), never the hand-picked worst ones; benefit = minus the lot\'s net; the cause is text',
      by['errors:real_main:core']['effect'] == 'size_mult' and by['errors:real_main:core']['kind'] == 'tighten' and len(ec['samples']) == 28 and all(b > 0 for t, b in ec['samples'].values()) and by['errors:real_main:bid']['n_samples'] == 1
      and 'העלות אכלה' in by['errors:real_main:core']['text'] and any(k.startswith('errors:where:') for k in by) and 'errors:exec:fee_gap' in by)
L.feed_measure(dict(since='2026-11-01', rows=[dict(tf='1d', usd=100., p=2.1, n=14, mean_net=-.3, promised=.4, holds=False), dict(tf='4h', usd=100., p=1., n=40, mean_net=.2, promised=.2, holds=True)]))
L.feed_twins(dict(swing_paper=dict(trades=[dict(t=1., pnl_pct=-1.)]), swing_paper_meas=dict(trades=[dict(t=2., pnl_pct=1.5), dict(t=3., result='לא התמלאה')]), harvest=dict(shadow=dict(closed=[dict(id=1, t1=5., pnl=.01)]), shadow_meas=dict(closed=[dict(id=1, t1=6., pnl=.03)]))))
L.feed_reports('loop', [('one', 'ההחלטה האחת מפגרת אחרי V7'), ('', 'ריק'), ('x', '')]); by = {x['key']: x for x in L.view()['lessons']}
sw = L.st['lessons'][by['twin:target:swing']['id']]['samples']; hvs = L.st['lessons'][by['twin:target:harvest']['id']]['samples']
check('8e. a measured percent that did not hold is a tightening lesson (min_edge); the measured twins are "target" lessons whose sample is measured minus fixed; the loop\'s verdicts are reports',
      by['measure:1d:100']['effect'] == 'min_edge' and 'measure:4h:100' not in by and by['twin:target:swing']['kind'] == 'expand' and len(sw) == 1 and abs(list(sw.values())[0][1] - .025) < 1e-9 and abs(list(hvs.values())[0][1] - .02) < 1e-9 and by['loop:one']['kind'] == 'report' and len([k for k in by if k.startswith('loop:')]) == 1)
ok_ = True
for junk in (None, {}, dict(ok=True), dict(ok=True, ledger='x'), [], 'x'):
    try: L.feed_gap(junk if isinstance(junk, dict) or junk is None else {}); L.feed_errors(junk if isinstance(junk, dict) else None); L.feed_measure(junk if isinstance(junk, dict) else None); L.feed_twins(junk if isinstance(junk, dict) else None); L.feed_reports('x', None)
    except Exception as e_: ok_ = False; print(type(e_).__name__, e_)
check('8f. a feed given nothing or something broken does nothing and raises nothing', ok_)

# ---------------------------------------------------------------- 9. the consensus multiplier
rec = [dict(src='a', n=40, right=30, wrong=10), dict(src='b', n=10, right=2, wrong=8)]
board = CNS.build([dict(src='a', kind='prob', h=24, value=.7), dict(src='b', kind='prob', h=24, value=.2), dict(src='tf28_d1', kind='prob', h=24, value=.9, base=.5, novote=True), dict(src='tf28_h4', kind='prob', h=4, value=.1, base=.5, novote=True)])
b0 = CNS.build([dict(src='a', kind='prob', h=24, value=.7), dict(src='b', kind='prob', h=24, value=.2)])
check('9a. weights and the one decision with mult=None are exactly the old ones', CNS.weights(rec) == CNS.weights(rec, None) == {'a': round(.1 + 20 / 70, 4), 'b': .1} and CNS.one(b0, .5, rec) == CNS.one(b0, .5, rec, None))
d_plain = CNS.one(b0, .5, rec); d_board = CNS.one(board, .5, rec)
check('9b. the 28 frames on the board are graded rows with no vote: the one decision, the group counts and the contradictions are as without them', len(board['rows']) == 4 and d_board == d_plain and board['groups']['short'] == b0['groups']['short'] and board['contradictions'] == b0['contradictions'])
d_m = CNS.one(board, .5, rec, mult={'tf28_d1': 3.}); w_m = CNS.weights(rec, {'a': .5, 'tf28_d1': 3., 'bad': 'x'})
check('9c. a multiplier from a promoted lesson: the part it names votes, with the floor times the factor; a part\'s earned weight is multiplied; a broken value is ignored', [v_['src'] for v_ in d_m['voters']] == ['a', 'b', 'tf28_d1'] and d_m['voters'][2]['w'] == .3 and abs(w_m['a'] - (.1 + 20 / 70) * .5) < 2e-4
      and 'bad' not in w_m and d_m['score'] != d_plain['score'])

# ---------------------------------------------------------------- 10. the learner over the frames
rs = np.random.RandomState(7); n = 6000; o = np.empty(n); h = np.empty(n); l = np.empty(n); c = np.empty(n); ih = np.empty(n, np.int64); il = np.empty(n, np.int64); px_ = 100.; prev_up_top = False
for i in range(n):
    up_ = rs.rand() < (.75 if prev_up_top else .42); body = abs(rs.normal(0, .004)) + .0005; o[i] = px_; c[i] = px_ * (1 + body if up_ else 1 - body); w1 = abs(rs.normal(0, .001)); w2 = abs(rs.normal(0, .001))
    h[i] = max(o[i], c[i]) * (1 + w1); l[i] = min(o[i], c[i]) * (1 - w2); ih[i] = i * 60 + (50 if up_ else 5); il[i] = i * 60 + (5 if up_ else 50); px_ = c[i]; prev_up_top = up_ and (c[i] - l[i]) / (h[i] - l[i]) >= 2 / 3
t0 = np.arange(n, dtype=np.int64) * 60 + 29_000_000; R = dict(o=o, h=h, l=l, c=c, ih=ih + 29_000_000, il=il + 29_000_000, tie=np.zeros(n, np.int64), n=np.full(n, 60), t0=t0, t1=t0 + 60)
F = L28.frame(R, '1h', CO.Costs()); rc = F['record']
check('10a. a planted habit (after a rising candle that closed in its upper third, 75% rise) is found walking forward: better calibrated than the base rate, the up leans are right far more often than the base', F['ok'] and rc['skill'] and rc['up_right_pct'] > rc['base_pct'] + 10 and rc['n'] > 3000 and F['n_cells'] >= 4, rc)
st_ = L28._states(o, h, l, c, R['ih'], R['il'], R['tie'], 60); up_a = (c > o).astype(float); p1, cn1, b1 = L28._walk(st_, up_a, 20.)
o2, h2, l2, c2 = o.copy(), h.copy(), l.copy(), c.copy(); c2[4000:] = o2[4000:] * .9; l2[4000:] = c2[4000:] * .99; st2 = L28._states(o2, h2, l2, c2, R['ih'], R['il'], R['tie'], 60); p2, cn2, b2 = L28._walk(st2, (c2 > o2).astype(float), 20.)
check('10b. no forecast reads its own future: changing every candle from 4,000 on changes no forecast written before it', np.array_equal(st_[:4000], st2[:4000]) and np.allclose(p1[:4000], p2[:4000], equal_nan=True) and np.array_equal(cn1[:4000], cn2[:4000]) and not np.allclose(p1[4100:], p2[4100:], equal_nan=True))
ok_ = True
for k_ in (500, 2000, 4000, 4001, 4002, 4003):
    ub = up_a.copy(); ub[k_:] = 1. - ub[k_:]; pb, cb, bb = L28._walk(st_, ub, 20.); ok_ = ok_ and np.allclose(p1[:k_], pb[:k_], equal_nan=True) and np.allclose(b1[:k_], bb[:k_], equal_nan=True)
check('10b2. the forecast written at the close of candle i does not know the outcome of candle i+1: flipping every outcome from k on changes nothing before k', ok_ and int((st_[:4003] >= 0).sum()) > 3000)
check('10c. the forecast for the open candle: the state of the last closed one, the chance, the base, the two extremes and which is expected first', F['now'] and 0 < F['now']['p_up'] < 1 and F['now']['up_p50'] > 0 > F['now']['down_p50'] and F['now']['first_expected'] in ('שיא', 'שפל', 'לא ברור') and F['now']['he'])
cells_ = {x['cell']: x for x in F['cells']}; top = max(F['cells'], key=lambda x: x['t'])
check('10d. the table: the state with the planted habit has the highest t and is "decided" against the bar for the number of cells; the two extremes of every cell are a rise and a fall from the open', top['p_up'] > 65 and top['decided'] and 'שליש העליון' in top['he'] and 'נר עולה' in top['he']
      and all(x['up_p50'] >= 0 >= x['down_p50'] for x in F['cells']) and F['t_req_cell'] == __import__('measure').t_required(F['n_cells']))
few = L28.frame({k: v[:30] for k, v in R.items()}, '1h'); R8 = {k: v[:300] for k, v in R.items()}; f8 = L28.frame(R8, '8Y')
check('10e. a frame with too few candles is described and not judged', few['ok'] is False and 'לא הוכרע' in few['why'] and few['candles'] == 30)
summ = dict(ok=True, frames={'1h': dict(ok=True, he='שעה', sample='נמדד', verdict='מעניין', now=dict(F['now'])), '1d': dict(ok=True, he='יום', sample='נמדד', verdict='מת', now=dict(F['now'], enough=False)), '8Y': dict(ok=False), '1w': dict(ok=True, he='שבוע', sample='מדווח בלבד', now=dict(F['now']))})
now_ = float(F['now']['from_candle_t1']) * 60 + 600; S = L28.sources(summ, now=now_); S_old = L28.sources(summ, now=now_ + 3 * 3600)
check('10f. the consensus sources: only a frame that is measured, whose present cell has enough cases and whose forecast is about a candle still open; each one marked "no vote"', [s['src'] for s in S] == ['tf28_h1'] and S[0]['novote'] is True and S[0]['kind'] == 'prob' and S[0]['h'] == 1. and S_old == [])
bd = CNS.build(S); check('10g. ... and the board takes them as graded rows', len(bd['rows']) == 1 and bd['rows'][0].get('novote') is True and CNS.one(bd, .5) == CNS.one(CNS.build([]), .5))
check('10h. learn28 and lessons have no network code and place no order', all(not re.search(r'urllib|http\.client|socket|requests|websocket|cexapi', src(f)) and '.place(' not in src(f) for f in ('learn28.py', 'lessons.py')))

# ---------------------------------------------------------------- 11. the executor applies a lesson
MK.serve(9246); time.sleep(.3)
def reset(usd=106., btc=0.):
    with MK.LK: MK.ST.update(orders={}, sent=[], bal={'USD': usd, 'BTC': btc}, foreign=[], do429=0, orders_fail=0, px_fix=64000., strict_types=True, candle_422=0, type_refused=0)
def live_bot(**cfg):
    h_ = tempfile.mkdtemp(); os.makedirs(f'{h_}/state'); pushed = []
    b = LB.LiveBot(h_, cfg=dict(dict(poll_sec=1, chase_minutes=.1, chase_max_hours=.01), **cfg), notify=lambda m: pushed.append(m), log=lambda *a: None)
    b.save_keys(MK.KEY, MK.SECRET, 'sub1'); b.set_plan(dict(t='x', px=64000.)); b.set_mode('live', LB.CONFIRM); t_ = getattr(b, '_test_thread', None); (t_.join(30) if t_ else None)
    b.set_plan(dict(t='x', px=64000.)); return b, h_
def steps(b, n=2):
    for _ in range(n): b._bal_t = 0; b.st['_ext_scan'] = 0; b.step(); time.sleep(.1)
def plan(tg, day, **k): return dict(t='x', px=64000., twin=dict(value=106., capital=106., core_target=tg, decision_day=day, bid=dict(state=0)), short=dict(window=False), **k)
def sent(side=None): return [o for o in list(MK.ST['orders'].values()) if str(o.get('clientOrderId', '')).startswith('blco') and (side is None or str(o.get('side', '')).lower() == side)]
LSN = lambda **k: dict(dict(mode='a', enforce=True, blocks=[], size={}, relax=[], ids=['L1']), **k)
reset(); bot, H = live_bot(safety=dict(lessons_no_core=False)); steps(bot, 1)      # V0.11 (S0-20): a lesson on the core is V0.10 (live.safety.lessons_no_core off)
bot.set_plan(plan(.5, 'd1', lessons=LSN(blocks=[dict(id='L1', sleeve='core', why='מנות הליבה מפסידות')]))); steps(bot, 2)
lines = [json.loads(x) for f in os.listdir(f'{H}/state/live/blocks') for x in open(f'{H}/state/live/blocks/{f}', encoding='utf-8')]; stp_ = [s for s in bot.stops() if s['key'] == 'lessons']
check('11a. a lesson in force blocks the core buy: no order, the reason names the lesson, the ledger line says lesson_block, and the stops table shows it with a cancel button', not sent() and bot.blocked(entry=True, sleeve='core') and not bot.blocked(entry=True) and not bot.blocked(entry=True, sleeve='bid')
      and 'לקח L1' in bot._entry_why('core') and any(r['code'] == 'lesson_block' and r['sleeve'] == 'core' for r in lines) and len(stp_) == 1 and stp_[0]['stops'] is True and stp_[0]['cancel'] == 'override', (len(sent()), stp_))
r = bot.override('lessons', hours=1); steps(bot, 3)
check('11b. the user\'s override lifts the lesson\'s block: the buy goes', r['ok'] and len(sent('buy')) >= 1 and not bot.blocked(entry=True, sleeve='core') and [s for s in bot.stops() if s['key'] == 'lessons'][0]['overridden'] is True, len(sent('buy')))
bot.override('lessons', off=True)
reset(usd=20., btc=.002); bot, H = live_bot(); steps(bot, 1); bot.st['core']['btc'] = .002
bot.set_plan(plan(0., 'd2', lessons=LSN(blocks=[dict(id='L1', sleeve='*', why='הכול חסום'), dict(id='L2', sleeve='core', why='גם')], size={'*': 0., 'core': 0.}))); steps(bot, 3)
check('11c. a lesson never touches a sale: with every entry blocked and every size at zero, the core still sells down to its target', len(sent('sell')) >= 1 and not sent('buy'), (len(sent('sell')), len(sent('buy'))))
reset(); bot, H = live_bot(safety=dict(lessons_no_core=False)); steps(bot, 1); bot.set_plan(plan(.5, 'd1', lessons=LSN(size={'core': .5}))); bot.last_quote = bot.venue.quote()
u_half, nt = bot._entry_usd('core', 80.); u_bid, _ = bot._entry_usd('bid', 80.); bot.set_plan(plan(.5, 'd1', lessons=LSN(size={'core': 3., '*': 7.}))); u_big, _ = bot._entry_usd('core', 80.)
bot.set_plan(plan(.5, 'd1', lessons=LSN(size={'*': .25, 'core': .5}))); u_min, _ = bot._entry_usd('core', 80.); bot.set_plan(plan(.5, 'd1')); u_none, _ = bot._entry_usd('core', 80.)
check('11d. a size factor makes its sleeve\'s new buy smaller (the smaller of the sleeve\'s and the general one); a factor above 1 does nothing: never more than without lessons', u_half == 40. and u_bid == 80. and u_big == 80. and u_min == 20. and u_none == 80. and bot._cut_parts == [] and 'מעגל הטעויות' in nt[0])
rnd = random.Random(3); worst = 0.
for _ in range(400):
    L_ = dict(enforce=rnd.choice([True, True, False, None, 'x']), size=rnd.choice([{}, None, 'x', {'core': rnd.uniform(-2, 3)}, {'*': rnd.uniform(-1, 2), 'core': rnd.choice([None, 'x', float('nan'), rnd.uniform(0, 2)])}]), blocks=rnd.choice([[], None, 'x', [dict(sleeve='bid')]]))
    usd = rnd.uniform(0, 500); bot.set_plan(plan(.5, 'd1', lessons=L_, risk=rnd.choice([None, dict(size_factor=rnd.uniform(0, 2))]))); w_, _ = bot._entry_usd('core', usd); bot.set_plan(plan(.5, 'd1', risk=bot.plan.get('risk'))); wo_, _ = bot._entry_usd('core', usd); worst = max(worst, w_ - wo_)
check('11e. 400 random and broken lesson records: the dollars with lessons are never above the dollars without them, and nothing raises', worst <= 1e-9, worst)
bot.set_plan(plan(.5, 'd1', lessons=dict(blocks=[dict(id='L1', sleeve='core', why='x')], size={'core': .1}))); a1 = (bot.blocked(entry=True, sleeve='core'), bot._entry_usd('core', 80.)[0])
bot.set_plan(plan(.5, 'd1', lessons=LSN(blocks=[dict(id='L1', sleeve='core', why='x')], size={'core': .1}))); bot.cfg['safety']['lessons_gate'] = False; a2 = (bot.blocked(entry=True, sleeve='core'), bot._entry_usd('core', 80.)[0], bot.stops()); bot.cfg['safety']['lessons_gate'] = True
check('11f. a lessons record the engine did not mark enforced changes nothing; safety.lessons_gate off = 9.9.23', a1 == (False, 80.) and a2[:2] == (False, 80.) and not [s for s in a2[2] if s['key'] == 'lessons'])
bot.set_plan(plan(.5, 'd1', lessons=LSN(relax=['rule_a1_core0']))); rx = (bot._relaxed('rule_a1_core0'), bot._relaxed('event_window')); bot.set_plan(plan(.5, 'd1')); rx0 = bot._relaxed('rule_a1_core0')
check('11g. a rule gate is lifted only when the plan names it', rx == (True, False) and rx0 is False)
SUM = dict(frames={'1d': dict(ok=True)}); pst = SP.for_plan(None); bot.set_plan(plan(.5, 'd3', stamp=pst, lessons=LSN(size={'core': .9}))); steps(bot, 3)
recs = [r for r in bot.st['orders'].values() if r['sleeve'] == 'core']
check('11h. the stamp of the sleeve at the order\'s size and the lessons in force are kept with the order\'s record; they change nothing in the order', recs and all(isinstance(r.get('stamp'), dict) and r['stamp'].get('grade') in ('A', 'B', 'C', 'D') and r['stamp'].get('tf') == '1d' and r.get('lessons') == ['L1'] for r in recs)
      and pst['records_only'] is True, [r.get('stamp') for r in recs][:1])
reset(); bot2, H2 = live_bot(safety=dict(stamp_orders=False)); steps(bot2, 1); bot2.set_plan(plan(.5, 'd3', stamp=pst)); steps(bot2, 3); recs2 = [r for r in bot2.st['orders'].values() if r['sleeve'] == 'core']
check('11i. safety.stamp_orders off: the order record has no stamp (9.9.23)', recs2 and all('stamp' not in r for r in recs2))
bot.stop = True; bot2.stop = True

print('\nFAILED:', len(fails), fails) if fails else print('\nALL PASS')
sys.stdout.flush(); os._exit(1 if fails else 0)
