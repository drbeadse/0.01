"""9.9.19: what the arena may look at besides the price. Daily series the bot already collects (data/collect, and the frozen on-chain
file), each one read if it is there and left out if not. Every series is used only from the day AFTER its date (the slow public
sources, two days), so an account can never see a number before it existed.

  mvrv    on-chain value: market value over realised value (Coin Metrics)
  exflow  on-chain: net bitcoin flowing into the exchanges
  fng     the fear and greed index
  fund    the funding rate of the perpetual contract (daily mean)
  oi      open interest in the contracts, as a change over 7 days
  taker   the takers' buy/sell ratio
  top     the long/short ratio of the large accounts
  dvol    the implied volatility index
  spx     the S&P 500, as a change over 30 days       (2-day lag)
  dxy     the dollar index, as a change over 30 days   (2-day lag)
  vix     the VIX                                      (2-day lag)"""
import os
import numpy as np, pandas as pd

HE = dict(mvrv='שווי על השרשרת', exflow='זרימה לבורסות', fng='פחד ותאוות בצע', fund='מימון החוזים', oi='פוזיציות פתוחות', taker='יחס הקונים', top='יחס החשבונות הגדולים', dvol='תנודתיות גלומה',
          spx='מדד המניות', dxy='הדולר', vix='מדד הפחד של המניות')
LAG = dict(spx=2, dxy=2, vix=2)
# V0.11 S2D (D13.3, enforce.asof; the engine sets it): every series from the day its row was really out (dqmon.available): Binance's daily metrics two
# days after their date (the live bot never had them earlier; the history read them after one), a US market series from the next US business day
ASOF = dict(on=False)


def _day(ix): 
    ix = pd.DatetimeIndex(ix); ix = ix.tz_localize('UTC') if ix.tz is None else ix.tz_convert('UTC'); return ix.floor('D')


def _csv(path, tcol, vcol, unit=None):
    d = pd.read_csv(path, usecols=[tcol, vcol]); t = pd.to_datetime(d[tcol], unit=unit, utc=True) if unit else pd.to_datetime(d[tcol], utc=True)
    s = pd.Series(pd.to_numeric(d[vcol], errors='coerce').values, index=_day(t)).dropna(); return s.groupby(level=0).mean()


def load(home):
    """{name: daily series} of whatever is on this computer; missing or broken files are skipped. Returns (series, notes)."""
    C = os.path.join(home, 'data', 'collect'); out = {}; notes = {}
    def take(name, fn):
        try:
            s = fn()
            if s is not None and len(s) >= 200: out[name] = s.sort_index()
            else: notes[name] = 'פחות מ-200 ימים'
        except FileNotFoundError: notes[name] = 'אין קובץ'
        except Exception as e: notes[name] = f'{type(e).__name__}'
    def cm():
        p = os.path.join(C, 'cm_live.csv')
        return pd.read_csv(p if os.path.exists(p) else os.path.join(home, 'frozen', 'cm_btc.csv'), usecols=lambda c: c in ('time', 'CapMVRVCur', 'FlowInExNtv', 'FlowOutExNtv'))
    def mvrv(): d = cm(); return pd.Series(pd.to_numeric(d['CapMVRVCur'], errors='coerce').values, index=_day(d['time'])).dropna()
    def exflow(): d = cm(); return pd.Series((pd.to_numeric(d['FlowInExNtv'], errors='coerce') - pd.to_numeric(d['FlowOutExNtv'], errors='coerce')).values, index=_day(d['time'])).dropna()
    take('mvrv', mvrv); take('exflow', exflow)
    take('fng', lambda: _csv(os.path.join(C, 'fear_greed.csv'), 't', 'value', 's'))
    take('fund', lambda: _csv(os.path.join(C, 'funding_binance.csv'), 't', 'rate', 'ms'))
    take('dvol', lambda: _csv(os.path.join(C, 'dvol.csv'), 't', 'close', 'ms'))
    take('oi', lambda: np.log(_csv(os.path.join(C, 'metrics_daily.csv'), 't', 'oi', 'ms').replace(0, np.nan)).diff(7).dropna())
    take('taker', lambda: _csv(os.path.join(C, 'metrics_daily.csv'), 't', 'taker', 'ms'))
    take('top', lambda: _csv(os.path.join(C, 'metrics_daily.csv'), 't', 'top', 'ms'))
    take('spx', lambda: np.log(_csv(os.path.join(C, 'fred_SP500.csv'), 'observation_date', 'SP500')).diff(21).dropna())
    take('dxy', lambda: np.log(_csv(os.path.join(C, 'fred_DTWEXBGS.csv'), 'observation_date', 'DTWEXBGS')).diff(21).dropna())
    take('vix', lambda: _csv(os.path.join(C, 'fred_VIXCLS.csv'), 'observation_date', 'VIXCLS'))
    return out, notes


def hourly_z(series, days, name, look=365):
    """A daily series as an hourly array of z-scores (against its own last `look` days), usable only from the day after its date."""
    s = series[~series.index.duplicated(keep='last')]; z = (s - s.rolling(look, min_periods=90).mean()) / s.rolling(look, min_periods=90).std()
    if ASOF['on'] and len(z):
        import dqmon as DQM
        z.index = pd.DatetimeIndex([max(pd.Timestamp(DQM.available(name, d.date()), unit='s', tz='UTC').ceil('D'), d + pd.Timedelta(days=LAG.get(name, 1))) for d in z.index]); z = z[~z.index.duplicated(keep='last')]
    else: z.index = z.index + pd.Timedelta(days=LAG.get(name, 1))                       # known from the next day (public daily sources: two days)
    d = pd.DatetimeIndex(days); d = d.tz_localize('UTC') if d.tz is None else d
    return z.reindex(d, method='ffill', tolerance=pd.Timedelta(days=5)).values.astype(float)
