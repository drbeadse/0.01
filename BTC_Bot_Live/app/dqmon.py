"""V0.11 stage 2, batch S2D (B5, X1): the data-quality and point-in-time monitor (enforce.dq, default shadow).

It looks at the data the daily decision is about to use, before the decision and before the data enters any refit's history:
  a  spike      the Bitstamp minute close against Binance's (rolling day median of the ratio, robust sigma; both read only earlier minutes);
  b  repeat     ten identical minutes (open, high, low, close AND volume) that traded: a feed that repeats itself;
  c  stale      Bitstamp unchanged for half an hour while Binance moved 0.5%;
  d  missing    a day with under 95% of its minutes;
  e  on-chain   a Coin Metrics column 5 times away from its week, five of seven columns equal to the day before, or a row that is too old.
The parameters are the ones measured in D10.1 (research_V0.11, to 2025-12-08: 6.3 false alarms a year; it found 98.2% of the spikes, 99.1% of the
2-hour repeats and every missing day, tenfold on-chain value and stale on-chain row). A bad stretch is QUARANTINED: written down with the
decision it reached (data/quarantine). The stored history is never changed. In 'on' it holds what ADDS risk for the decisions that read the
bad stretch; it never holds a sale, a take-profit or an exit. A check whose reference is missing answers 'n/a', never "clean".

Also here: the canonical hash of a decision's record and the daily replay check (D10.5), the shadow decision feed (D11.2: the daily close
blended from Bitstamp and Binance beside the live one; recorded, never used), and when each outside number may be used (D13.3: AVAIL)."""
import datetime as dt, hashlib, json, math, os, time
import numpy as np, pandas as pd

MON = dict(xv_k=8., xv_floor=.03, xv_win=1440, xv_max_lag_min=5, rep_n=10, stale_min=30, stale_move=.005, day_min_frac=.95, cm_jump=5., cm_med=7, cm_stale_cols=5, cm_age_days=4., merge_min=60)
CM_FEAT = ('CapMVRVCur', 'AdrActCnt', 'HashRate', 'TxTfrCnt', 'FlowInExNtv', 'FlowOutExNtv', 'SplyCur')
KIND_HE = dict(a='קפיצה במחיר מול Binance', b='נרות שחוזרים על עצמם', c='מחיר קפוא בזמן ש-Binance זז', d='יום עם דקות חסרות', e='נתוני on-chain חריגים או ישנים')
NA = 'n/a'


# ---------------------------------------------------------------- the checks (pure; times in epoch seconds)
def align(t, alt_t, alt_c, lag_min=5):
    """the other venue's close at each minute (its last minute at or before it, at most lag_min old), NaN when there is none"""
    t = np.asarray(t, dtype=np.int64); alt_t = np.asarray(alt_t, dtype=np.int64); out = np.full(len(t), np.nan)
    if not len(alt_t): return out
    j = np.searchsorted(alt_t, t, side='right') - 1; ok = (j >= 0) & ((t - alt_t[np.clip(j, 0, len(alt_t) - 1)]) <= lag_min * 60)
    out[ok] = np.asarray(alt_c, float)[j[ok]]; return out


def xv(close, alt, p=MON):
    """a: |log(Bitstamp / Binance) - its median of the PRIOR day| above max(k sigma, floor)"""
    with np.errstate(invalid='ignore', divide='ignore'): lr = np.log(np.asarray(close, float) / np.asarray(alt, float))
    w = int(p['xv_win']); med = pd.Series(lr).rolling(w, min_periods=w // 2).median().shift(1).values; dev = np.abs(lr - med)
    sig = 1.4826 * pd.Series(dev).rolling(w, min_periods=w // 2).median().shift(1).values
    with np.errstate(invalid='ignore'): return np.isfinite(dev) & np.isfinite(sig) & (dev > np.maximum(p['xv_k'] * sig, p['xv_floor']))


def repeats(ohlcv, p=MON):
    """b: the minute that completes rep_n equal minutes (all five columns) with volume; ohlcv: n x 5"""
    X = np.asarray(ohlcv, float)
    if len(X) < 2: return np.zeros(len(X), bool)
    same = np.r_[False, np.all(X[1:] == X[:-1], axis=1)] & (X[:, 4] > 0); i = np.arange(len(X)); last = np.maximum.accumulate(np.where(~same, i, 0))
    return (i - last) >= int(p['rep_n']) - 1


def frozen_px(close, alt, p=MON):
    """c: Bitstamp unchanged over stale_min minutes while Binance moved more than stale_move over the same minutes"""
    n = int(p['stale_min']); s = pd.Series(np.asarray(close, float)); b = pd.Series(np.asarray(alt, float)); flat = (s.rolling(n + 1).max() == s.rolling(n + 1).min()).values
    with np.errstate(invalid='ignore', divide='ignore'): mv = np.abs(np.log(b / b.shift(n))).values
    return flat & np.isfinite(mv) & (mv > p['stale_move'])


def onchain(cm, p=MON, cols=CM_FEAT):
    """e: per row (its day, sorted): (a jump in any column against the median of the seven rows before, how many columns equal the row before)"""
    c = [x for x in cols if x in cm.columns]; X = cm[c].astype(float)
    if not c or not len(X): return np.zeros(len(X), bool), np.zeros(len(X), bool)
    lv = np.log(X.where(X > 0)); md = lv.rolling(int(p['cm_med']), min_periods=3).median().shift(1); jump = ((lv - md).abs() > math.log(p['cm_jump'])).any(axis=1).values
    eq = ((X == X.shift(1)) & X.notna()).sum(axis=1).values >= min(int(p['cm_stale_cols']), len(c)); return jump, eq


def episodes(t, alarm, merge_s=3600):
    """[(first, last)] of the alarms, those closer than merge_s together"""
    T = np.asarray(t)[np.asarray(alarm, bool)]; out = []
    for x in T:
        if out and x - out[-1][1] <= merge_s: out[-1][1] = int(x)
        else: out.append([int(x), int(x)])
    return [tuple(e) for e in out]


def look(m, now, alt=None, cm=None, p=None):
    """the check of what a decision at `now` is about to read. m: the minute frame (open, high, low, close, volume; UTC index) with at least two
    days; alt: (times, closes) of Binance's minutes or None; cm: the on-chain frame indexed by its day. The minutes looked at are the last whole
    UTC day and what is known of today (what the daily decision reads); earlier ones only feed the medians. Returns dict(ok, bad=[...], na=[...], n)."""
    p = dict(MON, **(p or {})); bad = []; na = []; t1 = int(now); t0 = (t1 - 1) // 86400 * 86400 - 86400
    w = m[(m.index >= pd.Timestamp(t0 - 2 * 86400, unit='s', tz='UTC')) & (m.index < pd.Timestamp(t1, unit='s', tz='UTC'))]
    t = w.index.as_unit('s').asi8 if len(w) else np.zeros(0, np.int64); sel = t >= t0
    def add(k, ev, what):
        for a, b in ev: bad.append(dict(k=k, he=KIND_HE[k], t0=int(a), t1=int(b), what=what))
    if not sel.any(): bad.append(dict(k='d', he=KIND_HE['d'], t0=t0, t1=t1, what='אין אף דקה'))
    else:
        c = w.close.values.astype(float); al = None
        if alt is not None and len(alt[0]): al = align(t, alt[0], alt[1], int(p['xv_max_lag_min']))
        if al is None or np.isfinite(al[sel]).mean() < .5: na += ['a', 'c']
        else:
            add('a', episodes(t[sel], xv(c, al, p)[sel], p['merge_min'] * 60), 'סטייה מהיחס הרגיל מול Binance'); add('c', episodes(t[sel], frozen_px(c, al, p)[sel], p['merge_min'] * 60), 'המחיר לא זז')
        add('b', episodes(t[sel], repeats(w[['open', 'high', 'low', 'close', 'volume']].values, p)[sel], p['merge_min'] * 60), f"{int(p['rep_n'])} דקות זהות עם מחזור")
        n = int((sel & (t < t0 + 86400)).sum())                          # d: the last whole UTC day
        if n < p['day_min_frac'] * 1440: bad.append(dict(k='d', he=KIND_HE['d'], t0=t0, t1=t0 + 86400, what=f'{n} דקות מתוך 1440'))
    if cm is None or not len(cm): na.append('e')
    else:
        c = cm.sort_index().iloc[-60:]; d = pd.Timestamp(c.index[-1]); d = d.tz_localize('UTC') if d.tzinfo is None else d; age = (t1 - d.timestamp()) / 86400.; j, s = onchain(c, p)
        # at the daily decision the newest complete row is two days old (it is complete a median 1.17 days after its date, D13.3)
        if age > p['cm_age_days']: bad.append(dict(k='e', he=KIND_HE['e'], t0=int(d.timestamp()), t1=t1, what=f'השורה האחרונה היא של לפני {age:.0f} ימים'))
        elif j[-1] or s[-1]: bad.append(dict(k='e', he=KIND_HE['e'], t0=int(d.timestamp()), t1=t1, what='קפיצה של פי 5 ומעלה' if j[-1] else 'השורה חוזרת על היום שלפניה'))
    return dict(t=t1, ok=not bad, bad=bad, na=sorted(set(na)), n=int(sel.sum()))


class Monitor:
    """the live side: one look before each day's decision and one every hour; what it found, kept; the entry-only block while 'on'"""
    def __init__(self, home, log=None):
        self.home = home; self.path = os.path.join(home, 'state', 'dq_monitor.json'); self.log = log or (lambda *a: None); self.st = dict(day=None, last=None, open=[], n={}, since=None, acked=[], refit=None, refit_n=0)
        try:
            o = json.load(open(self.path, encoding='utf-8'))
            if isinstance(o, dict): self.st.update({k: o[k] for k in self.st if k in o})
        except Exception: pass

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True); tmp = self.path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except Exception as e: self.log('dq monitor save', type(e).__name__)

    @staticmethod
    def key(b): return f"{b['k']}|{int(b['t0']) // 3600}"

    def step(self, r, day, hold_h=24.):
        """what look() found becomes the open list: an episode is open while the data a decision reads still shows it (repaired minutes close it;
        while its check has no reference, for hold_h more). A new one goes to the quarantine file with the day whose decision read it. Returns the new ones."""
        now = r['t']; new = []; self.st['since'] = self.st['since'] or now; old = list(self.st['open']); O = {b['key']: b for b in old if b['k'] in r['na'] and now - b['t1'] <= hold_h * 3600.}
        for b in r['bad']:
            near = next((o for o in old if o['k'] == b['k'] and b['t0'] <= o['t1'] + 3600 and b['t1'] >= o['t0'] - 3600), None)
            if near is not None: near['t0'] = min(near['t0'], b['t0']); near['t1'] = max(near['t1'], b['t1']); near['what'] = b['what']; O[near['key']] = near; continue
            b = dict(b, key=self.key(b), day=day, seen=now); O[b['key']] = b; new.append(b); y = time.strftime('%Y', time.gmtime(now)); n = self.st['n'].setdefault(y, {}); n[b['k']] = n.get(b['k'], 0) + 1
        self.st['open'] = list(O.values()); self.st['acked'] = [a for a in self.st['acked'] if a in O]; self.st['last'] = dict(t=now, ok=r['ok'], na=r['na'], n=r['n']); self.st['day'] = day
        if new:
            try:
                d = os.path.join(self.home, 'data', 'quarantine'); os.makedirs(d, exist_ok=True)
                with open(os.path.join(d, time.strftime('%Y-%m', time.gmtime(now)) + '.jsonl'), 'a', encoding='utf-8') as f:
                    for b in new: f.write(json.dumps(dict(b, decision_day=day), ensure_ascii=False) + '\n')
            except Exception as e: self.log('dq quarantine', type(e).__name__)
        self._save(); return new

    def ack(self, key):
        """the owner looked and says the data is right: the episode no longer holds (or would hold) an entry; its record stays"""
        if not any(b['key'] == key for b in self.st['open']): return False
        self.st['acked'] = (self.st['acked'] + [key])[-50:]; self._save(); return True

    def refit(self, month, q):
        """the first look of a month: how many quarantined stretches are in the history the models are fitted on again"""
        self.st.update(refit=month, refit_n=len(q)); self._save()

    def held(self): return [b for b in self.st['open'] if b['key'] not in self.st['acked']]

    def part(self, mode):
        """the plan's part: what it found, and in 'on' the entry-only cause (k 'dq_monitor': the executor holds what adds risk, nothing else)"""
        h = self.held(); why = '; '.join(f"{b['he']} ({b['what']})" for b in h[:3]); o = dict(mode=mode, ok=not h, na=(self.st.get('last') or {}).get('na') or [], open=[dict(k=b['k'], key=b['key'], t0=b['t0'], t1=b['t1'], what=b['what']) for b in h[:6]])
        if h: o['would' if mode != 'on' else 'block'] = why
        return o, (dict(k='dq_monitor', why=f'ניטור הנתונים: {why}') if h and mode == 'on' else None)

    def view(self): return dict(self.st, open=[dict(b, acked=b['key'] in self.st['acked']) for b in self.st['open']], he=KIND_HE)


def quarantined(home, t0, t1):
    """what was quarantined between two times (a refit reads it before it takes that stretch into its history)"""
    out = []; d = os.path.join(home, 'data', 'quarantine')
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        for x in open(os.path.join(d, f), encoding='utf-8'):
            try: r = json.loads(x)
            except ValueError: continue
            if r['t0'] < t1 and r['t1'] >= t0: out.append(r)
    return out


# ---------------------------------------------------------------- when an outside number may be used (D13.3)
def _bday(d, n=1):
    while n:
        d += dt.timedelta(days=1)
        if d.weekday() < 5: n -= 1
    return d


def available(name, day):
    """the first UTC moment (epoch seconds) a row dated `day` may be used by a decision or a backtest. ETF flows of day t: t+1 08:00; a FRED
    daily value: the next US business day; Binance's daily metrics file of day t: published during t+1 and fetched two days later (what the live
    bot really had: row D-2 on day D); Coin Metrics: complete a median 1.17 days after its date, so t+2; the rest: the day after"""
    d = day if isinstance(day, dt.date) and not isinstance(day, dt.datetime) else pd.Timestamp(day).date(); z = lambda x, h=0: int(dt.datetime(x.year, x.month, x.day, h, tzinfo=dt.timezone.utc).timestamp())
    if name == 'etf': return z(d + dt.timedelta(days=1), 8)
    if name in ('spx', 'dxy', 'vix', 'fred'): return z(_bday(d))
    if name in ('oi', 'taker', 'top', 'crowd', 'metrics', 'top_vs_crowd', 'onchain', 'mvrv', 'exflow'): return z(d + dt.timedelta(days=2))
    return z(d + dt.timedelta(days=1))


def asof(name, days, now):
    """which rows (their days) a use at `now` may read: a boolean list; a row that was not out yet is refused"""
    return [available(name, d) <= int(now) for d in days]


# ---------------------------------------------------------------- the canonical hash of a decision's record (D10.5)
def _n(x):
    if isinstance(x, bool) or x is None: return x
    if isinstance(x, (int, float, np.integer, np.floating)):
        v = float(x); return None if v != v else 0 if v == 0 else float(f'{v:.12g}')
    if isinstance(x, str):
        try: return _n(float(x)) if x.strip() and x.strip()[0] in '0123456789.-+' and len(x) < 40 else x
        except ValueError: return x
    return str(x)


def canon(x):
    """the record in one form whatever the order it arrived in: keys sorted, numbers to 12 digits, a list of records sorted by its own text"""
    if isinstance(x, dict): return {str(k): canon(v) for k, v in sorted(x.items(), key=lambda z: str(z[0]))}
    if isinstance(x, (list, tuple)):
        v = [canon(i) for i in x]
        return sorted(v, key=lambda d: (str(d.get('cid', '')), json.dumps(d, sort_keys=True, ensure_ascii=False))) if v and all(isinstance(i, dict) for i in v) else v
    return _n(x)


def canonical_hash(records):
    """SHA-256 of a set of records: the same for records of one moment that arrived in another order, another for any changed value"""
    h = hashlib.sha256()
    for ln in sorted(json.dumps(canon(r), sort_keys=True, ensure_ascii=False, default=str) for r in records): h.update(ln.encode() + b'\n')
    return h.hexdigest()


def decision_row(day, px, raw, cm=None, code=None, cfg=None):
    """what the day's core decision was made from and what it said: the closes, the on-chain row and V7ns' raw exposure of the last days"""
    return dict(day=str(day), px=[_n(v) for v in px], raw=[_n(v) for v in raw], cm={k: _n(v) for k, v in (cm or {}).items()}, code=code, cfg=cfg)


def replay_note(home, row):
    row = dict(row, hash=canonical_hash([{k: row[k] for k in ('day', 'px', 'raw', 'cm')}])); p = os.path.join(home, 'state', 'replay_hash.jsonl'); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'a', encoding='utf-8') as f: f.write(json.dumps(row, ensure_ascii=False) + '\n')
    return row


def replay_check(old, new):
    """the day after: the same day made again from today's longer history must hash the same. Returns (same, the fields that differ)"""
    k = ('day', 'px', 'raw', 'cm'); a = {x: old.get(x) for x in k}; b = {x: new.get(x) for x in k}
    if canonical_hash([a]) == canonical_hash([b]): return True, []
    return False, [x for x in k if canonical_hash([{x: a[x]}]) != canonical_hash([{x: b[x]}])]


# ---------------------------------------------------------------- the shadow decision feed (D11.2)
def blend_close(t_end, bs, bn, weight=1., win=60, need=30):
    """the close of the day that ends at t_end (epoch s), blended: the mean of Bitstamp's last minute and Binance's, the latter in dollars by the
    median Binance/Bitstamp ratio of the 60 minutes before. bs, bn: (times, closes). Weight 0, or not enough Binance minutes: Bitstamp's own"""
    t = np.asarray(bs[0], np.int64); c = np.asarray(bs[1], float); i = int(np.searchsorted(t, t_end, side='left')) - 1
    if i < 0 or t[i] < t_end - 86400: return None, False
    if not weight or bn is None or not len(bn[0]): return float(c[i]), False
    d = dict(zip(np.asarray(bn[0], np.int64).tolist(), np.asarray(bn[1], float).tolist())); w = [(d[int(t[j])] / c[j]) for j in range(max(0, i - win), i) if int(t[j]) in d and t[i] - t[j] <= win * 60 and c[j] > 0]
    if len(w) < need or int(t[i]) not in d: return float(c[i]), False
    return float((c[i] + d[int(t[i])] / float(np.median(w))) / 2.), True


def shadow_target(px, closes, core, confirm):
    """V7ns' target on the blended daily closes beside the live one. px: the live daily closes (a Series); closes: {day: blended close};
    core(px) -> the raw exposure series; confirm(series) -> the confirmed one. Returns dict(live, shadow, differs, days)"""
    y = px.copy(); n = 0
    for d, v in closes.items():
        d = pd.Timestamp(d); d = d.tz_localize('UTC') if d.tzinfo is None and getattr(px.index, 'tz', None) is not None else d
        if d in y.index and v: y.loc[d] = float(v); n += 1
    a = confirm(core(px)).dropna(); b = confirm(core(y)).dropna() if n else a
    la = float(a.iloc[-1]) if len(a) else None; lb = float(b.iloc[-1]) if len(b) else None
    return dict(live=la, shadow=lb, differs=bool(la is not None and lb is not None and abs(la - lb) > 1e-9), days=n)
