"""9.9.4: every horizon at once, from one minute to two years, for the moment it is now. Display, context for the brains and a forward
record; it moves no money and changes no order (the money stays with V7's core and the harvest, the only methods that passed a test).

For each of 20 horizons (1, 15 and 30 minutes; 1, 2, 4, 6 and 12 hours; 1, 2 and 3 days; 1 and 2 weeks; 1, 2, 3, 6 and 9 months; 1 and
2 years) it gives:
  past       the move over the last horizon, its high and low, and where the price sits in that range (0 = the low, 1 = the high);
  band       where the price may be at the end of the horizon: the 5/10/25/50/75/90/95% quantiles, from every past window of the same
             length (filtered historical simulation: each past move divided by the volatility known at its start, times the volatility
             known now). Minutes: every one-minute bar of the history; 1 to 12 hours: every five-minute bar; a day and more: daily bars,
             all from 2012 (9.9.4: no sample or check point is left out to save time; the scheduler decides when the job runs). The volatility: 24 hours of the base bars for horizons under a day, 30 days of daily returns above;
  touch      the levels the price reaches on the way with a chance of 80%, 50% and 20% (the low and the high inside the horizon, the
             same way), so a limit order's chance of filling is a number and not a guess;
  cost       the chance that the move is larger than a round trip (2 x (fee + slippage), 0.6% at CEX.IO), and the typical move over it;
  who        which method of this bot acts at this horizon and what its test said (R38/R49/R17: nothing below a day covers its cost,
             even at 0% fee; R3: the harvest ladder over days; V7's core over weeks; nothing tested beyond a few months);
  long       from 3 months on the moves are not scaled by volatility (a month of volatility says little about the next year; scaled,
             a year's 90% quantile came to +681%, the 2012-2013 rallies times today's volatility) and start in 2015. Chosen after seeing
             that number, for display only; these horizons have too few separate windows since 2022 to be checked either way;
  check      a walk-forward check from 2022: at each check time only the windows that had ended before it are used, then the band and the
             50% touch levels are compared with what happened. Overlapping windows are counted once per horizon length (n_eff), so two
             years has only a couple of independent checks since 2022 and says so ('מעט נתונים').
The forward record writes each horizon's band and touch levels every max(1 hour, horizon / 4) up to 30 days, and grades them when they
come due (inside the band, below, above; touched or not), so the live coverage of every horizon builds up next to the history check.
"""
import json, math, os, threading, time
import numpy as np, pandas as pd

HZ = ((1, 'דקה'), (15, '15 דקות'), (30, '30 דקות'), (60, 'שעה'), (120, 'שעתיים'), (240, '4 שעות'), (360, '6 שעות'), (720, '12 שעות'),
      (1440, 'יום'), (2880, 'יומיים'), (4320, '3 ימים'), (10080, 'שבוע'), (20160, 'שבועיים'), (43200, 'חודש'), (86400, 'חודשיים'),
      (129600, '3 חודשים'), (259200, '6 חודשים'), (388800, '9 חודשים'), (525600, 'שנה'), (1051200, 'שנתיים'))
QS = (.05, .1, .25, .5, .75, .9, .95)
GRID = tuple(round(i / 100, 2) for i in range(1, 100))          # the stored quantiles: every 1%, so tail chances are read to about 1%
LONG_H = 129600                                                  # from 3 months on: raw moves from 2015, not scaled by today's volatility
LONG_FROM = '2015-01-01'
TOUCH = (.8, .5, .2)
CHECK_FROM = '2022-01-01'
# 9.9.4 (the user's rule: no cut of what the bot does because of the computer): every window of the whole history is a sample and every bar
# since 2022 is a check point. The walk-forward quantiles are exact (the same numbers as numpy's linear quantile over the windows that had
# ended), from a Fenwick tree over the ranks, O(n log n) in numba; the job is heavy ('allhz_build') and the scheduler decides when it runs.
MIN_TRAIN = 200
MIN_TRAIN_D = 60
# Which past windows a horizon learns from (decided by measurement, not by the computer: evidence/c9/allhz_cmp.txt, the same walk-forward
# from 2022 at every bar). All history made every horizon under a day too narrow (70%-75% inside the 80% band: 2012-2021 moved
# differently); a rolling two years put all 13 horizons from a minute to two weeks at 79.0%-80.4%; for a month and two months two years
# hold only about 24 and 12 separate windows, and all history was the calibrated one. The rule: the last ROLL_DAYS when they hold at least
# MIN_SEP separate windows of the horizon, else all history. Chosen after seeing that comparison (two variants), and so stated.
ROLL_DAYS = 730
MIN_SEP = 50


def window_days(h):
    return ROLL_DAYS if ROLL_DAYS * 1440 / h >= MIN_SEP else 0
RECORD_MAX_H = 43200
WHO = (
    (240, 'מדידה בלבד', 'R38, R49, R17, R50 ומעבדת 386 הכללים: מדקה עד 4 שעות שום שיטה לא כיסתה את העלות, גם בעמלה 0%'),
    (720, 'מדידה בלבד', 'R12d/R12e: כיוון ל-4 שעות מובהק אבל קטן מהעלות (+0.49%); R18x/R18e: שער כיוון לקציר לא עזר'),
    (4320, 'קניית הטווח של V7 וסולם הקציר', 'R3 עבר (2026-11-14) ולא עובר היום (t 1.84 מול 2.4); R10: כיוון יומי בלי יכולת'),
    (43200, 'ליבת V7', 'הליבה מחליטה בטווח של שבועות, עם אישור של 5 ימים (סבב 9: אישור קצר יותר הרוויח פחות)'),
    (129600, 'ליבת V7', 'R39/R40: מומנטום שבועי לא הוסיף ל-V7; R55: בחירת שיטה לפי מצב הפסידה'),
    (10 ** 9, 'אין שיטה שנבדקה', 'מעט מחזורים בהיסטוריה של ביטקוין: הקשר בלבד, בלי מבחן אפשרי'))


def who(h):
    for lim, name, why in WHO:
        if h <= lim: return name, why
    return WHO[-1][1], WHO[-1][2]


def base_of(h):
    """The bars a horizon is measured on: (name, minutes per bar)."""
    return ('m1', 1) if h < 60 else ('m5', 5) if h < 1440 else ('d1', 1440)


def _arrays(df, close_shift_min):
    """OHLC frame -> (time of the close in seconds, high, low, close) as numpy; a daily bar labelled at its start closes a day later."""
    t = df.index.as_unit('s').asi8.astype(np.int64) + int(close_shift_min) * 60
    return t, df['high'].to_numpy(float), df['low'].to_numpy(float), df['close'].to_numpy(float)


def _vol(c, w):
    """The volatility known at each bar: the std of the last w log returns of the base bars, the bar itself included (its close is known)."""
    lr = np.diff(np.log(c), prepend=np.nan)
    return pd.Series(lr).rolling(w, min_periods=max(5, w // 2)).std().to_numpy()


def _fwd(c, hi, lo, k):
    """For each bar i: the log move to bar i+k, and the lowest low and highest high of bars i+1..i+k, as logs of the close at i."""
    n = len(c); r = np.full(n, np.nan); dn = np.full(n, np.nan); up = np.full(n, np.nan)
    if n <= k: return r, dn, up
    r[:n - k] = np.log(c[k:] / c[:n - k])
    mn = pd.Series(lo).rolling(k).min().to_numpy(); mx = pd.Series(hi).rolling(k).max().to_numpy()      # over bars j-k+1..j
    dn[:n - k] = np.log(mn[k:] / c[:n - k]); up[:n - k] = np.log(mx[k:] / c[:n - k])
    return r, dn, up


def _q(x, qs):
    x = x[np.isfinite(x)]
    return None if len(x) < 20 else np.quantile(x, qs)


try:
    from numba import njit
except Exception:                                    # numba is in requirements.txt; without it the same code runs, slowly
    def njit(*a, **k):
        return (lambda f: f) if not (a and callable(a[0])) else a[0]


@njit(cache=False)
def _wf_quantiles(rank, srt, end, J, probs, min_n, win):
    """For each check bar J[c] (ascending): the linear quantiles (numpy's default) of the samples whose window ended by then (end <= J[c];
    the samples are in the order of end). rank: each sample's place in srt (the sorted values). NaN while fewer than min_n samples."""
    n = len(rank); tree = np.zeros(n + 1, np.int32); out = np.full((len(J), len(probs)), np.nan); p = 0; q = 0; top = 1
    while top * 2 <= n: top *= 2
    for c in range(len(J)):
        while p < n and end[p] <= J[c]:
            i = rank[p] + 1
            while i <= n: tree[i] += 1; i += i & (-i)
            p += 1
        if win > 0:                                    # a rolling window: the samples that ended more than win bars ago leave the tree
            while q < p and end[q] <= J[c] - win:
                i = rank[q] + 1
                while i <= n: tree[i] -= 1; i += i & (-i)
                q += 1
        m = p - q
        if m < min_n: continue
        for qi in range(len(probs)):
            pos = probs[qi] * (m - 1); lo = int(np.floor(pos)); fr = pos - lo; vals = np.empty(2)
            for t_ in range(2):
                k = lo + 1 + t_
                if t_ == 1 and (fr == 0. or k > m): vals[1] = vals[0]; break
                idx = 0; step = top; kk = k
                while step > 0:
                    if idx + step <= n and tree[idx + step] < kk: idx += step; kk -= tree[idx]
                    step //= 2
                vals[t_] = srt[idx]
            out[c, qi] = vals[0] + fr * (vals[1] - vals[0])
    return out


def walk_forward_q(vals, end, J, probs, min_n, win=0):
    """Exact quantiles at each check bar of the windows that had ended (see _wf_quantiles); win > 0: only those that ended in the last win
    bars (a rolling window), 0: all of them (expanding). vals and end in the order of end."""
    order = np.argsort(vals, kind='stable'); rank = np.empty(len(vals), np.int32); rank[order] = np.arange(len(vals), dtype=np.int32)
    srt = vals[order].astype(np.float64); del order                  # 9.9.4: 32-bit ranks and counts, the same numbers with less memory
    return _wf_quantiles(rank, srt, end.astype(np.int64), J.astype(np.int64), np.asarray(probs, np.float64), int(min_n), int(win))


class AllHz:
    def __init__(self, home, fee=.0025, slip=.0005, clock=time.time):
        self.home = home; self.clock = clock; self.fee = float(fee); self.slip = float(slip); self.lock = threading.Lock()
        self.path = f'{home}/state/allhz.json'; self.st = dict(model={}, check={}, made=None, fwd={}, pending=[])
        try:
            with open(self.path, encoding='utf-8') as f: self.st.update(json.load(f))
        except Exception: pass

    @property
    def rt_cost(self): return 2 * (self.fee + self.slip)

    def save(self):
        try:
            tmp = self.path + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f: json.dump(self.st, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except Exception: pass

    # ---------- the daily build: model quantiles per horizon, and the walk-forward check
    def build(self, m1=None, b5=None, d1=None, check=True, win_days=None):
        """m1: one-minute OHLC, b5: five-minute bars labelled at their end, d1: daily bars labelled at their start; all of each history."""
        t0 = time.time(); B = {}
        if m1 is not None and len(m1): B['m1'] = (_arrays(m1, 0), 1440)
        if b5 is not None and len(b5): B['m5'] = (_arrays(b5, 0), 288)
        if d1 is not None and len(d1): B['d1'] = (_arrays(d1, 1440), 30)
        V = {k: _vol(a[3], w) for k, (a, w) in B.items()}
        model = {}; chk = {}
        for h, name in HZ:
            _checkpoint()                                        # V0.11 F3 (FB-13): one horizon at a time, never beside the money step
            bn, bm = base_of(h)
            if bn not in B: continue
            (t, hi, lo, c), _ = B[bn]; k = max(1, int(round(h / bm))); v = V[bn]
            if h >= LONG_H: v = np.where(t >= int(pd.Timestamp(LONG_FROM, tz='UTC').timestamp()), 1., np.nan)     # raw moves, from 2015
            r, dn, up = _fwd(c, hi, lo, k); ok = np.isfinite(r) & np.isfinite(v) & (v > 0)
            idx = np.where(ok)[0]                                    # every window of the history
            if len(idx) < 50: continue
            wd = window_days(h) if win_days is None else int(win_days.get(bn) or 0); win = wd * 1440 // bm      # in bars of this base
            vi = v[idx]; y = r[idx] / vi; del r; ydn = dn[idx] / vi; del dn; yup = up[idx] / vi; del up, vi, ok      # freed as soon as used
            last = (idx + k) > (idx[-1] + k - win) if win else np.ones(len(idx), bool)      # today's band: the same window as the check
            yl, ydl, yul = y[last], ydn[last], yup[last]; i0 = idx[last][0]
            model[str(h)] = dict(name=name, base=bn, k=k, n=int(len(yl)), n_eff=round(float((t[idx[-1]] - t[i0]) / 60 / h), 1), win_days=wd,
                                 since=time.strftime('%Y-%m-%d', time.gmtime(int(t[i0]))), q=[float(x) for x in np.quantile(yl, QS)],
                                 g=[round(float(x), 5) for x in np.quantile(yl, GRID)], scaled=h < LONG_H,
                                 dn=[float(np.quantile(ydl, p)) for p in TOUCH], up=[float(np.quantile(yul, 1 - p)) for p in TOUCH])
            if check: chk[str(h)] = self._check(t, idx, y, ydn, yup, k, h, win)
            del y, ydn, yup, yl, ydl, yul, idx, last
        with self.lock:
            self.st['model'] = model
            if check: self.st['check'] = chk
            self.st['made'] = time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())); self.st['build_s'] = round(time.time() - t0, 1)
            self.save()
        return dict(ok=True, horizons=len(model), seconds=self.st['build_s'])

    def _check(self, t, idx, y, ydn, yup, k, h, win=0):
        """Walk-forward from CHECK_FROM at every bar: at check bar j, the quantiles of every window that had ended by j (i + k <= j), exact."""
        c0 = int(pd.Timestamp(CHECK_FROM, tz='UTC').timestamp()); sel = t[idx] >= c0
        if sel.sum() < 10: return dict(n=0, verdict='מעט נתונים', why='אין חלונות שהסתיימו מאז 2022')
        J = idx[sel]; end = idx + k; mn = MIN_TRAIN_D if h >= 1440 else MIN_TRAIN
        Qy = walk_forward_q(y, end, J, (.1, .9), mn, win); Qd = walk_forward_q(ydn, end, J, (.5,), mn, win); Qu = walk_forward_q(yup, end, J, (.5,), mn, win)
        yy = y[sel]; dd = ydn[sel]; uu = yup[sel]; okq = np.isfinite(Qy[:, 0]) & np.isfinite(Qd[:, 0]) & np.isfinite(Qu[:, 0]); n = int(okq.sum())
        if not n: return dict(n=0, verdict='מעט נתונים', why='מעט מדי חלונות לפני נקודות הבדיקה')
        q10, q90, d50, u50 = Qy[okq, 0], Qy[okq, 1], Qd[okq, 0], Qu[okq, 0]; yy, dd, uu = yy[okq], dd[okq], uu[okq]
        ins = int(((yy >= q10) & (yy <= q90)).sum()); bel = int((yy < q10).sum()); abv = int((yy > q90).sum()); tdn = int((dd <= d50).sum()); tup = int((uu >= u50).sum())
        Jn = J[okq]; span_min = (t[Jn[-1]] - t[Jn[0]]) / 60; n_eff = round(min(n, span_min / h + 1), 1)
        out = dict(n=n, n_eff=n_eff, inside80=round(ins / n * 100, 1), below10=round(bel / n * 100, 1), above90=round(abv / n * 100, 1),
                   touch_dn50=round(tdn / n * 100, 1), touch_up50=round(tup / n * 100, 1))
        good = abs(out['inside80'] - 80) <= 5 and abs(out['touch_dn50'] - 50) <= 7 and abs(out['touch_up50'] - 50) <= 7
        out['verdict'] = 'מעט נתונים' if n_eff < 20 else ('מכויל' if good else 'לא מכויל')
        out['why'] = (f'רק {n_eff:.0f} חלונות נפרדים מ-2022' if n_eff < 20 else
                      f"בפס 80%: {out['inside80']}%; נגיעה ברמת 50%: למטה {out['touch_dn50']}%, למעלה {out['touch_up50']}%")
        return out

    # ---------- now
    def now(self, px, m1=None, b5=None, d1=None, now_t=None):
        """Every horizon for this moment: the past, the band, the touch levels, the cost and who acts. The volatility is the one known now
        on each base (the same estimator as the model), so the band is the model's quantiles times today's volatility."""
        M = self.st.get('model') or {}; now_t = now_t or self.clock(); out = []
        if not M or not px: return dict(ok=False, why='המודל של כל הטווחים עוד לא נבנה (פעם ביום, אחרי טעינת ההיסטוריה)')
        B = {}
        if m1 is not None and len(m1): B['m1'] = (_arrays(m1.iloc[-3000:], 0), 1440)
        if b5 is not None and len(b5): B['m5'] = (_arrays(b5.iloc[-3000:], 0), 288)
        if d1 is not None and len(d1): B['d1'] = (_arrays(d1, 1440), 30)
        vnow = {k: float(_vol(a[3], w)[-1]) for k, (a, w) in B.items()}
        for h, name in HZ:
            mo = M.get(str(h)); bn, bm = base_of(h)
            if not mo or bn not in B or not np.isfinite(vnow.get(bn, np.nan)): continue
            (t, hi, lo, c), _ = B[bn]; k = max(1, int(round(h / bm))); vv = vnow[bn] if mo.get('scaled', True) else 1.
            past = None
            if len(c) > k:
                # intraday bases end with the bar just closed (its close is about the price now); the daily base ends with yesterday's close
                w_hi = float(np.max(hi[-k:])); w_lo = float(np.min(lo[-k:])); p0 = float(c[-k] if bn == 'd1' else c[-k - 1])
                past = dict(ret_pct=round((px / p0 - 1) * 100, 2), high=round(max(w_hi, px), 1), low=round(min(w_lo, px), 1),
                            pos=round((px - min(w_lo, px)) / max(1e-9, max(w_hi, px) - min(w_lo, px)), 2))
            band = {f'q{int(q * 100)}': round(px * math.exp(z * vv), 1) for q, z in zip(QS, mo['q'])}
            touch = dict(down={f'p{int(p * 100)}': round(px * math.exp(z * vv), 1) for p, z in zip(TOUCH, mo['dn'])},
                         up={f'p{int(p * 100)}': round(px * math.exp(z * vv), 1) for p, z in zip(TOUCH, mo['up'])})
            zq = np.array(mo['q']); ap = np.abs(np.exp(zq * vv) - 1)
            p_cost = self._p_abs_above(mo.get('g') or mo['q'], vv, self.rt_cost, GRID if mo.get('g') else QS)
            w_, why_ = who(h); ck = (self.st.get('check') or {}).get(str(h)) or {}; fw = (self.st.get('fwd') or {}).get(str(h)) or {}
            out.append(dict(h=h, name=name, past=past, band=band, touch=touch, band80_pct=[round((band['q10'] / px - 1) * 100, 2), round((band['q90'] / px - 1) * 100, 2)],
                            typical_move_pct=round(float(np.median(ap[[2, 4]])) * 100, 2), p_beyond_cost=p_cost, cost_pct=round(self.rt_cost * 100, 2),
                            who=w_, who_why=why_, check=dict(verdict=ck.get('verdict'), inside80=ck.get('inside80'), touch_dn50=ck.get('touch_dn50'),
                                                              touch_up50=ck.get('touch_up50'), n_eff=ck.get('n_eff'), why=ck.get('why')),
                            live=self._fwd_view(fw), samples=mo['n'], since=mo['since'], scaled=mo.get('scaled', True), win_days=mo.get('win_days', 0)))
        return dict(ok=True, px=round(float(px), 1), t=time.strftime('%Y-%m-%d %H:%M', time.gmtime(now_t)), made=self.st.get('made'), rows=out,
                    note='תצוגה והקשר בלבד: שום טווח כאן לא משנה כסף. מה שמזיז כסף נשאר ליבת V7 והקציר, שעברו מבחן.')

    @staticmethod
    def _p_abs_above(q, vol, cost, ps=QS):
        """P(|move| > cost) from the stored quantiles (every 1%), by linear interpolation of the CDF; outside the 1%..99% grid it reads as
        the edge, so a chance under 1% shows as 0-1%."""
        lo, hi = math.log(1 - cost) / vol, math.log(1 + cost) / vol; zs = np.array(q); ps = np.array(ps)
        F = lambda z: float(np.interp(z, zs, ps, left=0., right=1.))
        return round((F(lo) + 1 - F(hi)) * 100, 1)

    # ---------- the forward record
    def record(self, view, now_t=None):
        """Writes each horizon's band and 50% touch levels, every max(60, h / 4) minutes, for horizons up to 30 days."""
        if not view or not view.get('ok'): return 0
        now_t = int(now_t or self.clock()); n = 0
        with self.lock:
            last = self.st.setdefault('last_rec', {})
            for r in view['rows']:
                h = r['h']
                if h > RECORD_MAX_H or now_t - int(last.get(str(h), 0)) < max(60, h // 4) * 60: continue
                self.st['pending'].append(dict(t=now_t, h=h, px=view['px'], q10=r['band']['q10'], q90=r['band']['q90'],
                                               d50=r['touch']['down']['p50'], u50=r['touch']['up']['p50'])); last[str(h)] = now_t; n += 1
            self.st['pending'] = self.st['pending'][-5000:]
            if n: self.save()
        return n

    def grade(self, path_fn, now_t=None):
        """path_fn(t0, t1) -> (close at t1, lowest low and highest high in (t0, t1]) or None when not known yet."""
        now_t = int(now_t or self.clock()); keep = []; n = 0
        with self.lock:
            F = self.st.setdefault('fwd', {})
            for p in self.st['pending']:
                due = p['t'] + p['h'] * 60
                if due > now_t: keep.append(p); continue
                try: res = path_fn(p['t'], due)
                except Exception: res = None
                if not res:
                    if now_t - due < 3 * 86400: keep.append(p)
                    continue
                c1, lo, hi = res; s = F.setdefault(str(p['h']), dict(n=0, inside=0, below=0, above=0, tdn=0, tup=0))
                s['n'] += 1; s['inside'] += int(p['q10'] <= c1 <= p['q90']); s['below'] += int(c1 < p['q10']); s['above'] += int(c1 > p['q90'])
                s['tdn'] += int(lo <= p['d50']); s['tup'] += int(hi >= p['u50']); n += 1
            self.st['pending'] = keep
            if n: self.save()
        return n

    @staticmethod
    def _fwd_view(s):
        if not s or not s.get('n'): return dict(n=0, text='עוד אין תחזיות שהגיע זמנן')
        n = s['n']; return dict(n=n, inside80=round(s['inside'] / n * 100, 1), touch_dn50=round(s['tdn'] / n * 100, 1), touch_up50=round(s['tup'] / n * 100, 1),
                                text=f"{n} תחזיות שהגיע זמנן: בפס 80% {s['inside'] / n * 100:.0f}%, נגיעה ברמת 50% למטה {s['tdn'] / n * 100:.0f}%, למעלה {s['tup'] / n * 100:.0f}%")

    # ---------- for the brains
    @staticmethod
    def digest(view, max_rows=20):
        """The compact form for the brain prompt: one short row per horizon."""
        if not view or not view.get('ok'): return None
        rows = []
        for r in view['rows'][:max_rows]:
            p = r.get('past') or {}; c = r.get('check') or {}
            rows.append(dict(h=r['name'], past_pct=p.get('ret_pct'), pos=p.get('pos'), band80=[r['band']['q10'], r['band']['q90']],
                             touch50=[r['touch']['down']['p50'], r['touch']['up']['p50']], p_beyond_cost=r['p_beyond_cost'], who=r['who'], check=c.get('verdict')))
        return dict(px=view['px'], rows=rows, cost_pct=view['rows'][0]['cost_pct'] if view['rows'] else None,
                    note='טווחים ורמות נגיעה מכל ההיסטוריה (מנורמלים לתנודתיות של עכשיו); כיוון לא נמדד כאן. check = בדיקה קדימה מ-2022.')

    @staticmethod
    def summary_lines(view):
        """Four short lines for the local brain's views (trend, meanrev, vol, risk), from the same numbers."""
        if not view or not view.get('ok') or not view['rows']: return None
        R = {r['h']: r for r in view['rows']}; f = lambda v: '—' if v is None else f'{v:+.1f}%'
        mid = [R[h] for h in (1440, 10080, 43200, 129600, 259200, 525600) if h in R and R[h].get('past')]
        down = sum(1 for r in mid if r['past']['ret_pct'] < 0)
        trend = 'כל הטווחים: ' + ', '.join(f"{r['name']} {f(r['past']['ret_pct'])}" for r in mid) + (f' ({down} מתוך {len(mid)} למטה)' if mid else '')
        pos = [R[h] for h in (1440, 10080, 43200, 129600) if h in R and R[h].get('past')]
        meanrev = 'מיקום בטווח (0 = השפל, 1 = השיא): ' + ', '.join(f"{r['name']} {r['past']['pos']}" for r in pos)
        d1 = R.get(1440); h4 = R.get(240)
        vol = (f"פס 80% ליום: {d1['band']['q10']:,.0f}-{d1['band']['q90']:,.0f}" if d1 else '') + (f"; ל-4 שעות תנועה מעל עלות סבב ({h4['cost_pct']}%) בסיכוי {h4['p_beyond_cost']}%" if h4 else '')
        m1 = R.get(43200); ok_ = sum(1 for r in view['rows'] if (r.get('check') or {}).get('verdict') == 'מכויל')
        risk = (f"חודש: 10% מתחת ל-{m1['band']['q10']:,.0f} ({m1['band80_pct'][0]:+.1f}%)" if m1 else '') + f"; {ok_} מתוך {len(view['rows'])} טווחים מכוילים בבדיקה מ-2022"
        return dict(trend=trend, meanrev=meanrev, vol=vol, risk=risk)


def _checkpoint():
    """V0.11 stage 1, batch F3 (FB-13): between two units of this research work, wait while the engine's money step runs (health.checkpoint;
    jobs.research_gate). Outside the engine (tests, research scripts) it returns at once."""
    try:
        import health as _H
        _H.checkpoint()
    except Exception: pass
