"""V0.03: the run that research_V0.03/PREREG.md registered (committed before this ran). Reads the store data/hist/btc.sqlite read-only and
writes research_V0.03/out/. No network, no key, no account data. Usage: python research_V0.03/r_v003.py [home] [A|B|C ...]"""
import os, sys, json, time
import numpy as np, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(here); sys.path.insert(0, os.path.join(ROOT, 'app')); sys.path.insert(0, os.path.join(ROOT, 'frozen'))
import histstore as HS, costs as CO, measure as ME, replay as RP, superaudit as SA, gbm28 as GB, analog2 as AN2
OUT = os.path.join(here, 'out')
def log(*a): print(time.strftime('%H:%M:%S'), *a, flush=True)
def put(name, v):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f: json.dump(v, f, ensure_ascii=False, indent=1, default=str)


def minutes(S):
    m = S.m1(); idx = pd.to_datetime(m['em'] * 60, unit='s', utc=True)
    return pd.DataFrame(dict(open=m['o'], high=m['h'], low=m['l'], close=m['c'], volume=m['vs'] / 1e8), index=idx)


def summary(res):
    """per frame and variant at the reference size: realizable or not, p*, hold mean and t against its bar"""
    out = {}
    for f, r in (res.get('frames') or {}).items():
        R = (r or {}).get('real') or {}
        for kind in ('open', 'pull'):
            x = (R.get(kind) or {}).get('100') or {}
            out.setdefault(f, {})[kind] = dict(realizable=x.get('realizable'), p=x.get('p'), d=x.get('d'), verdict=x.get('verdict'), why=x.get('why'),
                                               fit_lb=(x.get('fit') or {}).get('lower_bound'), hold_mean=(x.get('hold') or {}).get('mean_net'), hold_t=(x.get('hold') or {}).get('t'), hold_n=(x.get('hold') or {}).get('n'))
    return dict(frames=out, realizable=res.get('realizable_frames'), headline=res.get('headline'))


def study_a(S):
    C = CO.Costs(fee_side=.0025, fee_src='מוצהר 0.25% (taker)', fee_maker=0., fee_maker_src='נמדד מהיתרה: 0%')
    res = ME.run(S, C, out_dir=os.path.join(OUT, 'measure_measured'), log=log); put('A_measured.json', dict(costs=C.view(), summary=summary(res)))
    sens = {}
    for mk in (.001, .0015):
        Cs = CO.Costs(fee_side=.0025, fee_maker=mk, fee_maker_src=f'רגישות: {mk * 100:.2f}%'); r = ME.run(S, Cs, out_dir=os.path.join(OUT, f'measure_maker_{mk}'), log=log)
        sens[f'{mk * 100:.2f}%'] = summary(r)
    put('A_sensitivity.json', sens)
    vh = os.path.join(OUT, 'vault'); os.makedirs(os.path.join(vh, 'state'), exist_ok=True)
    v = ME.vault_once(S, res, RP.Replay(vh, version='0.03'), C); put('A_vault.json', v)
    return res


def study_b(S, m=None):
    """R3 as research_8.1/r3.py, its paths made local; FEE 0.0025 (registered) and 0.0 (measured); the gate of its PREREG"""
    import reverse_bot_v2 as M
    m = minutes(S) if m is None else m; SLIP = .0005; out = {}
    d = M.bars(m, '1D'); d.index = d.index - pd.Timedelta(days=1); idx = d.index
    cm = pd.read_csv(os.path.join(ROOT, 'frozen', 'cm_btc.csv'), parse_dates=['time']).set_index('time'); cm.index = cm.index.tz_localize('UTC')
    pre = cm.PriceUSD.dropna(); pre = pre[pre.index < idx[0]]
    px = pd.concat([pre, d.close]); F = M.features(px, pd.concat([pd.Series(np.nan, index=pre.index), d.volume]), cm)
    b5 = M.bars(m, '5min'); lr = np.log(d.close).diff(); vol = lr.rolling(30, min_periods=30).std(); may = d.close / d.close.rolling(200, min_periods=200).mean(); dt = idx + pd.Timedelta(days=1)
    vol5 = pd.Series(vol.values, index=dt).reindex(b5.index, method='ffill').values; may5 = pd.Series(may.values, index=dt).reindex(b5.index, method='ffill').values
    day = np.clip(np.searchsorted(idx.values, (b5.index - pd.Timedelta(seconds=1)).floor('D').values), 0, len(idx) - 1); n = len(b5)
    for FEE in (.0025, 0.):
        for start in ('2022-01-01', '2016-01-01'):
            t_start = pd.Timestamp(start, tz='UTC')
            _, choices = M.harvest_walk(b5, vol5, may5, day, len(idx), 500., FEE, .1, t_start)
            ks, ms, ws = [np.full(n, x) for x in (M.DEFAULT[0], M.DEFAULT[1], M.DEFAULT[3])]
            for y, kk, mm, vv, ww in choices:
                c = int(np.searchsorted(b5.index, pd.Timestamp(f'{y}-01-01', tz='UTC'))); ks[c:], ms[c:], ws[c:] = kk, mm, ww
            g = M.meta_gate(d, F, idx[0].strftime('%Y-%m-%d'), .8); gate = pd.Series(g.values, index=dt).reindex(b5.index, method='ffill').fillna(True).values.astype(bool)
            newday = np.r_[True, day[1:] != day[:-1]]; E5 = np.zeros(n); Vd = pd.Series(d.volume.values, index=dt).reindex(b5.index, method='ffill').fillna(0).values
            s = int(np.searchsorted(b5.index, t_start))
            r = M.unified(b5.high.values, b5.low.values, b5.close.values, b5.volume.values, Vd, vol5, E5, newday, gate, day, s, n, ks, ms, ws, 20, FEE, SLIP, .0005, .1, .1, 1.0, len(idx), 1000.)
            eq, pnl, hold, nl, ent, t0, qty, et, es, ep, eqq, tr = r
            q = pd.Series(eq, index=idx).dropna(); q = q[q.index >= t_start]; last = float(b5.close.iloc[-1])
            open_mtm = last * (1 - FEE) / (ent * (1 + FEE)) - 1 if nl else np.array([]); allp = np.r_[pnl, open_mtm]
            yrs = {}
            for y in range(q.index[0].year, q.index[-1].year + 1):
                a = q[q.index.year == y]
                if len(a) > 5: yrs[y] = round((a.iloc[-1] / a.iloc[0] - 1) * 100, 2)
            ta = float(allp.mean() / allp.std() * np.sqrt(len(allp))) if len(allp) > 1 else None
            hb = d.close[d.index >= t_start]
            row = dict(closed=len(pnl), open=int(nl), mean_incl_open_pct=round(float(allp.mean() * 100), 3) if len(allp) else None, t_incl_open=round(ta, 2) if ta else None,
                       sleeve_final=round(float(q.iloc[-1]), 2), sleeve_ret_pct=round(float(q.iloc[-1] / 1000 - 1) * 100, 2), sleeve_max_dd=round(float((q / q.cummax() - 1).min() * 100), 1),
                       hold_ret_pct=round(float(hb.iloc[-1] / hb.iloc[0] - 1) * 100, 1), years=yrs)
            if start == '2022-01-01':
                npos = sum(1 for y, v in yrs.items() if 2022 <= y <= 2026 and v > 0)
                row['passed'] = bool((row['mean_incl_open_pct'] or 0) > 0 and (ta or 0) >= 2.4 and row['sleeve_final'] > 1000 and npos >= 3)
            out[f'fee_{FEE}_{start}'] = row; log('R3', FEE, start, row.get('passed'), row['t_incl_open'], row['sleeve_final'])
    put('B_r3.json', out); return out


def study_c(S, m=None):
    m = minutes(S) if m is None else m; c = m.close; bars = {1: c}
    for tf in (5, 15, 60, 240, 1440): bars[tf] = c.resample(f'{tf}min', label='right', closed='right').last().dropna()
    g = SA.grid(bars); put('C_grid.json', g)
    cnt = {}
    for x in g.get('all') or []:
        for v in ('cex', 'perp'): vv = (x.get(v) or {}).get('verdict'); cnt.setdefault(v, {}).setdefault(vv, 0); cnt[v][vv] += 1
    log('grid', g.get('cells'), 'cells', cnt); return g


def study_de(S, which):
    d = GB.daily_from_store(S); out = {}
    if 'D' in which: out['D'] = GB.run(d); put('D_gbm28.json', out['D']); log('gbm28', out['D'].get('verdict'), out['D'].get('hold'))
    if 'E' in which: out['E'] = AN2.run(d); put('E_analog2.json', out['E']); log('analog2', out['E'].get('verdict'), out['E'].get('hold'))
    return out


def main(home=None, which=('A', 'B', 'C', 'D', 'E')):
    home = home or ROOT; S = HS.Store(HS.path_of(home), ro=True); T = {}; t0 = time.time(); m = None
    if 'B' in which or 'C' in which: m = minutes(S); log('minutes', len(m))
    for k, fn in (('A', lambda: study_a(S)), ('B', lambda: study_b(S, m)), ('C', lambda: study_c(S, m)), ('DE', lambda: study_de(S, which))):
        if k == 'DE' and not ({'D', 'E'} & set(which)): continue
        if k != 'DE' and k not in which: continue
        t = time.time()
        try: fn()
        except Exception as e:
            import traceback; put(f'{k}_error.json', dict(error=f'{type(e).__name__}: {e}', tb=traceback.format_exc()[-3000:])); log(k, 'failed', type(e).__name__, e)
        T[k] = round(time.time() - t, 1)
    put('timing.json', dict(seconds=T, total=round(time.time() - t0, 1)))


if __name__ == '__main__':
    a = sys.argv[1:]; home = a[0] if a and os.path.isdir(a[0]) else None; which = [x for x in a if x in ('A', 'B', 'C', 'D', 'E')] or ['A', 'B', 'C', 'D', 'E']
    main(home, which)
