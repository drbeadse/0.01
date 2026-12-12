"""9.2: the event calendar and the volatility clock. What is known in advance about WHEN the price moves more, measured in research_9.2
(R23, mean absolute hourly move from 2022 against all other hours):
    weekend (Saturday, Sunday UTC)                  x0.60   t -40
    the US cash open (13:00-15:00 UTC, weekdays)    x1.77   t 20.6
    a Fed rate decision (18:00-20:00 UTC that day)  x2.79   t 5.5 (78 hours)
    the hour after a funding time, the monthly expiry day, the first and last day of a month: no measurable effect (x0.97 to x1.02).
This says how MUCH the price tends to move, never which way. It feeds the plan page, the AI brain's digest and the map of the future's
reading; the day's levels use the type of day through fwdplan.calibrate_day (test R25b). The Fed dates are typed in from the Federal
Reserve's published calendar (2027 is tentative) and covered by a test. The user can add events of their own; those carry no multiplier.
Nothing here trades."""
import json, os, time
import numpy as np, pandas as pd

import macro as _MAC                                                     # 9.9 (board rec 10): one calendar; the dates live in macro.py only
FED = tuple(d for d in _MAC.FOMC if d >= '2022-01-01')
FED_TENTATIVE_FROM = '2027-01-01'
KINDS = {
    'fed': dict(name='החלטת ריבית של הפדרל ריזרב', mult=2.79, t=5.5, note='נמדד על 78 שעות מ-2022: התנועה השעתית גדולה פי 2.79'),
    'us_open': dict(name='פתיחת המסחר בוול סטריט', mult=1.77, t=20.6, note='13:00 עד 15:00 UTC בימי חול: פי 1.77'),
    'weekend': dict(name='סוף שבוע', mult=.60, t=-40., note='שבת וראשון (UTC): התנועה השעתית 0.60 משאר הימים'),
    'expiry': dict(name='פקיעה חודשית של אופציות וחוזים', mult=None, t=.4, note='נבדק: בלי השפעה מדידה (פי 1.01)'),
    'funding': dict(name='שעת מימון של חוזים', mult=None, t=1.1, note='נבדק: בלי השפעה מדידה (פי 1.02)'),
    'month_edge': dict(name='היום הראשון או האחרון בחודש', mult=None, t=-1.5, note='נבדק: בלי השפעה מדידה (פי 0.97)'),
    'user': dict(name='אירוע שהוספת', mult=None, t=None, note='בלי מדידה: נרשם כדי שהתוכנית והמוח יראו אותו'),
}


def us_dst(day):
    """True on days when the US is on daylight saving time (second Sunday of March to the first Sunday of November)."""
    d = pd.Timestamp(day).normalize().tz_localize(None); y = d.year
    mar = pd.Timestamp(year=y, month=3, day=1); a = mar + pd.Timedelta(days=(6 - mar.dayofweek) % 7 + 7)
    nov = pd.Timestamp(year=y, month=11, day=1); b = nov + pd.Timedelta(days=(6 - nov.dayofweek) % 7)
    return a <= d < b


def fed_time(day): return pd.Timestamp(day, tz='UTC') + pd.Timedelta(hours=18 if us_dst(day) else 19)


def is_fed_day(day): return str(pd.Timestamp(day))[:10] in FED


def last_friday(year, month):
    d = pd.Timestamp(year=year, month=month, day=1, tz='UTC') + pd.offsets.MonthEnd(0)
    return (d - pd.Timedelta(days=(d.dayofweek - 4) % 7)).normalize()


def now(ts=None):
    """The measured kinds of hour that hold right now, and the multiplier of the hourly move (the largest effect that is active)."""
    t = pd.Timestamp(ts if ts is not None else time.time(), unit='s', tz='UTC') if not isinstance(ts, pd.Timestamp) else ts
    act = []; day = str(t)[:10]
    if is_fed_day(day) and t.hour in (18, 19): act.append('fed')
    if t.dayofweek < 5 and t.hour in (13, 14): act.append('us_open')
    if t.dayofweek >= 5: act.append('weekend')
    mult = KINDS['fed']['mult'] if 'fed' in act else KINDS['us_open']['mult'] if 'us_open' in act else KINDS['weekend']['mult'] if 'weekend' in act else 1.
    return dict(t=str(t)[:16], active=[dict(kind=k, name=KINDS[k]['name'], mult=KINDS[k]['mult']) for k in act], mult=mult, fed_day=is_fed_day(day),
                day_type='weekend' if t.dayofweek >= 5 else 'weekday')


def upcoming(ts=None, days=14, user=None):
    """What is ahead, sorted by time: Fed decisions (the next one always), the next US opens, the weekend, the monthly expiry, the month's
    edge, and the user's own events."""
    t = pd.Timestamp(ts if ts is not None else time.time(), unit='s', tz='UTC') if not isinstance(ts, pd.Timestamp) else ts
    end = t + pd.Timedelta(days=days); out = []
    def add(when, kind, extra=None, name=None):
        k = KINDS[kind]; out.append(dict(t=str(when)[:16], ts=int(when.timestamp()), kind=kind, name=name or k['name'], mult=k['mult'], note=k['note'], in_h=round((when - t).total_seconds() / 3600, 1), **(extra or {})))
    nxt = [d for d in FED if fed_time(d) > t]
    for i, d in enumerate(nxt):
        if i == 0 or fed_time(d) <= end: add(fed_time(d), 'fed', dict(tentative=d >= FED_TENTATIVE_FROM))
    d = t.normalize()
    for i in range(days + 1):
        x = d + pd.Timedelta(days=i)
        if x.dayofweek < 5:
            o = x + pd.Timedelta(hours=13, minutes=30) if us_dst(x) else x + pd.Timedelta(hours=14, minutes=30)
            if o > t and sum(1 for e in out if e['kind'] == 'us_open') < 3: add(o, 'us_open')
        if x.dayofweek == 5 and x + pd.Timedelta(days=2) > t and not any(e['kind'] == 'weekend' for e in out): add(max(x, t), 'weekend', dict(until=str(x + pd.Timedelta(days=2))[:16]))
        if (x.day == 1 or x.is_month_end) and x > t and not any(e['kind'] == 'month_edge' for e in out): add(x, 'month_edge')
    for m in range(3):
        y = t.year + (t.month - 1 + m) // 12; mo = (t.month - 1 + m) % 12 + 1; e = last_friday(y, mo) + pd.Timedelta(hours=8)
        if t < e <= end + pd.Timedelta(days=31): add(e, 'expiry'); break
    for u in (user or []):
        try: w = pd.Timestamp(u['t'], tz='UTC') if pd.Timestamp(u['t']).tzinfo is None else pd.Timestamp(u['t']).tz_convert('UTC')
        except Exception: continue
        if w > t - pd.Timedelta(hours=6): add(w, 'user', dict(id=u.get('id')), name=str(u.get('name') or '')[:120])
    return sorted(out, key=lambda e: e['ts'])


def clock(h, start='2022-01-01'):
    """The volatility clock from the bot's own hourly bars: for each weekday and hour (UTC), the mean absolute hourly move against the mean of
    all hours since `start`. Returns dict(grid[7][24], n[7][24], mean_pct)."""
    c = h.close[h.index >= pd.Timestamp(start, tz=h.index.tz)]; x = np.log(c).diff().abs().dropna()
    if len(x) < 24 * 60: return None
    g = x.groupby([x.index.dayofweek, x.index.hour]).agg(['mean', 'count']); mu = float(x.mean())
    grid = [[None] * 24 for _ in range(7)]; n = [[0] * 24 for _ in range(7)]
    for (dw, hr), r in g.iterrows(): grid[int(dw)][int(hr)] = round(float(r['mean'] / mu), 2); n[int(dw)][int(hr)] = int(r['count'])
    return dict(grid=grid, n=n, mean_pct=round(mu * 100, 3), since=start, hours=int(len(x)))


def clock_at(ck, ts=None):
    if not ck: return None
    t = pd.Timestamp(ts if ts is not None else time.time(), unit='s', tz='UTC') if not isinstance(ts, pd.Timestamp) else ts
    m = ck['grid'][t.dayofweek][t.hour]; return None if m is None else dict(mult=m, expected_move_pct=round(m * ck['mean_pct'], 3))


class UserEvents:
    """The user's own events (a date, a time in UTC, a name): kept in state/events_user.json."""
    def __init__(self, home):
        self.path = f'{home}/state/events_user.json'
        try: self.rows = json.load(open(self.path, encoding='utf-8'))
        except Exception: self.rows = []

    def save(self):
        open(self.path + '.tmp', 'w', encoding='utf-8').write(json.dumps(self.rows, ensure_ascii=False)); os.replace(self.path + '.tmp', self.path)

    def add(self, t, name):
        name = str(name or '').strip()[:120]
        try: w = pd.Timestamp(str(t).strip())
        except Exception: return dict(ok=False, error='תאריך לא תקין (למשל 2026-12-09 19:00)')
        if not name: return dict(ok=False, error='חסר שם לאירוע')
        if pd.isna(w): return dict(ok=False, error='תאריך לא תקין')
        self.rows = (self.rows + [dict(id=f'u{int(time.time() * 1000)}', t=str(w.tz_localize(None) if w.tzinfo is None else w.tz_convert('UTC').tz_localize(None))[:16], name=name)])[-50:]; self.save(); return dict(ok=True)

    def drop(self, id_):
        n = len(self.rows); self.rows = [r for r in self.rows if r.get('id') != id_]; self.save(); return dict(ok=len(self.rows) < n)


def view(h=None, user=None, ts=None, fed_levels=None):
    ck = clock(h) if h is not None and len(h) else None
    return dict(now=now(ts), upcoming=upcoming(ts, 14, user), kinds=KINDS, clock=ck, clock_now=clock_at(ck, ts), fed_levels=fed_levels, user=user or [],
                source='R23 (research_9.2): התנועה השעתית הממוצעת מ-2022 בשעות האירוע מול כל שאר השעות. כמה המחיר זז, לא לאן.')
