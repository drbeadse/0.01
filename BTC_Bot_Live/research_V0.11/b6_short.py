"""research_V0.11 batch B6 (PREREG.md section 9): the short leg at real venues.

Entries and counted trials (ids as in out/power.csv where the entry is statistical):
  B6.1 venue_decision_integrated-H1 (family `descriptive`, 4 runs, no pass bar): B6.1-HL, B6.1-OKX, B6.1-OKX-Earn, B6.1-Aplus
  B6.2 volatility_regimes-H4 (F-SHORT, 2 arms):                                    B6.2-S (vol-scaled), B6.2-Q (squeeze skip)
  B6.3 short_leg_small_venue-H3 (deterministic):  ADL / forced-close robustness
  B6.4 instruments_venues-H11V (deterministic):   the 50% short at each venue's real lot rules
  B6.5 instruments_venues-H12V (deterministic):   split-venue friction (B6.5-split) and the delay-only arm (B6.5-delay, listed as an arm)
  plus one infrastructure key (the neutral-hook equivalence check, the shared V7ns and S1-venue reference runs; D-L7 convention) and one
  vault_open (S3 outcomes are read, kill-only and reported).
Seeds 20261216 + 61..65 (lib.seed_of(60 + i) for B6.i, the convention of B1, B3 and B7). At most 2 worker processes.

Everything below was fixed before the registered run (PREREG 2.13): the pipeline was developed on synthetic engine paths and synthetic
5-minute bars with a throw-away register (`dev`); the engine copy was checked only for equivalence with lib's engines with neutral hooks
(`check`: it prints only the largest differences, no outcome); one run on real data; results written once. Choices the PREREG text leaves
open (D-B6-*; repeated in RESULTS_B6.md):

D-B6-1 ENGINE. lib_engine has two engines: run_short (the short leg, ilib_r port; the core minimum is the frozen fixed 10 USD) and run
  (hook (ii): CEX.IO's price-dependent minimum, the 2.6 default at 85 and 250 USD, but no short leg). B6 needs both at once, plus four
  hooks no lib engine has. This module therefore builds its own engine by the same counted source transformation: the frozen engine,
  then lib_engine.SHORT_PATTERNS unchanged (imported, not copied), then the B6 patterns below, each counted (exactly one match). New
  hooks, neutral by default: (a) the minimum-order hook (ii) as in lib_engine.ENGINE_PATTERNS (minabs, minbtc); (b) SM, a per-bar
  multiplier on the size of a NEW short (B6.2-S scales by it; SM = 0 skips the opening, B6.2-Q; an open short is never resized, as V7's
  own short is sized once at entry); (c) X[18], a fixed USD fee charged at each collateral move (short open and rule close; B6.5);
  (d) X[19] = 1 pays the cash yield only on idle cash (cash minus the reserved collateral) and YX adds a per-day rate that may be
  negative (B6.1 OKX + Earn hazard); (e) in simulate, an SH override (B6.5's one-day delay) and a core-target hook E5 -> f(E5) applied
  after SH is computed (B6.5's parked perp sub-account holds no core). Equivalence (registered run, `check`): with neutral hooks and
  the fixed 10 USD minimum the engine equals lib_engine.run_short on the neutral and on an HL-like X (max relative difference of daily
  value < 1e-9), and with short = 0 and hook (ii) it equals the L.5 V7ns benchmark at 85 and 1,000 USD (2014-01-01 start).
D-B6-2 RUNS PER WINDOW. Every series is a fresh engine run that starts flat on its window's first day at the stated capital and is cut at
  the window's end (D-L18: the 2014-start L.5 paths describe a grown account): stress 2018-01-01..2019-12-31 under each funding stress
  ((i) zero, (ii) the short pays 10%/yr: -0.10/365 per day credited for 2018-01-01..2019-12-31), S1 2020-01-01..2021-12-31, S2
  2022-01-01..2025-12-08, S3 2025-12-09..2026-12-08 (kill-only, reported). Funding: Binance BTCUSDT daily sums (lib inputs) from
  2020-01; Hyperliquid daily sums of the hourly rates from 2023-05-12 with Binance before (B6.1); OKX = the Binance-funding proxy.
  The engine credits day D's funding sum at the first bar of D + 1 (frozen convention). No interest on cash (V7ns is no_rf; the bot
  earns none), except B6.1's OKX + Earn yield.
D-B6-3 MINIMUM ORDERS. Core at CEX.IO (V7ns, the B6.1 benchmark, A+, the B6.2-B6.5 cores): lib_engine.min_rule_X(capital) (85 and
  250 USD: max(10 USD, 0.00026 BTC x price); 1,000 USD and above: the fixed 10 USD, as 2.6 and lib). Cores at another venue (B6.1 HL
  and OKX arms): max(10 USD (V7's own rule), the venue's spot minimum) = 10 USD (HL 10 USD; OKX minSz 0.00001 BTC, gap note Q1).
  The short's lot step and floor are the venue's (X[17], X[11], X[12]): HL step 0.00001 BTC, floor 10 USD; OKX step and minimum
  0.0001 BTC; CEX.IO Margin 0.00026 BTC and 10 USD (gap study venue_core_runs.py).
D-B6-4 B6.1 ARMS (venue_core_runs.py settings): core-only (share = 0), short = V7's 50% when the target <= 25%, collateral reserved,
  Binance premium basis on for the perps. HL: spot 0.07% + 1 bp, perp 0.045% + 1 bp, HL funding (Binance before 2023-05-12). OKX:
  spot 0.10% + 1 bp, swap 0.05% + 1 bp ([?] as the gap study), Binance-funding proxy. OKX + Earn: as OKX plus the OKX USDT lending
  rate (daily mean of lendingRate, 0 before its first day) x 0.9 on IDLE cash (cash minus the reserved collateral; the gap study paid
  it on all cash) minus hazard 2%/yr x LGD 50% (a -1%/yr daily rate on the same idle cash from the first lending day). A+: CEX.IO 0% +
  2.5 bp core (the gap study's measured slippage for CEX.IO), Margin short 0.10% + 2.5 bp per side, borrow 10%/yr, no funding, no
  basis, USD-USDT conversion 3.1 bp per leg. Benchmark: core-only V7ns at cex0 (0% + 2 bp, share 0, no short). Report at 85 (primary),
  250 and 1,000 USD per window, and a reconciliation window IS 2018-01-01..2025-12-08 (the gap study's) with the PREREG settings and,
  at 85 USD, with the gap study's own settings (frozen 10 USD core minimum everywhere, yield on all cash, no hazard; OKX funding is
  still the proxy: no OKX history can be fetched). Delta Sharpe: lib_stats.paired_boot(stat='sharpe', mean_block=20, B=5000, seed).
D-B6-5 B6.2. Core = V7ns (share = 1, range bid on). Short: HL lot rules, collateral reserved, basis on, Binance funding (proxy for the
  windows of B6 shared). Cost levels: (c1) core cex0 (0% + 2 bp), perp 0.045% + 2 bp; (c2) core cex10 (0.10% + 2 bp), perp 0.10% +
  2 bp ("HL-like costs and 0.10%"). sigma-hat = lib.sigma_hat (EWMA before the switch date, har5_cal_bc from it); the value at origin
  t is the forecast for t + 1 and acts on the decision of t + 1 (lib_engine.bar_of_day). sigma* = the expanding median of sigma-hat
  over its whole history (2.5: computed over the whole span; first value 2011-08). S: new short sized x min(1, sigma*_t / sigma-hat_t).
  Q: no new short while sigma-hat_t > its expanding 90th percentile (the short opens on the first later decision with SH on and the
  gate off). "Gain" = CAGR(V7ns + short) - CAGR(V7ns), same window and cost level; "keeps >= 90% of the gain" is read as gain_arm >=
  gain_unscaled - 0.1 |gain_unscaled| (equal to >= 0.9 x gain when the gain is positive; defined when it is not). Short-leg daily
  P&L = the engine's short accumulators (price incl. the unrealized change, funding/borrow, fees, conversion and transfer fees, basis,
  liquidation fee) / the previous day's account value; worst 3-day (30-day) loss = the minimum rolling 3-day (30-day) sum inside the
  window. "Worst 3-day loss >= 30% smaller": worst3_arm >= 0.7 x worst3_unscaled (both negative). Account CVaR 5%: paired stationary
  bootstrap of the account's daily returns, arm vs unscaled (lib_stats.paired_boot, 5,000 draws, Politis-White block, floor 10),
  p < 0.05 and t >= 3.8. All three own conditions at both cost levels in S1 and S2, at 85 USD (2.6 primary; 1,000 USD reported).
  Family F-SHORT (2 arms, both here): per window, SPA (lib_stats.spa) over the four arm x cost cells of d_t = min(r_u, 0)^2 -
  min(r_a, 0)^2 (2.8), p < 0.10; then Holm (primary for every family after D6.2's result, out/D6/family_test_primary.json) over
  the two arms' p-values, each arm's p = the largest over its two cost cells of the one-sided fixed-b HAC p of mean d_t; StepM
  reported. DSR >= 0.95 on each S2 cell (2.8: a pass changes the short's forward-shadow spec, a shadow configuration; L.11 did not
  plant it, which can only overstate power), N = the register's F-SHORT count + 1 (BACKFILL carry), var_sr = the measured
  cross-cell variance of the per-day Sharpe of d_t floored at 1/n. PBO: fewer than 4 arms, not computed (2.8). S3 (2.3): the S3
  Delta-CVaR must be > 0 at both cost levels ("S3 kill not applicable" where the arm's account equals the unscaled one on every S3
  day: its signal never acted); stress: a Delta-CVaR < 0 under either stress at either cost level kills (a zero is not a reversal).
  Label (out/power.csv): descriptive-shadow, so a pass creates only the forward-shadow spec change, no owner proposal (2.12).
  Diagnostic: the sign of corr(r_t, dlogRV5_t+1) by year from D13.1 (out/D13/D13_1_asymmetry_by_year.csv), printed with D13's label.
D-B6-6 S1-VENUE REFERENCE (B6.3-B6.5): V7ns core at CEX.IO (share 1, cex0, hook (ii)) plus V7's 50% short at Hyperliquid (perp 0.045%
  + 1 bp, HL lot rules, HL funding with Binance before 2023-05-12, basis, collateral reserved). "S1's gain" = the 2020-2021 gain
  (B6 shared), stressed 2018-2019 gains printed beside it; S2, S1 + S2 (2020-01-01..2025-12-08) and S3 reported. If the S1 gain is not
  positive, a decision rule stated as a share of the gain is recorded "not decidable on S1 (no gain to keep)".
D-B6-7 B6.3. V7 short crash days: days with a short open at the day's end in the reference run (85 USD) and (min 5-minute low of the
  engine day) / (open of its first 5-minute bar) - 1 <= -8%. Forced close at a uniformly drawn 5-minute bar between the first bar after
  the short's entry (the day's first bar when it was opened earlier) and the bar of the day's low (200 draws a day, seed_of(63) + day
  ordinal), at that bar's close; re-entry of the same quantity at the close 1 bar (5 min) or 12 bars (1 h) later, capped at the next
  day's decision bar, or at the next day's decision bar ("next UTC open"). If the reference closes its short at that decision (V7's
  rule), the forced-out path does not re-enter. ADL - hold = q (P_reentry - P_close) - extra fees (perp fee on the forced close and on
  the re-entry) - the day's funding missed when out at the next day's first bar; basis ignored. Variant: closed at the day's low, no
  re-entry for 24 h (288 bars). Share of the gain lost = - sum over the window's crash days of the draw-mean (ADL - hold) / the
  previous day's account value, divided by the reference's arithmetic short-leg gain over the window (sum of the daily short-leg P&L
  over the previous day's value); pts/yr beside it. OI-collapse tag: B1.4's registered OI-flush detector (b1_crash.oi_flush_days,
  copied here) on the crash days (2020-09+ data; its 365-day burn-in means no tag before 2021-09-01).
D-B6-8 B6.4. The reference's costs and funding at every venue (only the lot rule differs): Binance step 0.001 BTC, floor 50 or 100 USDT;
  Bybit 0.001, floor 5 or 100; OKX 0.0001 (minimum one step); Kraken 0.0001; Hyperliquid 0.00001 step, 10 USD floor (= the reference);
  Coinbase US 0.01. Share of S1's gain kept = (CAGR(lot) - CAGR(V7ns)) / (CAGR(divisible) - CAGR(V7ns)), same size and window; sizes
  85, 250, 1,000 USD in every window, plus 500, 2,000, 5,000, 10,000 USD in S1 only to locate the smallest account with >= 80% kept.
D-B6-9 B6.5. Split = the reference with SH shifted by one UTC day (the short opens and closes one decision late), a transfer fee F in
  {1, 3.6, 7} USD at each of the 2 moves of an episode (X[18]) and a conversion cost c in {0, 0.10, 0.25}% of the collateral moved
  (X[4]: notional at open, collateral plus P&L at close). Parking: two sub-accounts without rebalancing, V7ns on half the capital at
  CEX.IO and the other half as collateral at the perp venue shorting 1x its own equity when V7's signal is on (one initial move of
  F + c x half the capital, taken off the parked half's path by proportional scaling). Single venue = B6.1's HL arm. Sizes 85, 250,
  1,000 USD in every window, plus 500, 2,000, 5,000 in S1 and S2 for the break-even size (the smallest size at which the split's
  Delta CAGR vs V7ns, and vs single venue, is >= 0; log-size interpolation between grid points). Delay-only: the split at F = 0,
  c = 0 (SH shifted by one day, HL funding), 85 and 250 USD; "keeps >= 80% of the gain" on S1's gain, worst episode (short-leg P&L
  of an episode over the account value before it) no worse than the reference's by more than 2 points of equity.
D-B6-10 DOWNLOADS. lib.dl sends urllib's default User-Agent; www.okx.com's lending-rate history refused it (HTTP 403 on the second
  page) while a generic client name is answered. dl_b6 below is a corrected copy of lib.dl (same allowed hosts, cache directory,
  budget and log line in out/downloads.jsonl) with a generic User-Agent; lib.py is not edited. Hyperliquid funding came through lib.
D-B6-11 DATA COVERAGE. The local Binance funding and premium caches (lib inputs) end 2026-11-30, so in Binance-funded designs the last 8
  days of S3 carry zero funding and zero premium (S3 is kill-only and reported); Hyperliquid funding runs to 2026-12-09. The premium
  series has 37 zero days inside 2020-01..2026-11 (lib's short_bars fills missing days with 0); the basis term they touch is of the
  order of the premium itself (about 0.01-0.1% of notional) and is inherited from lib's short engine unchanged.
D-B6-12 BORDERLINE (coordinator decision on A5). B6 uses no 2.7 registry event; B6.3's crash days are the entry's own (open-to-low
  <= -8%). Its borderline set (short days with open-to-low within +-0.25 points of -8%) is printed beside its result all the same.
"""
import os, sys, json, time, math, inspect, hashlib, urllib.request, urllib.parse
sys.dont_write_bytecode = True
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib, lib_engine as LE, lib_stats as LS

OUTD = os.path.join(lib.OUT, 'B6')
T = lib.T
B_BOOT = 5000
SEEDS = {f'B6.{i}': lib.seed_of(60 + i) for i in range(1, 6)}
LOGF = None
NWORK = 2

WRUN = {'stress0': ('2018-01-01', '2019-12-31', 'zero'), 'stress10': ('2018-01-01', '2019-12-31', 'pay10'),
        'S1': ('2020-01-01', '2021-12-31', 'real'), 'S2': ('2022-01-01', '2025-12-08', 'real'), 'S3': ('2025-12-09', '2026-12-08', 'real'),
        'IS': ('2018-01-01', '2025-12-08', 'zero')}
WMAIN = ('stress0', 'stress10', 'S1', 'S2', 'S3')
CAPS = (85., 250., 1000.)

ARMS = [('B6.1-HL', 'B6.1', 'venue_decision_integrated-H1', 'descriptive'), ('B6.1-OKX', 'B6.1', 'venue_decision_integrated-H1', 'descriptive'),
        ('B6.1-OKX-Earn', 'B6.1', 'venue_decision_integrated-H1', 'descriptive'), ('B6.1-Aplus', 'B6.1', 'venue_decision_integrated-H1', 'descriptive'),
        ('B6.2-S', 'B6.2', 'volatility_regimes-H4', 'F-SHORT'), ('B6.2-Q', 'B6.2', 'volatility_regimes-H4', 'F-SHORT'),
        ('B6.3', 'B6.3', 'short_leg_small_venue-H3', 'deterministic'), ('B6.4', 'B6.4', 'instruments_venues-H11V', 'deterministic'),
        ('B6.5-split', 'B6.5', 'instruments_venues-H12V', 'deterministic'), ('B6.5-delay', 'B6.5', 'instruments_venues-H12V', 'deterministic')]

def log(*a):
    s = time.strftime('%H:%M:%S') + ' ' + ' '.join(str(x) for x in a)
    print(s, flush=True)
    if LOGF:
        with open(LOGF, 'a') as f: f.write(s + '\n')

def code_files():
    fs = [os.path.join(HERE, f) for f in ('lib.py', 'lib_stats.py', 'lib_engine.py', 'b6_short.py')]
    fs += [os.path.join(lib.SNAP, m + '.py') for m in ('magnitude', 'histstore', 'trials')] + [os.path.join(lib.FROZEN, 'reverse_bot_v7.py')]
    return fs

def jsonable(x):
    if isinstance(x, dict): return {str(k): jsonable(v) for k, v in x.items() if not str(k).startswith('_')}
    if isinstance(x, (list, tuple)): return [jsonable(v) for v in x]
    if isinstance(x, (np.floating,)): return None if not np.isfinite(x) else float(x)
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, float): return None if not math.isfinite(x) else x
    if isinstance(x, (pd.Timestamp,)): return str(x)
    if isinstance(x, np.ndarray): return [jsonable(v) for v in x.tolist()]
    return x

# ===================================================================================================================== downloads (D-B6-10)
def dl_b6(url, name=None):
    """corrected copy of lib.dl (allowed hosts, DLCACHE, budget, log line) with a generic User-Agent (www.okx.com refuses urllib's)"""
    host = urllib.parse.urlparse(url).hostname
    if host not in lib.ALLOWED_HOSTS: raise RuntimeError(f'host not allowed: {host}')
    name = name or hashlib.sha256((url + json.dumps({})).encode()).hexdigest()[:24] + '_' + os.path.basename(urllib.parse.urlparse(url).path)[:60]
    p = os.path.join(lib.DLCACHE, host, name)
    if os.path.exists(p): return p
    os.makedirs(os.path.dirname(p), exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (research client)', 'Accept': 'application/json'})
    last = None
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=120) as r: b = r.read()
            break
        except Exception as e:
            last = e; time.sleep(2 + 3 * k)
    else: raise RuntimeError(f'download failed: {url}: {last}')
    lib._DL_BYTES[0] += len(b)
    if lib._DL_BYTES[0] > lib.DL_BUDGET: raise RuntimeError('download budget of this batch exceeded')
    with open(p + '.tmp', 'wb') as f: f.write(b)
    os.replace(p + '.tmp', p)
    with open(os.path.join(lib.OUT, 'downloads.jsonl'), 'a') as f:
        f.write(json.dumps(dict(url=url, post=None, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), bytes=len(b), sha256=lib.sha256_bytes(b),
                                file=os.path.relpath(p, lib.DLCACHE), via='b6_short.dl_b6 (generic User-Agent, D-B6-10)')) + '\n')
    return p

def okx_lending_b6(ccy='USDT', pages=1000):
    """port of lib.okx_lending through dl_b6"""
    out = {}; after = ''
    for _ in range(pages):
        p = dl_b6(f'https://www.okx.com/api/v5/finance/savings/lending-rate-history?ccy={ccy}&limit=100' + (f'&after={after}' if after else ''))
        d = json.load(open(p)).get('data', [])
        if not d: break
        for x in d: out[int(x['ts'])] = (float(x['rate']), float(x['lendingRate']))
        na = min(int(x['ts']) for x in d)
        if after and na >= int(after): break
        after = str(na); time.sleep(.25)
    x = pd.DataFrame.from_dict(out, orient='index', columns=['rate', 'lendingRate']).sort_index(); x.index = pd.to_datetime(x.index, unit='ms', utc=True); return x

HL_CSV = os.path.join(lib.CACHE, 'b6_hl_funding.csv'); OKX_CSV = os.path.join(lib.CACHE, 'b6_okx_lending.csv')

def ms_of(ix): return np.asarray((pd.DatetimeIndex(ix) - pd.Timestamp(0, tz='UTC')) // pd.Timedelta(milliseconds=1), dtype=np.int64)

def fetch():
    if not os.path.exists(HL_CSV):
        hl = lib.hl_funding('2023-05-12', '2026-12-10')
        pd.DataFrame({'t': ms_of(hl.index), 'rate': hl.values}).to_csv(HL_CSV, index=False)
    if not os.path.exists(OKX_CSV):
        ok = okx_lending_b6('USDT')
        pd.DataFrame({'ts': ms_of(ok.index), 'rate': ok.rate.values, 'lendingRate': ok.lendingRate.values}).to_csv(OKX_CSV, index=False)
    return HL_CSV, OKX_CSV

# ===================================================================================================================== the B6 engine (D-B6-1)
NXB = 20
TFEE, IDLE = 18, 19
ENG_B6_PATTERNS = [
    ('def engine_i(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, X, pO, pV, DH):',
     'def engine_b6(H, L, C, Vo, Vd, E5, newday, day, s, e, nd, cap0, fm, ft, slip, eps, capd, caps, ws, bL, okb, share, Nb, rh0, dep, yld, SH, shs, fund, pf, X, pO, pV, DH, SM, YX, _minabs, _minbtc):'),
    # (a) minimum-order hook (ii), as lib_engine.ENGINE_PATTERNS (without minfrac and the bid mask)
    ('            if q > 0 and n >= 10:\n', '            if q > 0 and n >= max(_minabs, _minbtc * lv_):\n'),
    ('            if abs(d_) >= .02 * Wc and abs(d_) >= 10:\n', '            if abs(d_) >= .02 * Wc and abs(d_) >= max(_minabs, _minbtc * C[t]):\n'),
    ('                if abs(d_) >= 10:\n', '                if abs(d_) >= max(_minabs, _minbtc * C[t]):\n'),
    ('            if n >= 10:\n', '            if n >= max(_minabs, _minbtc * C[t] * np.exp(-bL[t])):\n'),
    # (b) size multiplier / skip of a new short
    ('            elif sq == 0. and SH[t] and shs > 0 and halt == 0:\n                Wd = cash + (btc + q_) * C[t]; sq = shs * Wd / C[t]\n',
     '            elif sq == 0. and SH[t] and shs > 0 and halt == 0 and SM[t] <= 0.:\n                a_ev[day[t]] = 8\n'
     '            elif sq == 0. and SH[t] and shs > 0 and halt == 0:\n                Wd = cash + (btc + q_) * C[t]; sq = shs * SM[t] * Wd / C[t]\n'),
    # (c) fixed fee per collateral move: at the opening and at the rule close
    ('                    if X[4] > 0:\n                        cv = M_ * X[4]; cash -= cv; a_cv[dd_] -= cv\n',
     '                    if X[4] > 0:\n                        cv = M_ * X[4]; cash -= cv; a_cv[dd_] -= cv\n'
     '                    if X[18] > 0:\n                        cash -= X[18]; a_cv[dd_] -= X[18]\n'),
    ('                if X[4] > 0:\n                    cv = max(M_ + sq * (sent - C[t]), 0.) * X[4]; cash -= cv; a_cv[dd_] -= cv\n                sq = 0.; M_ = 0.\n',
     '                if X[4] > 0:\n                    cv = max(M_ + sq * (sent - C[t]), 0.) * X[4]; cash -= cv; a_cv[dd_] -= cv\n'
     '                if X[18] > 0:\n                    cash -= X[18]; a_cv[dd_] -= X[18]\n                sq = 0.; M_ = 0.\n'),
    # (d) yield on idle cash only, plus a per-day rate that may be negative
    ('            g = cash * yld[t]; cash += g; earned += g; intd[day[t]] += g\n',
     '            g = (max(cash - M_, 0.) if X[19] > 0 else cash) * (yld[t] + YX[t]); cash += g; earned += g; intd[day[t]] += g\n'),
]
SIM_B6_PATTERNS = [
    ('def simulate(', 'def simulate_b6(_X, _pO, _pV, _DH, _SM, _YX, _O, '),
    ("SH = (E5 <= p['short_below']) & np.isfinite(E5);",
     "SH = (E5 <= p['short_below']) & np.isfinite(E5); SH = SH if _O.get('SH') is None else _O['SH'](SH, I); E5 = E5 if _O.get('f') is None else _O['f'](E5, I);"),
    ('R = engine(', 'R = _ENG('),
    ("float(p['perp_cost']))", "float(p['perp_cost']), _X, _pO, _pV, _DH, _SM, _YX, float(_O.get('minabs', 10.)), float(_O.get('minbtc', 0.)))"),
    ('    (eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash,', '    _XA = R[38:]; R = R[:38]\n    (eq, xp, lt, lk, ls, lp, lq, lm, rr, rt, cash,'),
    ('funding_total=float(fdd.sum()))', 'funding_total=float(fdd.sum()), XA=_XA)'),
]

def _make_b6():
    es = inspect.getsource(LE.W7.engine.py_func)
    for a, b in LE.SHORT_PATTERNS:
        if es.count(a) != 1: raise RuntimeError(f'short pattern count {es.count(a)}: {a[:80]!r}')
        es = es.replace(a, b)
    for a, b in ENG_B6_PATTERNS:
        if es.count(a) != 1: raise RuntimeError(f'B6 engine pattern count {es.count(a)}: {a[:80]!r}')
        es = es.replace(a, b)
    ns = dict(LE.W7.__dict__); exec(compile(es, 'engine_b6', 'exec'), ns); eng = ns['engine_b6']
    ss = inspect.getsource(LE.W7.simulate)
    for a, b in SIM_B6_PATTERNS:
        if ss.count(a) != 1: raise RuntimeError(f'B6 simulate pattern count {ss.count(a)}: {a[:80]!r}')
        ss = ss.replace(a, b)
    ns2 = dict(LE.W7.__dict__); ns2['_ENG'] = eng; exec(compile(ss, 'simulate_b6', 'exec'), ns2)
    return ns2['simulate_b6']

SIMB6 = _make_b6()

# venue cost levels (fm = ft = the spot fee, slip = slippage per side); trips only matter with the range bid on
LE.EX['v_hl07'] = dict(fm=.0007, ft=.0007, slip=.0001)
LE.EX['v_ok10'] = dict(fm=.001, ft=.001, slip=.0001)
LE.EX['v_cexm'] = dict(fm=0., ft=0., slip=.00025)
TRIPS_OF = {'cex0': 'cex0', 'cex10': 'cex10', 'cex25': 'cex25', 'v_hl07': 'cex0', 'v_ok10': 'cex0', 'v_cexm': 'cex0'}

def X20(**kw):
    x = np.zeros(NXB); x[LE.F_ON] = 1.; x[LE.LEV] = 1.
    for k, v in kw.items(): x[k if isinstance(k, int) else getattr(LE, k) if hasattr(LE, k) else {'TFEE': TFEE, 'IDLE': IDLE}[k]] = v
    return x

def _run_b6(Xv, ex='cex0', start='2018-01-01', capital=85., basis=False, rf=None, fund=None, SM=None, YX=None, O=None, **kw):
    """the B6 engine (D-B6-1). Xv: length-20 X; SM, YX: per-bar arrays (None = neutral); O: minabs, minbtc, SH (SH -> SH), f (E5 -> E5)"""
    B = LE.inputs(); SB = LE.short_bars(); n = len(SB['DH'])
    pO = SB['PO'] if basis else SB['ZERO']; pV = SB['PV'] if basis else SB['ZERO']
    sm = np.ones(n) if SM is None else np.ascontiguousarray(SM, dtype=np.float64)
    yx = np.zeros(n) if YX is None else np.ascontiguousarray(YX, dtype=np.float64)
    rf_ = B['RF'] * 0. if rf is None else rf
    return SIMB6(np.asarray(Xv, dtype=np.float64), pO, pV, SB['DH'], sm, yx, dict(O or {}), B['I'], start=start, capital=capital, F=B['F'],
                 trips=B['trips'][TRIPS_OF[ex]], rf=rf_, exchange=ex, funding=(B['FUND'] if fund is None else fund), P=B['P'], **kw)

run_b6 = lib.guarded(_run_b6)

# ===================================================================================================================== input series
G = {}          # module-global inputs, built in the parent before the worker pool forks

def shift_sh_one_day(SH, I):
    """B6.5's delay: the short signal of each decision bar becomes that of the previous day's decision bar (opens and closes one day late)"""
    nb = np.flatnonzero(np.asarray(I['newday'])); day = np.asarray(I['day'])
    sh_day = np.zeros(len(I['idx']), bool); sh_day[day[nb]] = np.asarray(SH)[nb]
    sh_sh = np.r_[False, sh_day[:-1]]
    return sh_sh[day]

def e5_zero(E5, I):
    """the parked perp sub-account holds no core position (NaN targets stay NaN so the decision days are the engine's own)"""
    return np.where(np.isfinite(E5), 0., E5)

def daily_from_hourly(s):
    return s.resample('1D').sum()

def build_series(key_infra, synthetic=False):
    B = LE.inputs(); I = B['I']; idx = I['idx']
    FBN = B['FUND'].copy()
    d = pd.date_range('2017-12-31', '2019-12-30', freq='D', tz='UTC'); st = pd.Series(-.10 / 365., index=d)
    G['fund'] = {}
    G['fund']['bn|zero'] = FBN; G['fund']['bn|real'] = FBN
    G['fund']['bn|pay10'] = pd.concat([st, FBN[FBN.index > st.index[-1]]]).sort_index()
    h = pd.read_csv(HL_CSV); hs = pd.Series(h.rate.values, index=pd.to_datetime(h.t, unit='ms', utc=True)).sort_index()
    hs = hs[~hs.index.duplicated(keep='last')]; hld = daily_from_hourly(hs); hld = hld[hld.index >= T('2023-05-12')]
    FHL = pd.concat([FBN[FBN.index < hld.index[0]], hld]).sort_index()
    G['fund']['hl|zero'] = FHL; G['fund']['hl|real'] = FHL
    G['fund']['hl|pay10'] = pd.concat([st, FHL[FHL.index > st.index[-1]]]).sort_index()
    G['hl_info'] = dict(first=str(hs.index[0]), last=str(hs.index[-1]), hours=int(len(hs)), days=int(len(hld)))
    o = pd.read_csv(OKX_CSV); os_ = pd.Series(o.lendingRate.values, index=pd.to_datetime(o.ts, unit='ms', utc=True)).sort_index()
    od = os_.resample('1D').mean().dropna(); first_lend = od.index[0]
    G['rf_okx'] = od.reindex(idx).ffill().fillna(0.) * .9
    G['okx_info'] = dict(first=str(os_.index[0]), last=str(os_.index[-1]), rows=int(len(os_)), first_day=str(first_lend.date()),
                         mean_rate_x09=float(G['rf_okx'][G['rf_okx'].index >= first_lend].mean()))
    hz = pd.Series(np.where(idx >= first_lend, -.02 * .5 / 365., 0.), index=idx)
    G['yx_hazard'] = hz.values[np.asarray(I['day'])].astype(np.float64)
    # sigma-hat multipliers (B6.2)
    s, sw = lib.sigma_hat(key=key_infra); s = s.dropna()
    med = s.expanding().median(); q90 = s.expanding().quantile(.9)
    mS = np.minimum(1., med / s); gQ = (s > q90)
    mQ = pd.Series(np.where(gQ, 0., 1.), index=s.index)
    G['sigma'] = pd.DataFrame(dict(sigma=s, med=med, q90=q90, mS=mS, mQ=mQ))
    G['switch_date'] = str(sw.date()) if hasattr(sw, 'date') else str(sw)
    G['SM'] = {'one': None, 'S': np.nan_to_num(LE.bar_of_day(mS.reindex(idx)), nan=1.), 'Q': np.nan_to_num(LE.bar_of_day(mQ.reindex(idx)), nan=1.)}
    return G

# ===================================================================================================================== designs (run specs)
def min_core(cap): return LE.min_rule_X(cap)
VENUE_MIN = dict(minabs=10., minbtc=0.)
X_HL = dict(LOT=.00001, MINBTC=0., MINUSD=10., BASIS=1., RESERVE=1.)
B64_VENUES = {'Binance-50': (.001, .001, 50.), 'Binance-100': (.001, .001, 100.), 'Bybit-5': (.001, .001, 5.), 'Bybit-100': (.001, .001, 100.),
              'OKX': (.0001, .0001, 0.), 'Kraken': (.0001, .0001, 0.), 'Hyperliquid': (.00001, 0., 10.), 'Coinbase-US': (.01, .01, 0.), 'divisible': (0., 0., 0.)}
SPLIT_F = (1., 3.6, 7.); SPLIT_C = (0., .001, .0025)

def design(name, wmode, cap, gapmode=False):
    """-> dict of run_b6 arguments (names of global series resolved in the worker); wmode in zero, pay10, real"""
    fz = 'zero' if wmode == 'zero' else wmode
    if name in ('v7ns|c1', 'v7ns|c2'):
        ex = 'cex0' if name.endswith('c1') else 'cex10'
        return dict(X=X20(), ex=ex, kw=dict(short=0.), O=min_core(cap), basis=False)
    if name == 'core0':
        return dict(X=X20(), ex='cex0', kw=dict(short=0., share=0.), O=(dict(minabs=10., minbtc=0.) if gapmode else min_core(cap)), basis=False)
    if name.startswith('b61_'):
        v = name[4:]
        if v == 'hl':
            return dict(X=X20(**X_HL), ex='v_hl07', kw=dict(share=0., perp_cost=.00045 + .0001), fund=f'hl|{fz}', O=VENUE_MIN, basis=True)
        if v in ('okx', 'okxearn'):
            d = dict(X=X20(LOT=.0001, MINBTC=.0001, MINUSD=0., BASIS=1., RESERVE=1.), ex='v_ok10', kw=dict(share=0., perp_cost=.0005 + .0001), fund=f'bn|{fz}', O=VENUE_MIN, basis=True)
            if v == 'okxearn':
                d['rf'] = 'okx'; d['kw']['haircut'] = 0.
                if not gapmode: d['X'][IDLE] = 1.; d['YX'] = 'hazard'
            return d
        if v == 'aplus':
            return dict(X=X20(LOT=0., MINBTC=.00026, MINUSD=10., B_DAY=.10 / 365., F_ON=0., CONV=.00031, RESERVE=1., BASIS=0.), ex='v_cexm',
                        kw=dict(share=0., perp_cost=.001 + .00025), fund=f'bn|{fz}', O=(dict(minabs=10., minbtc=0.) if gapmode else min_core(cap)), basis=False)
    if name.startswith('b62_'):
        arm, cl = name[4:].split('|')
        return dict(X=X20(**X_HL), ex=('cex0' if cl == 'c1' else 'cex10'), kw=dict(perp_cost=(.00045 if cl == 'c1' else .001) + .0002), fund=f'bn|{fz}',
                    O=min_core(cap), basis=True, SM={'u': 'one', 's': 'S', 'q': 'Q'}[arm])
    if name == 'ref' or name.startswith('b64_'):
        st, mb, mu = B64_VENUES['Hyperliquid'] if name == 'ref' else B64_VENUES[name[4:]]
        return dict(X=X20(LOT=st, MINBTC=mb, MINUSD=mu, BASIS=1., RESERVE=1.), ex='cex0', kw=dict(perp_cost=.00045 + .0001), fund=f'hl|{fz}', O=min_core(cap), basis=True)
    if name.startswith('b65_split'):
        _, F, c = name.split('|'); d = design('ref', wmode, cap); d['X'][TFEE] = float(F); d['X'][LE.CONV] = float(c); d['Osh'] = 'delay'; return d
    if name == 'b65_park_core':
        return dict(X=X20(), ex='cex0', kw=dict(short=0.), O=min_core(cap), basis=False)
    if name == 'b65_park_perp':
        return dict(X=X20(**X_HL), ex='cex0', kw=dict(share=0., short=1., perp_cost=.00045 + .0001), fund=f'hl|{fz}', O=VENUE_MIN, basis=True, Of='zero')
    raise KeyError(name)

def run_capital(name, cap): return cap / 2. if name.startswith('b65_park') else cap

def resolve(d):
    """design dict -> run_b6 kwargs (global series looked up)"""
    k = dict(ex=d['ex'], basis=d.get('basis', False), O=dict(d.get('O', {})), **d['kw'])
    if d.get('fund'): k['fund'] = G['fund'][d['fund']]
    if d.get('rf') == 'okx': k['rf'] = G['rf_okx']
    if d.get('YX') == 'hazard': k['YX'] = G['yx_hazard']
    if d.get('SM'): k['SM'] = G['SM'][d['SM']]
    if d.get('Osh') == 'delay': k['O']['SH'] = shift_sh_one_day
    if d.get('Of') == 'zero': k['O']['f'] = e5_zero
    return k

# ===================================================================================================================== compact results
XA_NAMES = ['rpx', 'upx', 'rbs', 'ubs', 'fb', 'fee', 'cv', 'lq', 'ev']

def compact(r, a, b):
    """cut a run to [a, b]: daily value, short size, cash; the short leg's daily P&L components (USD) and event codes; order counts"""
    I = LE.inputs()['I']; idx = I['idx']; D = r['days']
    A = pd.DataFrame({n: r['XA'][i] for i, n in enumerate(XA_NAMES)}, index=idx).reindex(D.index)
    price = A.rpx + A.upx - A.upx.shift(1).fillna(0.); basis = A.rbs + A.ubs - A.ubs.shift(1).fillna(0.)
    m = (D.index >= a) & (D.index <= b)
    sl = pd.DataFrame(dict(price=price, fund_borrow=A.fb, fees=A.fee, conversion=A.cv, basis=basis, liq_fee=A.lq))[m]
    L = r['L']; L = L[(L.time >= a) & (L.time < b + pd.Timedelta(days=1))]
    return dict(value=D.value[m].astype(float), short_btc=D.short_btc[m].astype(float), cash=D.cash[m].astype(float), sl=sl, ev=A.ev[m].astype(int),
                orders=dict(core=int((L.track == 'CORE').sum()), bid=int((L.track == 'BID').sum()), short=int((L.track == 'SHORT').sum())),
                interest=float(D.interest[m].sum()))

# ===================================================================================================================== providers (real / synthetic)
def _worker_run(task):
    key, name, w, cap, gap = task
    a, b, wm = WRUN[w]; d = design(name, wm, cap, gapmode=gap)
    r = run_b6(d['X'], start=a, capital=run_capital(name, cap), key=key, **resolve(d))
    return (name, w, cap, gap), compact(r, T(a), T(b))

class Real:
    synthetic = False
    def __init__(self):
        B = LE.inputs(); self.I = B['I']; self.P = B['P']
    def run_all(self, tasks):
        out = {}
        if NWORK > 1 and len(tasks) > 4:
            import multiprocessing as mp
            with mp.get_context('fork').Pool(NWORK) as pool:
                for i, (k, v) in enumerate(pool.imap_unordered(_worker_run, tasks, chunksize=2)):
                    out[k] = v
                    if (i + 1) % 50 == 0: log(f'  runs {i + 1}/{len(tasks)}')
        else:
            for t in tasks: k, v = _worker_run(t); out[k] = v
        return out
    def bars(self):
        P = self.P; return dict(O=np.asarray(P.b.open, float), H=np.asarray(P.H, float), L=np.asarray(P.L, float), C=np.asarray(P.C, float),
                                day=np.asarray(self.I['day']), newday=np.asarray(self.I['newday']), idx=self.I['idx'])
    def oi_flush_days(self):
        M = lib.metrics(); oi = M['sum_open_interest'].astype(float)
        m = lib.minutes('2020-08-25', '2026-12-10'); mc = m.close[~m.index.duplicated(keep='last')].sort_index()
        return oi_flush_days(oi, mc)

class Synthetic:
    """development only (2.13): synthetic 5-minute bars and synthetic engine paths built on them; prints only synthetic numbers"""
    synthetic = True
    def __init__(self, seed=7):
        B = LE.inputs(); self.I = B['I']; I = self.I; self.seed = seed
        n = len(B['P'].C); r0 = np.diff(np.log(np.asarray(B['P'].C[-200000:], float))); r0 = r0[np.isfinite(r0)]
        z = lib.synthetic(r0 * 1.7, n=n - 1, seed=seed, mean_block=50)
        C = 3000. * np.exp(np.r_[0., np.cumsum(z)]); rng = np.random.default_rng(seed)
        O = np.r_[C[0], C[:-1]]; w = np.abs(rng.standard_normal(n)) * 6e-4
        self.B = dict(O=O, H=np.maximum(O, C) * (1 + w), L=np.minimum(O, C) * (1 - w), C=C, day=np.asarray(I['day']), newday=np.asarray(I['newday']), idx=I['idx'])
        day = self.B['day']; last = pd.Series(np.arange(n)).groupby(day).max()
        self.close = pd.Series(C[last.values], index=I['idx'][last.index.values])
        bv = LE.daily_value(LE.bench('V7ns', 85., 'cex0')).pct_change().dropna()
        self.core = pd.Series(lib.synthetic(bv.values, n=len(I['idx']), seed=seed, mean_block=20), index=I['idx'])
        sh = np.zeros(len(I['idx']), bool); st = False
        for i in range(len(sh)):
            if st and rng.random() < 1 / 25: st = False
            elif not st and rng.random() < 1 / 75: st = True
            sh[i] = st
        self.sh = pd.Series(sh, index=I['idx'])
    def bars(self): return self.B
    def run_all(self, tasks):
        out = {}
        for key, name, w, cap, gap in tasks:
            lib.register().require(key)
            out[(name, w, cap, gap)] = self.one(name, w, cap, gap)
        return out
    def one(self, name, w, cap, gap):
        a, b, wm = WRUN[w]; a = T(a); b = T(b); d = design(name, wm, cap, gapmode=gap)
        idx = self.close.index; m = (idx >= a) & (idx <= b); px = self.close[m]
        h = int(hashlib.sha256(f'{name}|{w}|{cap}|{gap}'.encode()).hexdigest()[:8], 16)
        rng = np.random.default_rng(h)
        core = self.core[m].values * (0. if d['kw'].get('share') == 0. and False else 1.) + rng.standard_normal(m.sum()) * 2e-4
        shs = d['kw'].get('short', .5)
        sh = self.sh[m].values.copy()
        if d.get('Osh') == 'delay': sh = np.r_[False, sh[:-1]]
        if d.get('Of') == 'zero': core = core * 0.
        mult = np.ones(m.sum())
        if d.get('SM') in ('S', 'Q'):
            ms = G['sigma']['mS' if d['SM'] == 'S' else 'mQ'].reindex(idx[m]).shift(1).fillna(1.).values; mult = ms
        pf = d['kw'].get('perp_cost', .001); fund = G['fund'].get(d.get('fund', 'bn|zero'), pd.Series(dtype=float)).reindex(idx[m] - pd.Timedelta(days=1)).fillna(0.).values
        v = np.empty(m.sum()); q = np.zeros(m.sum()); val = cap * (1. if not name.startswith('b65_park') else .5); qq = 0.; sent = 0.; size = 0.
        P = dict(price=np.zeros(m.sum()), fund_borrow=np.zeros(m.sum()), fees=np.zeros(m.sum()), conversion=np.zeros(m.sum()), basis=np.zeros(m.sum()), liq_fee=np.zeros(m.sum()))
        ev = np.zeros(m.sum(), int); pxv = px.values
        for i in range(m.sum()):
            dp = (pxv[i] - pxv[i - 1]) if i else 0.
            pnl = -qq * dp; f = qq * pxv[i] * fund[i] * d['X'][LE.F_ON] - qq * pxv[i] * d['X'][LE.B_DAY]
            val = val * (1 + core[i]) + pnl + f; P['price'][i] = pnl; P['fund_borrow'][i] = f
            if qq > 0 and not sh[i]:
                fe = qq * pxv[i] * pf; val -= fe + d['X'][TFEE]; P['fees'][i] -= fe; P['conversion'][i] -= d['X'][TFEE]; ev[i] = 5; qq = 0.
            elif qq == 0 and sh[i] and shs > 0:
                if mult[i] <= 0: ev[i] = 8
                else:
                    qq = shs * mult[i] * val / pxv[i]
                    if d['X'][LE.LOT] > 0: qq = np.floor(qq / d['X'][LE.LOT] + 1e-9) * d['X'][LE.LOT]
                    if qq < d['X'][LE.MINBTC] or qq * pxv[i] < d['X'][LE.MINUSD]: qq = 0.; ev[i] = 6
                    else:
                        fe = qq * pxv[i] * pf; val -= fe + d['X'][TFEE]; P['fees'][i] -= fe; P['conversion'][i] -= d['X'][TFEE]; ev[i] = 4
            v[i] = val; q[i] = qq
        sl = pd.DataFrame(P, index=idx[m])
        return dict(value=pd.Series(v, index=idx[m]), short_btc=pd.Series(q, index=idx[m]), cash=pd.Series(v * .5, index=idx[m]), sl=sl, ev=pd.Series(ev, index=idx[m]),
                    orders=dict(core=100, bid=50, short=int((ev == 4).sum() + (ev == 5).sum())), interest=0.)
    def oi_flush_days(self):
        days = self.close.index[(self.close.index >= T('2021-09-01'))][::97]
        return pd.DatetimeIndex(days), dict(days=int(len(days)), synthetic=True)

# ===================================================================================================================== OI flush (copy of b1_crash.oi_flush_days and exp_q, B1.4's registered detector)
def exp_q(s, q):
    v = s.dropna()
    if not len(v): return pd.Series(np.nan, index=s.index)
    return v.expanding().quantile(q).reindex(s.index)

def oi_flush_days(oi, minutes_close, mask_zero=True):
    oi = oi[~oi.index.duplicated(keep='last')].sort_index()
    grid = pd.date_range(oi.index[0].floor('5min'), oi.index[-1].ceil('5min'), freq='5min', tz='UTC')
    g = oi.reindex(grid)
    with np.errstate(divide='ignore', invalid='ignore'): lo = np.log(g.where(g > 0)) if mask_zero else np.log(g)
    d60 = (lo - lo.shift(12)).values
    px = minutes_close.reindex(grid - pd.Timedelta(minutes=1), method='ffill').values
    dp = np.log(px) - np.log(np.r_[np.full(12, np.nan), px[:-12]])
    day = pd.DatetimeIndex((grid - pd.Timedelta(seconds=1)).floor('D'))
    X = pd.DataFrame(dict(d60=d60, dp=dp, day=day)).dropna(subset=['d60'])
    i_min = X.groupby('day')['d60'].idxmin()
    mday = pd.Series(X.loc[i_min.values, 'd60'].values, index=pd.DatetimeIndex(i_min.index))
    dpday = pd.Series(X.loc[i_min.values, 'dp'].values, index=mday.index)
    q05 = exp_q(mday, .05)
    burn = mday.index >= (oi.index[0] + pd.Timedelta(days=365)).normalize()
    fl = (mday < q05) & (dpday < 0) & burn
    days = pd.DatetimeIndex(mday.index[fl.values])
    return days, dict(days=int(len(days)), days_scored=int(np.sum(burn)), burn_in_end=str((oi.index[0] + pd.Timedelta(days=365)).normalize()))

# ===================================================================================================================== metrics helpers
def rets(c):
    v = c['value']; return v.pct_change().dropna()

def mets(r):
    r = np.asarray(r, float)
    if len(r) < 2: return dict(cagr=np.nan, maxdd=np.nan, cvar5=np.nan, sharpe=np.nan, calmar=np.nan, n=int(len(r)))
    return dict(cagr=LS.cagr(r) * 100, maxdd=LS.maxdd(r) * 100, cvar5=LS.cvar(r) * 100, sharpe=LS.sharpe(r), calmar=LS.calmar(r), n=int(len(r)))

def short_daily(c):
    """short-leg daily P&L over the previous day's account value (the first day over the starting value)"""
    tot = c['sl'].sum(1); prev = c['value'].shift(1); prev.iloc[0] = c['value'].iloc[0]
    return (tot / prev).fillna(0.)

def split_pts(c):
    """short-leg P&L split, points per year of equity (ilib_r.sleeve convention)"""
    prev = c['value'].shift(1); prev.iloc[0] = c['value'].iloc[0]; yrs = max(len(c['value']) - 1, 1) / 365.
    out = {k: float((c['sl'][k] / prev).sum() / yrs * 100) for k in c['sl'].columns}; out['total'] = float(sum(out.values()))
    ev = c['ev']; out.update(opens=int((ev == 4).sum()), rule_closes=int((ev == 5).sum()), skip_min=int((ev == 6).sum()), skip_gate=int((ev == 8).sum()),
                             short_days=int((c['short_btc'] > 0).sum()), days=int(len(ev)))
    return out

def worst_roll(x, k):
    s = pd.Series(x).rolling(k, min_periods=1).sum(); return float(s.min()) * 100 if len(s) else np.nan

def episodes(c):
    """episodes from the event codes: (open day, close day or None, short-leg P&L USD, value before, P&L % of that value)"""
    ev = c['ev']; tot = c['sl'].sum(1); val = c['value']; out = []; op = None
    for i, (dday, e) in enumerate(ev.items()):
        if e == 4 and op is None: op = i
        elif e in (1, 2, 3, 5) and op is not None:
            v0 = val.iloc[op - 1] if op > 0 else val.iloc[0]; pnl = float(tot.iloc[op:i + 1].sum())
            out.append(dict(open=str(ev.index[op].date()), close=str(dday.date()), pnl=pnl, v0=float(v0), pct=pnl / v0 * 100)); op = None
    if op is not None:
        v0 = val.iloc[op - 1] if op > 0 else val.iloc[0]; pnl = float(tot.iloc[op:].sum())
        out.append(dict(open=str(ev.index[op].date()), close=None, pnl=pnl, v0=float(v0), pct=pnl / v0 * 100))
    first_short = c['short_btc'].iloc[0] > 0 if len(c['short_btc']) else False
    return out

def worst_episode(c):
    e = episodes(c); return (min(x['pct'] for x in e) if e else 0.), len(e)

def gain_pts(c_arm, c_b):
    ra = rets(c_arm); rb = rets(c_b); j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1).dropna()
    return (LS.cagr(j.a.values) - LS.cagr(j.b.values)) * 100 if len(j) > 1 else np.nan

def dser(ra, rb): return np.minimum(rb, 0) ** 2 - np.minimum(ra, 0) ** 2

def paired(ra, rb, key, seed, stat='cvar', mean_block=None):
    j = pd.concat([ra.rename('a'), rb.rename('b')], axis=1).dropna()
    if len(j) < 30: return None
    if float(np.abs(j.a.values - j.b.values).max()) == 0.:
        return dict(est=0., se=0., t=np.nan, p=1., ci95=(0., 0.), block=None, identical=True)
    pb = LS.paired_boot(j.a.values, j.b.values, stat, B=B_BOOT, seed=seed, mean_block=mean_block, key=key)
    return dict(est=pb['est'], se=pb['se'], t=pb['t'], p=pb['p'], ci95=pb['ci95'], block=pb['block'], identical=False)

# ===================================================================================================================== task lists
def tasks_all(K, Kinfra):
    t = []
    def add(key, name, ws, caps, gap=False):
        for w in ws:
            for c in caps:
                if name in ('v7ns|c1', 'v7ns|c2', 'core0', 'b65_park_core') and w == 'stress10': continue     # no short: funding stress irrelevant
                t.append((key, name, w, c, gap))
    # shared: V7ns (both cost levels) and the S1-venue reference
    add(Kinfra, 'v7ns|c1', WMAIN, CAPS); add(Kinfra, 'v7ns|c2', WMAIN, (85.,)); add(Kinfra, 'v7ns|c2', ('S1', 'S2'), (1000.,))
    add(Kinfra, 'v7ns|c1', ('S1',), (500., 2000., 5000., 10000.)); add(Kinfra, 'v7ns|c1', ('S2',), (500., 2000., 5000.))
    add(Kinfra, 'ref', WMAIN, CAPS); add(Kinfra, 'ref', ('S1',), (500., 2000., 5000., 10000.)); add(Kinfra, 'ref', ('S2',), (500., 2000., 5000.))
    # B6.1
    add(K['B6.1-HL'], 'core0', WMAIN + ('IS',), CAPS); add(K['B6.1-HL'], 'core0', ('IS',), (85.,), gap=True)
    for arm, nm in (('B6.1-HL', 'b61_hl'), ('B6.1-OKX', 'b61_okx'), ('B6.1-OKX-Earn', 'b61_okxearn'), ('B6.1-Aplus', 'b61_aplus')):
        add(K[arm], nm, WMAIN + ('IS',), CAPS); add(K[arm], nm, ('IS',), (85.,), gap=True)
    add(K['B6.5-split'], 'b61_hl', ('S1', 'S2'), (500., 2000., 5000.))
    # B6.2
    for arm in ('u', 's', 'q'):
        kk = K['B6.2-Q'] if arm == 'q' else K['B6.2-S']
        for cl in ('c1', 'c2'):
            add(kk, f'b62_{arm}|{cl}', WMAIN, (85.,)); add(kk, f'b62_{arm}|{cl}', ('S1', 'S2'), (1000.,))
    # B6.4 (Hyperliquid = the reference)
    for v in B64_VENUES:
        if v == 'Hyperliquid': continue
        add(K['B6.4'], f'b64_{v}', WMAIN, CAPS); add(K['B6.4'], f'b64_{v}', ('S1',), (500., 2000., 5000., 10000.))
    # B6.5
    for F in SPLIT_F:
        for c in SPLIT_C:
            add(K['B6.5-split'], f'b65_split|{F}|{c}', WMAIN, CAPS); add(K['B6.5-split'], f'b65_split|{F}|{c}', ('S1', 'S2'), (500., 2000., 5000.))
    add(K['B6.5-delay'], 'b65_split|0.0|0.0', WMAIN, (85., 250.))
    for nm in ('b65_park_core', 'b65_park_perp'):
        add(K['B6.5-split'], nm, WMAIN, CAPS); add(K['B6.5-split'], nm, ('S1', 'S2'), (500., 2000., 5000.))
    seen = set(); out = []
    for x in t:
        if x[1:] in seen: continue
        seen.add(x[1:]); out.append(x)
    return out

# ===================================================================================================================== B6.1
GAP_STUDY = {'b61_hl': (6.98, 7.01, 6.97), 'b61_okx': (6.28, 6.37, 6.37), 'b61_okxearn': (7.18, 7.29, 7.28), 'b61_aplus': (5.07, 5.14, 5.09)}
GAP_BASE = (56.36, 55.10, 54.81)

def run_b61(R, K):
    seed = SEEDS['B6.1']; out = dict(arms={})
    for arm, nm in (('B6.1-HL', 'b61_hl'), ('B6.1-OKX', 'b61_okx'), ('B6.1-OKX-Earn', 'b61_okxearn'), ('B6.1-Aplus', 'b61_aplus')):
        A = {}
        for cap in CAPS:
            for w in WMAIN + ('IS',):
                ca = R[(nm, w, cap, False)]; cb = R[('core0', 'stress0' if w == 'stress10' else w, cap, False)]
                ra, rb = rets(ca), rets(cb)
                ds = paired(ra, rb, K[arm], seed, 'sharpe', mean_block=20)
                a_, b_ = mets(ra.values), mets(rb.values)
                cell = dict(arm=a_, bench=b_, dcagr=a_['cagr'] - b_['cagr'], dsharpe=ds, dmaxdd=a_['maxdd'] - b_['maxdd'], split=split_pts(ca),
                            worst_episode=worst_episode(ca)[0], orders=ca['orders'], interest_usd=ca['interest'])
                if ds and ds.get('p') is not None: cell['p_two'] = float(min(1., 2 * min(ds['p'], 1 - ds['p'])))
                if w == 'IS': cell['gap_study'] = GAP_STUDY[nm][CAPS.index(cap)]; cell['gap_base'] = GAP_BASE[CAPS.index(cap)]
                A[f'{int(cap)}|{w}'] = cell
        ca = R[(nm, 'IS', 85., True)]; cb = R[('core0', 'IS', 85., True)]
        a_, b_ = mets(rets(ca).values), mets(rets(cb).values)
        A['85|IS|gapmode'] = dict(arm=a_, bench=b_, dcagr=a_['cagr'] - b_['cagr'], split=split_pts(ca), gap_study=GAP_STUDY[nm][0], gap_base=GAP_BASE[0])
        out['arms'][arm] = A
    return out

# ===================================================================================================================== B6.2
def b62_cell(R, arm, cl, w, cap, key, seed):
    ca = R[(f'b62_{arm}|{cl}', w, cap, False)]; cu = R[(f'b62_u|{cl}', w, cap, False)]; cv = R[(f'v7ns|{cl}', 'stress0' if w == 'stress10' else w, cap, False)]
    ra, ru = rets(ca), rets(cu)
    sa, su = short_daily(ca), short_daily(cu)
    g_a, g_u = gain_pts(ca, cv), gain_pts(cu, cv)
    w3a, w3u = worst_roll(sa.values, 3), worst_roll(su.values, 3)
    w30a, w30u = worst_roll(sa.values, 30), worst_roll(su.values, 30)
    o = dict(arm=mets(ra.values), unscaled=mets(ru.values), v7ns=mets(rets(cv).values), gain_arm=g_a, gain_unscaled=g_u,
             kept=(g_a / g_u if g_u and g_u > 0 else None), worst3_arm=w3a, worst3_unscaled=w3u, worst30_arm=w30a, worst30_unscaled=w30u,
             w3_cut=(1 - w3a / w3u) if w3u < 0 else None, split_arm=split_pts(ca), split_unscaled=split_pts(cu),
             worst_episode_arm=worst_episode(ca)[0], worst_episode_unscaled=worst_episode(cu)[0])
    o['dcvar'] = paired(ra, ru, key, seed, 'cvar')
    j = pd.concat([ra.rename('a'), ru.rename('b')], axis=1).dropna(); d = dser(j.a.values, j.b.values)
    o['_d'] = pd.Series(d, index=j.index); o['d_mean'] = float(d.mean()) if len(d) else 0.
    if len(d) > 30 and np.std(d) > 0:
        fb = LS.fixedb_t(d, key=key); o['d_t'] = fb['t']; o['d_p'] = fb['p_one']; o['d_nw_t'] = LS.newey_west(d, 10, key=key)['t']
    else: o['d_t'] = None; o['d_p'] = 1.; o['d_nw_t'] = None
    o['identical'] = bool(len(j) and float(np.abs(j.a.values - j.b.values).max()) == 0.)
    c = o['dcvar']
    o['cond'] = dict(w3_cut_30=bool(o['w3_cut'] is not None and o['w3_cut'] >= .30), gain_kept_90=bool(np.isfinite(g_a) and np.isfinite(g_u) and g_a >= g_u - .1 * abs(g_u)),
                     cvar_better=bool(c is not None and c['est'] > 0), cvar_p=bool(c is not None and c['p'] < .05), cvar_t=bool(c is not None and c['t'] is not None and np.isfinite(c['t']) and c['t'] >= 3.8))
    o['own_ok'] = all(o['cond'].values())
    return o

def run_b62(R, K):
    seed = SEEDS['B6.2']; out = dict(arms={}, sigma={})
    for arm, A_ in (('s', 'B6.2-S'), ('q', 'B6.2-Q')):
        key = K[A_]; cells = {}
        for cl in ('c1', 'c2'):
            for w in WMAIN: cells[(85, cl, w)] = b62_cell(R, arm, cl, w, 85., key, seed)
            for w in ('S1', 'S2'): cells[(1000, cl, w)] = b62_cell(R, arm, cl, w, 1000., key, seed)
        out['arms'][A_] = cells
    S = G['sigma']
    for w in WMAIN:
        a, b, _ = WRUN[w]; s = S[(S.index >= T(a) - pd.Timedelta(days=1)) & (S.index <= T(b))]
        out['sigma'][w] = dict(share_days_scaled=float((s.mS < 1).mean()), mean_mult=float(s.mS.mean()), share_days_gate=float((s.mQ == 0).mean()))
    out['switch_date'] = G['switch_date']
    return out

def family_b62(B62, K):
    fam = dict(windows={}, arms={})
    arms = ('B6.2-S', 'B6.2-Q')
    for w in ('S1', 'S2'):
        cols = {f'{a}|{cl}': B62['arms'][a][(85, cl, w)]['_d'] for a in arms for cl in ('c1', 'c2')}
        D = pd.concat(cols, axis=1).sort_index()
        r = dict(cells=list(D.columns), days=int(D.shape[0]), first=str(D.index[0].date()), last=str(D.index[-1].date()))
        if np.nanstd(D.values) > 0:
            sp = LS.spa(D.values, B=B_BOOT, seed=SEEDS['B6.2'], key=K['B6.2-S']); r['spa'] = dict(p=sp['p'], p_lower=sp['p_lower'], p_upper=sp['p_upper'], T=sp['T'], block=sp['block'])
            sm = LS.stepm(D, B=B_BOOT, seed=SEEDS['B6.2'], key=K['B6.2-S']); r['stepm'] = {n: dict(t=float(t), p_adj=float(p)) for n, t, p in zip(sm['names'], sm['t'], sm['p_adj'])}
        else: r['spa'] = dict(p=1., note='all d_t identically zero'); r['stepm'] = {}
        pw = [max((1. if B62['arms'][a][(85, cl, w)]['d_p'] is None else B62['arms'][a][(85, cl, w)]['d_p']) for cl in ('c1', 'c2')) for a in arms]
        hp = LS.holm(pw)
        for a, p_, h in zip(arms, pw, hp): fam['arms'].setdefault(a, {})[w] = dict(p_iut=float(p_), holm=float(h))
        fam['windows'][w] = r
    for a in arms:
        o = fam['arms'][a]; spa_ok = all(fam['windows'][w]['spa']['p'] < .10 for w in ('S1', 'S2')); hb = max(o[w]['holm'] for w in ('S1', 'S2'))
        o['spa_ok'] = bool(spa_ok); o['holm_max'] = float(hb); o['met'] = bool(spa_ok and hb < .05)
        sm = [fam['windows'][w]['stepm'].get(f'{a}|{cl}', {}).get('p_adj', 1.) for w in ('S1', 'S2') for cl in ('c1', 'c2')]
        o['stepm_max'] = float(max(sm)) if sm else 1.
    # DSR on S2 cells
    REG = lib.register(); N = REG.T.count('F-SHORT') + 1; fam['dsr_N'] = int(N)
    mm = {}; srs = []
    for a in arms:
        for cl in ('c1', 'c2'):
            d = B62['arms'][a][(85, cl, 'S2')]['_d'].values; m_ = LS.sr_moments(d) if np.std(d) > 0 else dict(sr=0., skew=0., kurt=3., n=len(d)); mm[(a, cl)] = m_; srs.append(m_['sr'])
    for (a, cl), m_ in mm.items():
        vs = LS.var_sr_floor(srs, m_['n']); dv = LS.dsr(m_['sr'], m_['n'], N, m_['skew'], m_['kurt'], vs)
        fam['arms'][a].setdefault('dsr', {})[cl] = dict(dsr=dv, sr=m_['sr'], n=m_['n'], skew=m_['skew'], kurt=m_['kurt'], var_sr=vs)
    for a in arms:
        ds = fam['arms'][a]['dsr']; fam['arms'][a]['dsr_ok'] = all((v['dsr'] or 0) >= .95 for v in ds.values())
    return fam

def verdict_b62(B62, FAM, power):
    V = {}
    for a in ('B6.2-S', 'B6.2-Q'):
        cells = B62['arms'][a]
        own = {f'{cl}|{w}': cells[(85, cl, w)]['own_ok'] for cl in ('c1', 'c2') for w in ('S1', 'S2')}
        s3 = {}
        for cl in ('c1', 'c2'):
            c = cells[(85, cl, 'S3')]; dc = c['dcvar']
            if c['identical'] or dc is None: s3[cl] = dict(applicable=False, note='S3 kill not applicable: the arm equals the unscaled short on every S3 day')
            else: s3[cl] = dict(applicable=True, est=dc['est'], se=dc['se'], killed=bool(dc['est'] <= 0), contradicted=bool(dc['est'] < 0 and dc['se'] > 0 and -dc['est'] > dc['se']))
        stress = {}
        for w in ('stress0', 'stress10'):
            for cl in ('c1', 'c2'):
                dc = cells[(85, cl, w)]['dcvar']; e = 0. if dc is None else dc['est']
                stress[f'{w}|{cl}'] = dict(est=e, reversed=bool(e < 0))
        own_ok = all(own.values()); fam_ok = FAM['arms'][a]['met']; dsr_ok = FAM['arms'][a]['dsr_ok']
        s3_ok = not any(v.get('killed') for v in s3.values()); st_ok = not any(v['reversed'] for v in stress.values())
        passed = own_ok and fam_ok and dsr_ok and s3_ok and st_ok
        notes = []
        if not own_ok: notes.append('own rule not met in ' + ', '.join(k for k, v in own.items() if not v))
        if not fam_ok: notes.append('F-SHORT gate not met (SPA p < 0.10 in S1 and S2: %s; Holm max %.3f)' % (FAM['arms'][a]['spa_ok'], FAM['arms'][a]['holm_max']))
        if not dsr_ok: notes.append('DSR < 0.95')
        if not s3_ok: notes.append('killed by S3 (2.3)')
        if not st_ok: notes.append('reversed under a 2018-2019 funding stress')
        V[a] = dict(status='passed' if passed else 'failed', own=own, own_ok=own_ok, family_ok=fam_ok, dsr_ok=dsr_ok, s3=s3, s3_ok=s3_ok, stress=stress, stress_ok=st_ok,
                    label=power.get(a, {}).get('label'), power=power.get(a, {}).get('power_at_delta'), notes=notes,
                    consequence=('the arm replaces the unscaled short in the forward-shadow spec (descriptive-shadow: a forward shadow only, no owner proposal, 2.12)'
                                 if passed else 'the unscaled short stays in the forward-shadow spec'))
    return V

# ===================================================================================================================== B6.3
def b63_window(R, bars, w, oi_days, key, seed0):
    c = R[('ref', w, 85., False)]; a, b, wm = WRUN[w]
    D = pd.DataFrame(dict(value=c['value'], q=c['short_btc'], ev=c['ev'])); prev = D.value.shift(1); prev.iloc[0] = D.value.iloc[0]
    day = bars['day']; idx = bars['idx']; C = bars['C']; Lw = bars['L']; Ob = bars['O']
    first = pd.Series(np.arange(len(day))).groupby(day).min(); lastb = pd.Series(np.arange(len(day))).groupby(day).max()
    pos = {d: i for i, d in enumerate(idx)}
    fund = G['fund'][f'hl|{"zero" if wm == "zero" else wm}']; pf = .00045 + .0001
    rows = []; n_days = 0; border = []
    for dday, r_ in D.iterrows():
        if r_.q <= 0: continue
        j = pos[dday]; t0 = int(first[j]); t1e = int(lastb[j])
        lo = Lw[t0:t1e + 1]; tl = t0 + int(np.argmin(lo)); otl = lo.min() / Ob[t0] - 1
        if abs(otl + .08) <= .0025: border.append(dict(day=str(dday.date()), open_to_low=float(otl * 100), crash_day=bool(otl <= -.08)))
        if otl > -.08: continue
        n_days += 1
        opened_today = (r_.ev == 4)
        c0 = t0 + 1 if opened_today else t0
        cand = np.arange(c0, max(c0, tl) + 1)
        tn = int(first[j + 1]) if j + 1 < len(first) else None
        nxt_day = idx[j + 1] if j + 1 < len(idx) else None
        closed_next = bool(nxt_day is not None and nxt_day in D.index and D.ev.get(nxt_day, 0) == 5)
        f_j = float(fund.get(dday, 0.)) if dday in fund.index else 0.
        q = float(r_.q); v0 = float(prev[dday])
        rng = np.random.default_rng(seed0 + j)
        tf = rng.choice(cand, 200)
        out = {}
        for rule, k in (('5min', 1), ('1h', 12), ('next_open', None)):
            res = np.empty(200)
            for i_, t_ in enumerate(tf):
                Pf = C[t_]
                if tn is None: res[i_] = np.nan; continue
                tre = tn if k is None else min(t_ + k, tn)
                if tre >= tn and closed_next:
                    x = q * (C[tn] - Pf) + pf * q * (C[tn] - Pf) - q * C[tn] * f_j
                else:
                    x = q * (C[tre] - Pf) - pf * q * (Pf + C[tre]) - (q * C[tn] * f_j if tre >= tn else 0.)
                res[i_] = x / v0
            out[rule] = res
        # variant: closed at the low, no re-entry for 24 h
        Pl = lo.min(); tre = tl + 288
        if tn is None: xv = np.nan
        elif closed_next: xv = q * (C[tn] - Pl) + pf * q * (C[tn] - Pl) - q * C[tn] * f_j
        else: xv = q * (C[min(tre, len(C) - 1)] - Pl) - pf * q * (Pl + C[min(tre, len(C) - 1)]) - q * C[tn] * f_j
        rows.append(dict(day=str(dday.date()), open_to_low=float(otl * 100), short_pct_equity=float(q * Ob[t0] / v0 * 100), opened_today=bool(opened_today),
                         closed_next=closed_next, n_cand=int(len(cand)), oi_flush=bool(dday in oi_days),
                         **{f'{k_}_mean': float(np.nanmean(v_)) * 100 for k_, v_ in out.items()}, **{f'{k_}_min': float(np.nanmin(v_)) * 100 for k_, v_ in out.items()},
                         variant_low=float(xv / v0 * 100) if np.isfinite(xv) else None, _draws={k_: v_ for k_, v_ in out.items()}))
    sd = short_daily(c); yrs = max(len(c['value']) - 1, 1) / 365.
    gain_arith = float(sd.sum() * 100)
    o = dict(crash_days=n_days, borderline=border, gain_arith_pct=gain_arith, gain_arith_pts_yr=gain_arith / yrs, years=yrs, days=[{k: v for k, v in r.items() if not k.startswith('_')} for r in rows])
    for rule in ('5min', '1h', 'next_open'):
        if rows:
            M = np.array([r['_draws'][rule] for r in rows])          # days x 200
            per_draw = np.nansum(M, 0) * 100                          # sum over days, % of equity, per draw
            loss = -float(np.nanmean(per_draw))
            o[rule] = dict(adl_minus_hold_pct=float(np.nanmean(per_draw)), loss_pct=loss, loss_pts_yr=loss / yrs, share_lost=(loss / gain_arith if gain_arith > 0 else None),
                           share_lost_p05=(-float(np.nanpercentile(per_draw, 95)) / gain_arith if gain_arith > 0 else None),
                           share_lost_p95=(-float(np.nanpercentile(per_draw, 5)) / gain_arith if gain_arith > 0 else None),
                           worst_day_mean=float(min(r[f'{rule}_mean'] for r in rows)), worst_draw=float(min(r[f'{rule}_min'] for r in rows)))
        else: o[rule] = dict(adl_minus_hold_pct=0., loss_pct=0., loss_pts_yr=0., share_lost=(0. if gain_arith > 0 else None), worst_day_mean=0., worst_draw=0.)
    vv = [r['variant_low'] for r in rows if r['variant_low'] is not None]
    vo = [r['variant_low'] for r in rows if r['variant_low'] is not None and r['oi_flush']]
    o['variant_low'] = dict(sum_pct=float(sum(vv)), share_lost=(-sum(vv) / gain_arith if gain_arith > 0 else None), worst_day=float(min(vv)) if vv else None, days=len(vv),
                            oi_flush_days=len(vo), oi_flush_sum_pct=float(sum(vo)) if vo else 0.)
    return o

def run_b63(R, P, K):
    bars = P.bars(); oi_days, oi_info = P.oi_flush_days(); out = dict(windows={}, oi_flush=oi_info)
    for w in WMAIN: out['windows'][w] = b63_window(R, bars, w, set(oi_days), K['B6.3'], SEEDS['B6.3'])
    s1 = out['windows']['S1']; sh = s1['next_open']['share_lost']
    if s1['gain_arith_pct'] <= 0 or sh is None: dec = dict(status='ran', decision='not decidable on S1 (no gain to keep)', robust=None)
    else:
        rb = bool(sh <= .25)
        dec = dict(status='passed' if rb else 'failed', robust=rb, decision=('the short design is robust to ADL (loss <= 25% of S1 gain at next-open re-entry)' if rb
                                                                           else 'venues with ADL are marked "ADL-exposed" in the venue decision table'))
    out['decision'] = dec
    # pooled S1 + S2 for reference
    pool = {}
    for rule in ('5min', '1h', 'next_open', 'variant_low'):
        L_ = sum(out['windows'][w][rule]['sum_pct' if rule == 'variant_low' else 'adl_minus_hold_pct'] for w in ('S1', 'S2'))
        g_ = sum(out['windows'][w]['gain_arith_pct'] for w in ('S1', 'S2'))
        pool[rule] = dict(adl_minus_hold_pct=L_, share_lost=(-L_ / g_ if g_ > 0 else None))
    out['S1+S2'] = pool
    return out

# ===================================================================================================================== B6.4
def run_b64(R, K):
    out = dict(cells={}, smallest={})
    for v in B64_VENUES:
        nm = 'ref' if v == 'Hyperliquid' else f'b64_{v}'
        for w in WMAIN:
            caps = CAPS + ((500., 2000., 5000., 10000.) if w == 'S1' else ())
            for cap in caps:
                c = R[(nm, w, cap, False)]; cd = R[('b64_divisible', w, cap, False)] if v != 'divisible' else c; cv = R[('v7ns|c1', 'stress0' if w == 'stress10' else w, cap, False)]
                g, gd = gain_pts(c, cv), gain_pts(cd, cv)
                we, ne = worst_episode(c)
                out['cells'][f'{v}|{w}|{int(cap)}'] = dict(gain=g, gain_div=gd, kept=(g / gd if gd and gd > 0 else None), maxdd=mets(rets(c).values)['maxdd'],
                                                          worst_episode=we, episodes=ne, skips=int((c['ev'] == 6).sum()), opens=int((c['ev'] == 4).sum()))
        ks = [(cap, out['cells'][f'{v}|S1|{int(cap)}']['kept']) for cap in sorted(CAPS + (500., 2000., 5000., 10000.))]
        sm = next((cap for cap, k in ks if k is not None and k >= .8), None)
        out['smallest'][v] = dict(smallest_S1=sm, grid=ks, note=None if sm else 'no size on the grid keeps 80% (or S1 gain not positive)')
    return out

# ===================================================================================================================== B6.5
def breakeven(sz, vals):
    """smallest size where vals >= 0, log-interpolated between neighbours; None if never"""
    sz = np.asarray(sz, float); v = np.asarray(vals, float)
    for i in range(len(sz)):
        if np.isfinite(v[i]) and v[i] >= 0:
            if i == 0: return dict(size=float(sz[0]), note='<= smallest size')
            a, b_ = v[i - 1], v[i]
            if not np.isfinite(a): return dict(size=float(sz[i]), note='grid point')
            x = np.exp(np.log(sz[i - 1]) + (np.log(sz[i]) - np.log(sz[i - 1])) * (-a) / (b_ - a)); return dict(size=float(x), note='interpolated')
    return dict(size=None, note=f'> {int(sz[-1])} USD')

def run_b65(R, K):
    out = dict(split={}, parking={}, breakeven={}, delay={})
    SZ = {w: (CAPS + ((500., 2000., 5000.) if w in ('S1', 'S2') else ())) for w in WMAIN}
    for w in WMAIN:
        for cap in SZ[w]:
            cv = R[('v7ns|c1', 'stress0' if w == 'stress10' else w, cap, False)]; cref = R[('ref', w, cap, False)]; csv = R[('b61_hl', w, cap, False)]
            base = dict(ref_gain=gain_pts(cref, cv), single_vs_v7ns=gain_pts(csv, cv))
            for F in SPLIT_F:
                for c in SPLIT_C:
                    cs = R[(f'b65_split|{F}|{c}', w, cap, False)]
                    out['split'][f'{F}|{c}|{w}|{int(cap)}'] = dict(d_vs_v7ns=gain_pts(cs, cv), d_vs_single=gain_pts(cs, csv), d_vs_ref=gain_pts(cs, cref), **base,
                                                                   conversion_and_transfer_usd=float(-c_tf(cs)), episodes=worst_episode(cs)[1])
            # parking: two sub-accounts, value = core half + parked half (scaled for the initial move)
            pc = R[('b65_park_core', 'stress0' if w == 'stress10' else w, cap, False)]; pp = R[('b65_park_perp', w, cap, False)]
            for F in SPLIT_F:
                for c in SPLIT_C:
                    sc = max(cap / 2 - F - c * cap / 2, 0.) / (cap / 2)
                    val = pc['value'] + pp['value'] * sc; cc = dict(value=val)
                    out['parking'][f'{F}|{c}|{w}|{int(cap)}'] = dict(d_vs_v7ns=gain_pts(cc, cv), d_vs_single=gain_pts(cc, csv), d_vs_split=gain_pts(cc, R[(f'b65_split|{F}|{c}', w, cap, False)]))
    for w in ('S1', 'S2'):
        sz = sorted(SZ[w])
        for F in SPLIT_F:
            for c in SPLIT_C:
                out['breakeven'][f'{F}|{c}|{w}'] = dict(vs_v7ns=breakeven(sz, [out['split'][f'{F}|{c}|{w}|{int(s)}']['d_vs_v7ns'] for s in sz]),
                                                        vs_single=breakeven(sz, [out['split'][f'{F}|{c}|{w}|{int(s)}']['d_vs_single'] for s in sz]))
    # delay-only
    for w in WMAIN:
        for cap in (85., 250.):
            cd = R[('b65_split|0.0|0.0', w, cap, False)]; cref = R[('ref', w, cap, False)]; cv = R[('v7ns|c1', 'stress0' if w == 'stress10' else w, cap, False)]
            g, gr = gain_pts(cd, cv), gain_pts(cref, cv); we, ne = worst_episode(cd); wr, nr = worst_episode(cref)
            out['delay'][f'{w}|{int(cap)}'] = dict(gain=g, gain_ref=gr, kept=(g / gr if gr and gr > 0 else None), worst_episode=we, worst_episode_ref=wr, episodes=ne, episodes_ref=nr,
                                                   worst_ok=bool(we >= wr - 2.))
    dec = {}
    for cap in (85., 250.):
        x = out['delay'][f'S1|{int(cap)}']
        if x['gain_ref'] is None or not np.isfinite(x['gain_ref']) or x['gain_ref'] <= 0: dec[int(cap)] = dict(tolerable=None, note='not decidable on S1 (no gain to keep)')
        else: dec[int(cap)] = dict(tolerable=bool(x['kept'] >= .8 and x['worst_ok']), kept=x['kept'], worst_ok=x['worst_ok'])
    vals = [v['tolerable'] for v in dec.values()]
    if any(v is None for v in vals): st = 'ran'; txt = 'not decidable on S1 at ' + ', '.join(str(k) for k, v in dec.items() if v['tolerable'] is None) + ' USD (no gain to keep)'
    elif all(vals): st = 'passed'; txt = '"delay tolerable" at 85 and 250 USD'
    else: st = 'failed'; txt = '"delay not tolerable" at ' + ', '.join(f'{k} USD' for k, v in dec.items() if not v['tolerable'])
    out['delay_decision'] = dict(status=st, by_size=dec, decision=txt)
    return out

def c_tf(c): return float(c['sl']['conversion'].sum())

# ===================================================================================================================== equivalence check (D-B6-1)
def equivalence(key):
    """neutral hooks: the B6 engine against lib's engines; returns the largest relative differences only"""
    B = LE.inputs(); out = {}
    def rel(a, b):
        j = pd.concat([a.rename('a'), b.rename('b')], axis=1).dropna(); return float((j.a / j.b - 1).abs().max()) if len(j) else np.nan
    r1 = run_b6(X20(), 'cex0', start='2018-01-01', capital=85., O=dict(minabs=10., minbtc=0.), key=key)
    r2 = LE.run_short(LE.neutral_X(), 'cex0', start='2018-01-01', capital=85., key=key)
    out['neutral_vs_run_short'] = rel(r1['days'].value, r2['days'].value)
    x18 = LE.neutral_X(); x18[LE.LOT] = .00001; x18[LE.MINUSD] = 10.; x18[LE.BASIS] = 1.; x18[LE.RESERVE] = 1.
    fh = G['fund']['hl|real'] if G else None
    r3 = run_b6(X20(**X_HL), 'cex0', start='2018-01-01', capital=85., basis=True, fund=fh, perp_cost=.00055, O=dict(minabs=10., minbtc=0.), key=key)
    r4 = LE.run_short(x18, 'cex0', start='2018-01-01', capital=85., basis=True, fund=fh, perp_cost=.00055, key=key)
    out['hl_vs_run_short'] = rel(r3['days'].value, r4['days'].value)
    out['hl_vs_run_short_XA'] = float(max(np.nanmax(np.abs(np.asarray(a) - np.asarray(b))) for a, b in zip(r3['XA'], r4['XA'])))
    for cap in (85., 1000.):
        r5 = run_b6(X20(), 'cex0', start='2014-01-01', capital=cap, short=0., O=LE.min_rule_X(cap), key=key)
        bv = LE.daily_value(LE.bench('V7ns', cap, 'cex0'))
        out[f'v7ns_{int(cap)}_vs_L5'] = rel(LE.daily_value(r5), bv)
    out['ok'] = bool(all(v < 1e-9 for k, v in out.items() if k != 'hl_vs_run_short_XA') and out['hl_vs_run_short_XA'] < 1e-6)
    return out

# ===================================================================================================================== registration
def arm_config(arm, entry):
    return dict(batch='B6', arm=arm, entry=entry, seed=SEEDS[entry], boot=B_BOOT, windows={k: list(v) for k, v in WRUN.items()}, prereg=lib.check_prereg())

def register_all(REG):
    K = {}
    for arm, entry, hyp, fam in ARMS:
        K[arm] = REG.register(fam, f'{arm} {hyp}: batch B6 (the short leg at real venues)', arm_config(arm, entry), ('2018-01-01', '2026-12-08'), code_files())
    return K

def register_infra(REG):
    return REG.register('infrastructure', 'batch B6: engine equivalence check, V7ns and S1-venue reference runs per window (not a hypothesis test)',
                        dict(batch='B6', stage='infra'), ('2014-01-01', '2026-12-08'), code_files(), kind='research', note='infrastructure of batch B6 (D-L7 convention)')

def load_power():
    p = pd.read_csv(os.path.join(lib.OUT, 'power.csv')); p = p[p.kind == 'arm']
    return {r.arm: dict(label=r.label, power_at_delta=float(r.power_at_delta), delta=float(r.delta_star)) for r in p.itertuples() if str(r.arm).startswith('B6')}

def update_register(REG, K, res):
    out = {}
    V2 = res['V62']
    for arm, entry, hyp, fam in ARMS:
        k = K[arm]
        if arm.startswith('B6.1'):
            c = res['B61']['arms'][arm]['85|S2']; sr = (c['dsharpe'] or {}).get('t'); n = c['arm']['n']
            REG.update(k, 'ran', sr=sr, n=n, note='descriptive recomputation: no pass bar (B6.1)'); out[arm] = dict(status='ran', key=k)
        elif arm.startswith('B6.2'):
            c = res['B62']['arms'][arm][(85, 'c1', 'S2')]; sr = (c['dcvar'] or {}).get('t'); n = c['arm']['n']
            sr = float(sr) if sr is not None and np.isfinite(sr) else None
            REG.update(k, 'ran', sr=sr, n=n)
            REG.update(k, V2[arm]['status'], sr=sr, n=n, note='; '.join(V2[arm]['notes']) or 'all conditions met'); out[arm] = dict(status=V2[arm]['status'], sr=sr, n=n, key=k)
        elif arm == 'B6.3':
            d = res['B63']['decision']; REG.update(k, 'ran');
            if d['status'] != 'ran': REG.update(k, d['status'], note=d['decision'])
            out[arm] = dict(status=d['status'], key=k)
        elif arm == 'B6.4':
            REG.update(k, 'ran', note='output only (no decision rule)'); out[arm] = dict(status='ran', key=k)
        elif arm == 'B6.5-split':
            REG.update(k, 'ran', note='output only: break-even sizes go to the venue decision table'); out[arm] = dict(status='ran', key=k)
        elif arm == 'B6.5-delay':
            d = res['B65']['delay_decision']; REG.update(k, 'ran')
            if d['status'] != 'ran': REG.update(k, d['status'], note=d['decision'])
            out[arm] = dict(status=d['status'], key=k)
    return out

# ===================================================================================================================== compute, save
def compute(P, K, Kinfra):
    t0 = time.time(); res = {}
    tasks = tasks_all(K, Kinfra); log('engine runs', len(tasks))
    R = P.run_all(tasks); log('runs done', round(time.time() - t0), 's')
    res['n_runs'] = len(R)
    res['B61'] = run_b61(R, K); log('B6.1 done')
    res['B62'] = run_b62(R, K); res['FAM62'] = family_b62(res['B62'], K); power = load_power(); res['power'] = power
    res['V62'] = verdict_b62(res['B62'], res['FAM62'], power); log('B6.2 done')
    res['B63'] = run_b63(R, P, K); log('B6.3 done')
    res['B64'] = run_b64(R, K); log('B6.4 done')
    res['B65'] = run_b65(R, K); log('B6.5 done')
    res['inputs'] = dict(hl=G.get('hl_info'), okx=G.get('okx_info'), switch_date=G.get('switch_date'))
    try:
        d13 = pd.read_csv(os.path.join(lib.OUT, 'D13', 'D13_1_asymmetry_by_year.csv')); res['d13_corr'] = d13.to_dict(orient='records')
    except Exception as e: res['d13_corr'] = str(e)
    res['_R'] = R; res['elapsed'] = time.time() - t0
    return res

def tidy(x):
    if isinstance(x, dict):
        o = {}
        for k, v in x.items():
            if isinstance(k, str) and k.startswith('_'): continue
            kk = '|'.join(str(int(i)) if isinstance(i, float) and float(i).is_integer() else str(i) for i in k) if isinstance(k, tuple) else str(k)
            o[kk] = tidy(v)
        return o
    if isinstance(x, (list, tuple)): return [tidy(v) for v in x]
    return jsonable(x)

def save_series(res):
    R = res['_R']; rows = []
    for k, c in R.items():
        nm, w, cap, gap = k
        if nm.startswith(('b62_', 'v7ns', 'ref', 'b61_', 'core0')) and cap in (85.,):
            tag = f'{nm}|{w}|{int(cap)}' + ('|gapmode' if gap else '')
            rows.append(c['value'].rename(tag + '|value')); rows.append(short_daily(c).rename(tag + '|short_pnl'))
    pd.concat(rows, axis=1).to_csv(os.path.join(OUTD, 'b6_daily_85usd.csv'), float_format='%.10g')

def main():
    global LOGF
    t0 = time.time(); os.makedirs(OUTD, exist_ok=True); LOGF = os.path.join(OUTD, 'run_log.txt')
    prereg = lib.check_prereg(); lib.check_snapshot(); log('run start; PREREG', prereg[:16])
    REG = lib.register()
    if any('batch B6 (the short leg' in r.get('name', '') for r in REG.T.rows()): raise SystemExit('B6 trials already registered: a rerun must be registered as a counted variant')
    fetch()
    Kinfra = register_infra(REG)
    build_series(Kinfra); log('series built; switch date', G['switch_date'])
    eq = equivalence(Kinfra); log('engine equivalence', eq)
    if not eq['ok']: raise SystemExit(f'engine equivalence failed: {eq}')
    K = register_all(REG); log('registered', len(K), 'trials')
    P = Real()
    res = compute(P, K, Kinfra)
    res['equivalence'] = eq
    REG.vault_open('B6')
    res['trial_status'] = update_register(REG, K, res)
    res['keys'] = K; res['key_infra'] = Kinfra; res['prereg_sha256'] = prereg; res['prereg_after'] = lib.check_prereg(); res['elapsed_s'] = time.time() - t0
    res['code_sha256'] = {os.path.basename(p): lib.sha256_file(p) for p in code_files() if os.path.exists(p)}
    save_series(res)
    out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
    with open(os.path.join(OUTD, 'B6.json'), 'w') as f: json.dump(out, f, indent=1, default=str)
    log('done', round(time.time() - t0), 's')
    return res

def dev(seed=7):
    """development on synthetic bars and synthetic engine paths with a throw-away register (2.13); prints only synthetic numbers"""
    global LOGF
    LOGF = None
    with lib.temp_register() as REG:
        Kinfra = register_infra(REG); build_series(Kinfra, synthetic=True); K = register_all(REG)
        P = Synthetic(seed)
        res = compute(P, K, Kinfra)
        res['trial_status'] = update_register(REG, K, res)
        out = tidy({k: v for k, v in res.items() if not k.startswith('_')})
        json.dumps(out, default=str)
    return res, out

def check():
    """the engine equivalence check alone, in a throw-away register: prints only the largest differences (no outcome)"""
    with lib.temp_register() as REG:
        k = register_infra(REG); fetch(); build_series(k); print(json.dumps(equivalence(k), indent=1))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'run': main()
    elif len(sys.argv) > 1 and sys.argv[1] == 'dev':
        r, o = dev(); print(json.dumps({k: o[k] for k in ('V62', 'trial_status')}, indent=1, default=str)[:3000])
    elif len(sys.argv) > 1 and sys.argv[1] == 'check': check()
    elif len(sys.argv) > 1 and sys.argv[1] == 'fetch': print(fetch())
    else: print('usage: b6_short.py run | dev | check | fetch')
