"""V0.11 stage 1, batch F1 (integrity and history): the field bugs of the owner's V0.10 run (field report A1-A4).
FB-1: the history page (/api/history, history.html) raised AttributeError on every open: engine.hist_get called replay.build, which the
module lost when it became the 9.9.21 time machine (since the 9.9.23 import). replay.build exists again: the page's route answers through
the engine, the replay is the frozen V7 run itself, it is deterministic (the same inputs give the same bytes) and causal (the past
decisions do not move when later days are added).
FB-2: "previous decisions changed" stayed on ("V6 integrity -1", changed -1 for V3/V4/V5/D on every bar). The root cause, reproduced here:
-1 is not a count (stage 0 returned it whenever the new run had fewer rows than the old file), the old file held the rows V0.10's lineage
merge unioned into it from the older installs, and the alarm was raised again on every bar from the cached result of the daily paper run.
Fixtures: two older installs (a 9.9.22 and a V0.06 folder) merged into this one by lineage.merge_all as V0.10 did; the engine's own D and
V3 blocks of mainloop are run as they are, bar after bar, with its own alarm line.
FB-3: /api/audit and /api/basepoint answer at once from their saved result (a job computes them) and the unified snapshot records the
reason of every view it could not collect.
FB-4: a listing that met the temporary file of an atomic write (state/aware.json.tmp) after it was renamed: FileNotFoundError in
/api/system. Deterministic interleavings (the writer's rename lands right after the listing saw the file) against every view that lists a
folder the bot writes, and a writer thread against the views.
Each check fails on the stage-0 code and passes on the change; each switch off gives stage 0 back (checked too). A throwaway bot folder with
synthetic 5-minute data and mock amounts: no internet, no keys, no orders."""
import os, sys, json, time, threading, http.client, shutil, socket, textwrap, inspect, re, traceback, tempfile, types
here = os.path.dirname(os.path.abspath(__file__)); APP = os.path.join(here, '..', 'app'); sys.path.insert(0, here); sys.path.insert(0, APP)
os.environ['BOT_NO_CONTINUE'] = '1'
from eng993 import make_home, import_engine, check, done, HOMES
import numpy as np, pandas as pd

home = make_home(dict(verify_on_start=False, record=False, lab_on=False, eth=False, reconcile=False, news=dict(on=False)))
E = import_engine(home); SENT = []; E.tg = lambda *a, **k: SENT.append(a[0] if a else '')
ES_CFG = E.conf.setdefault('engine_safety', {}); _OLD = {}


def sw(k, v, sec=None):
    """a config switch for the next lines (engine_safety unless sec names another section); None = back to what it was"""
    d_ = ES_CFG if sec is None else E.conf.setdefault(sec, {}); key_ = (sec, k)
    if v is None:
        if key_ in _OLD:
            o_ = _OLD.pop(key_)
            if o_ is KeyError: d_.pop(k, None)
            else: d_[k] = o_
        return
    _OLD.setdefault(key_, d_.get(k, KeyError)); d_[k] = v


def sect(name, fn):
    try: fn()
    except Exception: check(name + ' (ran without an error)', False, traceback.format_exc()[-900:])


srv = E.Srv(('127.0.0.1', 0), E.H); port = srv.server_address[1]; E.PORT = port; E.S['port'] = port
threading.Thread(target=srv.serve_forever, daemon=True).start()


def get(path, timeout=180):
    k = http.client.HTTPConnection('127.0.0.1', port, timeout=timeout); k.request('GET', path); r = k.getresponse(); b = r.read(); k.close()
    return r.status, (json.loads(b) if b[:1] in (b'{', b'[') else b)


def bars(days, seed=3):
    """synthetic 5-minute bars (a random walk), ending at the last 5 minutes of yesterday"""
    ix = pd.date_range(end=pd.Timestamp.now(tz='UTC').floor('D') - pd.Timedelta(minutes=5), periods=days * 288, freq='5min')
    c = 30000. * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, .003, len(ix))))
    return pd.DataFrame(dict(open=c, high=c * 1.002, low=c * .998, close=c, volume=1.), index=ix)


def cur(m, tag=''):
    """the engine's current inputs, as the bar sets them (CUR): the daily preparation, the light inputs and the forecast"""
    pr = E.prep(m, '2018-01-01'); I_ = E.light_I(m, pr); F_ = E.W4.forecast(I_['b5'], '1d'); E.HCACHE.clear()
    E.CUR.update(m=m, pr=pr, I=I_, F=F_, day=pr['day'] + tag); return pr


# ================================================================ FB-1: the history replay
HTML = open(os.path.join(APP, 'history.html'), encoding='utf-8').read()
DAYK = sorted(set(re.findall(r'\bD\.([a-z_0-9]+)\[', HTML)) | {'date'})
INIT = HTML[HTML.index('function init()'):HTML.index('function rng(')]
SUMK = sorted(set(re.findall(r'\bs\.([a-z_0-9]+)', INIT)))


def strip(b):
    d_ = json.loads(b); d_['summary'].pop('built_sec', None); return d_


def fb1():
    M = bars(500); cur(M)
    st, o = get('/api/history?start=2012-01-01')
    ok_ = st == 200 and isinstance(o, dict) and 'error' not in o and isinstance(o.get('days'), dict)
    check('FB-1a. the history page\'s route answers through the engine: GET /api/history gives the frozen V7 run with its days, decisions, actions, orders, positions, '
          'quarters, years, summary and notes (stage 0: {"error": "AttributeError"} on every open, replay had no build)',
          ok_ and all(k in o for k in ('summary', 'days', 'decisions', 'actions', 'orders', 'positions', 'quarters', 'years', 'notes')), str(o)[:300])
    if not ok_: return
    D = o['days']; n = len(D['date'])
    check('FB-1b. every field the page reads is there: each D.<name>[i] of history.html is a column of days, all of one length, and every s.<name> of its cards is in the summary',
          n > 300 and len(DAYK) >= 25 and all(k in D and len(D[k]) == n for k in DAYK) and len(SUMK) >= 15 and all(k in o['summary'] for k in SUMK),
          ([k for k in DAYK if k not in D or len(D[k]) != n], [k for k in SUMK if k not in o['summary']]))
    r7 = E.decide_v7(E.CUR['m'], E.CUR['pr'], '2012-01-01', E.CUR['I'], E.CUR['F'], hist=True)
    tg_ = [round(float(t * 100), 1) if t == t else None for t in r7['days'].target]; c_ = [round(float(x), 2) if x == x else None for x in E.CUR['pr']['d'].close.reindex(r7['days'].index)]
    check('FB-1c. it is the frozen run itself: one action per row of W7.simulate\'s ledger, one day per row of its days, its targets and last value, each day\'s own close, and the summary\'s final value',
          len(o['actions']) == len(r7['L']) and n == len(r7['days']) and D['target'] == tg_ and D['c'] == c_ and D['value'][-1] == round(float(r7['days'].value.iloc[-1]), 2) and o['summary']['final'] == D['value'][-1]
          and len(o['decisions']) > 10, (len(o['actions']), len(r7['L']), n, len(r7['days'])))
    b1 = E.hist_get('2012-01-01'); E.HCACHE.clear(); b2 = E.hist_get('2012-01-01')
    check('FB-1d. determinism: built twice from the same inputs, the same bytes (the build time aside)', json.dumps(strip(b1), sort_keys=True) == json.dumps(strip(b2), sort_keys=True))
    full = strip(b2); cur(M[M.index <= M.index[-1] - pd.Timedelta(days=40)], '-cut'); part = strip(E.hist_get('2012-01-01')); last = part['days']['date'][-1]
    same_days = all(dict(zip(full['days']['date'], full['days'][k])).get(d) == v for k in ('target', 'wanted', 'done', 'value', 'proposal', 'exposure', 'cash', 'btc')
                    for d, v in zip(part['days']['date'], part['days'][k]) if d < last)
    dec = lambda x: [r for r in x['decisions'] if r['date'] < last]; act = lambda x: [{k: v for k, v in r.items() if k not in ('r7', 'r30', 'usd30')} for r in x['actions'] if r['day'] < last]
    check('FB-1e. the same past decisions: run again on a history 40 days shorter, every day, decision and action before its last day is the same (nothing looks ahead)',
          same_days and dec(full) == dec(part) and act(full) == act(part) and len(dec(part)) > 10, (same_days, len(dec(full)), len(dec(part))))
    sw('hist_replay', False); E.HCACHE.clear(); st0, o0 = get('/api/history?start=2016-01-01'); sw('hist_replay', None)
    check('FB-1f. switch engine_safety.hist_replay off: stage 0 (the route answers {"error": "AttributeError"})', st0 == 200 and o0 == {'error': 'AttributeError'}, o0)
    cur(M); fb1_graded(full, part, r7)


def seg(src, start, end):
    i = src.index(start); return src[i:src.index(end, i + len(start))]


def maker(src, tid):
    """the fields x.<name> the row maker of table `tid` reads (R('gt',...,(t,x)=>{...}) / T('ext',...))"""
    i = src.index(f"('{tid}',"); return sorted(set(re.findall(r'\bx\.([a-z_0-9]+)', src[i:src.index('})', i)])))


def fb1_graded(full, part, r7):
    """fix round: the page's four graded sections (grade() and expect() of history.html, and the range chart of draw()) read H.grade and
    H.expect, which the first build did not return: the sections were empty and the expectation tables said 'not enough history'"""
    GR = seg(HTML, 'function grade()', "$('cm1').onclick"); EXP = seg(HTML, 'function expect()', 'function grade()'); DRW = seg(HTML, 'function draw()', 'window.onresize')
    gk = sorted(set(re.findall(r'\bG\.([a-z_0-9]+)', GR)) | set(re.findall(r'H\.grade\.([a-z_0-9]+)', DRW))); sk = sorted(set(re.findall(r'\bs\.([a-z_0-9]+)', seg(GR, 'const s=G.selfcorr_summary', "R('sct'"))))
    serk = sorted(set(re.findall(r'\bS\.([a-z_0-9]+)', DRW))); ck = sorted(set(re.findall(r'\bc\.([a-z_0-9]+)', seg(EXP, "$('exs')", "T('ext'")))); c30k = sorted(set(re.findall(r'calibration30\.([a-z_0-9]+)', EXP)))
    G = full.get('grade') or {}; X = full.get('expect') or {}; n = len(full['days']['date'])
    rows_ok = lambda L, ks: bool(L) and all(all(k in r for k in ks) for r in L)
    bad = [k for k in gk if k not in G] + [k for k in sk if k not in (G.get('selfcorr_summary') or {})] + [k for k in serk if len((G.get('series') or {}).get(k) or []) != n]
    bad += [t for t, L, ks in (('gt', G.get('tracks'), maker(GR, 'gt')), ('gy', G.get('years'), maker(GR, 'gy')), ('sct', G.get('selfcorr'), maker(GR, 'sct'))) if not rows_ok(L, ks)]
    mc_, cal_, c30_ = X.get('mc') or {}, X.get('calibration') or {}, X.get('calibration30') or {}
    bad += [t for t, L, ks in (('ext', mc_.get('rows'), maker(EXP, 'ext')), ('exc', cal_.get('rows'), maker(EXP, 'exc'))) if not rows_ok(L, ks)]
    bad += [k for k in ck if k not in cal_] + [k for k in c30k if k not in c30_] + [k for k in ('note', 'note2') if not mc_.get(k)]
    check('FB-1g. the four graded sections are there (stage 0 and the first build: no grade, no expect, four empty sections and "not enough history"): every G.<name>, '
          's.<name> and row field x.<name> that grade() reads, the range chart\'s three series (one value per day), and every field of expect() (the 30/90/365-day spread, '
          'the 90-day and 30-day calibration with their rows)', len(gk) >= 6 and len(serk) == 3 and len(ck) >= 6 and not bad and len(mc_.get('rows') or []) == 3, (gk, bad[:12]))
    if bad: return
    A = pd.DataFrame(full['actions']); fl = lambda s_: pd.to_numeric(s_, errors='coerce').dropna().values; pct = lambda m: round(100. * float(np.mean(m)), 1) if len(m) else None
    trk = [dict(track=t_, side=s_, n=int(len(g)), right7=pct(fl(g.r7) > 0), right30=pct(fl(g.r30) > 0)) for (t_, s_), g in A.groupby(['track', 'side'], sort=False)]
    got_t = {(r['track'], r['side']): (r['n'], r['right7'], r['right30']) for r in G['tracks']}
    ok_t = sorted(got_t) == sorted((r['track'], r['side']) for r in trk) and all(got_t[(r['track'], r['side'])] == (r['n'], r['right7'], r['right30']) for r in trk) and sum(r['n'] for r in G['tracks']) == len(A)
    # the forecasts against reality, recomputed independently: the frozen range forecast's own day, the brain's proposal of the day, a band from the past only
    cl = E.CUR['pr']['d'].close.astype(float); lc = np.log(cl.values); e0 = E.CUR['I']['E0'].astype(float).reindex(cl.index).values; ix = pd.DatetimeIndex(full['days']['date'], tz='UTC')
    Fd = r7['F'].copy(); Fd.index = (Fd.index - pd.Timedelta(seconds=1)).floor('D'); Fd = Fd[~Fd.index.duplicated(keep='first')]
    ok_y = []; pos = {str(d.date()): k for k, d in enumerate(cl.index)}
    for y_ in G['years']:
        y = y_['year']; days_y = [d for d in ix if d.year == y]; a_ = A[A.day.str[:4] == str(y)]
        f_ = Fd[(Fd.index.year == y) & Fd.R.notna() & Fd.Rhat.notna() & Fd.kd_30.notna()]
        hit = {7: [], 30: []}; upn = {7: [], 30: []}; inb = []
        for d in days_y:
            k = pos[str(d.date())]
            for h in (7, 30):
                if k + h < len(lc):
                    upn[h].append(lc[k + h] > lc[k])
                    if e0[k] == e0[k] and e0[k] != .5: hit[h].append(bool(lc[k + h] > lc[k]) if e0[k] > .5 else bool(lc[k + h] < lc[k]))
            past = [lc[j] - lc[j - 30] for j in range(max(30, k - 1094), k + 1)]
            if len(past) >= 365 and k + 30 < len(lc): q1, q9 = np.quantile(past, [.1, .9]); inb.append(q1 <= lc[k + 30] - lc[k] <= q9)
        want = dict(core_n=int((a_.track == 'ליבה').sum()), touch_low30=pct((f_.dn >= f_.kd_30 * f_.Rhat).values), dir7_hit=pct(hit[7]), dir7_up=pct(upn[7]), dir30_hit=pct(hit[30]), dir30_up=pct(upn[30]), band30=pct(inb))
        ok_y.append((y, {k: (y_[k], v) for k, v in want.items() if y_[k] != v}))
    vD = r7['days'].value.astype(float); c_ = cl.reindex(vD.index); hold_ = 1000. * c_ / float(c_.dropna().iloc[0]) * (1 - .0025)
    cal_ = E.EX.calibration(vD, hold_, r7['days'].exposure.astype(float)); c30 = E.EX.calibration(vD, hold_, r7['days'].exposure.astype(float), H=30, step=31)
    mc_ = E.EX.montecarlo(vD, hold_, r7['days'].exposure.astype(float), alpha={h: c['alpha_now'] for h, c in ((90, cal_), (30, c30)) if c} or None)
    same_x = json.loads(json.dumps(E.jclean(dict(mc=mc_, calibration=cal_, calibration30=c30)))) == full['expect']
    check('FB-1h. the graded sections are what they say: each track and side graded from its own actions (n, right after 7 and 30 days); per year the core actions, the frozen '
          'range forecast\'s 30% low level touched, the brain\'s proposal of the day against the close 7 and 30 days later (and how often the price rose), the 30-day 80% band '
          'from the past moves only; and the expectations are expect.py\'s on this run (the same computation as the engine\'s daily_expect)',
          ok_t and all(not d_ for _, d_ in ok_y) and same_x and any(y_['dir30_hit'] is not None and y_['band30'] is not None for y_ in G['years']), (ok_t, ok_y, same_x))
    yp = {y_['year']: y_ for y_ in part['grade']['years']}; y0 = full['grade']['years'][0]
    rp = part['expect']['calibration30']['rows']; rf = full['expect']['calibration30']['rows']
    check('FB-1i. causal: run on the history 40 days shorter, the first year\'s graded row and every 30-day calibration checkpoint already known are the same (nothing looks ahead)',
          yp.get(y0['year']) == y0 and len(rp) >= 1 and rf[:len(rp)] == rp, (yp.get(y0['year']), y0, len(rp), len(rf)))
    # the plan row of a day is one whole row (the first of the frozen code's day), never one mixed from several rows of that day
    P_ = r7['plan']; k_ = int(np.flatnonzero(P_.vol_ratio.notna().values & P_.range.notna().values)[-1]); r0 = P_.iloc[k_]
    extra = P_.iloc[[k_]].copy(); extra.index = extra.index + pd.Timedelta(hours=12); extra['range'] = np.nan; extra['vol_ratio'] = 999.
    r7m = dict(r7, plan=pd.concat([P_, extra]).sort_index()); o_ = E.RP.build(E.W7, r7m, None, E.CUR['pr'], E.CUR['I'], '2012-01-01', 1000., 'x', home)
    i_ = o_['days']['date'].index(str((P_.index[k_] - pd.Timedelta(seconds=1)).floor('D').date()))
    check('FB-1j. a day with two plan rows shows its first row whole (the first build took each column\'s last value: the range of one row beside the volatility of another)',
          o_['days']['vol'][i_] == round(float(r0.vol_ratio), 3) and o_['days']['range'][i_] == round(float(r0.range) * 100, 3), (o_['days']['vol'][i_], o_['days']['range'][i_], float(r0.vol_ratio)))


sect('FB-1', fb1)


# ================================================================ FB-2: "previous decisions changed"
COLS = ['time', 'track', 'side', 'price', 'btc', 'usd']


def ldf(rows): return pd.DataFrame(rows, columns=COLS)


def rows_of(track, start, n, cap, step_days=3, seed=0):
    """a mock paper ledger: n decisions from `start`, every step_days days at 00:05, amounts from the capital"""
    g = np.random.default_rng(seed); t0 = pd.Timestamp(start, tz='UTC') + pd.Timedelta(minutes=5); out = []
    for i in range(n):
        px = round(float(30000 + 500 * g.normal()), 2); usd = round(float(cap * (.1 + .05 * (i % 3))), 6); side = 'BUY' if i % 2 == 0 else 'SELL'
        out.append((t0 + pd.Timedelta(days=step_days * i), track, side, px, round(usd / px, 8), usd))
    return out


src_ml = inspect.getsource(E.mainloop)


def fb2_harness():
    i_pn = src_ml.index("paper_now=pace_due('paper'"); i0 = src_ml.index('            try:     # 9.9.2: each paper account in its own block', i_pn)
    i1 = src_ml.find('\n', src_ml.index("tk('V3')", i0)) + 1
    pro = "c=core=lots=0.; Vd_=None; ch=None; tv=None; act=[]; closed=openl=None; led=pd.DataFrame(); t3=None; V3=None; car=None; ch3=None\n"
    body = pro + textwrap.dedent(src_ml[i0:i1]) + "return dict(ch=ch,ch3=ch3,prevl=prevl,prevN=prevN,prev3=prev3,N3=N3,baseline=baseline,base3=base3)\n"
    exec(compile('def bar_dv3(m,pr,run,I_,px,bar,paper_now,prevl,prevN,dcut_,baseline,bf,ledp_,prev3,N3,base3):\n' + textwrap.indent(body, '    '), 'mainloop-d-v3', 'exec'), E.__dict__)
    alarm = next(l.strip() for l in src_ml.splitlines() if l.strip().startswith('integrity_alarms(('))
    reset = next(l.strip() for l in src_ml.splitlines() if 'ch3=ch4=ch5=ch6=None' in l)
    return alarm, reset


def fb2():
    ALARM, RESET = fb2_harness()
    own3 = ldf(rows_of('CORE', '2026-10-25', 12, 1000., seed=1)); ownD = ldf(rows_of('GAL', '2026-10-25', 10, 1000., step_days=4, seed=2))
    own7n = ldf(rows_of('CORE', '2026-10-25', 8, 1000., seed=5))
    own3.to_csv(E.LED3, index=False); ownD.to_csv(E.LED, index=False); own7n.to_csv(f'{home}/state/ledger_v7n.csv', index=False)
    olds = []
    for name, ver, st, cap, sd in (('BTC_Bot_Live_9.9.22', '9.9.22', '2026-09-20', 1000., 11), ('BTC_Bot_Live_v0.06', 'V0.06', '2026-10-05', 850., 12)):
        t_ = tempfile.mkdtemp(prefix='f1old_'); HOMES.append(t_); d_ = os.path.join(t_, name); os.makedirs(d_ + '/state')        # removed by done()
        json.dump(dict(start=st, v3_start=st, v7_start=st), open(d_ + '/state/run.json', 'w')); json.dump(dict(history=[dict(version=ver)]), open(d_ + '/state/install.json', 'w'))
        ldf(rows_of('CORE', st, 14, cap, seed=sd)).to_csv(d_ + '/state/ledger_v3.csv', index=False); ldf(rows_of('GAL', st, 12, cap, step_days=4, seed=sd + 10)).to_csv(d_ + '/state/ledger.csv', index=False)
        ldf(rows_of('CORE', st, 9, cap, seed=sd + 20)).to_csv(d_ + '/state/ledger_v7n.csv', index=False); olds.append(d_)
    cp_ = f'{home}/config.json'; c_ = json.load(open(cp_, encoding='utf-8')); keep_ = dict(c_.get('continuity') or {})
    c_.setdefault('continuity', {})['safe_chains'] = False; json.dump(c_, open(cp_, 'w', encoding='utf-8'))          # V0.10: continuity.safe_chains did not exist
    try: E.LIN.merge_all(home, log=lambda *a: None, srcs=[('folder', d_) for d_ in olds])
    finally: c_['continuity'] = keep_; json.dump(c_, open(cp_, 'w', encoding='utf-8'))
    m3 = pd.read_csv(E.LED3, parse_dates=['time']); mD = pd.read_csv(E.LED, parse_dates=['time']); lin_ = json.load(open(f'{home}/state/lineage.json', encoding='utf-8'))
    added_ = {k: sum(int((x.get('added') or {}).get(k) or 0) for x in lin_['merged'].values()) for k in ('state/ledger_v3.csv', 'state/ledger.csv', 'state/ledger_v7n.csv')}
    check('FB-2a. the fixture: V0.10\'s lineage merge put the two older installs\' rows into this folder\'s paper ledgers (D, V3, a control), and state/lineage.json says so',
          len(m3) == len(own3) + 28 and len(mD) == len(ownD) + 24 and all(v > 0 for v in added_.values()), (len(m3), len(mD), added_))
    MERGED = {E.LED3: open(E.LED3, 'rb').read(), E.LED: open(E.LED, 'rb').read(), f'{home}/state/ledger_v7n.csv': open(f'{home}/state/ledger_v7n.csv', 'rb').read()}
    M5 = bars(3, seed=9); run = dict(start='2026-10-25', v3_start='2026-10-25', v7_start='2026-10-25'); NOW = {'D': ownD.copy(), 'V3': own3.copy()}
    st_ = dict(prevl=None, prevN=0, prev3=None, N3=0, baseline=None, base3=None)
    sv_ = dict(decide=E.decide, decide_v3=E.decide_v3)
    E.decide = lambda m, pr: (NOW['D'].copy(), [], [])
    E.decide_v3 = lambda m, pr, start, I_=None: dict(L=NOW['V3'].copy(), cash=np.array([50.]), btc=np.array([.001]), E=pd.Series([.5]))
    def restore_merged():
        for p_, b_ in MERGED.items(): open(p_, 'wb').write(b_)
        for f_ in ('ledger_stamps.json', 'baseline.json', 'baseline_v3.json'):
            if os.path.exists(f'{home}/state/{f_}'): os.remove(f'{home}/state/{f_}')
        E.PXD.clear(); SENT.clear(); getattr(E, 'IINFO', {}).clear(); NOW.update(D=ownD.copy(), V3=own3.copy())
    def start_engine():                        # what mainloop does when it starts: read the ledgers (and, in V0.11 stage 1, ask where they came from)
        st_.update(prevl=pd.read_csv(E.LED, parse_dates=['time']), prev3=pd.read_csv(E.LED3, parse_dates=['time']), baseline=None, base3=None)
        st_.update(prevN=len(st_['prevl']), N3=len(st_['prev3']))
        if E.ES('integrity_truthful') and hasattr(E, 'ledger_prev'):
            st_['prevl'] = E.ledger_prev('D', E.LED, st_['prevl'], run['start']); st_['prev3'] = E.ledger_prev('V3', E.LED3, st_['prev3'], run['v3_start'])
    def bar(i, paper_now, alarm=True):
        loc = {}; exec(RESET, E.__dict__, loc); E.SF.clear()
        r = E.bar_dv3(m=M5, pr=dict(day='2026-12-15', E=pd.Series([.5])), run=run, I_=None, px=48500., bar=int(M5.index[-1].timestamp()) + 300 * i, paper_now=paper_now,
                      prevl=st_['prevl'], prevN=st_['prevN'], dcut_=None, baseline=st_['baseline'], bf=f'{home}/state/baseline.json', ledp_=[None], prev3=st_['prev3'], N3=st_['N3'], base3=st_['base3'])
        st_.update({k: r[k] for k in st_}); loc.update(ch7=None, ch6=None, ch5=None, ch4=None, ch3=r['ch3'], ch=r['ch']); n0 = len(SENT)
        if alarm: exec(ALARM, E.__dict__, loc)          # alarm=False: the bar stopped after the paper blocks (V7 failed, 'raise RuntimeError')
        return r['ch'], r['ch3'], [x for x in SENT[n0:] if 'החלטות קודמות' in x], sorted(E.SF)
    def later(df, days, track):                # the next preparation: one more decision after the last one
        t_ = pd.to_datetime(df.time, utc=True).max() + pd.Timedelta(days=days); px_ = 30111.11
        return pd.concat([df, ldf([(t_, track, 'BUY', px_, round(77.7 / px_, 8), 77.7)])], ignore_index=True)
    try:
        # ---- switch off: stage 0, which is what the owner's V0.10 PC showed
        sw('integrity_truthful', False); restore_merged(); start_engine()
        a0 = bar(0, True); a1 = bar(1, False)
        check('FB-2b. switch engine_safety.integrity_truthful off (stage 0) reproduces the field log: the first daily run after the merge says -1 for D and V3 (the merged file is '
              'longer than this folder\'s recomputed ledger), and the next bar, which runs nothing, raises the same two alarms again from the cached result',
              a0[0] == -1 and a0[1] == -1 and len(a0[2]) == 2 and all('-1' in x for x in a0[2]) and a1[0] == -1 and a1[1] == -1 and len(a1[2]) == 2 and not a0[3] and not a1[3], (a0, a1))
        sw('integrity_truthful', None)
        # ---- on: the merged ledger is not this account's record; nothing is compared against it and nothing is alarmed
        restore_merged(); start_engine()
        why3 = (getattr(E, 'IINFO', {}).get('V3') or {}).get('reset') or ''; whyD = (getattr(E, 'IINFO', {}).get('D') or {}).get('reset') or ''
        check('FB-2c. at start the merged ledgers are known as not this account\'s record (state/lineage.json: rows added by the merge of BTC_Bot_Live_9.9.22 and BTC_Bot_Live_v0.06), '
              'with that reason in state integrity_info; the comparison starts again (stage 0 compared against them)',
              st_['prev3'] is None and st_['prevl'] is None and '9.9.22' in why3 and 'v0.06' in why3 and 'איחוד' in whyD and (E.S.get('integrity_info') or {}).get('V3', {}).get('reset') == why3
              and not re.search(r'S0-\d', why3 + whyD), (why3, whyD))
        b0 = bar(0, True); b1 = bar(1, False)
        stp_ = json.load(open(f'{home}/state/ledger_stamps.json', encoding='utf-8')) if os.path.exists(f'{home}/state/ledger_stamps.json') else {}
        check('FB-2d. the first run after the merge raises no alarm (nothing to compare: None, not -1), the bar after it neither, and the engine stamps the ledgers it wrote',
              b0[:3] == (None, None, []) and b1[:3] == (None, None, []) and not b0[3] and stp_.get('state/ledger_v3.csv', {}).get('sha') == E.LCK.sha(E.LED3) and stp_.get('state/ledger.csv', {}).get('start') == run['start'], (b0, b1, stp_))
        NOW.update(D=later(NOW['D'], 4, 'GAL'), V3=later(NOW['V3'], 3, 'CORE')); c2 = bar(2, True)
        check('FB-2e. the next daily run (one more decision each) compares against this account\'s own last run: 0 changed for D and V3, no alarm', c2[:3] == (0, 0, []), c2)
        v_ = NOW['V3'].copy(); v_.loc[5, 'usd'] = float(v_.loc[5, 'usd']) + 5.; NOW['V3'] = v_; c3 = bar(3, True); c4 = bar(4, False)
        check('FB-2f. a real change (one past amount of V3 moved by 5$) is one changed decision, alarmed once ("1 ... של V3"); the next bar does not alarm it again '
              '(stage 0: the same alarm on every bar until the next daily run)', c3[1] == 1 and len(c3[2]) == 1 and '1 החלטות קודמות של V3' in c3[2][0] and c4[1] == 1 and c4[2] == [], (c3, c4))
        NOW['V3'] = NOW['V3'].drop(index=7).reset_index(drop=True); c5 = bar(5, True)
        NOW['D'] = pd.concat([NOW['D'].iloc[:2], ldf([(pd.to_datetime(NOW['D'].time.iloc[2], utc=True) - pd.Timedelta(hours=12), 'HARVEST', 'BUY', 29999., .001, 29.999)]), NOW['D'].iloc[2:]], ignore_index=True); c6 = bar(6, True)
        check('FB-2g. a past decision removed is 1 changed (stage 0: -1), and one decision inserted early in D is 1 changed (stage 0 counted every row after it)',
              c5[1] == 1 and len(c5[2]) == 1 and c6[0] == 1 and len(c6[2]) == 1, (c5, c6))
        p0_ = ldf(rows_of('CORE', '2026-10-25', 12, 1000., seed=1)); q_ = p0_.drop(index=3).reset_index(drop=True); i_ = pd.concat([p0_.iloc[:1], ldf([(p0_.time[0] + pd.Timedelta(hours=1), 'CORE', 'SELL', 1., 1., 9.)]), p0_.iloc[1:]], ignore_index=True)
        tol_ = p0_.copy(); tol_.loc[2, 'usd'] += .04; ns_ = p0_.copy(); ns_['time'] = pd.DatetimeIndex(ns_.time).as_unit('ns'); us_ = p0_.copy(); us_['time'] = pd.DatetimeIndex(us_.time).as_unit('s')
        mv_ = p0_.copy(); mv_.loc[4, 'usd'] += 9.; cm_ = E.LCK.compare(ns_, mv_)
        check('FB-2h. the count itself (ledgercheck.compare): nothing moved = 0, a removed decision = 1 (stage 0 legacy: -1), an inserted one = 1 (legacy: every row after it), '
              'cents of interest under the V6/V7 tolerance = 0, the same under the 1e-6 tolerance of D..V5 = 1; the same times in another unit (a CSV read back, a frozen run\'s index) match, '
              'and the first moved decision is named by its own time',
              E.LCK.compare(p0_, p0_)['changed'] == 0 and E.LCK.compare(p0_, q_)['changed'] == 1 and E.LCK.legacy(p0_, q_) == -1 and E.LCK.compare(p0_, i_)['changed'] == 1 and E.LCK.legacy(p0_, i_) > 5
              and E.LCK.compare(p0_, tol_, 'rel')['changed'] == 0 and E.LCK.compare(p0_, tol_, 'abs')['changed'] == 1 and E.LCK.compare(p0_, later(p0_, 2, 'CORE'))['changed'] == 0
              and E.LCK.compare(ns_, us_)['changed'] == 0 and cm_['changed'] == 1 and cm_['first'] == str(p0_.time[4])[:16], (E.LCK.compare(ns_, us_), cm_))
        # ---- a restart: the engine's own stamped file is compared; a file changed outside it after the stamp is not
        start_engine(); r7_ = bar(7, True)
        check('FB-2i. after a restart the ledger the engine wrote (its stamp matches) is this account\'s record: compared, 0 changed, no alarm', st_['prev3'] is not None and r7_[1] == 0 and r7_[2] == [], r7_)
        x_ = pd.read_csv(E.LED3); pd.concat([x_, x_.iloc[:1].assign(usd=123.456)], ignore_index=True).to_csv(E.LED3, index=False); start_engine()
        whyx = (getattr(E, 'IINFO', {}).get('V3') or {}).get('reset') or ''
        check('FB-2j. a ledger changed outside the engine after its stamp (another merge, a restore, an edit) starts a new comparison with that reason, and no alarm',
              st_['prev3'] is None and 'מחוץ למנוע' in whyx and bar(8, True)[1:3] == (None, []), whyx)
        # ---- a control account (read from disk at every run): the merged file is not compared, the next run is
        open(f'{home}/state/ledger_v7n.csv', 'wb').write(MERGED[f'{home}/state/ledger_v7n.csv']); r_ = dict(L=own7n.copy(), cash=100., btc=.001, bid_btc=0., short_btc=0., short_entry=None, interest=0., funding_total=0.)
        k1 = E.ctrl_step('v7n', r_, 48500., '2026-12-15 00:05', run)['integrity']; k2 = E.ctrl_step('v7n', r_, 48500., '2026-12-15 00:10', run)['integrity']
        check('FB-2k. a control account (ctrl_step reads its ledger from disk every run): the merged file is not compared (None; stage 0: -1), its next run is (0)', k1 is None and k2 == 0, (k1, k2))
        # ---- a bar that stops after the paper blocks: its comparisons are alarmed at the next bar's alarm line, once
        v_ = NOW['V3'].copy(); v_.loc[4, 'usd'] = float(v_.loc[4, 'usd']) + 7.; NOW['V3'] = v_; m0 = bar(9, True, alarm=False); m1 = bar(10, True); m2 = bar(11, False)
        p4 = ldf(rows_of('CORE', '2026-10-25', 6, 1000., seed=4)); q4 = p4.copy(); q4.loc[2, 'usd'] += 3.; E.ledger_changed('V4', p4, q4); m3 = bar(12, False); m4 = bar(13, False)
        check('FB-2m. a bar that stops between the paper blocks and the alarm line (V7 failed: raise RuntimeError): V3\'s change counted in it is alarmed at the next bar, once, '
              'even though V3\'s run in that bar compares against the changed run and counts 0; V4\'s (which reports no cached count on later bars) too '
              '(the first fix: lost, the next bar emptied the compared set)',
              m0[1] == 1 and m0[2] == [] and m1[1] == 0 and len(m1[2]) == 1 and '1 החלטות קודמות של V3' in m1[2][0] and m2[2] == [] and len(m3[2]) == 1 and 'של V4' in m3[2][0] and m4[2] == [], (m0, m1, m2, m3, m4))
        nn_ = p0_.copy(); nn_.loc[3, 'usd'] = np.nan; mm_ = nn_.copy(); mm_.loc[6, 'usd'] += 9.
        check('FB-2n. an amount that is not a number (NaN) is not a moved decision (stage 0 ignored it: NaN > tol is False; the first fix counted it on every run): 0 either way, '
              'a real move beside it still 1, a removed NaN row still 1', E.LCK.compare(p0_, nn_)['changed'] == 0 and E.LCK.compare(nn_, p0_, 'rel')['changed'] == 0 and E.LCK.compare(nn_, nn_)['changed'] == 0
              and E.LCK.legacy(p0_, nn_) == 0 and E.LCK.compare(p0_, mm_)['changed'] == 1 and E.LCK.compare(nn_, nn_.drop(index=3).reset_index(drop=True))['changed'] == 1, (E.LCK.compare(p0_, nn_), E.LCK.compare(p0_, mm_)))
    finally:
        sw('integrity_truthful', None); E.decide = sv_['decide']; E.decide_v3 = sv_['decide_v3']; E.PXD.clear(); E.__dict__.pop('bar_dv3', None)
    ok_src = all(f"ledger_prev('{n_}',{p_}," in src_ml for n_, p_ in (('D', 'LED'), ('V3', 'LED3'), ('V4', 'LED4'), ('V5', 'LED5'), ('V6', 'LED6'), ('V7', 'LED7')))
    ok_src = ok_src and all(f'ledger_stamp({p_},' in src_ml for p_ in ('LED', 'LED3', 'LED4', 'LED5', 'LED6', 'LED7')) and all(f"ledger_changed('{n_}'," in src_ml for n_ in ('D', 'V3', 'V4', 'V5', 'V6', 'V7'))
    cs_ = inspect.getsource(E.ctrl_step)
    check('FB-2l. mainloop wires every paper account: the ledgers read at start are checked (ledger_prev D, V3..V7), each comparison goes through ledger_changed, each written ledger is '
          'stamped, only the comparisons not yet alarmed are alarmed, each once (fresh=ICMP, emptied by the alarm line and not at the bar\'s start); ctrl_step the same',
          ok_src and 'ICMP.clear()' not in next(l for l in src_ml.splitlines() if 'ch3=ch4=ch5=ch6=None' in l) and 'fresh=ICMP if ES(' in next(l for l in src_ml.splitlines() if l.strip().startswith('integrity_alarms(('))
          and 'fresh.pop(k_)' in inspect.getsource(E.integrity_alarms)
          and 'ledger_prev(key,led,' in cs_ and 'ledger_changed(key,' in cs_ and 'ledger_stamp(led,' in cs_)


sect('FB-2', fb2)


# ================================================================ FB-3: /api/audit and /api/basepoint, and the unified snapshot
def fb3():
    calls = dict(audit=0, basepoint=0)
    def audit_slow(): time.sleep(3.); calls['audit'] += 1; return dict(rows=[dict(name='mock part', cat='c', grade='B', score=7)], made='mock', fee_pct=.25)
    def bp_slow(): time.sleep(3.); calls['basepoint'] += 1; return dict(ok=True, points=[], since=dict(ok=False, note='mock'), now={})
    an_ = 'audit_now' if hasattr(E, 'audit_now') else 'audit_view'; bn_ = 'basepoint_now' if hasattr(E, 'basepoint_now') else 'basepoint_view'
    sv_ = {an_: getattr(E, an_), bn_: getattr(E, bn_)}; setattr(E, an_, audit_slow); setattr(E, bn_, bp_slow)      # the computation is slow, as on the owner's 4 GB PC
    shutil.rmtree(f'{home}/state/views', ignore_errors=True)
    def timed(path, timeout):
        t0 = time.time()
        try: st, o = get(path, timeout=timeout); return round(time.time() - t0, 2), st, o
        except (socket.timeout, TimeoutError, OSError) as e: return round(time.time() - t0, 2), None, f'{type(e).__name__}: {e}'
    def wait_file(name, s=20.):
        t0 = time.time()
        while time.time() - t0 < s and not os.path.exists(f'{home}/state/views/{name}.json'): time.sleep(.1)
        return os.path.exists(f'{home}/state/views/{name}.json')
    try:
        for nm, url, key in (('audit', '/api/audit', 'rows'), ('basepoint', '/api/basepoint', 'since')):
            t1, s1, o1 = timed(url, 2.)
            check(f'FB-3a. {url}: answered within 2 s while its computation takes 3 s, saying it is being built and why (stage 0: the request waited for the whole computation; '
                  'on the owner\'s PC more than 45 s, while the snapshot\'s collector gives a view 30 s)', s1 == 200 and isinstance(o1, dict) and o1.get('building') is True and 'נבנית ברקע' in str(o1.get('why')), (t1, s1, str(o1)[:200]))
            okf = wait_file(nm); t2, s2, o2 = timed(url, 2.)
            check(f'FB-3b. {url}: a job computed it in the background (state/views/{nm}.json); the next answer is the saved result at once, with when it was made',
                  okf and s2 == 200 and isinstance(o2, dict) and o2.get(key) and isinstance(o2.get('cached'), dict) and o2['cached'].get('made') and t2 < 2., (okf, t2, str(o2)[:200]))
        n_ = dict(calls); t3, s3, o3 = timed('/api/audit', 2.); t3b, s3b, o3b = timed('/api/basepoint', 2.); time.sleep(3.6)
        check('FB-3c. a fresh saved result is not computed again on every request (the age limit: 15 minutes for the audit, an hour for the baseline point): no job started, none ran',
              s3 == 200 and s3b == 200 and o3.get('rows') and (o3.get('cached') or {}).get('refreshing') is False and (o3b.get('cached') or {}).get('refreshing') is False and calls == n_, (calls, n_, o3.get('cached')))
        v_ = {E.UNI.view_name(u_): timed(u_, 2.)[2] for u_ in ('/api/audit', '/api/basepoint')}
        snap = E.UNI.build(home, E.PKG, v_, ['audit', 'ready'], open(os.path.join(APP, 'engine.py'), encoding='utf-8').read(), save=False, reasons=True)
        rows_ = {r['url']: r for r in snap['completeness']['routes']}
        check('FB-3d. collected with the collector\'s timeout, both views are in the unified snapshot (stage 0: "failed when collected")',
              rows_['/api/audit']['state'] == 'ok' and rows_['/api/basepoint']['state'] == 'ok' and not any('/api/audit' in m or '/api/basepoint' in m for m in snap['completeness']['missing']), [rows_['/api/audit'], rows_['/api/basepoint']])
        src_ = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read(); V_ = {'audit': {'ok': False, 'building': True, 'why': 'נבנית ברקע: מוק'}, 'basepoint': {'error': 'TimeoutError: timed out'}}
        c1 = E.UNI.completeness(home, APP, V_, ['audit', 'ready'], src_, reasons=True); c0 = E.UNI.completeness(home, APP, V_, ['audit', 'ready'], src_, reasons=False)
        r1 = {r['url']: r for r in c1['routes']}; r0 = {r['url']: r for r in c0['routes']}
        check('FB-3e. the snapshot records a clear reason: a heavy view still building its first result is "building" with its reason and not missing; a view that failed carries the '
              'error\'s text in its row and in the missing line (unified.reasons off: stage 0, "failed when collected" with no reason, a building view counted as ok)',
              r1['/api/audit']['state'] == 'building' and r1['/api/audit']['why'] == 'נבנית ברקע: מוק' and '/api/audit' in c1.get('building', []) and not any('/api/audit' in m for m in c1['missing'])
              and r1['/api/basepoint']['state'] == 'error' and 'TimeoutError' in str(r1['/api/basepoint']['why']) and any('/api/basepoint' in m and 'TimeoutError' in m for m in c1['missing'])
              and r0['/api/audit']['state'] == 'ok' and r0['/api/basepoint']['why'] is None and not any('TimeoutError' in m for m in c0['missing']) and 'building' not in c0,
              (r1.get('/api/audit'), r1.get('/api/basepoint'), r0.get('/api/audit')))
        check('FB-3f. the engine\'s snapshot job passes unified.reasons (default on, config.example.json)', "reasons=bool(cfgv('unified','reasons',True))" in inspect.getsource(E.unified_job)
              and json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8'))['unified'].get('reasons') is True)
        sw('views_cached', False); t4, s4, o4 = timed('/api/audit', 10.); sw('views_cached', None)
        check('FB-3g. switch engine_safety.views_cached off: stage 0 (computed in the request: the answer waits for it and has no saved-result marker)', s4 == 200 and t4 >= 2.9 and 'cached' not in o4 and o4.get('rows'), (t4, s4))
    finally:
        for k_, f_ in sv_.items(): setattr(E, k_, f_)


sect('FB-3', fb3)


def fb3_edges():
    """fix round: a view that fails every time, a job the heavy-job manager postpones for memory, an unreadable or future saved file, many
    first requests at once, and the snapshot page's label for a view still building"""
    calls = dict(n=0); real = E.audit_now; vp = f'{home}/state/views/audit.json'
    def reset():
        if os.path.exists(vp): os.remove(vp)
        for k_ in ('busy', 'err', 'wait', 'done'): E.HVW.setdefault(k_, {}).clear()
    def idle(s_=20.):
        t0 = time.time()
        while time.time() - t0 < s_ and E.HVW['busy']: time.sleep(.05)
        return not E.HVW['busy']
    def ok_audit(): calls['n'] += 1; time.sleep(.3); return dict(rows=[dict(name='mock part', cat='c', grade='B', score=7)], made='mock', fee_pct=.25)
    gate = threading.Event()                       # holds the mock failure until the first answer is back (see FB-3h)
    def bad_audit(): calls['n'] += 1; gate.wait(20); raise ValueError('mock failure')
    src_ = open(os.path.join(APP, 'engine.py'), encoding='utf-8').read()
    try:
        # a computation that fails every time, with no saved result: an error with its text (counted missing), not "building" forever.
        # Two things made this check depend on the machine (a CI run of e44f90e failed on it while the same commit's other run passed):
        # a job that fails at once can record its error before the first request composes its answer (that answer is then already the
        # error: FB-3h2), and the job manager's memory verdict is the machine's. So the failure is held until the first answer is back
        # (the gate), and the scenario's job is always admitted (it is "a job that runs and fails", not "a job postponed for memory": FB-3i).
        sv_allow_h = E.JOBS.allow; E.JOBS.allow = lambda name, need, m=None: (True, '', 'ram')
        try:
            reset(); gate.clear(); E.audit_now = bad_audit; a1 = get('/api/audit')[1]; gate.set(); idle(); a2 = get('/api/audit')[1]; idle()
            class SlowErr(dict):                       # the other order: the request reads the error mark only after the (instant) failure landed
                def get(self, k, d=None): time.sleep(.5); return dict.get(self, k, d)
            reset(); E.HVW['err'] = SlowErr(); nh = calls['n']
            try: f1 = get('/api/audit')[1]; idle()
            finally: E.HVW['err'] = {}
            fc = E.UNI.completeness(home, APP, {'audit': f1}, ['audit', 'ready'], src_, reasons=True)
            check('FB-3h2. when the computation fails before the first request composes its answer, that first answer is already the error with its text (never '
                  '"building" for a job that has failed), one job ran, and the unified snapshot counts it missing', 'ValueError: mock failure' in str(f1.get('error'))
                  and not f1.get('building') and calls['n'] == nh + 1 and not fc['ok'] and any('/api/audit' in m and 'mock failure' in m for m in fc['missing']), (f1, calls['n'] - nh))
            reset()
        finally: E.JOBS.allow = sv_allow_h; gate.set()
        c1 = E.UNI.completeness(home, APP, {'audit': a2}, ['audit', 'ready'], src_, reasons=True); r1 = {r['url']: r for r in c1['routes']}
        check('FB-3h. /api/audit whose computation fails every time and has no saved result: the first answer says it is building, the next is an error with its text, and the '
              'unified snapshot counts it missing with that text (the first fix: building=True with "refresh in a minute" on every request, so the snapshot called itself complete)',
              a1.get('building') is True and 'ValueError: mock failure' in str(a2.get('error')) and not a2.get('building') and r1['/api/audit']['state'] == 'error'
              and any('/api/audit' in m and 'mock failure' in m for m in c1['missing']) and not c1['ok'], (a1, a2, r1.get('/api/audit')))
        # the heavy-job manager postpones the job for memory (jobs.full_size, the 4 GB PC): the view says it waits for memory
        reset(); E.audit_now = ok_audit; n0 = calls['n']; sv_allow = E.JOBS.allow; sv_fs = E.JOBS.full_size
        E.JOBS.allow = lambda name, need, m: (False, 'זיכרון פנוי 120MB, נדרשים 900MB (מוק)', 'ram'); E.JOBS.full_size = True
        try: b1 = get('/api/audit')[1]; idle(); b2 = get('/api/audit')[1]; b3 = get('/api/audit')[1]; time.sleep(.3)
        finally: E.JOBS.allow = sv_allow; E.JOBS.full_size = sv_fs
        check('FB-3i. when the heavy-job manager postpones the computation for memory, the view says it waits for free memory and why (the first fix: "refresh in a minute" while '
              'nothing ran), and it is not started again on every request (at most once a minute)', b2.get('building') is True and 'זיכרון' in str(b2.get('why')) and '120MB' in str(b2.get('why'))
              and 'רענן בעוד דקה' not in str(b2.get('why')) and calls['n'] == n0 and not E.HVW['busy'], (b1, b2, b3, calls['n'] - n0))
        # a saved file whose 'made' is not a number: built again (the first fix: ValueError on every request until the file was replaced)
        reset(); os.makedirs(os.path.dirname(vp), exist_ok=True); json.dump(dict(view=dict(rows=[dict(name='old')]), made='abc'), open(vp, 'w')); n0 = calls['n']
        s3, d3 = get('/api/audit'); idle(); d3b = get('/api/audit')[1]; m3 = json.load(open(vp)).get('made')
        check('FB-3j. a saved result whose time is not a number is built again: the route answers (building) and a job writes a new result (the first fix: {"error": "ValueError"} '
              'until the file was replaced, no job)', s3 == 200 and 'error' not in d3 and d3.get('building') is True and calls['n'] == n0 + 1 and isinstance(m3, float) and (d3b.get('cached') or {}).get('made'), (d3, m3))
        # a saved time in the future (the clock moved back): old, refreshed now
        reset(); json.dump(dict(view=dict(rows=[dict(name='future')]), made=time.time() + 86400.), open(vp, 'w')); n0 = calls['n']
        d4 = get('/api/audit')[1]; idle(); m4 = json.load(open(vp)).get('made')
        check('FB-3k. a saved time a day in the future counts as old: the saved result is served and a job refreshes it at once (the first fix: served with a negative age, '
              'not refreshed until the clock caught up)', (d4.get('rows') or [{}])[0].get('name') == 'future' and calls['n'] == n0 + 1 and m4 <= time.time() + 5, (d4.get('cached'), m4))
        # many first requests at once: one computation
        class SlowGet(dict):                         # widens the window between reading the busy mark and setting it (the pause comes after the read)
            def get(self, k, d=None): v = dict.get(self, k, d); time.sleep(.05); return v
        reset(); E.HVW['busy'] = SlowGet(); n0 = calls['n']; ths = [threading.Thread(target=E.heavy_view, args=('audit',)) for _ in range(8)]
        try:
            [t_.start() for t_ in ths]; [t_.join(20) for t_ in ths]; idle(); time.sleep(.2)
        finally: E.HVW['busy'] = {}
        check('FB-3l. eight first requests at the same moment start one computation (the busy check and mark are one step under a lock; the first fix started several)', calls['n'] == n0 + 1, calls['n'] - n0)
        uh = open(os.path.join(APP, 'unified.html'), encoding='utf-8').read(); cb = E.UNI.completeness(home, APP, {'audit': {'ok': False, 'building': True, 'why': 'נבנית ברקע: מוק'}}, ['audit', 'ready'], src_, reasons=True)
        check('FB-3m. the snapshot page labels a view still building ("נבנית ברקע", not "חסר" in red) in the routes table and keeps it in the pages table, with the routes count '
              '(counts.routes_building)', "x.state=='building'?'נבנית ברקע'" in uh and "a.state=='ok'||a.state=='building'" in uh and 'n.routes_building' in uh
              and cb['counts'].get('routes_building', 0) >= 1, cb['counts'])
    finally:
        E.audit_now = real; idle(); reset()


sect('FB-3 edges', fb3_edges)


# ================================================================ FB-4: temporary files of atomic writes, and files deleted while listed
def fb4():
    st_dir = f'{home}/state'; tgt = f'{st_dir}/aware.json'; tmp = tgt + '.tmp'; open(f'{st_dir}/zz_after.json', 'w').write('{}')
    real_isfile = os.path.isfile
    def isfile_race(p):                         # the writer's os.replace lands right after the listing saw the temporary file
        r_ = real_isfile(p)
        if r_ and str(p).endswith('aware.json.tmp'): os.replace(p, tgt)
        return r_
    def interleave(fn):
        open(tmp, 'w').write('{"x": 1}'); os.path.isfile = isfile_race
        try: return fn(), None
        except Exception as e: return None, e
        finally:
            os.path.isfile = real_isfile
            if os.path.exists(tmp): os.remove(tmp)
    r1, e1 = interleave(E.sysinfo)
    check('FB-4a. /api/system\'s listing (sysinfo) meets state/aware.json.tmp and the writer renames it before its size is read: the view answers, without the temporary file '
          '(stage 0: FileNotFoundError, the field report\'s error)', e1 is None and isinstance(r1, dict) and any(f_['path'] == 'state/zz_after.json' for f_ in r1['files']) and not any(f_['path'].endswith('.tmp') for f_ in r1['files']), repr(e1))
    r2, e2 = interleave(lambda: get('/api/system'))
    check('FB-4b. the same through the HTTP route: 200 with the files listed (stage 0: {"error": "FileNotFoundError"})', e2 is None and r2[0] == 200 and isinstance(r2[1], dict) and 'files' in r2[1], str(r2)[:200])
    r3, e3 = interleave(lambda: E._files(st_dir))
    check('FB-4c. the data page\'s listing (_files): every file is listed, the ones after the vanished name too (stage 0: the list stopped at it, zz_after.json missing)', e3 is None and any(x['name'] == 'zz_after.json' for x in r3) and not any(x['name'].endswith('.tmp') for x in r3), r3 and [x['name'] for x in r3][-3:])
    # the time machine: prune() writes YYYY-MM-DD.jsonl.gz.tmp, renames it to .gz and deletes the .jsonl, while a page asks for info()
    sd_ = E.SNAP.dir; [open(os.path.join(sd_, f_), 'wb').write(b'x' * 100) for f_ in ('2026-12-01.jsonl.gz', '2026-12-02.jsonl', '2026-12-02.jsonl.gz.tmp')]
    import glob as G_
    real_glob = G_.glob
    def glob_race(pat, *a, **k):
        out_ = real_glob(pat, *a, **k)
        if pat.endswith('*.jsonl*') and os.path.exists(os.path.join(sd_, '2026-12-02.jsonl.gz.tmp')):
            os.replace(os.path.join(sd_, '2026-12-02.jsonl.gz.tmp'), os.path.join(sd_, '2026-12-02.jsonl.gz')); os.remove(os.path.join(sd_, '2026-12-02.jsonl'))
        return out_
    G_.glob = glob_race
    try: r4, e4 = E.SNAP.info(), None
    except Exception as e: r4, e4 = None, e
    finally: G_.glob = real_glob
    check('FB-4d. the time machine\'s info() while prune() compresses a day (the .gz.tmp renamed and the .jsonl deleted after the listing): it answers (stage 0: FileNotFoundError; '
          'export, the time-machine page and the snapshot read it)', e4 is None and isinstance(r4, dict) and r4.get('days') == 2, repr(e4))
    # the recordings: the retention deletes an old day while the data page lists the days; the backups: the rotation deletes an old zip
    import recorder as RC_, tools as TL_
    rd_ = f'{home}/data/record_f1'; [os.makedirs(f'{rd_}/{s_}', exist_ok=True) for s_ in RC_.STREAMS]
    for f_ in ('2026-11-01_book.csv.gz', '2026-11-02_book.csv.gz'): open(f'{rd_}/bitstamp/{f_}', 'wb').write(b'y' * 50)
    real_listdir = os.listdir
    def listdir_race(victim):
        def f_(p):
            out_ = real_listdir(p)
            if os.path.exists(victim) and os.path.normpath(os.path.dirname(victim)) == os.path.normpath(p): os.remove(victim)
            return out_
        return f_
    os.listdir = listdir_race(f'{rd_}/bitstamp/2026-11-01_book.csv.gz')
    try: r5, e5 = RC_.Recorder.days(types.SimpleNamespace(dir=rd_)), None
    except Exception as e: r5, e5 = None, e
    finally: os.listdir = real_listdir
    check('FB-4e. the recordings\' day list while the retention deletes an old day: it answers with the days left (stage 0: FileNotFoundError, the data page\'s record part failed)',
          e5 is None and [x['day'] for x in r5] == ['2026-11-02'], repr(e5))
    bd_ = f'{home}/backups'; os.makedirs(bd_, exist_ok=True)
    for f_ in ('auto_2026-11-01.zip', 'auto_2026-11-02.zip'): open(f'{bd_}/{f_}', 'wb').write(b'z' * 50)
    os.listdir = listdir_race(f'{bd_}/auto_2026-11-01.zip')
    try: r6, e6 = TL_.list_backups(home), None
    except Exception as e: r6, e6 = None, e
    finally: os.listdir = real_listdir
    check('FB-4f. the backup list while the rotation deletes an old backup: it answers with the backups left (stage 0: FileNotFoundError)',
          e6 is None and isinstance(r6, dict) and [x['name'] for x in r6['backups']] == ['auto_2026-11-02.zip'], repr(e6))
    # the export for Claude walks state/: the temporary file of an atomic write is in the walk's list and gone before its size is read
    real_walk = os.walk; xt_ = f'{st_dir}/x_f1.json.tmp4242'
    def walk_race(top, *a, **k):
        for root, dirs, files in real_walk(top, *a, **k):
            if os.path.normpath(root) == os.path.normpath(st_dir) and os.path.exists(xt_): os.replace(xt_, f'{st_dir}/x_f1.json')
            yield root, dirs, files
    open(xt_, 'w').write('{}'); os.walk = walk_race
    try: r7, e7 = TL_.export_for_claude(home, 'V0.11', lambda s: s, {}, limit_mb=5, rec_mb=1), None
    except Exception as e: r7, e7 = None, e
    finally: os.walk = real_walk
    check('FB-4g. the export for Claude while an atomic write renames its temporary file during the walk: the export is made (stage 0: FileNotFoundError, no export)', e7 is None and r7 is not None, repr(e7))
    # a writer thread against the views (no hook): atomic writes into state/ as fast as it can, the views asked meanwhile
    stop_ = threading.Event(); errs = []; nview = [0]
    def writer():
        i = 0
        while not stop_.is_set():
            i += 1; p_ = f'{st_dir}/aware.json'
            with open(p_ + '.tmp', 'w') as f_: f_.write(json.dumps(dict(i=i)))
            os.replace(p_ + '.tmp', p_); E.AIO.write_json(f'{st_dir}/w_f1.json', dict(i=i), fsync=False)
    th = threading.Thread(target=writer, daemon=True); th.start(); t0 = time.time()
    try:
        while time.time() - t0 < 4.:
            for fn_ in (E.sysinfo, lambda: E._files(st_dir), E.SNAP.info):
                try: fn_(); nview[0] += 1
                except Exception as e: errs.append(f'{type(e).__name__}: {e}')
    finally: stop_.set(); th.join(5)
    check('FB-4h. concurrency: a writer thread doing atomic writes into state/ without a pause for 4 s, the views asked meanwhile: no error', not errs and nview[0] > 30, (nview[0], errs[:3]))
    sw('view_tmp_safe', False); r9, e9 = interleave(E.sysinfo); sw('view_tmp_safe', None)
    check('FB-4i. switch engine_safety.view_tmp_safe off: stage 0 (FileNotFoundError on the renamed temporary file)', isinstance(e9, FileNotFoundError), repr(e9))


sect('FB-4', fb4)


# ================================================================ the switches: declared, on, explained
cx_ = json.load(open(os.path.join(APP, '..', 'config.example.json'), encoding='utf-8')); dv_ = cx_.get('_doc_V0.11') or {}
SW_ = ('hist_replay', 'integrity_truthful', 'views_cached', 'view_tmp_safe')
check('F1. the new switches: engine_safety hist_replay, integrity_truthful, views_cached, view_tmp_safe (on, on the safety page ENGINE_V006, explained in _doc_V0.11) and unified.reasons '
      '(on, explained in its section and in _doc_V0.11)', all(cx_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006 and ('engine_safety.' + k_) in dv_ for k_ in SW_)
      and cx_['unified'].get('reasons') is True and 'reasons' in cx_['unified'].get('_doc', '') and 'unified.reasons' in dv_, [k_ for k_ in SW_ if not (cx_['engine_safety'].get(k_) is True and k_ in E.ENGINE_V006)])
srv.shutdown(); srv.server_close()
done()
