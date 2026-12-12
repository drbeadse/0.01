#!/usr/bin/env python3
"""9.9.21: the time machine. The learning parts of the bot are run over the history one simulated day after another, each seeing only
what was known on that day, so years of "live" record exist after hours of computing instead of after years of waiting.

  arena    the whole arena (breeding, the judge, culling, the meta account) is stepped day by day from START. What is recorded is what
           the bot would have DONE: on each day, the position of the accounts that were champions on that day (nothing when there were
           none), and what the next day paid. Three more accounts beside it show what the judge is worth: the meta account without the
           judge, "follow the best account of the judge's stretch" without the bar, and holding.
  tracks   the coin tracks (multi.py) walked forward: at every month the variant of each track is chosen again from the past only,
           and the next month is recorded. Every recorded day is a day the choice had not seen.
  gate     before a part is replayed it is checked for looking ahead on the real data: the last hours are changed and no earlier
           decision may move. A part that fails is marked and its replay does not count.
  vault    the last VAULT days are not replayed at all. Opening the vault runs them once; it can be done once per version of the bot,
           every opening is written down, and every opening raises the t that is needed (it is one more try).
  stress   the walk is run again with double costs, with every decision one hour late, and without the largest coin.
  parity   the live record of the tracks against the replay of the same days: the same numbers, or the replay is not to be trusted.
No keys, no orders. The replay has its own arena state (state/replay_arena) and never touches the live one."""
import json, math, os, time
import numpy as np, pandas as pd

P0 = dict(start='2018-01-01', vault_days=365, budget_s=600, wf_first_days=580, gate_hours=500)


def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return 0. if len(x) < 5 or x.std() < 1e-12 else float(x.mean() / x.std(ddof=1) * math.sqrt(len(x)))


def stats(r):
    r = np.asarray(r, float); r = r[np.isfinite(r)]
    if not len(r): return dict(n=0, ret=0., t=0., sharpe=0., dd=0.)
    v = np.cumprod(1 + r); sd = r.std(ddof=1) if len(r) > 1 else 0.
    cl = lambda x: round(float(min(99., max(-99., x))), 2)
    return dict(n=int(len(r)), ret=round(float(v[-1] - 1) * 100, 2), t=cl(tstat(r)), sharpe=cl(r.mean() / sd * math.sqrt(365)) if sd > 1e-12 else 0.,
                dd=round(float((v / np.maximum.accumulate(v) - 1).min()) * 100, 2))


def t_required(n): return round(math.sqrt(2 * math.log(max(2, n))) + .5, 2)


# ---------------------------------------------------------------- the gate: nothing may look ahead
def _shock(hours):
    """the change put on the last hours: a jump at the very first changed hour and a wild path after it, so that a part reading even one
    hour ahead decides differently just before the change (a smooth ramp starts too gently to be noticed)"""
    return 1.3 * np.exp(np.cumsum(np.random.default_rng(99).normal(0, .03, hours)))


def gate_tracks(C, F, hours=500):
    import multi as M
    if len(C) < hours * 4: return dict(part='tracks', ok=None, why='אין מספיק היסטוריה')
    a = M.run(C, F)['hourly']; C2 = C.copy(); C2.iloc[-hours:] = C2.iloc[-hours:].values * _shock(hours)[:, None]; F2 = F.copy(); F2.iloc[-hours:] = .01
    b = M.run(C2, F2)['hourly']; d = float((a.iloc[:-hours] - b.iloc[:-hours]).abs().max().max())
    return dict(part='tracks', he='מסלולי המטבעות (15 גרסאות)', ok=bool(d == 0.), max_diff=d, changed_hours=hours)


def gate_walk(C, F, hours=500):
    import multi as M
    hours = max(hours, 24 * (int(M.P0['hold_days']) + 90))      # the choice of a variant leaves its last 180 days out, so the change must reach further back than that to be seen at all
    if len(C) < hours * 2: return dict(part='walk', ok=None, why='אין מספיק היסטוריה')
    a = walk(M.run(C, F), 0)['T']; C2 = C.copy(); C2.iloc[-hours:] = C2.iloc[-hours:].values * _shock(hours)[:, None]
    b = walk(M.run(C2, F), 0)['T']; cut = C.index[-hours].normalize() - pd.Timedelta(days=1); d = float((a[a.index < cut] - b[b.index < cut]).abs().max().max()) if len(a) else 0.
    return dict(part='walk', he='ההליכה קדימה של המסלולים והמקצה', ok=bool(d == 0.), max_diff=d, changed_hours=hours)


def gate_arena(h, extra=None, hours=500, n=24):
    import arena as AR
    if len(h) < 24 * 500: return dict(part='arena', ok=None, why='אין מספיק היסטוריה')
    h = h.iloc[-24 * 900:]; M1 = AR.Market(h, extra); h2 = h.copy(); k = _shock(hours)
    for c in ('open', 'high', 'low', 'close'):
        if c in h2: h2.iloc[-hours:, h2.columns.get_loc(c)] = h2[c].values[-hours:] * k
    M2 = AR.Market(h2, extra); rng = np.random.default_rng(7); bad = []; kinds = M1.kinds()
    for i in range(n):
        g = AR.random_genome(rng, kinds[i % len(kinds)], M1); p1 = AR.position(M1, g); p2 = AR.position(M2, g)
        if float(np.abs(p1[:-hours] - p2[:-hours]).max()) > 0: bad.append(AR.describe(g))
    return dict(part='arena', he=f'הזירה ({n} חשבונות מכל הסוגים)', ok=not bad, failed=bad[:5], changed_hours=hours)


# ---------------------------------------------------------------- the coin tracks, walked forward
def walk(R, vault_days, first_days=580):
    """R: multi.run(). Every month the variant of each track is chosen from the days before it (multi.choose keeps its own 180 days out
    as well); the month is then recorded. The last vault_days are left out."""
    import multi as M
    D = R['daily']; P = R['P']; end = len(D) - int(vault_days); T = {tr: pd.Series(dtype=float) for tr in M.VARIANTS}; picks = []
    if end <= first_days + 30: return dict(T=pd.DataFrame(), picks=[], bench=pd.DataFrame())
    months = sorted(set(D.index[first_days:end].to_period('M')))
    for mo in months:
        i0 = max(first_days, int(np.searchsorted(D.index, mo.start_time))); i1 = min(end, int(np.searchsorted(D.index, mo.end_time.normalize() + pd.Timedelta(days=1))))
        if i1 <= i0: continue
        ch = M.choose(D.iloc[:i0], P); picks.append(dict(month=str(mo), **ch))
        for tr in M.VARIANTS: T[tr] = pd.concat([T[tr], D[ch[tr]].iloc[i0:i1]])
    T = pd.DataFrame(T); w, a = M.allocate(T); T['alloc'] = a; T['alloc_risk'] = M.risk_overlay(a)[1]
    return dict(T=T, picks=picks, bench=R['bench'].reindex(T.index), weights=w)


def walk_report(C, F, P, vault_days, opens=0, with_stress=True):
    import multi as M
    R = M.run(C, F, P); W = walk(R, vault_days); T = W['T']
    if not len(T): return dict(ready=False, why='אין מספיק ימים להליכה קדימה')
    need = t_required(M.N_JUDGED + opens); rows = []
    for tr in list(M.VARIANTS) + ['alloc', 'alloc_risk']:
        s = stats(T[tr].values); yrs = {str(y): round(float(np.prod(1 + g.values) - 1) * 100, 1) for y, g in T[tr].groupby(T.index.year)}
        rows.append(dict(track=tr, label=M.LABEL[tr], **s, years=yrs, passed=bool(s['t'] >= need), changes=len({p[tr] for p in W['picks']}) if tr in M.VARIANTS else None))
    for bk in ('hold_btc', 'hold_eq'): rows.append(dict(track=bk, label=M.LABEL[bk], **stats(W['bench'][bk].values), years={str(y): round(float(np.prod(1 + g.values) - 1) * 100, 1) for y, g in W['bench'][bk].groupby(T.index.year)}, passed=None))
    out = dict(ready=True, from_=str(T.index[0])[:10], to=str(T.index[-1])[:10], days=int(len(T)), t_required=need, rows=rows, picks=W['picks'][-6:], months=len(W['picks']))
    if with_stress:
        S = []
        for name, he, fn in (('cost2', 'עלויות כפולות', lambda: M.run(C, F, dict(P or {}, fee_perp=2 * R['P']['fee_perp'], fee_spot=2 * R['P']['fee_spot'], slip=2 * R['P']['slip']))),
                             ('late1', 'כל החלטה באיחור של שעה', lambda: M.run(C, F, dict(P or {}, delay=1))),
                             ('nobig', 'בלי המטבע הגדול (ביטקוין)', lambda: M.run(C.drop(columns=[c for c in ('BTCUSDT',) if c in C and C.shape[1] > 3]), F, P))):
            try:
                t = walk(fn(), vault_days)['T']; S.append(dict(test=name, he=he, alloc=stats(t['alloc'].values), tracks={tr: stats(t[tr].values)['t'] for tr in M.VARIANTS}))
            except Exception as e: S.append(dict(test=name, he=he, error=f'{type(e).__name__}: {e}'))
        base = [r for r in rows if r['track'] == 'alloc'][0]
        for s in S: s['holds'] = bool('alloc' in s and s['alloc']['ret'] > 0 and s['alloc']['t'] >= .5 * base['t']) if base['t'] > 0 else False
        out['stress'] = S
    return out


def parity(live, live_var, R):
    """the live record of the tracks against the replay of the same days with the same variants. Whole days only."""
    D = R['daily']; rows = []; worst = 0.; n = 0
    for tr, L in (live or {}).items():
        days = sorted(L)[1:-1]
        for d in days:
            v = ((live_var or {}).get(d) or {}).get(tr)
            if v is None or v not in D or pd.Timestamp(d) not in D.index: continue
            x = abs(float(L[d]) - float(D.at[pd.Timestamp(d), v])); n += 1; worst = max(worst, x)
            if x > 1e-9: rows.append(dict(track=tr, day=d, live=round(float(L[d]) * 100, 4), replay=round(float(D.at[pd.Timestamp(d), v]) * 100, 4)))
    return dict(days=n, worst=worst, ok=None if n < 3 else bool(worst < 1e-9), differ=rows[:10],
                text='אין עדיין מספיק ימים חיים שלמים להשוואה' if n < 3 else ('הרשומה החיה זהה להרצה' if worst < 1e-9 else f'הרשומה החיה שונה מההרצה ב-{len(rows)} ימים: ההרצה לא אמינה עד שיובן למה'))


# ---------------------------------------------------------------- the arena, one simulated day after another
class Replay:
    def __init__(self, home, log=None, version='?', clock=None):
        self.home = home; self.p = f'{home}/state/replay.json'; self.ahome = f'{home}/state/replay_arena'; os.makedirs(f'{self.ahome}/state', exist_ok=True)
        self.log = log or (lambda *a: None); self.version = version; self.clock = clock or time.time; self.out = None
        try: self.st = json.load(open(self.p, encoding='utf-8'))
        except Exception: self.st = {}
        for k, v in (('arena', []), ('opens', []), ('gates', {}), ('walk', None), ('vault_arena', []), ('parity', None), ('walk_vault', None)): self.st.setdefault(k, v)

    def save(self):
        json.dump(self.st, open(self.p + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False); os.replace(self.p + '.tmp', self.p)

    def reset_arena(self):
        import shutil
        shutil.rmtree(self.ahome, ignore_errors=True); os.makedirs(f'{self.ahome}/state', exist_ok=True); self.st['arena'] = []; self.st['vault_arena'] = []; self.save()

    def _day_ends(self, h):
        d = pd.Series(np.arange(len(h)), index=h.index.normalize()); last = d.groupby(level=0).last()
        return last[:-1]                                    # the running day is not closed

    def arena_run(self, h, extra=None, P=None, into_vault=False):
        """continue the replay from where it stopped, for at most budget_s seconds. Returns how far it got."""
        import arena as AR
        P = dict(P0, **(P or {})); ends = self._day_ends(h); tz = h.index.tz; t_end = ends.index[-1]; vault0 = t_end - pd.Timedelta(days=P['vault_days'])
        start = pd.Timestamp(P['start'], tz=tz); key = 'vault_arena' if into_vault else 'arena'; rows = self.st[key]
        done = pd.Timestamp(rows[-1]['day'], tz=tz) if rows else (pd.Timestamp(self.st['arena'][-1]['day'], tz=tz) if into_vault and self.st['arena'] else None)
        todo = ends[(ends.index >= start) & ((ends.index > vault0) if into_vault else (ends.index <= vault0))]
        if done is not None: todo = todo[todo.index > done]
        if into_vault and (not self.st['arena'] or pd.Timestamp(self.st['arena'][-1]['day'], tz=tz) < vault0 - pd.Timedelta(days=2)): return dict(done=False, why='ההרצה עד הכספת עוד לא הסתיימה')
        A = AR.Arena(self.ahome); t0 = time.time(); c = h['close'].values; n = 0
        for day, i in todo.items():
            if time.time() - t0 > P['budget_s']: break
            o = A.step(h.iloc[:int(i) + 1], extra=extra); ch = o.get('champions') or []; m = o.get('meta') or {}; best = (o.get('profit') or [None])[0]
            row = dict(day=str(day.date()), px=float(c[int(i)]), n_champ=len(ch), judge=round(float(np.mean([r['pos_now'] for r in ch])), 3) if ch else 0., meta=float(m.get('pos_now') or 0.) if m.get('champion') else 0.,
                       meta_raw=float(m.get('pos_now') or 0.), best_hold=float(best['pos_now']) if best else 0., tested=int(o.get('tested') or 0), need=float(o.get('t_required') or 0),
                       top_t=float(best['hold']['t']) if best else 0., champs=[r['text'][:60] for r in ch][:3])
            rows.append(row); n += 1
            if n % 50 == 0: self.save()
        self.save(); left = max(0, len(todo) - n)
        return dict(done=left == 0, stepped=n, left=left, secs=round(time.time() - t0, 1), last=rows[-1]['day'] if rows else None)

    @staticmethod
    def arena_report(rows, cost=.003, tested_extra=0):
        """what each way of acting on the arena would have earned: the position decided on a day earns the next day's move."""
        if len(rows) < 30: return dict(ready=False, days=len(rows))
        px = np.array([r['px'] for r in rows]); r = px[1:] / px[:-1] - 1; out = []; days = [x['day'] for x in rows]
        for k, he in (('judge', 'כסף רק לפי השופט (מה שהבוט היה עושה)'), ('meta', 'המנוע שמעל המנועים, רק אחרי השופט'), ('meta_raw', 'המנוע שמעל המנועים, בלי השופט'), ('best_hold', 'ללכת אחרי המוביל של תקופת השיפוט, בלי רף'), ('hold', 'החזקה')):
            p = np.ones(len(rows)) if k == 'hold' else np.array([x[k] for x in rows], float); pnl = p[:-1] * r - cost * np.abs(np.diff(np.r_[0., p]))[:-1]
            s = stats(pnl); yrs = {}
            for y in sorted({d[:4] for d in days[1:]}):
                m = np.array([d[:4] == y for d in days[1:]]); yrs[y] = round(float(np.prod(1 + pnl[m]) - 1) * 100, 1)
            out.append(dict(key=k, label=he, **s, years=yrs, in_market_pct=round(float((np.abs(p) > .05).mean()) * 100, 1)))
        nc = np.array([x['n_champ'] for x in rows]); first = next((x['day'] for x in rows if x['n_champ']), None)
        return dict(ready=True, from_=days[0], to=days[-1], days=len(rows), rows=out, days_with_champion=int((nc > 0).sum()), first_champion=first,
                    tested=rows[-1]['tested'], need=rows[-1]['need'], top_t_now=rows[-1]['top_t'], last_champs=next((x['champs'] for x in rows[::-1] if x['champs']), []))

    # ---- the vault
    def can_open(self):
        return not any(o.get('version') == self.version for o in self.st['opens'])

    def open_vault(self, h=None, extra=None, C=None, F=None, P=None, MP=None):
        """once per version: the replay goes through the vault days, and the result is written down for good."""
        if not self.can_open(): return dict(ok=False, error=f'הכספת כבר נפתחה בגרסה {self.version}. פתיחה נוספת רק בגרסה חדשה של הבוט.')
        P = dict(P0, **(P or {})); res = dict(version=self.version, at=time.strftime('%Y-%m-%d %H:%M', time.gmtime(self.clock())), n=len(self.st['opens']) + 1)
        if h is not None:
            r = self.arena_run(h, extra, dict(P, budget_s=10 ** 9), into_vault=True)
            if r.get('done') is False and r.get('why'): return dict(ok=False, error=r['why'])
            res['arena'] = self.arena_report(self.st['vault_arena'])
        if C is not None and len(C):
            import multi as M
            R = M.run(C, F, MP); full = walk(R, 0)['T']; v = full.iloc[-P['vault_days']:] if len(full) > P['vault_days'] else full.iloc[0:0]; need = t_required(M.N_JUDGED + len(self.st['opens']) + 1)
            res['tracks'] = dict(t_required=need, days=int(len(v)), rows=[dict(track=tr, label=M.LABEL[tr], **stats(v[tr].values), passed=bool(stats(v[tr].values)['t'] >= need)) for tr in v.columns])
        self.st['opens'].append(res); self.save()
        tr_ = getattr(self, 'trials', None)          # V0.06: every opening of the vault is a trial in the one register (trials.py)
        if tr_ is not None:
            try: tr_.add('vault_open', 'vault_2025', f'vault opened by the replay, version {self.version}', 'replay', status='ran', key=f'replay|{self.version}|{len(self.st["opens"])}')
            except Exception: pass
        return dict(ok=True, result=res)

    # ---- one run of everything that is cheap; the arena replay continues with its budget
    def step(self, h=None, extra=None, C=None, F=None, P=None, MP=None, live=None, live_var=None):
        P = dict(P0, **(P or {})); day = time.strftime('%Y-%m-%d', time.gmtime(self.clock())); G = self.st['gates']
        if G.get('day') != day:
            G = dict(day=day, parts=[])
            for fn, args in ((gate_arena, (h, extra, P['gate_hours'])), (gate_tracks, (C, F, P['gate_hours'])), (gate_walk, (C, F, P['gate_hours']))):
                try:
                    if args[0] is None or not len(args[0]): continue
                    G['parts'].append(fn(*args))
                except Exception as e: G['parts'].append(dict(part=fn.__name__, ok=False, error=f'{type(e).__name__}: {str(e)[:160]}'))
            self.st['gates'] = G
            if C is not None and len(C):
                try: self.st['walk'] = walk_report(C, F, MP, P['vault_days'], opens=len(self.st['opens'])); self.st['walk']['day'] = day
                except Exception as e: self.st['walk'] = dict(ready=False, why=f'{type(e).__name__}: {str(e)[:160]}')
                try:
                    import multi as M
                    self.st['parity'] = parity(live, live_var, M.run(C, F, MP))
                except Exception as e: self.st['parity'] = dict(ok=None, text=f'{type(e).__name__}: {str(e)[:160]}')
            self.save()
        ok = {g['part']: g.get('ok') for g in G.get('parts', [])}; prog = None
        if h is not None and len(h) and ok.get('arena') is not False: prog = self.arena_run(h, extra, P)
        return self.view(prog, P)

    def view(self, prog=None, P=None):
        P = dict(P0, **(P or {})); G = self.st['gates']; bad = [g.get('he') or g['part'] for g in G.get('parts', []) if g.get('ok') is False]
        self.out = dict(ok=True, version=self.version, vault_days=P['vault_days'], start=P['start'], gates=G, gates_failed=bad, arena=self.arena_report(self.st['arena']), arena_progress=prog or self.out and self.out.get('arena_progress'),
                        walk=self.st['walk'], parity=self.st['parity'], opens=self.st['opens'], can_open=self.can_open(),
                        notes=['ההרצה משתמשת באותו קוד של הזירה ושל המסלולים שרץ חי, עם מצב משלה; היא לא נוגעת בזירה החיה.',
                               'הביצוע בהרצה הוא מודל (עלות קבועה לכל שינוי): אין ספר פקודות היסטורי.',
                               'ההרצה בודקת את מנגנון הלמידה כפי שהוא היום. אם משנים את המנגנון אחרי שרואים את התוצאה, התוצאה כבר לא נקייה; בשביל זה הכספת.'])
        return self.out
