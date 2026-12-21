"""9.9: the research factory (מפעל היתרונות). Board items: rec 4 (a gate that tightens with the number of ideas tried), 8 (a scheduler
by value: each day the check most likely to change a decision runs first), 11 (a life path for every idea, with a waiting room and
triggers that send it back to testing), 18 (a significance budget: every retest of an idea that failed raises its bar), 23 (paper from the
moment an idea exists, so there is no dead time), 53 (an idea from the queue gets a test written in advance, run on the history and
recorded), and the map's "the brain runs experiments by itself".

An idea is a rule from one of the templates below with its parameters. Where ideas come from: the board's seeds (written here), the error
engine's queue (errors.ideas, mapped to a template when one fits), the AI brain's notes, and the user (the factory page). Every idea:

  1. starts a paper ledger the day it enters (the rule applied forward on the daily closes, 0.3% a side);
  2. waits in the queue with a value score = evidence x impact x staleness / (1 + trials);
  3. once a day the highest score is tested: the pre-registration line (rule, parameters, gate, the margin for its trials, the data's last
     day) is written to data/factory/prereg.jsonl BEFORE the history is touched, then harness.gate runs (sanity, Level 1 with the margin,
     luck guard; for a pass also red team, sensitivity, second source), and the result goes to data/factory/results.jsonl and into the
     registry as an automatic entry (A1, A2, ...);
  4. life path: idea -> tested -> paper (passed Level 1 = "worth paper", judged forward) -> candidate (Level 2 on the history = Level 1
     AND above V7's own days in both periods, the convention of PREREG_b parts h and i; AND 56 days of paper not worse than V7 by more
     than 1 point, drawdown not worse by 2) -> experiment (only if the user typed the experiment phrase for that idea, small budget, loss cap) ->
     proposal for money (the user decides). A failed idea goes to the waiting room and comes back after 180 days of new data, or when
     the market state it was tested in changes; each return counts as a trial.

Nothing here sends an order. The small-money experiment is executed by the live bot's experiment route (livebot.py), only for an idea in
state 'candidate' or later, only after its own phrase, and only inside its budget and loss cap.

9.9.3 (audit v2 N4, N8, stage 6.4; research_safety.factory, on by default; off = 9.9.2):
  gates             paper -> candidate also needs the last test's red team, sensitivity and second source (harness.gates_ok); results
                    written before 9.9.3 are judged from their stored numbers;
  decay             every day, for each idea on paper, candidate or in an experiment: a CUSUM of its paper's daily excess over the
                    basket line against what its own test promised (the 2022+ period's excess over the basket line, per day), not
                    against holding. An alarm calls trigger() (the idea is tested again, one more trial), marks it 'degraded' on the
                    page and moves it down one stage: paper -> waiting room, candidate -> paper, experiment -> paper;
  structured_ideas  the error engine's ideas carry a template and parameters (errors.ideas); 9.9.2 matched the words 'שבוע' and
                    'מומנטום' in their titles, which no idea title ever contained (a dead route).
The experiment's real money is stopped on a decay alarm only with research_safety.factory.decay_stops_experiment (default off: it
changes when the account sells); without it the alarm and the demotion are shown and sent, and the experiment runs until you stop it."""
import hashlib, json, math, os, time
import numpy as np, pandas as pd
import harness as HN, learning as LRN


def _consent(kind, given):
    """V0.03: approvals without typing (consent.py): a click, or a one-time ticket for a critical action; the old phrase still works"""
    try:
        import consent as CNSN; return CNSN.ok(kind, given)
    except Exception: return False


def _consent_err(kind):
    try:
        import consent as CNSN; return CNSN.err(kind)
    except Exception: return 'צריך אישור'

SAFE = dict(gates=True, decay=True, structured_ideas=True)
DECAY_MIN_DAYS = 21

EXPERIMENT_CONFIRM = 'אני מאשר ניסוי בכסף קטן'
STATES = ['idea', 'tested', 'paper', 'candidate', 'experiment', 'proposal', 'waiting']
STATE_HE = dict(idea='רעיון', tested='נבדק', paper='עבר, בנייר קדימה', candidate='מועמד לניסוי', experiment='ניסוי בכסף קטן', proposal='הצעה לכסף', waiting='חדר המתנה')
PAPER_DAYS, RETEST_DAYS = 56, 180
CURIOSITY_EVERY = 4            # 9.9.1: the curiosity budget: one test day in four goes to a NEW idea from the grid, not to the queue's top


# ---------------- templates: a rule = a function of the daily closes (up to the day before) that returns a position 0..1 for each day
def t_trend(px, n=100):
    return (px > px.rolling(int(n)).mean()).astype(float).shift(1).fillna(0.)


def t_weekly(px, band=.059):
    w = px.resample('W-SUN').last(); r = w.pct_change(); st = 0.; pos = []
    for v in r.values:
        if v == v: st = 1. if v > band else 0. if v < -band else st
        pos.append(st)
    return pd.Series(pos, index=w.index).shift(1).reindex(px.index, method='ffill').fillna(0.)


def t_breakout(px, n=55, m=20):
    hi = px.rolling(int(n)).max().shift(1); lo = px.rolling(int(m)).min().shift(1); st = 0.; pos = []
    for p, h, l in zip(px.values, hi.values, lo.values):
        if h == h and p > h: st = 1.
        elif l == l and p < l: st = 0.
        pos.append(st)
    return pd.Series(pos, index=px.index).shift(1).fillna(0.)


def t_dip(px, drop=.08, hold=5, n=100):
    """In an up trend (close above its n-day mean), buy after a fall of `drop` in 3 days; hold `hold` days."""
    up = px > px.rolling(int(n)).mean(); f3 = px.pct_change(3); pos = np.zeros(len(px)); left = 0
    for i in range(len(px)):
        if left > 0: pos[i] = 1.; left -= 1
        elif bool(up.iloc[i]) and f3.iloc[i] == f3.iloc[i] and f3.iloc[i] <= -drop: pos[i] = 1.; left = int(hold) - 1
    return pd.Series(pos, index=px.index).shift(1).fillna(0.)


def t_volcap(px, target=.6, n=100):
    """The trend rule with the position cut when volatility is above a yearly target (the idea of R1 / R43 on a simple core)."""
    base = (px > px.rolling(int(n)).mean()).astype(float); vol = np.log(px).diff().rolling(30).std() * math.sqrt(365)
    return (base * (target / vol).clip(upper=1.)).shift(1).fillna(0.)


def t_lowq(px, hold=10, look=730):
    """R52b's signature as a rule: in for `hold` days after a day whose 5-day return was in the lowest fifth of the last `look` days
    (the cut from those days only, so nothing from the future)."""
    r5 = px.pct_change(5); cut = r5.rolling(int(look), min_periods=365).quantile(.2); sig = (r5 <= cut).values
    pos = np.zeros(len(px)); left = 0
    for i in range(len(px)):
        if sig[i]: left = int(hold)
        if left > 0: pos[i] = 1.; left -= 1
    return pd.Series(pos, index=px.index).shift(1).fillna(0.)


def _trend_pos(px, n):
    return (px > px.rolling(int(n), min_periods=int(n)).mean()).astype(float).shift(1).fillna(0.)

def t_floors(px, floor=.8, n=100):
    """R32b as a rule (9.9.1, so it runs forward in the waiting room): the 100-day trend, but never fewer bitcoin than `floor` of the
    half-half start's bitcoin and never fewer dollars than `floor` of its dollars (the value path without fees, known up to the day before)."""
    base = _trend_pos(px, n).values; p = px.values.astype(float); pos = np.zeros(len(p)); v = 1000.; q0 = 500. / p[0]; u0 = 500.; pos[0] = .5
    for i in range(1, len(p)):                                          # day i's exposure from the value and price at the close before it
        lo = min(1., floor * q0 * p[i - 1] / v) if v > 0 else 0.; hi = max(0., 1 - floor * u0 / v) if v > 0 else 0.
        e = float(min(max(base[i], lo), hi)) if lo <= hi else .5; pos[i] = e; v *= 1 + e * (p[i] / p[i - 1] - 1)
    return pd.Series(pos, index=px.index)

def t_ddcap(px, limit=.3, n=100):
    """R7 as a rule (9.9.1, waiting room): the 100-day trend, scaled down as the rule's own drawdown nears `limit` (from half of it to all
    of it the exposure falls from full to zero; back to full at a new high). R7 found such control cost more than it saved."""
    base = _trend_pos(px, n).values; p = px.values.astype(float); pos = np.zeros(len(p)); v = 1000.; peak = 1000.
    for i in range(1, len(p)):                                          # day i's exposure from the drawdown at the close before it
        dd = 1 - v / peak; k = 1. if dd <= limit / 2 else max(0., (limit - dd) / (limit / 2)); e = float(base[i] * k); pos[i] = e
        v *= 1 + e * (p[i] / p[i - 1] - 1); peak = max(peak, v)
    return pd.Series(pos, index=px.index)


TEMPLATES = {
    'trend': dict(fn=t_trend, he='מגמה: מעל הממוצע של n ימים', params=dict(n=(50, 100, 150, 200)), slow='n'),
    'weekly': dict(fn=t_weekly, he='מומנטום על נר שבוע עם פס', params=dict(band=(.03, .059, .08)), slow='band'),
    'breakout': dict(fn=t_breakout, he='פריצה של שיא n ימים, יציאה בשפל m ימים', params=dict(n=(20, 55, 100), m=(10, 20, 40)), slow='n'),
    'dip': dict(fn=t_dip, he='קנייה בירידה בתוך מגמה עולה', params=dict(drop=(.05, .08, .12), hold=(3, 5, 10), n=(100,)), slow=None),
    'volcap': dict(fn=t_volcap, he='מגמה עם תקרת תנודתיות', params=dict(target=(.4, .6, .8), n=(100,)), slow=None),
    'lowq': dict(fn=t_lowq, he='אחרי ירידה חדה ב-5 ימים (החמישון התחתון), מחזיק n ימים', params=dict(hold=(5, 10, 20)), slow=None),
    'floors': dict(fn=t_floors, he='מגמה עם שתי רצפות: ביטקוין ודולרים לא יורדים מתחת לחלק מההתחלה', params=dict(floor=(.7, .8, .9), n=(100,)), slow=None),
    'ddcap': dict(fn=t_ddcap, he='מגמה עם ירידה מרבית מתוכננת: מקטין כשמתקרבים לגבול', params=dict(limit=(.2, .3, .4), n=(100,)), slow=None),
}
SEEDS = [  # from the boards (rec numbers), written before any factory run
    dict(template='trend', params=dict(n=100), source='לוח: R46 ו-R60 (כלל 100 הימים)', evidence=.5),
    dict(template='weekly', params=dict(band=.059), source='לוח: R39 ו-F1 (המומנטום השבועי)', evidence=.7),
    dict(template='breakout', params=dict(n=55, m=20), source='לוח: R38 (פריצה על חודש ושנה שרדה)', evidence=.5),
    dict(template='dip', params=dict(drop=.08, hold=5, n=100), source='לוח: R48 ו-R51 (קנייה בירידה בתוך מגמה)', evidence=.3),
    dict(template='volcap', params=dict(target=.6, n=100), source='לוח: R1, R43 ו-R56 (גודל לפי תנודתיות)', evidence=.3),
    dict(template='lowq', params=dict(hold=10), source='לוח: R52b (חתימה ליד שפל: ירידה חדה ב-5 ימים)', evidence=.3),
    dict(template='floors', params=dict(floor=.8, n=100), source='לוח: R32b (שתי רצפות; לא עבר, רץ בחדר ההמתנה)', evidence=.2),
    dict(template='ddcap', params=dict(limit=.3, n=100), source='לוח: R7 (ירידה מרבית מתוכננת; לא עבר, רץ בחדר ההמתנה)', evidence=.2),
]


def idea_id(template, params): return 'I' + hashlib.sha1(json.dumps([template, sorted(params.items())], default=str).encode()).hexdigest()[:8]


def neighbours(template, params):
    """Each parameter one step up and one step down its grid (the luck guard)."""
    grid = TEMPLATES[template]['params']; out = []
    for k, v in params.items():
        g = list(grid.get(k, ()))
        if v not in g: continue
        i = g.index(v)
        for j in (i - 1, i + 1):
            if 0 <= j < len(g): out.append(dict(params, **{k: g[j]}))
    return out


def describe(template, params):
    t = TEMPLATES[template]; return t['he'] + ' (' + ', '.join(f'{k}={v:g}' if isinstance(v, (int, float)) else f'{k}={v}' for k, v in params.items()) + ')'


# ---------------- state
class Factory:
    def __init__(self, home, clock=time.time):
        self.home = home; self.dir = os.path.join(home, 'data', 'factory'); os.makedirs(self.dir, exist_ok=True); self.clock = clock
        self.path = os.path.join(self.dir, 'state.json'); self.st = self._load()

    def _load(self):
        try: return json.load(open(self.path, encoding='utf-8'))
        except Exception: return dict(ideas={}, auto_n=0, experiments={}, created=time.strftime('%Y-%m-%d', time.gmtime(self.clock())))

    def save(self):
        tmp = self.path + '.tmp'; json.dump(self.st, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, self.path)

    def _append(self, name, row):
        with open(os.path.join(self.dir, name), 'a', encoding='utf-8') as f: f.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')

    def read(self, name):
        p = os.path.join(self.dir, name); out = []
        if os.path.exists(p):
            for ln in open(p, encoding='utf-8'):
                try: out.append(json.loads(ln))
                except Exception: pass
        return out

    def today(self): return time.strftime('%Y-%m-%d', time.gmtime(self.clock()))

    # ideas
    def add(self, template, params, source, evidence=.5, by='system'):
        if template not in TEMPLATES: return dict(ok=False, error='תבנית לא מוכרת')
        grid = TEMPLATES[template]['params']
        for k in grid:
            if k not in params: return dict(ok=False, error=f'חסר פרמטר: {k}')
        for k, v in params.items():
            if k not in grid: return dict(ok=False, error=f'פרמטר לא מוכר: {k}')
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v): return dict(ok=False, error=f'ערך לא תקין: {k}')
            if not any(abs(v - g) < 1e-9 for g in grid[k]): return dict(ok=False, error=f'{k} חייב להיות אחד מ: ' + ', '.join(f'{g:g}' for g in grid[k]) + ' (שומר המזל צריך שכנים ברשת)')
        params = {k: next(g for g in grid[k] if abs(v - g) < 1e-9) for k, v in params.items()}      # the grid's own value and type (100, not 100.0): one id per idea
        i = idea_id(template, params)
        if i in self.st['ideas']: return dict(ok=True, id=i, existed=True)
        self.st['ideas'][i] = dict(id=i, template=template, params=params, text=describe(template, params), source=source, by=by, evidence=float(min(1., max(0., evidence))),
                                   state='idea', added=self.today(), trials=0, last_test=None, paper=dict(start=self.today(), value=1000., pos=0., last=None), history=[])
        self.save(); return dict(ok=True, id=i)

    def seed(self, error_ideas=None, ai_notes=None):
        for s in SEEDS: self.add(s['template'], s['params'], s['source'], s['evidence'])
        for x in error_ideas or []:                                     # the error engine's questions that a template can answer
            t = (x.get('title') or '')
            if SAFE.get('structured_ideas'):                             # 9.9.3 (N8): the idea names its template and parameters
                if x.get('template') in TEMPLATES and isinstance(x.get('params'), dict):
                    r_ = self.add(x['template'], dict(x['params']), 'מנוע הטעויות: ' + t[:60], float(x.get('evidence') or .4), by='errors')
                    if r_.get('ok'): x['factory_id'] = r_['id']
            elif 'שבוע' in t and 'מומנטום' in t: self.add('weekly', dict(band=.059), 'מנוע הטעויות: ' + t[:60], .6)
        for n in ai_notes or []:                                        # the AI brain's notes may name a template and parameters as data
            try:
                d = n if isinstance(n, dict) else json.loads(n)
                if d.get('template') in TEMPLATES: self.add(d['template'], {k: float(v) for k, v in (d.get('params') or {}).items()}, 'מוח AI', .4, by='ai')
            except Exception: continue

    def score(self, idea):
        """evidence x impact x staleness / (1 + trials): impact 1 for a rule that would control the whole core, 0.3 for a sleeve."""
        if idea['state'] not in ('idea', 'waiting'): return 0.
        if idea['state'] == 'waiting':
            last = pd.Timestamp(idea.get('last_test') or idea['added'])
            if (pd.Timestamp(self.today()) - last).days < RETEST_DAYS and not idea.get('trigger'): return 0.
        stale = 1. if not idea.get('last_test') else min(1., (pd.Timestamp(self.today()) - pd.Timestamp(idea['last_test'])).days / RETEST_DAYS)
        impact = 1. if idea['template'] in ('volcap',) else .3
        return round(idea['evidence'] * impact * max(stale, .05) / (1 + idea['trials']), 4)

    def queue(self):
        q = [dict(id=i['id'], text=i['text'], state=i['state'], score=self.score(i), trials=i['trials'], source=i['source']) for i in self.st['ideas'].values()]
        return sorted(q, key=lambda x: -x['score'])

    # the daily step
    def paper_step(self, px):
        """Every idea's paper ledger, one day at a time from its start (no dead time). px: daily closes up to yesterday.
        9.9.3 (N8): and the decay watch of every idea on paper, candidate or in an experiment (see decay())."""
        self.st['demoted_now'] = []
        for i in self.st['ideas'].values():
            fn = TEMPLATES[i['template']]['fn']; pp = i['paper']; start = pd.Timestamp(pp['start'], tz=px.index.tz)
            x = px[px.index >= start - pd.Timedelta(days=400)]
            if len(x) < 30: continue
            pos = fn(x, **i['params']); v = HN.run(pos[pos.index >= start], x[x.index >= start]) if (x.index >= start).sum() > 1 else None
            if v is not None and len(v): pp.update(value=round(float(v.iloc[-1]), 2), pos=round(float(pos.iloc[-1]), 3), last=str(x.index[-1].date()), days=int(len(v)), dd=HN.dd(v.values))
            if SAFE.get('decay') and v is not None and i['state'] in ('paper', 'candidate', 'experiment'): self.decay(i, v, x[x.index >= start])

    def promise(self, idea_id_):
        """What the idea's last test promised: its mean daily log excess over the basket line in the 2022+ period (None without one)."""
        rs = [r for r in self.read('results.jsonl') if r.get('id') == idea_id_ and r.get('passed')]
        if not rs: return None
        r = rs[-1]; B = (r.get('result') or {}).get('2022+') or {}
        try: nd = (pd.Timestamp(str(r.get('tested'))[:10]) - pd.Timestamp('2022-01-01')).days
        except Exception: nd = None
        if not B.get('final') or not B.get('basket_line') or not nd or nd < 30: return None
        return math.log(float(B['final']) / float(B['basket_line'])) / nd

    def decay(self, idea, v, px):
        """9.9.3 (N8): CUSUM of the paper's daily log excess over the basket line (half dollars, half bitcoin from the paper's start)
        against the promise of its own test. An alarm triggers a retest, marks it degraded and moves it down one stage."""
        mu0 = self.promise(idea['id'])
        if mu0 is None or len(v) < DECAY_MIN_DAYS: return None
        p = px.reindex(v.index).astype(float); b = 500 + 500 * p / float(p.iloc[0]); ex = np.diff(np.log(v.values.astype(float))) - np.diff(np.log(b.values))
        c = LRN.cusum(ex, mu0=mu0); c['mu0_pct'] = round(mu0 * 100, 4); idea['paper']['decay'] = c
        if not c.get('alarm'): return c
        last = (idea.get('degraded') or {}).get('day')
        if last and (pd.Timestamp(self.today()) - pd.Timestamp(last)).days < 30: return c
        why = f"נחלש מול מה שהמבחן שלו הבטיח: ממוצע {c.get('mean_pct')}% ליום מול {c['mu0_pct']}% מעל קו הסל (CUSUM חצה {c['h']:g} לפני {c['crossed_days_ago']} ימים)"
        old = idea['state']; new = {'paper': 'waiting', 'candidate': 'paper', 'experiment': 'paper'}[old]
        idea['degraded'] = dict(day=self.today(), why=why, from_state=old, cusum=c); idea['state'] = new; idea['hold_reason'] = why
        idea['history'].append(dict(day=self.today(), state=new, why='ירד שלב: ' + why)); self.trigger(idea['id'], why)
        if old == 'experiment':
            e = self.st['experiments'].get(idea['id'])
            if e: e['degraded'] = self.today(); e['degraded_why'] = why
        self.st.setdefault('demoted_now', []).append(dict(id=idea['id'], text=idea['text'], from_state=old, to=new, why=why))
        self.st.setdefault('decay_log', []).append(dict(day=self.today(), id=idea['id'], from_state=old, to=new, why=why)); self.st['decay_log'] = self.st['decay_log'][-200:]
        return c

    def gates_of(self, idea_id_):
        """9.9.3 (N4): the last test's red team, sensitivity and second source as gates; (True, []) when there is no stored result."""
        rs = [r for r in self.read('results.jsonl') if r.get('id') == idea_id_]
        if not rs: return True, []
        r = rs[-1]
        if r.get('gates_ok') is not None: return bool(r['gates_ok']), list(r.get('blocked_by') or [])
        if r.get('red_team') is None and r.get('sensitivity') is None: return True, []        # a row with no stored checks (none exists for a real pass)
        return HN.gates_ok(r.get('red_team'), r.get('sensitivity'), r.get('second_source'))

    def _trial_run(self, idea, px):
        """V0.11 stage 1 (MB1B, X2, enforce.hygiene): the factory's test of one idea is a research run: registered in the trial register
        (state/trials.jsonl) under the hash of its rule, parameters, data window and code before the history is touched, and labelled
        exploratory (its pre-registration line is written by the factory itself, not a committed PREREG). Off: not counted (stage 0).
        A failure to count never stops the test."""
        try:
            import trials as TRM
            if TRM.hygiene() == 'off': return None
            here = os.path.dirname(os.path.abspath(__file__))
            return TRM.begin_run(TRM.Trials(self.home), 'factory', f"{idea['id']} {idea['template']}", 'factory', dict(template=idea['template'], params=idea['params'], idea=idea['id'], trials=idea['trials']),
                                 window=(str(px.index[0])[:10], str(px.index[-1])[:10]), code_files=[os.path.join(here, 'harness.py'), os.path.join(here, 'factory.py')], label='exploratory')
        except Exception: return None

    def test_one(self, px, v7=None, px2=None, force_id=None):
        """Pre-register, then test, the idea with the highest score (or force_id)."""
        q = [x for x in self.queue() if x['score'] > 0] if not force_id else [dict(id=force_id)]
        if not q: return None
        idea = self.st['ideas'][q[0]['id']]; fn = TEMPLATES[idea['template']]['fn']; nb = neighbours(idea['template'], idea['params'])
        pre = dict(id=idea['id'], written=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime(self.clock())), rule=idea['text'], template=idea['template'], params=idea['params'],
                   gate='רמה 1 (מעל החזקה וקו הסל בשתי התקופות, 3 מ-5 שנים מעל הקו, ירידה לא גרועה מההחזקה) עם מקדם ' + f"{HN.margin_for(idea['trials']):.2f}" + ', שומר מזל, בדיקות שפיות',
                   margin=HN.margin_for(idea['trials']), trials_before=idea['trials'], data_until=str(px.index[-1].date()), neighbours=nb)
        self._append('prereg.jsonl', pre)                                 # written before the history is touched
        run_ = self._trial_run(idea, px)                                  # V0.11 (MB1B, X2): and counted in the trial register before it runs
        _checkpoint()                                                     # V0.11 F3 (FB-13): the walk-forward test of one idea, never beside the money step
        g = HN.gate(fn, idea['params'], px, nb, trials=idea['trials'], px2=px2, trial=run_)
        self.st['auto_n'] += 1; aid = f"A{self.st['auto_n']}"
        res = dict(id=idea['id'], auto_id=aid, tested=pre['written'], passed=g['passed'], level1=g['level1'], luck_guard=g['luck_guard'], sanity=g['sanity'], margin=g['margin'],
                   result=g['result'], red_team=g.get('red_team'), sensitivity=g.get('sensitivity'), second_source=g.get('second_source'))
        if g.get('trial'): res['trial'] = dict(key=g['trial']['key'], label=g['trial']['label'])
        if 'gates_ok' in g: res['gates_ok'] = g['gates_ok']; res['blocked_by'] = g.get('blocked_by')
        if v7 is not None and len(v7):                                     # a report beside the gate: the rule against V7's own days
            res['vs_v7'] = {}
            for per, a_, b_ in HN.PERIODS:
                s7 = HN.seg(v7, a_, b_); rr = (g['result'] or {}).get(per); sp_ = HN.seg(px, a_, b_)
                # only on the same days: V7's series must cover the period (a series that starts at the install would compare 4 years with 2 days)
                if len(s7) and rr and len(s7) >= .9 * len(sp_) and abs((s7.index[0] - sp_.index[0]).days) <= 7 and abs((s7.index[-1] - sp_.index[-1]).days) <= 7:
                    res['vs_v7'][per] = dict(v7=round(float(s7.iloc[-1]), 1), rule=rr['final'], above=bool(rr['final'] > s7.iloc[-1]))
                elif rr: res.setdefault('vs_v7_missing', []).append(per)
            res['level2'] = None if len(res['vs_v7']) < len(HN.PERIODS) else bool(g['passed'] and all(x['above'] for x in res['vs_v7'].values()))
        self._append('results.jsonl', res)
        idea['trials'] += 1; idea['last_test'] = self.today(); idea['auto_id'] = aid; idea.pop('trigger', None)
        idea['state'] = 'paper' if g['passed'] else 'waiting'
        if g['passed']: idea['paper'] = dict(start=self.today(), value=1000., pos=0., last=None)      # judged forward from the pass
        idea['history'].append(dict(day=self.today(), auto_id=aid, passed=g['passed'])); self.save(); return res

    def level2(self, idea_id_):
        """Level 2 on the history (the convention of PREREG_b parts h and i): the idea's last test passed the gate AND its final was above
        V7's own days in both periods. None when the last test had no V7 report."""
        rs = [r for r in self.read('results.jsonl') if r.get('id') == idea_id_]
        if not rs: return None
        r = rs[-1]; v = r.get('vs_v7') or {}
        if not v or not all(p in v for p, _, _ in HN.PERIODS): return None
        return bool(r.get('passed') and all(v[p]['above'] for p, _, _ in HN.PERIODS))

    def promote(self, v7_paper=None):
        """paper -> candidate when ALL: Level 2 on the history (above V7 in both periods), PAPER_DAYS of paper, the paper return not worse
        than V7's over the same days by more than 1 point, and the paper drawdown not worse than V7's by more than 2 points.
        v7_paper: {paper start day: V7's return over the same days (fraction), or dict(ret=, dd=)}."""
        for i in self.st['ideas'].values():
            if i['state'] == 'candidate' and v7_paper is not None:      # 9.9.1 (the board's "decay watch: weakened? it goes down a stage, with the reason")
                pp = i['paper']; o = v7_paper.get(pp['start']); o_ret = o.get('ret') if isinstance(o, dict) else o; o_dd = o.get('dd') if isinstance(o, dict) else None
                down = None
                if o_ret is not None and pp['value'] / 1000 - 1 < o_ret - .01: down = 'ירד שלב: הנייר נחלש מתחת ל-V7 ביותר מנקודה'
                elif o_dd is not None and pp.get('dd') is not None and pp['dd'] < o_dd - 2: down = 'ירד שלב: הירידה בנייר גרועה מ-V7 ביותר מ-2 נקודות'
                if down and not self.st['experiments'].get(i['id']):
                    i['state'] = 'paper'; i['hold_reason'] = down; i['history'].append(dict(day=self.today(), state='paper', why=down))
                continue
            if i['state'] != 'paper': continue
            pp = i['paper']; why = None
            if (pp.get('days') or 0) < PAPER_DAYS or v7_paper is None: continue
            l2 = self.level2(i['id'])
            if l2 is None: why = 'אין עדיין השוואה ל-V7 על ההיסטוריה (רמה 2): נבדק שוב אחרי הריצה היומית'
            elif not l2: why = 'מתחת ל-V7 על ההיסטוריה (רמה 2)'
            if why is None and SAFE.get('gates'):                       # 9.9.3 (N4): red team, sensitivity and second source are gates
                gk, gw = self.gates_of(i['id'])
                if not gk: why = 'לא עבר את הבדיקות הנגדיות: ' + '; '.join(gw)
            o = v7_paper.get(pp['start']); o_ret = o.get('ret') if isinstance(o, dict) else o; o_dd = o.get('dd') if isinstance(o, dict) else None
            mine = pp['value'] / 1000 - 1
            if why is None and (o_ret is None or mine < o_ret - .01): why = 'הנייר גרוע מ-V7 ביותר מנקודה'
            if why is None and o_dd is not None and pp.get('dd') is not None and pp['dd'] < o_dd - 2: why = 'הירידה בנייר גרועה מ-V7 ביותר מ-2 נקודות'
            i['hold_reason'] = why
            if why is None: i['state'] = 'candidate'; i['history'].append(dict(day=self.today(), state='candidate'))
        self.save()

    def trigger(self, idea_id_, why):
        if idea_id_ in self.st['ideas']: self.st['ideas'][idea_id_]['trigger'] = why; self.save()

    def step(self, px, v7=None, px2=None, error_ideas=None, ai_notes=None, v7_paper=None, ctx=None):
        """Once a day: seed, paper, one test, promotions."""
        self.seed(error_ideas, ai_notes); self.paper_step(px); self.auto_triggers(ctx)
        if self.st.get('last_step') == self.today() and not getattr(self, 'force_step', False): self.save(); return None      # 9.9.8: one test a day, not one per restart
        cur = self.curiosity_pick(); r = self.test_one(px, v7, px2, force_id=cur) if cur else self.test_one(px, v7, px2)
        if r is not None and ctx: self._stamp(r.get('id'), ctx)
        self.promote(v7_paper); self.st['last_step'] = self.today(); self.save(); return r

    # 9.9.1: the curiosity budget (the board's "a fixed share of the computer for new ideas")
    def curiosity_pick(self):
        """On one test day in CURIOSITY_EVERY: a grid point no idea has used yet (the template and values chosen by the day, so a run
        can be repeated), added with source 'תקציב סקרנות' and tested that day. Its trials count like any other."""
        c = self.st.setdefault('curiosity', dict(every=CURIOSITY_EVERY, days=0, added=[]))
        c['days'] = c.get('days', 0) + 1
        if c['days'] % CURIOSITY_EVERY: return None
        used = {(i['template'], json.dumps(sorted(i['params'].items()))) for i in self.st['ideas'].values()}; cand = []
        for t, d in TEMPLATES.items():
            keys = list(d['params']); grids = [d['params'][k] for k in keys]
            for combo in np.array(np.meshgrid(*grids, indexing='ij')).reshape(len(keys), -1).T:
                pr = {k: next(g for g in d['params'][k] if abs(float(v) - g) < 1e-9) for k, v in zip(keys, combo)}
                if (t, json.dumps(sorted(pr.items()))) not in used: cand.append((t, pr))
        if not cand: return None
        h = int(hashlib.sha1(self.today().encode()).hexdigest(), 16) % len(cand); t, pr = cand[h]
        r = self.add(t, pr, 'תקציב סקרנות (יום אחד מכל ' + str(CURIOSITY_EVERY) + ')', .2, by='curiosity')
        if r.get('ok') and not r.get('existed'): c['added'].append(dict(day=self.today(), id=r['id'])); return r['id']
        return None

    # 9.9.1: the waiting room's triggers (rec 11: "comes back to testing when something changes: the market state, a new datum, a lower fee")
    def _stamp(self, idea_id_, ctx):
        i = self.st['ideas'].get(idea_id_)
        if i is not None: i['tested_ctx'] = {k: ctx.get(k) for k in ('state', 'fee', 'sources')}

    def auto_triggers(self, ctx):
        """ctx: dict(state=the market state now, fee=the fee a side now, sources=the number of data sources collected). A waiting idea
        whose test saw another state, a fee at least 0.05 points higher, or fewer sources gets a trigger (it is tested again; the retest
        counts as one more trial, so its bar rises)."""
        if not ctx: return []
        out = []
        for i in self.st['ideas'].values():
            t = i.get('tested_ctx') or {}
            if i['state'] != 'waiting' or i.get('trigger') or not t: continue
            why = None
            if ctx.get('state') and t.get('state') and ctx['state'] != t['state']: why = 'מצב השוק השתנה מאז הבדיקה'
            elif ctx.get('fee') is not None and t.get('fee') is not None and ctx['fee'] <= t['fee'] - .0005: why = 'העמלה ירדה מאז הבדיקה'
            elif ctx.get('sources') and t.get('sources') and ctx['sources'] > t['sources']: why = 'נוסף מקור נתונים מאז הבדיקה'
            if why: i['trigger'] = why; out.append((i['id'], why))
        return out

    # the small-money experiment (rec 12): the factory only says who may; livebot executes
    def eligible(self): return [i for i in self.st['ideas'].values() if i['state'] in ('candidate', 'experiment', 'proposal')]

    def set_experiment(self, idea_id_, budget_usd, loss_cap_pct, confirm):
        i = self.st['ideas'].get(idea_id_)
        if not i: return dict(ok=False, error='אין רעיון כזה')
        if i['state'] not in ('candidate', 'experiment'): return dict(ok=False, error='רק רעיון במצב "מועמד לניסוי" (עבר מבחן ו-56 ימים בנייר) יכול לקבל ניסוי בכסף')
        if not _consent('experiment', confirm): return dict(ok=False, error=_consent_err('experiment'))
        try: b = float(budget_usd); lc = float(loss_cap_pct)
        except Exception: return dict(ok=False, error='תקציב או תקרת הפסד לא תקינים')
        if not (10 <= b <= 500): return dict(ok=False, error='תקציב ניסוי: 10$ עד 500$')
        if not (5 <= lc <= 50): return dict(ok=False, error='תקרת הפסד: 5% עד 50%')
        self.st['experiments'][idea_id_] = dict(id=idea_id_, budget_usd=b, loss_cap_pct=lc, confirmed_at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), state='on', start_value=None)
        i['state'] = 'experiment'; self.save(); return dict(ok=True)

    def stop_experiment(self, idea_id_, why='עצרת'):
        e = self.st['experiments'].get(idea_id_)
        if not e: return dict(ok=False, error='אין ניסוי')
        e['state'] = 'off'; e['stopped'] = why; self.save(); return dict(ok=True)

    def experiment_target(self, idea_id_, px):
        """The position the experiment's rule wants today (0..1), from the daily closes up to yesterday."""
        i = self.st['ideas'].get(idea_id_)
        if not i: return None
        p = TEMPLATES[i['template']]['fn'](px, **i['params']); return float(p.iloc[-1]) if len(p) else None

    # registry entries and the page
    def registry_rows(self):
        rows = []
        for r in self.read('results.jsonl'):
            i = self.st['ideas'].get(r['id'], {}); B = (r.get('result') or {}).get('2022+') or {}; A = (r.get('result') or {}).get('2018-2021') or {}
            rows.append(dict(id=r['auto_id'], ver='9.9', parts=['method'], name='מבחן אוטומטי: ' + (i.get('text') or r['id']), q='האם הכלל עובר את רמה 1 עם המקדם שלו?',
                             gate=f"רמה 1 x{r.get('margin', 1):.2f}, שומר מזל, שפיות", passed=bool(r['passed']),
                             result=f"2018-2021: {A.get('final')} מול סל {A.get('basket_line')}; מ-2022: {B.get('final')} מול סל {B.get('basket_line')}",
                             use=('בנייר קדימה; מעל V7 (רמה 2)' if r.get('level2') else 'בנייר קדימה; מתחת ל-V7, ולכן לא יהיה מועמד') if r['passed'] else 'חדר המתנה', file=None, auto=True, cause=None if r['passed'] else ('r_luck' if r.get('level1') and not r.get('luck_guard') else 'r_worse'),
                             why=None if r['passed'] else ('עבר רמה 1 והשכן, אבל לא את הבדיקות הנגדיות: ' + '; '.join(r.get('blocked_by') or []) if r.get('level1') and r.get('luck_guard') and r.get('gates_ok') is False
                                                          else 'עבר רמה 1 אבל השכן לא' if r.get('level1') else 'לא עבר את רמה 1 עם המקדם שלו')))
        return rows

    def view(self):
        ideas = sorted(self.st['ideas'].values(), key=lambda x: x['added'])
        return dict(ok=True, ideas=[dict({k: i.get(k) for k in ('id', 'text', 'source', 'by', 'state', 'trials', 'last_test', 'auto_id', 'added', 'evidence', 'hold_reason', 'degraded')}, state_he=STATE_HE.get(i['state']), paper=i['paper'], score=self.score(i), level2=self.level2(i['id'])) for i in ideas],
                    decay_log=(self.st.get('decay_log') or [])[-20:][::-1], safety=dict(SAFE, harness=dict(HN.SAFE)),
                    queue=self.queue()[:10], prereg=self.read('prereg.jsonl')[-20:], results=[{k: r.get(k) for k in ('auto_id', 'id', 'tested', 'passed', 'level1', 'luck_guard', 'sanity', 'margin', 'result', 'red_team', 'sensitivity', 'second_source', 'vs_v7', 'level2', 'gates_ok', 'blocked_by')} for r in self.read('results.jsonl')[-20:]],
                    experiments=self.st['experiments'], templates={k: dict(he=v['he'], params={p: list(g) for p, g in v['params'].items()}) for k, v in TEMPLATES.items()},
                    states=STATE_HE, last_step=self.st.get('last_step'), curiosity=dict(every=CURIOSITY_EVERY, added=(self.st.get('curiosity') or {}).get('added', [])[-10:]), triggers=[dict(id=i['id'], text=i['text'], why=i['trigger']) for i in self.st['ideas'].values() if i.get('trigger')], phrase=EXPERIMENT_CONFIRM, rules=dict(paper_days=PAPER_DAYS, retest_days=RETEST_DAYS, margin_step=.05, candidate='רמה 2 על ההיסטוריה (מעל V7 בשתי התקופות) ו-56 ימי נייר לא גרועים מ-V7'))

    def digest(self):
        v = self.view(); return dict(queue=[(x['text'], x['score']) for x in v['queue'][:5]], passed=[r['auto_id'] for r in v['results'] if r['passed']], tested=len(self.read('results.jsonl')),
                                     candidates=[i['text'] for i in self.eligible()], last_step=v['last_step'])


def _checkpoint():
    """V0.11 stage 1, batch F3 (FB-13): between two units of this research work, wait while the engine's money step runs (health.checkpoint;
    jobs.research_gate). Outside the engine (tests, research scripts) it returns at once."""
    try:
        import health as _H
        _H.checkpoint()
    except Exception: pass
