#!/usr/bin/env python3
"""9.9.22: what was known then. Once a day the last values of every series that is not the price are written as they are on that day
(data/pit/DAY.json). When a source later corrects an old value, the copy of the day stays, and the correction is counted. A replay
of the past that uses today's files sees the corrected values; this record is what will let a later replay use the values of the day."""
import json, os, time
import numpy as np, pandas as pd

KEEP = 45


def snapshot(home, series, day=None, clock=time.time):
    d = f'{home}/data/pit'; os.makedirs(d, exist_ok=True); day = day or time.strftime('%Y-%m-%d', time.gmtime(clock())); p = f'{d}/{day}.json'
    if os.path.exists(p): return False
    out = {}
    for k, s in (series or {}).items():
        try:
            s = pd.Series(s).dropna().tail(KEEP); out[k] = {str(pd.Timestamp(i).date()): float(v) for i, v in s.items() if np.isfinite(v)}
        except Exception: continue
    json.dump(dict(day=day, t=int(clock()), series=out), open(p + '.tmp', 'w', encoding='utf-8')); os.replace(p + '.tmp', p); return True


def revisions(home, tol=1e-6):
    """per series: how many values of an older day's copy differ from the newest copy, and by how much"""
    d = f'{home}/data/pit'; fs = sorted(f for f in os.listdir(d) if f.endswith('.json')) if os.path.isdir(d) else []
    if len(fs) < 2: return dict(days=len(fs), series=[], note='צריך לפחות שני ימים של רישום כדי למצוא תיקונים')
    new = json.load(open(f'{d}/{fs[-1]}', encoding='utf-8'))['series']; out = {}
    for f in fs[:-1][-60:]:
        old = json.load(open(f'{d}/{f}', encoding='utf-8'))['series']
        for k, vals in old.items():
            o = out.setdefault(k, dict(series=k, compared=0, revised=0, worst_pct=0., last_day=None))
            for dt, v in vals.items():
                if dt not in new.get(k, {}): continue
                o['compared'] += 1; n = new[k][dt]; ch = abs(n - v) / (abs(v) + 1e-12)
                if ch > tol: o['revised'] += 1; o['worst_pct'] = round(max(o['worst_pct'], ch * 100), 4); o['last_day'] = dt
    return dict(days=len(fs), first=fs[0][:10], last=fs[-1][:10], series=sorted(out.values(), key=lambda x: -x['revised']),
                note='סדרה עם תיקונים: ההרצה על העבר רואה אותה טוב יותר ממה שנראתה בזמן אמת.')
