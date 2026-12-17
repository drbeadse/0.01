"""9.9.3 (audit Z1, Z2): the AI brain's 25-point/24h limit on the real target.
Z1: after any gap in the brain's say (a stale decision, a non-Claude decision, authority off) 9.9.2 measured the limit against the brain's
own pre-gap target, because nothing was recorded while V7 was in force: 20% -> 90% in one bar. Z2: the limit was symmetric, so a move
down was slowed too (Claude and V7 both at 0%, the account stayed 65% -> 40% -> 15% for 72 hours).
Each scenario first reproduces the 9.9.2 failure with the new switches off (auth_safety), then shows the fix (the defaults).
The scenarios are the audit's scripts (audit_v991/evidence/deep/A1-stage0-review/scripts/s_ai.py, s_ai_derisk.py)."""
import sys, os, tempfile, shutil
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
import aibrain as AB
T = [1_800_000_000.]; fails = []; HOMES = []
def clock(): return T[0]
def check(name, cond, info=''):
    print(('PASS ' if cond else 'FAIL ') + name, '' if cond else str(info)[:600]); (None if cond else fails.append(name))
OFF = dict(gap_ref=False, ref_min24=False, derisk_free=False)


class Run:
    """real_target once per 5-minute bar, as engine.live_plan_one calls it (base = V7's target)."""
    def __init__(s, safety=None, v7=.20):
        h = tempfile.mkdtemp(); HOMES.append(h); os.makedirs(h + '/state'); s.h = h
        s.ai = AB.AIBrain(h, clock=clock); s.ai.st['authority'] = dict(on=True, at='x'); s.v7 = v7
        if safety: s.ai.st['cfg']['auth_safety'] = dict(safety)
    def dec(s, exp, src='claude', nh=24):
        s.ai.st['decisions'].append(dict(id=f'ai{int(T[0])}', t=T[0], exposure=exp, harvest='off', source=src, next_h=nh))
    def in_force(s):
        r = s.ai.real_target(base=s.v7); return s.v7 if r is None else r['target']
    def bars(s, hours):
        seen = []
        for _ in range(int(round(hours * 12))):
            T[0] += 300; v = s.in_force()
            if not seen or seen[-1] != round(v, 4): seen.append(round(v, 4))
        return seen
    def first_after(s, exp, src='claude'):
        s.dec(exp, src); T[0] += 300; return round(s.in_force(), 4)


def ramp_then_stale(safety):
    r = Run(safety)
    for _ in range(3): r.dec(.90); r.bars(24)          # 20 -> 45 -> 70 -> 90
    r.bars(31)                                         # the brain is silent: its decision goes stale, V7 (20%) is in force
    return r, r.first_after(.90)

# ---- Z1 stale gap
r, first = ramp_then_stale(OFF)
check('Z1 reproduced (switches off): after a 31 h stale gap the first decision jumps from V7 20% to 90%', abs(first - .90) < 1e-9, first)
r, first = ramp_then_stale(None)
check('Z1 fixed: after the stale gap the first decision moves at most 25 points above V7 (20% -> 45%)', abs(first - .45) < 1e-9, first)
check('Z1 the V7 target in force during the gap is recorded', any(abs(v - .20) < 1e-9 for _, v in r.ai.st['rt_hist']), r.ai.st['rt_hist'][-5:])

# ---- Z1 non-Claude decision (claude_only) and authority off
for lab, safety, want in (('reproduced (switches off)', OFF, .90), ('fixed', None, .45)):
    r = Run(safety)
    for _ in range(3): r.dec(.90); r.bars(24)
    r.dec(.10, src='local'); r.bars(30)                # a local-brain answer: V7 decides for 30 hours
    f1 = r.first_after(.90)
    check(f'Z1 {lab}: after a local fallback decision (V7 in force) Claude 90% gives {want:.0%}', abs(f1 - want) < 1e-9, f1)
    r = Run(safety)
    for _ in range(3): r.dec(.90); r.bars(24)
    r.ai.st['authority'] = dict(on=False); r.bars(30); r.ai.st['authority'] = dict(on=True, at='y')
    f2 = r.first_after(.90)
    check(f'Z1 {lab}: authority off 30 h (V7 20%), on again with 90% gives {want:.0%}', abs(f2 - want) < 1e-9, f2)

# ---- a short gap (6 h) does not open a way around the limit either (the reference is the lowest target in force in the last 24 h)
r = Run()
for _ in range(3): r.dec(.90); r.bars(24)
r.dec(.90, src='relay'); r.bars(6); f3 = r.first_after(.90)
check('Z1 a 6 h gap at V7 20% then 90% again: limited to 45% within 24 h of the gap', abs(f3 - .45) < 1e-9, f3)
r.bars(25); f4 = r.in_force()
check('Z1 ... and a day later 25 points more (70%)', abs(f4 - .70) < 1e-9, f4)

# ---- Z2 de-risking is not throttled
def derisk(safety):
    r = Run(safety, v7=.90); r.dec(.90); r.bars(72)
    r.v7 = 0.; r.dec(0.); out = r.bars(24); return out
o = derisk(OFF)
check('Z2 reproduced (switches off): Claude and V7 both 0%, the real target stays at 65% the first day', o and abs(o[0] - .65) < 1e-9, o)
o = derisk(None)
check('Z2 fixed: Claude and V7 both 0% -> the real target is 0% at the first bar', o and o[0] == 0., o)
r = Run(v7=.90); r.dec(.90); r.bars(48); r.dec(.10); x = r.bars(1)
check('Z2 the brain below V7 (90% -> 10%) goes through at once', x and abs(x[0] - .10) < 1e-9, x)

# ---- a rise is still limited, and a rise up to V7's own target is not held back
r = Run(v7=0.); r.dec(0.); r.bars(48); r.dec(1.); x = r.bars(1)
check('rise: 0% in force for 2 days, V7 0%, the brain 100% -> 25%', x and abs(x[0] - .25) < 1e-9, x)
r = Run(v7=.20); r.dec(.20); r.bars(48); r.v7 = .90; r.dec(.90); x = r.bars(1)
check('rise toward V7: in force 20%, V7 now 90%, the brain 90% -> 90% at once (V7 would be in force without the brain)', x and abs(x[0] - .90) < 1e-9, x)
r = Run(v7=.50); r.dec(0.); r.bars(48); r.dec(1.); x = r.bars(1)
check('rise past V7: in force 0%, V7 50%, the brain 100% -> 50% (V7, more than 0+25)', x and abs(x[0] - .50) < 1e-9, x)

# ---- a restart that lost rt_hist starts from V7, and authority off keeps the record short
r = Run(); r.dec(.90); r.bars(20); r.ai.st['rt_hist'] = []; x = r.ai.real_target(base=.20)
check('restart without rt_hist: the reference is V7 (90% -> 45%)', x and abs(x['target'] - .45) < 1e-9, x)
r = Run(); r.ai.st['authority'] = dict(on=False); r.bars(24 * 5)
check('authority off for 5 days: the record holds V7 hourly for at most 3 days', 0 < len(r.ai.st['rt_hist']) <= 73 and all(abs(v - .2) < 1e-9 for _, v in r.ai.st['rt_hist']), len(r.ai.st['rt_hist']))
r = Run(); r.ai.st['authority'] = dict(on=False); r.ai.real_target(base=None)
check('no V7 target (None): nothing is recorded', not r.ai.st.get('rt_hist'), r.ai.st.get('rt_hist'))

for h in HOMES: shutil.rmtree(h, ignore_errors=True)
print(f'FAILED {len(fails)}: {fails}' if fails else 'FAILED: 0')
sys.exit(1 if fails else 0)
