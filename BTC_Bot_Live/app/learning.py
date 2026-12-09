"""9.9: the learning loop (capability ז). Board items: rec 16 (an automatic debrief for every big loss or miss: what it knew, what it
expected, what happened, what changes because of it), rec 19 (a daily gap and a weekly report: targets against reality, and the one
change that would have added the most), rec 52 (each family's gap against the core split into direction, cost and timing), rec 55 (the
AI brain's own errors: every decision it made, what it expected and what happened), and the map's "decay detection: a model that weakens
is re-tested or retired" (a CUSUM of each sleeve's live daily result against what its test promised).
Everything is written to data/learning/ and shown on the "learning" page. Nothing here trades; a decay alarm sends the sleeve's idea back to
the research factory (factory.trigger) and shows on the page."""
import json, math, os, time
import numpy as np, pandas as pd


def _jl(path):
    out = []
    if os.path.exists(path):
        for ln in open(path, encoding='utf-8'):
            try: out.append(json.loads(ln))
            except Exception: pass
    return out


def _ap(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f: f.write(json.dumps(row, ensure_ascii=False, default=str) + '\n')


# ---- rec 16: debrief
def debrief(day, close, exposure_pct, forecast=None, ranges=None, state=None, events=None, k=2.):
    """A record when the day's move was beyond k daily sigmas: with exposure it is a loss or a gain; without, a miss."""
    c = close.astype(float)
    if len(c) < 40: return None
    r = float(c.iloc[-1] / c.iloc[-2] - 1); sd = float(np.log(c).diff().iloc[-31:-1].std())
    if not sd or abs(r) < k * sd: return None
    x = (exposure_pct or 0) / 100; pnl = x * r
    kind = 'הפסד גדול' if pnl < -k * sd * .5 else 'רווח גדול' if pnl > k * sd * .5 else ('החמצה' if x < .25 and r > 0 else 'נמנע' if x < .25 else 'תנועה גדולה')
    fc = (forecast or {}).get('p_up'); expected = (f'התחזית ליום: {fc:.1f}% למעלה' if fc is not None else 'אין תחזית') + (f"; הטווח של היום: {ranges}" if ranges else '')
    rr = c.pct_change().iloc[-366:-1].abs(); freq = round(float((rr >= abs(r)).mean()) * 100, 1)
    changes = (f'כלום במסחר: תנועה כזו הייתה ב-{freq}% מהימים בשנה האחרונה, ו-V7 לא מגיב לתנועה של יום אחד.' if kind in ('תנועה גדולה', 'החמצה', 'נמנע')
               else 'כלום במסחר; הוא נכנס למנוע הטעויות ולבדיקת הכיול, ושינוי יגיע רק ממבחן שנכתב מראש.')
    return dict(day=day, kind=kind, move_pct=round(r * 100, 2), sigma_pct=round(sd * 100, 2), sigmas=round(r / sd, 1), exposure_pct=exposure_pct, account_effect_pct=round(pnl * 100, 2),
                knew=dict(state=state, events=events, exposure_pct=exposure_pct), expected=expected, happened=f'המחיר זז {r * 100:+.2f}% ({r / sd:+.1f} סטיות)', changes=changes)


# ---- rec 52: a family's gap against the core
def split_gap(core_val, fam_val, core_exp, fam_exp, close, fees_core=0., fees_fam=0.):
    """The gap in points of the start (family minus core), split three ways:
    direction = what the different exposure IN DOLLARS earned on each day's close-to-close move: sum of (exposure x value so far / start)
                of the family minus the same of the core, times the move (so the compounding of earlier differences is direction, not timing);
    cost      = the fee difference (fees as a fraction of the start);
    timing    = what is left: fills inside the day at other prices than the close, and anything the daily exposures do not show.
    With daily-close books and no fees the timing is zero by construction (the package test checks it)."""
    ix = core_val.index.intersection(fam_val.index).intersection(close.index)
    if len(ix) < 10: return None
    r = close.reindex(ix).pct_change().fillna(0.); ce = core_exp.reindex(ix).ffill().fillna(0) / 100; fe = fam_exp.reindex(ix).ffill().fillna(0) / 100
    F = fam_val.reindex(ix).astype(float); C = core_val.reindex(ix).astype(float); F = F / F.iloc[0]; C = C / C.iloc[0]
    total = float(F.iloc[-1] - C.iloc[-1]) * 100
    direction = float(((fe.shift(1) * F.shift(1) - ce.shift(1) * C.shift(1)).fillna(0) * r).sum()) * 100; cost = (fees_core - fees_fam) * 100
    return dict(days=len(ix), total_pts=round(total, 2), direction_pts=round(direction, 2), cost_pts=round(cost, 2), timing_pts=round(total - direction - cost, 2))


# ---- the map: decay detection (CUSUM)
def cusum(daily_excess, mu0=0., k_sd=.5, h_sd=5., recent=30):
    """One-sided CUSUM for a fall of the mean daily excess below mu0 (k 0.5 sigma, h 5 sigmas). Alarm when the sum crossed h within the
    last `recent` days (not only when it is above h on the last day: a fall that crossed and eased back is still a fall to look at).
    Measured on simulated noise with no change (365 days): about 29% of years have a crossing somewhere, about 3% in any 30-day window;
    a fall of 0.25 sigma a day is caught within 180 days 73% of the time (median 65 days). An alarm is a reason to look, not an order."""
    x = np.asarray([v for v in daily_excess if v == v], float)
    if len(x) < 20: return dict(n=len(x), alarm=False, s=0., max=0., h=h_sd, crossed_days_ago=None)
    sd = float(x.std(ddof=1)) or 1e-9; s = 0.; mx = 0.; last_cross = None
    for i, v in enumerate(x):
        s = max(0., s + (mu0 - v) / sd - k_sd); mx = max(mx, s)
        if s > h_sd: last_cross = i
    ago = None if last_cross is None else int(len(x) - 1 - last_cross)
    return dict(n=len(x), s=round(float(s), 2), max=round(float(mx), 2), h=h_sd, alarm=bool(ago is not None and ago < recent), crossed_days_ago=ago, mean_pct=round(float(x.mean()) * 100, 4))


# ---- 9.9.3 (audit v2 N8): the decay watch against what each sleeve's own test promised (not against holding), every day
# The promise is the test's mean daily log excess over its own benchmark, from the numbers in the registry (2022-01-01 .. the test's end).
PROMISES = {
    'v7': dict(bench='hold', mu0=math.log(3198. / 1582.) / 1772, source='V7 מ-2022 במחקר: 3,198 מול החזקה 1,582 (R1, R3)'),
    'hv_shadow': dict(bench=None, mu0=math.log(1245.37 / 1000.) / 1772, source='R3: השרוול +24.5% מ-2022 (מול מזומן)'),
    'v7m_half': dict(bench='v7', mu0=math.log(3370.9 / 3198.) / 1778, source='R6b: 3,371 מול 3,198 של הליבה מ-2022'),
}
SAFE = dict(vs_promise=True)


def decay_vs_promise(series, k_sd=.5, h_sd=5., min_days=25, promises=None):
    """series(f) -> the loop's daily value series of family f. For each family with a promise: the daily log excess over its benchmark
    (none = cash) and the one-sided CUSUM against the promised mean. Returns {family: cusum dict + bench, mu0, source}.
    With SAFE['vs_promise'] off: the 9.9.2 measure (excess over holding, mu0 = 0)."""
    out = {}
    for f, P in (promises or PROMISES).items():
        s = series(f)
        if s is None or len(s) < min_days: continue
        bk = P['bench'] if SAFE.get('vs_promise') else 'hold'; mu0 = P['mu0'] if SAFE.get('vs_promise') else 0.
        if bk:
            b = series(bk)
            if b is None or len(b) < min_days: continue
            ix = s.index.intersection(b.index); x = (np.log(s.reindex(ix).astype(float)).diff() - np.log(b.reindex(ix).astype(float)).diff()).dropna().values
        else: x = np.log(s.astype(float)).diff().dropna().values
        if len(x) < 20: continue
        c = cusum(x, mu0=mu0, k_sd=k_sd, h_sd=h_sd); c.update(bench=bk or 'cash', mu0_pct=round(mu0 * 100, 4), source=P['source'] if SAFE.get('vs_promise') else 'מול החזקה (9.9.2)')
        out[f] = c
    return out


# ---- rec 55: the AI brain's errors
def brain_errors(decisions):
    """decisions: the AI brain's records (t, exposure, expect, outcome). Direction calls against the outcome, and the size of the miss."""
    g = [d for d in decisions or [] if isinstance(d.get('outcome'), dict) and d.get('expect')]
    if not g: return dict(n=0)
    right = []; miss = []
    for d in g:
        e = d['expect'] if isinstance(d['expect'], dict) else {}; o = d['outcome']
        up_e = e.get('dir') or e.get('direction'); ret = o.get('ret_pct') if 'ret_pct' in o else o.get('ret', o.get('move_pct'))      # 9.9.8: the brain writes move_pct (no decision was ever counted)
        if up_e in ('up', 'down') and ret is not None: right.append((ret > 0) == (up_e == 'up'))
        if e.get('ret_pct') is not None and ret is not None: miss.append(abs(float(e['ret_pct']) - float(ret)))
    n = len(right); hit = sum(right)
    z = (hit - n / 2) / math.sqrt(n / 4) if n else None
    return dict(n=len(g), direction_n=n, right_pct=round(hit / n * 100, 1) if n else None, z_vs_coin=round(z, 2) if z is not None else None, mean_miss_pts=round(float(np.mean(miss)), 2) if miss else None,
                verdict=None if not n else ('טוב ממטבע' if z and z > 2 else 'לא טוב ממטבע' if n >= 30 else f'מוקדם: {n} החלטות'))


class Learning:
    def __init__(self, home, clock=time.time):
        self.dir = os.path.join(home, 'data', 'learning'); os.makedirs(self.dir, exist_ok=True); self.clock = clock

    def add_debrief(self, rec):
        if not rec: return False
        p = os.path.join(self.dir, 'debrief.jsonl')
        if any(r.get('day') == rec['day'] for r in _jl(p)): return False
        _ap(p, rec); return True

    def weekly(self, day, ctx):
        """ctx: line (excess over the basket line $), dd_pct, families (name -> week return %), core_week_pct, factory (tested, passed), f1, f2."""
        p = os.path.join(self.dir, 'weekly.jsonl'); wk = pd.Timestamp(day).strftime('%G-W%V')
        if any(r.get('week') == wk for r in _jl(p)): return None
        fam = ctx.get('families') or {}; core = ctx.get('core_week_pct')
        best = max(fam.items(), key=lambda kv: kv[1]) if fam else None
        one = (f"{best[0]}: {best[1] - core:+.2f} נקודות מול הליבה בשבוע הזה" if best and core is not None else None)
        rec = dict(week=wk, day=day, line_excess_usd=ctx.get('line'), dd_pct=ctx.get('dd_pct'), core_week_pct=core, best_family=best[0] if best else None, one_change=one,
                   one_change_note='שבוע אחד הוא רעש: שינוי בכסף רק ממבחן שנכתב מראש (R55 הראה שמעבר למנצח האחרון הפסיד)', factory=ctx.get('factory'), f1=ctx.get('f1'), f2=ctx.get('f2'),
                   targets=dict(above_line='מעל קו הסל' if (ctx.get('line') or 0) >= 0 else 'מתחת לקו הסל', dd='בתוך ‎-35%' if (ctx.get('dd_pct') or 0) > -35 else 'מעבר ל-‎-35%'))
        _ap(p, rec); return rec

    def view(self, extra=None):
        e = extra or {}
        # 9.9.18: everything the engine hands over reaches the page. Until 9.9.17 only six named keys were passed on, so every section added
        # since 9.9.9 (the liveness table, the board, the one decision, the research queue, the step plan, the fixed numbers) was computed,
        # saved, and never shown. Found in the user's export: the page's data had none of them.
        out = dict(e); out.update(ok=True, debrief=_jl(os.path.join(self.dir, 'debrief.jsonl'))[-30:][::-1], weekly=_jl(os.path.join(self.dir, 'weekly.jsonl'))[-12:][::-1])
        return out

    def digest(self):
        d = _jl(os.path.join(self.dir, 'debrief.jsonl'))[-5:]; w = _jl(os.path.join(self.dir, 'weekly.jsonl'))[-1:]
        return dict(debrief=[(x['day'], x['kind'], x['move_pct']) for x in d], last_week=w[0] if w else None)
