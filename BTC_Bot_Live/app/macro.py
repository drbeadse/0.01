#!/usr/bin/env python3
"""7.6: US macro event calendar for the live lab and the explanations.
Fed rate decisions (FOMC statements, 14:00 New York time) and CPI releases (08:30 New York time), 2016-2026.
Sources: Federal Reserve historical pages (2016-2020), borisjoffe/FOMC-dates.js (2021-2024), fedratecalc.com (2025-2026),
BLS CPI news-release archive file names (2016-2026). Later dates are added by the collector from fedratecalc.com when reachable
(data/collect/macro_extra.json); a date that is not in either list is never guessed."""
import json, os
from zoneinfo import ZoneInfo
import pandas as pd

NY = ZoneInfo('America/New_York')
FOMC = '''2016-01-27 2016-03-16 2016-04-27 2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14
2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01 2017-12-13
2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19
2019-01-30 2019-03-20 2019-05-01 2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11
2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09
2027-01-27 2027-03-17 2027-04-28 2027-06-09 2027-07-28 2027-09-15 2027-10-27 2027-12-08'''.split()   # 9.9: the one list (events.py reads it); 2027 is tentative
FOMC_UNSCHEDULED = ['2020-03-03 10:00', '2020-03-15 17:00']
CPI = '''2016-02-19 2016-03-16 2016-04-14 2016-05-17 2016-06-16 2016-07-15 2016-08-16 2016-09-16 2016-10-18 2016-11-17 2016-12-15
2017-01-18 2017-02-15 2017-03-15 2017-04-14 2017-05-12 2017-06-14 2017-07-14 2017-08-11 2017-09-14 2017-10-13 2017-11-15 2017-12-13
2018-01-12 2018-02-14 2018-03-13 2018-04-11 2018-05-10 2018-06-12 2018-07-12 2018-08-10 2018-09-13 2018-10-11 2018-11-14 2018-12-12
2019-01-11 2019-02-13 2019-03-12 2019-04-10 2019-05-10 2019-06-12 2019-07-11 2019-08-13 2019-09-12 2019-10-10 2019-11-13 2019-12-11
2020-01-14 2020-02-13 2020-03-11 2020-04-10 2020-05-12 2020-06-10 2020-07-14 2020-08-12 2020-09-11 2020-10-13 2020-11-12 2020-12-10
2021-01-13 2021-02-10 2021-03-10 2021-04-13 2021-05-12 2021-06-10 2021-07-13 2021-08-11 2021-09-14 2021-10-13 2021-11-10 2021-12-10
2022-01-12 2022-02-10 2022-03-10 2022-04-12 2022-05-11 2022-06-10 2022-07-13 2022-08-10 2022-09-13 2022-10-13 2022-11-10 2022-12-13
2023-01-12 2023-02-14 2023-03-14 2023-04-12 2023-05-10 2023-06-13 2023-07-12 2023-08-10 2023-09-13 2023-10-12 2023-11-14 2023-12-12
2024-01-11 2024-02-13 2024-03-12 2024-04-10 2024-05-15 2024-06-12 2024-07-11 2024-08-14 2024-09-11 2024-10-10 2024-11-13 2024-12-11
2025-01-15 2025-02-12 2025-03-12 2025-04-10 2025-05-13 2025-06-11 2025-07-15 2025-08-12 2025-09-11 2025-10-24 2025-12-18
2026-01-13 2026-02-13 2026-03-11 2026-04-10 2026-05-12 2026-06-10 2026-07-14 2026-08-12 2026-09-11 2026-10-14 2026-11-10 2026-12-10'''.split()
KIND_HE = {'FOMC': 'החלטת ריבית בארה"ב', 'CPI': 'מדד מחירים לצרכן בארה"ב (CPI)'}


def _extra(home):
    try: return json.load(open(f'{home}/data/collect/macro_extra.json', encoding='utf-8'))
    except Exception: return {}


def events(home=None):
    """{'FOMC': [UTC timestamps], 'CPI': [...]}, sorted, built-in dates plus any later dates the collector fetched."""
    ex = _extra(home) if home else {}
    f = sorted(set(FOMC) | set(ex.get('FOMC') or [])); c = sorted(set(CPI) | set(ex.get('CPI') or []))
    out = {'FOMC': [pd.Timestamp(f'{d} 14:00', tz=NY).tz_convert('UTC') for d in f] + [pd.Timestamp(d, tz=NY).tz_convert('UTC') for d in FOMC_UNSCHEDULED],
           'CPI': [pd.Timestamp(f'{d} 08:30', tz=NY).tz_convert('UTC') for d in c]}
    return {k: sorted(v) for k, v in out.items()}


def last_known(home=None):
    ev = events(home); return {k: str(max(v))[:16] for k, v in ev.items()}


def upcoming(home=None, now=None, days=14):
    now = now or pd.Timestamp.now(tz='UTC'); out = []
    for k, v in events(home).items():
        for t in v:
            if now - pd.Timedelta(hours=24) <= t <= now + pd.Timedelta(days=days): out.append(dict(kind=k, name=KIND_HE[k], t=str(t)[:16], in_hours=round((t - now).total_seconds() / 3600, 1)))
    return sorted(out, key=lambda r: r['t'])


FRC = 'https://fedratecalc.com/data/files/'


def frc_urls(now=None):
    """Candidate file names on fedratecalc.com (open data, CC BY 4.0): the meeting list for this year and the next, and the release calendar."""
    y = (now or pd.Timestamp.now(tz='UTC')).year
    return dict(fomc=[f'{FRC}fomc-meetings-{y}-{y + 1}.csv', f'{FRC}fomc-meetings-{y - 1}-{y}.csv', f'{FRC}fomc-meetings-{y + 1}-{y + 2}.csv'],
                release=[f'{FRC}us-economic-release-calendar-{y}.csv', f'{FRC}us-economic-release-calendar-{y + 1}.csv'])


def parse_fedratecalc(fomc_csv=None, release_csv=None):
    """Dates from the fedratecalc CSV files: meeting_end_date of the meeting list, and release_date of rows whose release_type is cpi
    (or fomc) in the release calendar. Tolerates other column names (decision_date, kind/type/series, date). Tentative meetings are kept:
    the Fed publishes them a year ahead and changes are rare; a changed date is replaced at the next fetch."""
    out = {'FOMC': [], 'CPI': []}
    import io
    def dates(v):
        r = set()
        for x in v:
            x = str(x).strip()[:10]
            try: pd.Timestamp(x); r.add(x) if len(x) == 10 and x[4] == '-' else None
            except Exception: pass
        return r
    if fomc_csv:
        d = pd.read_csv(io.StringIO(fomc_csv)); cols = {c.lower().strip(): c for c in d.columns}
        col = next((cols[c] for c in ('meeting_end_date', 'decision_date', 'end_date', 'date') if c in cols), None)
        if col: out['FOMC'] = sorted(dates(d[col].dropna()))
    if release_csv:
        d = pd.read_csv(io.StringIO(release_csv)); cols = {c.lower().strip(): c for c in d.columns}
        kc = next((cols[c] for c in ('release_type', 'kind', 'series', 'type', 'code') if c in cols), None); dc = next((cols[c] for c in ('release_date', 'date') if c in cols), None)
        if kc and dc:
            kk = d[kc].astype(str).str.lower().str.strip()
            out['CPI'] = sorted(dates(d.loc[kk == 'cpi', dc].dropna()))
            out['FOMC'] = sorted(set(out['FOMC']) | dates(d.loc[kk == 'fomc', dc].dropna()))
    return out


def merge_extra(home, got):
    """Adds fetched dates to data/collect/macro_extra.json (never removes built-in dates). Returns the number of new dates."""
    p = f'{home}/data/collect/macro_extra.json'; ex = _extra(home); n = 0
    for k in ('FOMC', 'CPI'):
        have = set(ex.get(k) or []); base = set(FOMC if k == 'FOMC' else CPI); new = set(got.get(k) or []) - have - base
        n += len(new); ex[k] = sorted(have | new)
    ex['fetched'] = pd.Timestamp.now(tz='UTC').isoformat()[:19]
    os.makedirs(os.path.dirname(p), exist_ok=True); json.dump(ex, open(p + '.tmp', 'w', encoding='utf-8')); os.replace(p + '.tmp', p)
    return n


def near(t, home=None, before_h=24., after_h=24., kinds=('FOMC', 'CPI'), ev=None):
    """The nearest event within [t - after_h, t + before_h]: dict(kind, t, hours) with hours < 0 after the event. None if no event is near.
    A strategy that trades only away from events asks near(now) is None."""
    t = pd.Timestamp(t); t = t.tz_localize('UTC') if t.tzinfo is None else t.tz_convert('UTC'); ev = ev or events(home); best = None
    for k in kinds:
        for x in ev.get(k, []):
            h = (x - t).total_seconds() / 3600
            if -after_h <= h <= before_h and (best is None or abs(h) < abs(best['hours'])): best = dict(kind=k, name=KIND_HE[k], t=str(x)[:16], hours=round(h, 2))
    return best


def mask(index, home=None, before_h=24., after_h=24., kinds=('FOMC', 'CPI')):
    """Boolean numpy array over a DatetimeIndex (UTC): True where the time is within the window around an event."""
    import numpy as np
    idx = pd.DatetimeIndex(index); idx = idx.tz_localize('UTC') if idx.tz is None else idx.tz_convert('UTC'); out = np.zeros(len(idx), bool); ev = events(home)
    for k in kinds:                                   # searchsorted on the index itself: the time unit may be ns or us (pandas 3)
        for x in ev.get(k, []):
            a = idx.searchsorted(x - pd.Timedelta(hours=before_h)); b = idx.searchsorted(x + pd.Timedelta(hours=after_h), side='right'); out[a:b] = True
    return out
