"""9.9.13 (track 4): one board of what every part of the bot thinks NOW, and who was right when they disagreed.

Until now each forecaster kept its own page and its own record: V7's target, the combined direction forecast (1, 7, 30 days), the
4-hour forecast engine, the local brain, the continuous brain. Nothing put them side by side, so two parts could say opposite things
about the same horizon and no part of the bot noticed.

A view is one part's lean for one horizon: +1 (up / in the market), -1 (down / out), 0 (no lean), from numbers the part already
publishes (rules in lean()). Views are grouped by horizon: short (up to a day), week (up to 7 days), long (more). A CONTRADICTION is
a +1 and a -1 inside the same group. Different groups may differ: a fall this week inside a rise this year is not a contradiction.

Once a day the board is written to state/consensus.jsonl (append only). When a group's horizon has passed (1, 7, 30 days) the row is
graded with the real price: a lean was right when the price moved its way by more than the cost of acting on it (0.5%). The record
gives, for every part: how many leans, how many right, and how it did in the contradictions it was part of.

Nothing here trades or changes a decision. The board goes to the decision record, to the brains' context and to the learning page."""
import json, os, time

GROUPS = (('short', 24, 'עד יום'), ('week', 168, 'עד שבוע'), ('long', 10 ** 9, 'חודש ומעלה'))
GRADE_H = dict(short=24, week=168, long=720)
MARGIN = .03          # a chance must be this far from its base rate to count as a lean
MOVE = .005           # the move a lean must get to be called right (two sides of the fee)
MOVE_VOL = .25        # 9.9.17: ... and at least a quarter of the move the day's volatility makes normal over the group's horizon


ALIVE_MIN_INDEP = 30  # V0.04: independent graded cases a part needs before the board can call it alive


def _t_required(n):
    import math
    return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)


def alive(records, min_indep=ALIVE_MIN_INDEP):
    """V0.04: which parts the board's own forward record shows to predict better than the base rate.
    records: the rows of state/consensus.jsonl (Board.read()). For every graded group of a day the outcome is: up (the price rose more
    than the move it needs), down, or neither. The base rate of a lean is how often that outcome happened over ALL graded days of the
    group (a part that always says "up" in a rising market is not skill). For each lean of a part: hit (1/0) minus that base rate.
    Leans on overlapping horizons are not independent: the count of independent cases is n x 24 / the group's horizon in hours (a weekly
    lean made every day counts one in seven). Alive: at least min_indep independent cases, a mean above 0, and t (on the independent
    count) at least t_required(number of parts judged), the bar that rises with every part tried. Returns {src: row} and the alive list."""
    graded = []
    for r in records or []:
        g = r.get('graded') or {}
        for x in r.get('rows') or []:
            ret = g.get(x.get('group'))
            if ret is None or not x.get('lean'): continue
            mv = need_move(x['group'], r.get('vol_pct'))
            graded.append((x['src'], x.get('label') or x['src'], x['group'], 1 if x['lean'] > 0 else -1, 1 if ret > mv else (-1 if ret < -mv else 0)))
    base = {}
    for grp in {x[2] for x in graded}:
        oc = [x[4] for x in graded if x[2] == grp]; base[grp] = {1: sum(1 for o in oc if o == 1) / len(oc), -1: sum(1 for o in oc if o == -1) / len(oc)}
    by = {}
    for src, label, grp, side, out in graded:
        b = by.setdefault(src, dict(src=src, label=label, d=[], w=[]))
        b['d'].append((1. if out == side else 0.) - base[grp][side]); b['w'].append(min(1., 24. / GRADE_H[grp]))
    bar = _t_required(len(by)); rows = {}
    for src, b in by.items():
        n = len(b['d']); ind = sum(b['w']); m = sum(b['d']) / n if n else 0.
        sd = (sum((v - m) ** 2 for v in b['d']) / (n - 1)) ** .5 if n > 1 else 0.
        t = m / (sd / ind ** .5) if n > 1 and sd > 0 and ind > 0 else None
        ok = bool(ind >= min_indep and m > 0 and t is not None and t >= bar)
        rows[src] = dict(src=src, label=b['label'], n=n, independent=round(ind, 1), edge_pts=round(m * 100, 2), t=None if t is None else round(t, 2), bar=bar, alive=ok,
                         need=max(0, int(round(min_indep - ind))), verdict='חי' if ok else ('לא הוכרע' if ind < min_indep else 'לא חי'))
    return dict(rows=rows, alive=sorted(k for k, v in rows.items() if v['alive']), bar=bar, judged=len(rows), base=base,
                rule=f'מקור חי: לפחות {min_indep} מקרים בלתי תלויים, ממוצע מעל שיעור הבסיס, ו-t מעל הרף שעולה עם מספר המקורות')


def need_move(group, vol_pct=None):
    """The move a lean needs to count as right: 0.5%, or a quarter of the usual move over the horizon when that is more. In a wild
    market 0.5% over a month is noise; the same bar for every market would call noise a hit."""
    if not vol_pct: return MOVE
    return max(MOVE, MOVE_VOL * float(vol_pct) / 100. * (GRADE_H[group] / 24.) ** .5)


def group_of(h):
    for k, mx, _ in GROUPS:
        if h <= mx: return k
    return 'long'


def lean(kind, value, base=None):
    """prob: a chance of a rise against its base rate. exposure: a share in the market (0..1): from 0.5 it leans up, at 0 it leans
    down (out), between them no lean. plan: a plan to buy now (True) leans up; no plan is no lean."""
    try:
        if kind == 'prob':
            b = .5 if base is None else float(base); p = float(value)
            return 1 if p >= b + MARGIN else (-1 if p <= b - MARGIN else 0)
        if kind == 'exposure':
            x = float(value); return 1 if x >= .5 - 1e-9 else (-1 if x <= 1e-9 else 0)
        if kind == 'plan': return 1 if value else 0
    except Exception: return None
    return None


def build(sources, px=None, now=None, vol_pct=None):
    """sources: [dict(src, label, kind, h (hours), value, base=None, age_s=None, note=None)]. Returns the board."""
    rows = []
    for s in sources or []:
        l = lean(s.get('kind'), s.get('value'), s.get('base'))
        if l is None: continue
        rows.append(dict(src=s['src'], label=s.get('label') or s['src'], kind=s['kind'], h=float(s.get('h') or 0), group=group_of(float(s.get('h') or 0)), lean=l,
                         value=None if s.get('value') is None else (round(float(s['value']), 4) if not isinstance(s['value'], bool) else s['value']),
                         base=None if s.get('base') is None else round(float(s['base']), 4), age_s=s.get('age_s'), note=s.get('note')))
        if s.get('novote'): rows[-1]['novote'] = True                        # 9.9.24: graded like every part, but no vote in the one decision and no contradiction
    groups = {}; contra = []
    for k, _, he in GROUPS:
        g = [r for r in rows if r['group'] == k and not r.get('novote')]; up = [r for r in g if r['lean'] > 0]; dn = [r for r in g if r['lean'] < 0]
        groups[k] = dict(label=he, n=len(g), up=len(up), down=len(dn), flat=len(g) - len(up) - len(dn), lean=(1 if up and not dn else (-1 if dn and not up else 0)))
        if up and dn:
            contra.append(dict(group=k, label=he, up=[r['src'] for r in up], down=[r['src'] for r in dn],
                               text=f"{he}: " + ', '.join(r['label'] for r in up) + ' למעלה, מול ' + ', '.join(r['label'] for r in dn) + ' למטה'))
    return dict(t=round(now if now is not None else time.time()), px=px, rows=rows, groups=groups, contradictions=contra, n=len(rows), vol_pct=vol_pct)


def digest(board):
    """A few numbers for the decision record and the brains' context."""
    if not board: return None
    return dict(n=board.get('n'), groups={k: v.get('lean') for k, v in (board.get('groups') or {}).items()}, contradictions=[c.get('text') for c in board.get('contradictions') or []])


# ---------------------------------------------------------------- 9.9.14: one decision, on paper
ONE = dict(written='2026-12-02', step=.25, need=.5, prior=30, floor=.1, cost=.003, groups=('short', 'week'))


FAILED_ZERO = True          # V0.06; the engine sets it from engine_safety.board_failed_zero


def weights(record, mult=None):
    """How much each part counts in the one decision: a floor for everyone, plus what its graded record earned: (right - wrong) over
    (n + 30), never below zero. A part with no record yet counts the floor; 30 graded leans all right would count about 0.6.
    9.9.24: mult = {src: factor} from a lesson the user promoted (lessons.py); None (the default) is exactly the rule above."""
    w = {}
    for r in record or []:
        fl = ONE['floor']
        # V0.06 (FAILED_ZERO): a part whose graded record is already worse than a coin by enough to count (30 cases, more wrong than
        # right by at least 2 standard errors) loses the floor: it no longer pulls the decision at all
        n_ = float(r.get('n') or 0); d_ = float(r.get('right') or 0) - float(r.get('wrong') or 0)
        if FAILED_ZERO and n_ >= 30 and d_ < -2. * (n_ ** .5): fl = 0.
        w[r['src']] = round(fl + max(0., d_ / (n_ + ONE['prior'])), 4)
    for k, m in (mult or {}).items():
        try: w[k] = round(max(0., w.get(k, ONE['floor']) * float(m)), 4)
        except Exception: pass
    return w


def one(board, v7_target, record=None, mult=None):
    """The one decision (written 2026-12-02, before any result of it): V7's target is the base. The other parts, for horizons up to a
    week, vote with their weights; when the weighted lean is at least +0.5 the exposure is one step (25 points) above V7's, at most
    -0.5 one step below, otherwise V7's own. V7 itself does not vote (it is the base). Returns dict(exposure, score, step, voters)."""
    if v7_target is None: return None
    W = weights(record, mult); num = den = 0.; voters = []
    for r in (board or {}).get('rows') or []:
        if r['src'] == 'v7' or r['group'] not in ONE['groups']: continue
        if r.get('novote') and r['src'] not in (mult or {}): continue       # 9.9.24: a part that is on the board to be graded only (the 28 frames) votes after a promoted lesson gives it a weight
        w = W.get(r['src'], ONE['floor']); num += w * r['lean']; den += w; voters.append(dict(src=r['src'], label=r['label'], lean=r['lean'], w=w))
    score = num / den if den > 0 else 0.; step = ONE['step'] if score >= ONE['need'] else (-ONE['step'] if score <= -ONE['need'] else 0.)
    x = min(1., max(0., float(v7_target) + step))
    return dict(exposure=round(x, 4), v7=round(float(v7_target), 4), score=round(score, 3), step=round(x - float(v7_target), 4), voters=voters,
                why=('כמו V7: שאר החלקים לא נוטים יחד לכיוון אחד' if not step else ('צעד אחד מעל V7' if step > 0 else 'צעד אחד מתחת ל-V7') + f': הנטייה המשוקללת של שאר החלקים {score:+.2f}'))


# ---------------------------------------------------------------- 9.9.16: the one decision on real money, with a stake that is earned
ROUTE = dict(written='2026-12-03', mode='real', max_stake=1., cap_pts=3., resume_pts=1.5, vol_ref_pct=2., e0=.5, e_per_t=.25, e_min=.25, c_min=.5)


def stake(decision, t_live=None, rel_dd_pts=None, stopped=False, cfg=None, vol_pct=None):
    """How much of the one decision's step the real core takes (0..1). Written 2026-12-03, before any real result of it.
      evidence    0.5 with no live record yet, plus 0.25 for every unit of t of the one decision against V7 on its live days, between
                  0.25 and 1: a rule with nothing proven starts at half, and loses or earns its share by what it does;
      conviction  the size of the weighted lean (0.5 .. 1): a bare majority counts half of a full agreement;
      risk        when the one decision has fallen cap_pts (3) points behind V7 from its best, the stake is 0 until it is back within
                  resume_pts (1.5). This is the benefit-against-risk part: the most it may cost against V7 before it stands down.
    stake = max_stake x evidence x conviction. Returns dict(stake, evidence, conviction, stopped, why)."""
    C = dict(ROUTE); C.update({k: v for k, v in (cfg or {}).items() if k in ROUTE and v is not None})
    # the limit is not one number for every market: 3 points are for a day's volatility of 2% (about the long-run level), and move with
    # today's 30-day volatility, between half and double. A quiet market gets a tighter limit, a wild one a wider one.
    if vol_pct:
        k = min(2., max(.5, float(vol_pct) / float(C.get('vol_ref_pct') or 2.))); C['cap_pts'] = round(float(C['cap_pts']) * k, 2); C['resume_pts'] = round(float(C['resume_pts']) * k, 2)
    if not decision or not decision.get('step'): return dict(stake=0., evidence=None, conviction=None, stopped=bool(stopped), why='אין צעד: ההחלטה האחת שווה ל-V7')
    dd = None if rel_dd_pts is None else float(rel_dd_pts)
    if dd is not None and dd <= -float(C['cap_pts']): stopped = True
    elif stopped and dd is not None and dd >= -float(C['resume_pts']): stopped = False
    e = min(1., max(float(C['e_min']), float(C['e0']) + float(C['e_per_t']) * float(t_live or 0.))); c = min(1., max(float(C['c_min']), abs(float(decision.get('score') or 0.))))
    if stopped:
        return dict(stake=0., evidence=round(e, 3), conviction=round(c, 3), stopped=True, cap_pts=C['cap_pts'], why=f"ההחלטה האחת מפגרת אחרי V7 ב-{-dd:.1f} נקודות מהשיא שלה (הגבול {C['cap_pts']:g}): החלק שלה 0 עד שתחזור ל-{C['resume_pts']:g}")
    s = max(0., min(1., float(C['max_stake']) * e * c))
    return dict(stake=round(s, 4), evidence=round(e, 3), conviction=round(c, 3), stopped=False, cap_pts=C['cap_pts'],
                why=f"חלק {s * 100:.0f}% מהצעד: ראיות {e:.2f} (t חי {('—' if t_live is None else format(float(t_live), '.2f'))}), עוצמת הנטייה {c:.2f}")


def route_target(v7_target, decision, st):
    """The core target the real account gets: V7's target moved by stake x step, inside 0..1."""
    if v7_target is None or not decision: return None
    x = min(1., max(0., float(v7_target) + float(st.get('stake') or 0.) * float(decision.get('step') or 0.)))
    return round(x, 4)


# V0.11 (stage 0, RISK-1; engine_safety.one_down_only, default on): the route's mode defaults to 'real' and its stake has a floor
# (e_min x c_min = 12.5% of a step) that evidence cannot remove, so a step ABOVE V7 could move real money with no approval of the user on
# record. Without an approval record the real route only LOWERS the core's exposure against V7's own spot target (V7ns: V7 without the
# short, the target the spot account follows); a step above V7 needs the user's click and the governance delay (engine.one_set), and
# then never more than the stake and the limit the approval covers. Off: V0.10.
def approved(route):
    """The user's approval record of the real route's steps above V7, or None. It is written only by approve() when a request made with
    the click approval came due (engine.one_apply); config.json and the page's mode, stake and limit never write it."""
    a = (route or {}).get('approved')
    return a if isinstance(a, dict) and a.get('t') and a.get('how') else None


def down_only(target, v7_target):
    """V0.11 (RISK-1): the route's target with no approval record: never above V7's own (a step below V7 stays as it is)."""
    if target is None or v7_target is None: return target
    return round(min(float(target), float(v7_target)), 4)


class OnePaper:
    """The paper account of the one decision: one row a day, the exposure decided yesterday earns today's move, 0.3% on every change."""
    def __init__(self, home):
        self.path = os.path.join(home, 'state', 'one.json')
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = dict(value=1000., exposure=None, px=None, day=None, start=None, hist=[])

    def step(self, day, px, decision, v7_value=None):
        s = self.st
        if not px or decision is None or s.get('day') == day: return s.get('value')
        if s.get('px') and s.get('exposure') is not None: s['value'] = float(s['value']) * (1 + float(s['exposure']) * (float(px) / float(s['px']) - 1))
        new = float(decision['exposure']); s['value'] = float(s['value']) * (1 - abs(new - float(s.get('exposure') or 0.)) * ONE['cost'])
        if v7_value:                                               # 9.9.16: how the paper stands against V7 since its start, and its fall from its best (the stake's risk input)
            if not s.get('v7_0'): s['v7_0'] = float(v7_value); s['one_0'] = float(s['value'])
            rel = (float(s['value']) / float(s['one_0'])) / (float(v7_value) / float(s['v7_0'])); s['rel'] = round(rel, 6); s['rel_peak'] = max(float(s.get('rel_peak') or 1.), rel)
            s['rel_dd_pts'] = round((rel / s['rel_peak'] - 1) * 100, 3)
        s.update(exposure=new, px=float(px), day=day, start=s.get('start') or day, last=dict(decision, voters=None))
        s['hist'] = (s.get('hist') or [])[-400:] + [[day, round(s['value'], 4), new, decision.get('v7'), decision.get('score')]]
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(s, f, ensure_ascii=False)
        os.replace(self.path + '.tmp', self.path); return s['value']

    def view(self):
        s = self.st; h = s.get('hist') or []
        return dict(value=s.get('value'), exposure=s.get('exposure'), start=s.get('start'), days=len(h), last=s.get('last'), differ_days=sum(1 for x in h if x[3] is not None and abs(x[2] - x[3]) > 1e-9), rule=ONE,
                    rel=s.get('rel'), rel_dd_pts=s.get('rel_dd_pts'), route=dict(ROUTE, **(s.get('route') or {})), route_now=s.get('route_now'))

    def set_route(self, mode=None, max_stake=None, cap_pts=None, down_only=False):
        """The user manages the real route: off / paper / real, the largest stake (0..1) and the points it may fall behind V7.
        V0.11 (RISK-1, down_only: engine_safety.one_down_only): leaving 'real' also ends the approval record of steps above V7 (lowering
        risk applies at once); a larger stake or limit does not widen an approval (engine.one_route holds a step above V7 to what the
        approval covers)."""
        r = dict(self.st.get('route') or {})
        if mode is not None:
            if mode not in ('off', 'paper', 'real'): return dict(ok=False, error='off, paper או real')
            r['mode'] = mode
            if mode == 'real': r.setdefault('real_since_v006', round(time.time()))      # V0.06: real money only on a choice made on V0.06 or later, in force 24 hours after it (engine.one_route)
            else:
                r.pop('real_since_v006', None)
                if down_only: r.pop('approved', None); r['revoked_t'] = time.time()      # V0.11 (RISK-1 fix round): a request asked before this is not applied (engine._gov_one_apply)
        try:
            if max_stake is not None: r['max_stake'] = min(1., max(0., float(max_stake)))
            if cap_pts is not None: r['cap_pts'] = min(20., max(.5, float(cap_pts))); r['resume_pts'] = r['cap_pts'] / 2
        except Exception: return dict(ok=False, error='מספר לא תקין')
        self.st['route'] = r; self._save(); return dict(ok=True, route=dict(ROUTE, **r))

    def approve(self, rec):
        """V0.11 (RISK-1): the user's approval of steps above V7 came due (engine.one_apply): the record says when it was asked and applied,
        how, and the largest stake and limit it covers.
        V0.11 (RISK-1 fix round): it no longer turns the route to 'real' (nor starts its V0.06 clock): the engine applies it only while
        the route is in real money as the user chose it (engine.one_on_real, under the governance lock), so a 'leave real' the user made
        is never undone by an approval asked earlier. And memory changes only with the file: a save that fails leaves no approval in
        memory (one_route reads memory), and the error goes on to the caller."""
        r = dict(self.st.get('route') or {}); r['approved'] = dict(rec)
        old = self.st.get('route'); self.st['route'] = r
        try: self._save()
        except Exception:
            self.st['route'] = old; raise
        return dict(ok=True, route=dict(ROUTE, **r))

    def revoke(self):
        """V0.11 (RISK-1): the approval of steps above V7 ends now (lowers risk: at once); the route goes on lowering only.
        V0.11 (RISK-1 fix round): revoked_t: a request asked before now is not applied when it comes due, also when its cancel in
        governance.json failed (engine._gov_one_apply)."""
        r = dict(self.st.get('route') or {}); had = r.pop('approved', None) is not None; r['revoked_t'] = time.time()
        self.st['route'] = r; self._save(); return dict(ok=True, revoked=had, route=dict(ROUTE, **r))

    def _save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + '.tmp', 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False)
        os.replace(self.path + '.tmp', self.path)


class Log:
    def __init__(self, home, clock=time.time):
        self.path = os.path.join(home, 'state', 'consensus.jsonl'); self.clock = clock

    def read(self):
        out = []
        try:
            with open(self.path, encoding='utf-8') as f:
                for ln in f:
                    try: out.append(json.loads(ln))
                    except Exception: continue
        except OSError: pass
        return out

    def _write(self, rows):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path + '.tmp', 'w', encoding='utf-8') as f:
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
        os.replace(self.path + '.tmp', self.path)

    def add(self, board, day):
        """One row a day (the first board of the day); a later board the same day is kept only if a contradiction appeared."""
        if not board or not board.get('px') or not board.get('rows'): return False
        rows = self.read(); same = [r for r in rows if r.get('day') == day]
        if same and (same[-1].get('contradictions') or not board.get('contradictions') or len(same) >= 2): return False
        rows.append(dict(day=day, t=board['t'], px=float(board['px']), rows=[{k: r.get(k) for k in ('src', 'label', 'group', 'lean', 'value', 'base')} for r in board['rows']],
                         contradictions=[dict(group=c['group'], up=c['up'], down=c['down']) for c in board.get('contradictions') or []], graded={}, vol_pct=board.get('vol_pct')))
        self._write(rows[-1500:]); return True

    def grade(self, price_at):
        """price_at(t_seconds) -> the price at that time, or None when it is not known yet. Grades every group whose horizon passed."""
        rows = self.read(); now = self.clock(); ch = 0
        for r in rows:
            g = r.setdefault('graded', {})
            for k, hh in GRADE_H.items():
                if k in g or now < r['t'] + hh * 3600: continue
                try: p1 = price_at(r['t'] + hh * 3600)
                except Exception: p1 = None
                if not p1: continue
                g[k] = round(float(p1) / float(r['px']) - 1, 5); ch += 1
        if ch: self._write(rows)
        return ch

    def record(self):
        """Per part: graded leans, how many right; and in contradictions: how many it was part of, how many it won."""
        by = {}
        for r in self.read():
            g = r.get('graded') or {}; cs = {c['group']: c for c in r.get('contradictions') or []}
            for x in r.get('rows') or []:
                ret = g.get(x['group'])
                if ret is None or not x.get('lean'): continue
                b = by.setdefault(x['src'], dict(src=x['src'], label=x.get('label') or x['src'], n=0, right=0, wrong=0, contra_n=0, contra_won=0))
                mv = need_move(x['group'], r.get('vol_pct')); ok = (ret > mv) if x['lean'] > 0 else (ret < -mv); bad = (ret < -mv) if x['lean'] > 0 else (ret > mv)
                b['n'] += 1; b['right'] += int(ok); b['wrong'] += int(bad)
                c = cs.get(x['group'])
                if c and (x['src'] in c['up'] or x['src'] in c['down']): b['contra_n'] += 1; b['contra_won'] += int(ok)
        out = []
        for b in by.values():
            b['hit_pct'] = round(b['right'] / b['n'] * 100, 1) if b['n'] else None
            b['contra_pct'] = round(b['contra_won'] / b['contra_n'] * 100, 1) if b['contra_n'] else None
            b['note'] = 'מעט מדי מקרים למסקנה' if b['n'] < 30 else None; out.append(b)
        return sorted(out, key=lambda b: -(b['n']))
