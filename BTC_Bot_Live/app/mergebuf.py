"""9.9.12: the minute history in ONE buffer. Until 9.9.11 every 5-minute bar built a new copy of the whole history (7.8 million minutes,
about 360 MB) from the loaded base plus the live minutes, while the base and the previous bar's copy were still alive: three copies at
the peak of every bar. On a 4 GB computer that was the allocation that failed (598 out-of-memory errors in one real week).

Here the base is copied once into an array with spare room for the minutes to come; each bar writes only the live minutes into it and
returns a VIEW of its first n rows. The frame a bar gets is equal, to the last bit, to the one engine.merged built (tests/test_v9912.py:
random cases against the old function, and V7 from 2016 unchanged). One buffer instead of three copies.

Conditions (otherwise the engine keeps the old way, and says so in the log): the base is sorted, unique, on the minute grid, with no
empty value, five float columns; every live minute is on the minute grid. 9.9.16: missing minutes in the base are allowed (they are
filled once, as the old merge filled them on every bar).

What a view means: a frame handed out for an earlier bar shares the buffer, so if a live minute is corrected later, that earlier frame
shows the corrected value too. The money path always works on the frame of its own bar."""
import numpy as np, pandas as pd

COLS = ['open', 'high', 'low', 'close', 'volume']


def ticks(seconds, unit):
    """How many index ticks are `seconds` in an index of this unit ('s', 'ms', 'us', 'ns'). (Timedelta.value is always nanoseconds.)"""
    return int(np.timedelta64(int(seconds), 's').astype(f'm8[{unit}]').astype('int64'))


class Buf:
    def __init__(self, m0, spare_min=45 * 1440):
        self.ok = False; self.why = None
        try: self._build(m0, int(spare_min))
        except Exception as e: self.why = f'{type(e).__name__}: {str(e)[:120]}'

    def _build(self, m0, spare):
        ix = m0.index
        if list(m0.columns) != COLS or any(str(t) != 'float64' for t in m0.dtypes): self.why = 'columns'; return
        if not len(m0) or ix.tz is None or str(ix.tz) != 'UTC': self.why = 'index'; return
        a = ix.asi8; st = ticks(60, ix.unit); v = m0.to_numpy()
        if np.isnan(v).any(): self.why = 'the base has empty values'; return
        if (a[-1] - a[0]) % st or np.any((a - a[0]) % st) or np.any(np.diff(a) <= 0): self.why = 'the base is not on the minute grid, or not sorted and unique'; return
        nfull = int((a[-1] - a[0]) // st + 1); pos = ((a - a[0]) // st).astype('int64')
        self.unit = ix.unit; self.st = st; self.t0 = int(a[0]); self.nb = nfull; self.cap = self.nb + spare
        self.arr = np.empty((self.cap, 5), dtype='float64'); self.arr[self.nb:] = np.nan
        if nfull == len(a): self.arr[:self.nb] = v; self.gaps = np.empty(0, dtype='int64')
        else:
            # 9.9.16: a base with missing minutes (the real install: 'merge view off for this run'). The holes are filled once, here, exactly as
            # engine._fill_gaps fills them on every bar (close carried forward, the other prices = that close, volume 0), and their places are
            # kept, so each bar can say how many of them are inside its frame. A bar with no live minute at all still goes the old way.
            full = np.full((nfull, 5), np.nan); full[pos] = v; have = np.zeros(nfull, dtype=bool); have[pos] = True
            c = full[:, 3]; j = np.where(have, np.arange(nfull), -1); np.maximum.accumulate(j, out=j); c = c[j]; full[:, 3] = c
            for col in (0, 1, 2): full[:, col] = np.where(have, full[:, col], c)
            full[:, 4] = np.where(have, full[:, 4], 0.); self.arr[:self.nb] = full; self.gaps = np.where(~have)[0].astype('int64')
        idx = pd.DatetimeIndex((self.t0 + np.arange(self.cap, dtype='int64') * st).view(f'M8[{ix.unit}]'), tz='UTC')
        self.frame = pd.DataFrame(self.arr, index=idx, columns=COLS, copy=False)
        if not np.shares_memory(self.frame.to_numpy(), self.arr): self.why = 'pandas copied the buffer'; return
        if idx[:self.nb].dtype != ix.dtype or not (idx[:self.nb].equals(ix) if not len(self.gaps) else idx[:self.nb][pos].equals(ix)): self.why = 'index rebuild differs'; return
        self.lo = None; self.orig = None           # the lowest base row ever overwritten by a live minute, and the base rows from there, as loaded
        self.base = self.frame.iloc[:self.nb]; self.ok = True

    def pos(self, t_int): return (int(t_int) - self.t0) // self.st

    def merged(self, rows, until_ts):
        """rows: sorted [timestamp_s, open, high, low, close, volume] of the live minutes before until; until_ts: pd.Timestamp (UTC).
        Returns (frame view, missing minutes filled flat) or None when this case must go the old way."""
        U = int(pd.DatetimeIndex([until_ts]).as_unit(self.unit).asi8[0]); nU = max(0, -((self.t0 - U) // self.st))        # rows strictly before until
        if nU > self.cap: return None
        if not rows:
            if len(self.gaps): return None                         # the old merge returns the base with its holes when there is no live minute
            self._restore(self.nb); return self.frame.iloc[:min(nU, self.nb)], 0
        d = np.asarray(rows, dtype='float64'); ts = d[:, 0].astype('int64'); unit_s = ticks(1, self.unit)
        if np.any(d[:, 0] != ts) or np.any(np.diff(ts) <= 0): return None
        ti = ts * unit_s
        if np.any((ti - self.t0) % self.st): return None
        p = (ti - self.t0) // self.st; p0 = int(p[0])
        if p0 < 1 or int(p[-1]) >= self.cap: return None
        head = min(p0, self.nb)                                    # the base rows kept: strictly before the first live minute
        k = p < nU; lastp = int(p[k][-1]) if k.any() else None
        if lastp is None:
            if len(self.gaps): return None
            self._restore(self.nb); return self.frame.iloc[:min(head, nU)], 0
        self._restore(head)                                        # the base rows before the first live minute are the loaded ones
        n_end = lastp + 1; pb = head; blk = np.full((n_end - pb, 5), np.nan); blk[p[k] - pb] = d[k, 1:]
        have = np.zeros(n_end - pb, dtype=bool); have[p[k] - pb] = True; miss = int((~have).sum())
        if miss:                                                   # exactly engine._fill_gaps: close carried forward, the other prices = that close, volume 0
            c = blk[:, 3].copy(); prev = self.arr[pb - 1, 3]
            nan = np.isnan(c)
            if nan.any():
                j = np.where(~nan, np.arange(len(c)), -1); np.maximum.accumulate(j, out=j); c = np.where(j >= 0, c[np.maximum(j, 0)], prev)
            blk[:, 3] = c
            for col in (0, 1, 2): blk[:, col] = np.where(np.isnan(blk[:, col]), c, blk[:, col])
            blk[:, 4] = np.where(np.isnan(blk[:, 4]), 0., blk[:, 4])
        self._keep(pb)
        if not np.array_equal(self.arr[pb:n_end], blk, equal_nan=True): self.arr[pb:n_end] = blk
        return self.frame.iloc[:n_end], miss + (int(np.searchsorted(self.gaps, min(pb, n_end))) if len(self.gaps) else 0)

    def _keep(self, pb):
        """Before base rows from pb are overwritten: keep them as loaded."""
        if pb >= self.nb: return
        if self.lo is None: self.lo = pb; self.orig = self.arr[pb:self.nb].copy()
        elif pb < self.lo: self.orig = np.vstack([self.arr[pb:self.lo], self.orig]); self.lo = pb

    def _restore(self, upto):
        """Base rows below `upto` that a live minute once replaced go back to what was loaded."""
        if self.lo is None or upto <= self.lo: return
        e = min(upto, self.nb)
        if not np.array_equal(self.arr[self.lo:e], self.orig[:e - self.lo], equal_nan=True): self.arr[self.lo:e] = self.orig[:e - self.lo]
