"""9.9.3 batch C3 (engine), stage 1 'data truth': funding missing or partial is unknown (not pinned, and yesterday unknown closes the
range buy of today: audit D2), every hole of the live window is filled from REST at start with a 'filled' marker (D3), a late websocket
trade updates its own minute (D5), the clock is measured against the server's Date header, pauses the money path past 30 s and the
self-check and ready page say it the right way round (D6), every plan carries a data-quality record that pauses the executors when
blocked (1.6), on-chain option A behind its consistency check and rule NF (1.1), the downside-surprise flag (D1 hook), and the
real-money twin's fee table and trips cache are safe between threads (Q12). 9.9.2 behaviour first where a switch brings it back."""
import os, sys, json, time, threading, math, asyncio, http.server
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eng993 import check, make_home, import_engine, done, PKG
import numpy as np, pandas as pd
home = make_home(); E = import_engine(home)
DATA = lambda **k: E.conf.setdefault('data', {}).update(k)
NOW = pd.Timestamp.now(tz='UTC'); T = NOW.normalize()
FX = f'{home}/data/collect/funding_binance.csv'
def write_funding(days, partial_y=None, missing=()):
    rows = []
    for k in range(days, 0, -1):
        dd = T - pd.Timedelta(days=k)
        if dd in missing: continue
        hrs = (0, 8, 16) if not (k == 1 and partial_y) else (0, 8)[:partial_y]
        for h in hrs: rows.append(dict(t=int((dd + pd.Timedelta(hours=h)).timestamp() * 1000), rate=.0001 * (1 + (k % 7) / 10)))
    pd.DataFrame(rows).to_csv(FX, index=False); E.FCN.update(mt=None, c=None)
def rm(p):
    try: os.remove(p)
    except OSError: pass

# ---- 1. funding: a missing or partial day is unknown, not 0 (audit D2)
write_funding(10, partial_y=2, missing=(T - pd.Timedelta(days=3),))
s = E.W7.load_funding(collected=FX); P = f'{home}/state/pin_test.csv'
DATA(funding_pin_complete=False); rm(P); old = E.pinned_funding(s, P, str((T - pd.Timedelta(days=8)).date()))
y, d3 = T - pd.Timedelta(days=1), T - pd.Timedelta(days=3)
check('1 9.9.2 (funding_pin_complete off): the missing day is pinned as 0 and the partial yesterday as its partial sum (reproduces D2)',
      d3 in old.index and old[d3] == 0. and y in old.index and abs(old[y] - s[y]) < 1e-15, (old.tail(4).to_dict(),))
DATA(funding_pin_complete=True); rm(P)
early = lambda ix: E.funding_day_ok(ix, now=T + pd.Timedelta(hours=1))
new = E.pinned(s, P, str((T - pd.Timedelta(days=8)).date()), False, complete=early)
check('1 9.9.3: neither the missing day nor the partial yesterday is pinned; complete days are', d3 not in new.index and y not in new.index and (T - pd.Timedelta(days=2)) in new.index, new.tail(4).to_dict())
late = E.pinned(s, P, str((T - pd.Timedelta(days=8)).date()), False, complete=lambda ix: E.funding_day_ok(ix, now=T + pd.Timedelta(hours=13)))
check('1 a partial day is pinned once 12:00 UTC of the next day has passed; a day with no event never (it stays unknown)', y in late.index and d3 not in late.index, late.tail(4).to_dict())
# the gate of the real-money twin: yesterday unknown closes today's range buy, the past is untouched
write_funding(200)
b5 = pd.DataFrame({'close': 1.}, index=pd.date_range(T - pd.Timedelta(days=4), NOW.floor('5min'), freq='5min'))
I_ = dict(b5=b5, idx=pd.date_range(T - pd.Timedelta(days=4), T, freq='D'))
cap = {}
def simrt(allow, I, **k): cap['allow'] = np.array(allow); return {}
RT_TRIPS = E.rt_trips; E.SIMRT = simrt; E.rt_trips = lambda *a, **k: None
def gate(**flags):
    DATA(**flags); rm(E.PINF_RT); E.FCN.update(mt=None, c=None); r = E.decide_rt(None, {}, I_, None, str((T - pd.Timedelta(days=3)).date()), 1000.); return cap['allow'].copy(), r['gate']
FDO = E.funding_day_ok; E.funding_day_ok = lambda ix, now=None: FDO(ix, now=T + pd.Timedelta(hours=1))       # 01:00 UTC: yesterday's grace has not passed
a_ok, g_ok = gate(funding_unknown_closes_gate=True)
write_funding(200, partial_y=2); a_unk, g_unk = gate(funding_unknown_closes_gate=True); a_off, g_off = gate(funding_unknown_closes_gate=False, funding_pin_complete=False)
today = np.asarray(b5.index.floor('D') >= T)
check('1 yesterday complete: the gate is decided by the funding rule (known, not closed for being unknown)', not g_ok['unknown'] and g_ok['events_yesterday'] == 3, g_ok)
check('1 yesterday partial (2 of 3 events): unknown, every bar of today is closed for the range buy', g_unk['unknown'] and not a_unk[today].any() and g_unk['why'], (g_unk, a_unk[today][:3]))
check('1 the days before today keep exactly the gate they had (the twin\'s history does not change)', (a_unk[~today] == a_ok[~today]).all())
check('1 9.9.2 (both switches off): the partial yesterday counts as known and today stays open', not g_off['unknown'] and a_off[today].all(), g_off)
DATA(funding_pin_complete=True, funding_unknown_closes_gate=True); E.funding_day_ok = FDO

# ---- 2. holes of the live window are filled from REST at start (audit D3), the clock from the Date header (D6)
SKEW = [45.]; MISSING = set()
def candle(t): p = 70000 + 100 * math.sin(t / 3000.); return dict(timestamp=str(t), open=str(p), high=str(p + 5), low=str(p - 5), close=str(p + 1), volume='1.5')
class R(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def date_time_string(self, timestamp=None): return super().date_time_string(time.time() + SKEW[0])
    def do_GET(self):
        from urllib.parse import urlparse, parse_qs
        q = parse_qs(urlparse(self.path).query); st = int(q.get('start', ['0'])[0]) // 60 * 60; lim = int(q.get('limit', ['1000'])[0]); end = int(time.time()) // 60 * 60
        rows = [candle(t) for t in range(st, min(end, st + lim * 60), 60) if t not in MISSING]
        b = json.dumps(dict(data=dict(ohlc=rows))).encode(); self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(b)
rp = 19000 + os.getpid() % 900; rs = http.server.ThreadingHTTPServer(('127.0.0.1', rp), R); threading.Thread(target=rs.serve_forever, daemon=True).start(); E.REST = f'http://127.0.0.1:{rp}/ohlc'
now_m = int(time.time()) // 60 * 60; lo = now_m - 2 * 86400; hole = (now_m - 30 * 3600, now_m - 24 * 3600)    # a 6-hour hole a day ago
E.live.clear(); E.put([(t, 1., 1., 1., 1., 1.) for t in range(lo, now_m - 600, 60) if not hole[0] <= t < hole[1]])
MISSING.update(range(hole[0] + 600, hole[0] + 780, 60))                                                        # 3 minutes REST has no candle for
E.backfill(max(E.live) + 60)
check('2 9.9.2 start (backfill from the newest live minute): the 6-hour hole in the middle stays (reproduces D3)', E.live_holes(lo, max(E.live)) == [(hole[0], hole[1] - 60)], E.live_holes(lo, max(E.live))[:3])
fo = E.fill_gaps(lo, max(E.live)); fj = json.load(open(f'{home}/state/filled.json', encoding='utf-8'))
check('2 9.9.3: the hole is filled from REST (357 of 360 minutes); the 3 REST lacks stay missing and are counted', fo['holes'] == 1 and fo['filled'] == 357 and fo['still_missing'] == 3, {k: fo[k] for k in ('holes', 'minutes', 'filled', 'still_missing')})
check('2 the filled run is written to state/filled.json with the source "rest" (the filled marker)', fj['runs'] and fj['runs'][0][3] == 'rest' and fj['runs'][0][:2] == [hole[0], hole[1] - 60], fj.get('runs'))
f2 = E.fill_gaps(lo, max(E.live)); f3 = E.fill_gaps(lo, max(E.live))
check('2 a run REST had nothing for is asked once more, then skipped at later starts (no REST calls for it)', f2['calls'] == 1 and f2['filled'] == 0 and f3['calls'] == 0 and f3['still_missing'] == 3, (f2['calls'], f3['calls']))
m0 = pd.DataFrame({'open': [1.], 'high': [1.], 'low': [1.], 'close': [1.], 'volume': [1.]}, index=pd.to_datetime([lo - 60], unit='s', utc=True))
mm = E.merged(m0, now_m - 600); check('2 the bar after start has 3 flat minutes from that hole, not 360 (and the count is in MFL for the record)', E.MFL[0] == 3, E.MFL[0])
off = E.clock_offset(); check('2 the clock offset is measured from the REST answers\' Date header (server 45 s ahead of this computer)', off is not None and abs(off - 45) <= 2, off)
DATA(clock_correct_bar=False); n0 = E.clock_now(); DATA(clock_correct_bar=True); n1 = E.clock_now()
check('2 the bar clock follows the server (clock_correct_bar)', 43 <= n1 - n0 <= 47, n1 - n0)
q = E.dq_record(mm, None, now_m - 900, {})
check('2 the data-quality record blocks the plan: clock off by more than 30 s', [x['k'] for x in q['blocked']] == ['clock'] and q['clock']['offset_s'] and not q['ok'], q['blocked'])
DATA(clock_pause_s=60); q2 = E.dq_record(mm, None, now_m - 900, {}); DATA(clock_pause_s=30)
check('2 within data.clock_pause_s nothing is blocked; the record has the price, candles, funding, on-chain and clock parts', q2['ok'] and all(k in q2 for k in ('price', 'candles', 'funding', 'onchain', 'clock')), q2)
import selfcheck as SC, ready as RDY
def clock_line(snap): return next(x for x in SC.run(home, snap, time.time() - 99)['checks'] if x['name'] == 'שעון המחשב')
c1 = clock_line(dict(last_trade_time=time.time() + 30)); c2 = clock_line(dict(last_trade_time=time.time() - 5, clock_offset_s=45.)); c3 = clock_line(dict(clock_offset_s=-40.))
check('2 self-check: a trade stamped in the future means this clock is BEHIND (9.9.2 said "ahead")', not c1['ok'] and 'מאחר' in c1['detail'], c1)
check('2 self-check with the measured offset: +45 = behind, -40 = ahead', 'מאחר' in c2['detail'] and 'מקדים' in c3['detail'] and not c2['ok'], (c2, c3))
rl = next(x for x in RDY.check(home, dict(clock_offset_s=45.))['checks'] if 'שעון' in x.get('name', ''))
check('2 the ready page shows the measured offset (9.9.2 never passed it: always "not measured")', '+45.0' in rl.get('detail', '') and "clock_offset_s=clock_offset()" in open(f'{PKG}/app/engine.py', encoding='utf-8').read(), rl)
SKEW[0] = 0.; E.CLK.update(samples=[], offset_s=None, t=None)

# ---- 3. a late websocket trade updates its own minute (audit D5)
import websockets
M = (int(time.time()) // 60 - 30) * 60
TR = [(100., M + 5), (105., M + 20), (110., M + 61), (90., M + 30)]           # the last one arrives late, for the earlier minute
async def serve(ws, path=None):
    for p, t in TR: await ws.send(json.dumps(dict(event='trade', channel='live_trades_btcusd', data=dict(price=p, amount=1., timestamp=str(t), microtimestamp=str(int(t * 1e6)), type=0))))
    await asyncio.sleep(30)
def run_ws(flag):
    DATA(ws_minute_merge=flag); E.live.clear(); port = 19900 + os.getpid() % 90 + (1 if flag else 0); E.WS = f'ws://127.0.0.1:{port}'
    async def main():
        async with websockets.serve(serve, '127.0.0.1', port):
            t = asyncio.ensure_future(E.ws_loop()); await asyncio.sleep(2.5); t.cancel()
            try: await t
            except BaseException: pass
    asyncio.run(main()); return dict(E.live)
old = run_ws(False); new = run_ws(True)
check('3 9.9.2: the late trade starts its minute again and wipes it (open=high=low=close=90, volume 1: reproduces D5)', old.get(M) and old[M][1:] == (90., 90., 90., 90., 1.), old.get(M))
check('3 9.9.3: the minute keeps its open 100 and high 105, takes the low 90 and the 3 trades\' volume; the next minute is untouched',
      new.get(M) and new[M][1] == 100. and new[M][2] == 105. and new[M][3] == 90. and new[M][5] == 3. and new.get(M + 60) and new[M + 60][1:5] == (110., 110., 110., 110.), (new.get(M), new.get(M + 60)))
check('3 the close follows trade time (the late trade at :30 is after :20, so it is the close)', new[M][4] == 90.)

# ---- 4. the executors pause on a blocked data-quality record
import livebot as LB, margin as MG
TT = [1_800_000_000.]; PX = [70000.]
bot = LB.LiveBot(make_home(), cfg=dict(poll_sec=1), clock=lambda: TT[0], sim_quote=lambda: dict(bid=PX[0] - 1, ask=PX[0] + 1, last=PX[0]), log=lambda *a: None); bot.set_mode('shadow', usd=1000.)
iso = lambda t: pd.Timestamp(t, unit='s', tz='UTC').strftime('%Y-%m-%d %H:%M:%S+00:00')
def plan(dq=None): return dict(t=iso(TT[0]), px=PX[0], twin=dict(value=1000., capital=1000., core_target=.5, decision_day='2027-01-15', bid=dict(state=0)), short=dict(window=False), dq=dq)
BL = dict(ok=False, blocked=[dict(k='clock', why='שעון המחשב מקדים ב-45 שניות')])
# 9.9.3 batch C7 (review r5): changed on purpose. A clock-only block is an entry block now (sales and exits go on); stale candles pause
BLC = dict(ok=False, blocked=[dict(k='candles', why='הנר האחרון בנתונים בן 20 דקות')])
for i in range(2): TT[0] += 10; bot.set_plan(plan(BLC)); bot.step()
opn = [c for c, o in bot.venue.ords.items() if o['status'] == 'open']
check('4 a plan marked blocked (stale candles) pauses the account ("dq") and no order goes out', 'dq' in bot.st['pauses'] and not opn, (bot.st['pauses'], opn))
for i in range(2): TT[0] += 10; bot.set_plan(plan(BL)); bot.step()
opn = [c for c, o in bot.venue.ords.items() if o['status'] == 'open']
check('4 a clock-only block: no pause, an entry block; the core buy does not go out (C7)', 'dq' not in bot.st['pauses'] and bot.st.get('dq_entry') and not opn, (bot.st['pauses'], bot.st.get('dq_entry'), opn))
for i in range(2): TT[0] += 10; bot.set_plan(plan(dict(ok=True, blocked=[]))); bot.step()
opn = [c for c, o in bot.venue.ords.items() if o['status'] == 'open']
check('4 once the record is clean the pause lifts and the core order is placed', 'dq' not in bot.st['pauses'] and not bot.st.get('dq_entry') and len(opn) == 1, (bot.st['pauses'], opn))
b0 = LB.LiveBot(make_home(), cfg=dict(poll_sec=1, safety=dict(dq_pause=False)), clock=lambda: TT[0], sim_quote=lambda: dict(bid=PX[0] - 1, ask=PX[0] + 1, last=PX[0]), log=lambda *a: None); b0.set_mode('shadow', usd=1000.)
for i in range(2): TT[0] += 10; b0.set_plan(plan(BL)); b0.step()
check('4 safety.dq_pause off: the blocked record is ignored (9.9.2 had no record)', 'dq' not in b0.st['pauses'] and not b0.st.get('dq_entry'))
TT[0] += 10; bot.set_plan(plan('not a dict')); bot.step(); check('4 a malformed dq is ignored (defensive read)', 'dq' not in bot.st['pauses'])
mb = MG.MarginBot(make_home(), name='m', cfg={}, log=lambda *a: None, clock=lambda: TT[0]); mb.set_plan(dict(t=iso(TT[0]), px=70000., dq=BL)); p_, fr, why = mb._px_fresh()
mb.set_plan(dict(t=iso(TT[0]), px=70000., dq=dict(ok=True, blocked=[]))); p2, fr2, _ = mb._px_fresh()
check('4 margin: a blocked record makes the plan not fresh (no new short); a clean one is fresh', not fr and 'איכות הנתונים' in why and fr2, (fr, why, fr2))

# ---- 5. on-chain option A (stage 1.1) and rule NF
cm = E.cm_frozen(); last = cm.index.max()
DATA(onchain_live=False); c0, i0 = E.cm_frame(); check('5 onchain_live off (default): the frozen file, reduced mode after its end', c0.index.max() == last and i0['source'] == 'frozen' and i0['mode'] == 'reduced', i0)
DATA(onchain_live=True); c1_, i1 = E.cm_frame(); check('5 on, but no cm_live.csv yet: still the frozen file, and it says why', i1['source'] == 'frozen' and 'cm_live' in (i1.get('why') or ''), i1)
cols = ['PriceUSD', 'CapMVRVCur', 'HashRate', 'AdrActCnt', 'SplyCur', 'TxTfrCnt', 'FlowInExNtv', 'FlowOutExNtv']
lv = cm[cols].loc[pd.Timestamp('2024-01-01', tz='UTC'):].copy(); ext = pd.DataFrame({c_: lv[c_].iloc[-2] for c_ in cols}, index=pd.date_range(last + pd.Timedelta(days=1), periods=20, freq='D'))
lvx = pd.concat([lv, ext]); lvx.index.name = 'time'; out = lvx.copy(); out.index = out.index.strftime('%Y-%m-%d'); out.to_csv(E.CML)
c2_, i2 = E.cm_frame(); check('5 on, cm_live present but not yet checked: still frozen, the check is asked for', i2['source'] == 'frozen' and i2.get('need_check'), i2)
seen = {}
def fake_core(px, volx, c_, idx, nf=None):
    seen.setdefault('frames', []).append(c_); e = (c_.CapMVRVCur.reindex(idx) > 2.).astype(float); return None, None, None, None, e
d = pd.DataFrame({'close': cm.PriceUSD.loc[pd.Timestamp('2023-01-01', tz='UTC'):last].ffill(), 'volume': 1.}).dropna()
real_core = E.core_E; E.core_E = fake_core
r = E.onchain_check(d, lv=E.cm_live_frame(), cm=cm)
alt = seen['frames'][1]; ovd = lv.index[lv.CapMVRVCur.notna()][5]
check('5 the check compares the confirmed target with the frozen rows and with cm_live\'s rows over the overlap (identical values: 100%)', r['ok'] and r['match_pct'] == 100. and r['n_days'] > 300, {k: r.get(k) for k in ('ok', 'match_pct', 'n_days', 'error')})
E.wjson(E.OCKF, r); E.OCK['res'] = None; c3_, i3 = E.cm_frame()
check('5 a passed check for this overlap: cm_live\'s rows are merged after the frozen file\'s last row (20 more days of MVRV)', i3['source'] == 'frozen+cm_live' and c3_.index.max() == ext.index[-1] and c3_.loc[:last].equals(cm), i3)
bad = lvx.copy(); bad.loc[bad.index[::20], 'CapMVRVCur'] = 9.; bad.loc[bad.index[1::20], 'CapMVRVCur'] = .5; bo = bad.copy(); bo.index = bo.index.strftime('%Y-%m-%d'); bo.to_csv(E.CML)
r2 = E.onchain_check(d, lv=E.cm_live_frame(), cm=cm); E.wjson(E.OCKF, r2); E.OCK['res'] = None; c4_, i4 = E.cm_frame()
check('5 cm_live that disagrees on ~10% of the days fails the 99% gate, and the core stays on the frozen file (reduced, says why)', not r2['ok'] and r2['match_pct'] < 99 and i4['source'] == 'frozen' and '99%' in (i4.get('why') or ''), (r2.get('match_pct'), i4))
lv2 = lvx.drop(columns=['TxTfrCnt', 'FlowInExNtv', 'FlowOutExNtv']); seen.clear(); E.onchain_check(d, lv=lv2, cm=cm); alt = seen['frames'][1]
check('5 a column cm_live does not carry is empty on the overlap days in the checked frame (as it will be after the frozen file)', alt.TxTfrCnt.loc[lv.index[lv.CapMVRVCur.notna()]].isna().all() and alt.PriceUSD.equals(cm.PriceUSD))
E.core_E = real_core; DATA(onchain_live=False); c5_, i5 = E.cm_frame(); check('5 with the switch off a passed check changes nothing (frozen file only)', c5_.equals(cm) and i5['source'] == 'frozen')
# NF: no floor / ceiling from value_percentile on a day without an MVRV rank
idx = pd.date_range('2020-01-01', periods=900, freq='D', tz='UTC'); px = pd.Series(np.r_[np.linspace(100, 300, 800), np.linspace(300, 120, 100)], index=idx)
mv = pd.Series(np.r_[np.linspace(1, 3, 800), np.full(100, np.nan)], index=idx)
F = pd.DataFrame({'mvrv': np.log(mv), 'mayer': np.log(px / px.rolling(200, min_periods=150).mean())}, index=idx)
sv = (E.M.features, E.M.gal_targets, E.M.trend_basket)
E.M.features = lambda p, v, c: F; E.M.gal_targets = lambda p, F_, th, st: (pd.Series(0., index=idx), None); E.M.trend_basket = lambda p: pd.Series(0., index=idx)
_, _, _, q0, e_off = E.core_E(px, None, None, idx, nf=False); _, _, _, q1, e_on = E.core_E(px, None, None, idx, nf=True)
E.M.features, E.M.gal_targets, E.M.trend_basket = sv
tail = idx[-100:]; fl = tail[(q0.reindex(tail) < .1).values]
check('5 NF off (frozen): on the days without MVRV the 200-day ratio\'s low rank lifts the target to 75% (the Mayer floor)', len(fl) > 10 and (e_off[fl] == .75).all(), len(fl))
check('5 NF on: no floor there (target stays 0); days that have an MVRV rank keep the frozen rule', (e_on[fl] == 0.).all() and e_on[idx[:800]].equals(e_off[idx[:800]]))
check('5 the rule is off by default (rules.no_value_floor_without_mvrv)', E.RUL('no_value_floor_without_mvrv', False) is False and json.load(open(f'{PKG}/config.example.json', encoding='utf-8'))['rules']['no_value_floor_without_mvrv'] is False)

# ---- 6. the downside surprise (D1 hook) in every plan
import rangemodel as RGM
rng = np.random.default_rng(3); hidx = pd.date_range('2024-01-01', periods=24 * 500, freq='h', tz='UTC')
hc = pd.Series(70000 * np.exp(np.cumsum(rng.normal(0, .004, len(hidx)))), index=hidx)
calm = RGM.down_surprise(hc); crash = hc.copy(); crash.iloc[-4:] = crash.iloc[-5] * np.array([.985, .97, .955, .94])
dn = RGM.down_surprise(crash)
check('6 R53 model: a calm 4 hours is no surprise; -6% in 4 hours (sigma 0.4%/h) is below the 5% level', calm and not calm['down'] and dn['down'] and dn['level_px'] > crash.iloc[-1], (calm, dn))
E.RGM.hourly = lambda m: crash if SV['crash'] else hc
SV = {'crash': True}; mm2 = pd.DataFrame({'close': [float(crash.iloc[-1])]}, index=[crash.index[-1] + pd.Timedelta(minutes=59)])
bar = int(time.time()) // 300 * 300 - 300; sp = E.surprise_now(mm2, bar)
check('6 the plan gets surprise = {down4h True, active, t}, and the time is kept in state/surprise.json', sp['down4h'] and sp['active'] and sp['t'] == bar + 60 and os.path.exists(f'{home}/state/surprise.json'), sp)
lb = LB.LiveBot(make_home(), cfg=dict(poll_sec=1), clock=lambda: bar + 3600, log=lambda *a: None); lb.plan = dict(surprise=sp); a1 = lb._surprise_active()
SV['crash'] = False; E.SUR['hk'] = None; mm3 = pd.DataFrame({'close': [float(hc.iloc[-1])]}, index=mm2.index); sp2 = E.surprise_now(mm3, bar + 25 * 3600); lb.clock = lambda: bar + 25 * 3600; lb.plan = dict(surprise=sp2); a2 = lb._surprise_active()
check('6 the executor sees it for 24 hours, and not after (a later calm bar sends active False)', a1 and not sp2['down4h'] and not sp2['active'] and not a2, (a1, sp2, a2))

# ---- 7. the real-money twin between threads (audit Q12)
fa, fb = [.0025, .0025], [.001, .001]; bad_ = {'n': 0}
def race(on, n=3000):
    E.conf.setdefault('engine_safety', {})['rt_lock'] = on; bad_['n'] = 0; stop = [False]
    def other():
        while not stop[0]: E.rt_exchange(fb)
    th = threading.Thread(target=other, daemon=True); th.start()
    for i in range(n):
        nm, fp, _ = E.rt_exchange(fa)
        for _k in range(3): pass
        if E.W7.EXCHANGES[nm]['fm'] != .0025: bad_['n'] += 1
    stop[0] = True; th.join(); return bad_['n']
sys.setswitchinterval(1e-6); n_off = 0; t_race = time.time()
while not n_off and time.time() - t_race < 60: n_off = race(False)        # on a busy machine the two threads can miss each other for a whole round: repeat until the old fault shows
n_on = race(True); sys.setswitchinterval(.005)
check('7 9.9.2 (rt_lock off): one shared fee entry, an account reads the other account\'s fees mid-computation (reproduces Q12)', n_off > 0, n_off)
check('7 9.9.3: each fee pair has its own entry, never changed: 0 wrong reads', n_on == 0, n_on)
calls = []; E.W6.replay = lambda P, nm: calls.append(nm) or ('trips', nm); E.W6.Z.Prep = lambda I, F: None
def trips_run(on):
    E.conf['engine_safety']['rt_lock'] = on; calls.clear(); pr = {}
    for f_ in (fa, fb, fa, fb, fa, fb):
        nm, fp, key = E.rt_exchange(f_); RT_TRIPS(pr, None, None, nm, key)
    return len(calls), pr
n_off, _ = trips_run(False); n_on, pr_ = trips_run(True)
check('7 the trips cache: one slot in 9.9.2 replays the history on every switch of fees (6 of 6); per fee pair in 9.9.3 (2 of 6)', n_off == 6 and n_on == 2 and len(pr_['rt_trips_d']) == 2, (n_off, n_on))
done()
