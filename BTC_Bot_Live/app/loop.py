"""8.2: the closed loop. Every family (each paper account, the harvest ladder in shadow, the continuous brain in shadow, V7 with a margin
short at CEX.IO's costs, the real account and plain holding) gets a shadow ledger: one value a day, from the day the loop first saw it.
Every day the loop measures each family; every week it gives each one a verdict by rules written here before any live result
(RULES, version L1), and keeps the verdicts and the reasons.

What a verdict may do:
  * a family that failed its pre-registered test stays in shadow, whatever it shows live. If it beats the benchmark by more than 3 points
    over 28 days it is written down as "a miss to research" (profit on paper that is not connected to money), for the next research round;
  * a family that passed its test, has 28 days of shadow, and is not worse than the benchmark by more than 1 point with a drawdown not worse
    by more than 2 points becomes a candidate for promotion;
  * a family with a real route that is proven unprofitable live (at least 20 closed lots over the last 56 days with a mean below zero,
    or its own loss cap hit) is paused.
Nothing here moves money by itself unless the user approved a budget envelope (total, per family, daily loss, drawdown, which families),
typed "אני מאשר מעטפת תקציב", and had already approved that family's own route once (its own phrase). Outside the envelope every
decision is a proposal on the page.

9.9.3 (audit v3 K3/K4, v2 N5; research_safety.loop, every switch on by default; all off = the L1 behaviour above):
  respect_user    a route the user switched OFF, or PAUSED by hand, is never proposed or switched back by the loop (only a route
                  in shadow, or one the loop itself paused, can be proposed);
  total_cap       total_usd is the ceiling for every account together: the budgets already in real or paused harvest are taken
                  off before a new budget is offered (L1 gave every account the per-family budget);
  limits          max_day_loss_usd and max_dd_pct are read: the real harvest sleeves of all accounts, marked to market, flows taken
                  out; a breach pauses the route inside the envelope (a proposal outside it) and blocks any promotion;
  promote_phrase  the loop never sends a route to real money by itself: a candidate becomes a pending proposal, and only accept()
                  with the harvest phrase (or the envelope phrase) typed again moves money, after route_check() recomputed the
                  route's test on today's data (registry.recheck('R3')); no hard-coded passed=True decides it;
  mtm_pause       'proven unprofitable' counts the open lots marked to market (L1 counted closed lots only, and a lot is sold only at
                  its target, so 0 of 5,632 closed lots were ever below zero);
  rules_v7        the candidate rule (version L2): against V7 (not v6c), t of the daily excess >= 2 over at least 56 days, drawdown
                  not worse than V7's by more than 2 points; a miss to research is the same t against V7 for a family that failed
                  its test (L1: a 28-day gap of -1 point against v6c, which a family with no edge met 40% of the time on its first
                  Monday);
  registry_check  a family's 'passed its test' is re-read from registry.recheck() when the engine gives one (test_check).

9.9.11 (track 2; research_safety.loop.seed_history, on by default; off = the L2 rule of 9.9.3), rule version L3, written 2026-12-02
before any live result of it:
  starting point  a family whose rule can be replayed on history (V7 itself, holding, V7 with the margin short, the harvest ladder)
                  gets the last 365 days before its first live day from that replay, once (state: seed). The live ledger is not
                  touched; the seeded days stand before it, scaled to join the first live value. A new install therefore starts
                  with a measured position against V7 instead of "0 of 56 days".
  confirmation    a seeded family needs 14 live days (not 56) before a verdict; one without a replay still needs 56 live days.
  sequential test the verdict is looked at every week, so the bar is t >= 2.5, not 2: by simulation (research_9.9/loop_l3_seqcal.py, 20,000
                  runs, normal and fat-tailed) a family with no edge is called a candidate in about 4% of years (t >= 2: 12%).
  live floor      the live days alone must not contradict the history: t of the live excess >= -1.
  9.9.12          the plain hourly harvest and the continuous brain are replayed too (loopseed.py); a family with no replay shows
                  a provisional standing from its 7th live day (interim: t and gap so far), and its verdict, with whatever the
                  verdict may do, still comes at 56 live days by itself.

9.9.13 (track 1, the autonomy ladder; research_safety.loop.ladder, on by default; the level itself starts at 0 and only the user raises it):
  level 0  everything is a proposal (no envelope);
  level 1  the envelope is on: the loop lowers by itself (pauses a route proven unprofitable or past the envelope's limits); raising
           waits for the user's phrase (the behaviour since 9.9.3);
  level 2  the user typed "אני מאשר אוטונומיה במעטפת" with the envelope on: the loop also RAISES by itself, in steps, and only inside
           the envelope. A candidate route the user approved once goes to real money at step 1 = 25% of the per-family budget, then
           50%, then 100%, one step at a weekly decision, each after at least 14 days at the step before, and only while: the family
           is still a candidate (rule L3), the route's own test recomputed on today's data holds, the envelope's limits are not
           breached, and the real sleeve is not below the money put into it. Any of these failing holds the step; a family that is no
           longer a candidate for two weekly decisions in a row, or a sleeve proven unprofitable, is paused (lots keep their sells).
  Turning the envelope off, or the level down, stops every automatic raise at once; nothing is sold by that.
  9.9.13 also: a family can be registered at run time (register): the factory's ideas that passed their test are judged by the same
  rule, with a replay of their own rule as the starting point; their route is the small-money experiment, which stays a proposal.
  what it is not  the replay of a family that passed its test is partly the same history the test was chosen on, so the starting
                  point is evidence of the rule, not of the future. Money still moves only by the user's phrase or envelope, after
                  route_check recomputed the route's test on today's data."""
import json, os, threading, time, math
import numpy as np, pandas as pd


def _consent(kind, given):
    """V0.03: approvals without typing (consent.py): a click, or a one-time ticket for a critical action; the old phrase still works"""
    try:
        import consent as CNSN; return CNSN.ok(kind, given)
    except Exception: return False


def _consent_err(kind):
    try:
        import consent as CNSN; return CNSN.err(kind)
    except Exception: return 'צריך אישור'

ENV_CONFIRM = 'אני מאשר מעטפת תקציב'
RULES = dict(version='L1', written='2026-11-14', min_days=28, miss_pts=3., promote_vs_bench_pts=-1., promote_dd_pts=2., demote_lots=20, demote_days=56,
             bench='v6c', week_day=0)
# research verdicts (pre-registered tests, research_8.1 and research_8.2); 'route' = a way to real money exists in this version
# V0.03 (lineage): a family whose rule changed in a version takes no loop day from an older version when the history of earlier folders
# is merged ({family: the version its current rule starts at}). A change to a family's rule adds it here in the version that makes it.
FAM_SINCE = {}
FAM = {
    'v7': dict(label='V7 (נייר, עם שורט)', test='אומץ ב-7.x; השורט שלו נכשל בשער הירידה במבחן R6 בעלויות מרג\'ין', passed=True, route='core'),
    'v7n': dict(label='V7 בלי ריבית', test='כמו V7', passed=True, route=None),
    'v7v': dict(label='V8 מועמד: ליבה שמרנית', test='R1: לא עבר כתחליף; מקטין ירידות מעט ומרוויח פחות', passed=False, route='core_conservative'),
    'v7s': dict(label='V7 בלי קניית טווח', test='ביקורת', passed=False, route=None),
    'v7z': dict(label='V7 ספוטי בלי קניית טווח (צל, מבחן 4)', test='research_V0.06 מבחן 4 עבר לפני הכספת ובכספת (ירידה ו-CVaR נמוכים מ-V7 הספוטי המלא, תשואה לא פחות מנקודה מתחתיו); נשפט קדימה מול v7ns', passed=True, route=None),
    'v7q': dict(label='V7 ספוטי, קניית טווח ברבע גודל (צל, מבחן 4)', test='research_V0.06 מבחן 4: ירידה ו-CVaR נמוכים מ-V7 הספוטי, ותשואה שנתית לא פחות מנקודה מתחתיו; נשפט קדימה מול v7ns', passed=True, route=None),
    'v7ns': dict(label='V7 ספוטי (בלי ריבית ובלי שורט)', test='המדד של החשבון האמיתי', passed=True, route=None),
    'v6c': dict(label='ליבה בלבד (המדד)', test='המדד של הלולאה', passed=True, route=None),
    'v6': dict(label='V6', test='גרסה קודמת', passed=False, route=None), 'v5': dict(label='V5', test='גרסה קודמת', passed=False, route=None),
    'v4': dict(label='V4', test='גרסה קודמת', passed=False, route=None), 'v3': dict(label='V3 ליבה', test='גרסה קודמת', passed=False, route=None),
    'd': dict(label='D (קפוא)', test='גרסה קודמת', passed=False, route=None), 's1': dict(label='תנודות קצרות', test='בצל', passed=False, route=None),
    'hv_shadow': dict(label='קציר טווח (צל)', test='R3 עבר (8.1); R8 נעילת רווח לא עבר', passed=True, route='harvest'),
    'brain': dict(label='מוח רציף (צל)', test='R4 (14ז) לא עבר', passed=False, route=None),
    'v7m': dict(label='V7 + שורט במרג\'ין בגודל מלא', test='R6 (14ו): +9.5% מעל הליבה, אבל ירידה מרבית גרועה ב-4 נקודות (השער: 2)', passed=False, route='margin'),
    'v7m_half': dict(label='V7 + שורט במרג\'ין בחצי גודל', test='R6b (9.2) עבר: 3,371 מול 3,198 מ-2022, ירידה ‎-32.6% מול ‎-30.6%; גם ב-2016-2021', passed=True, route='margin'),
    'alloc': dict(label='מקצה: תערובת המשפחות שעברו מבחן (צל)', test='אין מבחן על העבר (המשקלים תלויים בתוצאות החיות); נשפט קדימה, 56 ימים', passed=True, route=None, min_days=56),
    'hv_h_dir4e': dict(label='קציר שעתי עם שער מהמודל העשיר (צל)', test='R18e (9.2) לא עבר: 1,350 מול 1,369; נשפט קדימה', passed=False, route=None),
    'planner': dict(label='מתכנן פקודות לפי רווח צפוי, עם לקחים (צל)', test='R11 לא עבר: ‎-0.26% לעסקה בעמלה של 0.25%', passed=False, route=None),
    'planner_raw': dict(label='מתכנן פקודות בלי לקחים (צל)', test='R11 לא עבר', passed=False, route=None),
    'ai_local': dict(label='מוח מקומי, בלי חיבור (צל)', test='מדיניות הראיות (יעד V7) עם המודלים המקומיים; נשפט קדימה, 56 ימים', passed=True, route=None, min_days=56),
    'hv_h': dict(label='קציר שעתי (צל, להשוואה)', test='בסיס ההשוואה לשער הכיוון', passed=False, route=None),
    'hv_h_dir4': dict(label='קציר שעתי עם שער כיוון ל-4 שעות (צל)', test='R18x (גישוש): לא עזר על ההיסטוריה; נשפט קדימה', passed=False, route=None),
    'ai': dict(label='מוח AI (צל)', test='אין מבחן על העבר: המודל מכיר את ההיסטוריה. נשפט רק קדימה, לפחות 56 ימים', passed=True, route='ai', min_days=56),
    'mom_w': dict(label='מומנטום על נר שבוע (צל)', test='R39 (9.3) עבר רמה 1 אבל לא את שומר המזל; R40: לצד V7 לא הוסיף. מבחן קדימה F1: 90 ימים מול V7', passed=False, route=None, min_days=90),
    'mt_alloc': dict(label='מסלולי המטבעות: המקצה (נייר, חוזים)', test='נשפט על 180 ימים שלא שימשו לבחירה, ובמעגל קדימה, 56 ימים. אין מסלול לכסף: אין חיבור לבורסת חוזים', passed=False, route=None, min_days=56),
    'ar_meta': dict(label='הזירה: המנוע שמעל המנועים (צל)', test='נשפט בזירה על ימים שלא שימשו לבחירה, ובמעגל קדימה מול V7, 56 ימים', passed=False, route=None, min_days=56),
    'one': dict(label='החלטה אחת: V7 עם הטיה של שאר החלקים לפי מי שצדק (צל)', test='אין מבחן על העבר (המשקלים מהתוצאות החיות); נשפט קדימה, 56 ימים', passed=False, route=None, min_days=56),
    'real': dict(label='החשבון האמיתי', test='—', passed=True, route=None), 'hold': dict(label='החזקה', test='—', passed=True, route=None),
    # V0.11 stage 1, batch H61 (the owner's decision, task 61): the harvest's R3 test gate measured on paper (hvgate.py), on live prices with the
    # measured fill model; judged against each other by rule G1 on the fixed evaluation dates (a proposal for the owner, never applied). No route:
    # a family here never moves money (and, as every hv_ family, it is never the champion the core follows)
    'hv_r3_gated': dict(label='קציר על נייר עם שער המבחן R3, כמו בכסף אמיתי (צל, H61)', test='הבסיס של כלל G1 (השוואת השער)', passed=False, route=None),
    'hv_r3_buy': dict(label='קציר על נייר שקונה גם כשהמבחן R3 נכשל (צל, H61)', test='G1: מול הסולם עם השער בתאריכי ההערכה הקבועים; אם השער עולה כסף, הצעה לבעלים בלבד', passed=False, route=None),
    'hv_r3_soft': dict(label='קציר על נייר עם שער מרוכך: רבע מנה כשהמבחן R3 נכשל (צל, H61)', test='G1: מול הסולם עם השער; נספר בניסיונות; כסף אמיתי רק בהצעה שאושרה', passed=False, route=None),
}
# V0.11 stage 1 (H61 fix round): families that exist only while their switch is on (the R3 gate's paper ladders, live.safety.hv_buy_shadow
# and hv_soft_gate): the engine counts them in the trial register when it first records one, and the influence map lists them once recorded
# (V0.11 H61 registered all three at every start, with every switch off, and TRL.count('loop') grew by 3)
FAM_OPT = frozenset(('hv_r3_gated', 'hv_r3_buy', 'hv_r3_soft'))
ENV_DEF = dict(on=False, total_usd=0., per_family_usd=0., max_day_loss_usd=0., max_dd_pct=20., allowed=[], confirmed_at=None)
# 9.9.3: the candidate rule against V7 with a significance requirement (written 2026-11-19, before any live result of it)
RULES_L2 = dict(version='L2', written='2026-11-19', min_days=56, t_min=2., promote_dd_pts=2., demote_lots=20, demote_days=56, bench='v7', week_day=0,
                window_days=365, pending_days=14)
RULES_L3 = dict(version='L3', written='2026-12-02', min_days=56, live_min=14, t_min=2.5, live_t_floor=-1., promote_dd_pts=2., demote_lots=20, demote_days=56, bench='v7',
                week_day=0, window_days=365, pending_days=14, seed_days=365, seed_min=60)
# V0.06 (the research, package 4): L4 is L3 read the way a test read every day must be read. On top of L3's verdict: (1) promotion only on
# fixed evaluation dates, every 28 days from the forward vault's first one (between them a standing is provisional and moves nothing);
# (2) the live record alone, separate from the seed, must pass an anytime-valid test (seqtest.py: mixture SPRT at alpha 0.05) against
# the benchmark, and a family whose confidence sequence can no longer reach zero is stopped for futility; (3) money comes in steps,
# 10%, 25%, 50% of the way (one step per evaluation date while the test holds), not all at once; (4) only the families with a reason to
# be judged are judged (ACTIVE); the rest are kept and recorded but archived. Switch: research_safety.loop.rules_l4 (the engine: loop.rules).
RULES_L4 = dict(version='L4', written='2026-12-12', first_eval='2027-01-10', every_days=28, alpha=.05, mix_r=.1, min_live=28, ramp=(.10, .25, .50),
                active=('v7v', 'hv_shadow', 'one', 'ai', 'alloc', 'planner', 'v7s', 'v7q', 'v7z', 'hv_h_dir4e'),
                why_active=dict(v7v='V8: has a route (the conservative core) and passed its pre-registered test', hv_shadow='the harvest\'s own route: is it worth money at all',
                                one='the one-decision: forward test 8 of the research', ai='the AI brain: forward-only by design', alloc='the allocator: has a route (the gates)',
                                planner='the planner with lessons: the only order planner with a forward record', v7s='V7 without the range buy: what the range buy adds',
                                v7q='research test 4: the range buy at a quarter size (judged by drawdown)', v7z='research test 4: no range buy (passed before and in the vault; judged by drawdown)', hv_h_dir4e='the hourly harvest variant with a route (the harvest gate)'))
AUTO_CONFIRM = 'אני מאשר אוטונומיה במעטפת'
LADDER = dict(steps=(.25, .5, 1.), step_days=14, off_weeks=2, written='2026-12-02')
SAFE_DEF = dict(ladder=True, respect_user=True, total_cap=True, limits=True, promote_phrase=True, mtm_pause=True, rules_v7=True, registry_check=True, seed_history=True,
                follow_candidates=True, rules_l4=False)      # V0.06 (rules_l4: the engine turns it on, loop.rules 'L4'): a family with no route of its own can be a candidate too (the champion the core follows, under the authority)
SAFE_OFF = {k: False for k in SAFE_DEF}
REG_OF = {'hv_shadow': 'R3', 'v7m_half': 'R6b', 'v7m': 'R6', 'v7v': 'R1'}     # the registry test behind each family's 'passed'


def margin_short_value(days, start, fee_spot=.003, mopen=.0015, mclose=.0015, roll=.0012, size=1.):
    """V7's core in spot plus a 1x margin short of V7's own short size (resized only when V7 changes it), at CEX.IO's published margin
    costs: the same rules as research_8.2/r6r7.py. days: V7's daily frame (o, h, c, value, target, short). Returns a value series from 1000.
    size (9.2, test R6b): the share of V7's short size that is taken (0.5 = half)."""
    start = pd.Timestamp(start)
    if days.index.tz is not None and start.tzinfo is None: start = start.tz_localize(days.index.tz)
    elif days.index.tz is None and start.tzinfo is not None: start = start.tz_localize(None)
    D = days[days.index >= start]
    if len(D) < 2: return None
    o = D.o.astype(float); c = D.c.astype(float); tgt = (D.target.astype(float).ffill().fillna(0) / 100)
    val_prev = days.value.astype(float).shift(1).reindex(D.index)
    sf = (D.short.astype(float).fillna(0) * o / val_prev).clip(0, 1).fillna(0); sf = sf.where(sf > 1e-4, 0.) * float(size)
    sch = days.short.astype(float).fillna(0).diff().abs().reindex(D.index).fillna(0) > 1e-9
    cash, btc, sq, sent, prevx, out = 1000., 0., 0., 0., None, []
    for d in D.index:
        p = float(o[d]); v = cash + btc * p + (sent - sq * p if sq > 0 else 0); x = float(tgt[d]); s = float(sf[d])
        if prevx is None or abs(x - prevx) > 1e-9:
            dq = x * v / p - btc; cash -= dq * p + abs(dq * p) * fee_spot; btc += dq; prevx = x
        if s <= 0 and sq > 0: cash += (sent - sq * p) - sq * p * mclose; sq, sent = 0., 0.
        elif s > 0 and (sq == 0 or bool(sch[d])):
            v2 = cash + btc * p + (sent - sq * p if sq > 0 else 0); want = s * v2 / p; dq = want - sq
            if dq > 0: cash -= dq * p * mopen; sent += dq * p
            elif dq < 0: part = -dq / sq; cash += part * (sent - sq * p) - (-dq) * p * mclose; sent *= (1 - part)
            sq = want
        if sq > 0: cash -= sq * float(c[d]) * roll
        out.append(cash + btc * float(c[d]) + (sent - sq * float(c[d]) if sq > 0 else 0))
    return pd.Series(out, index=D.index)


class Loop:
    def __init__(self, home, log=None, notify=None, clock=time.time, cfg=None):
        self.home = home; self.path = f'{home}/state/loop.json'; self.log = log or (lambda *a: None); self.notify = notify or (lambda t: None)
        self.clock = clock; self.lock = threading.RLock()
        self.cfg = dict(SAFE_DEF); self.cfg.update({k: bool(v) for k, v in (cfg or {}).items() if k in SAFE_DEF})
        self.rules = (RULES_L3 if self.cfg['seed_history'] else RULES_L2) if self.cfg['rules_v7'] else RULES
        self.test_check = None      # 9.9.3: fn(test id) -> dict(passed=True/False/None, why) from registry.recheck (set by the engine)
        self.route_check = None     # 9.9.3: fn(route) -> dict(ok, why): the route's test recomputed before a promotion is accepted
        self.real_bench = 'v7ns'    # V0.05 (profit.bench): what the real account is measured against; the engine sets it from the config (V0.06: the spot benchmark)
        try: self.st = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('ledger', {}), ('verdicts', {}), ('decisions', []), ('misses', []), ('envelope', dict(ENV_DEF)), ('last_day', None), ('last_week', None), ('explore', {}),
                     ('pending', {}), ('loop_paused', {}), ('hv_books', []), ('seed', {}), ('autonomy', dict(level=0, confirmed_at=None, steps={})), ('dyn', {})):
            self.st.setdefault(k, json.loads(json.dumps(v)))
        self.st['rules'] = self.rules

    def save(self):
        with self.lock:
            s = json.dumps(self.st, ensure_ascii=False, default=str)
            open(self.path + '.tmp', 'w', encoding='utf-8').write(s); os.replace(self.path + '.tmp', self.path)

    # ---- the daily record
    def record(self, day, values, exposures=None):
        """values: {family: value} for one day (any unit: each family is measured against its own first day). Idempotent per day.
        9.9.1: exposures {family: % in bitcoin at that day's close} where the family's holdings are known (rec 52's split by family)."""
        exposures = exposures or {}
        with self.lock:
            n = 0
            for f, v in (values or {}).items():
                if v is None or not np.isfinite(float(v)) or float(v) <= 0: continue
                L = self.st['ledger'].setdefault(f, []); e = exposures.get(f); e = round(float(e), 2) if e is not None and np.isfinite(float(e)) else None
                if L and L[-1][0] == day:
                    L[-1][1] = float(v)
                    if e is not None: L[-1][2:] = [e]
                elif not L or L[-1][0] < day: L.append([day, float(v)] + ([e] if e is not None else [])); n += 1
                if len(L) > 1200: del L[:len(L) - 1200]
            self.st['last_day'] = day; self.save(); return n

    def series(self, f):
        L = self.st['ledger'].get(f) or []
        return pd.Series([x[1] for x in L], index=pd.to_datetime([x[0] for x in L])) if L else pd.Series(dtype=float)

    # ---- 9.9.13: families registered at run time (the factory's ideas), and the autonomy ladder
    def meta(self, f, default=None):
        m = FAM.get(f) or (self.st.get('dyn') or {}).get(f)
        return m if m else (default if default is not None else dict(label=f, test='—', passed=False, route=None))

    def register(self, f, label, test, passed, route=None, min_days=None):
        """A family that did not exist when this file was written (key must start with 'fx_'). Its meta is kept in the state."""
        if not str(f).startswith('fx_'): return False
        m = dict(label=str(label)[:120], test=str(test)[:200], passed=bool(passed), route=route)
        if min_days: m['min_days'] = int(min_days)
        with self.lock:
            if (self.st.setdefault('dyn', {}).get(f)) != m: self.st['dyn'][f] = m; self.save()
        return True

    def level(self):
        """The rung the loop stands on now: 0 proposals only, 1 lowers by itself (envelope on), 2 also raises by itself in steps."""
        E = self.st['envelope']; A = self.st.get('autonomy') or {}
        if not E.get('on'): return 0
        return 2 if (self.cfg.get('ladder') and int(A.get('level') or 0) >= 2) else 1

    def set_autonomy(self, level, confirm=None):
        """The user's choice of the highest rung. 2 needs the envelope on and the phrase; 0 or 1 need nothing (they only take away)."""
        with self.lock:
            try: lv = int(level)
            except Exception: return dict(ok=False, error='רמה לא תקינה')
            if lv not in (0, 1, 2): return dict(ok=False, error='רמה 0, 1 או 2')
            A = self.st.setdefault('autonomy', dict(level=0, confirmed_at=None, steps={})); ts = time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock()))
            if lv == 2:
                if not self.cfg.get('ladder'): return dict(ok=False, error='סולם האוטונומיה כבוי בהגדרות (research_safety.loop.ladder)')
                if not self.st['envelope'].get('on'): return dict(ok=False, error='קודם מפעילים מעטפת תקציב: הסולם פועל רק בתוכה')
                if not _consent('autonomy', confirm): return dict(ok=False, error=_consent_err('autonomy'), need_confirm=AUTO_CONFIRM)
            A['level'] = 2 if lv == 2 else 0; A['confirmed_at'] = ts if lv == 2 else None
            self.st['decisions'].append(dict(t=ts, family='autonomy', action=f'level_{lv}', done=True, text={2: 'סולם האוטונומיה: הלולאה רשאית להעלות לבד בצעדים, בתוך המעטפת', 1: 'סולם האוטונומיה: העלאה רק במשפט שלך', 0: 'סולם האוטונומיה: העלאה רק במשפט שלך'}[lv]))
            self.save(); return dict(ok=True, autonomy=A, level=self.level())

    @staticmethod
    def _raise(b, why, step, **kw):
        """V0.11 stage 2 (S2E, O24(a)): a raise the loop makes by itself (level 2) goes through the account, where enforce.raise_by_owner may turn it into a proposal"""
        return b.auto_raise('loop', why, step=step, **kw) if hasattr(b, 'auto_raise') else b.set_harvest(**kw)

    def raise_holds(self, budget=None, full=True):
        """V0.11 stage 2 (S2E fix round): would the ladder still make the raise it proposed? None, or why not: the envelope, its limits, the level, the verdict, the budget, and (full) the route's own
        test on today's data. Asked by the list of proposals (full=False: no recomputation) and again when the owner's yes comes due, 24 hours later"""
        E = self.st.get('envelope') or {}; vv = self.st.get('verdicts') or {}; v = (vv.get('hv_shadow') or {}).get('verdict'); lim = (vv.get('hv_real') or {}).get('limits') or {}
        if not E.get('on') or 'harvest' not in (E.get('allowed') or []): return 'המעטפת כבויה, או שהקציר לא בתוכה'
        if self.level() < 2 and self.cfg['promote_phrase']: return 'הסולם כבר לא ברמה 2'
        if v != 'מועמד לקידום': return f'פסק הדין של הלולאה עכשיו הוא "{v}", לא "מועמד לקידום"'
        if self.cfg['limits'] and lim.get('breach'): return 'גבול המעטפת: ' + str(lim.get('why'))
        if budget is not None and float(budget) > float(E.get('per_family_usd') or 0) + .01: return f"התקציב שהוצע ({float(budget):.0f}$) גדול מהמעטפת עכשיו"
        rc = self._route_ok('harvest') if full else True
        return None if rc is True else f'מבחן המסלול לא מחזיק היום ({rc})'

    def raised(self, n, step, budget):
        """a raise the ladder proposed was approved by the owner and is in force: the ladder goes on from that step"""
        with self.lock:
            self.st.setdefault('autonomy', {}).setdefault('steps', {})[n] = dict(step=int(step or 1), since=time.strftime('%Y-%m-%d', time.gmtime(self.clock())), budget=round(float(budget or 0.), 2), off=0); self.st.get('loop_paused', {}).pop(n, None); self.save()

    def _ladder(self, f, v, n, b, h, bots, alloc, breach, lim, day, acts):
        """Level 2, one account, one weekly decision: the first step, the next step, a hold, or a pause. Returns the dollars newly committed."""
        E = self.st['envelope']; A = self.st['autonomy']; S = A.setdefault('steps', {}); s = S.get(n); mode = h.get('mode'); per = float(E.get('per_family_usd') or 0)
        cand = v.get('verdict') == 'מועמד לקידום'; label = v.get('label') or f
        def act(a, text, done=False, **k): acts.append(dict(family='hv_shadow', account=n, action=a, done=done, text=text, **k))
        if mode == 'real' and s:                                           # a sleeve the ladder itself put in real money
            if not cand:
                s['off'] = int(s.get('off') or 0) + 1
                if s['off'] >= LADDER['off_weeks']:
                    r = b.auto_pause('loop', f"כבר לא מועמד {s['off']} שבועות ברצף: {v.get('why')}") if hasattr(b, 'auto_pause') else b.set_harvest('paused'); ok = bool(r.get('ok'))          # (V0.11 S2E, O24(a): enforce.demote_by_owner)
                    if ok: self.st.setdefault('loop_paused', {})[n] = day; S.pop(n, None)
                    if r.get('code') == 'demote_wait': act('ladder_hold', f"{label}: כבר לא מועמד {s['off']} שבועות ברצף ({v.get('why')}). ההצעה להשהות אותו ממתינה לתשובה שלך (דף הכללים); שום דבר לא השתנה"); return 0.          # (S2E)
                    act('ladder_paused', f"{label}: כבר לא מועמד {s['off']} שבועות ברצף ({v.get('why')}). הסולם השהה את המסלול; המנות הפתוחות נשארות עם פקודות המכירה שלהן", ok)
                else: act('ladder_hold', f"{label}: לא מועמד השבוע ({v.get('why')}). הצעד נשאר {s['step']} מתוך {len(LADDER['steps'])}; עוד שבוע כזה והמסלול יושהה")
                return 0.
            s['off'] = 0
            if s['step'] >= len(LADDER['steps']): return 0.
            age = (pd.Timestamp(day) - pd.Timestamp(s['since'])).days; R_ = (h.get('real') or {})
            val = float(R_.get('cash') or 0) + sum(float(l.get('q') or 0) for l in (R_.get('lots') or [])) * float((b.last_quote or {}).get('mid') or 0); put = float(R_.get('budget_in') or 0)
            val += float(R_.get('paid_out') or 0)          # V0.11 (B4 fix round): with the profit a release paid out to the core (a flow, not a loss)
            why = None
            if age < LADDER['step_days']: why = f"{age} מתוך {LADDER['step_days']} ימים בצעד הזה"
            elif breach: why = f"גבול המעטפת: {lim.get('why')}"
            elif put > 0 and val < put - .01: why = f'השרוול שווה {val:.2f}$, פחות מ-{put:.2f}$ שהוכנסו'
            else:
                rc = self._route_ok('harvest')
                if rc is not True: why = f'מבחן המסלול לא מחזיק היום ({rc})'
            if why: act('ladder_hold', f"{label}: הצעד נשאר {s['step']} מתוך {len(LADDER['steps'])}: {why}"); return 0.
            want = per * LADDER['steps'][s['step']]; add = min(want - put, self._budget(bots, alloc))
            if add < 1.: act('ladder_hold', f'{label}: אין יתרה פנויה במעטפת לצעד הבא'); return 0.
            r = self._raise(b, f"{label}: צעד {s['step'] + 1} מתוך {len(LADDER['steps'])} ({v.get('why')})", s['step'] + 1, budget=put + add); ok = bool(r.get('ok'))
            if r.get('code') == 'raise_wait': act('ladder_hold', f"{label}: הצעד הבא ({put + add:.0f}$) ממתין כהצעה לאישור שלך (דף הכללים); הצעד נשאר {s['step']} מתוך {len(LADDER['steps'])}"); return 0.          # V0.11 stage 2 (S2E)
            if ok: s.update(step=s['step'] + 1, since=day, budget=round(put + add, 2))
            act('ladder_up', f"{label}: צעד {s['step']} מתוך {len(LADDER['steps'])}, {put + add:.0f}$ ({v.get('why')})" if ok else f"{label}: הצעד נכשל: {r.get('error')}", ok, budget=round(put + add, 2))
            return add if ok else 0.
        if mode == 'real' or not cand: return 0.
        if breach: act('blocked_limits', f"{v['why']} · חסום: {lim.get('why')}"); return 0.
        if not h.get('confirmed'): act('propose_promote', v['why'] + ' (המסלול עוד לא אושר אצלך במשפט שלו: הסולם לא פותח מסלול שלא אישרת פעם אחת)'); return 0.
        rc = self._route_ok('harvest')
        if rc is not True: act('blocked_test', f"{v['why']} · לא הועלה: מבחן המסלול לא מחזיק היום ({rc})"); return 0.
        bud = min(per * LADDER['steps'][0], self._budget(bots, alloc))
        if bud < 10: act('propose_promote', v['why'] + ' (אין יתרה פנויה במעטפת לצעד הראשון)'); return 0.
        r = self._raise(b, f"{label}: צעד 1 מתוך {len(LADDER['steps'])} ({v['why']})", 1, mode='real', budget=bud); ok = bool(r.get('ok'))
        if r.get('code') == 'raise_wait': act('propose_promote', f"{label}: מועמד ({v['why']}). ההצעה להעלות אותו לכסף אמיתי ({bud:.0f}$) ממתינה לאישור שלך (דף הכללים)"); return 0.          # V0.11 stage 2 (S2E)
        if ok: S[n] = dict(step=1, since=day, budget=round(bud, 2), off=0); self.st.get('loop_paused', {}).pop(n, None)
        act('ladder_up', f"{label}: הסולם העלה לכסף אמיתי, צעד 1 מתוך {len(LADDER['steps'])}, {bud:.0f}$ ({v['why']})" if ok else f"{label}: ההעלאה נכשלה: {r.get('error')}", ok, budget=round(bud, 2))
        return bud if ok else 0.

    # V0.02: which family may drive the real core (core_follow, under the authority only)
    FOLLOW_NOT = ('hold', 'real', 'v7', 'v6c', 'mt_alloc', 'v7ns', 'v7q', 'v7z')

    def champion(self):
        """The candidate family (the loop's own verdict 'מועמד לקידום') that has no route of its own and whose daily exposure is recorded,
        with the highest t against V7: (family, t, exposure 0..1), or None. hold/real/v7/v6c are benchmarks; mt_alloc trades futures on
        several coins, not spot bitcoin; the hourly harvest variants and the factory's ideas have their own routes."""
        best = None
        for f, v in (self.st.get('verdicts') or {}).items():
            if v.get('verdict') != 'מועמד לקידום' or f in self.FOLLOW_NOT or f.startswith(('hv_', 'fx_')): continue
            if (FAM.get(f) or {}).get('route') is not None: continue
            ex = self.exposure_series(f)
            if not len(ex): continue
            t = None
            for k in ('vs_bench', 'interim', 'start'):
                x = v.get(k)
                if isinstance(x, dict) and x.get('t') is not None: t = float(x['t']); break
            if t is None: continue
            if best is None or t > best[1]: best = (f, t, max(0., min(1., float(ex.iloc[-1]) / 100.)))
        return best

    def _route_ok(self, route):
        """True, or the reason the route's own test does not hold today (no check available = not ok: the ladder never raises blind)."""
        if not self.cfg['registry_check']: return True
        if self.route_check is None: return 'אין בדיקה מחדש של המבחן'
        try: rc = self.route_check(route) or {}
        except Exception as e: return f'{type(e).__name__}'
        return True if rc.get('ok') else (rc.get('why') or 'לא ניתן לחשב')

    # ---- 9.9.11: the starting point from history
    def seed(self, hist, day=None):
        """hist: {family: daily value series from a replay of the family's rule on history}. Once per family: keeps the last seed_days
        days before the family's first live day (or `day` when it has none yet). Never rewrites a seed, never touches the ledger.
        Returns how many families were seeded now."""
        R = self.rules; n = 0
        if R.get('version') != 'L3': return 0
        with self.lock:
            S = self.st.setdefault('seed', {})
            for f, s in (hist or {}).items():
                if f in S or s is None or not len(s): continue
                L = self.st['ledger'].get(f) or []; d0 = L[0][0] if L else day
                if not d0: continue
                try:
                    s = pd.Series(np.asarray(s, dtype=float), index=[str(pd.Timestamp(x).date()) for x in s.index]); s = s[np.isfinite(s.values) & (s.values > 0)]
                    s = s[~s.index.duplicated(keep='last')].sort_index(); h = s[s.index < str(d0)[:10]].iloc[-int(R['seed_days']):]
                except Exception: continue
                if len(h) < int(R['seed_min']): continue
                S[f] = dict(made=str(day or d0)[:10], until=str(d0)[:10], n=int(len(h)), rows=[[d, round(float(v), 6)] for d, v in h.items()]); n += 1
            if n: self.save()
        return n

    def seed_series(self, f):
        sd = (self.st.get('seed') or {}).get(f)
        if not sd or not sd.get('rows'): return pd.Series(dtype=float)
        return pd.Series([x[1] for x in sd['rows']], index=pd.to_datetime([x[0] for x in sd['rows']]))

    def series_seeded(self, f):
        """The family's days for the L3 verdict: its seed (if it has one) before its live ledger, scaled so the seed's last day joins
        the first live value (the seam is one day of zero excess for the family and for the benchmark alike)."""
        live = self.series(f); h = self.seed_series(f)
        if self.rules.get('version') != 'L3' or not len(h): return live
        if not len(live): return h
        h = h[h.index < live.index[0]]
        if not len(h): return live
        return pd.concat([h * (float(live.iloc[0]) / float(h.iloc[-1])), live])

    def exposure_series(self, f):
        """9.9.1: the family's daily exposure (% in bitcoin), on the days it was recorded."""
        L = [x for x in (self.st['ledger'].get(f) or []) if len(x) > 2 and x[2] is not None]
        return pd.Series([x[2] for x in L], index=pd.to_datetime([x[0] for x in L])) if L else pd.Series(dtype=float)

    @staticmethod
    def measure(s, days):
        s = s[s.index >= s.index[-1] - pd.Timedelta(days=days)] if len(s) else s
        if len(s) < 2: return None
        return dict(ret_pct=round((s.iloc[-1] / s.iloc[0] - 1) * 100, 2), dd_pct=round(float((s / s.cummax() - 1).min() * 100), 2), n=int(len(s)))

    @staticmethod
    def vs_bench(s, b, window=365):
        """9.9.3 (L2): the family against the benchmark on the days both have (the last `window` of them): the t of the daily excess
        return, the return gap in points and the two drawdowns over the same days."""
        if s is None or b is None or not len(s) or not len(b): return None
        j = s.index.intersection(b.index)
        if len(j) < 3: return dict(n=int(max(0, len(j) - 1)))
        j = j[-(window + 1):]; a = s.reindex(j).astype(float); c = b.reindex(j).astype(float)
        ex = (a.pct_change() - c.pct_change()).dropna().values; n = len(ex)
        sd = float(ex.std(ddof=1)) if n > 1 else 0.
        t = float(ex.mean() / sd * math.sqrt(n)) if n > 1 and sd > 0 else None
        return dict(n=int(n), t=None if t is None else round(t, 2), gap_pts=round((a.iloc[-1] / a.iloc[0] - c.iloc[-1] / c.iloc[0]) * 100, 2),
                    dd_pct=round(float((a / a.cummax() - 1).min() * 100), 2), bench_dd_pct=round(float((c / c.cummax() - 1).min() * 100), 2))

    def _real_standing(self, v, s, bench, R):
        """V0.05: the real account against a fair benchmark. Until V0.04 its verdict ('benchmark') kept no t at all, and the rating's profit area
        stayed at 2 whatever the account did. The fair benchmark is the same frozen V7 without the interest on idle cash that paper V7 is
        credited and a CEX.IO account does not earn (v7n: the same decisions, t=-21 against V7 over 380 days for that interest alone).
        real_bench='v7' (profit.bench, or an account that earns interest) measures against V7 as it is. Both are kept; vs_bench is the fair one."""
        fb = next((x for x in (self.real_bench, 'v7n') if x in self.st['ledger']), R['bench'])      # V0.06: the spot benchmark; until it has days, V7 without interest
        fair = bench if fb == R['bench'] else self.series(fb)
        raw = self.vs_bench(s, bench, R['window_days']); vb = self.vs_bench(s, fair, R['window_days']) if len(fair) else raw
        if vb and vb.get('t') is not None: v['vs_bench'] = vb; v['vs_bench_pts'] = vb.get('gap_pts')
        if raw and raw.get('t') is not None: v['vs_bench_v7'] = raw
        v['bench_of'] = fb
        v['fair_why'] = ('V7 בלי ריבית ובלי שורט: מה שחשבון ספוט ב-CEX.IO יכול לעשות' if fb == 'v7ns' else 'V7 בלי הריבית על המזומן: אותן החלטות קפואות, בלי ריבית שהחשבון ב-CEX.IO לא מקבל' if fb == 'v7n' else
                         'V7 כמו שהוא' if fb == R['bench'] else f'המשפחה {fb}')

    def _passed(self, f, meta):
        """The family's 'passed its test': the static verdict, unless the engine's registry recheck says it does not hold today."""
        p = bool(meta.get('passed')); r = None
        if self.cfg['registry_check'] and p and self.test_check is not None and REG_OF.get(f):
            try: r = self.test_check(REG_OF[f])
            except Exception as e: r = dict(passed=None, why=f'{type(e).__name__}')
            if r and r.get('passed') is False: p = False
        return p, r

    def hv_limits(self, books, day):
        """9.9.3 (N5/K3): the envelope's loss limits on the real harvest sleeves of every account together. books: {account: dict(value=
        cash + open lots at the price now, budget_in=the budget put in)}. A change of budget_in is a flow, not a profit or a loss.
        V0.11 (B4 fix round): the engine passes budget_in less what a release paid out to the core (the ladder's realized profit), so it can
        be under 0; that payout is a flow too. Keeps one row a day; returns dict(day_loss_usd, dd_pct, breach, why)."""
        E = self.st['envelope']; V = sum(float(x.get('value') or 0) for x in (books or {}).values()); B = sum(float(x.get('budget_in') or 0) for x in (books or {}).values())
        H = self.st.setdefault('hv_books', [])
        if books:
            prev = next((r for r in reversed(H) if r[0] < day), None)
            if prev is None: idx = 1.; loss = 0.
            else:
                flow = B - prev[2]; pnl = V - prev[1] - flow; loss = max(0., -pnl); idx = prev[3] * ((V - flow) / prev[1] if prev[1] > 0 else 1.)
            row = [day, round(V, 4), round(B, 4), idx, round(loss, 4)]
            if H and H[-1][0] == day: H[-1] = row
            else: H.append(row)
            del H[:-400]
        if not H: return dict(day_loss_usd=None, dd_pct=None, breach=False, why=None)
        last = H[-1]; pk = max(r[3] for r in H); dd = (1 - last[3] / pk) * 100 if pk > 0 else 0.
        mdl = float(E.get('max_day_loss_usd') or 0); mdd = float(E.get('max_dd_pct') or 0); why = []
        if mdl > 0 and last[0] == day and last[4] > mdl: why.append(f'הפסד היום {last[4]:.2f}$ מעל הגבול של {mdl:.2f}$')
        if mdd > 0 and dd > mdd: why.append(f'ירידה {dd:.1f}% מהשיא מעל הגבול של {mdd:.1f}%')
        return dict(day_loss_usd=round(last[4], 2), dd_pct=round(dd, 2), value_usd=round(last[1], 2), budget_in_usd=round(last[2], 2), breach=bool(why), why='; '.join(why) or None)

    def evaluate(self, harvest_lots=None, harvest_capped=False, books=None, day=None):
        """Verdicts by the rules for every family; returns them. harvest_lots: real harvest lots [{t, pnl}] for the 'proven unprofitable'
        rule (9.9.3: open lots come as {open: True, pnl: marked to market}). books/day: the real harvest sleeves for the envelope limits."""
        if not self.cfg['rules_v7']: return self._evaluate_l1(harvest_lots, harvest_capped, books, day)
        R = self.rules; out = {}; bench = self.series(R['bench']); L3 = R.get('version') == 'L3'
        bench_x = self.series_seeded(R['bench']) if L3 else bench; bench_h = self.seed_series(R['bench']) if L3 else None
        for f in self.st['ledger']:
            s = self.series(f); meta = self.meta(f); passed, chk = self._passed(f, meta)
            v = dict(label=meta['label'], test=meta['test'], passed_test=passed, route=meta['route'], days=int(len(s)), m7=self.measure(s, 7), m28=self.measure(s, 28), m90=self.measure(s, 90))
            if chk: v['test_now'] = chk
            need = int(max(R['min_days'], meta.get('min_days', R['min_days']))); has_seed = False; vl = None
            if L3 and f != R['bench']:
                hs = self.seed_series(f); has_seed = bool(len(hs)) and bool(len(bench_h))
                if has_seed:
                    st_ = self.vs_bench(hs, bench_h, R['window_days']) or {}; vl = self.vs_bench(s, bench, R['window_days']) or {}
                    v['start'] = dict(days=st_.get('n'), t=st_.get('t'), gap_pts=st_.get('gap_pts'), dd_pct=st_.get('dd_pct'), bench_dd_pct=st_.get('bench_dd_pct'),
                                      until=self.st['seed'][f].get('until'), live_days=int(vl.get('n') or 0), live_t=vl.get('t'), live_gap_pts=vl.get('gap_pts'))
            vb = None if f == R['bench'] else self.vs_bench(self.series_seeded(f) if has_seed else s, bench_x if has_seed else bench, R['window_days'])
            if f == R['bench'] or f in ('hold', 'real', 'v7ns') or f.startswith('real_'):
                v.update(verdict='מדד', why='המדד של הלולאה' if f == R['bench'] else 'להשוואה')
                if f == 'real' or f.startswith('real_'): self._real_standing(v, s, bench, R)
            elif has_seed and int(vl.get('n') or 0) < int(R['live_min']):
                s0_ = v['start']; t0_ = '—' if s0_.get('t') is None else f"{s0_['t']:.2f}"
                v.update(verdict='אוסף נתונים', why=f"{int(vl.get('n') or 0)} מתוך {R['live_min']} ימי אישור חיים. נקודת הפתיחה מההיסטוריה: t={t0_} מול V7 על {s0_.get('days')} ימים ({(s0_.get('gap_pts') or 0):+.1f} נקודות)")
            elif vb is None or vb.get('n', 0) < need:
                why_ = f"{0 if vb is None else vb.get('n', 0)} מתוך {need} ימים מול V7"
                if L3 and vb and vb.get('n', 0) >= 7 and vb.get('t') is not None:
                    # 9.9.12: a standing from the first week, clearly provisional; the verdict and anything it may do come at `need` days
                    v['interim'] = dict(n=vb['n'], t=vb['t'], gap_pts=vb['gap_pts'], left=int(need - vb['n']))
                    why_ += f". מעמד זמני (לא פסק דין): t={vb['t']:.2f}, {vb['gap_pts']:+.1f} נקודות; פסק הדין בעוד {int(need - vb['n'])} ימים"
                v.update(verdict='אוסף נתונים', why=why_)
            elif has_seed and vl.get('t') is not None and vl['t'] < R['live_t_floor'] and (vb.get('t') or 0) >= R['t_min']:
                v['vs_bench'] = vb; v['vs_bench_pts'] = vb['gap_pts']
                v.update(verdict='נשאר בצל' if not passed else ('פועל כרגיל' if meta['route'] else 'מדד'),
                         why=f"ההיסטוריה מקדימה את V7 (t={vb['t']:.2f}), אבל {vl['n']} הימים החיים סותרים אותה (t={vl['t']:.2f}, הרצפה {R['live_t_floor']:g}): אין קידום")
            else:
                v['vs_bench'] = vb; v['vs_bench_pts'] = vb['gap_pts']; t = vb.get('t'); ts = '—' if t is None else f'{t:.2f}'
                if has_seed: v['vs_bench']['seed_days'] = int(vb['n'] - int(vl.get('n') or 0))
                if not passed:
                    if t is not None and t >= R['t_min']:
                        v.update(verdict='פספוס לחקירה', why=f"נכשל במבחן אבל מקדים את V7 במובהק (t={ts} על {vb['n']} ימים, {vb['gap_pts']:+.1f} נקודות): נכנס לסבב המחקר הבא")
                    else: v.update(verdict='נשאר בצל', why='נכשל במבחן שנרשם מראש' + ('; הבדיקה מחדש על הנתונים של היום נכשלה' if chk and chk.get('passed') is False else ''))
                elif (meta['route'] or (self.cfg.get('follow_candidates', True) and f not in self.FOLLOW_NOT and not f.startswith(('hv_', 'fx_')))) and t is not None and t >= R['t_min'] and vb['dd_pct'] >= vb['bench_dd_pct'] - R['promote_dd_pts']:
                    # V0.06: until V0.05 only a family with a route could be a candidate, and the champion (core_follow) looks only at families
                    # without one, so the core could never follow anything
                    v.update(verdict='מועמד לקידום', why=f"עבר מבחן, מקדים את V7 במובהק: t={ts} על {vb['n']} ימים ({vb['gap_pts']:+.1f} נקודות), ירידה {vb['dd_pct']:.1f}% מול {vb['bench_dd_pct']:.1f}%" + ('' if meta['route'] else ' · בלי מסלול משלו: הליבה יכולה לעקוב אחריו (תחת הסמכות)'))
                else: v.update(verdict='פועל כרגיל' if meta['route'] else 'מדד', why=f"t={ts} מול V7 על {vb['n']} ימים ({vb['gap_pts']:+.1f} נקודות); קידום רק מ-t={R['t_min']:g}")
            out[f] = v
        self._hv_real(out, harvest_lots, harvest_capped, books, day)
        if self.cfg.get('rules_l4'):
            try: self._l4(out, day or self.st.get('last_day'))
            except Exception as e_: self.log('loop L4', repr(e_)[:200])
        with self.lock: self.st['verdicts'] = out; self.save()
        return out

    def _excess(self, f, bench):
        """the family's daily excess return over the benchmark on its live days (the seed is not in it)"""
        s = self.series(f)
        if len(s) < 3 or len(bench) < 3: return []
        j = pd.concat([s, bench], axis=1, join='inner').dropna()
        if len(j) < 3: return []
        r = j.pct_change().dropna(); return [float(a - b) for a, b in zip(r.iloc[:, 0], r.iloc[:, 1]) if np.isfinite(a) and np.isfinite(b)]

    def _maxdd(self, s):
        if len(s) < 2: return None
        v = s.astype(float); return round(float((v / v.cummax() - 1).min() * 100), 2)

    def eval_due(self, day, R4=None):
        """the latest fixed evaluation date on or before `day`, and the next one"""
        import datetime as dt
        R4 = R4 or RULES_L4; d0 = dt.date.fromisoformat(R4['first_eval']); d = dt.date.fromisoformat(str(day)[:10]); step = dt.timedelta(days=int(R4['every_days']))
        if d < d0: return None, d0.isoformat()
        k = (d - d0).days // int(R4['every_days']); last = d0 + k * step; return last.isoformat(), (last + step).isoformat()

    def _l4(self, out, day):
        """V0.06: rules L4 over L3's verdicts (see RULES_L4)"""
        import seqtest as SQ
        R4 = RULES_L4; R = self.rules; bench = self.series(R['bench']); L4 = self.st.setdefault('l4', {}); fams = L4.setdefault('fam', {})
        due, nxt = self.eval_due(day, R4); first_eval = bool(due and L4.get('last_eval') != due)
        if first_eval: L4['last_eval'] = due
        for f, v in out.items():
            if f == R['bench'] or v.get('verdict') == 'מדד' or f == 'hv_real': continue
            x = self._excess(f, bench); j = SQ.judge(x, R4['alpha'], R4['mix_r'], 0., R4['min_live'])
            F = fams.setdefault(f, dict(ramp=0., since=None, archived=False))
            active = f in R4['active'] or f.startswith('fx_')
            v['l4'] = dict(j, active=active, ramp=F['ramp'], eval=due, next_eval=nxt)
            if f in ('v7q', 'v7z'):            # research test 4: judged by its drawdown against the spot V7
                v['l4'].update(dd=self._maxdd(self.series(f)), dd_bench=self._maxdd(self.series('v7ns')))
            if not active:
                if v.get('verdict') in ('מועמד לקידום', 'פועל כרגיל', 'אוסף נתונים', 'נשאר בצל'):
                    v['verdict_l3'] = v.get('verdict'); v.update(verdict='ארכיון', why='L4: נרשם ונמדד, לא נשפט כל יום (רק 5 עד 10 משפחות עם סיבה נשפטות). ' + str(v.get('why') or '')[:160])
                continue
            if j.get('futile') and v.get('verdict') != 'מועמד לקידום':
                F['archived'] = True; F['ramp'] = 0.
                v['verdict_l3'] = v.get('verdict'); v.update(verdict='ארכיון', why=f"L4: עצירה בגלל חוסר תוחלת: הגבול העליון של רצף הביטחון ({j['hi_bp']:+.2f} נ״ב ליום) מתחת לאפס על {j['n']} ימים חיים")
                continue
            if v.get('verdict') == 'מועמד לקידום':
                if first_eval:
                    if j.get('passed'):
                        st_ = list(R4['ramp']); F['ramp'] = next((r for r in st_ if r > F['ramp'] + 1e-9), st_[-1]); F['since'] = F['since'] or due
                    else: F['ramp'] = 0.
                if F['ramp'] <= 0:
                    v['verdict_l3'] = 'מועמד לקידום'
                    why_ = (f"L4: עבר את L3, אבל {('המבחן הרציף על הימים החיים לא עבר (e=' + str(j.get('e')) + ', הרף ' + str(j.get('bar')) + ')') if j.get('e') is not None else 'אין מספיק ימים חיים'}"
                            if first_eval else f"L4: מעמד זמני; קידום רק בתאריך הערכה (הבא: {nxt})")
                    v.update(verdict='מועמד זמני', why=why_ + '. ' + str(v.get('why') or '')[:160])
                else: v['l4']['ramp'] = F['ramp']; v['why'] = f"L4: מועמד בשלב {int(F['ramp'] * 100)}% מהדרך (מאז {F['since']}). " + str(v.get('why') or '')[:200]
            elif first_eval and F['ramp'] > 0: F['ramp'] = 0.
        L4['t'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock()))

    def l4_view(self):
        R4 = RULES_L4; vv = self.st.get('verdicts') or {}; due, nxt = self.eval_due(time.strftime('%Y-%m-%d', time.gmtime(self.clock())), R4)
        return dict(on=bool(self.cfg.get('rules_l4')), rules=dict(R4, active=list(R4['active'])), last_eval=(self.st.get('l4') or {}).get('last_eval'), next_eval=nxt,
                    families={f: v.get('l4') for f, v in vv.items() if v.get('l4')})

    def _hv_real(self, out, harvest_lots, harvest_capped, books, day):
        """The real harvest route: proven unprofitable (9.9.3: with the open lots marked to market), its own loss cap, or the envelope's limits."""
        R = self.rules
        lim = self.hv_limits(books, day or self.st.get('last_day') or '') if (self.cfg['limits'] and books is not None) else None
        if harvest_lots is None and not harvest_capped and lim is None: return
        cut = (pd.Timestamp(self.clock(), unit='s') - pd.Timedelta(days=R['demote_days']))
        def ts_(t):      # 9.9.8: the engine gives the close time in epoch seconds; pd.Timestamp(number) reads nanoseconds, so every lot fell in 1970 and none counted
            return pd.Timestamp(float(t), unit='s') if isinstance(t, (int, float)) else pd.Timestamp(t or 0)
        closed = [x for x in (harvest_lots or []) if not x.get('open') and ts_(x.get('t')) >= cut]
        opn = [x for x in (harvest_lots or []) if x.get('open')] if self.cfg['mtm_pause'] else []
        lots = closed + opn; mean = (sum(float(x.get('pnl', 0)) for x in lots) / len(lots)) if lots else None
        bad_lots = len(lots) >= R['demote_lots'] and mean is not None and mean < 0
        breach = bool(lim and lim.get('breach') and (self.st['envelope'].get('on')))
        bad = harvest_capped or bad_lots or breach
        if harvest_capped: why = 'תקרת ההפסד שלו נפגעה'
        elif breach: why = 'גבול המעטפת: ' + lim['why']
        elif bad_lots: why = f"{len(closed)} מנות סגורות ב-{R['demote_days']} ימים ו-{len(opn)} פתוחות לפי המחיר, ממוצע {mean*100:.2f}%"
        else: why = 'לא הוכח כמפסיד' + (f" ({len(closed)} סגורות, {len(opn)} פתוחות, ממוצע {mean*100:.2f}%)" if mean is not None else '')
        out['hv_real'] = dict(label='קציר טווח (כסף אמיתי)', route='harvest', lots_56d=len(closed), open_lots=len(opn), mean_pct=None if mean is None else round(mean * 100, 3),
                              verdict='להשהות' if bad else 'פועל כרגיל', why=why, limits=lim)

    def _evaluate_l1(self, harvest_lots=None, harvest_capped=False, books=None, day=None):
        """The L1 verdicts (9.9.2 and before), kept for research_safety.loop.rules_v7 = false."""
        R = RULES; out = {}; bench = self.series(R['bench']); bm = self.measure(bench, R['min_days'])
        for f in self.st['ledger']:
            s = self.series(f); meta = FAM.get(f, dict(label=f, test='—', passed=False, route=None)); m28 = self.measure(s, R['min_days']); passed, chk = self._passed(f, meta)
            v = dict(label=meta['label'], test=meta['test'], passed_test=passed, route=meta['route'], days=int(len(s)), m7=self.measure(s, 7), m28=m28, m90=self.measure(s, 90))
            if chk: v['test_now'] = chk
            need = int(meta.get('min_days', R['min_days']))
            if len(s) < need or bm is None or m28 is None:
                v.update(verdict='אוסף נתונים', why=f"{len(s)} מתוך {need} ימים")
            else:
                gap = m28['ret_pct'] - bm['ret_pct']; v['vs_bench_pts'] = round(gap, 2)
                if not passed:
                    if gap > R['miss_pts']:
                        v.update(verdict='פספוס לחקירה', why=f'נכשל במבחן אבל מקדים את הליבה ב-{gap:.1f} נקודות ב-28 ימים: נכנס לסבב המחקר הבא')
                    else: v.update(verdict='נשאר בצל', why='נכשל במבחן שנרשם מראש')
                elif gap >= R['promote_vs_bench_pts'] and m28['dd_pct'] >= bm['dd_pct'] - R['promote_dd_pts'] and meta['route']:
                    v.update(verdict='מועמד לקידום', why=f'עבר מבחן, {gap:+.1f} נקודות מול הליבה, ירידה {m28["dd_pct"]:.1f}% מול {bm["dd_pct"]:.1f}%')
                else: v.update(verdict='פועל כרגיל' if meta['route'] else 'מדד', why=f'{gap:+.1f} נקודות מול הליבה')
            out[f] = v
        self._hv_real(out, harvest_lots, harvest_capped, books, day)
        with self.lock: self.st['verdicts'] = out; self.save()
        return out

    # ---- the weekly decision, inside the envelope
    @staticmethod
    def _hv_committed(bots):
        """The dollars already given to real harvest in every account (modes real and paused)."""
        tot = 0.
        for b in (bots or {}).values():
            h = (b.st.get('harvest') or {})
            if h.get('mode') in ('real', 'paused'): tot += float((h.get('real') or {}).get('budget_in') or h.get('budget') or 0)
        return tot

    def _budget(self, bots, extra=0.):
        E = self.st['envelope']; per = float(E.get('per_family_usd') or 0); tot = float(E.get('total_usd') or 0)
        if not self.cfg['total_cap']: return min(per, tot)
        return max(0., min(per, tot - self._hv_committed(bots) - extra))

    def decide(self, bots=None, day=None):
        """Turns verdicts into actions. With no envelope every action is a proposal. bots: {name: LiveBot}.
        9.9.3: a promotion is never executed here when promote_phrase is on: it waits in 'pending' for accept() and its phrase."""
        E = self.st['envelope']; acts = []; C = self.cfg; vv = self.st.get('verdicts') or {}
        lim = (vv.get('hv_real') or {}).get('limits') or {}; breach = bool(lim.get('breach')) and C['limits']; alloc = 0.
        for f, v in vv.items():
            if v.get('verdict') == 'פספוס לחקירה':
                if not any(m.get('family') == f and m.get('day') == day for m in self.st['misses']):
                    self.st['misses'].append(dict(family=f, day=day, why=v['why'])); acts.append(dict(family=f, action='research', text=f"{v['label']}: {v['why']}"))
            if v.get('verdict') == 'להשהות' and v.get('route') == 'harvest':
                for n, b in (bots or {}).items():
                    h = (b.st.get('harvest') or {})
                    if h.get('mode') == 'real':
                        if E.get('on') and 'harvest' in E.get('allowed', []):
                            r = b.auto_pause('loop', v['why']) if hasattr(b, 'auto_pause') else b.set_harvest('paused'); ok = bool(r.get('ok')); acts.append(dict(family='hv_real', account=n, action='propose_pause' if r.get('code') == 'demote_wait' else 'paused', done=ok, text=v['why']))
                            if ok: self.st.setdefault('loop_paused', {})[n] = day
                        else: acts.append(dict(family='hv_real', account=n, action='propose_pause', done=False, text=v['why']))
            if v.get('verdict') == 'מועמד לקידום' and v.get('route') == 'experiment':
                # 9.9.13: a factory idea the loop itself found ahead of V7. Its route is the small-money experiment: a separate
                # sub-account and its own phrase, so here it is only ever a proposal.
                if not any(d.get('family') == f and d.get('action') == 'propose_experiment' and d.get('day') == day for d in self.st['decisions'][-40:]):
                    acts.append(dict(family=f, action='propose_experiment', done=False, day=day, text=f"{v['label']}: {v['why']} · מועמד לניסוי בכסף קטן (דף המפעל, בתת-חשבון נפרד ובמשפט שלו)"))
            if f == 'hv_shadow' and v.get('route') == 'harvest' and self.level() >= 2 and 'harvest' in E.get('allowed', []):
                for n, b in (bots or {}).items():
                    h = (b.st.get('harvest') or {}); mode = h.get('mode')
                    if C['respect_user'] and v.get('verdict') == 'מועמד לקידום' and (mode in ('off', None) or (mode == 'paused' and n not in self.st.get('loop_paused', {}))):
                        acts.append(dict(family='hv_shadow', account=n, action='left_as_user_set', done=False,
                                         text=f"{v['why']} · המסלול {'כבוי' if mode in ('off', None) else 'מושהה'} אצלך: הלולאה לא מחזירה אותו (רק אתה)")); continue
                    try: alloc += self._ladder(f, v, n, b, h, bots, alloc, breach, lim, day, acts)
                    except Exception as e: acts.append(dict(family='hv_shadow', account=n, action='ladder_error', done=False, text=f'{type(e).__name__}: {str(e)[:120]}'))
                continue
            if v.get('verdict') == 'מועמד לקידום' and v.get('route') == 'harvest':
                for n, b in (bots or {}).items():
                    h = (b.st.get('harvest') or {}); mode = h.get('mode')
                    if C['respect_user'] and (mode in ('off', None) or (mode == 'paused' and n not in self.st.get('loop_paused', {}))):
                        acts.append(dict(family='hv_shadow', account=n, action='left_as_user_set', done=False,
                                         text=f"{v['why']} · המסלול {'כבוי' if mode in ('off', None) else 'מושהה'} אצלך: הלולאה לא מחזירה אותו (רק אתה)")); continue
                    if mode not in ('off', 'shadow', 'paused'): continue
                    if breach:
                        acts.append(dict(family='hv_shadow', account=n, action='blocked_limits', done=False, text=f"{v['why']} · חסום: {lim.get('why')}")); continue
                    can = E.get('on') and 'harvest' in E.get('allowed', []) and h.get('confirmed'); bud = self._budget(bots, alloc)
                    if not C['promote_phrase']:
                        if can and bud >= 10:
                            r = self._raise(b, v['why'], 1, mode='real', budget=bud); acts.append(dict(family='hv_shadow', account=n, action='promoted', budget=bud, done=bool(r.get('ok')), text=v['why'])); alloc += bud if r.get('ok') else 0.
                            if r.get('ok'): self.st.get('loop_paused', {}).pop(n, None)
                        else:
                            acts.append(dict(family='hv_shadow', account=n, action='propose_promote', done=False,
                                             text=v['why'] + ('' if h.get('confirmed') else ' (המסלול עוד לא אושר אצלך במשפט שלו)') + (' (אין יתרה פנויה במעטפת)' if can and bud < 10 else '')))
                        continue
                    rc_ = None
                    if self.cfg['registry_check'] and self.route_check is not None:
                        try: rc_ = self.route_check('harvest') or {}
                        except Exception: rc_ = dict(ok=False, why='בדיקת המבחן נכשלה')
                    if rc_ is not None and not rc_.get('ok'):
                        # 9.9.8: no proposal the user cannot accept (the route's own test does not hold today, or cannot be computed)
                        acts.append(dict(family='hv_shadow', account=n, action='blocked_test', done=False, text=f"{v['why']} · לא מוצע: מבחן המסלול לא מחזיק היום ({rc_.get('why') or 'לא ניתן לחשב'})")); continue
                    if any(x.get('state') == 'waiting' and x.get('account') == n for x in self.st['pending'].values()): continue      # one waiting proposal per account
                    if E.get('on') and 'harvest' in E.get('allowed', []) and bud >= 10:
                        pid = f"hv_{n}_{day}"
                        if pid not in self.st['pending']:
                            self.st['pending'][pid] = dict(id=pid, family='hv_shadow', route='harvest', account=n, budget=round(bud, 2), why=v['why'], day=day, state='waiting',
                                                           t=time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock())))
                        alloc += bud
                        acts.append(dict(family='hv_shadow', account=n, action='pending_promote', budget=round(bud, 2), done=False, id=pid,
                                         text=v['why'] + f' · ממתין לאישורך: הקלד שוב את משפט הקציר (או משפט המעטפת) כדי להעביר {bud:.0f}$ לכסף אמיתי'))
                    else:
                        acts.append(dict(family='hv_shadow', account=n, action='propose_promote', done=False,
                                         text=v['why'] + ('' if h.get('confirmed') else ' (המסלול עוד לא אושר אצלך במשפט שלו)') + (' (אין יתרה פנויה במעטפת)' if E.get('on') and bud < 10 else '')))
        with self.lock:
            for a in acts: a['t'] = time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock())); self.st['decisions'].append(a)
            self._expire()
            self.st['decisions'] = self.st['decisions'][-300:]; self.st['misses'] = self.st['misses'][-200:]; self.st['last_week'] = day; self.save()
        for a in acts:
            if a.get('done'): self.notify(f"מעגל סגור: {a['family']} {a['action']} ({a.get('account', '')}): {a['text']}")
            elif a.get('action') == 'pending_promote': self.notify(f"מעגל סגור: הצעה ממתינה לאישורך ({a.get('account', '')}): {a['text']}")
        return acts

    def _expire(self):
        now = self.clock(); keep = {}
        for k, p in (self.st.get('pending') or {}).items():
            try: age = (pd.Timestamp(now, unit='s') - pd.Timestamp(p.get('day') or p.get('t'))).days
            except Exception: age = 0
            if p.get('state') == 'waiting' and age > self.rules.get('pending_days', 14): p['state'] = 'expired'
            if p.get('state') == 'waiting' or age <= 60: keep[k] = p
        self.st['pending'] = keep

    def accept(self, pid, confirm, bots, owner=False, still=None):
        """9.9.3 (K3): the user accepts a pending promotion by typing the harvest phrase (or the envelope phrase) again. Re-checked now:
        the envelope, its limits, the route's test recomputed on today's data, the budget left under total_usd."""
        with self.lock:
            p = (self.st.get('pending') or {}).get(str(pid))
            if not p or p.get('state') != 'waiting': return dict(ok=False, error='אין הצעה ממתינה כזו (או שפג תוקפה)')
            try: import livebot as _LB; hvp = _LB.HV_CONFIRM
            except Exception: hvp = None
            c = confirm.strip() if isinstance(confirm, str) else confirm
            if not (_consent('route_accept', c) or (hvp and c == hvp)): return dict(ok=False, error=_consent_err('route_accept'), need_confirm=hvp or ENV_CONFIRM)
            E = self.st['envelope']
            if not (E.get('on') and p.get('route') in E.get('allowed', [])): return dict(ok=False, error='המעטפת כבויה או שהמסלול לא בתוכה')
            vd_ = ((self.st.get('verdicts') or {}).get(p.get('family')) or {}).get('verdict')
            if vd_ is not None and vd_ != 'מועמד לקידום':          # 9.9.8: the verdict of today, not of the day it was proposed
                return dict(ok=False, error=f'פסק הדין של המשפחה היום הוא "{vd_}", לא "מועמד לקידום": ההצעה כבר לא בתוקף')
            lim = ((self.st.get('verdicts') or {}).get('hv_real') or {}).get('limits') or {}
            if self.cfg['limits'] and lim.get('breach'): return dict(ok=False, error='גבול המעטפת: ' + str(lim.get('why')))
            if self.cfg['registry_check']:
                if self.route_check is None: return dict(ok=False, error='אין בדיקה מחדש של מבחן המסלול: אי אפשר לקדם בלי לחשב אותו על הנתונים של היום')
                try: rc = self.route_check(p.get('route')) or {}
                except Exception as e: rc = dict(ok=False, why=f'{type(e).__name__}: {e}'[:120])
                if not rc.get('ok'): p['last_refusal'] = rc.get('why'); self.save(); return dict(ok=False, error='מבחן המסלול לא מחזיק על הנתונים של היום: ' + str(rc.get('why') or ''))
            b = (bots or {}).get(p.get('account'))
            if b is None: return dict(ok=False, error='החשבון לא פעיל')
            h = b.st.get('harvest') or {}
            if h.get('mode') == 'real': p['state'] = 'done'; self.save(); return dict(ok=False, error='המסלול כבר בכסף אמיתי')
            bud = min(float(p.get('budget') or 0), self._budget(bots))
            if bud < 10: return dict(ok=False, error='לא נשארה יתרה במעטפת (total_usd חל על כל החשבונות יחד)')
            # V0.11 stage 2 (S2E): owner=True: from the list of proposals, after the 24 hours; only then may it bring back a harvest he had moved to shadow
            kw_ = dict(mode='real', budget=bud, confirm=c if c not in (None, '', ENV_CONFIRM) else None)
            if still is not None:          # V0.11 last checks (S2E-E1): the route's test above takes time: a click that ended his approval meanwhile stays the last word (asked under the account's lock)
                with b.lock: r = b.hv_owner_real(**kw_) if still() else dict(ok=False, code='gone', error='הבקשה בוטלה בינתיים')
                if r.get('code') == 'gone': return r
            else: r = b.hv_owner_real(**kw_) if owner and hasattr(b, 'hv_owner_real') else b.set_harvest(**kw_)     # V0.03: the harvest phrase, or the user's click on this route
            ts = time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock()))
            self.st['decisions'].append(dict(t=ts, family=p.get('family'), account=p.get('account'), action='promoted' if r.get('ok') else 'promote_failed', budget=bud, done=bool(r.get('ok')),
                                             text=('אישרת: ' + p.get('why', '')) if r.get('ok') else str(r.get('error'))))
            if r.get('ok'): p['state'] = 'accepted'; p['accepted_at'] = ts; p['budget'] = bud; self.st.get('loop_paused', {}).pop(p.get('account'), None)
            self.save()
        if r.get('ok'): self.notify(f"מעגל סגור: אישרת קידום של קציר הטווח לכסף אמיתי ({p.get('account')}), {bud:.0f}$")
        return dict(r, budget=bud)

    def reject(self, pid):
        with self.lock:
            p = (self.st.get('pending') or {}).get(str(pid))
            if not p or p.get('state') != 'waiting': return dict(ok=False, error='אין הצעה ממתינה כזו')
            p['state'] = 'rejected'; p['rejected_at'] = time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock())); self.save(); return dict(ok=True)

    def set_envelope(self, on, total_usd=0., per_family_usd=0., max_day_loss_usd=0., max_dd_pct=20., allowed=(), confirm=None):
        with self.lock:
            if on and not _consent('envelope', confirm): return dict(ok=False, error=_consent_err('envelope'))
            ok_f = [a for a in (allowed or []) if a in ('harvest', 'margin')]      # 9.9.19: margin (the short of V7) may be put inside the envelope
            if on and not ok_f: return dict(ok=False, error='בחר לפחות מסלול אחד (קציר טווח או מרג\'ין)')
            if on and not (float(total_usd) >= 10 and float(per_family_usd) >= 10): return dict(ok=False, error='סכום כולל וסכום למסלול: לפחות 10 דולר')
            if not on: self.st.setdefault('autonomy', {}).update(level=0, confirmed_at=None)      # 9.9.13: no envelope, no ladder
            self.st['envelope'] = dict(on=bool(on), total_usd=float(total_usd or 0), per_family_usd=min(float(per_family_usd or 0), float(total_usd or 0)),
                                       max_day_loss_usd=float(max_day_loss_usd or 0), max_dd_pct=float(max_dd_pct or 20), allowed=ok_f if on else [],
                                       confirmed_at=time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock())) if on else None)
            self.st['decisions'].append(dict(t=time.strftime('%Y-%m-%d %H:%M', time.localtime(self.clock())), family='envelope', action='on' if on else 'off', done=True,
                                             text=f"מעטפת: {self.st['envelope']['total_usd']:.0f}$ כולל, {self.st['envelope']['per_family_usd']:.0f}$ למסלול" if on else 'מעטפת כבויה'))
            self.save(); return dict(ok=True, envelope=self.st['envelope'])

    def view(self):
        with self.lock:
            fams = []
            for f, L in self.st['ledger'].items():
                meta = self.meta(f, dict(label=f)); s = self.series(f)
                fams.append(dict(key=f, label=meta.get('label', f), days=len(L), first=L[0][0] if L else None, idx=[[x[0], round(x[1] / L[0][1] * 100, 3)] for x in L[-400:]] if L else [],
                                 verdict=(self.st['verdicts'].get(f) or {}).get('verdict'), why=(self.st['verdicts'].get(f) or {}).get('why'), test=meta.get('test'),
                                 degraded=(self.st['verdicts'].get(f) or {}).get('degraded'), start=(self.st['verdicts'].get(f) or {}).get('start'), interim=(self.st['verdicts'].get(f) or {}).get('interim'),
                                 m7=self.measure(s, 7), m28=self.measure(s, 28)))
            pend = sorted((self.st.get('pending') or {}).values(), key=lambda p: p.get('t') or '', reverse=True)[:20]
            return dict(families=fams, verdicts=self.st['verdicts'], decisions=self.st['decisions'][-60:][::-1], misses=self.st['misses'][-40:][::-1],
                        envelope=self.st['envelope'], rules=self.rules, autonomy=dict(self.st.get('autonomy') or {}, now=self.level(), phrase=AUTO_CONFIRM, ladder=LADDER), last_day=self.st['last_day'], last_week=self.st['last_week'], confirm_phrase=ENV_CONFIRM,
                        pending=pend, safety=self.cfg, limits=((self.st.get('verdicts') or {}).get('hv_real') or {}).get('limits'),
                        authority=dict(self.st.get('authority') or {}, actions=((self.st.get('authority') or {}).get('actions') or [])[-10:][::-1]),     # V0.02
                        committed_note='total_usd חל על כל החשבונות יחד' if self.cfg['total_cap'] else 'total_usd לכל חשבון (9.9.2)')
