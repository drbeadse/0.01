"""9.9.24: the learner over the whole history, in every one of the 28 time frames.

For each frame the state of a candle that has just CLOSED is four things that are known at its close:
  where it closed inside its own range (lower, middle, upper third), which extreme it made first (high, low, unknown - measured from
  its minutes by histstore, never assumed from its colour), its colour, and how wide it was against the 60 candles before it (the
  third of its range among them).  3 x 3 x 2 x 3 = 54 states.
For every state the table holds what the NEXT candle did: how often it closed above its open, how far it went up and down from its
open (the two extremes: this is the forecast of the high and the low), and which extreme it made first.
It is learned walking forward: the forecast written for candle i+1 uses only pairs whose outcome was known when candle i closed, so
every forecast in the record was made without its own future. The record is judged like every other part of the bot: against the
base rate, and by what acting on it would have earned NET of the measured cost (costs.py); each frame and each cell is held to the
bar for the number of things tried (measure.t_required). A frame with too few candles is described and marked "not decided".
The current forecast of each frame goes to the consensus board as a source tf28_<frame> (engine.consensus_sources): it is graded
there every day like every part, and it has no vote in the one decision until a lesson the user promoted gives it a weight.
Nothing here trades. numpy and numba only; no network."""
import os, json, time, math
import numpy as np
from numba import njit
import tf28 as TF, costs as CO, measure as ME

P0 = dict(k_vol=60, min_cell=30, prior=20., margin=.03, min_pred=200)
N_CELL = 54
POS_HE = ('סגר בשליש התחתון', 'סגר באמצע', 'סגר בשליש העליון'); FIRST_HE = ('השיא נקבע ראשון', 'השפל נקבע ראשון', 'הסדר לא ידוע'); COL_HE = ('נר יורד', 'נר עולה'); VOL_HE = ('טווח צר', 'טווח רגיל', 'טווח רחב')


def cell_he(s): return f"{POS_HE[s // 18]} · {FIRST_HE[(s // 6) % 3]} · {COL_HE[(s // 3) % 2]} · {VOL_HE[s % 3]}"


@njit(cache=True)
def _states(o, h, l, c, ih, il, tie, k_vol):
    """the state of every candle from its own numbers and the k_vol candles before it; -1 while there are fewer than 20 before it"""
    n = len(o); st = np.full(n, -1, np.int64); rng = np.empty(n)
    for i in range(n): rng[i] = h[i] / l[i] - 1. if l[i] > 0 else 0.
    for i in range(n):
        a = i - k_vol if i - k_vol > 0 else 0
        if i - a < 20: continue
        below = 0
        for j in range(a, i):
            if rng[j] < rng[i]: below += 1
        f = below / (i - a); vol = 0 if f < 1. / 3 else (1 if f < 2. / 3 else 2)
        w = h[i] - l[i]; x = (c[i] - l[i]) / w if w > 0 else .5; pos = 0 if x < 1. / 3 else (1 if x < 2. / 3 else 2)
        first = 2 if tie[i] != 0 else (0 if ih[i] < il[i] else 1)
        col = 1 if c[i] > o[i] else 0
        st[i] = pos * 18 + first * 6 + col * 3 + vol
    return st


@njit(cache=True)
def _walk(st, up, prior):
    """walk forward: p[i] = the chance that candle i+1 rises, from the pairs (state of j, outcome of j+1) with j+1 <= i only.
    Returns p, the count of the cell and the base rate, each as known at the close of candle i (nan / 0 before there is anything)."""
    n = len(st); p = np.full(n, np.nan); cn = np.zeros(n, np.int64); base = np.full(n, np.nan)
    cnt = np.zeros(54); ups = np.zeros(54); tot = 0.; tup = 0.
    for i in range(n):
        if i >= 1 and st[i - 1] >= 0:                 # candle i has just closed: the pair (state of i-1, outcome of i) is now known
            cnt[st[i - 1]] += 1.; ups[st[i - 1]] += up[i]; tot += 1.; tup += up[i]
        if st[i] >= 0 and tot > 0:
            b = tup / tot; s = st[i]; p[i] = (ups[s] + prior * b) / (cnt[s] + prior); cn[i] = int(cnt[s]); base[i] = b
    return p, cn, base


def _q(x, q): return None if len(x) == 0 else round(float(np.quantile(x, q)) * 100, 4)


def frame(R, name, C=None, P=None, last_min=None, usd=100.):
    """R: the frame's closed candles (histstore.frame: o, h, l, c, ih, il, tie, n, t0, t1). The table, the walk-forward record and the
    forecast for the candle that is open now."""
    P = dict(P0, **(P or {})); C = C or CO.Costs(); m = np.asarray(R['n']) > 0
    o, h, l, c = (np.ascontiguousarray(np.asarray(R[k], np.float64)[m]) for k in ('o', 'h', 'l', 'c')); ih = np.ascontiguousarray(np.asarray(R['ih'], np.int64)[m]); il = np.ascontiguousarray(np.asarray(R['il'], np.int64)[m])
    tie = np.ascontiguousarray(np.asarray(R['tie'], np.int64)[m]); t0 = np.asarray(R['t0'], np.int64)[m]; t1 = np.asarray(R['t1'], np.int64)[m]; n = len(o)
    span = int(t1[-1] - t0[0]) if n else 0; n_eff = TF.n_eff(span, name) if n else 0.; sample = TF.sample_verdict(min(n, n_eff) if n else 0)
    out = dict(tf=name, he=TF.HE.get(name, name), candles=int(n), n_eff=round(float(n_eff), 1), sample=sample)
    if n < 40: return dict(out, ok=False, why=f'{n} נרות בלבד: אין ממה ללמוד בטווח הזה (לא הוכרע, משקל 0)')
    st = _states(o, h, l, c, ih, il, tie, int(P['k_vol'])); up = (c > o).astype(np.float64); p, cn, base = _walk(st, up, float(P['prior']))
    # the table over everything that is in the past now: for the page, and for the forecast of the candle that is open now
    cells = []; nx_up = h[1:] / o[1:] - 1.; nx_dn = l[1:] / o[1:] - 1.; nx_body = c[1:] / o[1:] - 1.; nx_hf = (ih[1:] < il[1:]) & (tie[1:] == 0); s_prev = st[:-1]; b_all = float(up[1:][s_prev >= 0].mean()) if (s_prev >= 0).any() else .5
    n_cells = int(sum(1 for s in range(N_CELL) if (s_prev == s).sum() >= P['min_cell'])); bar_c = ME.t_required(max(n_cells, 1))
    for s in range(N_CELL):
        k = s_prev == s; nk = int(k.sum())
        if not nk: continue
        pu = float(up[1:][k].mean()); t = (pu - b_all) * math.sqrt(nk) / math.sqrt(max(b_all * (1 - b_all), 1e-12))
        cells.append(dict(cell=s, he=cell_he(s), n=nk, p_up=round(pu * 100, 2), t=round(t, 2), decided=bool(nk >= P['min_cell'] and abs(t) >= bar_c), up_p50=_q(nx_up[k], .5), up_p80=_q(nx_up[k], .8), down_p50=_q(nx_dn[k], .5), down_p20=_q(nx_dn[k], .2),
                          body_mean=round(float(nx_body[k].mean()) * 100, 4), high_first_pct=round(float(nx_hf[k].mean()) * 100, 1)))
    # the record: every forecast made without its own future, graded on the candle after it
    v = np.flatnonzero(np.isfinite(p[:-1]) & (cn[:-1] >= P['min_cell'])); rec = dict(n=int(len(v)))
    if len(v) >= P['min_pred']:
        pv = p[v]; bv = base[v]; y = up[v + 1]; body = nx_body[v]; lean_up = pv >= bv + P['margin']; lean_dn = pv <= bv - P['margin']; cost = C.market_exit(usd)
        net = body[lean_up] - cost; sn = ME._st(net) if lean_up.sum() > 1 else dict(mean=float('nan'), t=float('nan'))
        rec.update(brier=round(float(((pv - y) ** 2).mean()), 5), brier_base=round(float(((bv - y) ** 2).mean()), 5), leans_up=int(lean_up.sum()), leans_down=int(lean_dn.sum()),
                   up_right_pct=round(float(y[lean_up].mean()) * 100, 2) if lean_up.any() else None, down_right_pct=round(float((1 - y[lean_dn]).mean()) * 100, 2) if lean_dn.any() else None, base_pct=round(float(y.mean()) * 100, 2),
                   net_mean_pct=None if not np.isfinite(sn['mean']) else round(float(sn['mean']) * 100, 4), net_t=None if not np.isfinite(sn['t']) else round(float(sn['t']), 2), cost_pct=round(cost * 100, 4),
                   gross_mean_pct=round(float(body[lean_up].mean()) * 100, 4) if lean_up.any() else None, avoided_mean_pct=round(float(body[lean_dn].mean()) * 100, 4) if lean_dn.any() else None)
        rec['skill'] = bool(rec['brier'] < rec['brier_base'])
    else: rec['why'] = f"רק {len(v)} תחזיות עם תא של {P['min_cell']} מקרים ומעלה"
    # now: the last closed candle's state and what followed that state until today
    i = n - 1; now = None
    if st[i] >= 0:
        s = int(st[i]); k = s_prev == s; nk = int(k.sum()); pn = float((up[1:][k].sum() + P['prior'] * b_all) / (nk + P['prior']))
        now = dict(cell=s, he=cell_he(s), n=nk, p_up=round(pn, 4), base=round(b_all, 4), lean=(1 if pn >= b_all + P['margin'] else (-1 if pn <= b_all - P['margin'] else 0)) if nk >= P['min_cell'] else 0, enough=bool(nk >= P['min_cell']),
                   up_p50=_q(nx_up[k], .5), up_p80=_q(nx_up[k], .8), down_p50=_q(nx_dn[k], .5), down_p20=_q(nx_dn[k], .2), high_first_pct=round(float(nx_hf[k].mean()) * 100, 1) if nk else None,
                   first_expected=None if not nk else ('שיא' if nx_hf[k].mean() > .55 else ('שפל' if nx_hf[k].mean() < .45 else 'לא ברור')), closed_at=ME.CX._iso(int(t1[i])) if hasattr(ME, 'CX') else int(t1[i]), from_candle_t1=int(t1[i]))
    return dict(out, ok=True, base_pct=round(b_all * 100, 2), cells=cells, n_cells=n_cells, t_req_cell=bar_c, decided_cells=int(sum(1 for x in cells if x['decided'])), record=rec, now=now)


def run(store, C=None, out_dir=None, frames=None, P=None, log=None):
    """every frame of the store. Writes one file per frame and summary.json; returns the summary."""
    log = log or (lambda *a: None); C = C or CO.Costs(); t0 = time.time(); frames = list(frames or TF.NAMES); S = dict(frames={}); res = {}
    for name in frames:
        _checkpoint()                                            # V0.11 F3 (FB-13)
        try:
            R = store.frame(name, cols=('t0', 't1', 'o', 'h', 'l', 'c', 'ih', 'il', 'tie', 'n')); res[name] = frame(R, name, C, P)
        except Exception as e: res[name] = dict(tf=name, he=TF.HE.get(name, name), ok=False, why=f'{type(e).__name__}: {e}'[:200])
        log(f'learn28 {name}')
    judged = [r for r in res.values() if r.get('ok') and (r.get('record') or {}).get('net_t') is not None]; bar = ME.t_required(max(len(judged), 1))
    for name, r in res.items():
        if r.get('ok'):
            rc = r['record']; nt = rc.get('net_t')
            if r['sample'] != 'נמדד' and r['candles'] < 300: v = 'לא הוכרע'
            elif nt is None: v = 'לא הוכרע'
            elif nt >= bar and (rc.get('net_mean_pct') or 0) > 0: v = 'חי'
            elif rc.get('skill') and (rc.get('gross_mean_pct') or 0) > 0: v = 'מעניין'
            else: v = 'מת'
            r['verdict'] = v; r['t_req'] = bar
        S['frames'][name] = dict(ok=r.get('ok'), he=r.get('he'), candles=r.get('candles'), sample=r.get('sample'), verdict=r.get('verdict'), why=r.get('why'), base_pct=r.get('base_pct'), n_cells=r.get('n_cells'), decided_cells=r.get('decided_cells'),
                                 record={k: (r.get('record') or {}).get(k) for k in ('n', 'brier', 'brier_base', 'skill', 'leans_up', 'up_right_pct', 'leans_down', 'down_right_pct', 'net_mean_pct', 'net_t', 'cost_pct', 'gross_mean_pct', 'avoided_mean_pct', 'why')}, now=r.get('now'))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True); p = os.path.join(out_dir, TF.SAFE[name] + '.json')
            with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(r, f, ensure_ascii=False, default=str)
            os.replace(p + '.tmp', p)
    alive = [n for n, r in res.items() if r.get('verdict') == 'חי']
    S.update(ok=True, at=time.strftime('%Y-%m-%d %H:%M', time.gmtime()), t=round(time.time()), t_req=bar, judged=len(judged), alive=alive, interesting=[n for n, r in res.items() if r.get('verdict') == 'מעניין'], sec=round(time.time() - t0, 1), costs=C.view(),
             note='כל תחזית ברשומה נכתבה בלי העתיד שלה (הליכה קדימה). "חי" רק כשפעולה לפי הנטייה הרוויחה נטו אחרי עלות ו-t עבר את הרף למספר הטווחים שנשפטו. "מעניין" = כיול טוב משיעור הבסיס וברוטו חיובי, אבל העלות אוכלת אותו.')
    if out_dir:
        p = os.path.join(out_dir, 'summary.json')
        with open(p + '.tmp', 'w', encoding='utf-8') as f: json.dump(S, f, ensure_ascii=False, default=str)
        os.replace(p + '.tmp', p)
    return S


def load(home, name=None):
    try: return json.load(open(os.path.join(home, 'state', 'learn28', (TF.SAFE[TF.name_of(name)] if name else 'summary') + '.json'), encoding='utf-8'))
    except Exception: return None


def sources(summ, now=None, max_age_mult=2.):
    """the current forecasts as consensus sources (consensus.build): one per frame whose table has enough cases in the present cell and
    whose forecast is still about a candle that is open (not older than two candle lengths). novote: graded, no vote."""
    out = []; now = float(now or time.time())
    for name, f in ((summ or {}).get('frames') or {}).items():
        w = (f or {}).get('now')
        if not f or not f.get('ok') or not w or not w.get('enough') or f.get('sample') != 'נמדד': continue
        age = now - float(w.get('from_candle_t1') or 0) * 60.
        if age > max_age_mult * TF.LEN_MIN[name] * 60.: continue
        out.append(dict(src='tf28_' + TF.SAFE[name], label=f"28 הטווחים: {f.get('he')}", kind='prob', h=TF.LEN_MIN[name] / 60., value=float(w['p_up']), base=float(w['base']), age_s=round(age),
                        note=f"{w.get('he')}; {w.get('n')} מקרים; הקצה הצפוי ראשון: {w.get('first_expected')}; פסיקת הטווח: {f.get('verdict')}", novote=True))
    return out


def digest(summ):
    if not summ or not summ.get('ok'): return ['הלומד על 28 הטווחים עוד לא רץ']
    L = [f"הלומד על 28 הטווחים: {summ.get('judged')} טווחים נשפטו, חיים: {', '.join(summ.get('alive') or []) or 'אין'}; מעניינים: {', '.join(summ.get('interesting') or []) or 'אין'} (הרף t {summ.get('t_req')})"]
    for n, f in (summ.get('frames') or {}).items():
        w = (f or {}).get('now')
        if f.get('ok') and w and w.get('enough') and w.get('lean'): L.append(f"{f.get('he')}: נטייה {'למעלה' if w['lean'] > 0 else 'למטה'} ({round(w['p_up'] * 100, 1)}% מול בסיס {round(w['base'] * 100, 1)}%), טווח צפוי +{w.get('up_p50')}% / {w.get('down_p50')}%, פסיקה: {f.get('verdict')}")
    return L[:12]


def _checkpoint():
    """V0.11 stage 1, batch F3 (FB-13): between two units of this research work, wait while the engine's money step runs (health.checkpoint;
    jobs.research_gate). Outside the engine (tests, research scripts) it returns at once."""
    try:
        import health as _H
        _H.checkpoint()
    except Exception: pass
