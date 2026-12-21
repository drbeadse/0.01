#!/usr/bin/env python3
"""Keeping the bot running and checking its own data:
- keep Windows awake while the bot runs (only while it runs; the screen may still turn off),
- a heartbeat every minute, uptime and gaps over 7 and 30 days,
- daily reconciliation: the frozen V7 command line run as a separate process on the official minute files, compared with the live ledger,
- options skew from the daily option snapshots, and a pre-registered crash-warning test once 90 days exist."""
import glob, gzip, json, os, re, subprocess, sys, time
import numpy as np, pandas as pd


def keep_awake():
    if sys.platform != 'win32': return False
    try:
        import ctypes
        ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
        return bool(ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED))
    except Exception:
        return False


def heartbeat(home):
    p = f'{home}/state/heartbeat.csv'; t = int(time.time()); t -= t % 60
    try:
        with open(p, 'a', encoding='utf-8') as f: f.write(f'{t}\n')
        if os.path.getsize(p) > 2e6:
            a = open(p, encoding='utf-8').read().splitlines()[-50000:]; open(p, 'w', encoding='utf-8').write('\n'.join(a) + '\n')
    except Exception:
        pass


# V0.11 stage 1 (FB-10, engine_safety.uptime_v2; the engine sets it): the uptime counts the distinct minutes that have a heartbeat, and every gap of
# 10 minutes or more is told by its cause: the engine was not running (a start of the engine ends the gap: closed, crashed, the computer off) or
# it ran and wrote no heartbeat (the computer slept, or the process was frozen). Off = stage 0.
SAFE = dict(uptime_v2=True)


def mark_start(home, now=None):
    """V0.11 stage 1 (FB-10): one line per start of the engine process (state/engine_starts.csv: epoch seconds), read by uptime() to tell why
    a gap happened. The engine passes its process start (STARTED), written before the heartbeat thread starts: the time mainloop reached
    after loading the history (minutes on a 4 GB PC) came after the new run's first beats and read a restart as a sleep. Never raises."""
    try:
        os.makedirs(f'{home}/state', exist_ok=True)
        with open(f'{home}/state/engine_starts.csv', 'a', encoding='utf-8') as f: f.write(f'{int(time.time() if now is None else now)}\n')
    except Exception: pass


def _starts(home):
    try: return np.unique(np.array([int(x) for x in open(f'{home}/state/engine_starts.csv', encoding='utf-8').read().split() if x.isdigit()], dtype=np.int64))
    except Exception: return None


def uptime_v2(home, now=None):
    """V0.11 stage 1 (FB-10): per window (7 and 30 days): pct = minutes with a heartbeat / minutes since the window began (or since the first
    heartbeat, if later), counted as distinct minutes; the gaps of 10 minutes or more, the longest, and EVERY missing minute put in one cause
    (down_*_min; their sum is span_min - beats):
    closed  = an engine start (state/engine_starts.csv: the process's start time, STARTED) lies in the gap or up to 2 minutes after it: the engine
              was not running (closed, crashed, the computer off), of any length;
    asleep  = a gap of 10 minutes or more with no start, after the first start record: the engine ran and wrote nothing (sleep or a freeze);
    unknown = the same before the first start record (before V0.11 there were none);
    short / short_old = a gap under 10 minutes with no start, after / before the first start record. Before V0.11 the heartbeat was written once
              per pass of heartbeat_loop (a beat, 60 s, then its network tasks inline), so a slow pass skipped minutes: a history of such
              beats reads as a low uptime made of short gaps (short_old), not of outages. Since V0.11 a thread of its own writes it (hb_pulse).
    A window that opens inside a gap counts that gap's minutes in the window, with the cause of the whole gap (the beat before the window)."""
    p = f'{home}/state/heartbeat.csv'
    if not os.path.exists(p): return None
    try: t = np.unique(np.array([int(x) for x in open(p, encoding='utf-8').read().split() if x.isdigit()], dtype=np.int64) // 60)
    except Exception: return None
    if not len(t): return None
    now = int(time.time() if now is None else now); nm = now // 60; st = _starts(home); o = {}
    st = np.zeros(0, dtype=np.int64) if st is None else st; st0 = int(st[0]) if len(st) else None
    for d in (7, 30):
        s = now - d * 86400; first = max(s // 60 + (1 if s % 60 else 0), int(t[0])); x = t[(t >= first) & (t <= nm)]
        span = max(1, nm - first + 1); prev = t[t < first]
        if not len(x) and not len(prev): o[str(d)] = dict(pct=0., gaps=None, beats=0, span_min=int(span)); continue
        # every gap: A = the minute of the beat before it, B = the minute of the beat after it (now + 1 for the last), M = its minutes in the window
        ends = np.r_[x, nm + 1]; A = ends[:-1]; B = ends[1:]; M = B - A - 1; L0 = A + 1
        if len(prev) and (not len(x) or int(x[0]) > first):          # the window opens inside a gap: its minutes from the window's start
            A = np.r_[prev[-1], A]; B = np.r_[ends[0], B]; M = np.r_[ends[0] - first, M]; L0 = np.r_[first, L0]
        k = M >= 1; A, B, M, L0 = A[k], B[k], M[k], L0[k]
        if len(st):
            j = np.searchsorted(st, A * 60, side='right'); closed = (j < len(st)) & (st[np.minimum(j, len(st) - 1)] <= B * 60 + 120)
        else: closed = np.zeros(len(A), dtype=bool)
        old = (A * 60 < st0) if st0 is not None else np.ones(len(A), dtype=bool); long_ = M >= 10
        C = np.where(closed, 'closed', np.where(long_, np.where(old, 'unknown', 'asleep'), np.where(old, 'short_old', 'short')))
        down = {c: int(M[C == c].sum()) for c in ('closed', 'asleep', 'unknown', 'short', 'short_old')}
        top = sorted((dict(at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(int(l_) * 60)), min=int(m_), cause=str(c_)) for l_, m_, c_ in zip(L0[long_], M[long_], C[long_])), key=lambda r: -r['min'])
        o[str(d)] = dict(pct=round(min(100., len(x) / span * 100), 1), gaps=int(long_.sum()), longest_min=int(M[long_].max()) if long_.any() else 0, since=time.strftime('%Y-%m-%d %H:%M', time.gmtime(first * 60)),
                         beats=int(len(x)), span_min=int(span), down_closed_min=down['closed'], down_asleep_min=down['asleep'], down_unknown_min=down['unknown'],
                         down_short_min=down['short'], down_short_old_min=down['short_old'], top=top[:5], v2=True)
    return o


def uptime(home):
    if SAFE.get('uptime_v2'): return uptime_v2(home)
    p = f'{home}/state/heartbeat.csv'
    if not os.path.exists(p): return None
    try:
        t = np.unique(np.array([int(x) for x in open(p, encoding='utf-8').read().split() if x.isdigit()]))
    except Exception:
        return None
    now = int(time.time()); o = {}
    for d in (7, 30):
        s = now - d * 86400; x = t[t >= s]
        if not len(x): o[str(d)] = dict(pct=0., gaps=None); continue
        first = max(s, int(t[0])); span = max(1, (now - first) // 60); g = np.diff(np.r_[x, now - now % 60]) // 60 - 1; big = g[g >= 10]
        o[str(d)] = dict(pct=round(min(100., len(x) / span * 100), 1), gaps=int(len(big)), longest_min=int(big.max()) if len(big) else 0, since=time.strftime('%Y-%m-%d %H:%M', time.gmtime(first)))
    return o


def reconcile(home, start, live_ledger, funding_csv=None, latest=None, cm_csv=None):
    """Runs the frozen V7 command line on the downloaded official minute files only (no live data), up to the end of those files,
    and compares its actions with the live ledger over the same period. A difference points to a data problem, not a decision change.
    9.9.5: cm_csv = the on-chain file the core read (frozen + cm_live, written by the engine); default the frozen file, as before."""
    try:
        h = sorted(glob.glob(f'{home}/data/historical/*.csv.gz'))[-1]; l = latest or sorted(glob.glob(f'{home}/data/updates/*latest*.csv'))[-1]
        last = None
        with open(l, 'rb') as f:
            f.seek(0, 2); n = f.tell(); f.seek(max(0, n - 4096)); tail = f.read().decode('utf-8', 'replace').strip().splitlines()[-1]
        last = int(float(tail.split(',')[0])); cut = pd.Timestamp(last, unit='s', tz='UTC').floor('5min')
        out = f'{home}/state/reconcile'; os.makedirs(out, exist_ok=True); args = [sys.executable, '-X', 'utf8', '-I', f'{home}/frozen/reverse_bot_v7.py', '--hist', h, '--latest', l, '--coinmetrics', cm_csv or f'{home}/frozen/cm_btc.csv', '--out', out, '--tag', '_r', '--start', start, '--capital', '1000', '--cut', str(cut.tz_convert(None))]
        if funding_csv and os.path.exists(funding_csv): args += ['--funding', funding_csv]
        try: from tools import run as _run                    # 7.3: the child dies with the engine
        except Exception: _run = subprocess.run
        r = _run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900, env={**os.environ, 'PYTHONUTF8': '1', 'OMP_NUM_THREADS': '2'})
        if r.returncode: return dict(status='שגיאה', detail=(r.stderr.strip().splitlines() or ['?'])[-1][:200], t=time.strftime('%Y-%m-%d %H:%M'))
        A = pd.read_csv(f'{out}/ledger_r.csv', parse_dates=['time']) if os.path.exists(f'{out}/ledger_r.csv') else pd.DataFrame(columns=['time', 'track', 'side', 'price', 'btc', 'usd'])
        B = pd.read_csv(live_ledger, parse_dates=['time']) if os.path.exists(live_ledger) else A.iloc[:0]
        B = B[B.time <= cut - pd.Timedelta(minutes=5)]; A = A[A.time <= cut - pd.Timedelta(minutes=5)]
        k = ['time', 'track', 'side']; same = len(A) == len(B) and (A[k].astype(str).values == B[k].astype(str).values).all() and (np.abs(A.usd.values - B.usd.values) <= np.maximum(.01, 1e-2 * np.abs(A.usd.values))).all() if len(A) == len(B) else False
        mx = float((np.abs(A.usd.values - B.usd.values) / np.maximum(1., np.abs(A.usd.values))).max() * 100) if len(A) == len(B) and len(A) else 0.
        diff = None
        if not same:
            mm = min(len(A), len(B)); bad = [i for i in range(mm) if str(A.time.iloc[i]) != str(B.time.iloc[i]) or A.side.iloc[i] != B.side.iloc[i]]
            diff = dict(official=len(A), live=len(B), first_difference=None if not bad else str(A.time.iloc[bad[0]])[:16])
        return dict(status='תואם' if same else 'לא תואם', compared_until=str(cut)[:16], actions=len(A), diff=diff, max_usd_diff_pct=round(mx, 3), t=time.strftime('%Y-%m-%d %H:%M'),
                    note='הפעולות שהבוט עשה בזמן אמת זהות לאלה שהקוד הקפוא מחשב מהקבצים הרשמיים.' if same else 'הבדל בין הנתונים החיים לקבצים הרשמיים. לרוב פער או עסקה חסרה ב-WebSocket. הבוט ממשיך לפי הנתונים החיים.')
    except Exception as e:
        return dict(status='שגיאה', detail=f'{type(e).__name__}', t=time.strftime('%Y-%m-%d %H:%M'))


def skew_series(home):
    """Daily 25%-out-of-the-money put vs call implied volatility, nearest expiry 7-45 days, from the saved option snapshots."""
    rows = []
    for p in sorted(glob.glob(f'{home}/data/collect/options/*.json.gz')):
        try:
            day = os.path.basename(p)[:10]; o = json.load(gzip.open(p, 'rt', encoding='utf-8'))
            px = None; L = []
            for x in o:
                m = re.match(r'BTC-(\d{1,2}[A-Z]{3}\d{2})-(\d+)-([CP])$', str(x.get('instrument_name', '')))
                if not m or x.get('mark_iv') is None: continue
                ex = pd.Timestamp(pd.to_datetime(m.group(1), format='%d%b%y')).tz_localize('UTC') + pd.Timedelta(hours=8); u = x.get('underlying_price') or x.get('estimated_delivery_price')
                if u: px = float(u)
                L.append((ex, float(m.group(2)), m.group(3), float(x['mark_iv']), float(u or 0)))
            if not L or not px: continue
            d = pd.DataFrame(L, columns=['ex', 'k', 'cp', 'iv', 'u']); t0 = pd.Timestamp(day, tz='UTC'); d['days'] = (d.ex - t0).dt.days; d = d[(d.days >= 7) & (d.days <= 45)]
            if not len(d): continue
            e = d[d.ex == d.ex.min()]; mny = e.k / px
            put = e[(e.cp == 'P') & (mny.between(.85, .95))].iv.mean(); call = e[(e.cp == 'C') & (mny.between(1.05, 1.15))].iv.mean(); atm = e[mny.between(.98, 1.02)].iv.mean()
            if put == put and call == call: rows.append(dict(date=day, skew=round(float(put - call), 2), atm=None if atm != atm else round(float(atm), 2), price=round(px, 2), days=int(e.days.iloc[0])))
        except Exception:
            continue
    return pd.DataFrame(rows)


def skew_test(home, close):
    """Pre-registered: needs 90 days. Does a skew in its own top 10% (puts much dearer than calls) precede a 30-day fall of 10% or more more often than other days?
    Passes only with 120 days or more, at least 8 such days, and a rate of falls at least twice the rate on other days."""
    S = skew_series(home)
    if not len(S): return dict(status='ממתין לנתונים', days=0, need=90)
    S['date'] = pd.to_datetime(S.date, utc=True); o = dict(days=int(len(S)), need=90, last=S.iloc[-1][['skew', 'atm']].to_dict())
    if len(S) < 90: o['status'] = f'אוסף נתונים ({len(S)}/90 ימים)'; return o
    c = close.copy(); c.index = pd.to_datetime(c.index, utc=True).normalize(); fut = c.rolling(30).min().shift(-30) / c - 1; S['fall10'] = S.date.map(lambda d: fut.get(d, np.nan) <= -.10 if d in fut.index and fut.get(d) == fut.get(d) else np.nan)
    S = S.dropna(subset=['fall10']); hi = S.skew >= S.skew.quantile(.9); a = S.fall10[hi].astype(float); b = S.fall10[~hi].astype(float)
    o.update(status='נבדק', n=int(len(S)), high_days=int(hi.sum()), fall_rate_high=round(float(a.mean()) * 100, 1) if len(a) else None, fall_rate_other=round(float(b.mean()) * 100, 1) if len(b) else None)
    o['verdict'] = 'עבר: מועמד לאזהרה' if len(S) >= 120 and len(a) >= 8 and b.mean() > 0 and a.mean() >= 2 * b.mean() else 'לא עבר'
    return o
