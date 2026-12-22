#!/usr/bin/env python3
"""V0.11 stage 1, batch P58 (the owner's decision, task 58): one policy for every decision that a fee used to decide.

CEX.IO charges this account no fee today (the measured fee is 0%), so a decision threshold built from a fee (2 x 0.25% + a margin) is
not what a trade has to clear. The owner chose a fixed minimum move instead: a decision asks "did (or will) the price move at least
min_move_pct?" and no longer "does it cover twice the fee?". Every such decision calls use() here, so there is one switch and one place:

  hv_target     the harvest's sale target of each lot: tp = lv * (1 + max(m * vol, FLOOR, tmin)) and never under the fill by less than
                FLOOR. Stage 0: FLOOR = 2 x fee + 0.3% (harvest.Ladder.target, livebot._hv_final, the paper ladders on live prices)
  swing_target  the swing sleeve's sale target (the fixed 5% or the measured one): stage 0 has no floor (the measured target as it is)
  missed_need   the daily missed report: the move a window needs to count. Stage 0: 2 x 0.25% + 0.01% = 0.51% (missed.NEED)
  cost_gate     the decision board's hourly cost gate: the expected move must be larger. Stage 0: 0.5% round trip + 0.05% = 0.55%

The mode (config.json "move_policy": mode; the rules page changes it):
  off       the stage-0 threshold of each decision, exactly
  shadow    (the default) the stage-0 threshold decides; what the policy would use instead is recorded per decision where it differs
            (<account folder>/minmove/YYYY-MM.jsonl for the executor's decisions, state/minmove/YYYY-MM.jsonl for the engine's)
  on        the fixed minimum move decides: min_move_pct (default 0.5%) in place of the fee-based threshold
  measured  an alternative, not the default: the rolling measured cost decides: the larger of a round trip at the maker fee the account's
            own fills measured (balance-checked, the median of the last fills) and costs.py's round trip of a 100$ order bought at the market
            and sold by a resting limit (the taker fee, the slippage and the maker fee: the one cost of a trade); measured_fallback_pct (0.25%)
            while nothing is measured, and never under it (fix round: a measured 0% gave a 0% threshold everywhere, and the threshold followed
            later measurements down with no governance; measured_fallback_pct itself goes down only through the 24-hour wait)
Turning it on (or another value) is one click on the rules page; a change that lowers any real-money threshold (for example 'on' while
the account pays 0.25%, or a lower min_move_pct) waits the 24-hour governance; one that raises them applies at once (loosens()).
Fix round: the engine judges a change with judge(): at every fee a real-money floor is built from (each account's real harvest ladder keeps
the fee saved when real mode started, a ladder started later takes the account's fee then), in every account (the section is global), and
from every state the waiting requests can leave the policy in (they apply one by one); due_check() refuses a waiting request whose floors
came out lower, when it is due, than the ones shown when it was asked.

Not here: the frozen V7 core decision (frozen code with its own frozen fee parameters; its target stays bit-identical), the frozen
harvest_walk that re-chooses k, m and widen (frozen code, the fee is its input), the research and the pre-registered fee stress levels,
and the ledger: a fill's fee, the cash a buy needs with its fee, the books and the costs records stay exactly as they are.
Nothing here places an order, reads a key or opens the network."""
import json, math, os, time

MODES = ('off', 'shadow', 'on', 'measured')
DEF = dict(mode='shadow', min_move_pct=.5, measured_fallback_pct=.25)
BOUNDS = dict(min_move_pct=(.1, 5.), measured_fallback_pct=(.05, 2.))
EPS = 1e-12
MODE_HE = dict(off='כבוי (העמלה קובעת, כמו שלב 0)', shadow='צל: העמלה קובעת ונרשם מה התנועה המינימלית הייתה משנה', on='פעיל: התנועה המינימלית קובעת',
               measured='עלות נמדדת: העלות שנמדדה במילויים קובעת (0.25% כשאין מדידה)')
# key: Hebrew name, the stage-0 rule in words, whether it decides real-money orders, where it is
DECISIONS = {
    'hv_target': dict(he='קציר טווח: רצפת יעד המכירה של כל מנה', stage0='2 × עמלה + 0.3%', money=True, where='harvest.Ladder.target · livebot._hv_final · סולמות הנייר'),
    'swing_target': dict(he='תנודה קצרה: רצפת יעד המכירה', stage0='אין רצפה (היעד הקבוע 5% או היעד הנמדד כמו שהוא)', money=True, where='livebot._swing_levels'),
    'missed_need': dict(he='דוח הפספוסים: התנועה שנספרת', stage0='2 × 0.25% + 0.01% = 0.51%', money=False, where='missed.build'),
    'cost_gate': dict(he='לוח ההחלטות: שער העלות לשעה', stage0='סבב 0.5% + 0.05% = 0.55%', money=False, where='board.build'),
}
STAGE0_FIXED = dict(missed_need=2 * .0025 + .0001, cost_gate=.005 + .0005, swing_target=None)          # the swing target: no floor at stage 0


def _num(v):
    if isinstance(v, bool): return None
    try: x = float(v)
    except Exception: return None
    return x if math.isfinite(x) else None


def cfg_of(sec):
    """the section with every value checked: an unknown mode or a value that is not a number is the default; a number outside its bounds is
    the stricter of the default and the nearest bound (a higher number is stricter for both: 10 is 5, not the default 0.5; 0.01 is the default
    0.5, not 0.1): never a looser value than the one asked or the default"""
    s = sec if isinstance(sec, dict) else {}
    m = s.get('mode', DEF['mode']); m = m if m in MODES else DEF['mode']
    out = dict(mode=m)
    for k, (lo, hi) in BOUNDS.items():
        x = _num(s.get(k, DEF[k]))
        out[k] = DEF[k] if x is None else (x if lo <= x <= hi else max(DEF[k], min(max(x, lo), hi)))
    return out


def mode(sec): return cfg_of(sec)['mode']


def measured_rt(fee_model, costs=None, usd=100.):
    """the rolling measured round trip: twice the maker fee the account's fills measured (fee_model()['observed']), and not under costs.py's
    round trip of an order of usd dollars bought at the market and sold by a resting limit (costs.Costs.limit_exit: the taker fee and the
    slippage in, the maker fee out), when the caller gives the costs object. None when the fills measured nothing."""
    try:
        o = (fee_model or {}).get('observed')
        x = _num(o)
        if x is None or x < 0: return None
        rt = 2. * x
        if costs is not None:
            try:
                c = _num(costs.limit_exit(usd))
                if c is not None and c > rt: rt = c
            except Exception: pass
        return rt
    except Exception: return None


def policy_value(sec, mrt=None, as_mode=None):
    """the threshold the policy gives (a fraction): the fixed minimum move, or in 'measured' the measured round trip (the fallback without one)"""
    c = cfg_of(sec); m = as_mode or c['mode']
    if m == 'measured':
        x = _num(mrt); fb = c['measured_fallback_pct'] / 100.
        return max(x, fb) if (x is not None and x >= 0) else fb          # never under the fallback (fix round)
    return c['min_move_pct'] / 100.


def use(kind, stage0, sec, mrt=None):
    """one decision's threshold: dict(kind, mode, use, stage0, policy, differs). 'use' is stage0 itself (the same object) in off and shadow,
    the policy's value in on and measured. stage0 None = the decision has no stage-0 threshold (the swing target): None is used then."""
    c = cfg_of(sec); m = c['mode']
    pol = policy_value(c, mrt, 'measured' if m == 'measured' else 'on')
    u = stage0 if m in ('off', 'shadow') else pol
    s0 = 0. if stage0 is None else float(stage0)
    return dict(kind=kind, mode=m, use=u, stage0=stage0, policy=pol, differs=abs(pol - s0) > EPS if kind != 'swing_target' else pol > s0 + EPS, min_move_pct=c['min_move_pct'])


def floor_of(kind, stage0, sec, mrt=None):
    """the floor a decision uses (in off and shadow the stage-0 one, exactly)"""
    return use(kind, stage0, sec, mrt)['use']


def thresholds(sec, fee=None, mrt=None, as_sec=None):
    """every decision's threshold under sec (as_sec: another section to compare with): {kind: dict(stage0, use, policy)} for the page"""
    out = {}
    for k, d in DECISIONS.items():
        s0 = (2 * float(.0025 if fee is None else fee) + .003) if k == 'hv_target' else STAGE0_FIXED.get(k)
        u = use(k, s0, as_sec if as_sec is not None else sec, mrt)
        out[k] = dict(he=d['he'], money=d['money'], stage0_rule=d['stage0'], stage0=s0, use=u['use'], policy=u['policy'], mode=u['mode'], differs=u['differs'])
    return out


def loosens(cur, new, fee=None, mrt=None):
    """(True, rows) when moving the section from cur to new lowers the threshold of any real-money decision (a smaller floor = an earlier,
    smaller-profit sale or more orders): it waits the 24-hour governance. rows: the decisions that move, with both values."""
    a = thresholds(cur, fee, mrt); b = thresholds(new, fee, mrt); rows = []
    for k, d in DECISIONS.items():
        if not d['money']: continue
        x = float(a[k]['use'] or 0.); y = float(b[k]['use'] or 0.)
        if abs(x - y) > EPS: rows.append(dict(kind=k, he=d['he'], was_pct=round(x * 100, 4), now_pct=round(y * 100, 4), lower=y < x - EPS))
    return any(r['lower'] for r in rows), rows


def judge(cur, key, value, ctxs=None, pending=(), maxp=6):
    """(aggressive, rows, floors) of setting key to value (fix round). ctxs: [(account, fee, measured round trip)]: every account and every fee
    a real-money floor is built from (None: one context at the declared fee). pending: [(key, value)] of the waiting requests; they apply one
    by one when due, so the change is judged from the section now and from it with every subset of them applied (at most maxp of them).
    Aggressive when it lowers a real-money floor in any of them. rows: the floors it lowers (with the account and the fee), else the ones it
    moves now; floors: {decision: the lowest floor it can leave, in percent} (kept with a request, checked again when it is due)."""
    c0 = cfg_of(cur); P = [(str(k), v) for k, v in list(pending or ())[:maxp]]; bases = []
    for m in range(1 << len(P)):
        b = dict(c0)
        for i, (k, v) in enumerate(P):
            if m >> i & 1: b[k] = v
        b = cfg_of(b)
        if b not in bases: bases.append(b)
    agg = False; low = []; now = []; floors = {}
    for acct, fee, mrt in (ctxs or [(None, None, None)]):
        for j, b in enumerate(bases):
            a, rr = loosens(b, dict(b, **{key: value}), fee, mrt); agg = agg or a
            for r in rr:
                x = dict(r, acct=acct, fee_pct=None if fee is None else round(float(fee) * 100, 4), pending=j > 0)
                if r['lower']:
                    floors[r['kind']] = min(floors.get(r['kind'], math.inf), r['now_pct'])
                    if x not in low: low.append(x)
                elif j == 0 and x not in now: now.append(x)
    low.sort(key=lambda r: (r['now_pct'] - r['was_pct'], r['now_pct']))
    return agg, (low or now)[:12], floors


def due_check(cur, key, value, ctxs=None, floors=None):
    """a waiting request that came due (fix round): [] when it may apply, else the floors it would lower now below what was shown when it was
    asked (a decision it did not lower then, or a floor under the lowest one shown), each as a row. floors None: a request kept before the fix
    round (nothing to compare with): []"""
    if floors is None: return []
    bad = []
    for acct, fee, mrt in (ctxs or [(None, None, None)]):
        _, rr = loosens(cur, dict(cfg_of(cur), **{key: value}), fee, mrt)
        for r in rr:
            if r['lower'] and (r['kind'] not in floors or r['now_pct'] < float(floors[r['kind']]) - 1e-9): bad.append(dict(r, acct=acct, shown_pct=floors.get(r['kind'])))
    return bad


def floors_text(rows, n=3):
    """the real-money floors a change lowers, in words for the governance card: 'harvest 0.8% -> 0.5%'"""
    out = []
    for r in rows or []:
        if not r.get('lower'): continue
        t = f"{DECISIONS.get(r['kind'], {}).get('he', r['kind']).split(':')[0]} {r['was_pct']:g}% → {r['now_pct']:g}%"
        if t not in out: out.append(t)
    return ' · '.join(out[:n])


def validate(key, value):
    """one key of the section from the page: dict(ok, value) or dict(ok=False, code, error)"""
    if key == 'mode':
        v = str(value).strip() if value is not None else ''
        return dict(ok=True, value=v) if v in MODES else dict(ok=False, code='bad_value', error='מצב לא מוכר (off, shadow, on או measured)')
    if key in BOUNDS:
        x = _num(value); lo, hi = BOUNDS[key]
        if x is None: return dict(ok=False, code='bad_type', error=f'{key}: ערך לא חוקי (מספר באחוזים)')
        if not (lo <= x <= hi): return dict(ok=False, code='bad_value', error=f'{key}: {x:g} מחוץ לטווח ({lo:g} עד {hi:g} אחוז)')
        return dict(ok=True, value=round(x, 4))
    return dict(ok=False, code='unknown', error='מפתח לא מוכר')


# ---------------------------------------------------------------- the shadow records ("what would differ", per decision)
_LAST = {}


def record(folder, kind, stage0, policy, key=None, every=None, ctx=None, now=None):
    """one line in <folder>/minmove/YYYY-MM.jsonl: the decision, what decided (stage0) and what the policy would have used. key: one line per
    key (a lot, a day); every: at most one line per kind and key in that many seconds. A record only: it never raises, never changes a value."""
    try:
        now = float(time.time() if now is None else now); k_ = (os.path.abspath(folder), kind, str(key))
        if every is not None and now - _LAST.get(k_, -1e18) < float(every): return False
        if every is None and key is not None and k_ in _LAST: return False
        _LAST[k_] = now
        r = dict(t=round(now, 1), ts=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(now)), kind=kind, he=DECISIONS.get(kind, {}).get('he'),
                 stage0=None if stage0 is None else round(float(stage0), 8), policy=None if policy is None else round(float(policy), 8), key=None if key is None else str(key))
        if stage0 is not None and policy is not None: r['dir'] = 'stricter' if float(policy) > float(stage0) + EPS else ('looser' if float(policy) < float(stage0) - EPS else 'same')
        if ctx: r['ctx'] = ctx
        d = os.path.join(folder, 'minmove'); os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, time.strftime('%Y-%m', time.gmtime(now)) + '.jsonl'), 'a', encoding='utf-8') as f: f.write(json.dumps(r, ensure_ascii=False, default=str) + '\n')
        return True
    except Exception: return False


def records(folder, days=31, now=None):
    out = []; now = float(time.time() if now is None else now); d = os.path.join(folder, 'minmove')
    try: fs = sorted(f for f in os.listdir(d) if f.endswith('.jsonl'))[-3:]
    except Exception: return out
    for f in fs:
        try:
            for ln in open(os.path.join(d, f), encoding='utf-8'):
                try: r = json.loads(ln)
                except Exception: continue
                if now - float(r.get('t') or 0) <= days * 86400: out.append(r)
        except Exception: continue
    return out


def summary(folders, days=31, now=None):
    """per decision: how many records, how many where the policy is stricter or looser, and the last one"""
    by = {}
    for fo in folders:
        for r in records(fo, days, now):
            x = by.setdefault(r.get('kind'), dict(n=0, stricter=0, looser=0, last=None))
            x['n'] += 1; x['stricter'] += r.get('dir') == 'stricter'; x['looser'] += r.get('dir') == 'looser'
            if x['last'] is None or float(r.get('t') or 0) >= float(x['last'].get('t') or 0): x['last'] = r
    return by


def view(sec, fee=None, mrt=None, folders=(), fee_hidden=True, charge=None):
    """the policy for the pages: mode, the minimum move, each decision's threshold now and what the shadow records say"""
    c = cfg_of(sec)
    return dict(ok=True, mode=c['mode'], mode_he=MODE_HE[c['mode']], min_move_pct=c['min_move_pct'], measured_fallback_pct=c['measured_fallback_pct'],
                measured_rt_pct=None if mrt is None else round(float(mrt) * 100, 4), decisions=thresholds(c, fee, mrt),
                on_would=thresholds(c, fee, mrt, as_sec=dict(c, mode='on')), shadow=summary(folders) if folders else {}, fee_hidden=bool(fee_hidden), charge=charge,
                decides=c['mode'] in ('on', 'measured'), note=note(c['mode']))


def note(m):
    """what decides now, in words for the pages (fix round: the text said the minimum move decides in every mode, also in shadow and off,
    where the fee still decides)"""
    end = ' העמלות נשארות בספרים. יעד הליבה של V7 לא משתנה (קוד קפוא עם הפרמטרים הקפואים שלו).'
    if m == 'on': return 'ההחלטות שעמלה קבעה (יעדי הקציר והתנודה, הסף של דוח הפספוסים ושער העלות) נקבעות עכשיו לפי תנועה מינימלית אחת.' + end
    if m == 'measured': return 'ההחלטות שעמלה קבעה (יעדי הקציר והתנודה, הסף של דוח הפספוסים ושער העלות) נקבעות עכשיו לפי העלות שנמדדה, ולא פחות מהסף כשאין מדידה.' + end
    if m == 'shadow': return 'מצב צל: העמלה עדיין קובעת את ההחלטות (יעדי הקציר והתנודה, הסף של דוח הפספוסים ושער העלות), ונרשם מה התנועה המינימלית הייתה משנה. היא תקבע רק אחרי שתפעיל אותה.' + end
    return 'כבוי: העמלה קובעת את ההחלטות, בדיוק כמו בשלב 0, ושום דבר לא נרשם.' + end
