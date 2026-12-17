"""9.9.5: price ranges scaled by implied volatility (Deribit DVOL), the method that passed its pre-registered test (C11 / E1).

PREREG_c11_forecast_accuracy.md (sha256 3601a90c...), run on the user's own data, 2022-01-01 to 2026-11-15, and reproduced by an
independent check. The bot's own band (allhz: past moves divided by the 30-day realized volatility known at their start, the 10th and 90th
percentiles times today's volatility) against V1: the same with DVOL as the divisor (DVOL / 100 / sqrt(365), of the day before the origin).
  - 7 days: coverage 78.8% / 78.9% in the two halves (target 80%), the interval score 5.5% / 5.2% better, the 95% interval of the gain
    clear of zero. Positive in every year 2022-2026. Passed.
  - 30 days: passed by the rule (11.6% / 15.7% better), but weak evidence: about 58 independent 30-day periods, two of five years
    negative (2023, 2024), and about half of the gain comes from the shorter training sample. Shown with that label.
  - 1 day: better by about 2%, below the 3% the gate asked for. Not shown.
The test allows display and context for the brain only. A change in how money is traded needs its own test.

Exactly the tested method: the forecast is made at the close of the last complete UTC day T, for the log return to T+h. The divisor of
a past window that starts on day i is DVOL of day i-1 (one full day late, as in the test, so nothing published after the origin is used).
Training: windows that ended by T; for 7 days the last 730 days, for 30 days every window with DVOL. numpy linear quantiles."""
import os
import numpy as np
import pandas as pd

HZ = ((7, 730, 200, 'passed', 'עבר את המבחן (C11): פס צר יותר ומדויק יותר מהפס של הבוט, בכל שנה מ-2022'),
      (30, 0, 60, 'weak', 'עבר לפי הכלל אבל ראיה חלשה: כ-58 תקופות עצמאיות, 2023 ו-2024 שליליות, וב-2026 הכיסוי היה רק 67%-70%'))
QLO, QHI = .10, .90
FILL_DAYS = 2        # a gap in the DVOL file is filled with the last value for at most this many days (the test data had no gap)
STALE_DAYS = 2       # the DVOL of the day before the origin may be at most this many days older than that day; otherwise no band


def load_dvol(path):
    """The collector's dvol.csv (t in ms, close) as a daily series indexed by UTC day; None when missing or empty."""
    if not path or not os.path.exists(path): return None
    d = pd.read_csv(path)
    if not len(d) or 't' not in d.columns or 'close' not in d.columns: return None
    s = pd.Series(pd.to_numeric(d['close'], errors='coerce').values, index=pd.DatetimeIndex(pd.to_datetime(pd.to_numeric(d['t'], errors='coerce'), unit='ms', utc=True)).floor('D'))
    s = s[~s.index.duplicated(keep='last')].sort_index().dropna()
    return s if len(s) else None


def bands(close, dvol, now=None):
    """close: daily closes indexed by UTC day (the close at the end of that day), complete days only. dvol: load_dvol().
    Returns dict(ok, origin, px, rows=[dict(h, lo_pct, hi_pct, lo, hi, n_train, dvol, status, why, rv_lo_pct, rv_hi_pct)])."""
    if close is None or len(close) < 400: return dict(ok=False, why='אין מספיק ימים סגורים')
    if dvol is None: return dict(ok=False, why='אין עדיין קובץ DVOL מהאוסף (data/collect/dvol.csv)')
    c = close.astype(float).copy(); c.index = pd.DatetimeIndex(c.index).floor('D')
    c = c[~c.index.duplicated(keep='last')].sort_index()
    if now is not None: c = c[c.index + pd.Timedelta(days=1) <= pd.Timestamp(now)]
    cal = pd.date_range(c.index[0], c.index[-1], freq='D', tz='UTC'); c = c.reindex(cal).ffill()
    days = c.index; logc = np.log(c.values); n = len(days); T = n - 1
    rng = pd.date_range(min(dvol.index.min(), days[0]), max(dvol.index.max(), days[-1]), freq='D', tz='UTC')
    # the day of the real row each filled value comes from: the date shown and the staleness test describe the value actually used
    src = pd.Series(dvol.index, index=dvol.index).reindex(rng).ffill(limit=FILL_DAYS)
    used = src.get(days[T] - pd.Timedelta(days=1))
    if used is None or pd.isna(used) or used < days[T] - pd.Timedelta(days=1 + STALE_DAYS):
        prior = dvol.index[dvol.index <= days[T] - pd.Timedelta(days=1)]; last_ = prior.max() if len(prior) else dvol.index.min()
        cause_ = ('בקובץ יש שורות חדשות יותר: חסרים ימים ממש לפני נקודת התחזית (ל-Deribit היה חור), וחור של יותר מ-2 ימים לא ממולא'
                  if dvol.index.max() > days[T] - pd.Timedelta(days=1) else 'האוסף לא עדכן את dvol.csv')
        return dict(ok=False, why=f'נתוני DVOL ישנים: האחרון לפני נקודת התחזית מ-{last_.date()}, ונקודת התחזית {days[T].date()} ({cause_})', dvol_last=str(last_.date()))
    last_dv = used
    dv = dvol.reindex(rng).ffill(limit=FILL_DAYS)
    ds = (dv.shift(1).reindex(days) / 100. / np.sqrt(365.)).values                 # DVOL of the day before, per day
    r = pd.Series(np.r_[np.nan, np.diff(logc)], index=days); rv = r.rolling(30, min_periods=15).std().values
    if not np.isfinite(ds[T]) or ds[T] <= 0: return dict(ok=False, why='אין ערך DVOL של היום שלפני נקודת התחזית')
    out = []
    for h, win, mn, status, why in HZ:
        mv = np.full(n, np.nan); mv[:n - h] = logc[h:] - logc[:n - h]
        hi_ = T - h; lo_ = max(0, T - win + 1) if win else 0
        row = dict(h=h, status=status, why=why)
        for nm, sc in (('', ds), ('rv_', rv)):
            y = (mv / sc)[lo_:hi_ + 1]; y = y[np.isfinite(y)]
            if len(y) < mn or not np.isfinite(sc[T]) or sc[T] <= 0: row[nm + 'lo_pct'] = row[nm + 'hi_pct'] = None; continue
            ql, qh = np.quantile(y, [QLO, QHI])
            row[nm + 'lo_pct'] = round(float(np.expm1(ql * sc[T])) * 100, 2); row[nm + 'hi_pct'] = round(float(np.expm1(qh * sc[T])) * 100, 2)
            if not nm: row['n_train'] = int(len(y))
        if row.get('lo_pct') is None: continue
        px = float(c.values[T]); row.update(lo=round(px * (1 + row['lo_pct'] / 100), 0), hi=round(px * (1 + row['hi_pct'] / 100), 0), dvol=round(float(ds[T] * 100 * np.sqrt(365.)), 2),
                                            width_pct=round(row['hi_pct'] - row['lo_pct'], 2),
                                            rv_width_pct=None if row.get('rv_lo_pct') is None else round(row['rv_hi_pct'] - row['rv_lo_pct'], 2))
        out.append(row)
    if not out: return dict(ok=False, why='אין מספיק חלונות עם DVOL')
    return dict(ok=True, origin=str(days[T].date()), px=round(float(c.values[T]), 2), dvol_last=str(last_dv.date()), target_until={r_['h']: str((days[T] + pd.Timedelta(days=r_['h'])).date()) for r_ in out}, rows=out,
                note='פס 80% (אחוזון 10 עד 90) לתשואה מסגירת ' + str(days[T].date()) + ' UTC. לתצוגה ולמוח בלבד; לא משנה את המסחר.')


def lines(v):
    """Short lines for the brain's context."""
    if not v or not v.get('ok'): return []
    out = []
    for r in v['rows']:
        lab = 'עבר מבחן' if r['status'] == 'passed' else 'ראיה חלשה'
        out.append(f"פס DVOL {r['h']} ימים ({lab}): {r['lo']:,.0f} עד {r['hi']:,.0f} ({r['lo_pct']:+.1f}% / {r['hi_pct']:+.1f}%), רוחב {r['width_pct']:.1f}%"
                   + (f" מול {r['rv_width_pct']:.1f}% לפי התנודתיות הממומשת" if r.get('rv_width_pct') is not None else '') + f"; DVOL {r['dvol']:.1f}")
    return out
