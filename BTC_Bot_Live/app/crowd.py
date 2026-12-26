"""V0.05: two positioning parts on the board, tested forward and with no vote (research_V0.05). From Binance BTCUSDT's daily metrics
(data/collect/metrics_daily.csv, backfilled from data.binance.vision): 'crowd' = the long/short ratio of all accounts, 'top' = the top
traders' position ratio.
  crowd_contra  against the crowd: when the crowd is unusually long (its ratio's z over the last 180 days >= 1) it leans down for the
                next 7 days, unusually short (z <= -1) up. Before the vault it was the most consistent sign of ten positioning measures
                (rank correlation -0.035 to -0.26 over 1, 7 and 30 days), and far from the bar (|t| 1.83 at best, the bar for 30 tests 3.14).
  top_vs_crowd  the top traders against the crowd: log(top) - log(crowd), z over 180 days; >= 1 leans up, <= -1 down (t 0.8 to 1.25).
Each day's value is the day before's (the file's last full day), so nothing reads the day it forecasts. They are graded like every part
and carry no weight until the board's own forward record shows they beat the base rate (consensus.alive)."""
import os
import numpy as np, pandas as pd

Z_DAYS = 180; Z_MIN = 90; CUT = 1.; H = 168.


def _z(s):
    return (s - s.rolling(Z_DAYS, min_periods=Z_MIN).mean()) / s.rolling(Z_DAYS, min_periods=Z_MIN).std()


ASOF = dict(on=False)      # V0.11 S2D (D13.3, enforce.asof; the engine sets it): a day's row may be read from two days after it (dqmon.available), like the days the bot really had


def state(path, now=None):
    """the latest z of each measure, and the day it belongs to (None until there are 90 days with the crowd's ratio)"""
    if not os.path.exists(path): return None
    try: d = pd.read_csv(path)
    except Exception: return None
    if 'crowd' not in d.columns or 'top' not in d.columns: return None
    d = d.dropna(subset=['crowd']); d = d[(d.crowd > 0) & (d.top > 0)]
    if ASOF['on'] and len(d):
        import time, dqmon as DQM
        d = d[DQM.asof('crowd', [x.date() for x in pd.to_datetime(d.t.astype('int64'), unit='ms', utc=True)], time.time() if now is None else now)]
    if len(d) < Z_MIN: return None
    idx = pd.to_datetime(d.t.astype('int64'), unit='ms', utc=True); c = pd.Series(d.crowd.astype(float).values, index=idx).sort_index(); t = pd.Series(d.top.astype(float).values, index=idx).sort_index()
    zc = _z(c); zt = _z(np.log(t) - np.log(c))
    if not np.isfinite(zc.iloc[-1]): return None
    return dict(day=str(zc.index[-1].date()), z_crowd=round(float(zc.iloc[-1]), 3), z_top_vs_crowd=None if not np.isfinite(zt.iloc[-1]) else round(float(zt.iloc[-1]), 3),
                crowd=round(float(c.iloc[-1]), 4), top=round(float(t.iloc[-1]), 4))


def _p(lean):
    return .5 + .1 * lean                      # a lean the board reads (its margin is smaller than .1); 0.5 = no lean


def sources(path, now=None, max_age_days=4):
    s = state(path, now)
    if not s: return []
    try: age = (pd.Timestamp(now, unit='s', tz='UTC') if now else pd.Timestamp.now(tz='UTC')) - pd.Timestamp(s['day'], tz='UTC')
    except Exception: age = pd.Timedelta(0)
    if age > pd.Timedelta(days=max_age_days): return []
    zc = s['z_crowd']; lc = -1 if zc >= CUT else (1 if zc <= -CUT else 0); out = [
        dict(src='crowd_contra', label='נגד הקהל (יחס הלונג-שורט של כל החשבונות)', kind='prob', h=H, value=_p(lc), base=.5, novote=True,
             note=f"z={zc:+.2f} ({s['day']}); נבדק קדימה, בלי קול")]
    zt = s.get('z_top_vs_crowd')
    if zt is not None:
        lt = 1 if zt >= CUT else (-1 if zt <= -CUT else 0)
        out.append(dict(src='top_vs_crowd', label='הסוחרים הגדולים מול הקהל', kind='prob', h=H, value=_p(lt), base=.5, novote=True,
                        note=f"z={zt:+.2f} ({s['day']}); נבדק קדימה, בלי קול"))
    return out
