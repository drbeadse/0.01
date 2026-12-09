"""9.9.16: the 5-minute and daily bars are not rebuilt from all the minutes on every bar.

The frozen bar builder (reverse_bot_v2.bars) resamples the whole minute history, 7.8 million rows, each time it is called, and one
5-minute bar of the engine calls it several times (the light inputs, the frozen D account, the daily prep). On the real install that was
13 seconds of every bar for the light inputs alone. A bar that closed three days ago does not change: its minutes are final.

Here the result of the last call is kept. The next call builds only the last days from their minutes with the SAME frozen function and
joins them to the kept part. What comes out is equal, to the last bit, to building everything again (tests/test_v9916.py: the frozen
function on every step of a growing history, day and month turns included). Once a day the whole thing is built the old way and compared;
a difference switches the cache off for the run and is written in the log.

Only calls on the full history are cached (same first minute as the kept result). A call on a slice goes straight to the frozen function."""
import threading
import pandas as pd

KEEP_DAYS = 3


class Bars:
    def __init__(self, fn, log=None, check_every_s=86400.):
        self.fn = fn; self.log = log or (lambda *a: None); self.kept = {}; self.off = False; self.check_every_s = check_every_s; self.stats = dict(fast=0, full=0, checks=0, mismatch=0); self.lock = threading.Lock()

    def __call__(self, m, rule):
        if self.off or m is None or len(m) < 20 * 1440: return self.fn(m, rule)
        with self.lock: return self._get(m, rule)

    def _get(self, m, rule):
        key = (rule, m.index[0], str(m.index.dtype)); k = self.kept.get(key); last = m.index[-1]
        cut = (last - pd.Timedelta(days=KEEP_DAYS)).floor('D'); now = pd.Timestamp.now(tz='UTC').timestamp()
        if k is None or k['last'] > last or k['b'].index[-1] < cut or len(k['b']) < 10:
            b = self.fn(m, rule); self.kept[key] = dict(b=b.copy(deep=False), last=last, checked=now); self.stats['full'] += 1; return b
        t = self.fn(m.iloc[int(m.index.searchsorted(cut - pd.Timedelta(days=1), side='right')):], rule); t = t[t.index > cut]; h = k['b']
        b = pd.concat([h.iloc[:int(h.index.searchsorted(cut, side='right'))], t])
        if now - k['checked'] >= self.check_every_s:                       # once a day: the old way, and compare
            full = self.fn(m, rule); self.stats['checks'] += 1; k['checked'] = now
            try: pd.testing.assert_frame_equal(b, full, check_exact=True, check_freq=False)
            except AssertionError as e:
                self.stats['mismatch'] += 1; self.off = True; self.log('bar cache: differs from the full build, switched off for this run', rule, str(e)[:200]); b = full
        self.kept[key] = dict(b=b.copy(deep=False), last=last, checked=k['checked']); self.stats['fast'] += 1; return b
