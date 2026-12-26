"""V0.11 stage 2, batch S2F: the scenarios of the glide dial (not a test itself; tests/test_v011_s2f.py runs it).

runs(app)   the six compressed days of tests/s2e_scen.py (every module in real money at once, the owner moving the harvest) at the owner's dial 1 and 0.6, under
            halt_mode warn, entry and stop. tests/fixtures/s2f_base.json.gz holds them as recorded on the code before this batch:
            python3 tests/s2f_scen.py <app folder> <output file>.
research()  the numbers the goal cards show, read from the text of the research's own result files (nothing is computed on market data; every one ends by 2025-12-08).
            tests/fixtures/s2f_research.json holds them: python3 tests/s2f_scen.py research <output file>.
No internet, no keys, no real orders, no stored market data."""
import os, sys, json, gzip, re
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
import s2c_scen as SC, s2e_scen as SE

CASES = [(hm, d) for hm in ('warn', 'entry', 'stop') for d in (1., .6)]


def run(hm, dial, app=None, enforce=None, cfg=None, hook=None, watch=None):
    r, b, x = SE.mods(hm, app=app, enforce=enforce, cfg=dict(cfg or {}, risk_dial=dial), hook=hook, watch=watch)
    return json.loads(json.dumps(r)), b, x


def name(hm, dial): return f'{hm}:{dial:g}'


def base():
    with gzip.open(os.path.join(here, 'fixtures', 's2f_base.json.gz'), 'rt', encoding='utf-8') as f: return json.load(f)


def record(app, out):
    r = dict(note='recorded on the code before batch S2F: python3 tests/s2f_scen.py <app> <out>', runs={name(h, d): run(h, d, app=app)[0] for h, d in CASES})
    with open(out, 'wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0) as f: f.write(json.dumps(r, separators=(',', ':')).encode())
    SC.cleanup(); return r


def _num(x): return float(re.sub(r'[%x,+$*]', '', str(x).split('[')[0]).strip())


def research(root=os.path.join(here, '..', 'research_V0.11', 'out')):
    """{name of the number: its value}, or None when the research's folder is not here"""
    if not os.path.isdir(root): return None
    import csv, numpy as np
    rd = lambda *p: open(os.path.join(root, *p), encoding='utf-8').read(); tb = lambda t: [[c.strip() for c in l.strip().strip('|').split('|')] for l in t.splitlines() if l.startswith('|')]; o = {}; Y = ('1 y', '3 y', '6 y')
    D7 = rd('D7', 'RESULTS_D7.md'); i = D7.index('## D7.3'); j = D7.index('P(NAV ever below'); k = D7.index("The owner's card", j); A = {(r[0], r[1], r[2]): r for r in tb(D7[i:j]) if len(r) == 8 and r[1].endswith('%')}; B = {(r[0], r[1], r[2]): r for r in tb(D7[j:k]) if len(r) == 8 and r[1].endswith('%')}
    for y in Y:
        for d in ('30', '50', '65'):
            for c in ('1', '0.75', '0.5'): o[f'DD {c} {d} {y}'] = _num(A[c, d + '%', y][3])
            o[f'S1 {d} {y}'] = _num(A['1', d + '%', y][6]); o[f'S2 {d} {y}'] = _num(A['1', d + '%', y][7])
        for d in ('70', '50', '35'): o[f'NAV {d} {y}'] = _num(B['1', d + '%', y][3])
    r = next(r for r in tb(D7) if r[0] == '28 pre-S3 windows' and r[1] == 'price'); o.update({'friction ' + q: _num(r[c]) for q, c in (('n', 2), ('mean', 3), ('p10', 4), ('median', 5), ('p90', 6), ('worse_share', 7), ('worst', 8))})
    w = np.array([_num(r[2]) for r in tb(D7) if len(r) == 7 and re.match(r'20\d\d-\d\d-01$', r[0]) and r[1] == 'no'])          # ('no' = the window ends before the sealed year)
    o.update({'starts ' + q: float(v) for q, v in dict(n=len(w), lo=w.min(), p10=np.quantile(w, .1), p25=np.quantile(w, .25), median=np.median(w), p75=np.quantile(w, .75), p90=np.quantile(w, .9), hi=w.max(), neg=(w < 0).sum()).items()})
    H = list(csv.DictReader(open(os.path.join(root, 'D14', 'D14_4a_hours.csv')))); D2 = rd('D2', 'RESULTS_D2.md'); cap = next(q[0] for q in tb(D2) if q[1:4] == ['FIFO', 'flat', 'sold'])          # (cap = the account of the research's first tables)
    H = [r for r in H if (r['cost'], r['book'], r['capital'], r['rule']) == ('cex0', cap + 'p', cap, 'price')]; g = lambda c: np.array([float(r[c]) for r in H]); c, m, s2 = g('cagr'), g('maxdd'), g('cagr_S2'); own = next(q for q, r in enumerate(H) if r['hour'] == '0')
    o.update({'hours ' + q: float(v) for q, v in dict(lo=c.min(), hi=c.max(), median=np.median(c), sd=c.std(ddof=1), own=c[own], rank=1 + (c > c[own]).sum(), worst_hour=float(H[int(c.argmin())]['hour']), dd_lo=m.min(), dd_hi=m.max(), dd_median=np.median(m), own_s2=s2[own], median_s2=np.median(s2)).items()}); o['deepest'] = float(m[own])
    r = {q[3]: q for q in tb(D2) if len(q) > 5 and q[:3] == [cap, 'FIFO', 'flat']}; o['tax t_sold'] = _num(r['sold'][4]); o['tax t_never'] = _num(r['never sold'][4]); o['tax w_never'] = _num(re.search(r'hold never sold; descriptive\): median ([\d.]+)%', D2).group(1))
    for q in tb(D2[D2.index('**Part 2, 5-year windows**'):]):
        k = {'F20 (F20)': 'F20', 'F40 (F40)': 'F40', 'NO20 (NO20)': 'NO20', 'NO40 (NO40)': 'NO40', 'B45 (F20)': 'B45|F20'}.get(q[0])
        if k and f'beat {k} sold' not in o: o[f'beat {k} sold'] = _num(q[1]); o[f'beat {k} never'] = _num(q[4])          # (the first table: no deposits)
    D1 = rd('D1', 'RESULTS_D1.md')
    for q in tb(D1):
        if len(q) == 8 and q[0] in ('10', '25', '50') and q[5].endswith('%'): o.update({f'glide {q[0]} median': _num(q[1]), f'glide {q[0]} p10': _num(q[2]), f'glide {q[0]} wins': _num(q[5])})
    D3 = rd('D3', 'RESULTS_D3.md'); r = next(q for q in tb(D3) if q[:3] == [cap, '2%', '100%'] and q[5].endswith('%')); o['venue single'] = _num(r[5]); o['venue split'] = _num(r[10])
    y = re.search(r'the split pays in (\d+) of (\d+) rows, all at p (\d)%/LGD 100%.*?about (\d) points \(([\d.]+)-[\d.]+ in the bootstrap without failures, [\d.]+-([\d.]+) on', D3); o.update({'venue ' + q: float(v) for q, v in zip(('pays', 'of', 'haz', 'cost', 'cost_lo', 'cost_hi'), y.groups())})
    y = re.search(r'In the 2022-start sensitivity [^\n]*?the split pays in (\d+)/(\d+) rows at ' + cap + r' USD, (\d+)/\2 rows at 1000 USD \(p ' + y.group(3) + '%/LGD 100%', D3); o.update({'venue ' + q: float(v) for q, v in zip(('s2_small', 's2_of', 's2_big'), y.groups())})
    P = json.load(open(os.path.join(root, 'B7', 'B7.json')))['B7.5_fix2']['4h']['pooled']
    for k in ('S1', 'S2'): o.update({f'band {k} n': P[k]['n'], f'band {k} is_pid': P[k]['pid']['is_mean'], f'band {k} is_r53': P[k]['r53']['is_mean'], f'band {k} pmm': P[k]['pid']['p_miss_after_miss']})
    return {k: round(float(v), 6) for k, v in o.items()}

if __name__ == '__main__':
    os.fsync = lambda fd: None; os.environ['BOT_NO_CONTINUE'] = '1'
    if sys.argv[1] == 'research': json.dump(dict(note='the numbers of the goal cards as the research files of V0.11 have them: python3 tests/s2f_scen.py research <out>', numbers=research()), open(sys.argv[2], 'w'), indent=0); sys.exit(0)
    r = record(os.path.abspath(sys.argv[1]), sys.argv[2])
    for k, v in r['runs'].items(): print(k, len(v['orders']), 'orders', len(v['cancels']), 'cancels', v['core'], v['halts'])
