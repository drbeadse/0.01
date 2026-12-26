"""9.9.24: the registry of the 28 time frames (app/tf28.py) and the one way a candle is built.
Held here: the 28 names in the order they were asked for; the candle ids are tfengine's for its nine frames; week, month and year
borders; bounds is the exact inverse of cid; resample(minutes, P) == merge(resample(minutes, C), P) on every field, bit for bit, for
every pair of frames where C nests in P (nothing is lost on the way up); the volume is conserved; what happened inside a candle is
measured from its minutes and not assumed from its colour; rolling windows; the honest sample size.
Synthetic minutes only: no internet, no keys, no real orders."""
import os, sys
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, APP)
import tf28 as TF, tfengine as TE
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))

ASKED = '1m 5m 10m 15m 30m 1h 2h 3h 4h 6h 10h 12h 1d 2d 3d 1w 2w 3w 1M 2M 4M 6M 1Y 2Y 3Y 4Y 6Y 8Y'.split()
check('1a. 28 frames, in the order they were asked for', list(TF.NAMES) == ASKED and len(set(TF.NAMES)) == 28)
check('1b. 1m and 1M never meet: SQL codes and safe ids differ even without case', len({v.lower() for v in TF.SAFE.values()}) == 28 and TF.SAFE['1m'] == 'm1' and TF.SAFE['1M'] == 'mo1' and TF.SAFE['1Y'] == 'y1' and sorted(TF.CODE.values()) == list(range(28)))
check('1c. a frame is found by its name, tfengine\'s alias, its safe id or its code, and nothing else is', TF.name_of('1mo') == '1M' and TF.name_of('mo1') == '1M' and TF.name_of('m1') == '1m' and TF.name_of(0) == '1m' and TF.name_of('1M') == '1M' and TF.name_of('7m') is None and TF.name_of(28) is None)
check('1d. every frame has a Hebrew name and a group', all(n in TF.HE for n in TF.NAMES) and sum(len(g[1]) for g in TF.GROUPS) == 28)

# ---------------------------------------------------------------- 2. candle ids
rng = np.random.default_rng(7); d0 = int(np.datetime64('2011-08-18', 'D').astype(np.int64)); n_days = 5600      # 2011-08 .. 2026-12
em_all = d0 * 1440 + 757 + np.arange(n_days * 1440, dtype=np.int64)
samp = np.sort(rng.choice(em_all, 400_000, replace=False)); ix = pd.DatetimeIndex((samp * 60).astype('datetime64[s]'), tz='UTC')
same = {}
for te, N in TE.TF:
    nm = TF.name_of(te); a = np.asarray(TE._cid(ix, te, N)); b = TF.cid(samp, nm); same[te] = bool(np.array_equal(np.r_[True, a[1:] != a[:-1]], np.r_[True, b[1:] != b[:-1]]))
check('2a. for tfengine\'s nine frames the candles are tfengine\'s candles', all(same.values()) and len(same) == 9, same)
inv = {}
for nm in TF.NAMES:
    k = TF.cid(samp, nm); t0, t1 = TF.bounds(nm, k); inv[nm] = bool(np.all((t0 <= samp) & (samp < t1)) and np.array_equal(TF.cid(t0, nm), k) and np.array_equal(TF.cid(t1 - 1, nm), k) and np.array_equal(TF.cid(t1, nm), k + 1))
check('2b. bounds is the exact inverse of cid for all 28 (every minute lies in its candle; the ends belong to the right candles)', all(inv.values()), [k for k, v in inv.items() if not v])
mn = lambda s: int(np.datetime64(s, 'm').astype(np.int64))
wk = TF.bounds('1w', TF.cid(np.array([mn('2026-12-09T10:00')]), '1w'))
check('2c. a week starts on Monday 00:00 UTC', int(wk[0][0]) == mn('2026-12-07T00:00') and int(wk[1][0]) == mn('2026-12-14T00:00'))
b2 = TF.bounds('2M', TF.cid(np.array([mn('2026-12-09T10:00')]), '2M')); b4 = TF.bounds('4M', TF.cid(np.array([mn('2026-12-09T10:00')]), '4M')); b6 = TF.bounds('6M', TF.cid(np.array([mn('2026-03-09T10:00')]), '6M')); b1 = TF.bounds('1M', TF.cid(np.array([mn('2024-02-29T23:59')]), '1M'))
check('2d. months are the calendar\'s: 2M = Nov-Dec, 4M = Sep-Dec, 6M = Jan-Jun, February of a leap year ends on the 29th',
      (int(b2[0][0]), int(b2[1][0])) == (mn('2026-11-01T00:00'), mn('2027-01-01T00:00')) and (int(b4[0][0]), int(b4[1][0])) == (mn('2026-09-01T00:00'), mn('2027-01-01T00:00'))
      and (int(b6[0][0]), int(b6[1][0])) == (mn('2026-01-01T00:00'), mn('2026-07-01T00:00')) and (int(b1[0][0]), int(b1[1][0])) == (mn('2024-02-01T00:00'), mn('2024-03-01T00:00')))
y8 = TF.bounds('8Y', TF.cid(np.array([mn('2026-12-09T10:00')]), '8Y')); y3 = TF.bounds('3Y', TF.cid(np.array([mn('2026-12-09T10:00')]), '3Y'))
check('2e. years: 8Y = 2024-2031, 3Y = 2025-2027', (int(y8[0][0]), int(y8[1][0])) == (mn('2024-01-01T00:00'), mn('2032-01-01T00:00')) and (int(y3[0][0]), int(y3[1][0])) == (mn('2025-01-01T00:00'), mn('2028-01-01T00:00')))
h10 = TF.cid(np.array([mn('2026-12-09T00:00'), mn('2026-12-09T09:59'), mn('2026-12-09T10:00')]), '10h'); h3 = TF.bounds('3h', TF.cid(np.array([mn('2026-12-09T10:00')]), '3h'))
check('2f. 3 hours start at 00, 03, 06 ... UTC; 10 hours count from the epoch and so do not start at midnight', int(h3[0][0]) == mn('2026-12-09T09:00') and len(set(h10.tolist())) >= 2)

# ---------------------------------------------------------------- 3. what nests in what
check('3a. 10 minutes do not nest in 15, 10 hours do not nest in a day, weeks do not nest in months or years, 4 months do not nest in 6',
      not TF.nests('15m', '10m') and not TF.nests('1d', '10h') and not TF.nests('1M', '1w') and not TF.nests('1Y', '1w') and not TF.nests('6M', '4M') and not TF.nests('1w', '2d') and not TF.nests('1w', '3d') and not TF.nests('1h', '1h'))
check('3b. and what does: 5m in 15m, 1h in 3h, 1d in 1w and in 1M, 2M in 1Y, 1Y in 8Y, 3d in 3w (and only there), 1m in everything', TF.nests('3w', '3d') and TF.nests('15m', '5m') and TF.nests('3h', '1h') and TF.nests('1w', '1d') and TF.nests('1M', '1d') and TF.nests('1Y', '2M') and TF.nests('8Y', '1Y') and all(TF.nests(p, '1m') for p in TF.NAMES[1:]))
check('3c. the default way down from a frame', TF.ladder('1h') == ('15m', '5m', '1m') and TF.ladder('1d') == ('6h', '2h', '30m') and TF.ladder('1Y') == ('4M', '1M', '1d') and TF.children('15m') == ('5m', '1m'), (TF.ladder('1h'), TF.ladder('1d'), TF.ladder('1Y')))
truth = {}
for p in TF.NAMES:                                                            # the rule against brute force: a child nests when no child candle crosses a parent border
    for c in TF.NAMES:
        if p == c or TF.LEN_MIN[c] >= TF.LEN_MIN[p]: continue
        kc = TF.cid(samp, c); t0, t1 = TF.bounds(c, kc); truth[(p, c)] = bool(np.array_equal(TF.cid(t0, p), TF.cid(t1 - 1, p)))
wrong = [k for k, v in truth.items() if v != TF.nests(*k)]
check('3d. nests() agrees with the calendar itself for every pair of frames over 15 years', not wrong and len(truth) == 378, wrong[:6])

# ---------------------------------------------------------------- 4. nothing is lost
n = 1200 * 1440; em = d0 * 1440 + 757 + np.arange(n, dtype=np.int64); keep = rng.random(n) > .04; keep[300_000:309_000] = False; em = em[keep]; m = len(em)
c = 100 * np.exp(np.cumsum(rng.normal(0, .0009, m))); o = np.r_[100., c[:-1]]; h = np.maximum(o, c) * (1 + rng.random(m) * 6e-4); l = np.minimum(o, c) * (1 - rng.random(m) * 6e-4)
h = np.round(h, 2); l = np.round(l, 2); o = np.clip(np.round(o, 2), l, h); c = np.clip(np.round(c, 2), l, h)       # two decimals, so equal highs in different minutes do happen
vs = np.rint(rng.random(m) * 3e8).astype(np.int64); vs[rng.random(m) < .12] = 0; flag = (vs == 0).astype(np.uint8)
R = {nm: TF.resample(em, o, h, l, c, vs, nm, flag) for nm in TF.NAMES}
pairs = [(p, ch) for p in TF.NAMES for ch in TF.NAMES if TF.nests(p, ch)]; bad = []
for p, ch in pairs:
    M = TF.merge(R[ch], p)
    for f in ('cid', 't0', 't1', 'o', 'h', 'l', 'c', 'vs', 'n', 'n_trade', 'n_exp', 'ih', 'il', 'tie', 'lbh', 'hbl', 'dd_in', 'ru_in'):
        if not np.array_equal(M[f], R[p][f]): bad.append((p, ch, f))
check('4a. resample(minutes, P) == merge(resample(minutes, C), P), every field, bit for bit, for every nesting pair', not bad and len(pairs) == 291, (len(pairs), bad[:5]))
check('4b. the volume and the minute counts are conserved in every frame', all(int(R[nm]['vs'].sum()) == int(vs.sum()) and int(R[nm]['n'].sum()) == m and int(R[nm]['n_trade'].sum()) == int((flag == 0).sum()) for nm in TF.NAMES))
r = R['1h']; g = np.flatnonzero(r['n'] == 60)[5]; sel = (em >= r['t0'][g]) & (em < r['t1'][g]); hh, ll, ee, oo = h[sel], l[sel], em[sel], o[sel]
ih = int(ee[np.argmax(hh)]); il = int(ee[np.argmin(ll)])
run_hi = np.maximum.accumulate(hh); run_lo = np.minimum.accumulate(ll); dd = max(float((1 - ll[1:] / run_hi[:-1]).max()), float((1 - ll / oo).max())); ru = max(float((hh[1:] / run_lo[:-1] - 1).max()), float((hh / oo - 1).max()))
check('4c. inside a candle, against a plain reading of its 60 minutes: first minute of the high and of the low, the low before the high, the high before the low',
      r['o'][g] == oo[0] and r['h'][g] == hh.max() and r['l'][g] == ll.min() and int(r['ih'][g]) == ih and int(r['il'][g]) == il and r['lbh'][g] == ll[ee <= ih].min() and r['hbl'][g] == hh[ee <= il].max())
check('4d. the deepest fall and the largest rise inside it (a minute\'s own high is not set against its own low: only what is certain)', abs(r['dd_in'][g] - dd) < 1e-15 and abs(r['ru_in'][g] - ru) < 1e-15, (r['dd_in'][g], dd, r['ru_in'][g], ru))
first_hi = all(int(R['1d']['ih'][i]) == int(em[(em >= R['1d']['t0'][i]) & (em < R['1d']['t1'][i])][np.argmax(h[(em >= R['1d']['t0'][i]) & (em < R['1d']['t1'][i])])]) for i in range(40, 80))
check('4e. when the same high is printed twice, the FIRST minute is the one kept (40 day candles at two decimals)', first_hi)
# the colour of a candle does not tell which end came first: count the candles where the old assumption would be wrong
r = R['1h']; ok = (r['n'] > 1) & (r['tie'] == 0); green = r['c'] > r['o']; low_first = r['il'] < r['ih']; wrong_share = float(((green != low_first) & ok & (r['c'] != r['o'])).sum() / max(1, (ok & (r['c'] != r['o'])).sum()))
check('4f. the order of the high and the low is measured: "a green candle made its low first" is false for a real share of candles', .05 < wrong_share < .6, round(wrong_share, 3))

# ---------------------------------------------------------------- 5. one minute, empty candles, rolling windows, sample size
mr = TF.minute_rows(em[:5], o[:5], h[:5], l[:5], c[:5], vs[:5], flag[:5])
check('5a. inside one minute the order is not known: a tie, never a guess', bool(np.all(mr['tie'] == 1) and np.array_equal(mr['ih'], mr['il']) and np.array_equal(mr['lbh'], l[:5]) and np.array_equal(mr['hbl'], h[:5])))
F = TF.fill_empty(R['5m'], '5m'); e = np.flatnonzero(F['n'] == 0)
check('5b. a candle with no minute is kept as a row at the close before it, and the frame then holds every candle', len(e) > 1000 and len(F['cid']) == int(F['cid'][-1] - F['cid'][0] + 1) and bool(np.all(F['o'][e] == F['c'][e - 1]) and np.all(F['h'][e] == F['l'][e]) and np.all(F['vs'][e] == 0) and np.all(F['ih'][e] == -1))
      and bool(np.array_equal(TF.merge(F, '1h')['dd_in'], R['1h']['dd_in'])), len(e))
D = TF.fill_empty(R['1d'], '1d'); W = TF.rolling(D, 7, 1); k = 100; seg = {f: D[f][k:k + 7] for f in D}
one = TF.merge(dict(seg, t0=np.full(7, seg['t0'][0])), '1Y') if TF.cid(seg['t0'][:1], '1Y')[0] == TF.cid(seg['t0'][-1:], '1Y')[0] else None
check('5c. a rolling window of 7 day candles is the candle those 7 days would make, starting on any day', len(W['o']) == len(D['o']) - 6 and W['o'][k] == seg['o'][0] and W['c'][k] == seg['c'][-1] and W['h'][k] == seg['h'].max() and W['l'][k] == seg['l'].min()
      and int(W['t0'][k]) == int(seg['t0'][0]) and int(W['t1'][k]) == int(seg['t1'][-1]) and (one is None or (W['ih'][k] == one['ih'][0] and W['dd_in'][k] == one['dd_in'][0] and W['lbh'][k] == one['lbh'][0])))
span = 15.3 * 525960
check('5d. the honest sample size: 15 years hold about 800 weeks, 15 years, under 2 candles of 8 years; under 10 is "not decided"',
      780 < TF.n_eff(span, '1w') < 810 and 15 < TF.n_eff(span, '1Y') < 16 and TF.n_eff(span, '8Y') < 2 and TF.sample_verdict(800) == 'נמדד' and TF.sample_verdict(15) == 'מדווח בלבד' and TF.sample_verdict(1.9) == 'לא הוכרע')
src = open(os.path.join(APP, 'tf28.py'), encoding='utf-8').read().split('"""', 2)[2]
check('5e. the registry reads no file and opens no socket: it imports numpy and numba and nothing else', sorted(l.strip() for l in src.splitlines() if l.startswith(('import ', 'from '))) == ['from numba import njit', 'import numpy as np'] and ' open(' not in src)
print('FAILED: ' + str(len(fails)) + ': ' + ' | '.join(fails) if fails else 'ALL PASS'); sys.stdout.flush(); os._exit(1 if fails else 0)
