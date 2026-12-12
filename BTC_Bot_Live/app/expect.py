#!/usr/bin/env python3
"""Expectations that check themselves.
montecarlo: stationary block bootstrap of the account's own daily returns (and of holding, on the same days), so the spread
  of outcomes keeps the clustering of good and bad weeks. The first block starts on a past day with the same exposure as today,
  so a bot sitting in cash gets a narrower 30-day band than a fully invested one.
calibration: walks through history every 91 days, builds the 90-day 80% band from the past only, and records whether the
  real outcome landed inside. The band then corrects itself (adaptive conformal update of its level, Gibbs and Candes 2021):
  a miss widens the next band, a hit narrows it a little. Both the raw and the corrected record are reported.
Nothing here changes a trade."""
import numpy as np, pandas as pd

BLOCK = 20


def _bucket(x):
    # exposure in quarters from -100% (short) to +100%; days with no value get their own bucket
    x = np.asarray(x, float); return np.where(np.isnan(x), -9, np.clip(np.round(np.nan_to_num(x) * 4), -4, 4)).astype(int)


def _adj(lr, lh, ex, shrink):
    # removes part of Bitcoin's past average daily return, in proportion to how much Bitcoin the account held that day (cash days keep their interest)
    if not shrink or not len(lh): return lr, lh
    mh = float(np.nanmean(lh))
    if ex is None: return lr - shrink * float(np.nanmean(lr)), lh - shrink * mh
    return lr - shrink * mh * np.nan_to_num(ex), lh - shrink * mh


def paths(lr, lh, H, N=4000, block=BLOCK, first=None, seed=7):
    """lr, lh: daily log returns of the account and of holding (same days). first: indices allowed for the first block."""
    rng = np.random.default_rng(seed); n = len(lr)
    pos = rng.integers(0, n, N) if first is None or len(first) < 30 else rng.choice(first, N)
    cb = np.zeros(N); ch = np.zeros(N); pk = np.zeros(N); dd = np.zeros(N); p = 1 / block
    for _ in range(H):
        cb += lr[pos]; ch += lh[pos]; pk = np.maximum(pk, cb); dd = np.minimum(dd, cb - pk)
        jump = rng.random(N) < p; pos = np.where(jump, rng.integers(0, n, N), (pos + 1) % n)
    return cb, ch, dd


SHRINK = .5   # half of Bitcoin's past average daily return is removed, in proportion to the Bitcoin held each day. On 90-day checkpoints the full past drift put reality above the median 40-41% of the time (2012+, 2016+); with this, 49-53%.


def montecarlo(val, hold, expo=None, horizons=(30, 90, 365), since=None, alpha=None, shrink=SHRINK):
    v = val.dropna(); h = hold.reindex(v.index).ffill()
    if since is not None: v = v[v.index >= pd.Timestamp(since, tz='UTC')]; h = h.reindex(v.index)
    lr = np.log(v).diff().values[1:]; lh = np.log(h).diff().values[1:]; ok = np.isfinite(lr) & np.isfinite(lh); lr, lh = lr[ok], lh[ok]
    if len(lr) < 200: return None
    first = None; now_b = None; ex = None
    if expo is not None:
        ex = expo.reindex(v.index).values[:-1][ok]; e = _bucket(ex); now_b = int(_bucket([expo.dropna().iloc[-1]])[0]) if expo.notna().any() else None
        if now_b is not None: first = np.where(e == now_b)[0]
    lr, lh = _adj(lr, lh, ex, shrink)
    out = []
    for H in horizons:
        a = .2 if alpha is None else (alpha.get(H, alpha.get(90, .2)) if isinstance(alpha, dict) else alpha)
        cb, ch, dd = paths(lr, lh, H, first=first)
        q = np.exp(np.quantile(cb, [a / 2, .5, 1 - a / 2])) * 1000; qh = np.exp(np.quantile(ch, [.1, .5, .9])) * 1000
        out.append(dict(days=H, low=round(float(q[0])), mid=round(float(q[1])), high=round(float(q[2])), band=80, level_used=round((1 - a) * 100, 1), loss=round(float((cb < 0).mean() * 100), 1),
                        dd30=round(float((dd <= np.log(.7)).mean() * 100), 1), beat_hold=round(float((cb > ch).mean() * 100), 1),
                        hold_low=round(float(qh[0])), hold_mid=round(float(qh[1])), hold_high=round(float(qh[2])), hold_loss=round(float((ch < 0).mean() * 100), 1)))
    out_note = 'חצי מהתשואה הממוצעת של העבר הוסר (העבר של ביטקוין חזק מדי כבסיס לעתיד). הסיכוי לעקוף החזקה הוא תיאור של העבר, לא תחזית: בבדיקה על ההיסטוריה הוא לא ניבא טוב יותר מניחוש קבוע.'
    if alpha is not None: out_note += ' רוחב כל טווח תוקן לפי הפספוסים שלו בבדיקה על העבר (' + ', '.join(f"{x['days']} יום: רמה פנימית {x['level_used']}%" for x in out) + '), כדי שיתפוס כ-80% מהמקרים.'
    return dict(since=str(v.index[0].date()), days_used=int(len(lr)), exposure_bucket=None if now_b is None else now_b * 25, rows=out, note2=out_note,
                note='התפלגות של 1,000$ לפי התשואות היומיות של הבוט עצמו בתקופה הזאת, בבלוקים של כ-20 יום. הבלוק הראשון מתחיל ביום עבר עם חשיפה דומה להיום. זה טווח סביר, לא הבטחה: העתיד יכול להיות שונה מכל העבר.')


def calibration(val, hold, expo=None, H=90, step=91, min_past=365, gamma=.05, target=.2, N=2000, look=None, shrink=SHRINK):
    """Walk-forward: at each checkpoint uses only returns before it. Returns checkpoints and the raw and corrected coverage."""
    v = val.dropna(); h = hold.reindex(v.index).ffill(); lv = np.log(v.values); lhv = np.log(h.values)
    lr = np.diff(lv); lh = np.diff(lhv); er = expo.reindex(v.index).values if expo is not None else None; e = _bucket(er) if er is not None else None
    a = target; rows = []
    for t in range(min_past, len(v) - H, step):
        t0 = 0 if look is None else max(0, t - look); r_ = lr[t0:t].copy(); h_ = lh[t0:t].copy(); ok = np.isfinite(r_) & np.isfinite(h_)
        r_, h_ = _adj(r_, h_, None if er is None else er[t0:t], shrink)
        if ok.sum() < 200: continue
        first = None
        if e is not None: eb = e[t0:t][ok]; first = np.where(eb == e[t])[0]
        cb, ch, _ = paths(r_[ok], h_[ok], H, N=N, first=first, seed=t)
        y = lv[t + H] - lv[t]; yh = lhv[t + H] - lhv[t]
        lo0, md, hi0 = np.quantile(cb, [.1, .5, .9]); lo1, hi1 = np.quantile(cb, [max(a / 2, .001), min(1 - a / 2, .999)])
        in0 = bool(lo0 <= y <= hi0); in1 = bool(lo1 <= y <= hi1)
        rows.append(dict(date=str(v.index[t].date()), low=round(float(np.exp(lo0)) * 1000), mid=round(float(np.exp(md)) * 1000), high=round(float(np.exp(hi0)) * 1000),
                         low_c=round(float(np.exp(lo1)) * 1000), high_c=round(float(np.exp(hi1)) * 1000), actual=round(float(np.exp(y)) * 1000), hold=round(float(np.exp(yh)) * 1000),
                         inside=in0, inside_c=in1, above_mid=bool(y > md), band_c=round((1 - a) * 100, 1), p_beat=round(float((cb > ch).mean() * 100)), beat=bool(y > yh)))
        a = float(np.clip(a + gamma * (target - (0. if in1 else 1.)), .01, .6))
    if not rows: return None
    d = pd.DataFrame(rows); n = len(d)
    se = np.sqrt(.8 * .2 / n) * 100; cov0 = d.inside.mean() * 100; cov1 = d.inside_c.mean() * 100
    pb = d.p_beat.values / 100; bt = d.beat.values.astype(float); br = float(((pb - bt) ** 2).mean()); br0 = float(((bt.mean() - bt) ** 2).mean()) if n > 1 else None
    return dict(h=H, step=step, n=n, coverage=round(cov0, 1), coverage_c=round(cov1, 1), target=80, se=round(se, 1), above_mid=round(d.above_mid.mean() * 100, 1), alpha_now=round(a, 3),
                verdict=('מכויל' if abs(cov0 - 80) <= 2 * se else ('צר מדי: המציאות יצאה מהטווח יותר מדי' if cov0 < 80 else 'רחב מדי')),
                verdict_c=('מכויל' if abs(cov1 - 80) <= 2 * se else ('צר מדי' if cov1 < 80 else 'רחב מדי')),
                beat_brier=round(br, 4), beat_brier_base=None if br0 is None else round(br0, 4), rows=rows[-40:],
                note=f'כל {step} יום הבוט בנה טווח 80% לתוצאה של 1,000$ אחרי {H} יום, רק מהעבר. "מתוקן" הוא אותו טווח אחרי שהבוט הרחיב או צמצם אותו לפי הפספוסים הקודמים שלו.')
