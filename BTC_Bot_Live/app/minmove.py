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
  measured  an alternative, not the default: the rolling measured cost decides, i.e. a round trip at the maker fee the account's own fills
            measured (balance-checked, the median of the last fills); measured_fallback_pct (0.25%) while nothing is measured
Turning it on (or another value) is one click on the rules page; a change that lowers any real-money threshold (for example 'on' while
the account pays 0.25%, or a lower min_move_pct) waits the 24-hour governance; one that raises them applies at once (loosens()).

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
    """the section with every value checked: an unknown mode or a number outside its bounds is the default (never a looser value)"""
    s = sec if isinstance(sec, dict) else {}
    m = s.get('mode', DEF['mode']); m = m if m in MODES else DEF['mode']
    out = dict(mode=m)
    for k, (lo, hi) in BOUNDS.items():
        x = _num(s.get(k, DEF[k])); out[k] = x if (x is not None and lo <= x <= hi) else DEF[k]
    return out


def mode(sec): return cfg_of(sec)['mode']


def measured_rt(fee_model):
    """the rolling measured round trip: twice the maker fee the account's fills measured (fee_model()['observed']), None when nothing is measured"""
    try:
        o = (fee_model or {}).get('observed')
        x = _num(o)
        return None if x is None or x < 0 else 2. * x
    except Exception: return None


def policy_value(sec, mrt=None, as_mode=None):
    """the threshold the policy gives (a fraction): the fixed minimum move, or in 'measured' the measured round trip (the fallback without one)"""
    c = cfg_of(sec); m = as_mode or c['mode']
    if m == 'measured':
        x = _num(mrt)
        return x if (x is not None and x >= 0) else c['measured_fallback_pct'] / 100.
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
                note='ההחלטות שעמלה קבעה (יעדי הקציר והתנודה, הסף של דוח הפספוסים ושער העלות) נקבעות לפי תנועה מינימלית אחת. העמלות נשארות בספרים בלבד. '
                     'יעד הליבה של V7 לא משתנה (קוד קפוא עם הפרמטרים הקפואים שלו).')
