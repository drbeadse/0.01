"""9.9.22: the tests are tested. Each entry breaks the code in one place, on a copy, the way a real mistake would (a look ahead, a
missing cost, a lock left open), and runs the test file that should notice. A break that no test notices is a hole in the tests.
Run by the developer before a release; the result is shipped as app/mutation_report.json and shown on the learning page."""
import os, sys, re, ast, shutil, signal, subprocess, tempfile, threading, json, time
here = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(here)
MUT = [
    ('multi.py', ".where(C.notna(), 0.).div(n, axis=0).shift(1).fillna(0.)", ".where(C.notna(), 0.).div(n, axis=0).fillna(0.)", 'test_v9920.py', 'המסלול המהיר מחליט על נר שעוד לא נסגר'),
    ('multi.py', "    W = Wd.shift(1); W.index", "    W = Wd; W.index", 'test_v9920.py', 'מסלול יומי משתמש בסגירה של אותו יום'),
    ('multi.py', "p = (W * R).sum(axis=1) - cost * turn", "p = (W * R).sum(axis=1)", 'test_v9920.py', 'בלי עלות על שינוי פוזיציה'),
    ('multi.py', "p = p - (W * F).sum(axis=1)", "p = p + (W * F).sum(axis=1)", 'test_v9920.py', 'דמי המימון בסימן הפוך'),
    ('multi.py', "fit = Dly.iloc[:-P['hold_days']]; ch = {}", "fit = Dly; ch = {}", 'test_v9920.py', 'בחירת הגרסה רואה את ימי השיפוט'),
    ('multi.py', "vol = T.rolling(60, min_periods=30).std().shift(1); gate", "vol = T.rolling(60, min_periods=30).std(); gate", 'test_v9920.py', 'המקצה משקלל יום לפי אותו יום'),
    ('multi.py', "vol = a.rolling(30, min_periods=15).std().shift(1) * math.sqrt(365)", "vol = a.rolling(30, min_periods=15).std() * math.sqrt(365)", 'test_v9922.py', 'בקרת הסיכון רואה את היום עצמו'),
    ('replay.py', "ch = M.choose(D.iloc[:i0], P); picks", "ch = M.choose(D, P); picks", 'test_v9921.py', 'ההליכה קדימה בוחרת עם כל ההיסטוריה'),
    ('replay.py', "end = len(D) - int(vault_days); T =", "end = len(D); T =", 'test_v9921.py', 'ההליכה נכנסת לכספת'),
    ('replay.py', "        return not any(o.get('version') == self.version for o in self.st['opens'])", "        return True", 'test_v9921.py', 'הכספת נפתחת שוב ושוב'),
    ('replay.py', "pnl = p[:-1] * r - cost", "pnl = p[1:] * r - cost", 'test_v9921.py', 'פוזיציה של יום מרוויחה את אותו יום'),
    ('replay.py', "    return 1.3 * np.exp(np.cumsum(np.random.default_rng(99).normal(0, .03, hours)))", "    return np.linspace(1., 1.0001, hours)", 'test_v9921.py', 'שער ההצצה חלש מכדי לתפוס'),
    ('superaudit.py', "fit = sig[:cut_fit][ok[:cut_fit]]", "fit = sig[ok]", 'test_v9922.py', 'הסף של אות נקבע גם מימי השיפוט'),
    ('superaudit.py', "        if i - last >= gap: out.append(i); last = i", "        if i - last >= 1: out.append(i); last = i", 'test_v9922.py', 'מקרים חופפים נספרים פעמיים'),
    ('superaudit.py', "end = s.index[-1] - pd.Timedelta(days=P['vault_days']); s = s[s.index <= end]", "end = s.index[-1]; s = s[s.index <= end]", 'test_v9922.py', 'הרשת קוראת את ימי הכספת'),
    ('futx.py', "        if self.base not in self.allow: raise NotTest(", "        if False: raise NotTest(", 'test_v9922.py', 'פקודה יוצאת לכתובת של כסף אמיתי'),
    ('futx.py', "            if k: s = s.replace(k, '***')", "            if False: s = s.replace(k, '***')", 'test_v9922.py', 'המפתח נשאר בהודעת שגיאה'),
    ('futx.py', "        if gross > self.P['max_gross_usd']: return [], ", "        if False: return [], ", 'test_v9922.py', 'תקרת הפוזיציה הכוללת לא נאכפת'),
    ('ideas.py', "                if v not in allowed: raise ValueError(k)", "                pass", 'test_v9922.py', 'הצעה עם חלק לא מוכר נכנסת לזירה'),
    ('pit.py', "    if os.path.exists(p): return False", "    if False: return False", 'test_v9922.py', 'רישום היום נדרס'),
    ('regime.py', "h = s.iloc[-BACK - WIN:-WIN]", "h = s.iloc[-BACK - WIN:]", 'test_v9922.py', 'המצב של היום נמדד מול עצמו'),
    ('livebot.py', "self.base_min = max(_f(i.get('baseMin'), .0001), _f(l.get('baseMin'), 0.))", "self.base_min = _f(i.get('baseMin'), .0001)", 'test_v9923.py', 'המינימום שנלמד מהבורסה לא נכנס לשימוש'),
    ('arena.py', "            if g.get('kind') in M.kinds() and not (", "            if True or not (", 'test_v9922.py', 'הצעה מסוג לא קיים נכנסת לזירה'),
    # 9.9.24: the measuring order, the store, the candle's inside, the lessons loop, the stamp and the unified snapshot
    ('tf28.py', "return ((em // 1440 + 3) // 7) // N ", "return ((em // 1440) // 7) // N ", 'test_v9924a_tf28.py', 'שבוע בלי ההזזה ליום שני'),
    ('histstore.py', "    if sha is not None and hashlib.sha256(raw).hexdigest() != sha: raise", "    if False: raise", 'test_v9924b_store.py', 'יום שהשתנה בדיסק לא מתגלה'),
    ('candlex.py', "first = '?' if tie else ('high' if ih < il else 'low')", "first = '?' if tie else ('high' if c < o else 'low')", 'test_v9924c_candlex.py', 'הקצה הראשון מונח מצבע הנר'),
    ('measure.py', "        for i in range(b - 1, a - 1, -1):\n            while j >= 0 and pos[j] == i:", "        for i in range(b - 1, a - 1, -1):\n            if mh[i] > hi: hi = mh[i]\n            while j >= 0 and pos[j] == i:", 'test_v9924d_measure.py', 'היעד נספר בדקת המילוי עצמה'),
    ('measure.py', "s = _st(np.where(uf > p, p - cl, bf - cm), len(uf) / width); lb", "s = _st(np.where(up[:he] > p, p - cl, body[:he] - cm), he / width); lb", 'test_v9924d_measure.py', 'האחוז נבחר גם על תקופת המבחן'),
    ('measure.py', "hold_end = int(np.searchsorted(t1, int(last_min) + 1 - P['vault_days'] * 1440, side='right'))", "hold_end = len(t1)", 'test_v9924d_measure.py', 'המדידה קוראת את ימי הכספת'),
    ('measure.py', "    if v['mean_net'] <= 0:\n        x['realizable_before_venue']", "    if False:\n        x['realizable_before_venue']", 'test_v9924d_measure.py', 'הבדיקה במחירי CEX.IO לא מושכת אחוז שנכשל'),
    ('costs.py', "return self.side(usd, entry == 'market') + self.side(usd, exit == 'market', out=True)", "return self.side(usd, entry == 'market')", 'test_v9924d_measure.py', 'העלות בלי עמלת היציאה'),
    ('gapaudit.py', "em = M['em']; m0 = int(t // 60) + 1; i0", "em = M['em']; m0 = int(t // 60); i0", 'test_v9924e_gap.py', 'מה-שהיה-קורה קורא את דקת החסימה עצמה'),
    ('lessons.py', "return 'tighten' if 0. <= float(value) <= 1. else 'expand'", "return 'tighten' if 0. <= float(value) else 'expand'", 'test_v9924f_lessons.py', 'מכפיל גודל מעל 1 מסווג כמהדק'),
    ('lessons.py', "                    try: f = min(1., max(0., float(v)))\n                    except Exception: continue\n                    size[sl] = min(size.get(sl, 1.), f)", "                    try: f = max(0., float(v))\n                    except Exception: continue\n                    size[sl] = f", 'test_v9924f_lessons.py', 'לקח גודל בלי התקרה של 1'),
    ('lessons.py', "        if by != 'user' and not (by == 'authority' and getattr(self, 'authority_on', False)): return dict(ok=False, error='קידום לקח הוא רק בלחיצה של המשתמש')", "        if False: return dict(ok=False, error='קידום לקח הוא רק בלחיצה של המשתמש')", 'test_v9924f_lessons.py', 'לקח מקודם בלי לחיצה של המשתמש (ובלי הסמכות שהפעלת)'),
    ('livebot.py', "        return L if raw or not self._ov('lessons') else None", "        return L", 'test_v9924f_lessons.py', 'כפתור העקיפה לא מרים חסימת לקח'),
    ('learn28.py', "        if i >= 1 and st[i - 1] >= 0:                 # candle i has just closed: the pair (state of i-1, outcome of i) is now known\n            cnt[st[i - 1]] += 1.; ups[st[i - 1]] += up[i]; tot += 1.; tup += up[i]", "        if i + 1 < n and st[i] >= 0:\n            cnt[st[i]] += 1.; ups[st[i]] += up[i + 1]; tot += 1.; tup += up[i + 1]", 'test_v9924f_lessons.py', 'הלומד רואה את הנר שהוא מנבא'),
    ('stamp.py', "if t is not None and t > 0 and t_req > 0 and n_eff >= 10: e1", "if t is not None and t > 0 and t_req > 0: e1", 'test_v9924d_measure.py', 'חותמת גבוהה על מדגם קטן מדי'),
    ('unified.py', "    return dict(ok=not missing, missing=missing,", "    return dict(ok=True, missing=missing,", 'test_v9924g_stamp_unified.py', 'התמונה המאוחדת "שלמה" גם כשחסר בה דבר'),
    ('livebot.py', "            if min(ns) <= int(k_) <= max(ns): N = int(k_)", "            if False: N = int(k_)", 'test_v9924i_hvchurn.py', 'קציר: מספר המנות מתהפך על הגבול (קנייה-וביטול)'),
    ('livebot.py', "        if n < int(self.cfg.get('harvest_orders_per_day') or 40): return True", "        return True", 'test_v9924i_hvchurn.py', 'קציר: ביטול בתקרה היומית בלי אפשרות לשלוח מחדש'),
    ('upgrade.py', "        return ((1,) if p and p[0] == 0 else (0,)) + p", "        return p", 'test_v001_version.py', 'V0.01 נחשבת ישנה מ-9.9.24 והשדרוג נחסם'),    ('livebot.py', "        if abs(r) <= tol: kind = 'ok'", "        if True: kind = 'ok'", 'test_v002_fee.py', 'עמלה: כל חלון "מאומת" בלי לבדוק את השארית'),
    ('livebot.py', '    m_ = _median(mk) if len(mk) >= int(min_n) else None; t_ = _median(tk) if len(tk) >= int(min_n) else None', '    m_ = _median(mk) if len(mk) >= int(min_n) else None; t_ = m_', 'test_v002_fee.py', 'עמלה: עמלת ה-maker מחליפה גם את ה-taker'),
    ('livebot.py', "        if not (c.get('fee_verified') or float(c.get('fee') or 0.) > 0): continue", '        pass', 'test_v002_fee.py', 'עמלה: מילוי עם 0 שלא נבדק נספר כמדידה'),
    ('tools.py', "                if day_dir and not _keep_day(f, rd if day_dir == 'data/record' else sd):", '                if False:', 'test_v002_backup.py', 'גיבוי: כל ימי ההקלטה בלי סינון'),
    ('tools.py', '        if d in DAY_DIRS: continue                          # V0.02: the recordings are merged (older days on this computer stay)', '        pass', 'test_v002_backup.py', 'גיבוי: שחזור מוחק את ההקלטות הישנות'),
    ('livebot.py', '        if len(L) >= 6 and now - lf >= 3600:', '        if False:', 'test_v002_ops.py', 'התראת קנייה-וביטול שלא נדלקת'),
    ('authority.py', "                    if bad and S[n] >= int(self.lim['strike_days']):", '                    if bad:', 'test_v002_authority.py', 'סמכות: השהיה ביום הראשון בלי 3 ימים'),
    ('authority.py', "        if not A.get('frozen'):\n            if lessons is not None:", '        if True:\n            if lessons is not None:', 'test_v002_authority.py', 'סמכות: הקפאה שלא חוסמת קידומים'),
    ('authority.py', "        tgt = max(0., min(1., max(C['base'] - .25, min(C['base'] + .25, raw)))); C['applied'] = round(tgt, 4)", "        tgt = max(0., min(1., raw)); C['applied'] = round(tgt, 4)", 'test_v002_connect.py', 'הליבה עוקבת בלי תקרת 25% ליום'),
    ('scorecard.py', "    if ld < 30 or t is None: area('profit'", "    if t is None: area('profit'", 'test_v002_connect.py', 'דירוג: רווח עולה בלי 30 ימים חיים'),
    # V0.03: continuity, the history merge, approvals without typing, the real rating, the fast prep, the planner, the news, the models
    ('upgrade.py', '    r = stop(src, log, wait_s)\n', '    r = None\n', 'test_v003_continue.py', 'המשכיות: העברה בלי לעצור את הבוט הישן'),
    ('lineage.py', '            add = [[r[0], round(float(r[1]) * k, 6)] + list(r[2:]) for r in old]', '            add = [[r[0], round(float(r[1]), 6)] + list(r[2:]) for r in old]', 'test_v003_lineage.py', 'איחוד: תפר בלי הכפלה'),
    ('lineage.py', "SKIP = re.compile(r'(\\.pkl$|", "SKIP = re.compile(r'(", 'test_v003_lineage.py', 'איחוד: קובצי pickle נקראים'),
    ('lineage.py', '            d0 = str(cur[0][0])[:10]; old = [r for r in rows if str(r[0])[:10] < d0]', '            d0 = str(cur[0][0])[:10]; old = [r for r in rows if str(r[0])[:10] <= d0]', 'test_v003_lineage.py', 'איחוד: יום חופף נכנס פעמיים'),
    ('consent.py', '        _T.pop(tok, None)\n', '        pass\n', 'test_v003_consent.py', 'אישור: אסימון מתקבל פעמיים'),
    ('consent.py', '    if K[2]:\n        r = isinstance(g, str)', '    if False:\n        r = isinstance(g, str)', 'test_v003_consent.py', 'אישור: פעולה קריטית בלחיצה בלבד'),
    ('consent.py', "    return v[1] + float(CFG['min_wait_s']) <= now <= v[2]", '    return now <= v[2]', 'test_v003_consent.py', 'אישור: אסימון בלי שתי השניות'),
    ('scorecard.py', "    real = round(sum(A[k]['score'] for k in REAL_AREAS) / len(REAL_AREAS), 1);", '    real = tot;', 'test_v003_basepoint.py', 'דירוג: התשתית בכותרת'),
    ('basepoint.py', "    while os.path.exists(p): p = f'{base}_{i}.json'; i += 1", '    pass', 'test_v003_basepoint.py', 'נקודת בסיס נדרסת'),
    ('engine.py', '    key_=f"{int(b5.index[-1].year)}|', '    key_=f"', 'test_v003_incremental.py', 'מנוע מהיר: המטמון לא מתחלף בשנה חדשה'),
    ('livebot.py', "            if opp:\n                self.st['net_held']", "            if False:\n                self.st['net_held']", 'test_v003_models.py', 'פקודות הפוכות לא מוחזקות'),
    ('news.py', "    if '<!DOCTYPE' in head or '<!ENTITY' in raw.decode('utf-8', 'replace').upper(): return []", '    pass', 'test_v003_models.py', 'חדשות: ישות XML נקראת'),
    ('gbm28.py', '        tr = (X.index.year < Y) & ok & y.notna() & (X.index <= end)', '        tr = (X.index.year != Y) & ok & y.notna() & (X.index <= end)', 'test_v003_models.py', 'מודל: מתאמן גם על שנים מאוחרות'),
    # V0.04: starting points for V8 and the controls, the board's alive parts, a quiet post-only refusal, the weekly report
    ('engine.py', "(f_ in SEEDABLE_V7 and ES('seed_v7_family'))", 'False', 'test_v004.py', 'נקודת פתיחה: V8 ובקרות לא נכנסים לעבודה'),
    ('consensus.py', '        ok = bool(ind >= min_indep and m > 0 and t is not None and t >= bar)', '        ok = bool(m > 0 and t is not None and t >= bar)', 'test_v004.py', 'הלוח: מקור חי בלי 30 מקרים'),
    ('consensus.py', "b['w'].append(min(1., 24. / GRADE_H[grp]))", "b['w'].append(1.)", 'test_v004.py', 'הלוח: מקרים חופפים נספרים כבלתי תלויים'),
    ('consensus.py', "b['d'].append((1. if out == side else 0.) - base[grp][side])", "b['d'].append((1. if out == side else 0.) - .5)", 'test_v004.py', 'הלוח: בלי שיעור הבסיס'),
    ('livebot.py', "push=not po_, code='exch_reject'", "push=True, code='exch_reject'", 'test_v004.py', 'דחיית post-only שולחת הודעה'),
    ('engine.py', '    if last_==wk_ and not force: return None\n', '    pass\n', 'test_v004.py', 'דוח שבועי נשלח יותר מפעם בשבוע'),
    # V0.05: the profit area measured against a fair benchmark, where the money goes, the size of the next move, the crowd
    ('loop.py', "                if f == 'real' or f.startswith('real_'): self._real_standing(v, s, bench, R)\n", '', 'test_v005.py', 'החשבון האמיתי בלי t (תחום הרווח תקוע)'),
    ('loop.py', "        fb = next((x for x in (self.real_bench, 'v7n') if x in self.st['ledger']), R['bench'])", "        fb = R['bench']", 'test_v005.py', 'הרווח מול V7 עם הריבית במקום המדד ההוגן'),      # V0.06: the line names v7ns first
    ('attrib.py', "exposure = (sp['x_real'] - (sp['x_v7ns'] if spot else sp['x_v7'])) * r_btc", "exposure = (sd['x_real'] - (sd['x_v7ns'] if spot else sd['x_v7'])) * r_btc", 'test_v005.py', 'הפירוק: החשיפה של סוף היום במקום תחילתו'),      # V0.06: against the spot V7
    ('magnitude.py', '        n = i - h                                                    # rows whose label ended by row i (the fit day)', '        n = i                                                        # rows whose label ended by row i (the fit day)', 'test_v005.py', 'גודל התנועה: ההתאמה רואה תוויות שעוד לא נגמרו'),
    ('magnitude.py', "            ok_v = bool(vt and vt.get('passed'))", '            ok_v = True', 'test_v005.py', 'גודל התנועה חי בלי כספת'),
    ('scorecard.py', "min(2., 2. * int(g('alive_magnitude') or 0))", "2. * int(g('alive_magnitude') or 0)", 'test_v005.py', 'שורת גודל התנועה בלי תקרה'),
    ('crowd.py', 'lc = -1 if zc >= CUT else (1 if zc <= -CUT else 0)', 'lc = 1 if zc >= CUT else (-1 if zc <= -CUT else 0)', 'test_v005.py', 'נגד הקהל בסימן הפוך'),
    # V0.06
    ('engine.py', "magnitude as MGT, attrib as ATR", "magnitude as MGN, attrib as ATR", 'test_v006_money.py', 'מודול המרג׳ין נדרס שוב בשם של מודול גודל התנועה'),
    ('engine.py', "    if a_.get('target') is not None and mode_=='reduced':", "    if False:", 'test_v006_money.py', 'היעד לא מוחזק בתקלת on-chain (מכירה מלאה)'),      # V0.11 (B5): the hold's line in oc_hold (V0.10's is oc_hold_v006)
    ('engine.py', "    return dict(value=float(np.median(vals)),n=len(vals)) if len(vals)>=2 else None", "    return None", 'test_v006_money.py', 'השער סגור למרות שיש גיבוי funding'),
    ('livebot.py', "                if cancel: self._cancel_all_bot(reason, keep=lambda r: r.get('side') == 'sell')", "                if cancel: self._cancel_all_bot(reason)", 'test_v006_money.py', 'מצב entry שמבטל גם את המכירות'),
    ('livebot.py', "            if abs(gap) < band and short_ <= .01 and not mo_:", "            if False:", 'test_v006_money.py', 'הליבה בלי רצועה (מאזנת כל סחף)'),      # V0.10: the line gained the reserve's shortfall
    ('engine.py', "'v7ns':('V7 בלי ריבית ובלי שורט (המדד הספוטי)',dict(no_rf=True,short=0.))", "'v7ns':('V7 בלי ריבית ובלי שורט (המדד הספוטי)',dict(no_rf=True))", 'test_v006_money.py', 'v7ns עם שורט'),
    ('engine.py', "            pr_=b_.perf_ratio(float(eq))", "            pr_=float(eq)/float(b_.st.get('start_equity') or eq)", 'test_v006_money.py', 'מדד החשבון האמיתי שסופר הפקדה כרווח'),
    ('livebot.py', "                    if p_ > 0 and (not px or abs(p_ / px - 1) < .2): px = p_       # a piece far from the average is a data error: the average stays", "                    pass", 'test_v006_money.py', 'חלק של מילוי חלקי במחיר הממוצע'),
    ('seqtest.py', "                futile=bool(n >= min_n and hi < min_effect),", "                futile=False,", 'test_v006_loop.py', 'מבחן רציף בלי עצירת חוסר-תוחלת'),
    ('trials.py', "            if r.get('status') == 'proposed': continue", "            pass", 'test_v006_research.py', 'הצעה שלא רצה נספרת כניסיון'),
    ('trials.py', "    dict(kind='vault_open', family='vault_2025', name='vault opened: V0.03", "    dict(kind='research', family='vault_2025', name='vault opened: V0.03", 'test_v006_research.py', 'פתיחת כספת שלא נספרה'),
    ('magnitude.py', "        dw = pd.Series(D.index.dayofweek, index=D.index); X['wknd'] = ((dw + 1) % 7 >= 5).astype(float); X['mon'] = (dw == 6).astype(float)", "        dw = pd.Series(D.index.dayofweek, index=D.index); X['wknd'] = (rv.shift(-1) < rv).astype(float); X['mon'] = (dw == 6).astype(float)", 'test_v006_lookahead.py', 'look-ahead: תכונת "סוף שבוע" שקוראת את התנודתיות של מחר'),
    ('livebot.py', "        if len(placed) > n_h: why = f'{len(placed)} פקודות של הבוט בשעה האחרונה (התקרה {n_h})'", "        if False: why = ''", 'test_v006_money.py', 'מתג עצירה שלא חוסם'),
    ('replayvenue.py', "            if q_ > 0: eat = min(q_, v); o['queue'] = q_ - eat; v -= eat", "            pass", 'test_v006_exec.py', 'replay שממלא בלי תור'),
    ('aisuper.py', "        return self.spent() + worst <= cap + 1e-9, round(worst, 4), cap", "        return True, round(worst, 4), cap", 'test_v006_ai.py', 'המפקח בלי תקרת עלות'),
    ('loop.py', "                if F['ramp'] <= 0:\n                    v['verdict_l3'] = 'מועמד לקידום'", "                if False:\n                    v['verdict_l3'] = 'מועמד לקידום'", 'test_v006_loop.py', 'L4 שמקדם בין תאריכי ההערכה'),
    # V0.07: the supervisor's tools
    ('aisuper.py', "                why = _valid(b.name, getattr(b, 'input', None))", "                why = None", 'test_v007_aitools.py', 'כלי של המפקח רץ על קלט שלא נבדק'),
    # V0.10: both guards (the second, "not tool_use", alone kept a refused turn from its tools, so breaking only the first changed nothing)
    ('aisuper.py', "            if sr in ('refusal', 'max_tokens'): return msg, used, None            # _parse reports it; no tool of this turn runs\n            if sr == 'pause_turn': msgs.append({'role': 'assistant', 'content': msg.content}); continue\n            calls = [b for b in (getattr(msg, 'content', None) or []) if getattr(b, 'type', None) == 'tool_use']\n            if sr != 'tool_use' or not calls: return msg, used, None", "            if sr == 'max_tokens': return msg, used, None\n            if sr == 'pause_turn': msgs.append({'role': 'assistant', 'content': msg.content}); continue\n            calls = [b for b in (getattr(msg, 'content', None) or []) if getattr(b, 'type', None) == 'tool_use']\n            if not calls: return msg, used, None", 'test_v007_aitools.py', 'כלי רץ בתור שסורב'),
    ('aisuper.py', "            if not b_ok: return None, used, f'התקרה החודשית ({cap:g}$) עצרה את הסבב {r + 1} (הוצאו {self.spent():.2f}$)'", "            pass", 'test_v007_aitools.py', 'סבבי כלים בלי בדיקת התקרה'),
    ('engine.py', "json.loads(scrub(json.dumps(out,ensure_ascii=False,default=str))) if EN('privacy')=='off' else scrub_ai('tool_'+name,out,", "json.loads(json.dumps(out,ensure_ascii=False,default=str)) if True else scrub_ai('tool_'+name,out,", 'test_v007_aitools.py', 'תוצאת כלי בלי ניקוי מפתחות'),
    # V0.08: what the 13.12 start showed
    ('upgrade.py', "    return k[0] == 1 or (k[0] == 0 and len(k) > 1 and k <= vkey(LAST_OLD))", "    return True", 'test_v008_safety.py', 'התקנה מסדרה אחרת נחשבת לסדרה הזו'),
    ('upgrade.py', "    try: cands += deep_scan(deep_roots, skip=(me,)) if deep_roots else []", "    try: cands += []", 'test_v008_safety.py', 'חיפוש התקנות רק רמה אחת למטה'),
    ('upgrade.py', "    return dict(auto=not why, src=best['folder'],", "    return dict(auto=True, src=best['folder'],", 'test_v008_safety.py', 'המשך לבד מתיקייה רדומה או מסדרה אחרת'),
    ('upgrade.py', "    twins = [d for d in L if d.get('running') and mine & set((d.get('key_fp') or {}).values())]", "    twins = []", 'test_v008_safety.py', 'בוט נוסף על אותו חשבון לא מזוהה'),
    ('livebot.py', "        if hold_s > 0 and self.clock() - max(self._boot, self._twin_after) < hold_s:", "        if False:", 'test_v008_safety.py', 'פקודה לא מוכרת מבוטלת מיד אחרי הפעלה'),
    ('livebot.py', "            if self._old_fill_unsupported(rec, delta, old_):", "            if False:", 'test_v008_safety.py', 'מילוי ישן שהיתרה לא מכילה נרשם כמנה'),
    ('livebot.py', "            f.update(kind='פער פתיחה', gap_h=round((float(t) - ref_t) / 3600., 1))", "            pass", 'test_v008_safety.py', 'פער פתיחה נרשם כמשיכה'),
    ('livebot.py', "        if ev_ in ('ignored', 'proven') and self.safe('post_only_keep_verdict', True):", "        if False:", 'test_v008_safety.py', 'בדיקת סוגי פקודות מחזירה post-only שלא נאכף'),
    ('lineage.py', "        if live_ok or not LIVE_RE.match(rel): safe_(union_csv, home, src, rel, key, rep)", "        safe_(union_csv, home, src, rel, key, rep)", 'test_v008_safety.py', 'קובצי חשבון אמיתי ממוזגים מחשבון אחר'),
    # V0.09: the harvest after a long fall
    ('livebot.py', "            px_lv = float(q['ask'])", "            pass", 'test_v008_safety.py', 'רמת קציר מעל המחיר בגודל לפי הרמה (מתחת למינימום)'),
    ('livebot.py', "        elif self.safe('hv_test_gate', True) and (tn_ := self._hv_test_now()) and tn_.get('passed') is False:", "        elif False:", 'test_v008_safety.py', 'קציר קונה כשהמבחן שלו נכשל'),
    ('livebot.py', "        if self.clock() - float(h['blocked_since']) < wait_h * 3600 or free < .5: return None", "        return None", 'test_v008_safety.py', 'הכסף של קציר תקוע לא חוזר לליבה'),
    ('lineage.py', "                    out += ins; added += len(ins); tail *= k2; b[1] = round(float(b[1]) * k2, 6)", "                    out += ins; added += len(ins)", 'test_v008_safety.py', 'מילוי פער בלי לשמור על התשואה ביום התפר'),
    # V0.10: the request's body cannot skip the governance or the approval; a due harvest request that fails for a reason that clears by itself is retried
    ('engine.py', "if b.get('mode')=='real' and gov_delay_on() and ((bot", "if b.get('mode')=='real' and gov_delay_on() and not b.get('_gov') and ((bot", 'test_v006_research.py', 'קציר: _gov בגוף הבקשה מדלג על 24 השעות'),
    ('engine.py', "confirm=b.get('confirm'),max_loss_pct=b.get('max_loss_pct'),shadow_budget", "confirm=CNSN.CLICK if b.get('_gov') else b.get('confirm'),max_loss_pct=b.get('max_loss_pct'),shadow_budget", 'test_v006_research.py', 'קציר: _gov בגוף הבקשה עובר כאישור בלחיצה'),
    ('engine.py', "if bool(b.get('on')) and gov_delay_on():", "if bool(b.get('on')) and gov_delay_on() and not b.get('_gov'):", 'test_v006_research.py', 'סמכות AI: _gov בגוף הבקשה מדלג על 24 השעות'),
    ('livebot.py', "HV_CLEARS = frozenset(('no_room', 'no_free', 'below_min'))", "HV_CLEARS = frozenset()", 'test_v006_research.py', 'בקשת קציר שהגיע זמנה נכשלת מיד על סיבה שעוברת מעצמה'),
    ('engine.py', "                if again_ and t_<until_:", "                if again_:", 'test_v006_research.py', 'בקשת קציר מנוסה שוב בלי סוף (החלון לא נגמר)'),
    ('engine.py', "G_=_gov_load(); c_=G_['pending'].get(k_)", "G_=_gov_load(); c_=G_['pending'].setdefault(k_,dict(p_))", 'test_v006_research.py', 'ביטול בזמן הניסיון נדרס והבקשה חוזרת'),
    ('livebot.py', "            if rv_ > 0: res = min(res, max(b['USD']['total'] - b['USD']['hold'] - rv_, 0.))", "            pass", 'test_v81_live_harvest.py', 'קניית ליבה בין שתי פקודות נספרת על חשבון הדולרים השמורים לבקשה'),
    # V0.10 (the adversarial verifier, round 1): the request's own account, a cancel during the attempt, the reserve's switch, two sales at once
    ('engine.py', "        b_=ACCTS.get(n_) or (LVB if n_=='main' else None)", "        b_=ACCTS.get(n_) or LVB", 'test_v006_research.py', 'בקשת קציר של חשבון שהוסר מופעלת בחשבון הראשי'),
    ('engine.py', "                                cx_=gov_cancel('harvest_real:'+n_,'החשבון הוסר')", "                                cx_=dict(cancelled=False)", 'test_v006_research.py', 'הסרת חשבון משאירה את בקשת הקציר שלו ממתינה'),
    ('engine.py', "        try: ks_=[k_ for k_ in (_gov_load().get('pending') or {}) if str(k_).startswith('harvest_real:')]", "        try: ks_=[]", 'test_v006_research.py', 'עצירה כללית משאירה בקשה של חשבון שהוסר'),
    ('engine.py', "        if lk_ is not None and not _gov_same(k_,p_): return dict(ok=False,code='gone',error='הבקשה בוטלה בינתיים')", "        pass", 'test_v006_research.py', 'בקשה שבוטלה בזמן ההמתנה לנעילה מופעלת'),
    ('engine.py', "            if _gov_is(c_,p_):", "            if True:", 'test_v006_research.py', 'ביטול בזמן הניסיון משאיר את הקציר בכסף אמיתי'),
    ('engine.py', "        if sync and _gov_acct(kind): _hv_reserve_sync(_gov_acct(kind))", "        if sync: _hv_reserve_sync()", 'test_v006_research.py', 'מכירת חירום ממתינה לנעילה של חשבון אחר (תקיעה)'),
    ('engine.py', "        if p0_ and (over is None or over(p0_)=='same'): return _gov_already(he,kind,p0_)", "        pass", 'test_v006_research.py', 'לחיצה שנייה על בקשה ממתינה עונה "לא בוצע" כשהבדיקה נכשלת לרגע'),
    ('engine.py', "    keep_=bool(ES('gov_keep_clock',True))", "    keep_=True", 'test_v006_research.py', 'המתג gov_keep_clock לא מחזיר את V0.09'),
    ('engine.py', "    if pre is not None and ES('gov_pre_check',True):", "    if pre is not None:", 'test_v006_research.py', 'המתג gov_pre_check לא מחזיר את V0.09'),
    ('livebot.py', "        if not r or not self._hv_new_ladder(h) or not self.safe('hv_reserve', True): return 0.", "        if not r or not self._hv_new_ladder(h): return 0.", 'test_v006_research.py', 'המתג hv_reserve לא מבטל את שמירת הדולרים'),
    ('livebot.py', "            if self.venue is None and self.safe('liq_off_refuse', True): return dict(ok=False, error=self.LIQ_OFF)", "            if self.venue is None: return dict(ok=False, error=self.LIQ_OFF)", 'test_v006_research.py', 'המתג liq_off_refuse לא מחזיר את V0.09'),
    ('livebot.py', "            if self.safe('risk_down_resize', True) and (self.dial() < was_[0]", "            if (self.dial() < was_[0]", 'test_v006_research.py', 'המתג risk_down_resize לא מחזיר את V0.09'),
    ('livebot.py', "            except (TypeError, ValueError): return dict(code='bad_budget'", "            except ZeroDivisionError: return dict(code='bad_budget'", 'test_v006_research.py', 'יתרה שאינה מספר עונה ValueError'),
    ('upgrade.py', "    return staged_on(home) and staged_continue_allowed()", "    return staged_continue_allowed()", 'test_v003_continue.py', 'המתג continuity.staged לא מחזיר את V0.09'),
    # V0.11 stage 0, B0 (what the V0.10 final verifier left open): V010-R1..R5
    ('engine.py', "r_=_gov_ai_apply(k_,p_) if ES('gov_ai_atomic',True) else AIB", "r_=AIB", 'test_v011_stage0.py', 'סמכות AI: ביטול בזמן ההפעלה עונה "בוטל" והסמכות מופעלת בכל זאת'),
    ('engine.py', "        _gov_ai_undo(was_)\n        return dict(ok=False,code='gone',undone=True", "        return dict(ok=False,code='gone',undone=True", 'test_v011_stage0.py', 'סמכות AI: ביטול מתוך ההפעלה משאיר את הסמכות פעילה'),
    ('livebot.py', "        if self.safe('hv_reserve_nolock', True) and self._hv_reserve_same(on, budget): return False", "        pass", 'test_v011_stage0.py', 'הדקה של המנוע ממתינה לנעילה של כל חשבון גם כשאין מה לשנות'),
    ('engine.py', " and (ES('gov_stop_ends',True) or not ES('gov_halt_warn_follows',True))", "", 'test_v011_stage0.py', 'אזהרת "המסחר עצור" על בקשת קציר גם כש-gov_stop_ends כבוי (והבקשה כן מופעלת)'),
    ('livebot.py', "                bv_ = self.hv_values_why(max_loss_pct, depth, shadow_budget)\n                if bv_: return dict(ok=False, **bv_)", "                pass", 'test_v011_stage0.py', 'קציר: תקרת הפסד או מספר רמות שאינם מספר עונים ValueError'),
    ('livebot.py', "        w_ = self.hv_values_why(max_loss_pct, depth)\n        return w_['error'] if w_ else None", "        return None", 'test_v011_stage0.py', 'קציר: בקשה של 24 שעות עם ערך שאינו מספר נכנסת לתור'),
    ('engine.py', "pre_check=bool(ES('gov_pre_check',True)) or not ES('gov_page_pre_check',True),", "", 'test_v011_stage0.py', 'הדף "חשבון אמיתי" בודק יתרה גם כש-gov_pre_check כבוי'),
    ('engine.py', " and cfgv('continuity','need_idx',True)", "", 'test_v011_stage0.py', 'המשך מתיקייה: אין מתג שמחזיר את V0.09 (התיקייה הראשונה)'),
    # V0.11 stage 0, B0 fix round: the AI apply's lock, its early check, its undo when a save fails; OverflowError; a refused harvest request changes nothing
    ('engine.py', "    with GOV_LK:\n        if not _gov_same(k_,p_): return dict(ok=False,code='gone',error='הבקשה בוטלה בינתיים')\n        was_=", "    if True:\n        if not _gov_same(k_,p_): return dict(ok=False,code='gone',error='הבקשה בוטלה בינתיים')\n        was_=", 'test_v011_stage0.py', 'סמכות AI: ההפעלה לא תחת נעילת הבקשות (ביטול באמצע עונה "בוטל" אחרי שהסמכות כבר הופעלה)'),
    ('engine.py', "        if not _gov_same(k_,p_): return dict(ok=False,code='gone',error='הבקשה בוטלה בינתיים')\n        was_=", "        was_=", 'test_v011_stage0.py', 'סמכות AI: בקשה שבוטלה לפני ההפעלה מופעלת לרגע ואז מבוטלת'),
    ('engine.py', "            _gov_ai_undo(was_); raise          # not recorded as applied", "            raise          # not recorded as applied", 'test_v011_stage0.py', 'סמכות AI: שמירת טבלת הבקשות נכשלה והסמכות נשארת פעילה עם "נכשל"'),
    ('engine.py', "            _gov_ai_undo(was_); raise          # set_authority's own save failed", "            raise          # set_authority's own save failed", 'test_v011_stage0.py', 'סמכות AI: השמירה של המוח נכשלה והסמכות נשארת פעילה בזיכרון עם "לא הופעל"'),
    ('livebot.py', "            except (TypeError, ValueError, OverflowError): return dict(code='bad_value', error=he_)", "            except (TypeError, ValueError): return dict(code='bad_value', error=he_)", 'test_v011_stage0.py', 'קציר: מספר גדול מדי (Infinity) עונה OverflowError ובקשה של 24 שעות איתו נכנסת לתור'),
    ('livebot.py', "            if snap_ is not None and not (r_ or {}).get('ok'): self._hv_unrefuse(snap_)", "            pass", 'test_v011_stage0.py', 'קציר: בקשה שנדחתה משאירה ערכים שנקראו לפני הדחייה (ומזומן הסולם גדל)'),
    ('livebot.py', "                if snap_ is not None: self._hv_unrefuse(snap_)\n                raise", "                raise", 'test_v011_stage0.py', 'קציר: בקשה שנזרקה בה שגיאה משאירה חצי מהערכים'),
    # V0.11 stage 0, B1 (S0-01, S0-10, S0-17)
    ('livebot.py', "        if self.safe('wal_place', True) and isinstance(self.venue, RealVenue) and not isinstance(self.venue, SimVenue):", "        if False:", 'test_v011_stage0.py', 'S0-01: הפקודה נשמרת בספרים רק בסוף הצעד (קריסה אחרי השליחה משאירה ביטקוין שהספרים לא מכירים)'),
    ('livebot.py', "                if side == 'buy' and not force and sleeve != 'liq':\n                    self.st['orders'].pop(cid, None)", "                if False:\n                    self.st['orders'].pop(cid, None)", 'test_v011_stage0.py', 'S0-01: קנייה נשלחת גם כשהספרים לא נשמרו לפני השליחה'),
    ('livebot.py', "                if not live_((h.get('buy') or {}).get('cid')): h['buy'] = dict(cid=cid,", "                if False: h['buy'] = dict(cid=cid,", 'test_v011_stage0.py', 'S0-01: אחרי הפעלה קניית הקציר של הריצה הקודמת מבוטלת ונשלחת מחדש במקום לחבור חזרה לסולם'),
    ('livebot.py', "        ks_ = ('cid', 'tp_cid', 'sl_cid') if self.safe('wal_place', True) else ('cid', 'tp_cid')", "        ks_ = ('cid', 'tp_cid')", 'test_v011_stage0.py', 'S0-01: החיבור אחרי הפעלה מבטל את העצירה של התנודה בבורסה'),
    ('livebot.py', "            try: self._orphan_scan(arch)                 # V0.11 (S0-01): own fills the books never saw", "            try: pass", 'test_v011_stage0.py', 'S0-01: מילוי של פקודת הבוט שלא נשמר לפני העצירה לא נרשם לעולם'),
    ('livebot.py', "        if not ok or abs(gap_ - S) > tol:", "        if not ok:", 'test_v011_stage0.py', 'S0-01: מילוי יתום נרשם גם כשהיתרה בבורסה מראה משהו אחר'),
    ('livebot.py', "        elif s == 'test' and rec.get('verify') and self.safe('verify_books', True):", "        elif False:", 'test_v011_stage0.py', 'S0-01: הביטקוין של פקודות אימות הביצוע לא בשום ספר'),
    ('livebot.py', "            jq_ = self._jr_take(rec, delta)", "            jq_ = None", 'test_v011_stage0.py', 'S0-01: מילוי שכבר נכתב ביומן לפני קריסה נכתב בו פעם שנייה'),
    ('livebot.py', "                held_ = self._lost_held(ch['sleeve'], skip=ch.get('lost_net'))", "                held_ = 0.", 'test_v011_stage0.py', 'S0-10: פקודה אבודה: המרדף קונה שוב מיד (שתי קניות להחלטה אחת)'),
    ('livebot.py', "        if delta > 1e-12 and self.safe('lost_hold', True) and (lh_ := self._lost_held('core')) > 1e-12:\n            # V0.11 (S0-10, safety.lost_hold)", '        if False:\n            # V0.11 (S0-10, safety.lost_hold)', 'test_v011_stage0.py', 'S0-10: יעד יומי חדש בזמן שקנייה של הליבה אבודה שולח את כל המהלך שוב'),
    ('livebot.py', "        if not no and self.safe('lost_hold', True) and any(r_.get('sleeve') == 'harvest' and self._lost_wait(r_) for r_ in self.st['orders'].values()):", "        if False:", 'test_v011_stage0.py', 'S0-10: הקציר קונה שוב מיד כשהקנייה הקודמת שלו אבודה'),
    ('livebot.py', "        return self._late_keep(cid)", "        return False", 'test_v011_stage0.py', 'S0-10: פקודה אבודה נמחקת מהספרים ביום השלישי, ומילוי מאוחר שלה לא נרשם'),
    ('livebot.py', "                    if fs: os.fsync(f_.fileno())", "                    pass", 'test_v011_stage0.py', 'S0-17: קובץ המצב מוחלף בלי fsync (הפסקת חשמל משאירה קובץ ריק)'),
    ('livebot.py', "        names = ['state.json'] + (['state.json.1', 'state.json.2'] if self._lsafe('state_gens', True) else [])", "        names = ['state.json']", 'test_v011_stage0.py', 'S0-17: קובץ מצב לא קריא נטען כחשבון ריק במקום מהעותק הקודם'),
    ('livebot.py', "        if seen and self._lsafe('state_unreadable_halt', True):", "        if False:", 'test_v011_stage0.py', 'S0-17: כשאף עותק לא קריא החשבון עולה ריק בשקט, בלי עצירה'),
    ('livebot.py', "            else: after_restore = os.path.exists(rp_) and os.path.getmtime(rp_) > mt_", "            else: after_restore = False", 'test_v011_stage0.py', 'S0-17: קובץ מצב בכסף אמיתי ישן מהשחזור עולה בכסף אמיתי'),
    ('upgrade.py', "    if not atomic: json.dump(obj, open(path, 'w', encoding='utf-8'), **kw); return", "    if True: json.dump(obj, open(path, 'w', encoding='utf-8'), **kw); return", 'test_v011_stage0.py', 'S0-17: כיבוי הכסף האמיתי אחרי העברה כותב את קובץ המצב במקום (כתיבה שנקטעה משאירה קובץ שבור)'),
    ('tools.py', "        for g_ in ((lp + '.1', lp + '.2') if at_ else ()):", "        for g_ in ():", 'test_v011_stage0.py', 'S0-17: שחזור משאיר את העותק הקודם של קובץ המצב בכסף אמיתי'),
    # V0.11 stage 0, B1 fix round
    ('livebot.py', "                held_ = self._lost_held(ch['sleeve'], skip=ch.get('lost_net'))", "                held_ = self._lost_held(ch['sleeve'])", 'test_v011_stage0.py', 'S0-10: הקנייה האבודה מורדת פעמיים (פעם במרדף החדש של הליבה ופעם בהמתנה שלו): הליבה קונה פחות מהיעד'),
    ('livebot.py', "            if dn_: c['pending'] = True", "            if False: c['pending'] = True", 'test_v011_stage0.py', 'S0-10: כשההמתנה לקנייה אבודה נגמרת בלי שהיא נמצאה הליבה נשארת מתחת ליעד עד היעד היומי הבא'),
    ('livebot.py', "        if self.safe('lost_hold', True) and rec.get('sleeve') == 'core' and float(rec.get('filled') or 0.) > f0 + 1e-12: self.st['core']['pending'] = True", "        pass", 'test_v011_stage0.py', 'S0-10: מילוי מאוחר של קנייה אבודה של הליבה לא מחזיר אותה ליעד'),
    ('livebot.py', "            if isinstance(x_, dict): self._load_sw = {k: x_[k] for k in self.LOAD_SW if isinstance(x_.get(k), bool)}", "            if False: self._load_sw = {}", 'test_v011_stage0.py', 'S0-17: כיבוי state_unreadable_halt בדף הבטיחות לא חל בהפעלה (עצירה בכל זאת)'),
    ('livebot.py', "                try: self._load_sw_save()", "                try: pass", 'test_v011_stage0.py', 'S0-17: מתג הטעינה שנקבע בדף הבטיחות לא נשמר מחוץ לקובץ המצב'),
    ('livebot.py', "            if not isinstance(x_, dict) or 'mode' not in x_: self._bad_state.append(n_); continue", "            if not isinstance(x_, dict): self._bad_state.append(n_); continue", 'test_v011_stage0.py', "S0-17: קובץ מצב '{}' נטען כחשבון ריק במקום מהעותק הקודם"),
    ('livebot.py', "            if rid_ is not None and 'restore_seen' in x_: after_restore = rid_ != '' and x_.get('restore_seen') != rid_", "            if False: after_restore = False", 'test_v011_stage0.py', 'S0-17: הכיבוי אחרי שחזור לפי זמני קבצים (שעון שזז אחורה מכבה כסף אמיתי)'),
    ('livebot.py', "            if rid_ is not None: x_['restore_seen'] = rid_", "            pass", 'test_v011_stage0.py', 'S0-17: קובץ המצב לא זוכר את השחזור שכבר ראה (הכיבוי לפי זמני קבצים)'),
    ('livebot.py', "        if side == 'buy' and sleeve not in ('liq', 'test', 'manual') and self._gen_hold():", "        if False:", 'test_v011_stage0.py', 'S0-17: אחרי טעינה מעותק קודם מרדף שולח שוב קנייה לפני שהמילויים שלא בספרים נבדקו'),
    ('livebot.py', "            self.st['_ext_scan'] = 0; self._gen_hold_t = self._boot", "            self._gen_hold_t = self._boot", 'test_v011_stage0.py', 'S0-17: אחרי טעינה מעותק קודם הבדיקה של מילויים שלא בספרים מחכה לשעון של העותק'),
    ('livebot.py', "            elif q > 1e-12 and self.safe('lost_sell_book', True) and self._lost_sib(rec):", "            elif False:", 'test_v011_stage0.py', 'S0-10: מכירה כפולה של מנת קציר (אחת אבודה): המילוי השני לא נרשם והספרים מחזיקים ביטקוין שאין בבורסה'),
    ('livebot.py', "            if x_ < -1e-12 and sign < 0 and self.safe('lost_sell_book', True) and self._lost_sib(rec): self._sale_to_core(rec, -x_, px)", "            pass", 'test_v011_stage0.py', 'S0-10: מכירה כפולה של התנודה (אחת אבודה): המילוי מעבר למנה לא נרשם'),
    ('livebot.py', "                    if getattr(self, '_wal_note', None) != wk_: self._wal_note = wk_; self._event(", "                    if True: self._wal_note = wk_; self._event(", 'test_v011_stage0.py', 'S0-01: כשהספרים לא נשמרים כל ניסיון קנייה כותב עוד אירוע דילוג'),
    ('livebot.py', "            if vb_ and (any(h['kind'] in HALT_BLOCK for h in self._hard()) or getattr(self, '_halt_now', None) or self.clock() < float(getattr(self, '_exit_until', 0) or 0)):", "            if False:", 'test_v011_stage0.py', 'S0-01: אימות הביצוע שולח פקודות כשהחשבון עצור'),
    ('livebot.py', "self.st['bid'].get('state') == 'resting' and self.st['bid'].get('window') == rec['bid_window']", "False", 'test_v011_stage0.py', 'S0-01: קניית טווח שהוצבה מחדש לפני קריסה מבוטלת אחרי ההפעלה ומוצבת שוב'),
    ('tools.py', "        _wbytes(tgt, z.read(n), at_ and _sync_member(n))", "        _wbytes(tgt, z.read(n), at_)", 'test_v011_stage0.py', 'S0-17: שחזור עושה fsync לכל קובץ שהוא מחלץ (גיבוי מלא משוחזר לאט)'),    # V0.11 stage 0, B2 (S0-02, S0-07, S0-11)
    ('livebot.py', "(g_ := self._entry_gate('harvest', pauses=False, sync=False))", '(g_ := None)', 'test_v011_stage0.py', 'S0-02: הקציר לא עובר בשער הכניסה (מתג העצירה לא חוסם את הקניות שלו)'),
    ('livebot.py', "            if self.safe('prune_entry_halts', True) and self._prune_entry_halts(): self.save()     # V0.11 (S0-02)", '            pass', 'test_v011_stage0.py', 'S0-02: חסימת קניות שהסתיימה נשארת ברשימת העצירות לתמיד'),
    ('livebot.py', "        fe = next((h for h in self.st['halts'] if self._entry_fresh(h)), None)", "        fe = next((h for h in self.st['halts'] if h.get('entry_only')), None)", 'test_v011_stage0.py', 'S0-02: חסימת קניות שהסתיימה ממשיכה לחסום (השער לא בודק את 30 הדקות)'),
    ('livebot.py', "            if self.safe('expect_lift', False): self._expect_lift(r, wf)", '            pass', 'test_v011_stage0.py', 'S0-02: המתג expect_lift לא מסיר את עצירת רצפת הציפייה במצב stop'),
    ('livebot.py', "        ps_ = {k: v for k, v in self._pauses().items() if not (sf_ and k == 'daycap')}", '        ps_ = self._pauses()', 'test_v011_stage0.py', 'S0-07: ההשהיה של תקרת הפקודות היומית עוצרת מכירה של V7 ויציאות עד חצות'),
    ('livebot.py', "(self._sell_cap(int(self.cfg['max_orders_per_day'])) if sf_ else int(self.cfg['max_orders_per_day']))", "int(self.cfg['max_orders_per_day'])", 'test_v011_stage0.py', 'S0-07: תקרת הפקודות היומית דוחה מכירה שמורידה סיכון'),
    ('livebot.py', 'hc_ = self._sell_cap(hc_) if sf_ else hc_', 'hc_ = hc_', 'test_v011_stage0.py', 'S0-07: התקרה של הקציר דוחה את מכירת היעד של מנה חדשה'),
    ('livebot.py', '        return int(math.ceil(n * x)) if x > 0 else 10 ** 9', '        return 10 ** 9', 'test_v011_stage0.py', 'S0-07: מכירות בלי שום תקרה יומית (לולאה של מכירה שנדחית לא נעצרת)'),
    ('livebot.py', "        rep_ = ch_ is not None and ch_.get('day_n') == d", '        rep_ = False', 'test_v011_stage0.py', 'S0-07: כל תמחור מחדש של מרדף נספר ונדחה בתקרה היומית'),
    ('livebot.py', "        twe_ = kind == 'twin' and self.halt_mode() == 'warn' and self.safe('twin_entry_always', True)", '        twe_ = False', 'test_v011_stage0.py', 'S0-11: במצב אזהרה עותק נוסף של הבוט על החשבון הוא רק אזהרה (קניות כפולות)'),
    ('livebot.py', "        return not (h.get('kind') == 'twin' and h.get('entry_only') and self.safe('twin_entry_always', True))", '        return True', 'test_v011_stage0.py', 'S0-11: הצעד הבא הופך את חסימת העותק הנוסף לאזהרה'),
    ('livebot.py', '        elif twe_: self._twin_fresh(t)', '        elif False: pass', 'test_v011_stage0.py', 'S0-11: פקודה חדשה של העותק השני לא מחדשת את החסימה (היא נגמרת כשהוא עוד רץ)'),
    ('livebot.py', "        halted_ = any(h['kind'] == 'twin' and not (wm_ and h.get('entry_only')) for h in self.st['halts'])", "        halted_ = any(h['kind'] == 'twin' for h in self.st['halts'])", 'test_v011_stage0.py', 'S0-11: בזמן חסימת עותק נוסף פקודה ישנה של הבוט עצמו נלקחת לעותק השני ולא מבוטלת'),
    # V0.11 stage 0, B2 fix round (keep_sell_chases, manual_sell_free, daycap_sell_rejects; daycap_decisions and twin_entry_always fixed)
    ('livebot.py', "        kc_ = {k_: c_ for k_, c_ in self.st['chases'].items() if keep and self.safe('keep_sell_chases', True) and keep(dict(side=c_.get('side'), sleeve=c_.get('sleeve'), chase=k_))}", '        kc_ = {}', 'test_v011_stage0.py', 'B2x: חסימת קניות מוחקת את המרדף של מכירה (המכירה נשארת יתומה ומכירה כפולה נדחית שוב ושוב)'),
    ('livebot.py', "        if any(c_.get('sleeve') == 'core' for k_, c_ in self.st['chases'].items() if k_ not in kc_) and self.safe('core_retry', True):", "        if any(c_.get('sleeve') == 'core' for c_ in self.st['chases'].values()) and self.safe('core_retry', True):", 'test_v011_stage0.py', 'B2x: מכירה של הליבה שנשארה במרדף נשאלת שוב (מבוטלת ומתחילה את ההמתנה מחדש)'),
    ('livebot.py', "                if side == 'buy' and fh_ is not None:", '                if fh_ is not None:', 'test_v011_stage0.py', 'B2x: מכירה ידנית מהדף נחסמת בזמן חסימת קניות'),
    ('livebot.py', "                fh_ = next((h for h in hb_ if self._entry_fresh(h)), None)", '                fh_ = next(iter(hb_), None)', 'test_v011_stage0.py', 'B2x: חסימת קניות שהסתיימה (בלי ניקוי הרשימה) חוסמת קנייה ידנית עד "המשך מסחר"'),
    ('livebot.py', "            if int(rs_.get(sc_) or 0) >= n_:", '            if False:', 'test_v011_stage0.py', 'B2x: לולאה של מכירות שנדחות רצה עד 90 ביום (V0.10: 30), עם הודעה על כל דחייה'),
    ('livebot.py', "            rs_ = self._rej_sells(d); sc_ = 'harvest' if sleeve == 'harvest' else 'main'", "            rs_ = self._rej_sells(d); sc_ = 'main'", 'test_v011_stage0.py', 'B2x: דחיות של מכירות במסלולים אחרים חוסמות את מכירות היעד של הקציר'),
    ('livebot.py', "        if rj_ and not force:", '        if rj_:', 'test_v011_stage0.py', 'B2x: מכירה כפויה (עצירה, יציאה דחופה) נחסמת אחרי 30 דחיות'),
    ('livebot.py', "                if self.safe('daycap_decisions', True): ch.pop('day_n', None)       # V0.11 (B2 fix round): the re-send after a refusal counts (and meets the cap), as in V0.10", '                pass', 'test_v011_stage0.py', 'B2x: שליחה מחדש אחרי דחיית post-only לא נספרת (בלי מתג העצירה אין לה גבול)'),
    ('livebot.py', "                if self.safe('daycap_decisions', True): ch.pop('day_n', None)       # V0.11 (B2 fix round): likewise", '                pass', 'test_v011_stage0.py', 'B2x: שליחה מחדש אחרי שהבורסה דחתה פקודה של מרדף לא נספרת בתקרה היומית'),
    ('livebot.py', "        twe_ = self.safe('twin_entry_always', True); wm_ = twe_ and self.halt_mode() == 'warn'", "        twe_ = self.safe('twin_entry_always', True); wm_ = twe_", 'test_v011_stage0.py', 'B2x: במצב entry פקודה של העותק השני שנשלחה כשהעותק הזה היה כבוי מבוטלת כישנה'),
    ('livebot.py', "        elif twe_ and nw_ and self.halt_mode() == 'stop' and any(h['kind'] == 'twin' and h.get('entry_only') for h in self.st['halts']): self.halt('twin', why)      # V0.11 (S0-11 fix round)", '        elif False: pass', 'test_v011_stage0.py', 'B2x: במצב stop פקודה חדשה של העותק השני רק מחדשת חסימת קניות ישנה (לא עוצרת)'),
    ('livebot.py', "                if ex_ is not None: self.st['halts'] = [h for h in self.st['halts'] if h is not ex_]", '                pass', 'test_v011_stage0.py', 'B2x: במצב stop חסימת קניות של עותק נוסף לא הופכת לעצירה'),
    ('livebot.py', "        nw_ = bool(t) and t > self._twin_after + float(self.safe('twin_slack_s', 120) or 0)", '        nw_ = True', 'test_v011_stage0.py', 'B2x: במצב stop פקודה ישנה של הבוט עצמו (מלפני ההפעלה) עוצרת את כל המסחר'),
    # V0.11 stage 0, B3 (S0-03, S0-04, S0-08)
    ('livebot.py', "                    if self.safe('manual_reset', True): self._manual_restart(mode, b['BTC']['total'])      # V0.11 (S0-03)", '                    pass', 'test_v011_stage0.py', 'S0-03: אחרי החלפת מצב הביטקוין הידני שלך נספר פעמיים (בליבה ובמנה הידנית)'),
    ('livebot.py', "        if mode == 'shadow': src = self.st.setdefault('manual_live', dict(self.st.get('manual') or {}))", "        if mode == 'shadow': src = {}", 'test_v011_stage0.py', 'S0-03: כסף אמיתי -> הצללה -> כסף אמיתי: המנה הידנית שלך הופכת לביטקוין של הליבה'),
    ('livebot.py', "                if self.safe('manual_reset', True): self._manual_after_liq(b)          # V0.11 (S0-03): the manual lot and the lab's lots too", '                pass', 'test_v011_stage0.py', 'S0-03: אחרי "מכור הכול" המנה הידנית נשארת בספרים כשבבורסה 0'),
    ('livebot.py', "m0_ = self.st.get('manual') or {}; lot = float(min(ext_, tot_))", "m0_ = self.st.get('manual') or {}; lot = 0.", 'test_v011_stage0.py', 'S0-03: אחרי מכירת חירום הביטקוין שמוחזק לפקודת מכירה מהאתר לא בשום ספר'),
    ('livebot.py', '        if force: return qty\n', '        if False: return qty\n', 'test_v011_stage0.py', 'S0-04: מכירה מאולצת (עצירה, יציאה דחופה) נחתכת בתקרת הפקודה'),
    ('livebot.py', '        q_ = max(qc, min(qmin, qty))', '        q_ = qc', 'test_v011_stage0.py', 'S0-04: תקרת פקודה מתחת למינימום דוחה כל מכירה, גם של V7 ושל יעד הקציר'),
    ('livebot.py', '                if mn_ and mo_ < mn_ * 1.02 - 1e-6:', '                if False:', 'test_v011_stage0.py', 'S0-04: ההגדרות מקבלות תקרת פקודה מתחת למינימום של הבורסה'),
    ('livebot.py', "self._cap_same(float(rec['qty']), qk_, price,", "self._cap_same(float(rec['qty']), qty, price,", 'test_v011_stage0.py', 'S0-04: תקרת פקודה שחותכת את קניית הקציר מבטלת ושולחת אותה מחדש כל צעד שני'),
    ('livebot.py', "        if not lim.ok(qty, price) and self.safe('fit_min', True):", '        if False:', 'test_v011_stage0.py', 'S0-08: קציר שהמנה שלו מתחת למינימום במחיר הקנייה נרשם כ"מתחת למינימום" בכל צעד, לא כ"אין מזומן"'),
    ('livebot.py', "                fm_ = self.safe('fit_min', True)\n", '                fm_ = False\n', 'test_v011_stage0.py', 'S0-08: החלוקה לפי עומק חותכת פקודה לחלק מתחת למינימום של הבורסה'),
    ('livebot.py', "            if 0 < tgt * eq < mn_ * 1.02 and L.get('lot', 0.) * q['mid'] < mn_: self._dormant('lab', tgt * eq, mn_)", "            if 0 < tgt * eq < mn_ * 1.02 and L.get('lot', 0.) * q['mid'] < mn_: pass", 'test_v011_stage0.py', 'S0-08: כלל מעבדה קטן מהמינימום לא סוחר ולא אומר דבר'),
    ('livebot.py', "        elif side == 'buy': self._dormant_clear(sleeve)    # V0.11 (S0-08): the sleeve buys again (its dormant record goes)", '        elif False: pass', 'test_v011_stage0.py', 'S0-08: מסלול שחזר לקנות נשאר מסומן רדום'),
    ('livebot.py', "                elif self.safe('bid_window_retry', True): self._bid_retry(b, w, lw0_, rec, qty, level, now)", '                elif False: pass', 'test_v011_stage0.py', 'S0-08: קניית טווח שנדחתה פעם אחת מאבדת את החלון של כל היום'),
    ('livebot.py', "                if wt_.get('w') == w and now < float(wt_.get('next') or 0) and self.safe('bid_window_retry', True): return      # V0.11 (S0-08): the next try comes later", '                pass', 'test_v011_stage0.py', 'S0-08: קניית טווח שנדחתה נשלחת שוב בכל צעד (דחיות שמפעילות את מתג העצירה)'),
    ('livebot.py', "        if n >= 3 or 'insufficient' in nl or small:", '        if small:', 'test_v011_stage0.py', 'S0-08: קניית טווח שנדחתה מנוסה שוב בלי סוף, גם כשחסר כסף'),
    # V0.11 stage 0, B3 fix round (the adversarial verifier's findings)
    ('livebot.py', "                    if not same_: return dict(ok=False, error=f'", "                    if True: return dict(ok=False, error=f'", 'test_v011_stage0.py', 'S0-04: מינימום שעלה אחרי שהתקרה נשמרה חוסם כל שמירה מהדף, גם הורדת חשיפה'),
    ('livebot.py', '        if want <= 0: return False\n', '', 'test_v011_stage0.py', 'S0-04: תקרה של פחות מיחידת כמות מחלקת באפס בקניית הקציר שממתינה'),
    ('livebot.py', "        if q_ < qty and round(qty - q_, lim.bp) < qmin: return qty", '        if False: return qty', 'test_v011_stage0.py', 'S0-04: מכירה שנחתכת בתקרה משאירה שארית קטנה מהמינימום שאי אפשר למכור'),
    ('livebot.py', "                    elif mode == 'live': self.st.pop('manual_live', None)", '                    elif False: pass', 'test_v011_stage0.py', 'S0-03: מנה ידנית ישנה מהצללה קודמת חוזרת בהפעלה מאוחרת וביטקוין של הליבה נרשם שוב כשלך'),
    ('livebot.py', "            try: self._dormant_sweep(ran_)", '            try: pass', 'test_v011_stage0.py', 'S0-08: מסלול שהפסיק לנסות לקנות נשאר רדום בדף לתמיד'),
    ('livebot.py', "            if self.safe('fit_min', True): self.st.pop('dormant', None)", '            if False: pass', 'test_v011_stage0.py', 'S0-08: רשומת רדום של המצב הקודם נשארת אחרי החלפת מצב'),
    ('livebot.py', "            if nc not in HV_DORMANT_END: self._dormant_keep('harvest')", '            pass', 'test_v011_stage0.py', 'S0-08: רשומת הרדום של הקציר נמחקת ביום של שער סגור או עצירה ומהבהבת בדף'),
    ('livebot.py', "            if self.safe('fit_min', True): self._dormant_clear('harvest')      # B3 fix round: its cash went", '            pass  #', 'test_v011_stage0.py', 'S0-08: קציר שהמזומן שלו שוחרר לליבה נשאר רדום בדף'),
    ('livebot.py', "            if self.safe('fit_min', True): self._dormant_clear('harvest')      # B3 fix round: released", '            pass  #', 'test_v011_stage0.py', 'S0-08: אחרי שחרור לפי התקציב (hv_release_v2 כבוי) הקציר נשאר רדום בדף'),
    ('livebot.py', "self.log('live harvest', traceback.format_exc()[-600:]); ran_.discard('harvest'); self._ctl_exc('harvest', e_)", "self.log('live harvest', traceback.format_exc()[-600:]); self._ctl_exc('harvest', e_)", 'test_v011_stage0.py', 'S0-08: צעד של הקציר שנכשל מוחק את רשומת הרדום שלו'),
    ('livebot.py', "        if (S_.get(sleeve) or o_.get('day')) != d_:", "        if o_.get('day') != d_:", 'test_v011_stage0.py', 'S0-08: רשומת רדום שנמחקת וחוזרת באותו יום כותבת הודעה שנייה'),
    ('livebot.py', "            if self._nbc_on(): h['no_buy_code'] = 'pause_'", "            if self.safe('hv_release_v2', True): h['no_buy_code'] = 'pause_'", 'test_v011_stage0.py', 'S0-08: בהשהיה הקציר משאיר את קוד הסיבה הקודמת (hv_release_v2 כבוי)'),
    # V0.11 stage 0, B4 (S0-05, S0-06, S0-09, S0-12)
    ('livebot.py', "            paused = h.get('mode') != 'real'; failing = not paused and self.st.get('mode') == 'live' and self._hv_lasting(code_)", "            paused = h.get('mode') != 'real'; failing = not paused and 'R3' in str(h.get('no_buy') or '')", 'test_v011_stage0.py', 'S0-05: קציר שתקרת ההפסד עוצרת אותו לא מחזיר את המזומן לליבה (רק הודעה עם R3 משחררת)'),
    ('livebot.py', '            r = self.hv_release_cash(free, save=False)          # the cash itself moves (once); the budget never under what the open lots cost', '            r = self.set_harvest(budget=new_b)', 'test_v011_stage0.py', 'S0-05: שחרור הקציר משאיר את הרווח מאחור ו"מחזיר" אותו שוב כל שעה'),
    ('livebot.py', "            R['budget_in'] = round(max(bi - free, min(cost_, bi), 0.), 2); h['budget'] = R['budget_in']", "            R['budget_in'] = round(max(bi - free, 0.), 2); h['budget'] = R['budget_in']", 'test_v011_stage0.py', 'S0-05: אחרי שחרור התקציב יורד מתחת לעלות המנות הפתוחות (תקרת ההפסד שלהן מאבדת משמעות)'),
    ('livebot.py', "        if not R or (h.get('mode') not in ('real', 'paused') and not (v2_ and R.get('lots'))): h.pop('blocked_since', None); return None", "        if not R or h.get('mode') not in ('real', 'paused'): h.pop('blocked_since', None); return None", 'test_v011_stage0.py', 'S0-05: קציר בצל עם מנות אמיתיות לא מחזיר את המזומן האמיתי שלו'),
    ('livebot.py', "        if not code or code in HV_TRANSIENT or str(code).startswith('pause_') or code == 'hv_all_lots': return False", '        if not code: return False', 'test_v011_stage0.py', 'S0-05: סיבה שעוברת לבד (השהיה, דחייה של 10 דקות, סולם מלא) משחררת את הכסף של הקציר'),
    ('livebot.py', "            if self._nbc_on(): h['no_buy_code'] = 'pause_' + str(next(iter(self._pauses())))", '            pass', 'test_v011_stage0.py', 'S0-05: השהיה אחרי סיבה שנמשכת משאירה את הקוד הישן, והכסף משתחרר בזמן השהיה'),
    ('livebot.py', "        if self.safe('one_free_usd', True): res += self._unbooked_buys()", '        pass', 'test_v011_stage0.py', 'S0-06: אחרי קניית קציר המסלולים האחרים רואים את הדולרים שלה כפנויים (דחיות בבורסה)'),
    ('livebot.py', "        pu_ = self.hv_pending_usd() if v2_ else 0.", "        pu_ = 0.", 'test_v011_stage0.py', 'S0-06: מילוי חלקי של קניית קציר נספר פעמיים בדולרים הפנויים'),
    ('livebot.py', "        if not R or (h.get('mode') not in ('real', 'paused') and not (v2_ and R.get('lots'))): return 0.", "        if not R or h.get('mode') not in ('real', 'paused'): return 0.", 'test_v011_stage0.py', 'S0-06: המזומן של קציר בצל עם מנות אמיתיות פנוי למסלולים האחרים'),
    ('livebot.py', "            if self.safe('usd_reconcile', True):\n                try: self._usd_drift(", '            if False:\n                try: self._usd_drift(', 'test_v011_stage0.py', 'S0-09: אין ספרי דולרים: דולרים שנעלמו בלי מילוי לא נראים'),
    ('livebot.py', '        return (booked - float(r)) / float(notional) <= tk * 1.25 + .0001', '        return True', 'test_v011_stage0.py', 'S0-09: משיכה קטנה בחלון של מילוי נרשמת כעמלה נסתרת של הבורסה'),
    ('livebot.py', "        if abs(cb) > tb and (n <= 3 or (n <= 240 and self._unresolved())): self.st['usd_carry'] = dict(u=round(cu, 6), b=round(cb, 10), n=n, k=k_); return", '        pass', 'test_v011_stage0.py', 'S0-09: מילוי שהיתרה ראתה לפני קריאת הפקודות מפעיל אזהרת פער דולרים שקרית'),
    ('livebot.py', '(n <= 3 or (n <= 240 and self._unresolved()))', '(n <= 3)', 'test_v011_stage0.py', 'S0-09: חלון שממתין לפקודה שהתוצאה שלה לא ידועה נספר כפער דולרים אחרי 3 חלונות (אזהרה שקרית)'),
    ('livebot.py', "            if abs(ud_) > max(.25, .002 * float(self.equity(q, b) or 0.)) and self.st.get('_usd_drift_day') != d:", '            if False:', 'test_v011_stage0.py', 'S0-09: פער בדולרים בין הבורסה לספרים בלי אזהרה'),
    # V0.11 stage 0, B4 fix round (the adversarial verifier's findings)
    ('livebot.py', "        if booked: pu_ = min(pu_, 0.)", "        if False: pu_ = min(pu_, 0.)", 'test_v011_stage0.py', 'B4x: שחרור או הקטנה של הקציר לוקחים את הדולרים של מכירה שמולאה בחלקה (המזומן מתחת ל-0, עצירה שקרית)'),
    ('livebot.py', "cut_max = self.hv_reserved(booked=True) if fx_ else", "cut_max = self.hv_reserved() if fx_ else", 'test_v011_stage0.py', 'B4x: הקטנת תקציב ידנית בזמן מכירה שמולאה בחלקה מורידה את המזומן של הקציר מתחת ל-0'),
    ('livebot.py', "        free = self.hv_reserved(booked=True)          # B4 fix round", "        free = self.hv_reserved()          # B4 fix round", 'test_v011_stage0.py', 'B4x: השחרור דרך התקציב (hv_release_v2 כבוי) נדחה או לוקח את הדולרים של מכירה שמולאה בחלקה'),
    ('livebot.py', "            fr_ = self.hv_reserved(booked=True); free = fr_ if", "            fr_ = self.hv_reserved(); free = fr_ if", 'test_v011_stage0.py', 'B4x: hv_release_cash מעביר לליבה את הדולרים של מכירה שמולאה בחלקה (המזומן מתחת ל-0)'),
    ('livebot.py', "            if abs(po_) >= 1e-9: R['paid_out'] = round(float(R.get('paid_out') or 0.) + po_, 6)", "            pass", 'test_v011_stage0.py', 'B4x: שחרור של קציר ברווח נרשם כהפסד (הרווח שיצא לליבה לא נרשם כתשלום)'),
    ('livebot.py', " + (float(D.get('paid_out') or 0.) if real else 0.), 4),", ", 4),", 'test_v011_stage0.py', 'B4x: התוצאה של הקציר בדף יורדת ברווח ששוחרר לליבה'),
    ('engine.py', "budget_in=float(R_.get('budget_in') or 0)-float(R_.get('paid_out') or 0))", "budget_in=float(R_.get('budget_in') or 0))", 'test_v011_stage0.py', 'B4x: המעטפת רושמת את הרווח ששוחרר לליבה כהפסד יומי וכירידה מהשיא (ומשהה את הקציר)'),
    ('loop.py', "            val += float(R_.get('paid_out') or 0)          # V0.11 (B4 fix round)", "            pass          # V0.11 (B4 fix round)", 'test_v011_stage0.py', 'B4x: הסולם של הלולאה רואה קציר ששחרר רווח כשווה פחות ממה שהוכנס'),
    ('authority.py', "    try: return b.hv_reserved(booked=True)", "    try: return b.hv_reserved()", 'test_v011_stage0.py', 'B4x: הדחייה של הסמכות מעבירה לליבה את הדולרים של מכירה שמולאה בחלקה'),
    ('livebot.py', "        n = int(c.get('n') or 0) + (0 if (c and c.get('k') == k_) else 1)", "        n = int(c.get('n') or 0) + 1", 'test_v011_stage0.py', 'B4x: חלון שממתין נספר בצעדים ולא בקריאות יתרה (אזהרת פער דולרים שקרית אחרי כ-40 שניות)'),
    ('livebot.py', "            dv = ((r if ci_ is None else ci_) - tw['value'] / tw['capital']) * 100", "            dv = (r - tw['value'] / tw['capital']) * 100", 'test_v011_stage0.py', 'S0-12: הרווח של הקציר מוצג כפער ביצוע מול התאום על נייר'),
    ('livebot.py', "        return float(I['v']) if I.get('on') else None\n", "        return float(I['v']) if I.get('on') and self._outside_v7(mid) else None\n", 'test_v011_stage0.py', 'S0-12: כשהכסף של הקציר יוצא, הפער קופץ בתוצאה של הקציר (מעבר חזרה לכל החשבון)'),
    ('livebot.py', "            fl_ = self.st['core_idx'].setdefault('fills', []); fl_.append(", '            fl_ = []; fl_.append(', 'test_v011_stage0.py', 'S0-12: עלות של מילוי של הליבה לא נכנסת למדד שלה'),
    ('livebot.py', '        elif r is not None and self._outside_v7(mid): I.update(on=True, v=float(r), since=self.clock())', '        elif r is not None: I.update(on=True, v=float(r), since=self.clock())', 'test_v011_stage0.py', 'S0-12: בלי כסף מחוץ ל-V7 הפער לא זהה ל-V0.10'),
    # V0.11 stage 0, B5 (S0-13, S0-14, S0-15, S0-16)
    ('engine.py', "        if fc_:\n            dq_=dict(t=dt.datetime.now(dt.timezone.utc).isoformat()[:19],blocked=[dict(k='dq_error'", "        if False:\n            dq_=dict(t=dt.datetime.now(dt.timezone.utc).isoformat()[:19],blocked=[dict(k='dq_error'", 'test_v011_stage0.py', 'S0-13: בדיקת איכות הנתונים שנכשלה נעלמת מהתוכנית (המבצע קונה כאילו הכול תקין)'),
    ('engine.py', "accounts={n_:RSK.clamp_decision(dict(block_entries=True,why=w_))", "accounts={n_:RSK.clamp_decision(dict(block_entries=False,why=w_))", 'test_v011_stage0.py', 'S0-13: רשות סיכון שנכשלה לא חוסמת כניסות'),
    ('engine.py', "ev=part_('funding',lambda: int(funding_counts().get(y_,0)))", "ev=int(funding_counts().get(y_,0))", 'test_v011_stage0.py', 'S0-13: מונה המימון שנכשל מפיל את כל בדיקת איכות הנתונים (והשהיית הנר הישן איתה)'),
    ('engine.py', "    if not ES('onchain_hold_failsafe',True): return oc_hold_v006(name,oc_,tg_,dday,now)", "    return oc_hold_v006(name,oc_,tg_,dday,now)", 'test_v011_stage0.py', 'S0-14: קובץ ההחזקה נעול: הליבה מקבלת את היעד המופחת ומוכרת הכול'),
    ('engine.py', "        if ok_: H_['_alert_day']=day_; _och_write(H_)", "        H_['_alert_day']=day_; _och_write(H_)", 'test_v011_stage0.py', 'S0-14: כותבים על קובץ החזקה שלא נקרא, והתוכנית הבאה משחררת את היעד המופחת'),
    ('engine.py', "        if kd_ is not None and kd_>hd_+1:", "        if False:", 'test_v011_stage0.py', 'S0-14: קובץ החזקה שלא נקרא מקפיא את הליבה לתמיד'),
    ('engine.py', "P_['lessons']='failed'; lp=x28_lessons_failed(tb_.strip().splitlines()[-1]);", "P_['lessons']='failed'; lp={};", 'test_v011_stage0.py', 'S0-15: חלק הלקחים שנכשל נעלם מהתוכנית (אין חסימה)'),
    ('engine.py', "            if ex_ is not None and (mx_<=0 or age_<mx_):", "            if ex_ is not None:", 'test_v011_stage0.py', 'S0-15: לקחים ישנים מהזיכרון בלי הגבלת גיל אחרי בנייה שנכשלה'),
    ('livebot.py', "else ('clock', 'dq_error') if self.safe('plan_parts_gate', True) else ('clock',)\n", "else ('clock',)\n", 'test_v011_stage0.py', 'S0-13: בדיקת איכות נתונים שנכשלה עוצרת גם את המכירות של V7'),
    ('livebot.py', "        except Exception as e: return self._lessons_error(sleeve, f'החלק של הלקחים בתוכנית לא נקרא ({type(e).__name__})')", "        except Exception as e: return None", 'test_v011_stage0.py', 'S0-15: חלק לקחים שהמבצע לא קורא מתיר כניסה'),
    ('livebot.py', "                if pg_ and sleeve != 'core': u = 0.; notes.append(f'מקצה: התקרה של", "                if False: u = 0.; notes.append(f'מקצה: התקרה של", 'test_v011_stage0.py', 'S0-15: תקרת מקצה שאינה מספר מתירה קנייה בגודל מלא'),
    ('lessons.py', "            s = {}; self.load_error = f'{type(e).__name__}: {e}'[:200]", "            s = {}", 'test_v011_stage0.py', 'S0-15: קובץ לקחים שלא נקרא נטען כ"אין לקחים" בשקט'),
    ('livebot.py', "            if self.safe('guards_failclosed', True): self._guards_safe(q)      # V0.11 (S0-16)", "            if False: self._guards_safe(q)      # V0.11 (S0-16)", 'test_v011_stage0.py', 'S0-16: שגיאה בבדיקות הבטיחות עוצרת כל צעד בשקט (בלי שמירה ובלי דף)'),
    ('livebot.py', "        if n_ <= 0 or self._step_fails < n_: return", "        return", 'test_v011_stage0.py', 'S0-16: צעדים שנכשלים ברצף בלי הודעה ובלי סטטוס'),
    ('guardian.py', "            return self._exec_watch() if self.cfg.get('watch_executor', True) else None      # V0.11 (S0-16)", "            return None", 'test_v011_stage0.py', 'S0-16: השומר לא רואה מבצע תקוע כשהמנוע חי'),
    ('guardian.py', "        if t is None or st0 is None or t < st0: return None", "        if t is None: return None", 'test_v011_stage0.py', 'S0-16: השומר מבטל קניות אחרי כל הפעלה (חותמת מלפני ההפעלה)'),
    ('engine.py', "    elif SIMRT is None and ES('simrt_money_fail',True) and money_trades():", "    elif False:", 'test_v011_stage0.py', 'S0-16: תאום שלא נטען: הנר נחשב כמוחלט בלי תוכנית לכסף האמיתי'),
    # V0.11 stage 0, B5 fix round (the adversarial verifier's findings on S0-13..S0-16)
    ('engine.py', "        if dm_: return json.loads(json.dumps(OCHM['H'])),True", "        if False: return json.loads(json.dumps(OCHM['H'])),True", 'test_v011_stage0.py', 'S0-14: כתיבה של קובץ ההחזקה נכשלה והקובץ נקרא: היעד הישן שבקובץ חוזר והליבה קונה עליו'),
    ('engine.py', "    a_=_och_entry(H_.get(name)); bad_=a_ is None; a_=a_ or {}", "    a_=H_.get(name) or {}; bad_=False", 'test_v011_stage0.py', 'S0-14: רשומה במבנה שגוי בקובץ ההחזקה מפילה את התוכנית של החשבון'),
    ('engine.py', "                    try:      # B5 fix round: the copy in memory is checked too (an entry of the wrong shape raised here again: no plan for the account)\n                        a_=(_och_entry(OCHM['H'].get(LVB.name)) if isinstance(OCHM.get('H'),dict) else None) or {}\n                        tg_=float(a_['target']) if a_.get('target') is not None and (time.time()-float(a_.get('t') or 0))/86400.<=float(cfgv('data','onchain_hold_days',3)) else None\n                    except Exception: tg_=None", "                    a_=((OCHM.get('H') or {}).get(LVB.name) or {}) if isinstance(OCHM.get('H'),dict) else {}\n                    if a_.get('target') is not None and (time.time()-float(a_.get('t') or 0))/86400.<=float(cfgv('data','onchain_hold_days',3)): tg_=float(a_['target'])\n                    else: tg_=None", 'test_v011_stage0.py', 'S0-14: הגיבוי של ההחזקה נופל שוב על רשומה במבנה שגוי בזיכרון (אין תוכנית לחשבון)'),
    ('engine.py', "    if kept_ is not None:          # B5 fix round (S0-14)", "    if False:          # B5 fix round (S0-14)", 'test_v011_stage0.py', 'S0-14: כשהליבה שומרת את היעד שלה, יעד נמוך יותר של מוח ה-AI לא חל (הורדת סיכון מתעכבת ימים)'),
    ('engine.py', "    elif not rt_ and kept_ is not None:", "    elif False:", 'test_v011_stage0.py', 'S0-14: כשהליבה שומרת את היעד שלה, יעד נמוך יותר של האלוף לא חל'),
    ('engine.py', "        AIB.st['rt_hist']=h0_; AIB._rt_note(AIB.clock(),kept_)", "        pass", 'test_v011_stage0.py', 'S0-14: יעד גבוה של המוח שלא חל נרשם כיעד שבתוקף (מגבלת העלייה נמדדת ממנו)'),
    ('engine.py', "    if X28.get('parts') is not None: X28['parts']=None", "    pass", 'test_v011_stage0.py', 'S0-15: כיבוי failclosed_parts משאיר parts.lessons שנכשל, והמבצע ממשיך לחסום'),
    ('engine.py', "    if isinstance(X28.get('extra'),dict) and ((X28['extra'].get('lessons') or {}).get('failed')): X28.update(extra=None,extra_t=0.)", "    pass", 'test_v011_stage0.py', 'S0-15: כיבוי failclosed_parts משתמש שוב בחלק הלקחים הנעול השמור'),
    ('engine.py', "        return s_ if s_ is not None and (mx_<=0 or age_<mx_) else None", "        return s_", 'test_v011_stage0.py', 'S0-15: חותמת ישנה בכל גיל פותרת את רף היתרון של הלקחים'),
    ('lessons.py', "        if getattr(self, 'load_error', None): self._retry_load()", "        if False: self._retry_load()", 'test_v011_stage0.py', 'S0-15: קובץ לקחים שתוקן נשאר חסום עד הפעלה מחדש'),
    ('lessons.py', "        if getattr(self, 'load_error', None) and self.cfg.get('load_failclosed', True) and os.path.exists(self.path): return False", "        if False: return False", 'test_v011_stage0.py', 'S0-15: השמירה כותבת מצב ריק על קובץ לקחים שלא נקרא (הלקחים נעלמים אחרי הפעלה מחדש)'),
    ('livebot.py', "            sl_ = self._guards_sell_ok(q); self._guards_sells = sl_", "            sl_ = True; self._guards_sells = sl_", 'test_v011_stage0.py', 'S0-16: בדיקות הבטיחות נופלות לפני בדיקת המחיר ומכירה יוצאת במחיר רחוק מ-Bitstamp'),
    ('livebot.py', "                if px <= 0 or abs(float(q['mid']) / px - 1) * 100 > float(self.cfg['price_check_pct']): return False", "                pass", 'test_v011_stage0.py', 'S0-16: הבדיקה הנפרדת של מכירות לא בודקת את המחיר מול Bitstamp'),
    ('livebot.py', "                if 'guards' in self.st['pauses']:      # B5 fix round", "                if False:      # B5 fix round", 'test_v011_stage0.py', 'S0-16: כיבוי guards_failclosed בזמן ההשהיה משאיר אותה לתמיד (גם המכירות של V7 עצורות)'),
    # V0.11 stage 0, B6 (S0-18, S0-19, S0-20, S0-21)
    ('engine.py', "                if not old_now and ('v5' in PXD or not ES('pace_skip_pxd',True)): raise PaceSkip()", '                if not old_now: raise PaceSkip()', 'test_v011_stage0.py', 'S0-18: V5 שנכשל בנר הראשון של הכנה מפיל בנר הבא את שאר הנר (V6, V7 על נייר, ההיסטוריה והעבודות היומיות)'),
    ('engine.py', "        if ES('replay_follows_freeze',True) and FRZ('arena'):\n            h_=None", '        if False:\n            h_=None', 'test_v011_stage0.py', 'S0-19: מכונת הזמן מריצה את הזירה המוקפאת כל שעה עד 600 שניות'),
    ('lessons.py', "(list(NONCORE) if cx else ['core', 'bid', 'swing', 'harvest', 'lab'])", "['core', 'bid', 'swing', 'harvest', 'lab']", 'test_v011_stage0.py', "S0-20: לקח min_edge על '*' בלי יתרון נמדד חוסם את קניות הליבה של V7"),
    ('livebot.py', "        if sleeve == 'core' and self.safe('lessons_no_core', True): return None", '        if False: return None', 'test_v011_stage0.py', "S0-20: המבצע חוסם את קניית הליבה בגלל חסימת '*' בתוכנית שמורה או ישנה"),
    ('authority.py', "        xa = self._xa(); props = {}", '        xa = True; props = {}', 'test_v002_authority.py', 'S0-21: הסמכות מפעילה לבד את מוח ה-AI על יעד הליבה (עם משפט ההסכמה שהיא מספקת) ומקדמת לקח מרחיב'),
    ('engine.py', "            elif k_.startswith('authority:'): r_=authority_apply(k_.split(':',1)[1],a_)", '            elif False: pass', 'test_v011_stage0.py', 'S0-21: אישור שלך להצעה של הסמכות לא מופעל כשמגיע זמנו'),
    # V0.11 stage 0, B6 fix round (the adversarial check of B6)
    ('authority.py', "        if int(au.get('level') or 0) < 2: return False", "        if True: return False", 'test_v011_stage0.py', 'S0-21 (B6x): רמה 2 של סולם האוטונומיה שהסמכות של V0.10 הפעילה לבד נשארת אחרי העדכון (הלולאה ממשיכה להעלות את הקציר לבד)'),
    ('authority.py', "        return any(t is not None and abs(t - ca) <= 60 for t in map(self._tmin, ts))", "        return True", 'test_v011_stage0.py', 'S0-21 (B6x): רמה 2 שאישרת בעצמך בדף הלולאה מורדת לרמה 1'),
    ('authority.py', "        else: A.pop('proposals', None)          # V0.11 (B6 fix round): expand_auto = V0.10: no proposals stored (B6 left an empty {})", "        else: acts += self._propose(props, day)", 'test_v011_stage0.py', "S0-21 (B6x): עם authority_reduce_only כבוי היום הבא משאיר 'proposals' במצב (V0.10 לא)"),
    ('engine.py', "            if k_.startswith('authority:') or (k_=='ai_authority' and _gov_by_auth(p_)): gov_cancel(k_,'הסמכות כובתה')", "            if k_.startswith('authority:'): gov_cancel(k_,'הסמכות כובתה')", 'test_v011_stage0.py', 'S0-21 (B6x): כיבוי הסמכות לא מבטל את מוח ה-AI שאושר בכרטיס שלה, והוא מופעל 24 שעות אחר כך'),
    ('engine.py', "            try: AUTH.ai_approved()            # V0.11 (B6 fix round)", "            try: pass            # V0.11 (B6 fix round)", 'test_v011_stage0.py', 'S0-21 (B6x): מוח AI שאושר בכרטיס הסמכות נשאר פעיל אחרי כיבוי הסמכות'),
    ('engine.py', "            if k_=='ai_authority' and _gov_by_auth(p_) and not _auth_live(): r_=", "            if False: r_=", 'test_v011_stage0.py', 'S0-21 (B6x): מוח AI שאושר בכרטיס הסמכות מופעל בזמן שהסמכות קפואה'),
    ('engine.py', "    if action=='approve' and _auth_asks(): return authority_approve(", "    if action=='approve': return authority_approve(", 'test_v011_stage0.py', 'S0-21 (B6x): עם authority_reduce_only כבוי עדיין אפשר לאשר הצעה שנשמרה קודם'),
    ('engine.py', "    elif 'proposals' in (v_.get('authority') or {}) and not _auth_asks(): v_['authority']=", "    elif False: v_['authority']=", 'test_v011_stage0.py', 'S0-21 (B6x): עם authority_reduce_only כבוי כרטיס הסמכות מציג הצעות עם כפתור אישור'),
    ('engine.py', "            for k_ in ('d','v3','v4','v5','v6'): PXD.pop(k_,None)", "            pass", 'test_v011_stage0.py', 'S0-18 (B6x): חשבון נייר שנכשל בנר הראשון של הכנה חדשה מסומן כל היום מההחזקות של אתמול, בלי ניסיון נוסף'),
    ('engine.py', "            except PaceSkip: V6v=PXD['v6']['c6']+PXD['v6']['b6']*px if ES('pace_skip_pxd',True) and 'v6' in PXD else c6+b6_*px", "            except PaceSkip: V6v=c6+b6_*px", 'test_v011_stage0.py', 'S0-18 (B6x): המטפל של PaceSkip ב-V6 קורא משתנים שקיימים רק אחרי הצלחה (NameError מפיל את שאר הנר)'),
    # V0.11 stage 0, B7 (S0-22, S0-23, S0-24, S0-25)
    ('engine.py', "    STARTLK['lock']=ILK.acquire(HOME,wait_s=10 if __name__=='__main__' else 0)", "    STARTLK['lock']=ILK.UNAVAILABLE", 'test_v011_stage0.py', 'S0-22: הפעלה שנייה של אותה תיקייה מזיזה את המצב של העותק שרץ (אין נעילת תיקייה)'),
    ('engine.py', "    if STARTLK['guard']=='held' and not UPG.handoff_pending(HOME):", '    if False:', 'test_v011_stage0.py', 'S0-22: בוט אחר במחשב מחזיק את השומר, וההפעלה משחזרת וממזגת לפני שהיא יוצאת'),
    ('upgrade.py', '        why = _may_move(src, r, staged, probe=retry_)', '        why = None', 'test_v011_stage0.py', 'S0-23: בוט קודם עסוק שלא ענה מועבר מתחתיו'),
    ('upgrade.py', "        if st == 'open': return 'port'", "        if False: return 'port'", 'test_v011_stage0.py', 'S0-23: הפורט הפתוח של בוט עסוק לא נבדק'),
    ('upgrade.py', '            os.rename(b, a)\n', '            pass\n', 'test_v011_stage0.py', 'S0-23: העברה שנכשלה באמצע לא מוחזרת (חצי פה וחצי שם)'),
    ('lineage.py', '            c = _continued_src(home); return bool(c) and c == os.path.abspath(src.path)', '            return True', 'test_v011_stage0.py', 'S0-24: תיקייה בלי מפתחות מקבלת את קובצי החשבון האמיתי של כל החשבונות'),
    ('lineage.py', '            if mine: return mine == UPG.key_fps(src.path).get(LIVE_FP_FILE)', '            if mine: return bool(set(UPG.key_fps(home).values()) & set(UPG.key_fps(src.path).values()))', 'test_v011_stage0.py', 'S0-24: מפתח של חשבון משני מכניס את יומן השווי של חשבון ראשי אחר'),
    ('lineage.py', "        if not real_ok and _real_fam(f): rep['_real_skipped'] = 1; continue", '        pass', 'test_v011_stage0.py', "S0-24: משפחות ה-'real' של חשבון אחר נכנסות לפנקס המעגל"),
    ('lineage.py', '        if not real_ok and isinstance(S, dict):', '        if False:', 'test_v011_stage0.py', 'S0-24: תיקייה חדשה מקבלת את המעטפת והאוטונומיה של חשבון אחר (אישור לכסף אמיתי)'),
    ('tools.py', "                if fp_: man['key_fp'] = fp_", '                pass', 'test_v011_stage0.py', 'S0-24: גיבוי בלי טביעת האצבע של החשבון: קובצי החשבון האמיתי שלו לא חוזרים'),
    ('lineage.py', '        if chains_ and pat in RECOMPUTED: continue', '        pass', 'test_v011_stage0.py', 'S0-25: הפנקסים המחושבים מחדש ממוזגים (התראת שלמות שגויה בנר הראשון)'),
    ('lineage.py', '            if chains_ and pat in CHAINED: safe_(import_chain, home, src, rel, rep); continue', '            pass', 'test_v011_stage0.py', 'S0-25: רשומת ההחלטות של תיקייה אחרת נשזרת לשרשרת של התיקייה הזו (verify נכשל)'),
    ('liveness.py', '                if skip and root == p: dirs[:] = [d for d in dirs if d not in skip]', '                pass', 'test_v011_stage0.py', 'S0-25: רשומת החלטות מיובאת נראית כעבודה של המנוע (חיות שגויה)'),
    # V0.11 stage 0, B7 fix round (S0-22, S0-23)
    ('upgrade.py', '            if any(x == b and not os.path.exists(y) for x, y in plan[:j]): continue', '            if False: continue', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: העברה שנכשלה או נקטעה מעבירה את המפתחות של התיקייה הזו לתיקייה קודמת בלי מפתחות'),
    ('upgrade.py', '        if not os.path.exists(a) or (os.path.exists(b) and b not in gone):', '        if False:', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: תוכנית עם יעד שכבר קיים מתחילה, נכשלת וההחזרה מזיזה את המפתחות של התיקייה הזו'),
    ('upgrade.py', '            hsrc = _hold_src(src)          # fix round: an engine of the source cannot start while its parts move (the check was once, before)', '            hsrc = None', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: מנוע של התיקייה הקודמת יכול לעלות באמצע ההעברה (הנעילה שלה לא מוחזקת)'),
    ('upgrade.py', '        hsrc = _hold_src(src) if not why else None      # fix round: its engine cannot start while the parts go back', '        hsrc = None', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: מנוע של התיקייה הקודמת יכול לעלות באמצע ההחזרה (move back)'),
    ('instlock.py', "        return getattr(e, 'errno', None) in (errno.EACCES, getattr(errno, 'EDEADLOCK', errno.EDEADLK), errno.EDEADLK)", '        return True', 'test_v011_stage0.py', 'S0-22 סבב תיקונים: ב-Windows כל שגיאת נעילה נחשבת "כבר רץ" (יציאה עם 3 בכל הפעלה בכונן בלי נעילות)'),
    ('upgrade.py', "    if st == 'open' and probe and _http_foreign(port): return 'foreign'", '    pass', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: תוכנה אחרת על הפורט הקודם משאירה את ההמשך ממתין לתמיד'),
    ('upgrade.py', "            retry = bool((why == 'heartbeat' or (retry_ and r is True)) and not staged)", "            retry = bool(why == 'heartbeat' and not staged)", 'test_v011_stage0.py', 'S0-23 סבב תיקונים: עצירה שאושרה ולא הסתיימה בזמן לא נקבעת להפעלה הבאה'),
    ('upgrade.py', "        if retry_ and staged.get('auto_retry') and key_fps(home):", '        if False:', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: ניסיון חוזר שהבוט קבע מזיז הצידה את המצב והמפתחות של תיקייה שהתחילה לסחור לבד'),
    ('upgrade.py', "    try: _tx_write(home, tx)\n    except OSError as e:\n        try: os.remove(p + '.tmp')", "    _tx_write(home, tx)\n    if False:\n        e = None\n        try: os.remove(p + '.tmp')", 'test_v011_stage0.py', 'S0-23 סבב תיקונים: יומן שלא נכתב (דיסק מלא) זורק שגיאה מתוך ההמשך'),
    ('upgrade.py', '        if not _tx_save(home, tx):             # the step is on the disk and not in the journal: undone now, not left split', '        _tx_write(home, tx)\n        if False:', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: רישום שנכשל אחרי שינוי שם משאיר את החלקים מפוצלים עד ההפעלה הבאה'),
    ('upgrade.py', "    if isinstance(old, dict) and old.get('status') in UNDONE:", '    if False:', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: העברה חדשה נכתבת מעל יומן של החזרה שלא הסתיימה (הרישום שלה אובד)'),
    ('upgrade.py', "    if not isinstance(tx, dict) or tx.get('status') not in UNDONE: return None", "    if not isinstance(tx, dict) or tx.get('status') != 'moving': return None", 'test_v011_stage0.py', 'S0-23 סבב תיקונים: החזרה שלא הסתיימה לא מנוסה שוב בהפעלה הבאה'),
    ('upgrade.py', '                lk = ILK.acquire(here, wait_s=0)', '                lk = ILK.UNAVAILABLE', 'test_v011_stage0.py', 'S0-23 סבב תיקונים: upgrade.py --move-back מזיז בלי הנעילה של התיקייה (הפעלה באמצע מחזירה את ההעברה בזמן שהיא רצה)'),
    # V0.11 stage 0, B8 (S0-26, S0-27)
    ('guardian.py', "    return m is True or (m is None and r.get('status') == 'ok')", "    return r.get('status') in ('ok', 'partial')", 'test_v011_stage0.py', 'S0-26: השומר סופר נר שהתוכנית לכסף האמיתי נכשלה בו כמוחלט (לא מבטל קניות כשנתיב הכסף נכשל בכל נר)'),
    ('guardian.py', "    if acct is not None and isinstance(p, dict) and p: return acct in p", "    if False: return acct in p", 'test_v011_stage0.py', 'S0-26: חשבון שמקבל תוכניות מבוטל בגלל שהתוכנית של חשבון אחר נכשלת'),
    ('guardian.py', "    try: return _ts(r['written'])", "    try: return _ts(r['bar'])", 'test_v011_stage0.py', 'S0-26: השומר מודד לפי התווית של הנר (השעון של הבורסה): תוכנית ישנה נראית טרייה'),
    ('guardian.py', "    try: fs = sorted((x for x in os.listdir(d) if x.endswith('.jsonl')), reverse=True)[:2]", "    try: fs = sorted((x for x in os.listdir(d) if x.endswith('.jsonl')), reverse=True)[:1]", 'test_v011_stage0.py', 'S0-26: ב-1 לחודש השומר לא קורא את הקובץ של החודש הקודם'),
    ('guardian.py', "            acc = [x for x in live if x[0] in self.stall_accts and x[0] not in self.ep_accts] or None", "            acc = [x for x in live if x[0] in self.stall_accts and not self.ep_accts] or None", 'test_v011_stage0.py', 'S0-26: חשבון שהתוכניות שלו נעצרו באמצע אירוע פתוח לא מטופל'),
    ('guardian.py', "            if hbx and all(scan[n][1] and scan[n][0] > hb + 60 and now - scan[n][0] <= HB_PROOF_S for n in names): self.hb_only", "            if hbx and all(scan[n][0] is not None and now - scan[n][0] <= lim for n in names): self.hb_only", 'test_v011_stage0.py', 'S0-27: מנוע שנפל מקבל הקלה על דופק ישן (התוכנית האחרונה שלו פחות מ-20 דקות), והקניות שלו לא מבוטלות'),
    ('guardian.py', "            if hbx and all(", "            if False and all(", 'test_v011_stage0.py', 'S0-27: דופק ישן לבדו מבטל את הקניות של מנוע שעדיין בונה תוכנית בכל נר'),
    ('engine.py', "        if ES('hb_pulse',True):\n            OPS.heartbeat(HOME)", "        if ES('hb_pulse',True):\n            pass", 'test_v011_stage0.py', 'S0-27: הדופק לא נכתב מהחוט שלו (משימה תקועה נראית כמנוע מת)'),
    ('engine.py', "    th.start(); th.join(lim)", "    th.start(); th.join()", 'test_v011_stage0.py', 'S0-27: משימת רקע תקועה עוצרת את כל משימות הדקה'),
    ('engine.py', "            elif not lk_.acquire(timeout=wait): log('harvest reserve',n_,'executor busy: next minute'); continue", "            elif not lk_.acquire(): continue", 'test_v011_stage0.py', 'S0-27: הדקה מחכה לנעילה של חשבון לאורך כל צעד איטי מול הבורסה'),
    ('engine.py', "    if now-t_>float(ES('hb_loop_alert_s',600) or 600):", "    if False:", 'test_v011_stage0.py', 'S0-27: לולאת משימות הרקע תקועה ואף אחד לא יודע (הדופק ממשיך)'),
    ('engine.py', "        if r_ and r_['th'].is_alive(): return None\n        try: return fn(*a)", "        try: return fn(*a)", 'test_v011_stage0.py', 'S0-27: כיבוי ops_isolated מריץ משימה ליד העותק התקוע שלה'),
    # B8 fix round (S0-26 x S0-16, S0-27)
    ('guardian.py', "            for n in [n for n in self.ep_accts if n not in self.stall_accts]: self._rec(ev='resumed', acct=n, since=self.ep_accts.pop(n))", "            pass", 'test_v011_stage0.py', 'S0-26: חשבון שחזר לקבל תוכניות נשאר באירוע הפתוח, ועצירה שנייה שלו לא מבטלת דבר'),
    ('guardian.py', "            if self.ep_wide is None: self.ep_wide = now_; acc = live", "            if self.ep_wide is None: self.ep_wide = now_; acc = [x for x in live if x[0] not in self.ep_accts] or None", 'test_v011_stage0.py', 'S0-26: מנוע שנפל לא מבטל קניות בחשבון שכבר טופל באירוע הפתוח'),
    ('guardian.py', "            if self.ep_wide is not None: self._rec(ev='resumed', since=self.ep_wide, what='engine'); self.ep_wide = None", "            pass", 'test_v011_stage0.py', 'S0-26: אחרי שהמנוע חזר, נפילה שנייה שלו לא מבטלת דבר כל עוד חשבון אחר לא מקבל תוכניות'),
    ('guardian.py', "        if self.stall_accts is not None and self.cfg.get('watch_executor', True):", "        if False:", 'test_v011_stage0.py', 'S0-16/S0-26: מבצע תקוע לא מטופל כל עוד חשבון אחר לא מקבל תוכניות לכסף האמיתי'),
    ('guardian.py', "            if name in skip: continue", "            pass", 'test_v011_stage0.py', 'S0-16/S0-26: חשבון שהתוכניות שלו נעצרו מטופל פעמיים (גם כמבצע תקוע)'),
    ('engine.py', "        try: on_=bool(p_); bud_=(p_.get('args') or {}).get('budget') if p_ else None\n", "        on_=bool(p_); bud_=(p_.get('args') or {}).get('budget') if p_ else None\n        try: pass\n", 'test_v011_stage0.py', 'S0-27: בקשת קציר במבנה שגוי מפילה את סנכרון הדולרים השמורים ואת הממשל של הדקה'),
    ('engine.py', "    th.start(); th.join(lim); _hbl_moved()", "    th.start(); th.join(lim)", 'test_v011_stage0.py', 'S0-27: מעבר שמחכה לכמה משימות תקועות מדווח כלולאת רקע תקועה (הודעות שווא)'),
    # V0.11 stage 0, B9 (RISK-1, RISK-2, RISK-3: the report's section 2.ב)
    ('consensus.py', "    return round(min(float(target), float(v7_target)), 4)", "    return round(float(target), 4)", 'test_v011_stage0.py', 'RISK-1: ההחלטה האחת מעלה את יעד הליבה מעל V7 בכסף אמיתי בלי אישור'),
    ('engine.py', "    if ES('one_down_only',True): one_down(out_,tg_,d_,t_,P_,r_,vp_)", "    if False: one_down(out_,tg_,d_,t_,P_,r_,vp_)", 'test_v011_stage0.py', 'RISK-1: המסלול לכסף אמיתי לא בודק רשומת אישור (רצפת החלק מזיזה כסף למעלה)'),
    ('engine.py', "check=lambda: CNSN.ok('one_real',b.get('confirm'))", "check=lambda: True", 'test_v011_stage0.py', 'RISK-1: בקשה לצעד מעל V7 בלי אישור בלחיצה נרשמת'),
    ('engine.py', "        if t2_ is not None and t2_<out_['target']-1e-12: out_.update(", "        if False: out_.update(", 'test_v011_stage0.py', 'RISK-1: חלק גדול יותר שנקבע אחרי האישור מרחיב אותו'),
    ('consensus.py', "                if down_only: r.pop('approved', None)", "                pass", 'test_v011_stage0.py', 'RISK-1: יציאה ממצב real משאירה את האישור לצעד מעל V7'),
    ('margin.py', "            if self.safe('auto_down_only', True): return self._auto_hold(A, s, au, now)", "            if False: return self._auto_hold(A, s, au, now)", 'test_v011_stage0.py', "RISK-2: הסולם מעביר את המרג'ין לכסף אמיתי לבד"),
    ('livebot.py', "            if on and not _consent('swing', confirm):", "            if False:", 'test_v011_stage0.py', 'RISK-3: התנודה הקצרה עוברת לכסף אמיתי בלי אישור'),
    ('engine.py', "check=lambda: CNSN.ok('harvest_real',b.get('confirm'))", "check=lambda: True", 'test_v011_stage0.py', 'RISK-3: בקשה לקציר בכסף אמיתי בלי אישור בלחיצה נרשמת'),
    # V0.11 stage 0, B9 fix round (RISK-1, RISK-2, RISK-3)
    ('engine.py', "        with GOV_LK:\n            cx_=_one_cancel('ההחלטה האחת הועברה ל-'+str(b.get('mode'))) if leave_ else {}\n            r_=P_.set_route(b.get('mode'),b.get('max_stake'),b.get('cap_pts'),down_only=True)",
     "        if True:\n            r_=P_.set_route(b.get('mode'),b.get('max_stake'),b.get('cap_pts'),down_only=True)\n            cx_=_one_cancel('ההחלטה האחת הועברה ל-'+str(b.get('mode'))) if leave_ else {}", 'test_v011_stage0.py', 'RISK-1x: יציאה מ-real בלי נעילת הממשל: הפעלה שרצה באמצע משאירה אישור רשום'),
    ('engine.py', "        if not one_on_real(P_): return dict(ok=False,code='not_real',error='המסלול של ההחלטה האחת כבר לא", "        if False: return dict(ok=False,code='not_real',error='המסלול של ההחלטה האחת כבר לא", 'test_v011_stage0.py', 'RISK-1x: בקשה שהגיע זמנה מופעלת גם כשהמסלול לא בכסף אמיתי'),
    ('engine.py', "        if rv_ and rv_>=ak_: return dict(ok=False,code='revoked'", "        if False: return dict(ok=False,code='revoked'", 'test_v011_stage0.py', 'RISK-1x: בקשה שהאישור בוטל אחרי ששלחת אותה (והביטול שלה נכשל) מופעלת'),
    ('engine.py', "    if not one_on_real(P_): return dict(ok=False,code='not_real',error=ONE_NOT_REAL,gov=gov_of('one_real'))\n    rt_=", "    if False: return dict(ok=False,code='not_real',error=ONE_NOT_REAL,gov=gov_of('one_real'))\n    rt_=", 'test_v011_stage0.py', 'RISK-1x: אישור לצעד מעל V7 מתקבל כשהמסלול כבוי או בנייר'),
    ('consensus.py', "            self.st['route'] = old; raise", "            raise", 'test_v011_stage0.py', 'RISK-1x: שמירה של האישור שנכשלה משאירה אותו בזיכרון'),
    ('engine.py', "        except Exception:\n            _one_undo(P_,was_); raise\n        _one_undo(P_,was_)", "        except Exception:\n            raise\n        _one_undo(P_,was_)", 'test_v011_stage0.py', 'RISK-1x: רישום שנכשל ב-governance.json משאיר את האישור דלוק'),
    ('engine.py', "|({'one_real'} if ES('one_down_only',True) else set())", "|set()", 'test_v011_stage0.py', 'RISK-1x: "כבה את כל הכסף האמיתי" לא מבטל בקשה ממתינה לצעד מעל V7'),
    ('engine.py', "                if bf_ is not None and bot.name=='main' and ES('one_down_only',True):", "                if False:", 'test_v011_stage0.py', 'RISK-1x: מכירת חירום בחשבון הראשי לא מבטלת בקשה ממתינה לצעד מעל V7'),
    ('engine.py', "            if hh_: return dict(ok=False,code='halt',error='המסחר בחשבון הראשי עצור", "            if False: return dict(ok=False,code='halt',error='המסחר בחשבון הראשי עצור", 'test_v011_stage0.py', 'RISK-1x: בקשה לצעד מעל V7 מופעלת בזמן שהחשבון הראשי עצור'),
    ('engine.py', "    if not od_: kv_=dict(", "    if False: kv_=dict(", 'test_v011_stage0.py', 'RISK-1x: עם one_down_only כבוי דף הבקרה מציג את סוג האישור החדש (לא כמו V0.10)'),
    ('consensus.py', "had = r.pop('approved', None) is not None; r['revoked_t']", "had = r.get('approved') is not None; r['revoked_t']", 'test_v011_stage0.py', 'RISK-1x: approve false לא מבטל אישור קיים'),
    ('engine.py', "            cx_=_one_cancel('ההחלטה האחת הועברה ל-'+str(b.get('mode'))) if leave_ else {}", "            cx_={}", 'test_v011_stage0.py', 'RISK-1x: יציאה מ-real לא מבטלת בקשה ממתינה'),
    ('engine.py', "        try: ms_=min(float(r_.get('max_stake') or 0.),float(ap_.get('max_stake')));", "        try: ms_=float(ap_.get('max_stake')); out_['target']=1.;", 'test_v011_stage0.py', 'RISK-1x: באישור רשום הצעד מעל V7 נקבע לפי החלק שאושר ולא לפי חלק קטן יותר שנקבע אחריו'),
    ('margin.py', "        return dict(action='none', missing=s['missing'])\n\n    def _full_ready", "        if au.get('told'): au.pop('told', None)\n        return dict(action='none', missing=s['missing'])\n\n    def _full_ready", 'test_v011_stage0.py', "RISK-2x: ההודעה 'מוכן' נשלחת שוב אחרי כל הפעלה מחדש"),
    ('margin.py', "                if self.st['stage'] != 'live' and au.get('approved'): sz = dict(", "                if False: sz = dict(", 'test_v011_stage0.py', "RISK-2x: הלחיצה שהסולם מבקש פותחת בגודל מלא (פי שניים מהסולם)"),
    ('margin.py', "                elif self.st['stage'] == 'live' and self._full_ready(): sz = dict(", "                elif False: sz = dict(", 'test_v011_stage0.py', "RISK-2x: אין דרך לגודל המלא בלחיצה"),
    ('margin.py', "                elif self.st['stage'] == 'live' and self._full_ready(): sz = dict(", "                elif self.st['stage'] == 'live' and (self.st.get('auto') or {}).get('scale'): sz = dict(", 'test_v011_stage0.py', "RISK-2x: לחיצה מעלה לגודל המלא לפני 14 ימים בלי הפסד"),
    ('margin.py', "            if not self._full_ready(now):\n", "            if False:\n", 'test_v011_stage0.py', "RISK-2x: הסולם אומר שהגודל המלא מוכן כשהחשבון מתחת לסכום שהוכנס"),
    ('margin.py', "            if self.safe('confirm_text', True) and confirm is not None and confirm is not False and not isinstance(confirm, str):", "            if False:", 'test_v011_stage0.py', 'RISK-2x: אישור מראש עם true נופל על AttributeError'),
    ('live.html', "$('mg_auto_v011').style.display=AU.down_only?'':'none';", "", 'test_v011_stage0.py', "RISK-2x: דף המרג'ין לא מציג את המשפט של V0.11 לפי המתג"),
    ('engine.py', "            elif a=='verify_execution': r=bot.verify_execution() if consent_ok('verify_exec',b) else", "            elif a=='verify_execution': r=bot.verify_execution() if True else", 'test_v011_stage0.py', 'RISK-3x: בדיקת הביצוע (שתי פקודות אמיתיות) רצה בלי אישור'),
    # V0.11 stage 1, batch F1 (the field bugs of the V0.10 run: FB-1 history replay, FB-2 the integrity alarm, FB-3 heavy views and the unified snapshot, FB-4 temporary files)
    ('engine.py', '        if not ES(\'hist_replay\'): raise AttributeError("module \'replay\' has no attribute \'build\'")', '        if True: raise AttributeError("module \'replay\' has no attribute \'build\'")', 'test_v011_f1.py', 'FB-1: דף ההיסטוריה נופל שוב (replay.build לא נקרא)'),
    ('replay.py', "    L = r7['L']; cl = pr['d']['close'].astype(float); cli = cl.index; acts = []", "    L = r7['L'].iloc[1:]; cl = pr['d']['close'].astype(float); cli = cl.index; acts = []", 'test_v011_f1.py', 'FB-1: דף ההיסטוריה משמיט את הפעולה הראשונה של V7'),
    ('replay.py', "    tg = D['target'].astype(float) * 100", "    tg = D['target'].astype(float).shift(-1) * 100", 'test_v011_f1.py', 'FB-1: היעד של יום בדף ההיסטוריה הוא של היום שאחריו'),
    ('replay.py', "    D = r7['days']; idx = D.index; d = pr['d'].reindex(idx); c = d['close'].astype(float)", "    D = r7['days']; idx = D.index; d = pr['d'].shift(-1).reindex(idx); c = d['close'].astype(float)", 'test_v011_f1.py', 'FB-1: הנר של יום בדף ההיסטוריה הוא של היום שאחריו'),
    ('engine.py', "    if not ES('integrity_truthful'): return LCK.legacy(prev,new,mode,track)", '    if True: return LCK.legacy(prev,new,mode,track)', 'test_v011_f1.py', 'FB-2: ההשוואה חוזרת ל--1 של שלב 0 (לא ספירה)'),
    ('engine.py', '    if fresh is not None: counts=tuple((k_,fresh.pop(k_) if k_ in fresh else None) for k_,v_ in counts)', '    if False: counts=tuple((k_,fresh.pop(k_) if k_ in fresh else None) for k_,v_ in counts)', 'test_v011_f1.py', 'FB-2: ההתראה עולה שוב בכל נר מהתוצאה השמורה'),
    ('engine.py', '    if own_: return prev\n    IINFO[name]=dict(reset=why_', '    if True: return prev\n    IINFO[name]=dict(reset=why_', 'test_v011_f1.py', 'FB-2: פנקס שאוחד מתיקיות קודמות מושווה כאילו היה של החשבון'),
    ('ledgercheck.py', '    if src: return False, f"הפנקס קיבל', '    if False: return False, f"הפנקס קיבל', 'test_v011_f1.py', 'FB-2: שורות שאיחוד ההיסטוריה הוסיף לא מזוהות'),
    ('ledgercheck.py', "        if h != st['sha']: return False,", '        if False: return False,', 'test_v011_f1.py', 'FB-2: פנקס ששונה מחוץ למנוע אחרי החותמת מושווה'),
    ('ledgercheck.py', '    out.update(removed=rem, added=add, changed=max(rem, add)', '    out.update(removed=rem, added=add, changed=rem', 'test_v011_f1.py', 'FB-2: החלטת עבר שנוספה לא נספרת כשינוי'),
    ('ledgercheck.py', '    P = groups(prev, tp); keep = tn <= last;', '    P = groups(prev, tp); keep = tn >= 0;', 'test_v011_f1.py', 'FB-2: החלטה חדשה (אחרי הרשומה הישנה) נספרת כשינוי בעבר'),
    ('engine.py', "    if not ES('views_cached'): return globals()[fn_]()", '    if True: return globals()[fn_]()', 'test_v011_f1.py', 'FB-3: הדירוג ונקודת הבסיס מחושבים שוב בתוך הבקשה'),
    ('engine.py', "        if (not ok_ or age_>max_s_ or age_<-60) and (b0_ is None", "        if (b0_ is None", 'test_v011_f1.py', 'FB-3: תצוגה כבדה מחושבת מחדש בכל בקשה (בלי מגבלת גיל)'),
    ('unified.py', "    if reasons and isinstance(v, dict) and v.get('building'): return 'building'", "    if False and isinstance(v, dict) and v.get('building'): return 'building'", 'test_v011_f1.py', 'FB-3: תצוגה שנבנית ברקע נספרת בתמונה כמוכנה'),
    ('unified.py', "    def err_txt(u): r_ = look(u)[1]; return f' ({r_})' if reasons and r_ else ''", "    def err_txt(u): return ''", 'test_v011_f1.py', 'FB-3: התמונה המאוחדת לא רושמת את סיבת הכשל'),
    ('engine.py', '        if os.path.isdir(p_) and AIO.safe_on():', '        if False:', 'test_v011_f1.py', 'FB-4: /api/system נופל על קובץ זמני שהתחלף (aware.json.tmp)'),
    ('engine.py', '    if AIO.safe_on():          # V0.11 stage 1 (FB-4): a file renamed or deleted while it is listed is skipped, not the rest of the folder', '    if False:', 'test_v011_f1.py', 'FB-4: רשימת הקבצים של דף הנתונים נעצרת בקובץ שנעלם'),
    ('atomicio.py', '    try: st = os.stat(path)\n    except OSError: return None\n    return st.st_size, st.st_mtime', '    st = os.stat(path)\n    return st.st_size, st.st_mtime', 'test_v011_f1.py', 'FB-4: קובץ שנמחק בין הרשימה לבדיקה מפיל את התצוגה'),
    ('recorder.py', '                    if _aio_safe():        # V0.11 stage 1 (FB-4)', '                    if False:        # V0.11 stage 1 (FB-4)', 'test_v011_f1.py', 'FB-4: רשימת ימי ההקלטה נופלת כשהשמירה מוחקת יום ישן'),
    ('tools.py', "            if f.endswith('.zip') and _safe_list():", '            if False:', 'test_v011_f1.py', 'FB-4: רשימת הגיבויים נופלת כשגיבוי ישן נמחק'),
    ('tools.py', '                    if safe_:              # V0.11 stage 1 (FB-4)', '                    if False:              # V0.11 stage 1 (FB-4)', 'test_v011_f1.py', 'FB-4: הייצוא ל-Claude נופל על קובץ זמני של כתיבה אטומית'),
    ('ledgercheck.py', "    try: ix = ix.as_unit('ns')\n    except AttributeError: pass", "    pass", 'test_v011_f1.py', 'FB-2: אותם זמנים ביחידה אחרת (CSV מול הריצה הקפואה) נספרים כשינוי'),
    # V0.11 stage 1, batch F1 fix round: the history page's graded sections, an alarm of a bar that stopped, NaN amounts, the heavy views' edges
    ('replay.py', "        try: out[k_] = fn_()", "        try: out[k_] = None", 'test_v011_f1.py', 'FB-1: ארבעת החלקים המדורגים של דף ההיסטוריה ריקים (אין grade ו-expect)'),
    ('replay.py', "right30=_pct(r30_ > 0), avg30=", "right30=_pct(r7_ > 0), avg30=", 'test_v011_f1.py', 'FB-1: "צדק אחרי 30 יום" נמדד אחרי 7 ימים'),
    ('replay.py', "    call = np.sign(e.values - .5); dirs = {}", "    call = np.sign(e.shift(-1).values - .5); dirs = {}", 'test_v011_f1.py', 'FB-1: הכיוון בדף ההיסטוריה משתמש בהצעה של מחר (הצצה)'),
    ('replay.py', "    past30 = lc - lc.shift(30); lo_b", "    past30 = lc.shift(-30) - lc; lo_b", 'test_v011_f1.py', 'FB-1: פס 30 היום בדף ההיסטוריה בנוי מהתנועות שאחרי היום (הצצה)'),
    ('replay.py', "q_ = q_[~q_['day'].duplicated(keep='first')].set_index('day')", "q_ = q_.groupby('day').last()", 'test_v011_f1.py', 'FB-1: תוכנית היום מורכבת מעמודות של כמה שורות'),
    ('engine.py', "    if name in IALARM: ICMP[name]=int(ICMP.get(name) or 0)+int(r_['changed'])", "    if name in IALARM: ICMP[name]=int(r_['changed'])", 'test_v011_f1.py', 'FB-2: שינוי של נר שנעצר נמחק בהשוואה הבאה (0) לפני ההתראה'),
    ('engine.py', "ch3=ch4=ch5=ch6=None     # V0.11 stage 1 (FB-2): ICMP (the comparisons not yet alarmed) is emptied by integrity_alarms, not here", "ch3=ch4=ch5=ch6=None; ICMP.clear()     # mutated", 'test_v011_f1.py', 'FB-2: השוואה של נר שנעצר לפני ההתראה הולכת לאיבוד'),
    ('ledgercheck.py', "            hit = next((i for i, y in enumerate(b) if not used[i] and (x != x or y != y)), None)", "            hit = None", 'test_v011_f1.py', 'FB-2: סכום NaN נספר כהחלטה שזזה בכל הרצה'),
    ('engine.py', "        if e_: return dict(error=f'{e_} (התצוגה הכבדה נכשלה", "        if False: return dict(error=f'{e_} (התצוגה הכבדה נכשלה", 'test_v011_f1.py', 'FB-3: תצוגה שנכשלת תמיד נספרת כ"נבנית" והתמונה נראית שלמה'),
    ('engine.py', "        if w_ and name not in HVW['busy']: return dict(ok=False,building=True,why=f'החישוב של התצוגה ממתין", "        if False: return dict(ok=False,building=True,why=f'החישוב של התצוגה ממתין", 'test_v011_f1.py', 'FB-3: תצוגה שממתינה לזיכרון אומרת "רענן בעוד דקה"'),
    ('engine.py', "    except (TypeError,ValueError): made_=None\n    ok_=made_ is not None", "    except (TypeError,): made_=None\n    ok_=made_ is not None", 'test_v011_f1.py', 'FB-3: קובץ שמור עם זמן לא מספרי מפיל את התצוגה'),
    ('engine.py', "age_>max_s_ or age_<-60)", "age_>max_s_)", 'test_v011_f1.py', 'FB-3: תוצאה שמורה עם שעה בעתיד (השעון זז אחורה) לא מתרעננת'),
    ('engine.py', "    with HVL:\n        b0_=HVW['busy'].get(name)", "    if True:\n        b0_=HVW['busy'].get(name)", 'test_v011_f1.py', 'FB-3: כמה בקשות ראשונות בבת אחת מתחילות כמה חישובים'),
    ('unified.html', "x.state=='building'?'נבנית ברקע':x.state=='error'", "x.state=='error'", 'test_v011_f1.py', 'FB-3: דף התמונה מציג תצוגה שנבנית כ"חסר" באדום'),
    ('snapshots.py', '        if AIO.safe_on():          # V0.11 stage 1 (FB-4): prune() renames', '        if False:          # V0.11 stage 1 (FB-4): prune() renames', 'test_v011_f1.py', 'FB-4: מכונת הזמן נופלת כש-prune דוחס ומוחק יום'),    # V0.11 stage 1, batch F2 (truthful status and panels): FB-5..FB-10
    ('lessons.py', "    if src == 'errors' and str(L.get('key') or '').startswith('errors:') and L.get('effect') == 'size_mult' and len(e) > 17 and e[-17] == ':': return 'x:' + e[-16:]", "    if False: return 'x:' + e[-16:]", 'test_v011_f2.py', 'FB-5: כל מנה של אותה מכירה נספרת כמקרה נפרד (t של 24)'),
    ('lessons.py', "    if src == 'measure' and ':' in e: return e.rsplit(':', 1)[0]", '    if False: return e', 'test_v011_f2.py', 'FB-5: אותו חלון מדידה נספר מחדש כל יום (t של -62 על n=3)'),
    ('lessons.py', "    if n < max(2, int(min_n)) or raw['t'] is None: return", "    if n < 2 or raw['t'] is None: return", 'test_v011_f2.py', 'FB-5: t מוצג על שלושה מקרים'),
    ('lessons.py', 'sd = max(sd, float(sd_floor_rel) * sum(abs(x) for x in v) / n)', 'sd = sd', 'test_v011_f2.py', 'FB-5: בלי רצפה לשגיאת התקן (t של מאות על תוצאות כמעט שוות)'),
    ('lessons.py', "t = math.copysign(min(abs(t), abs(raw['t'])), t) if t else 0.", 't = t', 'test_v011_f2.py', 'FB-5: ה-t של המקרים חזק יותר מה-t של הדגימות (מעבר שלא היה)'),
    ('lessons.py', '        if m > 0: return f"{lab}: המנות שנסגרו מפסידות', '        if m < 0: return f"{lab}: המנות שנסגרו מפסידות', 'test_v011_f2.py', 'FB-5: הטקסט אומר "מפסידות" כשהמנות מרוויחות'),
    ('livebot.py', 'real = bool(sl and live and sw and (appr or not need))', 'real = bool(sl and live and (appr or not need))', 'test_v011_f2.py', 'FB-6: האישור לבדו נראה ככסף אמיתי בתנודה הקצרה (נתיב הכסף רושם על נייר)'),
    ('engine.py', "put('swing',lambda: (lambda g_: dict(on=bool(g_['approved']),real=bool(g_['real'])", "put('swing',lambda: (lambda g_: dict(on=bool(g_['approved']),real=bool(g_['approved'])", 'test_v011_f2.py', 'FB-6: דף הבקרה מראה תנודה קצרה בכסף אמיתי לפי האישור לבדו'),
    ('engine.py', "swing_theta=th_,mode=g_['mode'],real=g_['real'],he=g_['he'])", "swing_theta=th_,mode=g_['mode'],real=g_['approved'],he=g_['he'])", 'test_v011_f2.py', 'FB-6: דוח הפספוסים קורא רשומה אחרת מדף הבקרה'),
    ('engine.py', "    if st_.startswith('נכשלה'): return dict(ok=False,text=st_,at=None,asof=None,src='failed')", '    if False: return None', 'test_v011_f2.py', 'FB-7: שכבה לומדת שנכשלה מוצגת כאילו רצה (מהקובץ הישן)'),
    ('engine.py', "learning=(learning_record()['text'] if ES('learning_one_record',True) else s.get('learning_status'))", "learning=s.get('learning_status')", 'test_v011_f2.py', 'FB-7: בלוק המערכת אומר "לא רצה" כשהבדיקה העצמית אומרת "רצה"'),
    ('ready.py', "                    if c.get('keys_by_content') and not key_like(os.path.join(dp, f)): continue", '                    pass', 'test_v011_f2.py', 'FB-8: רשימת מפתחות השורות של האוסף מסומנת כקובץ מפתחות'),
    ('ready.py', '    return bool(_LAST.match(t, i)) and (_GZ.search(t) is None or _CREDNAME.search(t) is None)', '    return bool(_LAST.match(t, i))', 'test_v011_f2.py', 'FB-8: ערך hex תחת שם של סוד או מפתח נחשב לרשימה של האוסף'),
    ('ready.py', "out.append(_ok('מחיר חי', la is not None and la < 120, det,", "out.append(_ok('מחיר חי', fa is not None and fa < 300, det,", 'test_v011_f2.py', 'FB-10: "מחיר חי" הוא שוב הגיל של מסגרת ההחלטה (488 שניות)'),
    ('engine.py', "            try: ctx['sources']=[r_ for r_ in ((C[0].snapshot() if C[0] else {}).get('sources') or []) if r_.get('state') in ('מיושן','כשל')]", "            try: ctx['sources']=[]", 'test_v011_f2.py', 'FB-10: מקורות מאחרים לא מוצגים בדף המוכנות'),
    ('collector.py', "        if SAFE.get('lanes'):\n            self.running = {}", '        if False:\n            self.running = {}', 'test_v011_f2.py', 'FB-10: מקורות הדקה מחכים מאחורי הורדה ארוכה (חוט אחד)'),
    ('collector.py', "            if lane == 'slow' and time.time() - self._seen_t >= float(SAFE.get('seen_s') or 600):", "            if lane == 'slow':", 'test_v011_f2.py', 'FB-10: סריקת נקודת הזמן רצה בכל סבב ולא פעם ב-collect_seen_s'),
    ('collector.py', "                    if SAFE.get('lanes') and not line.endswith('\\n'): break", '                    pass', 'test_v011_f2.py', 'FB-10: שורה שעוד נכתבת נרשמת ואחר כך "תוקנה"'),
    ('collector.py', "        if r and now - r[1] > 60: return f'ממתין מאחורי", "        if False: return f'ממתין מאחורי", 'test_v011_f2.py', 'FB-10: מקור מאחר לא אומר מאחורי איזו עבודה הוא ממתין'),
    ('ops.py', 'if x.isdigit()], dtype=np.int64) // 60)', 'if x.isdigit()], dtype=np.int64))', 'test_v011_f2.py', 'FB-10: הזמינות סופרת פעימות ולא דקות'),
    ('ops.py', '            j = np.searchsorted(st, A * 60, side=\'right\'); closed = (j < len(st)) & (st[np.minimum(j, len(st) - 1)] <= B * 60 + 120)', '            closed = np.zeros(len(A), dtype=bool)', 'test_v011_f2.py', 'FB-10: הפסקה שהפעלה של הבוט סוגרת לא מסווגת "הבוט לא רץ"'),
    ('engine.py', '            set_(brain=dict(o)); brain_save(o); pub_=True', '            pub_=False', 'test_v011_f2.py', 'FB-9: מצב השוק ו-HAR לא מוצגים עד שתיק האסטרטגיות נגמר'),
    ('engine.py', "cause=HLT.Heavy.cause(e_),error=f'{type(e_).__name__}: {str(e_)[:120]}',stage='portfolio' if pub_ else 'market')", "cause='',error='',stage='')", 'test_v011_f2.py', 'FB-9: כשל של המוח היומי בלי הסיבה שלו'),
    ('engine.py', "        b0_['loaded']=True; set_(brain=b0_); return True", '        pass', 'test_v011_f2.py', 'FB-9: מצב השוק השמור לא חוזר בהפעלה'),
    ('engine.py', "        if ES('panels_truth',True): PANEL_ERR['swing']=dict(", "        if False: PANEL_ERR['swing']=dict(", 'test_v011_f2.py', 'FB-9: כשל של מודל התנודות נבלע ביומן'),
    ('engine.py', "    if ES('panels_truth',True): ex.setdefault('_why',{})[k_]=", "    if False: ex.setdefault('_why',{})[k_]=", 'test_v011_f2.py', 'FB-9: חלק של דף הלמידה שנכשל מוצג ככותרות בלבד'),
    ('engine.py', "        if not real.get('stats_parts'): w_['parts']=", "        if False: w_['parts']=", 'test_v011_f2.py', 'FB-9: טבלה ריקה בדף הביצועים בלי סיבה'),
    ('engine.py', "    pw_=b_.get('portfolio_why') or (('התיק החי נבנה מ-3 חשבונות נייר; חסרים עכשיו: '+', '.join(miss_)) if miss_ else None)", "    pw_=b_.get('portfolio_why')", 'test_v011_f2.py', 'FB-9: תיק האסטרטגיות לא אומר איזה חשבון נייר חסר'),
    ('engine.py', '    if not j_.get(\'last_ok\'): return f"החישוב עוד לא רץ מאז ההפעלה. {when_he}"', "    if False: return ''", 'test_v011_f2.py', 'FB-9: לוח שהעבודה שלו עוד לא רצה לא אומר זאת'),
    # V0.11 stage 1, batch F2 fix round (the verifier's findings: /perf and /learning reasons, the restored brain, the phrase on the live page, the key check fails closed, the decision frame, the uptime's causes)
    ('ready.py', '    return bool(_LAST.match(t, i)) and (_GZ.search(t) is None or _CREDNAME.search(t) is None)', '    return _CREDNAME.search(t) is None', 'test_v011_f2.py', 'FB-8: קובץ עם שמות שדות לא מוכרים או ערכים שאינם hash נחשב לרשימה (נכשל פתוח)'),
    ('ready.py', "    with open(path, encoding='utf-8', errors='replace') as f: t = f.read().strip()", "    with open(path, encoding='utf-8', errors='replace') as f: t = f.read(262144).strip()", 'test_v011_f2.py', 'FB-8: רשימה גדולה של האוסף (מעל 256KB) מסומנת כקובץ מפתחות'),
    ('ready.py', "    if not (os.path.basename(path).endswith('.csv.keys.json') and os.path.basename(os.path.dirname(os.path.abspath(path))) == '_seen'): return False", '    if False: return False', 'test_v011_f2.py', 'FB-8: תוכן בצורת הרשימה מתקבל בכל שם ובכל מקום'),
    ('ready.py', "out.append(_ok('מסגרת ההחלטה', fa is not None and fa < FRAME_MAX_S,", "out.append(_ok('מסגרת ההחלטה', True,", 'test_v011_f2.py', 'FB-10: מסגרת החלטה בת שעות עוברת את דף המוכנות'),
    ('ops.py', '        if len(prev) and (not len(x) or int(x[0]) > first):', '        if False:', 'test_v011_f2.py', 'FB-10: חלון שנפתח באמצע הפסקה משאיר את הדקות שלה בלי סיבה'),
    ('ops.py', '        k = M >= 1; A, B, M, L0 = A[k], B[k], M[k], L0[k]', '        k = M >= 10; A, B, M, L0 = A[k], B[k], M[k], L0[k]', 'test_v011_f2.py', 'FB-10: הפסקות קצרות מ-10 דקות בלי סיבה'),
    ('ops.py', "np.where(long_, np.where(old, 'unknown', 'asleep'), np.where(old, 'short_old', 'short'))", "np.where(long_, np.where(old, 'unknown', 'asleep'), 'short')", 'test_v011_f2.py', 'FB-10: הדופק הדליל של V0.10 נספר כהפסקות קצרות של היום'),
    ('engine.py', "    if ES('uptime_v2',True): OPS.mark_start(HOME,now=STARTED)", "    if ES('uptime_v2',True): OPS.mark_start(HOME)", 'test_v011_f2.py', 'FB-10: ההפעלה נרשמת בזמן הקריאה ולא בזמן תחילת התהליך'),
    ('engine.py', "    mark_run_start()                     # V0.11 stage 1 (FB-10): before the pulse writes this run's first beat\n", '', 'test_v011_f2.py', 'FB-10: ההפעלה לא נרשמת לפני הדופק הראשון של הריצה'),
    ('engine.py', '        if not pt_: return fn_()', '        if True: return fn_()', 'test_v011_f2.py', 'FB-9: חלק של דף הביצועים שנכשל מפיל את כל הדף'),
    ('engine.py', '        out[\'market\'][\'note\']=f"מצב השוק ותחזית התנודתיות מהחישוב השמור מ-{b_.get(\'saved\')} (לפני ההפעלה). החישוב של היום: "+_job_he(\'brain\',day_)', '        out[\'market\'][\'note\']=f"מהחישוב השמור מ-{b_.get(\'saved\')} (לפני ההפעלה); חישוב חדש רץ היום"', 'test_v011_f2.py', 'FB-9: מצב שוק משוחזר מסתיר שהחישוב של היום נכשל'),
    ('engine.py', "        if b0_.pop('portfolio_pending',None):", '        if False:', 'test_v011_f2.py', 'FB-9: אחרי הפעלה מחדש באמצע החישוב תיק האסטרטגיות "מחושב עכשיו"'),
    ('perf.html', "const w=WHY[id];td.textContent=w||'אין עדיין'", "const w=null;td.textContent=w||'אין עדיין'", 'test_v011_f2.py', 'FB-9: טבלה ריקה בדף הביצועים מציגה "אין עדיין" בלי הסיבה'),
    ('perf.html', 'function part(ids,fn){if(!TRUTH)return fn();try{fn()}', 'function part(ids,fn){return fn();try{fn()}', 'test_v011_f2.py', 'FB-9: חלק אחד של דף הביצועים שנכשל מרוקן את שאר הטבלאות'),
    ('perf.html', "if(TRUTH!==false)note(TB(),'הדף לא קיבל את הנתונים מהבוט ('+e+'). ינוסה שוב בעוד דקה.');", '', 'test_v011_f2.py', 'FB-9: טעינה שנכשלה משאירה את טבלאות דף הביצועים בלי סיבה'),
    ('learning.html', "if(k&&W[k])return nm+': החלק הזה לא נבנה עכשיו ('+W[k]+'). ינוסה שוב בטעינה הבאה של הדף.';", "if(false)return '';", 'test_v011_f2.py', 'FB-9: טבלה בדף הלמידה לא אומרת שהחלק שלה נכשל ולמה'),
    ('learning.html', "if(P&&P.why)return nm+': '+P.why;", "if(false)return '';", 'test_v011_f2.py', 'FB-9: טבלה בדף הלמידה לא אומרת את הסיבה של החלק שלה (עוד לא רץ, כבוי)'),
    ('live.html', 'ss.switch&&ss.needs_approval&&!ss.approved&&ss.sleeve_on?', '!ss.approved&&!ss.real?', 'test_v011_f2.py', 'FB-6: דף החשבון האמיתי מציע את המשפט כשהמתג safety.swing_real כבוי'),
    ('engine.py', "        o['build_parts']=sorted(tm_,key=lambda x_: -x_[1])[:4]", "        o['build_parts']=[]", 'test_v011_f2.py', 'FB-9: דף הביצועים לא אומר איזה חלק שלו איטי'),
    ('ready.py', "_PAIR = r'\\s*\"[^\"\\\\]*\"\\s*:", "_PAIR = r'\\s*\"(?:[^\"\\\\]|\\\\.)*\"\\s*:", 'test_v011_f2.py', 'FB-8: שם עם escape (\\u006bey הוא key) מתקבל ברשימה של האוסף'),
    # V0.11 stage 1, batch F3 (speed and memory on a 4 GB PC: FB-11 the heavy views, FB-12 the money path, FB-13 research beside it, FB-14 memory)
    ('viewcache.py', "                if e['body'] is not None and not e['dirty']:          # stale: at once, computed again in the background (or just made: fresh)", "                if False:", 'test_v011_f3.py', 'FB-11: תצוגה ישנה מחכה לחישוב במקום לענות מיד (בלי stale-while-revalidate)'),
    ('viewcache.py', "            if e['ev'] is not None: return e['ev']", '            pass', 'test_v011_f3.py', 'FB-11: כל בקשה מחשבת את התצוגה הכבדה מחדש (בלי חישוב אחד לתצוגה)'),
    ('viewcache.py', '            ev.wait(max(0., t_end - time.time()))', '            ev.wait()', 'test_v011_f3.py', 'FB-11: בקשה מחכה לתצוגה כבדה בלי תקציב זמן'),
    ('engine.py', "        if self.command=='POST' and ES('view_cache',True): VC.invalidate()", '        pass', 'test_v011_f3.py', 'FB-11: אחרי שינוי בדף התצוגה מוצגת מהזיכרון הישן'),
    ('engine.py', "                    if view_cached(p_): return self.view_(p_,fn_,J,jt,err=lambda e_: J({'ok':False,'error':f'{type(e_).__name__}'}))", '                    pass', 'test_v011_f3.py', 'FB-11: x28, שני הספרים והדירוג מול המטרה מחושבים שוב בתוך הבקשה'),
    ('engine.py', "    request_queue_size=int(ES('http_backlog',64) or 5)", '    request_queue_size=5', 'test_v011_f3.py', 'FB-11: תור החיבורים של שרת הדפים חוזר ל-5'),
    ('engine.py', "        F_=FC1['F'].copy(); F_.iat[-1,F_.columns.get_loc('t1')]=len(b5)-1;", "        F_=FC1['F'].copy();", 'test_v011_f3.py', 'FB-12: התחזית השמורה נשארת עם הנר האחרון של החישוב הקודם (לא זהה לקפואה)'),
    ('engine.py', "    for c_ in ('high','low','close'): h_.update(np.ascontiguousarray(b5[c_].to_numpy(dtype='float64')[:e_]))", '    pass', 'test_v011_f3.py', 'FB-12: נר שתוקן לפני חלון היום לא מחשב את התחזית מחדש'),
    ('engine.py', "        if ES('short_twins_job',True):\n            # V0.11 F3 (FB-12): two more full runs", "        if False:\n            # V0.11 F3 (FB-12): two more full runs", 'test_v011_f3.py', 'FB-12: שני תאומי השורט רצים שוב בתוך נתיב הכסף'),
    ('engine.py', "            if lat_<=60: r_['in60']+=1", "            if lat_<=600: r_['in60']+=1", 'test_v011_f3.py', 'FB-12: תוכנית שבוצעה אחרי יותר מ-60 שניות נספרת כבזמן'),
    ('engine.py', '        rec.update(money_cpu_p95_s=q_(cp_,.95),money_wait_p95_s=q_(wt_,.95),', '        rec.update(', 'test_v011_f3.py', 'FB-12: שורת השירות בלי זמן המעבד וההמתנה של נתיב הכסף'),
    ('health.py', '        try: waited = money_wait(step_only=step_only)', '        try: waited = 0.', 'test_v011_f3.py', 'FB-13: המחקר ממשיך לרוץ ליד נתיב הכסף (נקודת הבדיקה לא מחכה)'),
    ('health.py', '        if rs_: money_wait()                                     # it starts when no money step runs (also the jobs that do not take the slot)', '        pass', 'test_v011_f3.py', 'FB-13: עבודת מחקר מתחילה באמצע נתיב הכסף'),
    ('health.py', '        GATE.update(money_thread=threading.current_thread(), since=time.time(),', '        GATE.update(money_thread=None, since=time.time(),', 'test_v011_f3.py', 'FB-13: נתיב הכסף עצמו מחכה בנקודת בדיקה (החוט שלו לא נרשם)'),
    ('health.py', '            if need > .05:', '            if False:', 'test_v011_f3.py', 'FB-13: בלי תקציב המעבד של המחקר'),
    ('health.py', "        if GATE['mode'] != 'off' and name in RESEARCH: money_wait()", '        pass', 'test_v011_f3.py', 'FB-13: חוטי המחקר של כל שעה מתחילים באמצע נתיב הכסף'),
    ('lablive.py', '                _checkpoint()                                    # V0.11 F3 (FB-13): one rule at a time, never beside the money step', '                pass', 'test_v011_f3.py', 'FB-13: המעבדה מריצה כללים ליד נתיב הכסף'),
    ('engine.py', '            lastb=bar; until=bar+60; SF.clear(); cycle_start(bar); money_done=False; HLT.money_begin()', '            lastb=bar; until=bar+60; SF.clear(); cycle_start(bar); money_done=False', 'test_v011_f3.py', 'FB-13: הנר לא מסמן למחקר שנתיב הכסף רץ'),
    ('health.py', "            if free is not None and float(free) < GATE['ram_mb'] and not (ws and now - float(ws) >= GATE['ram_max_h'] * 3600): why = 'ram'", '            pass', 'test_v011_f3.py', 'FB-14: עבודת מחקר רצה מקובץ הדפדוף כשהזיכרון הפנוי נמוך (בלי שומר הזיכרון)'),
    ('mergebuf.py', '    for p in paths:', '    for p in paths[::-1]:', 'test_v011_f3.py', 'FB-14: בקריאה בחלקים הקובץ הישן דורס את החדש'),
    ('mergebuf.py', '        full[:, 4] = np.where(hv, full[:, 4], 0.); b.gaps', '        b.gaps', 'test_v011_f3.py', 'FB-14: דקות חסרות בקריאה בחלקים בלי נפח 0'),
    ('engine.py', "    m0=stream_base() if ES('stream_load',True) else None", '    m0=None', 'test_v011_f3.py', 'FB-14: הטעינה בהפעלה חוזרת לעותקים המלאים'),
    # V0.11 stage 1, batch F3 fix round (the verifier's findings: the view cache spin, the duty in the heavy slot, the executors' apply, the checkpoints, the held jobs' arguments, x28's chain, the pages, the /api/bar and lag records, view_cache_routes)
    ('viewcache.py', "                failed = ev.is_set() and e['err'] is not None and (e['body'] is None or e['err_gen'] == self.gen)", "                failed = ev.is_set() and e['err'] is not None and e['body'] is None", 'test_v011_f3_fix.py', 'FB-11 (סבב תיקון): תצוגה שנכשלה אחרי POST מחושבת שוב ושוב בתוך הבקשה'),
    ('viewcache.py', '                late = time.time() >= t_end or rounds >= MAX_ROUNDS', '                late = time.time() >= t_end', 'test_v011_f3_fix.py', 'FB-11 (סבב תיקון): תצוגה שמשתנה בכל חישוב נחשבת שוב עד סוף התקציב'),
    ('viewcache.py', "                 dirty=bool(e['dirty']))", '                 dirty=False)', 'test_v011_f3_fix.py', 'FB-11 (סבב תיקון): ערך מלפני שינוי לא מסומן לדף'),
    ('health.py', "and not getattr(CTX, 'slot', False):      # F3 fix round: not in the heavy slot", ':      # F3 fix round: not in the heavy slot', 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): תקציב המעבד ישן בתוך המקום הכבד ועבודה של הספרים מדולגת'),
    ('health.py', "        hold = applied_fn is not None and hs > 0 and GATE['mode'] != 'off'", '        hold = False', 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): המחקר ממשיך בזמן שהמבצעים עוד מבצעים את התוכנית'),
    ('engine.py', '        c_=HLT.money_end(applied_fn=(lambda: plans_applied(cid_)) if cid_ else None)', '        c_=HLT.money_end()', 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): נתיב הכסף לא מחזיק את המחקר עד שהתוכנית בוצעה'),
    ('engine.py', "            if getattr(b_,'stop',False): continue", "            if False: continue", 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): המחקר מחכה למבצע שנעצר עד סוף הגבול בכל נר'),
    ('engine.py', '    if w_>0: HLT.money_wait(w_,step_only=True)', '    if w_>0: HLT.money_wait(w_)', 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): התצוגות של הדפים מחכות גם לביצוע של המבצעים'),
    ('health.py', "    if GATE['mode'] == 'off' or getattr(CTX, 'research', False): return checkpoint()", '    if False: return checkpoint()', 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): נקודת הבדיקה של המחקר לא עוצרת עבודת מחקר'),
    ('r13.py', '        if k_ % 100 == 0: _checkpoint()', '        pass', 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): סבב 13 לא נעצר בתוך חלק'),
    ('obmodel.py', '        _rcheck()                                                # V0.11 F3 fix round (FB-13): one exchange at a time', '        pass  # V0.11 F3 fix round (FB-13): one exchange at a time', 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): מודל ספר הפקודות רץ ליד נתיב הכסף'),
    ('health.py', "        self.latest[name] = (fn, a, kw)                          # F3 fix round: the latest request's arguments", '        pass', 'test_v011_f3_fix.py', 'FB-14 (סבב תיקון): עבודה שהוחזקה רצה על הנתונים של הבקשה הראשונה'),
    ('engine.py', 'while JOBS.run(nm_,fn_,wait=3600,tries=0,_rerun=False) is HLT.DEFERRED:', 'while JOBS.run(nm_,fn_,wait=3600,tries=0) is HLT.DEFERRED:', 'test_v011_f3_fix.py', 'FB-14 (סבב תיקון): השרשרת היומית ממשיכה כשחלק בה מוחזק'),
    ('live.html', 'if(!a||a.computing){setTimeout(accts,3000);return}', '', 'test_v011_f3_fix.py', 'FB-11 (סבב תיקון): דף החשבון מרוקן את שורת החשבונות על "מחושב ברקע"'),
    ('tools.html', 'async function rsave(){if(!RLD){', 'async function rsave(){if(false){', 'test_v011_f3_fix.py', 'FB-11 (סבב תיקון): שמירה לפני שההגדרות נקראו מכבה את הדוח היומי'),
    ('engine.py', "                if getattr(self,'t_acc',None) is not None: bar_latency_note(self.t_acc)", '                pass', 'test_v011_f3_fix.py', 'FB-11 (סבב תיקון): זמן התשובה של /api/bar לא נרשם'),
    ('lablive.py', '        _H.checkpoint(step_only=True)', '        _H.checkpoint()', 'test_v011_f3_fix.py', 'FB-13 (סבב תיקון): המעבדה היומית מחכה גם לביצוע של המבצעים ומאריכה את ההשבתה של הצעד בכל נר'),
    ('health.py', "        if w is None or lag >= w['s'] or time.time() - w['t'] > 86400:", '        if w is None:', 'test_v011_f3_fix.py', 'FB-11 (סבב תיקון): ההשהיה הגרועה של התהליך לא נרשמת'),
    ('engine.py', "        return [r_ for r_ in (ES('view_cache_routes',[]) or []) if r_ not in VCR['loop']]", '        return []', 'test_v011_f3_fix.py', 'FB-11 (סבב תיקון): נתיב ברשימה שאי אפשר לשמור לא מדווח'),
    # V0.11 stage 1, batch F4 (ops, alerts and measurement): FB-15 the critical-event outbox, FB-16 the account loss stop, FB-17 backups and the order-type prompt, FB-18 the safe upgrade, FB-19 the execution measurement, FB-20 the dollar owners
    ('livebot.py', '            if L_: ref = lim_of(c)', "            if L_: ref = c.get('mid')", 'test_v011_f4.py', 'FB-19: הזמנת רמה נמדדת שוב מול האמצע בשליחה (-129 מול 30)'),
    ('livebot.py', "        def stale(c): return (c.get('mid_age') is not None and float(c['mid_age']) > STALE_REF_S) or str(c.get('mid_src') or '') == 'bitstamp'", '        def stale(c): return False', 'test_v011_f4.py', 'FB-19: מחיר שליחה ישן או מ-Bitstamp נחשב בסיס'),
    ('livebot.py', "        def fee_of(c): return float(F['maker'] if c.get('rest') is True else F['taker'])", "        def fee_of(c): return float(F['declared'][-1])", 'test_v011_f4.py', 'FB-19: המודל לוקח את עמלת ה-taker המוצהרת ולא את הנמדדת'),
    ('livebot.py', "        def slip(c, ref): return ((c['px'] / ref - 1) if c['side'] == 'buy' else (1 - c['px'] / ref)) * 1e4", "        def slip(c, ref): return (c['px'] / ref - 1) * 1e4", 'test_v011_f4.py', 'FB-19: הסימן של מכירה הפוך'),
    ('livebot.py', "        if prev.get('bal') is None or prev.get('bal') == k_:", '        if False:', 'test_v011_f4.py', 'FB-20: דולרים בלי בעלים בקריאה אחת (מרוץ) מתריעים'),
    ('livebot.py', "        if un > tol: add('none', 'exchange', un, 'מוחזק בבורסה בלי פקודה פתוחה שנמצאה')", '        pass', 'test_v011_f4.py', 'FB-20: דולרים שהבורסה מחזיקה בלי פקודה לא מקבלים "בלי בעלים"'),
    ('livebot.py', "            if gov is not None and not gov: add('none', 'bot', rv, ", "            if False: add('none', 'bot', rv, ", 'test_v011_f4.py', 'FB-20: דולרים שמורים לבקשה שלא קיימת נחשבים של בקשה'),
    ('livebot.py', "        if mode == 'shadow': self._block('loss_stop_would', '(צל) ' + why, sleeve=sleeve, side='buy'); return None", "        if mode == 'shadow': return ('loss_stop', why)", 'test_v011_f4.py', 'FB-16: עצירת ההפסד בצל חוסמת כניסות'),
    ('livebot.py', '        return float(v7) / sc if float(t) * sc > float(v7) + 1e-12 and sc > 0 else None', '        return float(v7) / sc if sc > 0 else None', 'test_v011_f4.py', 'FB-16: עצירת ההפסד מעלה ליבה שמתחת ל-V7ns'),
    ('livebot.py', "            dev = ((float(cap) if cap is not None else float(ct)) * sc - float(v7)) * dl * eq / float(q['mid'])", '            dev = 0.', 'test_v011_f4.py', 'FB-16: הסטייה של הליבה מ-V7ns לא נמדדת'),
    ('livebot.py', "            if str(value) == 'on' and not _ls: return dict(ok=False, error='אכיפת עצירת ההפסד רק בכפתור בדף הבקרה (באישור בלחיצה)')", "            if False: return dict(ok=False, error='')", 'test_v011_f4.py', 'FB-16: אכיפה דרך מתג הבטיחות הכללי בלי הכפתור'),
    ('livebot.py', "        if m == 'on' and not _consent('loss_stop', confirm): return dict(ok=False, error=_consent_err('loss_stop'), need_confirm=True)", '        if False: return dict(ok=False)', 'test_v011_f4.py', 'FB-16: אכיפה בלי האישור בלחיצה'),
    ('livebot.py', "        if not L.get('breached') and lim > 0 and dd >= lim:", "        if not L.get('breached') and lim > 0 and dd >= lim * 100:", 'test_v011_f4.py', 'FB-16: הגבול לא נאכף (פי 100)'),
    ('outbox.py', "            self.st['unsent'].append(e)", '            pass', 'test_v011_f4.py', 'FB-15: אירוע קריטי לא נשמר בתיבת היציאה'),
    ('outbox.py', "e['next'] = round(now + min(MAX_RETRY_S, RETRY_S * 2 ** (e['tries'] - 1)), 1)", "e['next'] = round(now, 1)", 'test_v011_f4.py', 'FB-15: ניסיון חוזר בלי מרווח שגדל'),
    ('engine.py', '    try: e_=OB.put(kind,t,queued=tg_configured(),note=nt_); OBW.set()', '    try: OBW.set()', 'test_v011_f4.py', 'FB-15: התראה קריטית חוזרת לתור שנזרק בלי טלגרם'),
    ('livebot.py', '            if cf_ is not None: cf_(ck_, t_)', '            if False: cf_(ck_, t_)', 'test_v011_f4.py', 'FB-15: עצירה של חשבון לא מגיעה לתיבת היציאה'),
    ('engine.py', "jobs=JOBS.running,**({'alerts':OB.banner()} if ES('alert_outbox',True) else {}))),jt)", 'jobs=JOBS.running)),jt)', 'test_v011_f4.py', 'FB-15: הבאנר לא מוצג בדפים'),
    ('engine.py', '    if not TG_TOKEN_RE.match(token): return dict(ok=False,', '    if False: return dict(ok=False,', 'test_v011_f4.py', 'FB-15: טוקן לא תקין נשמר'),
    ('tools.py', "        if not v.get('ok'): raise RuntimeError('הגיבוי נכתב אבל לא נפתח תקין: ' + str(v.get('why')))", '        pass', 'test_v011_f4.py', 'FB-17: גיבוי שלא נפתח נשמר כאילו הוא תקין'),
    ('tools.py', "            if target is not None and rel != 'config.json':", '            if False:', 'test_v011_f4.py', 'FB-17: קובץ גדול נקרא כולו לזיכרון בגיבוי האוטומטי'),
    ('tools.py', "include_keys=bool(BACKUP_CFG.get('auto_keys'))", 'include_keys=True', 'test_v011_f4.py', 'FB-17: הגיבוי האוטומטי כולל את המפתחות בלי שביקשו'),
    ('engine.py', "    if now<BKS_['next']: return None", '    if False: return None', 'test_v011_f4.py', 'FB-17: אחרי כשל הגיבוי מנוסה שוב מיד, בכל דקה'),
    ('live.html', "const show=s.mode==='live'&&!(ev&&ev.t);", 'const show=false;', 'test_v011_f4.py', 'FB-17: דף החשבון לא מציע את אימות הביצוע'),
    ('upgrade.py', '        if not bk_.get(\'ok\'): out(f"  הגיבוי של המצב לפני השדרוג נכשל ({bk_.get(\'error\')}). לא שודרג דבר."); return 4', '        pass', 'test_v011_f4.py', 'FB-18: שדרוג בלי גיבוי תקין של המצב'),
    ('upgrade.py', '        _swap_undo(old_root, keep, moved_, copied_, out)                 # V0.11 F4 (FB-18): never half of each version', '        pass', 'test_v011_f4.py', 'FB-18: שדרוג שנכשל באמצע משאיר חצי מכל גרסה'),
    ('upgrade.py', "                off_new = turn_live_off(os.path.join(stage_, 'state'))", '                off_new = 0', 'test_v011_f4.py', 'FB-18: חזרה עם המצב הקודם משאירה כסף אמיתי דלוק'),
    ('upgrade.py', '        lk = ILK.acquire(root, wait_s=0)\n        if lk is None: out(', '        lk = ILK.UNAVAILABLE\n        if lk is None: out(', 'test_v011_f4.py', 'FB-18: חזרה לגרסה קודמת בזמן שהמנוע של התיקייה רץ'),
    ('guardian.py', "        if not ok and self._outbox_on(c):", '        if False:', 'test_v011_f4.py', 'FB-15: התראה של השומר שלא נשלחה הולכת לאיבוד'),
    # V0.11 stage 1, batch F4 fix round (the verifier's findings): FB-15 warn mode's alarms, the guardian's switch, the bursts and duplicates; FB-16 the governance
    # of leaving 'on', the limits, 'on' stopping every buy of the sleeves, the core experiment; FB-16/20 the gap ledger's kinds; FB-17 failures in a row, free space,
    # big files, old parts; FB-18 the staged --with-state, the cut upgrade, the lock while swapping, ROLLBACK.cmd; FB-19 the zero division; FB-20 the gov hint, the double count
    ('livebot.py', '            with self.lock: self._warn(kind, reason, crit=CRIT_WARN.get(kind))', '            with self.lock: self._warn(kind, reason)', 'test_v011_f4_fix.py', 'FB-15: במצב warn אי-התאמה בספרים ושווי מתחת לרצפה לא מגיעים לתיבת היציאה'),
    ('livebot.py', "push=True, crit='loss')      # F4 fix round (FB-15): a real-money loss", 'push=True)', 'test_v011_f4_fix.py', 'FB-15: שווי מתחת לקו האזהרה לא קריטי'),
    ('livebot.py', '            ck_ = (crit or CRIT_CODE.get(code) or CRIT_KIND.get(kind))', '            ck_ = (CRIT_CODE.get(code) or CRIT_KIND.get(kind))', 'test_v011_f4_fix.py', 'FB-15: _event מתעלם מסוג האירוע הקריטי שנמסר לו'),
    ('guardian.py', "            if isinstance(x, dict) and x.get('v') is not None: v = bool(x['v'])", '            pass', 'test_v011_f4_fix.py', 'FB-15: השומר קורא את המתג רק מ-config.json (כיבוי בדף לא עוצר אותו)'),
    ('outbox.py', '        with self.lock:              # F4 fix round: one reader at a time', '        if True:', 'test_v011_f4_fix.py', 'FB-15: שני קוראים של קובץ השומר שומרים כל שורה פעמיים'),
    ('outbox.py', '                due = due[:int(limit)]', '                pass', 'test_v011_f4_fix.py', 'FB-15: כפתור הבדיקה שולח את כל תיבת היציאה בבת אחת'),
    ('outbox.py', "                if not any(u['id'] == e['id'] for u in self.st['unsent']): continue", '                pass', 'test_v011_f4_fix.py', 'FB-15: אירוע שהתור מסר באמצע נשלח שוב'),
    ('outbox.py', "        with self.lock: return any(e.get('by') == 'outbox' and e.get('id') == eid for e in self.st.get('sent') or [])", '        return False', 'test_v011_f4_fix.py', 'FB-15: אירוע שתיבת היציאה שלחה נשלח שוב מהתור'),
    ('engine.py', '            if oid_ is not None and OB.sent_itself(oid_): continue', '            if False: continue', 'test_v011_f4_fix.py', 'FB-15: התור של טלגרם שולח שוב אירוע שתיבת היציאה כבר שלחה'),
    ('engine.py', "    if (e_ or {}).get('id') is not None: m_=TGMsg(m_); m_.ob_id=e_['id']", '    pass', 'test_v011_f4_fix.py', 'FB-15: ההודעה בתור לא מסומנת באירוע של תיבת היציאה'),
    ('engine.py', "    if ES('alert_outbox',True):              # F4 fix round: off = stage 0 (the guardian's file is not read)", '    if True:', 'test_v011_f4_fix.py', 'FB-15: הדף קורא את קובץ השומר גם כשהמתג כבוי'),
    ('engine.py', "                n_=OB.pump(force=True,limit=OBX.FORCE_MAX) if ok_ and ES('alert_outbox',True) else 0", "                n_=OB.pump(force=True) if ok_ and ES('alert_outbox',True) else 0", 'test_v011_f4_fix.py', 'FB-15: כפתור הבדיקה שולח הכול בבקשה אחת'),
    ('livebot.py', '        if side == \'buy\' and sleeve in LS_SLEEVES and self._ls_on_breached():', '        if False:', 'test_v011_f4_fix.py', 'FB-16: באכיפה אחרי חציה קנייה של שרוול (מרדף, שליחה חוזרת) יוצאת'),
    ('livebot.py', "        if mode == 'on' and L.get('breached'): self._ls_cancel_buys()", '        pass', 'test_v011_f4_fix.py', 'FB-16: באכיפה אחרי חציה כניסה של תנודה שממתינה נשארת'),
    ('livebot.py', "code='loss_stop_breach', crit='loss' if mode == 'on' else None,", "code='loss_stop_would', crit='loss' if mode == 'on' else None,", 'test_v011_f4_fix.py', 'FB-16: החציה נרשמת כחסימת קנייה בגודל הירידה'),
    ('livebot.py', '        return min(max(x_ if x_ == x_ else float(V006_SAFE[key][0]), lo_), hi_)', '        return x_', 'test_v011_f4_fix.py', 'FB-16: גבול 0 מקובץ (0% ו-0$) אף פעם לא נחצה'),
    ('livebot.py', "            if up_ and self._ls_mode() == 'on': return dict(ok=False,", '            if False: return dict(ok=False,', 'test_v011_f4_fix.py', 'FB-16: הרחבת הגבול בזמן אכיפה'),
    ('livebot.py', '            if not (lo_ <= x_ <= hi_): return dict(', '            if False: return dict(', 'test_v011_f4_fix.py', 'FB-16: גבול של עצירת ההפסד מחוץ לטווח מתקבל'),
    ('livebot.py', "            if self._ls_mode() == 'on' and str(value) != 'on' and not _ls: return dict(", '            if False: return dict(', 'test_v011_f4_fix.py', 'FB-16: יציאה מאכיפה דרך מתג הבטיחות הכללי'),
    ('livebot.py', "        if self._ls_mode() == 'on' and m != 'on' and len(str(reason or '').strip()) < 4:", '        if False:', 'test_v011_f4_fix.py', 'FB-16: יציאה מאכיפה בלי סיבה'),
    ('livebot.py', "            if xb is not None: dev = xb - float(v7) * dl * eq / float(q['mid'])", '            pass', 'test_v011_f4_fix.py', 'FB-16: ניסוי בליבה לא נמדד'),
    ('livebot.py', '            try: want = self._ls_exp_cap(want, eq, q)', '            try: pass', 'test_v011_f4_fix.py', 'FB-16: ניסוי בליבה מעל V7ns לא יורד באכיפה'),
    ('engine.py', "    if g_=='on' and gov_delay_on():", '    if False:', 'test_v011_f4_fix.py', 'FB-16: יציאה מאכיפה חלה מיד גם כשההמתנה של 24 השעות דלוקה'),
    ('engine.py', "            elif k_.startswith('loss_stop:'): r_=_gov_loss_stop_apply(k_,p_)", '            elif False: pass', 'test_v011_f4_fix.py', 'FB-16: בקשה שהמתינה 24 שעות לא מופעלת'),
    ('engine.py', "ALG.append(HOME,'would_wait',dict(what='loss_stop',", "ALG.append(HOME,'would_wait',dict(what='x',", 'test_v011_f4_fix.py', 'FB-16: בצל לא נרשם "היה ממתין"'),
    ('engine.py', "    if sc_=='live' and k_=='loss_stop': return None", '    pass', 'test_v011_f4_fix.py', 'FB-16: מתג הבטיחות הכללי יוצר בקשה ליציאה מאכיפה'),
    ('gapaudit.py', "        hard = [c for c in codes if c not in cuts and (GATES.get(c) or {}).get('kind') not in ('would', 'note')]", '        hard = [c for c in codes if c not in cuts]', 'test_v011_f4_fix.py', 'FB-16: רישום צל נחשב בפער כחסימה'),
    ('gapaudit.py', "        if (GATES.get(code) or {}).get('kind') == 'note': continue", '        pass', 'test_v011_f4_fix.py', 'FB-20: רישום (חציה, דולרים בלי בעלים) מתומחר כקנייה שנחסמה'),
    ('livebot.py', '        O = self.usd_owners(b, gov=self._gov_hint()); self.st[\'usd_owners\'] = O', "        O = self.usd_owners(b); self.st['usd_owners'] = O", 'test_v011_f4_fix.py', 'FB-20: שמירה בלי בקשה ממתינה נחשבת של בקשה'),
    ('engine.py', "        try: b_.gov_hint=(float(b_.clock()),{'harvest_real':True} if on_ else {})", '        try: pass', 'test_v011_f4_fix.py', 'FB-20: המנוע לא מוסר לחשבון אם בקשה ממתינה'),
    ('livebot.py', "            if r.get('mine') and (self.st['orders'].get(r.get('cid') or '') or {}).get('bal_n') == ubk_: continue", '            pass', 'test_v011_f4_fix.py', 'FB-20: קנייה שנשלחה אחרי קריאת היתרה נספרת פעמיים'),
    ('live.html', "rows('usd_owners',UO.rows,", "rows('usd_ownersX',UO.rows,", 'test_v011_f4_fix.py', 'FB-20: טבלת הבעלים לא מוצגת בדף'),
    ('livebot.py', 'cost_bp=None if not B or W <= 0 else', 'cost_bp=None if not B else', 'test_v011_f4_fix.py', 'FB-19: חלוקה באפס בשורות בלי ערך'),
    ('tools.py', 'oks=int(st.get(\'oks\') or 0) + 1, fails=0, retry_s=None)', "oks=int(st.get('oks') or 0) + 1, retry_s=None)", 'test_v011_f4_fix.py', 'FB-17: מספר הכשלים מצטבר ולא ברצף'),
    ('tools.py', '        if free_ is not None and free_ < need_: raise OSError(', '        if False: raise OSError(', 'test_v011_f4_fix.py', 'FB-17: גיבוי נכתב לדיסק כמעט מלא'),
    ('tools.py', '                        cp_ = _snap_copy(full, target)', '                        cp_ = None', 'test_v011_f4_fix.py', 'FB-17: קובץ גדול פתוח כל זמן הדחיסה'),
    ('tools.py', '                if now - os.path.getmtime(os.path.join(bdir, f)) > 3600: os.remove(os.path.join(bdir, f))', '                pass', 'test_v011_f4_fix.py', 'FB-17: קובץ .part ישן נשאר לתמיד'),
    ('tools.py', '    return 60. * float(BACKUP_CFG.get(\'retry_min\', 20) or 20) * min(2 ** max(int(fails or 1) - 1, 0), 8)', "    return 60. * float(BACKUP_CFG.get('retry_min', 20) or 20)", 'test_v011_f4_fix.py', 'FB-17: ניסיון חוזר בלי מרווח שגדל'),
    ('upgrade.py', "            if os.path.isdir(os.path.join(root, 'state')): off_now = turn_live_off(os.path.join(root, 'state'))", '            pass', 'test_v011_f4_fix.py', 'FB-18: עצירה באמצע החזרה עם המצב משאירה כסף אמיתי דלוק'),
    ('upgrade.py', "                shutil.rmtree(stage_, ignore_errors=True)\n                out(f'הכנת המצב", "                out(f'הכנת המצב", 'test_v011_f4_fix.py', 'FB-18: מצב שחולץ בחלקו נשאר בתיקייה'),
    ('upgrade.py', "    if not r or r.get('status') not in ('done', 'moving'):", "    if not r or r.get('status') != 'done':", 'test_v011_f4_fix.py', 'FB-18: שדרוג שנקטע באמצע לא ניתן להחזרה'),
    ('upgrade.py', '    hl_ = _swap_hold(old_root) if su_ else None', '    hl_ = None', 'test_v011_f4_fix.py', 'FB-18: חזרה באמצע שדרוג שרץ'),
    ('upgrade.py', "                    if d == 'ROLLBACK.cmd': continue", '                    pass', 'test_v011_f4_fix.py', 'FB-18: ROLLBACK.cmd מוחלף בזמן שהוא רץ'),
    ('upgrade.py', '    if lv_ and not with_state:', '    if False:', 'test_v011_f4_fix.py', 'FB-18: אין אזהרה כשחוזרים עם מסחר אמיתי דלוק'),
    ('upgrade.py', "        try: record_install(root, rolled_back_from=r.get('to'))", "        try: record_install(root, upgraded_from=r.get('to'))", 'test_v011_f4_fix.py', 'FB-18: חזרה נרשמת כשדרוג'),
    ('upgrade.py', "    lv_ = _live_accounts(os.path.join(root, 'state')) if ok else 0", '    lv_ = 0', 'test_v011_f4_fix.py', 'FB-18: כרטיס הבקרה לא מזהיר כשהמסחר האמיתי דלוק'),
    ('ROLLBACK.cmd', 'findstr /c:"--rollback" "%HERE%app\\upgrade.py" >nul 2>nul\n', '', 'test_v011_f4_fix.py', 'FB-18: ROLLBACK.cmd מריץ תוכנה בלי --rollback'),
    # V0.11 stage 1, batch MB1A (mechanism foundations I): M1 the typed switch registry, M7 the persisted guard state, T4 the audit journal, approvals and manifest, T3's renewal list
    ('policy.py', '    if (lo is not None and x < lo) or (hi is not None and x > hi):', '    if False:', 'test_v011_mb1a.py', 'M1: בדיקת הטווח של מתג הוסרה (kill_orders_h=0 מתקבל, E46)'),
    ('policy.py', "    if c is not None and float(order.get('usd') or 0) > c: out.append('max_order_usd')", "    if c is not None and float(order.get('usd') or 0) < c: out.append('max_order_usd')", 'test_v011_mb1a.py', 'M1: השוואה הפוכה בגבול: הידוק מתיר פקודה שהגבול הרופף דחה'),
    ('engine.py', "    if m_=='shadow' or not gov_delay_on():", '    if True:', 'test_v011_mb1a.py', 'M1: כיבוי מתג בטיחות חל מיד גם כשההמתנה של 24 השעות דלוקה (switch_gov)'),
    ('livebot.py', "                if reg_ == 'on': return dict(ok=False, code=r_['code'], error=r_['error'])", '                pass', 'test_v011_mb1a.py', 'M1: set_safety מקבל ערך מחוץ להגדרה (E45/E46)'),
    ('livebot.py', "                if key != 'loss_stop' and PL.loosens('live.safety.' + key, cur, value) and len(str(reason or '').strip()) < 4: return self._need_reason(key, cur, value)", '                pass', 'test_v011_mb1a.py', 'M1: הרחבה של גבול בטיחות בלי סיבה'),
    ('engine.py', "            elif reg_=='on': v_=r0_['value']\n        if bool_: v_=bool(v_); cur_=bool(ES(k_,True))", "            elif False: v_=r0_['value']\n        if bool_: v_=bool(v_); cur_=bool(ES(k_,True))", 'test_v011_mb1a.py', 'M1: מתג מנוע מקבל את הטקסט "false" כדלוק (בלי בדיקת הטיפוס)'),
    ('guardian.py', "            if k == 'every_s' and m == 'on' and not ((PL._num(v) or 0) > 0): self.cfg['every_s'] = DEF['every_s']", '            pass', 'test_v011_mb1a.py', 'M1: השומר רץ בלולאה בלי הפסקה (every_s=0)'),
    ('tradestate.py', '    if g0 is None and since is None:', '    if False:', 'test_v011_mb1a.py', 'M7: הפעלה ראשונה על קובץ מצב של שלב 0 נחשבת פגומה (עוברת להקטנה בלבד)'),
    ('tradestate.py', '    if older or not valid(g0):', '    if older:', 'test_v011_mb1a.py', 'M7: חלק פגום של מצב השומרים נטען כמו שהוא (בלי בנייה מחדש)'),
    ('tradestate.py', '        for x in (journal(t_from) if journal is not None else []):', '        for x in []:', 'test_v011_mb1a.py', 'M7: נפילה לעותק קודם בלי השינויים שביומן אחריו'),
    ('livebot.py', "            try: data = json.dumps(self.st, ensure_ascii=False, default=str).encode('utf-8')      # serialised first: a failure leaves every file as it was", "            try: data = json.dumps({k: v for k, v in self.st.items() if k != 'guard_state'}, ensure_ascii=False, default=str).encode('utf-8')", 'test_v011_mb1a.py', 'M7: מצב השומרים לא נכתב באותה כתיבה של הספרים'),
    ('tradestate.py', '    g = copy.deepcopy(g0); ops = advance(g, now, alive)', "    g = copy.deepcopy(g0); g['overrides'] = {}; g['holds'] = {}; ops = advance(g, now, alive)", 'test_v011_mb1a.py', 'M7: תפוגות של עקיפות והחזקות נטענות כ"אין" אחרי הפעלה מחדש'),
    ('tradestate.py', "    for e in (g.get('ewma') or {}).values(): _decay(e, now)", '    pass', 'test_v011_mb1a.py', 'M7: EWMA נטען בלי דעיכה לפי הזמן שעבר'),
    ('tradestate.py', "        if ok:\n            g['causes'].pop(k, None)", "        if True:\n            g['causes'].pop(k, None)", 'test_v011_mb1a.py', 'M7: סיבה מתבטלת בתום ה-TTL גם כשמי שהעלה אותה לא חי'),
    ('tradestate.py', "            if r.get('src') != src or r.get('op') != 'add' or r.get('kind') not in KINDS or not r.get('cause') or str(r.get('cause')) == 'guard_fallback':", "            if r.get('src') != src or r.get('kind') not in KINDS or not r.get('cause'):", 'test_v011_mb1a.py', 'M7: דרישה של השומר או המנוע מסירה הגבלה או קובעת guard_fallback'),
    ('auditlog.py', "            if _hash(prev, o) != h: return dict(ok=False, n=n, head=prev, bad=i, why='תוכן השורה שונה מהגיבוב שלה')", '            pass', 'test_v011_mb1a.py', 'T4: בדיקת השרשרת לא מחשבת את הגיבוב של כל שורה (שורה ישנה שנערכה עוברת)'),
    ('auditlog.py', "    if by != 'user': return dict(ok=False, code='not_user', error='אישור נרשם רק מהדף שלך')", '    if False: return dict(ok=False)', 'test_v011_mb1a.py', 'T4: אישור נרשם גם בשם הסמכות או ה-AI'),
    ('livebot.py', "            self._approve_page('safety', {key: value, 'was': cur, 'reason': str(reason or '')[:120]})      # V0.11 stage 1 (MB1A, T4)", '            pass', 'test_v011_mb1a.py', 'T4: שינוי מתג בדף בלי רשומת אישור (נראה כשינוי בדרך אחרת)'),
    ('engine.py', "            if b_.st.get('mode')=='live': b_._block('manifest_would',txt_,sleeve='*',side='buy')", "            if b_.st.get('mode')=='live': b_.st['mode']='off'", 'test_v011_mb1a.py', 'T4: אישור שממתין אחרי שדרוג מכבה את הכסף האמיתי'),
    ('auditlog.py', "        if P.get('key') == key: return dict(state='pending', would=would, diff=d, new=False)", '        pass', 'test_v011_mb1a.py', 'T4: אותו הבדל בטביעה נרשם שוב בכל בדיקה'),
    ('auditlog.py', "            cons = [last_] if last_ is not None and last_.get('how') in ('click', 'ticket') else []", '            cons = [last_] if last_ is not None else []', 'test_v011_mb1a.py', 'T3: רשימת החידוש כוללת מסלול שהסמכות הפעילה במשפט שסיפקה לעצמה'),    # V0.11 stage 1, batch MB1B (mechanism foundations II): the development-rule bots D1, D2, D6, D9 (tools/ci/) and X2's PREREG check and trial counting
    ('tools/ci/privscan.py', "        for m in TG.finditer(line): add('telegram_token', 'keys', i, m.group(0))", '        pass', 'test_v011_mb1b.py', 'D1: כלל טוקן הטלגרם כבוי (טוקן בקובץ לא נתפס)'),
    ('tools/ci/frozencheck.py', '        try: ok = sha256_file(p) == h', '        try: ok = True', 'test_v011_mb1b.py', 'D2: השוואת הגיבוב של הקבצים הקפואים תמיד "שווה"'),
    ('tools/ci/suitegate.py', "    return bool(row.get('timeout'))", '    return False', 'test_v011_mb1b.py', 'D6: פסק זמן נחשב כהצלחה'),
    ('tools/ci/suitegate.py', "        if t['total'] < int(floor.get('total') or 0): add(", '        if False: add(', 'test_v011_mb1b.py', 'D6: מספר הבדיקות יורד בלי שהשער מכשיל'),
    ('checkrun.py', "        return dict(pass_=0, fail=1, secs=round(time.time() - t0, 1), lines=[f'FAIL timeout: more than {timeout} seconds'], code=None, timeout=True)",
     '        return dict(pass_=0, fail=0, secs=round(time.time() - t0, 1), lines=[], code=None)', 'test_v011_mb1b.py', 'D6: קובץ שנגמר לו הזמן נרשם כעבר'),
    ('tools/ci/tmpleak.py', '    outside = [n for n in new if not is_run_root(n)]', '    outside = []', 'test_v011_mb1b.py', 'D9: בודק הדליפה מתעלם מפריטים מחוץ לתיקייה של ההרצה'),
    ('tools/ci/tmproot.py', "            for k in ('TMPDIR', 'TEMP', 'TMP'): e[k] = p", '            pass', 'test_v011_mb1b.py', 'D9: הבדיקות לא מקבלות את התיקייה הזמנית של ההרצה (TMPDIR) והתיקיות שלהן נשארות'),
    ('checkrun.py', '            if sub: R.remove_sub(sub)', '            pass', 'test_v011_mb1b.py', 'D9: מה שקובץ בדיקה השאיר לא מתרוקן אחריו (התיקייה של ההרצה גדלה לאורך כל ההרצה)'),
    ('tools/ci/tmproot.py', '        if not m or not os.path.isdir(p) or not is_root(p): continue', '        if not m or not os.path.isdir(p): continue', 'test_v011_mb1b.py', 'D9: ניקוי התיקיות הישנות מוחק תיקייה בלי הסימן של הבדיקות'),
    ('tests/mutate.py', '            if sub: env.update(' + "{k: os.path.join(sub, 'tmp') for k in ('TMPDIR', 'TEMP', 'TMP')})", '            pass', 'test_v011_mb1b.py', 'D9: הבדיקות של מוטציה כותבות לתיקייה הזמנית של המערכת'),
    ('trials.py', "        if mode == 'on': raise PreregRefused('no_prereg' if label in (None, 'confirmatory') else 'no_label')", '        pass', 'test_v011_mb1b.py', 'X2: ריצת מחקר בלי רישום מוקדם (PREREG) רצה'),
    ('trials.py', "hit = next((x for x in B if x['sha'].startswith(want)), None)", 'hit = B[0]', 'test_v011_mb1b.py', 'X2: קטע ששונה אחרי הרישום המוקדם מתקבל (בלי בדיקת הגיבוב)'),
    ('trials.py', "    if old:\n        key = f'{k}|rerun{len(old)}'", "    if False:\n        key = f'{k}|rerun{len(old)}'", 'test_v011_mb1b.py', 'X2: ריצה חוזרת לא נספרת'),
    ('trials.py', '                if os.path.getsize(self.path) != self._sz: self._rows = None', '                pass', 'test_v011_mb1b.py', 'X2: ריצה שנרשמה ביומן מתוך המפעל לא נספרת ביומן של המנוע עד הפעלה מחדש'),
    ('factory.py', '        run_ = self._trial_run(idea, px)', '        run_ = None', 'test_v011_mb1b.py', 'X2: הבדיקה היומית של המפעל לא נספרת ביומן הניסיונות'),
    ('engine.py', "    if k_=='hygiene': TRLM.set_hygiene(v_)", '    pass', 'test_v011_mb1b.py', 'X2: שינוי מתג ההיגיינה בדף לא מגיע לריצות המחקר'),
    ('tools/ci/prereg_order.py', '        if not any(before(p, rc) for p in pc):', '        if False:', 'test_v011_mb1b.py', 'X2: תוצאה שנשמרה לפני הרישום המוקדם עוברת ב-CI'),
    ('upgrade.py', "    return PROGRAM + (PROGRAM_TOOLS if _cont_cfg(home, 'upgrade_tools', True) is not False else ())", '    return PROGRAM', 'test_v011_mb1b_fix.py', 'MB1B-fix: השדרוג במקום לא מעתיק את tools/ (הבוטים, התיקייה הזמנית של הבדיקות ורצפת הדיסק לא מגיעים למחשב)'),
    ('upgrade.py', '                if d in PROGRAM_TOOLS and os.path.isdir(a) and not os.path.exists(os.path.join(aside, d)):', '                if False:', 'test_v011_mb1b_fix.py', 'MB1B-fix: חזרה לגרסה הקודמת משאירה את tools/ שהשדרוג הוסיף'),
    ('tools/ci/privscan.py', "TG = re.compile(r'(?:(?<=[Bb][Oo][Tt])|(?<![A-Za-z0-9:]))\\d{8,10}:[A-Za-z0-9_-]{35}(?![\\w-])')", "TG = re.compile(r'(?<![\\w:/])\\d{8,10}:[A-Za-z0-9_-]{35}(?![\\w-])')", 'test_v011_mb1b_fix.py', 'D1-fix: טוקן טלגרם בתוך כתובת ה-API (bot<טוקן>/sendMessage) לא נתפס'),
    ('tools/ci/privscan.py', '        if bare:                    # in a Python file', '        if False:                    # in a Python file', 'test_v011_mb1b_fix.py', 'D1-fix: סוד בלי מרכאות (set X=... בקובץ cmd, שורת env, YAML) לא נתפס'),
    ('tools/ci/privscan.py', "            if not _chat_mock(m.group(2)): add('telegram_chat_id'", "            if False: add('telegram_chat_id'", 'test_v011_mb1b_fix.py', 'D1-fix: מזהה צ׳אט של טלגרם לא נתפס'),
    ('tools/ci/privscan.py', "HOMEP = re.compile(r'(?<![\\w.~])/(home|Users)/([A-Za-z][A-Za-z0-9._-]{1,40})(?![A-Za-z0-9_-])')", "HOMEP = re.compile(r'(?<![\\w.~])/(home|Users)/([A-Za-z][A-Za-z0-9._-]{1,40})(?=/)')", 'test_v011_mb1b_fix.py', 'D1-fix: נתיב בית בלי לוכסן בסוף לא נתפס'),
    ('tools/ci/privscan.py', '    if a[0] <= 9 and a[1] <= 9 and a[2] <= 99: return False', '    if a[0] <= 9 and a[1] <= 9: return False', 'test_v011_mb1b_fix.py', 'D1-fix: כתובת שחלקיה הראשונים קטנים (והשלישי 100 ומעלה) נחשבת מספר גרסה'),
    ('tools/ci/privscan.py', "r'(?:^|[^a-z])(?:v|version|", "r'(?:v|version|", 'test_v011_mb1b_fix.py', 'D1-fix: כתובת אחרי מילה שנגמרת ב-r (server) נחשבת מספר גרסה'),
    ('tools/ci/privscan.py', '        for m in EMAIL.finditer(line):', '        if data: continue\n        for m in EMAIL.finditer(line):', 'test_v011_mb1b_fix.py', 'D1-fix: דוא"ל בקובצי נתונים לא נבדק'),
    ('tools/ci/privscan.py', "        if data and ext != '.jsonl': continue", '        if data: continue', 'test_v011_mb1b_fix.py', 'D1-fix: כתובת IP ברשומות jsonl לא נבדקת'),
    ('ready.py', "(t.get('_total') or 0) > 0 and not st_,", "(t.get('_total') or 0) > 0,", 'test_v011_mb1b_fix.py', 'D9-fix: הרצה שרצפת הדיסק עצרה באמצע מוצגת ירוקה בדף המוכנות'),
    ('tools/ci/suitegate.py', "    if res.get('_stopped'):", '    if False:', 'test_v011_mb1b_fix.py', 'D6-fix: שער החבילה מעביר הרצה שנעצרה באמצע'),
    ('tools/ci/suitegate.py', "or not rows_of(res) or res.get('_stopped'): return None", 'or not rows_of(res): return None', 'test_v011_mb1b_fix.py', 'D6-fix: הרצה שנעצרה באמצע מעלה את רצפת הבדיקות'),
    ('tools/ci/frozencheck.py', '    if note: F.append(note)', '    pass', 'test_v011_mb1b_fix.py', 'D2-fix: בסיס ריק או של אפסים עובר בשקט'),
    ('tools/ci/frozencheck.py', "        flt = ['--diff-filter=MDRTCUXB'] if additions != 'flag' else []", '        flt = []', 'test_v011_frozendiff.py', 'D2 (#63): קובץ קפוא שרק נוסף בהשוואה לבסיס מסומן שוב כשינוי'),
    ('tools/ci/suitegate.py', '    if env in envs and isinstance(envs[env], dict): return envs[env], None', "    if env in envs and isinstance(envs[env], dict): return {k: v for k, v in floor.items() if k != 'envs'}, None", 'test_v011_suiteenv.py', 'D6 (#63+): ריצת CI נשפטת שוב מול רצפת הסביבה המלאה'),
    ('tools/ci/suitegate.py', "    return None, dict(rule='no_env_floor'", "    return {k: v for k, v in floor.items() if k != 'envs'}, dict(rule='no_env_floor'", 'test_v011_suiteenv.py', 'D6 (#63+): סביבה בלי רצפה משלה שואלת את הרצפה העשירה יותר'),
    ('tools/ci/suitegate.py', "        envs = dict(whole.get('envs') or {}); new = _raised(dict(envs.get(env) or {}), res); envs[env] = new; whole = dict(whole, envs=envs)", "        new = _raised({k: v for k, v in whole.items() if k != 'envs'}, res); whole = dict(whole, **new)", 'test_v011_suiteenv.py', 'D6 (#63+): העלאת רצפה של סביבה מעלה את הרצפה הראשית'),
    ('tools/ci/suitegate.py', "    return 'ci' if (environ if environ is not None else os.environ).get('GITHUB_ACTIONS') == 'true' else None", '    return None', 'test_v011_suiteenv.py', 'D6 (#63+): ריצה ב-GitHub Actions לא מזוהה כסביבת CI'),
    ('tools/ci/suitegate.py', "    elif summ is None: o['_stopped'] =", "    elif False: o['_stopped'] =", 'test_v011_suiteenv.py', 'D6 (#63+): יומן קטוע בלי שורת סיכום נחשב ריצה שלמה'),
    ('trials.py', '    if PREREG_FILE_ONLY and not PREREG_FILE.match(', '    if False and not PREREG_FILE.match(', 'test_v011_mb1b_fix.py', 'X2-fix: כל קובץ טקסט שנשמר ב-git נחשב רישום מוקדם (גם הערה בקובץ Python)'),
    ('tests/mutate.py', "            if not ok_: stopped = why_; print(" + "'STOPPED:', why_, flush=True); return", '            pass', 'test_v011_mb1b_fix.py', 'D9-fix: הרצת מוטציות לא בודקת את רצפת הדיסק (לא נעצרת כשהדיסק מתמלא)'),
    # V0.11 stage 1, batch P58 (the owner's decision, task 58): the minimum move in place of fees, the rules page, the tax profile
    ('minmove.py', "    u = stage0 if m in ('off', 'shadow') else pol", '    u = stage0', 'test_v011_p58.py', 'P58: מצב on לא משנה דבר: העמלה ממשיכה לקבוע בכל החלטה'),
    ('minmove.py', "    return any(r['lower'] for r in rows), rows", '    return False, rows', 'test_v011_p58.py', 'P58: שינוי שמוריד רצפה בכסף אמיתי לא נחשב אגרסיבי (חל מיד בלי 24 שעות)'),
    ('minmove.py', "        if not (lo <= x <= hi): return dict(ok=False, code='bad_value',", "        if False: return dict(ok=False, code='bad_value',", 'test_v011_p58.py', 'P58: תנועה מינימלית מחוץ לגבולות (0.05%) מתקבלת מהדף'),
    ('harvest.py', '        return 2 * self.fee + .003 if self.mfloor is None else float(self.mfloor)', '        return 2 * self.fee + .003', 'test_v011_p58.py', 'P58: הסולם של הקציר מתעלם מרצפת המדיניות'),
    ('livebot.py', "                if mm_['mode'] in ('on', 'measured'): L.mfloor = mm_['use']", '                pass', 'test_v011_p58.py', 'P58: מנה אמיתית של הקציר מקבלת יעד מהעמלה גם כשהמדיניות פעילה'),
    ('livebot.py', "                    if abs(w_ - lot['tp']) > 1e-9: self._mm_rec(", '                    if False: self._mm_rec(', 'test_v011_p58.py', 'P58: בצל לא נרשם מה התנועה המינימלית הייתה משנה ביעד של מנה אמיתית'),
    ('livebot.py', "        if mm_['mode'] in ('on', 'measured'): S.mfloor = mm_['use']", '        pass', 'test_v011_p58.py', 'P58: סולם הנייר של הקציר לא עוקב אחרי הרצפה של המדיניות'),
    ('livebot.py', "            if mm_['mode'] in ('on', 'measured') and tp < float(mm_['use']): tp = float(mm_['use'])", '            if False: pass', 'test_v011_p58.py', 'P58: יעד נמדד של התנודה מתחת לתנועה המינימלית נשאר כשהמדיניות פעילה'),
    ('missed.py', "    need = NEED if mm_ is None or mm_['mode'] == 'shadow' else float(mm_['use'])", '    need = NEED', 'test_v011_p58.py', 'P58: דוח הפספוסים סופר לפי 0.51% גם כשהתנועה המינימלית פעילה'),
    ('missed.py', '            if wneed is not None and max(mu, md) >= wneed: would[lab] = would.get(lab, 0) + 1', '            pass', 'test_v011_p58.py', 'P58: בצל הדוח לא אומר כמה חלונות התנועה המינימלית הייתה סופרת'),
    ('board.py', "        s0_ = mm['mode'] in ('off', 'shadow'); th_ = ROUND_TRIP + .0005 if s0_ else float(mm['use'])", "        s0_ = mm['mode'] in ('off', 'shadow'); th_ = ROUND_TRIP + .0005", 'test_v011_p58.py', 'P58: שער העלות בלוח נשאר 0.55% כשהתנועה המינימלית פעילה'),
    ('engine.py', "    if agg_ and (ES('rules_gov',True) or (sc_=='enforce' and k_ in POL.ENFORCE_WAITS)) and gov_delay_on():", '    if False:', 'test_v011_p58.py', 'P58: שינוי אגרסיבי בדף הכללים חל מיד בלי 24 השעות'),
    ('engine.py', "    if not CNSN.ok('rules_edit',b.get('confirm')): return dict(ok=False,error=CNSN.err('rules_edit'),need_confirm=True)\n    sc_,k_=_rules_scope(key_)\n", '    sc_,k_=_rules_scope(key_)\n', 'test_v011_p58.py', 'P58: שינוי בדף הכללים בלי אישור בלחיצה'),
    ('engine.py', "            alert_=mx_>1e-9 and (p_.get('rate') is None or mx_>float(p_['rate'])*1.05+1e-7)", '            alert_=False', 'test_v011_p58.py', 'P58: אין התראה כש-CEX.IO מתחילה לגבות עמלה'),
    ('engine.py', "            elif k_.startswith('rules:'): r_=_gov_rules_apply(k_,p_)", '            elif False: pass', 'test_v011_p58.py', 'P58: שינוי מדף הכללים שהמתין 24 שעות לא מופעל'),
    ('engine.py', "        try: s['fee_hidden']=True; s['min_move']=", "        try: s['fee_hidden_x']=True; s['min_move']=", 'test_v011_p58.py', 'P58: הסקירה ממשיכה להראות את שיעור העמלה במקום התנועה המינימלית'),
    ('engine.py', "            try: x_.cfg['move_policy']=dict(conf.get('move_policy') or {})", '            try: pass', 'test_v011_p58.py', 'P58: שינוי של התנועה המינימלית בדף לא מגיע לחשבונות עד הפעלה מחדש'),
    ('engine.py', "                    if 'fee' in str(fk_).lower() and 'balance' in str(fk_).lower() and n_usd_>0 and float(fv_ or 0)>0: r_.append(float(fv_)/n_usd_)", '                    pass', 'test_v011_p58.py', 'P58: עמלה שנלקחה מיתרת עמלות (מבצע) לא מעוררת התראה'),
    ('markouts.py', '    if fee_hidden:', '    if False:', 'test_v011_p58.py', 'P58: דוח העלויות השבועי ממשיך להראות את שיעור העמלה'),
    # V0.11 stage 1, batch P58 fix round: the verifier's findings (the ladder's saved fee and every account, the waiting requests and the check when due,
    # the measured cost, the texts per mode, rules with no risk direction, the fee alert's history, the bounds, the page, the risk page)
    ('engine.py', "        if lf_ is not None and lf_ not in fs_: fs_.append(lf_)", "        pass", 'test_v011_p58.py', 'P58-fix: שינוי מדף הכללים נשפט בעמלה של עכשיו ולא בעמלה שסולם הקציר האמיתי שמר (הרצפה יורדת מיד)'),
    ('engine.py', "    for n_,b_ in (list(ACCTS.items()) or ([('main',LVB)] if LVB is not None else [])):", "    for n_,b_ in [('main',LVB)]:", 'test_v011_p58.py', 'P58-fix: שינוי של התנועה המינימלית נשפט רק בחשבון הראשי, אף שהוא ניתן לכל החשבונות'),
    ('minmove.py', "            if m >> i & 1: b[k] = v", "            if False: b[k] = v", 'test_v011_p58.py', 'P58-fix: שינוי נשפט בלי הבקשות הממתינות (0.1% בזמן ש"פעיל" ממתין חל מיד)'),
    ('engine.py', "        bad_=MMV.due_check(MV(),k_m_,v_m_.get('value'),mm_ctx(),a_['floors']) if v_m_.get('ok') else []", "        bad_=[]", 'test_v011_p58.py', 'P58-fix: בקשה ממתינה שהרצפה שלה יצאה נמוכה ממה שהוצג מופעלת בכל זאת'),
    ('engine.py', "        r_=gov_request('rules:'+ka_+':'+key_,he_,dict(key=key_,value=nv_,acct=acct_,**({'floors':fl_} if fl_ is not None else {})))", "        r_=gov_request('rules:'+ka_+':'+key_,he_,dict(key=key_,value=nv_,acct=acct_))", 'test_v011_p58.py', 'P58-fix: הבקשה הממתינה לא שומרת את הרצפות שהוצגו (אין בדיקה כשהזמן מגיע)'),
    ('minmove.py', "        return max(x, fb) if (x is not None and x >= 0) else fb          # never under the fallback (fix round)", "        return x if (x is not None and x >= 0) else fb", 'test_v011_p58.py', 'P58-fix: במצב עלות נמדדת עמלה נמדדת של 0% נותנת סף 0%'),
    ('minmove.py', "                if c is not None and c > rt: rt = c", "                pass", 'test_v011_p58.py', 'P58-fix: העלות הנמדדת מתעלמת מעלות הלוך ושוב של costs.py (עמלת טייקר והחלקה)'),
    ('livebot.py', "                    import costs as CS_; cs_ = CS_.load(self.home)", "                    cs_ = None", 'test_v011_p58.py', 'P58-fix: המבצע במצב עלות נמדדת לא קורא את העלות של costs.py'),
    ('minmove.py', "                decides=c['mode'] in ('on', 'measured'), note=note(c['mode']))", "                decides=True, note=note('on'))", 'test_v011_p58.py', 'P58-fix: הדף אומר שהתנועה המינימלית קובעת גם במצב צל'),
    ('engine.py', "            if md_ in ('on','measured'):", "            if True:", 'test_v011_p58.py', 'P58-fix: ההתראה על עמלה אומרת שההחלטות לא סופרות עמלה גם במצב צל'),
    ('engine.py', "    if not POL.has_direction(key) and not POL.same_value(cur_,new_):", "    if False:", 'test_v011_p58.py', 'P58-fix: שינוי של כלל בלי כיוון סיכון (core_band) חל מיד מדף הכללים'),
    ('engine.py', "                try: old_=first_ and (t_ is None or float(t_)<now_-86400)", "                try: old_=False", 'test_v011_p58.py', 'P58-fix: בבדיקה הראשונה מילוי ישן מעורר התראה שהבורסה "מתחילה לגבות"'),
    ('engine.py', "                if k_ in ss_: continue", "                pass", 'test_v011_p58.py', 'P58-fix: מילויים שכבר נבדקו נספרים שוב כחדשים (התראה על היסטוריה)'),
    ('minmove.py', "        out[k] = DEF[k] if x is None else (x if lo <= x <= hi else max(DEF[k], min(max(x, lo), hi)))", "        out[k] = x if (x is not None and lo <= x <= hi) else DEF[k]", 'test_v011_p58.py', 'P58-fix: תנועה מינימלית מעל הגבול (10%) הופכת ל-0.5% במקום 5%'),
    ('engine.py', "    b_=(ACCTS.get(str(acct)) if acct else None) or ACCTS.get('main') or LVB", "    b_=ACCTS.get('main') or LVB", 'test_v011_p58.py', 'P58-fix: דף הכללים מראה ומשנה רק את החשבון הראשי'),
    ('engine.py', "fee=mm_fee_now(b_),mrt=mm_mrt(b_),fee_hidden=bool(ES('fee_display_min_move',True)),charge=fee_charge_state(b_.name))", "fee=b_._hv_fee(),mrt=mm_mrt(b_),fee_hidden=bool(ES('fee_display_min_move',True)),charge=fee_charge_state(b_.name))", 'test_v011_p58.py', 'P58-fix: "רצפת הקציר עכשיו" מחושבת מהעמלה של עכשיו ולא מזו של הסולם האמיתי'),
    ('engine.py', "    v_['fee_hidden']=bool(ES('fee_display_min_move',True))", "    v_['fee_hidden']=False", 'test_v011_p58.py', 'P58-fix: דף הסיכון ממשיך להראות את העמלה שהחשבון משלם במקום התנועה המינימלית'),
    ('risk.html', "if(E.fee_hidden&&MV)rows('fee',", "if(false)rows('fee',", 'test_v011_p58.py', 'P58-fix: טבלת העמלה בדף הסיכון לא עוברת לתנועה המינימלית'),
    ('rules.html', "if(auto&&$('rows').contains(document.activeElement))return;", "", 'test_v011_p58.py', 'P58-fix: הרענון של דף הכללים מוחק ערך שמוקלד בשורה'),
    # V0.11 stage 1, batch H61 (the owner's decision, task 61): the harvest's R3 gate measured on paper (the ledger, the buying shadow, the softened gate, rule G1)
    ('hvgate.py', "    if t <= T_SIG: return 0., 'r3_sig_neg'", "    if False: return 0., 'r3_sig_neg'", 'test_v011_h61.py', 'H61: השער המרוכך קונה רבע מנה גם כש-t של R3 שלילי מובהק'),
    ('hvgate.py', "    if variant == 'gated': return 0., 'r3_fail'", "    if False: return 0., 'r3_fail'", 'test_v011_h61.py', 'H61: סולם הנייר "עם השער" קונה כשהמבחן R3 נכשל (ההשוואה לא מודדת את השער)'),
    ('hvgate.py', "        if lo < rp * (1 - th): px = rp; lv = rp; fee = mk; kind = 'maker'", "        if lo < rp: px = rp; lv = rp; fee = mk; kind = 'maker'", 'test_v011_h61.py', 'H61: קנייה ממתינה בנייר מתמלאת כשהמחיר רק נוגע במדרגה (בלי המעבר הנמדד)'),
    ('hvgate.py', "    elif lv >= ask: px = ask; fee = tk; kind = 'taker'", "    elif lv >= ask: px = ask; fee = mk; kind = 'taker'", 'test_v011_h61.py', 'H61: קנייה במחיר השוק בנייר משלמת את עמלת המייקר במקום הטייקר הנמדדת'),
    ('hvgate.py', '        if agree < 75: th = THROUGH[2]', '        if agree < 75: th = THROUGH[0]', 'test_v011_h61.py', 'H61: בדיקת המילוי על הטייפ אומרת שהמילויים אופטימיים, והמעבר לא גדל'),
    ('hvgate.py', "    elif J.get('passed'): out['verdict'] = 'costs'", "    elif False: out['verdict'] = 'costs'", 'test_v011_h61.py', 'H61: כלל G1 לא מוצא לעולם שהשער עולה כסף (אין הצעה)'),
    ('hvgate.py', "        if c.get('verdict') not in ('too_few',) and c['closed_days'] < RULE['min_closed_days']: c['verdict'] = 'no_evidence'", "        if False: c['verdict'] = 'no_evidence'", 'test_v011_h61.py', 'H61: פסק דין על השער גם כשהוא כמעט לא היה סגור'),
    ('hvgate.py', "    if due and G.get('last_eval') != due and str(day) >= str(due):", '    if due and str(day) >= str(due):', 'test_v011_h61.py', 'H61: הצעה חדשה בכל יום אחרי תאריך ההערכה, לא פעם אחת לתאריך'),
    ('hvgate.py', "        elif e[0] == 'sell' and int(e[1]) > seq0:", '        elif False:', 'test_v011_h61.py', 'H61: קנייה שדולגה ונמכרה ביעד שלה נשארת בפנקס כפתוחה'),
    ('hvgate.py', "        elif px: w_ += float(r['q']) * float(px) * (1 - float(maker)); n_open += 1", "        elif px: w_ += float(r['q']) * float(px); n_open += 1", 'test_v011_h61.py', 'H61: השווי של הקניות שדולגו בלי עמלת המכירה'),
    ('hvgate.py', "    if size < 1 and mn > 0 and amt < mn: amt = min(full, mn); how = 'min_raised'", "    if False: amt = min(full, mn); how = 'min_raised'", 'test_v011_h61.py', 'H61: רבע מנה מתחת למינימום של הבורסה: השער המרוכך לא קונה ביתרה קטנה'),
    ('hvgate.py', "    elif rest is not None: rest.update(rest=lv,", "    elif False: rest.update(rest=lv,", 'test_v011_h61.py', 'H61: קנייה ממתינה בנייר נרשמת כקנייה בשוק כשהמחיר עובר את המדרגה'),
    ('hvgate.py', "        if v != 'gated' and g:", '        if False:', 'test_v011_h61.py', 'H61: סולם שנדלק מאוחר מתחיל מאפס ולא מהעתק של הסולם עם השער'),
    ('livebot.py', "                else 'שער המבחן (hv_test_gate) כבוי' if not self.safe('hv_test_gate', True) else None)", "                else None)", 'test_v011_h61.py', 'H61: פנקס השער רושם דילוגים גם כששער המבחן כבוי והסולם קונה'),
    ('livebot.py', 'k = (str(code), str(sleeve)) if key is None else tuple(str(x_) for x_ in key)', 'k = (str(code), str(sleeve))', 'test_v011_h61.py', 'H61: שתי קניות שדולגו ב-5 דקות נרשמות כשורה אחת ופעימה'),
    ('livebot.py', "            self._block('hv_test_would', ", "            (lambda *a_, **k_: None)('hv_test_would', ", 'test_v011_h61.py', 'H61: קנייה שדולגה לא נרשמת ביומן החסימות (דוח הפער לא מתמחר אותה)'),
    ('livebot.py', "                out['next_if_pass'] = dict(level=R.get('next_level'),", "                out['next_if_pass'] = dict(level=None,", 'test_v011_h61.py', 'H61: הלוח לא אומר את המדרגה הבאה אם המבחן יעבור'),
    ('livebot.py', "        want = (({'gated', 'buy'} if buy_ else set()) | ({'gated', 'soft'} if soft_ else set()))", "        want = (({'gated', 'buy'} if buy_ else set()) | set())", 'test_v011_h61.py', 'H61: השער המרוכך לא רץ גם כשהמתג שלו בצל'),
    ('livebot.py', "        if E and end_: self._hv_gate_end(h, q, end_,", "        if False: self._hv_gate_end(h, q, end_,", 'test_v011_h61_fix.py', 'H61: הפרק של השער לא נסגר כשהמבחן עובר שוב (והסולם האמיתי קונה) או כשהקציר יוצא מכסף אמיתי'),
    ('livebot.py', '        if self._hv_gate_on():\n            # V0.11 stage 1 (H61, hvgate.py)', '        if False:\n            # V0.11 stage 1 (H61, hvgate.py)', 'test_v011_h61.py', 'H61: הצלליות של שער המבחן לא רצות בכלל'),
    ('engine.py', "    for p_ in r_.get('new') or []:", '    for p_ in []:', 'test_v011_h61.py', 'H61: הצעה על השער לא נשלחת לבעלים'),
    ('engine.py', '        if b_ is None or not b_._hv_gate_on(): return None', '        if b_ is None: return None', 'test_v011_h61.py', 'H61: כל המתגים כבויים והלוח עדיין מקבל את החלק של השער'),
    ('engine.py', "            vals[HVG.FAM_KEY[v_]]=float(x_['value']); n_+=1", "            pass", 'test_v011_h61.py', 'H61: סולמות הנייר של השער לא נרשמים כמשפחות של הלולאה'),
    ('gapaudit.py', '    hv_test_would=_g(', '    hv_test_wouldx=_g(', 'test_v011_h61.py', 'H61: הקוד hv_test_would לא רשום בפנקס השערים'),
    ('policy.py', "'hv_soft_gate': (('off', 'shadow'), None, False)}", "'hv_soft_gate': (('off', 'shadow', 'on'), None, False)}", 'test_v011_h61.py', 'H61: השער המרוכך מקבל "on" מהדף (כסף אמיתי בלי הצעה שאושרה)'),
    ('hvgate.py', "    if since: j_ = j_[[str(x)[:10] > str(since)[:10] for x in j_]]", '    pass', 'test_v011_h61.py', 'H61: סולם שהתחיל מחדש נשפט עם הקפיצה של ההתחלה כתשואה יומית'),
    # V0.11 stage 1, H61 fix round (the verifier's findings): stale episodes, hysteresis, the closure's start, the twin and the other gates,
    # the shadow record's kind, a damaged paper state, the next buy's line, the optional loop families, the dedupe across a crash
    ('livebot.py', "        if off_ is not None: return 'פנקס השער היה כבוי בינתיים: לא ידוע מה קרה בזמן הזה'", "        if False: return 'פנקס השער היה כבוי בינתיים: לא ידוע מה קרה בזמן הזה'", 'test_v011_h61_fix.py', 'H61: פרק ישן חוזר אחרי שהפנקס כובה והודלק (השער נפתח ונסגר בינתיים)'),
    ('livebot.py', "            if first_ and ps_ is not None and float(ps_) - last_ > HVG.STALE_S: return", "            if False: return", 'test_v011_h61_fix.py', 'H61: פרק ישן חוזר אחרי הפעלה מחדש שבה הפנקס היה כבוי בסוף ההפעלה הקודמת'),
    ('livebot.py', "            self._hv_gate_end(h, q, st_, until=E.get('open_at') or E.get('last') or E.get('since'),", "            self._hv_gate_end(h, q, st_, until=None,", 'test_v011_h61_fix.py', 'H61: פרק ישן נסגר בזמן של עכשיו ולא בצעד האחרון שהפנקס ראה'),
    ('livebot.py', "        if E and int((R or {}).get('seq') or 0) != int(E.get('seq0') or 0):", "        if False:", 'test_v011_h61_fix.py', 'H61: הסולם האמיתי קנה בזמן הפרק והתאום ממשיך כאילו לא (קונה שוב את אותה מדרגה)'),
    ('livebot.py', "h.get('n_keep'), closed_since=self._hv_closed_since(h, now))", "h.get('n_keep'), closed_since=None)", 'test_v011_h61_fix.py', 'H61: הפנקס אומר שהשער סגור מאז שהוא התחיל לרוץ, לא מאז שהמבחן סגר את הקניות'),
    ('livebot.py', "            fl_ = max(float(h.get('since') or 0.), self._hv_last_real_buy(h)); st_ = None", "            fl_ = float(h.get('since') or 0.); st_ = None", 'test_v011_h61_fix.py', 'H61: תחילת הסגירה נמשכת מעבר לקנייה אמיתית שקרתה כשהשער היה פתוח'),
    ('livebot.py', "                if c_ != 'hv_test_fail': fl_ = max(fl_, float(r_.get('t') or 0)); break", "                if False: break", 'test_v011_h61_fix.py', 'H61: תחילת הסגירה נמשכת מעבר לסיבה אחרת שעצרה את הקניות'),
    ('livebot.py', "        if not closed and now - float(E['open_at']) >= HVG.HOLD_S:", "        if not closed:", 'test_v011_h61_fix.py', 'H61: כל היפוך של המבחן סוגר ופותח פרק (בלי השהיה), ומציף את האירועים'),
    ('livebot.py', "            if E and E.get('open_at'): E.pop('open_at', None); E.pop('open_px', None);", "            if False: E.pop('open_at', None); E.pop('open_px', None);", 'test_v011_h61_fix.py', 'H61: פתיחה קצרה של השער לא מתאפסת כשהוא נסגר שוב (הפרק נסגר מוקדם)'),
    ('livebot.py', "'המבחן עובר שוב' if p_ is True else 'למבחן אין תוצאה תקפה", "'המבחן עובר שוב' if True else 'למבחן אין תוצאה תקפה", 'test_v011_h61_fix.py', 'H61: סימון מחדש לא תקף נרשם כ"המבחן עובר שוב"'),
    ('livebot.py', ", until=E['open_at'], px=E.get('open_px'), opened=True)", ", until=None, px=E.get('open_px'), opened=True)", 'test_v011_h61_fix.py', 'H61: פרק נסגר בסוף ההשהיה ולא ברגע שהשער נפתח'),
    ('livebot.py', "stop=bool(h.get('stop_buys')) or (og_ is not None and og_[2] == 'stop'),", "stop=bool(h.get('stop_buys')),", 'test_v011_h61_fix.py', 'H61: התאום קונה גם כשרשות הסיכון או ההמתנה אחרי דחייה עוצרות את הסולם האמיתי'),
    ('livebot.py', "mfloor=mfloor, tmin=tmr_, hold=og_ is not None and og_[2] == 'hold'):", "mfloor=mfloor, tmin=tmr_, hold=False):", 'test_v011_h61_fix.py', 'H61: התאום שולח קנייה חדשה בזמן השהיה שבה הסולם האמיתי לא שולח'),
    ('hvgate.py', "        if lo < rp * (1 - th):\n            amt = min(float(rest['rest_usd']), L.cash)", "        if False:\n            amt = min(float(rest['rest_usd']), L.cash)", 'test_v011_h61_fix.py', 'H61: קנייה ממתינה של התאום לא מתמלאת בזמן השהיה'),
    ('livebot.py', "mfloor=mfloor, tmin=tmr_, hold=", "mfloor=mfloor, tmin=None, hold=", 'test_v011_h61_fix.py', 'H61: התאום קונה בלי היעד המינימלי שקודם (הקנייה האמיתית נשלחת איתו)'),
    ('hvgate.py', "            if min(ns) <= int(keep) <= max(ns): N = int(keep)", "            if False: N = int(keep)", 'test_v011_h61_fix.py', 'H61: מספר המנות של התאום לא נשמר כמו בסולם האמיתי (hv_n_sticky)'),
    ('livebot.py', "        N, E['n_keep'] = HVG.n_sticky(Lt, px, lim.min_usd, E.get('n_keep', E.get('n')), on=bool(self.safe('hv_n_sticky', True)))", "        N, E['n_keep'] = Lt.n_allowed(px, mn), None", 'test_v011_h61_fix.py', 'H61: התאום מחשב את מספר המנות בלי ההחזקה של הסולם האמיתי'),
    ('livebot.py', "        if mode == 'shadow' and quiet: return None", "        if False: return None", 'test_v011_h61_fix.py', 'H61: שער הכניסה שהתאום שואל רושם שורת loss_stop_would בכל צעד'),
    ('livebot.py', "        ls_ = self._ls_gate_safe(sleeve, quiet=quiet) if sleeve else None", "        ls_ = self._ls_gate_safe(sleeve) if sleeve else None", 'test_v011_h61_fix.py', 'H61: השקט של שער הכניסה לא מגיע לעצירת ההפסד'),
    ('gapaudit.py', "'rule', kind='would'))", "'rule'))", 'test_v011_h61_fix.py', 'H61: רשומת הצל hv_test_would נספרת כשער ומחצה את הדולרים של hv_test_fail'),
    ('hvgate.py', "    if not isinstance(G, dict): return None, ['gate']", "    if False: return None, ['gate']", 'test_v011_h61_fix.py', 'H61: מצב נייר פגום של השער זורק שגיאה בכל צעד (גם כשהקציר כבוי)'),
    ('hvgate.py', "        G.pop('episode', None); bad.append('episode')", "        bad.append('episode')", 'test_v011_h61_fix.py', 'H61: פרק פגום לא מוסר ושובר את הפנקס בכל צעד'),
    ('livebot.py', "            if R and h.get('mode') == 'real' and self._hv_r3_binding(h, R, G):", "            if R and h.get('mode') == 'real' and (G.get('r3') or {}).get('passed') is False:", 'test_v011_h61_fix.py', 'H61: "אם המבחן יעבור" מוצג גם כשסיבה קודמת (השער היומי, כל המנות) עוצרת את הקנייה'),
    ('livebot.py', "released=(h.get('released') or {}).get('usd'), also=(", "released=(h.get('released') or {}).get('usd'), also=None and (", 'test_v011_h61_fix.py', 'H61: "אם המבחן יעבור" לא אומר ששער אחר עוד עוצר את הקנייה'),
    ('engine.py', "        if f_ in getattr(LP,'FAM_OPT',()): continue", "        if False: continue", 'test_v011_h61_fix.py', 'H61: שלוש משפחות הנייר של השער נרשמות בניסויים בכל הפעלה גם כשהמתגים כבויים'),
    ('engine.py', "    fam_={k_:v_ for k_,v_ in LP.FAM.items() if k_ not in getattr(LP,'FAM_OPT',()) or k_ in (LOOP.st.get('ledger') or {})}", "    fam_=dict(LP.FAM)", 'test_v011_h61_fix.py', 'H61: מפת ההשפעה מציגה את משפחות הנייר של השער גם בלי שום רישום'),
    ('engine.py', "            try: TRL.add('family','loop',HVG.FAM_KEY[v_],", "            try: (lambda *a_,**k_: None)('family','loop',HVG.FAM_KEY[v_],", 'test_v011_h61_fix.py', 'H61: משפחת נייר של השער שנרשמה בלולאה לא נספרת בניסויים'),
    ('livebot.py', "            if int(r_['id']) in wr_: continue", "            if False: continue", 'test_v011_h61_fix.py', 'H61: קנייה שדולגה נרשמת פעמיים אחרי קריסה (השורה נכתבה, המצב לא נשמר)'),
    # V0.11 stage 1, batch MB1A fix round: the verifier's findings (the control page's reason on "on", accounts in the manifest, registry completeness, the renewal list, the guardian, set_risk, Hebrew texts, off-equivalence)
    ('control.html', 'const on=!r.now,ask=r.now||!!r.reason_on;', 'const on=!r.now,ask=r.now;', 'test_v011_mb1a_fix.py', 'MB1A-fix: דף הבקרה לא מבקש סיבה בהדלקת מתג שמגדיל סיכון (כל לחיצה נדחית)'),
    ('control.html', 'if(x&&x.ok===false&&x.need_reason&&why.trim().length<4){', 'if(false){', 'test_v011_mb1a_fix.py', 'MB1A-fix: תשובת need_reason מהשרת לא פותחת את חלון הסיבה'),
    ('engine.py', "r_['reason_on']=bool(reg_=='on' and e_.get('type')=='bool' and e_.get('risk')=='on')", "r_['reason_on']=False", 'test_v011_mb1a_fix.py', 'MB1A-fix: /api/switches לא אומר אילו מתגים דורשים סיבה בהדלקה'),
    ('livebot.py', '        return dict(ok=False, need_reason=True, error=e_)', "        return dict(ok=False, error='הרחבה של גבול בטיחות דורשת סיבה (לפחות כמה מילים)')", 'test_v011_mb1a_fix.py', 'MB1A-fix: הדלקת מתג מסוכן בלי סיבה מקבלת את ההודעה על הרחבת גבול, בלי need_reason'),
    ('engine.py', "if r.get('ok'): build_accounts(start=bool(X7.get('accounts_started'))); trail_account(r['account']['name'],'add')", "if r.get('ok'): build_accounts(start=bool(X7.get('accounts_started')))", 'test_v011_mb1a_fix.py', "MB1A-fix: חשבון שנוסף מהדף נקרא 'שינוי בדרך אחרת' (would_halt והודעה לטלפון)"),
    ('auditlog.py', '            if remove: P.pop(part, None)', '            if remove: pass', 'test_v011_mb1a_fix.py', 'MB1A-fix: חשבון שהוסר מהדף נשאר בטביעה המאושרת'),
    ('policy.py', '    \'caps_on_fresh_px\': (True, "מרג\'ין: תקרות ההפסד נבדקות על מחיר טרי גם כשהתוכנית ישנה"),', '', 'test_v011_mb1a_fix.py', "MB1A-fix: מתג מרג'ין שנקרא דרך S() לא רשום"),
    ('policy.py', "    'replace_retry': (True, 'ב-Windows: החלפת קובץ שנכשלה כי תוכנה אחרת תופסת אותו לרגע מנוסה שוב'),", '', 'test_v011_mb1a_fix.py', 'MB1A-fix: engine_safety.replace_retry לא רשום'),
    ('policy.py', "    if 'small' not in _CACHE: _CACHE['small'] = _small()\n    return _CACHE['small'].get(key)", '    return registry(None).get(key)', 'test_v011_mb1a_fix.py', 'MB1A-fix: השומר טוען את המבצע כדי לבדוק את ההגדרות שלו'),
    ('auditlog.py', '        if auth_ and not gov_user and not cons:', '        if auth_ and not gov_user:', 'test_v011_mb1a_fix.py', 'MB1A-fix: סמכות AI שאישרת בלחיצה בכרטיס הסמכות לא ברשימת החידוש'),
    ('engine.py', "            try: by_='authority' if AUTH.ladder_by_authority() else None", '            try: by_=None', 'test_v011_mb1a_fix.py', 'MB1A-fix: רמה 2 שהסמכות קבעה נקראת ברשימת החידוש כאישור שלך'),
    ('livebot.py', "                    if reg_ == 'on': return dict(ok=False, code=r_['code'], error=r_['error'] + ' (הערך היה הופך לגבול רופף יותר מהנוכחי)')", '                    pass', 'test_v011_mb1a_fix.py', "MB1A-fix: תקרה שלילית או NaN בדף החשבון הופכת ל'בלי תקרה'"),
    ('engine.py', "            for k_,(c_,v_) in g_['rec'].items(): ALG.append(HOME,'would_wait',", "            for k_,(c_,v_) in []: ALG.append(HOME,'would_wait',", 'test_v011_mb1a_fix.py', "MB1A-fix: הרחבת תקרה בדף החשבון בלי רישום 'היה ממתין' (switch_gov בצל)"),
    ('engine.py', "    wait_=up_ if (up_ and m_=='on' and gov_delay_on()) else {}", '    wait_={}', 'test_v011_mb1a_fix.py', 'MB1A-fix: הרחבת תקרה בדף החשבון חלה מיד גם כש-switch_gov דלוק'),
    ('auditlog.py', "        elif x.startswith('part:live:'): out.append('הגדרות החשבון ' + x[len('part:live:'):])", '        elif False: pass', 'test_v011_mb1a_fix.py', 'MB1A-fix: ההבדל בטביעה של חשבון מוצג בקוד פנימי'),
    ('engine.py', "d_=', '.join(ALG.diff_he(r_.get('diff')))", "d_=', '.join(r_.get('diff') or [])", 'test_v011_mb1a_fix.py', 'MB1A-fix: ההודעה לטלפון על שינוי בטביעה עם קודים פנימיים'),
    ('engine.py', "pending_he=ALG.diff_he((M_.get('pending') or {}).get('diff')) or None,", 'pending_he=None,', 'test_v011_mb1a_fix.py', 'MB1A-fix: דף הבקרה מציג את ההבדל בטביעה בקודים פנימיים'),
    ('livebot.py', '(נשארו כמו שהן; לתיקון: דף "כללים ואחוזים", \u200e/rules, או config.json)', '(נשארו כמו שהן; תקן בדף הבטיחות)', 'test_v011_mb1a_fix.py', 'MB1A-fix: אזהרת ההפעלה שולחת לדף שלא משנה מספרים'),
    ('livebot.py', "if isinstance(g_, dict) and self._en('guard_persist') == 'on': g_['at']", "if isinstance(g_, dict): g_['at']", 'test_v011_mb1a_fix.py', 'MB1A-fix: guard_persist כבוי ועדיין מוחתם חלק השומרים שנשאר'),
    ('livebot.py', "            if reg_ == 'on': known |= PL.live_keys()", '            if True: known |= PL.live_keys()', 'test_v011_mb1a_fix.py', 'MB1A-fix: רישום בצל מאפשר לשנות מתג ששלב 0 לא הכיר'),
    ('engine.py', "for k_ in POL.registry('engine')} if reg_=='on' else set())", "for k_ in POL.registry('engine')} if reg_!='off' else set())", 'test_v011_mb1a_fix.py', 'MB1A-fix: רישום בצל מאפשר לשנות מתג מנוע ששלב 0 לא הכיר'),
    # V0.11 stage 1, the integration pass (I1, live.safety.hv_room_cancelling): the core's buy whose cancel is not confirmed yet in the room of a harvest request
    ('livebot.py', "        if wait and self.safe('hv_room_cancelling', True):", '        if False:', 'test_v011_s1integ.py', 'שילוב: בקשת קציר נדחית בשניות שבין הביטול של קניית הליבה לאישור שלו'),
    ('livebot.py', "if rec and not rec.get('final'): core_usd += held_(rec); seen_.add(ch.get('cid'))", "if rec and not rec.get('final'): core_usd += held_(rec)", 'test_v011_s1integ.py', 'שילוב: קנייה של הליבה נספרת פעמיים בבדיקת המקום לקציר'),
    ('livebot.py', "if cid_ not in seen_ and rec.get('sleeve') == 'core' and", 'if cid_ not in seen_ and', 'test_v011_s1integ.py', 'שילוב: קנייה של מסלול אחר נספרת ככסף של הליבה'),
    ('livebot.py', "and rec.get('side') == 'buy' and not rec.get('final') and not rec.get('lost'): core_usd", "and not rec.get('final') and not rec.get('lost'): core_usd", 'test_v011_s1integ.py', 'שילוב: מכירה של הליבה נספרת כדולרים שלה'),
    ('livebot.py', "and not rec.get('final') and not rec.get('lost'): core_usd += held_(rec)", "and not rec.get('final'): core_usd += held_(rec)", 'test_v011_s1integ.py', 'שילוב: פקודה אבודה (שהבורסה לא מחזיקה) נספרת ככסף של הליבה'),
    ('livebot.py', 'V006_SAFE.update(hv_room_cancelling=(True,', 'V006_SAFE.update(hv_room_cancelling=(False,', 'test_v011_s1integ.py', 'שילוב: המתג החדש לא מוצהר דלוק'),
    # V0.11 stage 2, batch S2A (M2 the gate, M3 the states, M10 the monitors, D3, D4, the phone): each break must fail tests/test_v011_s2a.py
    ('pretrade.py', "        if _open(o, now, st, hi): add += (_num(o.get('qty')) or 0.) if o.get('stop') else _rest(o)", '        if False: add += 0.', 'test_v011_s2a.py', 'S2A M2-1: הכמות הצפויה (P_risk) מתעלמת מקניות פתוחות'),
    ('pretrade.py', "    return 'risk' if order.get('side') == 'buy' else 'sell'", "    return 'risk'", 'test_v011_s2a.py', 'S2A M2-2: כל מכירה מסווגת כמוסיפה סיכון (יציאות עוברות את בדיקות הסיכון)'),
    ('livebot.py', "            g = dict(allow=not ra_, verdict='deny' if ra_ else 'allow', code='G_SAFETY_INPUT' if ra_ else None, why=f'שגיאה בשער ({type(e).__name__})'", "            g = dict(allow=True, verdict='allow', code=None, why=f'שגיאה בשער ({type(e).__name__})'", 'test_v011_s2a.py', 'S2A M2-3: שגיאה בבניית ההקשר של השער מתירה'),
    ('pretrade.py', "    if q > max(gap, 0.) + lot + _round_allow(max(gap, 0.), q, px, 'buy', None, lim, c.get('min_buffer', P['min_buffer'])) + TOL: r.append('size')", "    if q > max(gap, 0.) + 10 * lot + _round_allow(max(gap, 0.), q, px, 'buy', None, lim, c.get('min_buffer', P['min_buffer'])) + TOL: r.append('size')", 'test_v011_s2a.py', 'S2A M2-4: גבול הגודל עם 10 מנות'),
    ('pretrade.py', "        cap_ = float(c.get('points_exec', P['points_exec'])) if ra else float(c.get('points_total', P['points_total']))", "        cap_ = float(c.get('points_total', P['points_total'])) + float(c.get('points_reserve', P['points_reserve']))", 'test_v011_s2a.py', 'S2A M2-5: רזרבת הביטולים לא נשמרת בתקציב הנקודות'),
    ('pretrade.py', '    if str(o.get(\'pair\') or PAIR) != PAIR: deny(\'pair\', \'G_PAIR\', f"צמד {o.get(\'pair\')}")', "    if False: deny('pair', 'G_PAIR', '')", 'test_v011_s2a.py', 'S2A M2-6: G_PAIR מקבל כל צמד'),
    ('pretrade.py', "        if o.get('sleeve') != sleeve or o.get('side') != 'buy' or o.get('external'): continue\n        if _open(o, now, st, hi): add += (_num(o.get('qty')) or 0.) if o.get('stop') else _rest(o)", "        if o.get('sleeve') != sleeve or o.get('external'): continue\n        if _open(o, now, st, hi): add += ((_num(o.get('qty')) or 0.) if o.get('stop') else _rest(o)) * (1 if o.get('side') == 'buy' else -1)", 'test_v011_s2a.py', 'S2A M2-7: מכירות פתוחות מזוכות בכמות הצפויה של הקנייה'),
    ('pretrade.py', "            if rs: first = rs[0].get('cid'); note(", "            if False: first = rs[0].get('cid'); note(", 'test_v011_s2a.py', 'S2A M2-9: יציאה ב-20 פקודות נדחית במקום לבטל את הפקודה המוסיפה סיכון הוותיקה'),
    ('livebot.py', "                d = self._send(dict(cid=cid, sleeve='test', side=side.lower(), otype='Limit', qty=q_, price=price, tif=tif, extra=extra, free_usd=bal['USD']['total'] - bal['USD']['hold']), venue=rv,\n                               raw=dict(side=side, amount_base=f'{q_:.{L_.bp}f}', price=f'{price:.{L_.pp}f}')) or {}      # V0.11 S2A: the one sender, the same request", "                d = api.new_order(self.account(), cid, side, 'Limit', amount_base=f'{q_:.{L_.bp}f}', price=f'{price:.{L_.pp}f}', tif=tif, extra=extra) or {}", 'test_v011_s2a.py', 'S2A M2-10: אימות הביצוע שולח ישירות ל-api.new_order (מחוץ לשולח האחד)'),
    ('pretrade.py', "        if v is None: return False, None, 'none'", '        if v is None: return True, None, None', 'test_v011_s2a.py', 'S2A M2-11: None של ספק פעיל נקרא כ"לא רלוונטי" (עובר)'),
    ('pretrade.py', "    if sleeve == 'core': return False", "    if sleeve == 'core': return part == 'lessons'", 'test_v011_s2a.py', 'S2A M2-12: בדיקת התוכנית דורשת את חלק הלקחים גם לליבה'),
    ('pretrade.py', "        room = c.get('cap_room_usd')", "        room = c.get('cap_room_usd') or 0.", 'test_v011_s2a.py', 'S2A M2-13: תקרה שלא נקבעה (0) נקראת כתקרה של 0'),
    ('livebot.py', "        if any(h['kind'] in HALT_BLOCK for h in self._hard()) and sleeve != 'liq': return None", "        if any(h['kind'] in HALT_BLOCK for h in self._hard()) and sleeve != 'liq' and side == 'buy': return None", 'test_v011_s2a.py', 'S2A M2-15: יציאות עוקפות את העצירה של שלב 0 (STOPPED)'),
    ('livebot.py', "        if ps_ and not force:\n            if self.st.get('_pause_note') != tuple(ps_):", "        if ps_ and not force and side == 'buy':\n            if self.st.get('_pause_note') != tuple(ps_):", 'test_v011_s2a.py', 'S2A M2-16: השהיה מפסיקה להחזיק יציאות בזמן שהרצועה בצל'),
    ('pretrade.py', "                elif pe <= tgt + step: deny('side_size', 'G_SIDE',", "                elif False: deny('side_size', 'G_SIDE',", 'test_v011_s2a.py', 'S2A M2-17: מכירה הרחק מהיעד מסווגת כיציאה (סיווג לפי גודל בלבד)'),
    ('pretrade.py', "            free = _num(c.get('bot_free_btc'))", "            free = _num(c.get('free_btc'))", 'test_v011_s2a.py', 'S2A M2-18: יציאה מוגבלת רק בביטקוין הפנוי של הבורסה (כולל המנה הידנית)'),
    ('pretrade.py', "and o.get('decision') is not None and str(o['decision']) != str(E['decision']):", "and o.get('decision') is not None and False:", 'test_v011_s2a.py', 'S2A D8.1: אין בדיקת מזהה ההחלטה (יעד ישן עובר)'),
    ('pretrade.py', '    if over <= TOL: return []', '    return []', 'test_v011_s2a.py', 'S2A D8.2: ביטול-בהורדה לא מבטל דבר'),
    ('pretrade.py', "    if not hi or o.get('status') == 'rejected': return False", '    return False', 'test_v011_s2a.py', 'S2A D8.2: אין חלון התייצבות (מילוי מאוחר אחרי ביטול לא נספר)'),
    ('pretrade.py', "        if k not in (declared or ()): out[c] = 'provider_absent:' + k\n        elif str(e.get(k, 'off')) == 'off': out[c] = 'provider_off:' + k", "        pass", 'test_v011_s2a.py', 'S2A M2: בדיקה שהספק שלה לא קיים לא מסומנת "לא רלוונטי"'),
    ('livebot.py', "        if g_ is not None:\n            if g_.get('enforce') and not g_.get('allow'): return", "        if g_ is not None:\n            if not g_.get('allow'): return", 'test_v011_s2a.py', 'S2A M2: השער בצל משנה פקודה (קנייה שהייתה נדחית לא נשלחת)'),
    ('livebot.py', "        if self._en('gate') != 'off': self.st['chases'][k_].update(dec=c.get('day'), want=round(float(want), 8))", "        self.st['chases'][k_].update(dec=c.get('day'), want=round(float(want), 8))", 'test_v011_s2a.py', 'S2A M2: השער כבוי ובכל זאת נרשם מזהה החלטה (לא שלב 1 בדיוק)'),
    ('livebot.py', "            if g_.get('enforce_cut') and g_.get('qty') is not None and 0 < float(g_['qty']) < qty: qty = lim.qty(float(g_['qty']))", '            pass', 'test_v011_s2a.py', 'S2A M2: יציאה מעבר לגבול לא נחתכת גם כשהשער פועל'),
    ('tradestate.py', "    if order_kind in ('exit', 'protective'): return True\n    return state == ACTIVE", "    if order_kind in ('exit', 'protective'): return state == ACTIVE\n    return state == ACTIVE", 'test_v011_s2a.py', 'S2A M3-1: HALTED חוסם יציאות'),
    ('tradestate.py', "                R['resumes'].append(round(now, 3)); ev.append(('auto_resume', ready, dict(n=len(R['resumes']))))", "                ev.append(('auto_resume', ready, dict(n=len(R['resumes']))))", 'test_v011_s2a.py', 'S2A M3-2: מונה החידושים האוטומטיים לא עולה'),
    ('tradestate.py', "        if state == REDUCING and kind_of(cause) in ('integrity', 'twin') and not owner: return ACTIVE", '        if state == REDUCING and not owner: return ACTIVE', 'test_v011_s2a.py', 'S2A M3-3: סיבה של כלל כסף מתחדשת לבד'),
    ('tradestate.py', "    if event == 'owner_resume': return ACTIVE if owner else state", "    if event == 'owner_resume': return ACTIVE", 'test_v011_s2a.py', 'S2A M3-5: חידוש בלי הבעלים'),
    ('livebot.py', "            if ts_.get('state'): c['state'] = dict(state=ts_.get('state'), why=ts_.get('why'), enforced=False)", "            if ts_.get('state'): c['state'] = dict(state=ts_.get('state'), why=ts_.get('why'), enforced=True)", 'test_v011_s2a.py', 'S2A M3-6: מעבר אוטומטי פועל בזמן שמצבי המסחר רישום בלבד'),
    ('tradestate.py', "        if k == 'expect': continue\n        if k == 'kill':", "        if k == 'expect': out.add('dq'); continue\n        if k == 'kill':", 'test_v011_s2a.py', 'S2A M3-7: רצפת הציפייה היא סיבה שחוסמת קניות של הליבה'),
    ('tradestate.py', "        if len(L['restarts']) >= self.R:", "        if len(L['restarts']) > self.R:", 'test_v011_s2a.py', 'S2A D9.2: תקציב ההפעלות מחדש מאפשר הפעלה רביעית'),
    ('tradestate.py', "    twin=('twin', REDUCING), manifest=('halt', HALTED),", "    twin=('twin', HALTED), manifest=('halt', HALTED),", 'test_v011_s2a.py', 'S2A M3-9: עותק נוסף עובר לעצירה מלאה'),
    ('monitors.py', '    if stop_t is None: return []', '    return []', 'test_v011_s2a.py', 'S2A M10-2: מעקב "קנייה אחרי עצירה" לא יורה לעולם'),
    ('livebot.py', "        if side == 'sell' and 'guards' in ps and self.safe('guards_failclosed', True) and getattr(self, '_guards_sells', True): ps.pop('guards')\n        return", '        return', 'test_v011_s2a.py', 'S2A M10-3: שומר היציאות מדלג על צעדים עם השהיה'),
    ('monitors.py', "    if W.get('t_first') is not None and not live and not n_new and int(W.get('n_idle') or 0) > 2 and now - float(W.get('t_live') or W['t_first']) > ne + 2 * st + 1e-6 and 'live' not in paged:", "    if W.get('t_first') is not None and not n_new and now - float(W['t_first']) > 2 * st + 1e-6 and 'live' not in paged:", 'test_v011_s2a.py', 'S2A M10-4: שומר היציאות דורש שליחה חדשה כל 2 צעדים'),
    ('monitors.py', "    cancel = [o['cid'] for o in opn if (o['side'] == 'buy' and gap < -mq / 2) or (o['side'] == 'sell' and gap > mq / 2)]\n    stale = []", '    cancel = []\n    stale = []', 'test_v011_s2a.py', 'S2A D9.3: ההתאמה לא מבטלת פקודה בצד הלא נכון'),
    ('tools/ci/switchcov.py', "READERS = (('safe', 'live'), ('ES', 'engine'), ('_en', 'enforce'), ('EN', 'enforce'))", "READERS = (('safe', 'live'), ('_en', 'enforce'), ('EN', 'enforce'))", 'test_v011_s2a.py', 'S2A D3: הסורק מדלג על קורא הבטיחות של המנוע'),
    ('tools/ci/gapreg.py', '    if scan_events: lit |= set(re.findall(', '    if False: lit |= set(re.findall(', 'test_v011_s2a.py', 'S2A D4: אין סריקה של _event(..., code=)'),
    ('phone.py', "            if mode != 'on':", "            if mode == 'off':", 'test_v011_s2a.py', 'S2A M3 טלפון: /kill פועל בצל'),
    ('phone.py', "            if not chat or chat not in allow: self.st['ignored']", "            if not chat: self.st['ignored']", 'test_v011_s2a.py', "S2A M3 טלפון: פקודה מצ'אט שלא ברשימה מתקבלת"),
    ('outbox.py', '            if self.prio: due.sort(', '            if False: due.sort(', 'test_v011_s2a.py', 'S2A M3: תיבת הדואר היוצא בלי עדיפות'),
    # V0.11 stage 2, batch S2A, the fix round after the adversarial review (the sub-switches, the watchdog with a moving clock, the restart budget in the
    # bot, the state record's time rules, the phone beside the setup, the CI bots): each break must fail tests/test_v011_s2a_fix.py
    ('livebot.py', "                if v == 'off': ctx['na'].setdefault(k, 'switched_off')", '                pass', 'test_v011_s2a_fix.py', 'S2A תיקון L: מתג-משנה כבוי של השער לא מכבה את הבדיקה'),
    ('livebot.py', "                return eff_[k_] == 'on'", "                return m_ == 'on'", 'test_v011_s2a_fix.py', 'S2A תיקון L: בדיקה שבצל נאכפת כשהשער עצמו פועל'),
    ('pretrade.py', '    live_ = lambda xs: [x for x in xs if x.check not in na]', '    live_ = lambda xs: list(xs)', 'test_v011_s2a_fix.py', 'S2A תיקון L: קוד של בדיקה כבויה עדיין נמצא ונרשם'),
    ('livebot.py', "            code_ = str((g['code_enf'] if enf1_ else g.get('code')) or 'G_SAFETY_INPUT')", "            code_ = str(g.get('code') or 'G_SAFETY_INPUT')", 'test_v011_s2a_fix.py', 'S2A תיקון L3: דחייה נאכפת נרשמת תחת הבדיקה הראשונה גם כשהיא רק בצל'),
    ('livebot.py', "            new_ids = [c_ for c_ in O_ if (c_ not in ss_ if ss_ is not None else not O_[c_].get('final'))]", "            new_ids = [c_ for c_ in O_ if abs(float(O_[c_].get('placed') or 0) - now) < 1e-6]", 'test_v011_s2a_fix.py', 'S2A תיקון M: שומר היציאות מזהה ניסיון לפי שוויון בין שתי קריאות שעון'),
    ('monitors.py', "    if (n_new or (live and not (old and fresh))) and W.get('t_first') is None:", "    if n_new and W.get('t_first') is None:", 'test_v011_s2a_fix.py', 'S2A תיקון M: פקודת יציאה שכבר נחה בבורסה לא נחשבת ניסיון שנשלח'),
    ('monitors.py', "    if W.get('t_first') is None and int(W.get('n_want') or 0) > 2 and now - W['t_want'] > 2 * st + 1e-6 and 'first' not in paged:", "    if W.get('t_first') is None and now - W['t_want'] > 2 * st + 1e-6 and 'first' not in paged:", 'test_v011_s2a_fix.py', 'S2A תיקון M: "2 צעדים" נמדדים בשניות ולא בצעדים שרצו'),
    ('monitors.py', "            if W.get('t_mkt') is not None: W['t_mkt'] = min(float(W['t_mkt']) + dt, now)", '            pass', 'test_v011_s2a_fix.py', 'S2A תיקון M: זמן תחת עצירה של שלב 0 נספר נגד היציאה'),
    ('monitors.py', "    if maker_age_s is not None and maker_s is not None and float(maker_age_s) > float(maker_s) + ne + 2 * st + 1e-6 and 'maker' not in paged:", '    if False:', 'test_v011_s2a_fix.py', 'S2A תיקון M: אין גבול לשלב הלימיט של מרדף היציאה'),
    ('livebot.py', 'ns_ = few_(fb_ + own_); ow_ =', 'ns_ = few_(fb_); ow_ =', 'test_v011_s2a_fix.py', 'S2A תיקון M: יציאה מלאה שנחה בבורסה נחשבת "אין ביטקוין פנוי"'),
    ('livebot.py', "                        if real_:\n                            try: (getattr(self.notify, 'critical', None) or (lambda k_, t_: self.notify(t_)))('money', f'⚠️ {self.label}: יציאה של הליבה לא יצאה בזמן: {why_}')", "                        if True:\n                            try: (getattr(self.notify, 'critical', None) or (lambda k_, t_: self.notify(t_)))('money', f'⚠️ {self.label}: יציאה של הליבה לא יצאה בזמן: {why_}')", 'test_v011_s2a_fix.py', 'S2A תיקון M: התראת יציאה לטלפון גם על חשבון נייר'),
    ('monitors.py', '        if rests_by_design(r):', '        if False:', 'test_v011_s2a_fix.py', 'S2A תיקון M: כל קנייה של סולם הקציר מעל 6 שעות מסומנת'),
    ('livebot.py', "                if W.get('t_want') is not None: W['mkt_n'] = int(W.get('mkt_n') or 0) + len([c_ for c_ in mk_ids if c_ in new_ids])", "                if W.get('t_want') is not None: W['mkt_n'] = int(W.get('mkt_n') or 0) + len(new_ids)", 'test_v011_s2a_fix.py', 'S2A תיקון M: התראת הקצב סופרת גם תמחור מחדש של פקודת לימיט'),
    ('pretrade.py', "    tgt = float(E['buy']) if _num(E.get('cut')) is None else max(float(E['buy']), float(E['cut']))", "    tgt = float(E['buy'])", 'test_v011_s2a_fix.py', 'S2A תיקון O: ביטול-בהורדה לפי המחיר הנוכחי בלבד (לולאת ביטול ושליחה)'),
    ('livebot.py', "final=bool(r.get('final')) and not self._lost_wait(r), status=r.get('status'),", "final=bool(r.get('final')), status=r.get('status'),", 'test_v011_s2a_fix.py', 'S2A תיקון O: קנייה שאבדה ועדיין מוחזקת לא נספרת בכמות הצפויה'),
    ('livebot.py', '            if qty < q0_ and not lim.ok(qty, ref):', '            if False:', 'test_v011_s2a_fix.py', 'S2A תיקון O: יציאה שנחתכה מתחת למינימום נשלחת'),
    ('pretrade.py', "    for c, k in NOT_BUILT.items(): out.setdefault(c, 'not_built:' + k)", '    pass', 'test_v011_s2a_fix.py', 'S2A תיקון O: מה שלא נבנה בגרסה לא מסומן "לא רלוונטי"'),
    ('pretrade.py', "            if 'plan_parts' not in na:              # the parts verdict alone waits for stage 0's plan_parts_gate (S0-13, S0-15)", '            if True:', 'test_v011_s2a_fix.py', 'S2A תיקון O: חלקי התוכנית נבדקים גם כשהפריט של שלב 0 כבוי'),
    ('livebot.py', '            loop = str(loop) if str(loop) in RB_LOOPS else RB_LOOPS[0]', '            loop = str(loop)', 'test_v011_s2a_fix.py', 'S2A תיקון P: הפעלה מחדש של התהליכון נספרת בלולאה נפרדת בלי צעדים'),
    ('livebot.py', '            TS.RestartBudget(state=self._rb_state).started(self.clock(), loops=RB_LOOPS)', '            pass', 'test_v011_s2a_fix.py', 'S2A תיקון P: כל הפעלה של הבוט נספרת כתקיעה'),
    ('tradestate.py', "            self.s['escalated'] = None; self.s['cleared'] = dict(t=round(float(t), 3), loop=str(loop), by='ok', since=e.get('t'))", '            pass', 'test_v011_s2a_fix.py', 'S2A תיקון P: הסלמה של תקציב ההפעלות מחדש לא מסתיימת לעולם'),
    ('livebot.py', '                    rb_.started(t_); return []', '                    pass', 'test_v011_s2a_fix.py', 'S2A תיקון P: שינה של המחשב נספרת כתקיעה של המבצע'),
    ('livebot.py', '                try: self._states_owner_resume()', '                try: pass', 'test_v011_s2a_fix.py', 'S2A תיקון P: החידוש של הבעלים לא מגיע לרישום מצבי המסחר'),
    ('tradestate.py', "and not H[c].get('denied') and now - float(H[c].get('cleared') or now) >= float(t_clear))", "and not H[c].get('denied'))", 'test_v011_s2a_fix.py', 'S2A תיקון P: סיבת שלמות מתחדשת מיד, בלי T_clear'),
    ('tradestate.py', "        if H[c].get('kind') in SELF_END or c in (owner_cleared or ()):", '        if True:', 'test_v011_s2a_fix.py', 'S2A תיקון P: סיבה של כלל כסף משתחררת ברישום בלי הבעלים'),
    ('tradestate.py', "                for c in ready: H[c]['denied'] = True", '                for c in ready: H.pop(c, None)', 'test_v011_s2a_fix.py', 'S2A תיקון P: אחרי תקרת החידושים הרישום חוזר לפעיל בלי הבעלים'),
    ('tradestate.py', "and H[c].get('kind') == 'integrity' and not H[c].get('denied') and now - float(H[c].get('cleared') or now) >= float(t_clear))", "and H[c].get('kind') == 'integrity' and now - float(H[c].get('cleared') or now) >= float(t_clear))", 'test_v011_s2a_fix.py', 'S2A תיקון P: סיבה שהתקרה דחתה מתחדשת לבד מאוחר יותר (חלון נגלל, סיבה אחרת, הפעלה מחדש)'),
    ('phone.py', '        if not allow: return []                                    # nobody could be answered: nothing is read (and nothing confirmed away)', '        pass', 'test_v011_s2a_fix.py', "S2A תיקון Q: הטלפון קורא הודעות גם בלי צ'אט ברשימה"),
    ('phone.py', "            self.hold_until = now + CONFLICT_HOLD_S; c = self.st.setdefault('conflict', {});", "            self.hold_until = 0.; c = self.st.setdefault('conflict', {});", 'test_v011_s2a_fix.py', 'S2A תיקון Q: הטלפון נלחם על ההודעות מול קורא אחר (409)'),
    ('engine.py', "    if EN('phone')=='off' or not conf.get('telegram_token') or not phone_allow(): return False", "    if EN('phone')=='off' or not conf.get('telegram_token'): return False", 'test_v011_s2a_fix.py', "S2A תיקון Q: לולאת הטלפון רצה לפני שיש צ'אט"),
    ('engine.py', '            if e_.code==409: raise PHN.Conflict()', '            if False: raise PHN.Conflict()', 'test_v011_s2a_fix.py', 'S2A תיקון Q: 409 מטלגרם לא מזוהה כקורא נוסף'),
    ('engine.py', "        if str(sn_.get('chat') or '') in al_ and time.time()-float(sn_.get('t') or 0)<86400: return str(sn_['chat']),None", "        if False: return str(sn_['chat']),None", 'test_v011_s2a_fix.py', "S2A תיקון Q: ההגדרה לא מוצאת את הצ'אט כשהטלפון כבר קרא את ההודעה"),
    ('engine.py', "restart_note('executor','thread_restart') if str(n_).startswith('live_')", "restart_note('thread','thread_restart') if str(n_).startswith('live_')", 'test_v011_s2a_fix.py', 'S2A תיקון Q3: המפקח מדווח הפעלה מחדש תחת שם לולאה משלו'),
    ('tools/ci/switchcov.py', '                    if i_ in dead[f] or not pat.search(ln): continue', '                    if not pat.search(ln): continue', 'test_v011_s2a_fix.py', 'S2A תיקון R: טבלת מתגים שאף מבחן לא קורא נספרת כהוכחה'),
    ('tools/ci/gapreg.py', "        if not any(re.search(re.escape(it) + r'(?!\\d)', nm) for nm in names):", '        if False:', 'test_v011_s2a_fix.py', 'S2A תיקון R: פריט שלב 0 בלי מבחן לא מדווח'),
    ('tools/ci/gapreg.py', '            w_ = ck if ck in na else (pt_ if pt_ in na else None)', '            w_ = ck if ck in na else None', 'test_v011_s2a_fix.py', 'S2A תיקון R: חלק של בדיקה שהספק שלו כבוי נספר כמכוסה'),
    # V0.11 stage 2, batch S2A, the second fix round (the watchdog's target, an enforced wait beside checks that only watch, the record's own ticket, the setup
    # and a stranger's chat, and the breaks the re-check found uncaught, A1..A14): each break must fail tests/test_v011_s2a_fix.py
    ('livebot.py', "            ref_ = MO.core_ref(D, S_, now, bool(co_.get('pending')), owes_)", '            ref_ = MO.core_ref(D, None, now)', 'test_v011_s2a_fix.py', 'S2A תיקון 2 M11: השומר מחזיק את הליבה ליעד שקפא בהחלטת היום ולא לגודל האחרון שלה'),
    ('monitors.py', "    elif float(now) - float(O['t']) > ps and want_now is not None:", '    elif False:', 'test_v011_s2a_fix.py', 'S2A תיקון 2 M16: ליבה שהפסיקה לענות נבדקת לנצח מול הגודל הישן שלה'),
    ('livebot.py', "and short_ <= .01 and not mo_: return 'band', 0.", "and False: return 'band', 0.", 'test_v011_third.py', 'S2A סבב 3 G11 (M19, A14): יציאה מול יעד התוכנית נדרשת גם בתוך הרצועה'),
    ('monitors.py', "    if x <= float(lot) * (1 + 1e-6): done = ref['t']", "    if x <= 0.: done = ref['t']", 'test_v011_s2a_fix.py', 'S2A תיקון 2 M15 (A14): שארית מתחת למינימום הבורסה נספרת כיציאה שלא נגמרה'),
    ('monitors.py', "    if ref is None or ref['ans'] in NO_TRADE: return 0.", '    if ref is None: return 0.', 'test_v011_s2a_fix.py', 'S2A תיקון 2 M13: תשובת "לא סוחרים" של הליבה נחשבת החלטה שלא בוצעה'),
    ('livebot.py', "                    w_ = cb; src_ = 'held'", '                    pass', 'test_v011_s2a_fix.py', 'S2A תיקון 2 M17: אחרי שדרוג באמצע היום מה שהליבה כבר מחזיקה נחשב סטייה'),
    ('livebot.py', "            if self._en('post_trade') == 'off' and self._en('flow_brake') == 'off': c.pop('sized', None); return", '            if False: return', 'test_v011_s2a_fix.py', 'S2A תיקון 2 M18: הרישום של גודל הליבה נשמר גם כשהמתגים כבויים (לא שלב 1 בדיוק)'),
    ('livebot.py', "for k_ in ('mode', 'dial', 'cap', 'scale', 'harvest', 'flow') if was and in_[k_] != w0.get(k_)]", "for k_ in ('mode', 'dial', 'cap', 'scale', 'harvest', 'flow') if False]", 'test_v011_s2a_fix.py', 'S2A תיקון 2 M11-M14: הרישום לא אומר מה גרם לליבה להתאים את עצמה'),
    ('pretrade.py', "    for v, xs in (('deny', den), ('wait', waits)):", "    for v, xs in (('deny', den), ('wait', [] if den else waits)):", 'test_v011_s2a_fix.py', 'S2A תיקון 2 L5: בדיקה שרק צופה מבטלת המתנה נאכפת'),
    ('pretrade.py', "    if kind == 'risk' and asked('inflight') and E is not None and _num(E.get('buy')) is not None:", "    if kind == 'risk' and 'side_size' not in na and asked('inflight') and E is not None and _num(E.get('buy')) is not None:", 'test_v011_s2a_fix.py', 'S2A תיקון 2 L5: כיבוי בדיקת הגודל מכבה גם את ההמתנה למילוי מאוחר'),
    ('livebot.py', "[(r_, 'wait') for r_ in g.get('waits') or []]\n", "[(r_, 'would') for r_ in g.get('waits') or []]\n", 'test_v011_s2a_fix.py', 'S2A תיקון 2 L7 (A7): המתנה נספרת כהיה-נדחה'),
    ('livebot.py', " and z_.get('dec') == cc.get('day')) if x_ is not None])", ') if x_ is not None])', 'test_v011_s2a_fix.py', 'S2A תיקון 2 O6 (A1): ביטול-בהורדה מזכה גם מרדף של החלטה ישנה'),
    ('pretrade.py', " and not x.get('lost') and x.get('sleeve') not in SLEEVES_OWNER]", " and x.get('sleeve') not in SLEEVES_OWNER]", 'test_v011_s2a_fix.py', 'S2A תיקון 2 O7 (A2): קנייה שאבדה נבחרת לביטול לפני יציאה ב-20 פקודות'),
    ('livebot.py', 'few_ = lambda x: not lim.ok(lim.qty(max(x, 0.)), px_)', 'few_ = lambda x: x < lim.base_min - 1e-12', 'test_v011_s2a_fix.py', 'S2A תיקון 2 O8: מינימום הדולרים של הבורסה לא נבדק, והבעלים מקבל התראה על יציאה שאי אפשר לשלוח'),
    ('livebot.py', '            p = ask - t if ask - bid > 2 * t else ask\n            a_ =', '            p = ask\n            a_ =', 'test_v011_s2a_fix.py', 'S2A תיקון 2 O9: המחיר של הבדיקה הפיזית שונה ממחיר הלימיט של המרדף'),
    ('livebot.py', '        return lim.px_sell(bid * .997)', '        return lim.px_sell(bid)', 'test_v011_s2a_fix.py', 'S2A תיקון 2 O9: המחיר של הבדיקה הפיזית שונה ממחיר ה-IOC של המרדף'),
    ('livebot.py', "                hold_w = hold_ or (None if self.cfg['sleeves'].get('core', True) else 'core_off')", '                hold_w = hold_', 'test_v011_s2a_fix.py', 'S2A תיקון 2 O10 (A5): ליבה שהבעלים כיבה מקבלת התראה על יציאה חסומה'),
    ('livebot.py', '            self._states_owner_resume(); self._states_step(); self.save()\n        return dict(ok=True, cleared=cz_', '            self.resume(); self._states_step(); self.save()\n        return dict(ok=True, cleared=cz_', 'test_v011_s2a_fix.py', 'S2A תיקון 2 P9: כפתור הרישום מסיר גם עצירות וחסימות אמיתיות'),
    ('livebot.py', 'block=self._stage0_block() if wt_ else None)', 'block=None)', 'test_v011_s2a_fix.py', 'S2A תיקון 2 P9: הדף לא אומר שהמסחר עצמו חסום כשהוא מבקש אישור לרישום'),
    ('livebot.py', "        if self._en('states') == 'off': return dict(ok=False, error='מצבי המסחר כבויים (enforce.states): אין רישום לאשר')", '        pass', 'test_v011_s2a_fix.py', 'S2A תיקון 2 P10: כפתור הרישום כותב רישום גם כשמצבי המסחר כבויים'),
    ('tradestate.py', "        if H[c].get('kind') in SELF_END or c in (owner_cleared or ()):", "        if H[c].get('kind') in SELF_END:", 'test_v011_s2a_fix.py', 'S2A תיקון 2 P11 (A3): סיבה שהבעלים הסיר בעצמו ממשיכה לחכות לו ברישום'),
    ('tradestate.py', "        for L in self.s['loops'].values(): L.update(restarts=[])", '        pass', 'test_v011_s2a_fix.py', 'S2A תיקון 2 P12 (A9): אישור הבעלים לא מחזיר את תקציב ההפעלות מחדש'),
    ('tradestate.py', "        if (self.s.get('escalated') or {}).get('loop') not in (None, *loops): self.s['escalated'] = None", '        pass', 'test_v011_s2a_fix.py', 'S2A תיקון 2 P14: הסלמה של לולאה שכבר לא קיימת לא מסתיימת לעולם'),
    ('engine.py', "r=bot.states_ticket() if consent_ok('states_ticket',b) else", 'r=bot.states_ticket() if True else', 'test_v011_s2a_fix.py', 'S2A תיקון 2 P15: רישום מצבי המסחר נמחק בלי אישור בלחיצה'),
    ('control.html', "states_ticket:{run:c=>lp('states_ticket',{confirm:c})", "states_ticket:{run:c=>lp('resume',{confirm:c})", 'test_v011_s2a_fix.py', 'S2A תיקון 2 P16: כפתור הרישום בדף שולח את "המשך אחרי עצירה"'),
    ('control.html', "ask:s=>(s.block?'קודם כול, המסחר עצמו חסום עכשיו: '+s.block.why", "ask:s=>(false?'קודם כול, המסחר עצמו חסום עכשיו: '+s.block.why", 'test_v011_s2a_fix.py', 'S2A תיקון 2 P16: חלון האישור של הרישום לא אומר שהמסחר עצמו חסום'),
    ('phone.py', "self.st['ignored'] = int(self.st.get('ignored') or 0) + 1; continue", "self.st['ignored'] = int(self.st.get('ignored') or 0) + 1; self.st['seen'] = dict(chat=chat, t=round(float(self.clock()))); continue", 'test_v011_s2a_fix.py', "S2A תיקון 2 Q4: הצ'אט של זר נשמר בתור הצ'אט האחרון"),
    ('engine.py', '            if c_ is not None and (not al_ or str(c_) in al_ or', '            if c_ is not None and (True or str(c_) in al_ or', 'test_v011_s2a_fix.py', "S2A תיקון 2 Q5: ההגדרה לוקחת את הצ'אט של זר שההודעה שלו מחכה"),
    ('engine.py', "        if str(sn_.get('chat') or '') in al_ and time.time()-", "        if sn_.get('chat') and time.time()-", 'test_v011_s2a_fix.py', "S2A תיקון 2 Q5: ההגדרה לוקחת צ'אט של זר שגרסה קודמת שמרה"),
    ('engine.py', '    with TG_UPD:\n        try: o_=json.loads(', '    if True:\n        try: o_=json.loads(', 'test_v011_s2a_fix.py', 'S2A תיקון 2 Q7 (A13): הטלפון קורא הודעות גם כשההגדרה קוראת אותן (409)'),
    ('control.html', "' · קניות שנחות בבורסה לפי התכנון: '+(m.resting||0)", "''", 'test_v011_s2a_fix.py', 'S2A תיקון 2 P16: הדף לא מראה כמה קניות נחות בבורסה לפי התכנון'),
    ('livebot.py', '            tol = max(lot, band / mid) * (1 + 1e-6)', '            tol = 5 * max(lot, band / mid)', 'test_v011_third.py', 'S2A סבב 3 G10 (M15, A14): הסטייה המותרת להחלטה שלא בוצעה פי 5'),
    ('monitors.py', "    if x <= float(lot) * (1 + 1e-6): done = ref['t']", "    if x <= 5 * float(lot): done = ref['t']", 'test_v011_s2a_fix.py', 'S2A תיקון 2 M15 (A14): יציאה נחשבת גמורה כשנשארו 5 מנות'),
    # V0.11 stage 2, batch S2B (B3: M4 the collar and the velocity hold, X4 the venue ladder and the fee watchdog, M5 the flow brake and conservation, M6 the headroom and the
    # guardian's audit, D13.2 the sentinel): each break must fail tests/test_v011_s2b.py (the synthetic sections; the stored-minute ports skip in the mutant's copy)
    ('livebot.py', '                if k_ not in eff_: eff_[k_] = PT.effective(self._en, *k_)[0]', '                if k_ not in eff_: eff_[k_] = PT.effective(self._en, r.check)[0]', 'test_v011_s2b.py', 'S2B M4/M5/M6: קוד של מנגנון שבצל נאכף כשהשער פועל (הצל משנה פקודה)'),
    ('refprice.py', '    return _med(out + [mid])', '    return mid', 'test_v011_s2b.py', 'S2B M4-1: הייחוס הוא האמצע של CEX.IO לבדו'),
    ('refprice.py', '    if p is None or t is None or float(now) - t > float(max_age): return None', '    if p is None or t is None: return None', 'test_v011_s2b.py', 'S2B M4: מקור ייחוס ישן נספר כטרי'),
    ('pretrade.py', '        jump = vm > vt and vo > vt                     # M4: the CEX.IO move seen on a second venue too is a real jump, on CEX.IO alone a glitch', '        jump = False', 'test_v011_s2b.py', 'S2B M4-2: עצירת המהירות לא בודקת את הזירה השנייה (קפיצה אמיתית נחשבת תקלה)'),
    ('refprice.py', '    return vr, vm, max(vb, vn)', '    return vr, vm, 0.', 'test_v011_s2b.py', 'S2B M4-2: המהירות לא מודדת את Bitstamp ו-Binance (קפיצה אמיתית נחשבת תקלה)'),
    ('pretrade.py', "        if px is not None and px < lo - tick: notes.append(('G_COLLAR_REF', f'יציאה ב-", "        if px is not None and px < lo - tick: codes.append(('G_COLLAR_REF', f'יציאה ב-", 'test_v011_s2b.py', 'S2B M4-3: יציאה נדחית במקום תמחור מחדש'),
    ('pretrade.py', "        if l1.get('l1a') or l1.get('l1b'): notes.append(('G_STALE_QUOTE', 'יציאה תחת מחיר ישן", "        if l1.get('l1a') or l1.get('l1b'): codes.append(('G_STALE_QUOTE', 'יציאה תחת מחיר ישן", 'test_v011_s2b.py', 'S2B M4-5: L1 מעכב יציאה כמו קנייה'),
    ('venuewatch.py', "        if not R['on'] and R['n'] >= L1A_MIN and R['mg'] is not None and R['mg'] >= L1A_BP:", "        if not R['on'] and R['n'] >= L1A_MIN:", 'test_v011_s2b.py', 'S2B M4-4: בדיקת המחיר הישן בלי תנאי הפער'),
    ('refprice.py', '    w2 = max(f2, c * max(xm)) if xm else f2', '    w2 = c * max(xm) if xm else f2', 'test_v011_s2b.py', 'S2B M4: רצועה 2 בלי הרצפה (40 נ"ב)'),
    ('pretrade.py', "            if sleeve == 'core': notes.append(('G_VELOCITY', f'קפיצה אמיתית", "            if False: notes.append(('G_VELOCITY', f'קפיצה אמיתית", 'test_v011_s2b.py', 'S2B M4: קפיצה אמיתית מעכבת את הליבה'),
    ('pretrade.py', "        else: deny('collar', 'G_SAFETY_INPUT', 'רצועת המחיר פעילה ואין לה הקשר', 'collar')", '        else: pass', 'test_v011_s2b.py', 'S2B M4: רצועה פעילה בלי הקשר עוברת בשקט'),
    ('venuewatch.py', "        W['l2b'] = float(now) - float(W['l2b_since']) > L2B_H * 3600", "        W['l2b'] = True", 'test_v011_s2b.py', 'S2B X4: L2b בלי 6 השעות'),
    ('venuewatch.py', "    if tb > 0: why.append(f'tradingFeeBalanceAmount {tb:g}')", "    if False: why.append('')", 'test_v011_s2b.py', 'S2B X4 L2d: עמלה ששולמה מיתרת קידום לא נחשבת עמלה'),
    ('engine.py', '            if l2b_: LVB._venue_l2(\'l2b\',f"{VWM.HE[\'l2b\']} ({W.get(\'l2b_why\')})",tell=False)', '            if False: pass', 'test_v011_s2b.py', 'S2B X4: L2b של המנוע לא נרשם כהקפאה במבצע'),
    ('livebot.py', "                if mv != 'off' and int(L['ep'].get(k_) or 0) > int(ep0.get(k_) or 0):", "                if int(L['ep'].get(k_) or 0) > int(ep0.get(k_) or 0):", 'test_v011_s2b.py', 'S2B X4: סולם הזירה כבוי ובכל זאת רושם'),
    ('pretrade.py', "        if float(cs.get('used') or 0.) + float(q) > float(cs['intended']) + lot + 1e-9:", '        if False:', 'test_v011_s2b.py', 'S2B M5 D8.3: אין בדיקת שימור (מולא + חי מעל הכוונה)'),
    ('pretrade.py', "    if ch.get('final') and (ft is None or float(now) - ft >= float(settle_s) - 1e-9): return f", "    if ch.get('final'): return f", 'test_v011_s2b.py', 'S2B M5 D8.3: אין חלון התייצבות (ילד שבוטל זה עתה נספר בממולא בלבד)'),
    ('pretrade.py', '        u = late + int(bad_cancels) + float(echo_fills) / a + int(unexplained) + max(0, int(live_orders) - int(intents))', '        u = late + int(bad_cancels)', 'test_v011_s2b.py', 'S2B M5 D9.6: בלם הזרימה בלי הד מילויים ושליחות לא מוסברות'),
    ('pretrade.py', "        if S['Es'] >= self.s_min and S['Es'] > self.r * max(S['Ec'], 1e-9): why = 'ratio'", "        if False: why = 'ratio'", 'test_v011_s2b.py', 'S2B M5 D9.6: בלם הזרימה בלי בדיקת היחס'),
    ('pretrade.py', "    if _num(tu.get('cap')) is not None and px and float(tu.get('used') or 0.) + float(q) * float(px) > float(tu['cap']) + 1e-6:", '    if False:', 'test_v011_s2b.py', 'S2B M5 (c): אין תקרת מחזור יומי'),
    ('livebot.py', "            if rec.get('side') != 'buy' or rec.get('sleeve') in ('liq', 'manual', 'test', 'drill') or rec.get('external'):", "            if rec.get('external'):", 'test_v011_s2b.py', 'S2B M5-5: ניסיונות יציאה נספרים בבלם הזרימה'),
    ('livebot.py', "                kind = 'integrity' if api_ else 'money'", "                kind = 'money'", 'test_v011_s2b.py', 'S2B M5: עצירת בלם בזמן תקלת API נרשמת ככלל כסף'),
    ('pretrade.py', '        elif ex >= cap - mo - 1e-9 and (ep is None or ex > float(ep) + lot + 1e-9):', '        elif ex >= cap - mo - 1e-9:', 'test_v011_s2b.py', 'S2B M6: מרווח בלי תנאי החשיפה המוסברת (תוכנית בתקרה נחשבת הפרה)'),
    ('pretrade.py', "        if x.get('hard') and ex + ou > cap + lot + 1e-9:", '        if False:', 'test_v011_s2b.py', 'S2B M6: תקציב המסלול לא נאכף כתקרה קשה'),
    ('guardian.py', '    if unknown and bt is not None and float(now) >= bt + float(grace):', '    if unknown:', 'test_v011_s2b.py', 'S2B M6: השומר פועל על פקודה לא מוכרת לפני חותמת האתחול והחסד'),
    ('guardian.py', "        if side == 'BUY': buys.append((q if stop else max(q - f_, 0.)) * px)", "        if side == 'BUY' and not stop: buys.append(max(q - f_, 0.) * px)", 'test_v011_s2b.py', 'S2B M6-2: פקודות עצירה לא נספרות בחשיפה'),
    ('guardian.py', "        if exp >= cap - mo - 1e-9 and exp > ep_ + lot + 1e-9: out['findings'].append(", "        if exp >= cap - 1e-9 and exp > ep_ + lot + 1e-9: out['findings'].append(", 'test_v011_s2b.py', 'S2B M6-1: הסף הוא H במקום H פחות הפקודה הגדולה'),
    ('refprice.py', "    if 'bs' in al and ('bn' in al or 'bn' in prev) or ('bn' in al and 'bs' in prev): kind = 'jump'", "    if 'bs' in al: kind = 'jump'", 'test_v011_s2b.py', 'S2B D13.2: זקיף הקפיצות קורא ל-Bitstamp לבד קפיצה אמיתית'),
    ('policy.py', "                   'flow_brake': ('on',), 'headroom': ('on',), 'venue_freeze': ('on',)", "                   'headroom': ('on',), 'venue_freeze': ('on',)", 'test_v011_s2b.py', 'S2B: בלם הזרימה מקבל on לפני המצבים האכופים'),
    # V0.11 stage 2, batch S2B, the fix round: each break must fail tests/test_v011_s2b_fix.py (the label names the section that should notice it)
    ('pretrade.py', "    r['waits'] = list(wait) if (ra and not is_exit) else []", "    r['waits'] = []", 'test_v011_s2b_fix.py', 'S2B תיקון W1: "היה נדחה" של מנגנון בצל מחליף המתנה שהשער אוכף (הפקודה יוצאת מוקדם)'),
    ('pretrade.py', "    for v, xs in (('deny', den), ('wait', waits)):", "    for v, xs in (('deny', den),):", 'test_v011_s2b_fix.py', 'S2B תיקון W1: ההמתנה לא נאכפת כשיש לצידה "היה נדחה" (החלטה אחת לכל התשובה, לא לכל סיבה)'),
    ('livebot.py', "            main_ = PT.who(r0_); K_ = G.setdefault('checks', {}); seen_ = {main_}; x_['check'] = main_", "            main_ = PT.who(r0_); K_ = G.setdefault('checks', {}); seen_ = {main_, 'collar', 'flow', 'headroom'}; x_['check'] = main_", 'test_v011_s2b_fix.py', 'S2B תיקון W4: ה"היה נדחה" של הרצועה והמרווח נבלע ברישום של מי שהחליט'),
    ('livebot.py', "            ref = [v for v in (_f(rf_.get(k_)) for k_ in ('binance', 'bitstamp')) if v]", '            ref = [float(v) for v in rf_.values() if v]', 'test_v011_s2b_fix.py', 'S2B תיקון Q1: כל ערך ב-plan.ref נקרא כמחיר (המחיר החלופי של המרדף אובד)'),
    ('engine.py', "            if v_: out['ref_vol']=v_", "            if False: out['ref_vol']=v_", 'test_v011_s2b_fix.py', 'S2B תיקון Q2: המנוע לא שולח לזקיף את התנודתיות (לא רלוונטי לתמיד)'),
    ('livebot.py', "r_ = RF.sentinel_step(R, row, self.plan.get('ref_vol') if isinstance(self.plan, dict) else None,", 'r_ = RF.sentinel_step(R, row, None,', 'test_v011_s2b_fix.py', 'S2B תיקון Q1: הזקיף לא קורא את התנודתיות מהתוכנית'),
    ('venuewatch.py', "    if old is None: P['since'] = float(now); P.pop('chg', None); return None", '    if old is None: old = {}; seen = set()', 'test_v011_s2b_fix.py', 'S2B תיקון J1: הקריאה הראשונה של עמוד משפטי נחשבת שינוי (התראת שווא בהפעלה הראשונה)'),
    ('venuewatch.py', '              notices=[s for h, s in nt.items() if h not in seen])', '              notices=list(nt.values()))', 'test_v011_s2b_fix.py', 'S2B תיקון J1: סעיף רגיל על משיכה בלבד נחשב הודעה חדשה'),
    ('venuewatch.py', '        m = LAST_RE.match(x); d = date_of(m.group(1)) if m else None\n        if d is None: continue', "        m = re.search(r'last\\s+updated?(.{0,40})', x, re.I); d = m.group(1) if m else None\n        if d is None: continue", 'test_v011_s2b_fix.py', 'S2B תיקון J1: משפט שמדבר על תאריך העדכון נחשב מסמך'),
    ('venuewatch.py', "    if not docs: P['fail'] = int(P.get('fail') or 0) + 1; return None", '    if not docs: return None', 'test_v011_s2b_fix.py', 'S2B תיקון J1: עמוד שלא נקרא עובר בשקט כ"אין שינוי"'),
    ('venuewatch.py', '    both = bool(l2a and l2b)', '    both = bool(l2a or l2b)', 'test_v011_s2b_fix.py', 'S2B תיקון J1 (X4-3): L3 הוא "או" במקום "וגם"'),
    ('venuewatch.py', "    W['l3'] = bool(why); W['l3_why'] = ', '.join(why) or None", "    if any(p_.get('notices') for p_ in (W.get('legal') or {}).values()): why.append('page')\n    W['l3'] = bool(why); W['l3_why'] = ', '.join(why) or None", 'test_v011_s2b_fix.py', 'S2B תיקון J1: L3 מטקסט של עמוד בלבד'),
    ('engine.py', "        if n_>=4 or (n_ and not P_.get('fail')): continue ", '        if n_: continue ', 'test_v011_s2b_fix.py', 'S2B תיקון J5: עמוד שלא נקרא לא מנוסה שוב באותו יום'),
    ('engine.py', '        if LVB is not None:\n            with LVB.lock:\n                if l2b_:', '        if LVB is not None:\n            if True:\n                if l2b_:', 'test_v011_s2b_fix.py', 'S2B תיקון J5: שומר הזירה כותב לספרי המבצע בלי המנעול שלו'),
    ('venuewatch.py', '        mg = same_side(g, gn) ', '        mg = None if g is None else abs(g) ', 'test_v011_s2b_fix.py', 'S2B תיקון Y1: L1a מול Bitstamp לבד'),
    ('venuewatch.py', '    bad = m is not None and mn is not None and ((m > L2A_DAY_BP and mn > L2A_DAY_BP) or (m < -L2A_DAY_BP and mn < -L2A_DAY_BP))', '    bad = m is not None and abs(m) > L2A_DAY_BP; mn = m if mn is None else mn', 'test_v011_s2b_fix.py', 'S2B תיקון Y1 (X4-1): L2a מול מקור ייחוס אחד'),
    ('venuewatch.py', '    if a is None or b is None or (a > 0) != (b > 0): return None', '    if a is None or b is None: return None', 'test_v011_s2b_fix.py', 'S2B תיקון Y1: שני פערים בכיוונים הפוכים נחשבים אותו צד'),
    ('livebot.py', "            caps['acct'] = dict(cap_usd=round(C['cap'], 2),", "            caps['acct'] = dict(cap_usd=round(exp_a + C['room'], 2),", 'test_v011_s2b_fix.py', 'S2B תיקון H1: התקרה נגזרת מהחשיפה עצמה (קנייה ישנה מתקזזת ונעלמת)'),
    ('livebot.py', '        if mb is None or self._cap_why() is not None: return None', '        if mb is None: return dict(cap=float(self.equity(self.last_quote or {}) or 0.), room=0., since=0.)', 'test_v011_s2b_fix.py', 'S2B תיקון H2 (M6-4): מרווח מתחת לתקרה הפיזית של 100%'),
    ('risk.py', "capa = b_ + mbu if room > 0 else min(b_, cap * max(r['eq'], 0.) / E)", 'capa = b_ + mbu', 'test_v011_s2b_fix.py', 'S2B תיקון H2: חשבון שעבר את התקרה מקבל תקרה בגודל מה שהוא מחזיק'),
    ('livebot.py', "            out[s] = max(x, h_ if was is None else min(was, h_ + sum(self._rest_btc(r) for r in O if r.get('sleeve') == s)))", '            out[s] = x', 'test_v011_s2b_fix.py', 'S2B תיקון H3: תוכנית שיושבת בתקרה נחשבת הפרה כשהמחיר זז'),
    ('livebot.py', '        H = self._headroom_ctx(keep=True) or {}', '        H = self._headroom_ctx() or {}', 'test_v011_s2b_fix.py', 'S2B תיקון H3: מה שהתוכנית הסבירה לא נשמר (כל מה שמוחזק נחשב מוסבר)'),
    ('livebot.py', '            try: self._headroom_pub()                    # V0.11 stage 2 (S2B, M6)', '            try: pass                    # V0.11 stage 2 (S2B, M6)', 'test_v011_s2b_fix.py', 'S2B תיקון H1: הרישום שהשומר קורא לא נכתב'),
    ('livebot.py', "            man_ = self._held('manual') * mid + ob('manual', 'test', 'drill'); now_", '            man_ = 0.; now_', 'test_v011_s2b_fix.py', 'S2B תיקון H4 (M6-7): החשיפה המוסברת בלי המנה הידנית'),
    ('livebot.py', "            if was is not None and s == 'core': was +=", '            if False: was +=', 'test_v011_s2b_fix.py', 'S2B תיקון H4: מנה ידנית שהליבה לקחה לניהול נחשבת קנייה לא מוסברת'),
    ('livebot.py', "        ob = sum(self._rest_btc(r) * float(r.get('price') or mid) for r in self._open_buys() if mine is None or not mine(r))\n", '        ob = 0.\n', 'test_v011_s2b_fix.py', 'S2B תיקון H5: בדיקה 9 לא סופרת קנייה ממתינה ישנה מהחלטת הסיכון'),
    ('livebot.py', "        return min(C['cap'] - self._books_btc() * mid, C['room'] - C['since'] * mid), ob", "        return C['room'], ob", 'test_v011_s2b_fix.py', 'S2B תיקון H5: בדיקה 9 לא סופרת ביטקוין שנקנה אחרי החלטת הסיכון'),
    ('guardian.py', "        if not cid.startswith('bl') or not is_open(o): continue", "        if not cid.startswith('bl'): continue", 'test_v011_s2b_fix.py', 'S2B תיקון G1: השומר סופר קנייה שבוטלה כחשיפה'),
    ('guardian.py', '    if pub and (pt is None or float(now) - pt > float(stale_s)):', '    if False:', 'test_v011_s2b_fix.py', 'S2B תיקון G1: השומר שופט לפי רישום ישן של המבצע'),
    ('guardian.py', '    if bt is not None and started is not None and bt < float(started): bt = None', '    pass', 'test_v011_s2b_fix.py', 'S2B תיקון G1: חותמת האתחול של התהליך הקודם נחשבת של הנוכחי'),
    ('guardian.py', "set(st.get('orders') or {}) | set(st.get('stale_hold') or {}) | set(st.get('twin_ext') or [])", "set(st.get('orders') or {})", 'test_v011_s2b_fix.py', 'S2B תיקון G4: פקודה שהמבצע כבר סיווג נחשבת לא מוכרת'),
    ('guardian.py', "            try: st = json.load(open(os.path.join(d, 'state.json'), encoding='utf-8')); pub = st.get('headroom_pub') or {}\n            except Exception: continue\n            r = audit_one(", '            r = audit_one(', 'test_v011_s2b_fix.py', 'S2B תיקון G4: הספרים נקראים לפני הבורסה (פקודה שנשלחה בין הקריאות נחשבת לא מוכרת)'),
    ('guardian.py', "bal = api.balances(k['account_id']) or {};", "bal = {'BTC': {'balance': (st.get('core') or {}).get('btc')}};", 'test_v011_s2b_fix.py', 'S2B תיקון G4 (M6-3): השומר קורא את הספרים במקום את הבורסה'),
    ('livebot.py', "        if isinstance(self.st.get('headroom_pub'), dict): self.st['headroom_pub']['booted_t'] = None", '        pass', 'test_v011_s2b_fix.py', 'S2B תיקון G4: תהליך חדש של המבצע מפרסם את חותמת האתחול של הקודם'),
    ('livebot.py', " + sum(float(x_ or 0.) for x_ in (T_.get('sl') or {}).values())", '', 'test_v011_s2b_fix.py', 'S2B תיקון F1: תקרת המחזור לא מסבירה קניית טווח, תנודה ומעבדה'),
    ('livebot.py', "        cap = PL.param('flow.turnover_m', self.cfg) * expl + PL.param('flow.turnover_k_lots', self.cfg) * lot", "        cap = PL.param('flow.turnover_m', self.cfg) * expl", 'test_v011_s2b_fix.py', 'S2B תיקון F1 (M5-6): תקרת המחזור בלי הרצפה של המנות'),
    ('livebot.py', "            x['c'] += PT.counted(dict(qty=r.get('qty'), filled=r.get('filled'), final=r.get('final')), now) ", "            x['c'] += PT.counted(dict(qty=r.get('qty'), filled=r.get('filled'), final=False), now) ", 'test_v011_s2b_fix.py', 'S2B תיקון F1 (M5-7): הצבה מחדש אחרי ביטול נספרת כמחזור חדש'),
    ('livebot.py', "        if ch and order.get('side') == 'buy':\n            st_ = float(PL.param('gate.settle_s', self.cfg))", "        if False:\n            st_ = float(PL.param('gate.settle_s', self.cfg))", 'test_v011_s2b_fix.py', 'S2B תיקון F2: המבצע לא בונה את הקשר השימור (M5 b)'),
    ('livebot.py', "for r in self.st['orders'].values() if isinstance(r, dict) and r.get('chase') == k_]", "for r in self.st['orders'].values() if isinstance(r, dict) and r.get('chase') == k_ and r.get('status') != 'unknown']", 'test_v011_s2b_fix.py', 'S2B תיקון F2 (M5-2): השימור מתעלם מפקודה שהבורסה לא ענתה עליה'),
    ('pretrade.py', "    if ch.get('final') and (ft is None or float(now) - ft >= float(settle_s) - 1e-9): return f", "    if ch.get('final') and (ft is None or float(now) - ft >= float(settle_s) - 1e-9): return max(q, f)", 'test_v011_s2b_fix.py', 'S2B תיקון F2 (M5-4): השימור סופר את כל מה שנשלח, גם מה שבוטל'),
    ('livebot.py', 'slices=self._chase_slices(ch, px_), slack=', 'slack=', 'test_v011_s2b_fix.py', 'S2B תיקון F2: התקרה של פקודות-הבת לא סופרת פרוסות'),
    ('livebot.py', "for r in self.st['orders'].values() if isinstance(r, dict)): A['unexpl'] += 1", "for r in self.st['orders'].values() if isinstance(r, dict)): pass", 'test_v011_s2b_fix.py', 'S2B תיקון F3: שליחה שאף כוונה לא מסבירה לא מגיעה לבלם'),
    ('livebot.py', "        if tr and now - float(tr.get('t') or 0) < 60: out['tripped'] = tr", "        if tr: out['tripped'] = tr", 'test_v011_s2b_fix.py', 'S2B תיקון F3: עצירת בלם נשארת בהקשר של השער לתמיד'),
    ('livebot.py', "                if kind == 'sent': A['exits'] += 1\n                return", "                if kind == 'sent': A['exits'] += 1", 'test_v011_s2b_fix.py', 'S2B תיקון F3 (M5-5): ניסיונות יציאה מזינים את הבלם'),
    ('pretrade.py', "        if why and S['halted'] is None: S['halted'] = [float(t or 0.), c, why]", "        if why and S['halted'] is None: S['halted'] = [float(t or 0.), c, why]\n        elif not why: S['halted'] = None", 'test_v011_s2b_fix.py', 'S2B תיקון F3 (M5-3): הבלם משתחרר לבד'),
    ('livebot.py', "                if len(Oh) > n_h and n5 <= n_h and F.get('kill_told') != int(now // 3600):", '                if False:', 'test_v011_s2b_fix.py', 'S2B תיקון F5: מה ש-M5 (d) היה משנה במתג העצירה לא נרשם'),
    ('livebot.py', "            self._flow_api(e); self._flow_note('cancel', rec, ok=False, answered=rec['cancel_answered'])", "            self._flow_note('cancel', rec, ok=False, answered=rec['cancel_answered'])", 'test_v011_s2b_fix.py', 'S2B תיקון F6 (M5-8): ביטול שנדחה ב-429 לא מסמן מצוקת API, והעצירה נרשמת ככלל כסף'),
    ('livebot.py', "        if getattr(e, 'http', None) == 429 or not e.definite(): self._flow_api_t = self.clock()", '        if not e.definite(): self._flow_api_t = self.clock()', 'test_v011_s2b_fix.py', 'S2B תיקון F6 (M5-8): 429 לא נחשב מצוקה של ה-API'),
    ('refprice.py', '    if hour is not None and c and r is not None and r < hour and not (H and H[-1][0] >= r): H = H + [_hour_row(R)]', '    pass', 'test_v011_s2b_fix.py', 'S2B תיקון C1: בדקה הראשונה של שעה הרצועות מפגרות בשעה'),
    ('pretrade.py', "        if C.get('n_src') == 2: ", '        if False: ', 'test_v011_s2b_fix.py', 'S2B תיקון C2: ייחוס עם מקור חיצוני אחד לא נרשם'),
    ('livebot.py', "q.get('bid'), q.get('ask'), q_t=q.get('t'), bs=bs, bn=bn,", "q.get('bid'), q.get('ask'), q_t=None, bs=bs, bn=bn,", 'test_v011_s2b_fix.py', 'S2B תיקון C2: המבצע לא מעביר לרצועה את גיל המחיר של CEX.IO'),
    ('livebot.py', "                elif r_ and r_.get('na') and R.get('_na_day') != int(now // 86400): ", "                elif r_ and r_.get('na'): ", 'test_v011_s2b_fix.py', 'S2B תיקון N1: ההערה היומית של הזקיף נכתבת אחרי כל נר'),
    ('livebot.py', "            if mv != 'off' and L.get('ref_na') and R.get('_vna_day') != int(now // 86400): ", '            if False: ', 'test_v011_s2b_fix.py', 'S2B תיקון N1: סולם בלי שתי זירות ייחוס עובר בשקט'),
    ('livebot.py', "            if mv != 'off' and L['flags'].get('l2a') and not f0.get('l2a'): self._venue_l2('l2a', VW.HE['l2a'])", '            if False: pass', 'test_v011_s2b_fix.py', 'S2B תיקון N3: L2a של המבצע לא נאמר לבעלים'),
    # V0.11 stage 2, batch S2C (B4): M8 the send path, M9 the envelope, T1 the controllers, T5 the harm monitors
    ('livebot.py', '        L = self._preds(sleeve, side, chase, meta)\n', '        L = []\n', 'test_v011_s2c.py', 'S2C M8-1: שליחה חוזרת מדלגת על הבדיקה מול הבורסה'),
    ('sendpath.py', "    return f'{pre}{int(float(t) * 1000):013d}{digest(iid):04d}{int(epoch) % 100:02d}'", "    return f'{pre}{int(float(t) // 86400 * 86400 * 1000):013d}{digest(iid):04d}{int(epoch) % 100:02d}'", 'test_v011_s2c.py', 'S2C M8-2: במזהה זמן ההחלטה במקום זמן השליחה (עותק אחר ויתומה לא מזוהים)'),
    ('livebot.py', '            _put_back(rec, r0); _put_back(self.st, dict(s0,', '            _put_back(dict(rec), r0); _put_back({}, dict(s0,', 'test_v011_s2c.py', 'S2C M8-3: אירוע מאוחר מוחל אחרי אירוע קודם שנכשל'),
    ('sendpath.py', "    if not answered: return 'unknown'\n", "    if not answered: return 'absent' if float(now) - float(t_last) > 600 else 'unknown'\n", 'test_v011_s2c.py', 'S2C M8-4: פקודה לא ידועה נסגרת לפי זמן, בלי תשובה של הבורסה'),
    ('livebot.py', '            return SP.key(sleeve, dec, leg)\n', '            return SP.key(sleeve, random.random(), leg)\n', 'test_v011_s2c.py', 'S2C M8-5: מזהה הכוונה מוגרל ולא נגזר (הפעלה מחדש לא מוצאת אותו)'),
    ('livebot.py', "        if L and side != 'buy': return self._resend_exit(L, sleeve, qty, ref, chase, meta, lim, tif)\n", '', 'test_v011_s2c.py', 'S2C M8-6: יציאה ממתינה לפקודה אבודה כמו קנייה'),
    ('livebot.py', "        return max(float(x.get('total') or 0.) - float(x.get('hold') or 0.) - mu_, 0.)\n", "        return max(float(x.get('total') or 0.) - float(x.get('hold') or 0.), 0.)\n", 'test_v011_s2c.py', 'S2C M8-7: המכירה החוזרת לפי כל הביטקוין הפנוי בבורסה (גם המנה הידנית)'),
    ('livebot.py', "        used = next((r for r in pend if r.get('forced') and same(r)), None)\n", '        used = None\n', 'test_v011_s2c.py', 'S2C M8: מכירה חוזרת שנייה ושלישית כשהקודמות עוד לא ידועות'),
    ('livebot.py', '            if g_ is None and not self._exit_lost_due(rec): continue        #', '            if g_ is None: continue        #', 'test_v011_s2c.py', 'S2C M8: יציאה ממתינה ל-30 בדיקות כושלות'),
    ('sendpath.py', '    return max(ev - sum(O), 0.)\n', '    return ev\n', 'test_v011_s2c.py', 'S2C M8: יציאה מוחזקת בגלל מכירה אבודה של מסלול אחר'),
    ('livebot.py', "            for r in L: r['released'] = round(now, 1)\n            return None\n        he_ =", '            return None\n        he_ =', 'test_v011_s2c.py', 'S2C M8: פקודה שאושר שאינה נבדקת שוב לפני כל קנייה'),
    ('livebot.py', "        if ans_ and self._absent_note(rec): return 'absent'\n        return SP.verdict(", "        if rec.get('absent') or (ans_ and self._absent_note(rec)): return 'absent'\n        return SP.verdict(", 'test_v011_s2c.py', 'S2C M8: בסוף ההמתנה נסמכים על בדיקה ישנה'),
    ('livebot.py', "        if rec.get('final_t') is None or rec.get('settled') or not self.safe('late_fill_book', True): return False\n", '        return False\n', 'test_v011_s2c.py', 'S2C M8: מילוי שהופיע אחרי הביטול לא נקרא (E18)'),
    ('livebot.py', '            if was_ and lf_: self._late_home(rec, delta, px, h0_, l0_)', '            if False: self._late_home(rec, delta, px, h0_, l0_)', 'test_v011_s2c.py', 'S2C M8: מילוי מאוחר נשאר במסלול שכבר סיים'),
    ('livebot.py', "        cx_ = (self._cycle() or f't{int(self.clock() // 300)}') if self.safe('net_hold_cycle', True) else cy_\n", '        cx_ = cy_\n', 'test_v011_s2c.py', 'S2C: מכירה של הליבה מוחזקת לתמיד מול קנייה הפוכה (net_orders)'),
    ('livebot.py', "        if not self.safe('event_order', True): return self._journal0(**r)\n", '        return self._journal0(**r)\n', 'test_v011_s2c.py', 'S2C M8: journal.csv נעול מכפיל פקודות'),
    ('livebot.py', "        if self._en('order_fsm') != 'off': self._fsm_note(rec, o)\n", '', 'test_v011_s2c.py', 'S2C M8-5: מעבר מצב אסור של פקודה לא נרשם'),
    ('pretrade.py', "        elif I_.get('live'): deny('dup_intent', 'G_DUP_INTENT',", "        elif False: deny('dup_intent', 'G_DUP_INTENT',", 'test_v011_s2c.py', 'S2C M8: בדיקה 10 לא רואה ניסיון חי של אותה כוונה'),
    ('livebot.py', "            if ((not r.get('final') and r.get('status') in ('sent', 'unknown')) or r.get('lost') or r.get('status') == 'lost') and now - float(r.get('placed') or now) > mx: U.setdefault(r['sleeve'], []).append(c)", '            pass', 'test_v011_s2c.py', 'S2C M8-5: קנייה לא ידועה לאורך זמן לא נרשמת'),
    ('envelope.py', "        r = str(p['route']); x = _num(p.get('target')); why = _valid(r, approvals, now)\n", "        r = str(p['route']); x = _num(p.get('target')); why = None if r == 'ai_authority' else _valid(r, approvals, now)\n", 'test_v011_s2c.py', 'S2C M9-1: בדיקת האישור מדולגת למסלול של הסמכות'),
    ('envelope.py', '            y = min(max(x, v7 - dl), v7 + dl)\n', '            y = min(max(x, -dl), dl)\n', 'test_v011_s2c.py', 'S2C M9-2: הסטייה נמדדת מאפס ולא מ-V7ns'),
    ('envelope.py', "        if why is None and (p.get('ok') is False or", "        if False and (p.get('ok') is False or", 'test_v011_s2c.py', 'S2C M9-3: קלט ישן של ההצעה לא נבדק'),
    ('envelope.py', '        T = F; g0, gt = ', '        T = v7; g0, gt = ', 'test_v011_s2c.py', 'S2C M9-4: הנפילה חזרה מתעלמת מאילוץ של הורדה בלבד'),
    ('engine.py', '    env_=env_plan(LVB,twin,None if hold_err_ else tg_,dday,', '    env_=env_plan(LVB,twin,None if hold_err_ else tg_raw_,dday,', 'test_v011_s2c.py', 'S2C M9-5: היעד של V7ns נלקח לפני ההחזקה של נתוני on-chain'),
    ('envelope.py', '            gap = min(max(g0 - lot * (1 + math.floor((now - gt) / DAY + 1e-9)), 0.), F) if lot is not None else min(g0, F)\n', '            gap = 0.\n', 'test_v011_s2c.py', 'S2C M9-6: מסלול מתחת ל-V7ns שהאישור שלו פג קופץ ליעד בבת אחת'),
    ('engine.py', "on_now_=mode_=='on' or dem_", 'on_now_=True', 'test_v011_s2c.py', 'S2C M9: המעטפת בצל משנה את יעד הליבה'),
    ('engine.py', '        cx_=dict(now=now_,lot=lot_,constraints={},hard_max=1.,', "        cx_=dict(now=now_,lot=lot_,constraints=dict(cons=(tg_ or 0.)*float((twin or {}).get('cons_scale') or 1.)),hard_max=1.,", 'test_v011_s2c.py', 'S2C M9: המעטפת מכפילה פעם שנייה את ההקטנה השמרנית של V8'),
    ('envelope.py', "r.get('kind') != 'route_approve' or r.get('by') != 'user': continue", "r.get('kind') != 'route_approve': continue", 'test_v011_s2c.py', 'S2C M9: אישור שהסמכות כתבה לעצמה מתקבל'),
    ('engine.py', "and E_.get('key') not in (None,key_) and on_now_: n_+=1", 'and False: n_+=1', 'test_v011_s2c.py', 'S2C M9: אישור שפג באמצע היום מגיע לליבה רק למחרת'),
    ('pretrade.py', "            if not r_.get('ok'): deny('envelope', 'G_NO_APPROVAL',", "            if False: deny('envelope', 'G_NO_APPROVAL',", 'test_v011_s2c.py', 'S2C M9: שרוול בלי אישור עובר את בדיקה 15'),
    ('pretrade.py', "        if not isinstance(V_, dict): deny('envelope', 'G_ENVELOPE', 'התוכנית בלי החלטה של המעטפת', 'envelope')", '        if not isinstance(V_, dict): pass', 'test_v011_s2c.py', 'S2C M9: תוכנית בלי מעטפת עוברת בשקט'),
    ('engine.py', "    if not gov_delay_on(): out_=route_approval(r_,n_,'page'); override_note(n_,'route_approve',dict(route=r_),out_); return route_done(r_,out_)\n    return route_ask(", "    out_=route_approval(r_,n_,'page'); return out_\n    return route_ask(", 'test_v011_s2c.py', 'S2C M9: אישור חדש של מסלול בלי 24 השעות'),
    ('livebot.py', "            except Exception as e_: self.log('live harvest', traceback.format_exc()[-600:]); ran_.discard('harvest'); self._ctl_exc('harvest', e_)", "            except ZeroDivisionError as e_: self.log('live harvest', traceback.format_exc()[-600:]); ran_.discard('harvest'); self._ctl_exc('harvest', e_)", 'test_v011_s2c.py', 'S2C T1-1: תקלה בקציר מפילה את כל הצעד'),
    ('tradestate.py', "    if c.get('state') != 'REDUCING' or c.get('spent') or c.get('stopped'): return False\n", "    if c.get('state') == 'ACTIVE': return False\n", 'test_v011_s2c.py', 'S2C T1-2: עצירה של תקציב ההפסד לא נשמרת'),
    ('livebot.py', "        self.st['core']['pending'] = True; C = self._ctl(); tr = dict(", "        self._new_chase('core', 'sell', btc, urgent=True); C = self._ctl(); tr = dict(", 'test_v011_s2c.py', 'S2C T1-3: עצירת מסלול מוכרת בשוק'),
    ('livebot.py', "            on_ = m_ == 'on' or own_\n", '            on_ = True\n', 'test_v011_s2c.py', 'S2C T1: הבקר בצל חוסם קנייה'),
    ('tradestate.py', "    if core or c.get('state') != 'ACTIVE' or len(c['exc']) < int(n): return False\n", "    if c.get('state') != 'ACTIVE' or len(c['exc']) < int(n): return False\n", 'test_v011_s2c.py', 'S2C T1: תקלות של הליבה עוצרות אותה'),
    ('livebot.py', "        if op or any(not r.get('final') for r in own.values()):\n", '        if False:\n', 'test_v011_s2c.py', 'S2C T1: ההעברה לליבה לפני שהבורסה אישרה שאין פקודה פתוחה'),
    ('monitors.py', "        s['alarm'] = dict(day=day, n=s['n'], e=round(math.exp(min(self.logm, 50.)), 2), mean=s['S'] / s['n']); return True", '        s.update(n=0, S=0., V=0.); return True', 'test_v011_s2c.py', 'S2C T5-1: האזעקה מתאפסת לבד בלי הצעה להוריד'),
    ('livebot.py', "self._harm_day(s, -float((C.get('d') or {}).get(s) or 0.) / eq, day)", "self._harm_day(s, float((C.get('d') or {}).get(s) or 0.) / eq, day)", 'test_v011_s2c.py', 'S2C T5: שומר הנזק מודד רווח במקום נזק'),
    ('monitors.py', "    return .5 * math.log(c / (n + c)) - n / 2. * math.log(x) if x > 0 else float('inf')", "    return - n / 2. * math.log(x) if x > 0 else float('inf')", 'test_v011_s2c.py', 'S2C T5: ה-e-process בלי קנס התערובת (אזעקות שווא)'),
    ('livebot.py', "        H.setdefault('cards', {})[stream] = dict(id=", "        H.setdefault('demoted', {})[route] = dict(t=0); H.setdefault('cards', {})[stream] = dict(id=", 'test_v011_s2c.py', 'S2C T5: הורדה אוטומטית בלי תשובה של הבעלים (O24)'),
    ('livebot.py', "        L = L[i[-1] + 1:] if i else [x for x in L if float(x.get('t') or 0.) > float(C.get('op_t') or 0.)]", '        L = []', 'test_v011_s2c.py', 'S2C T1: עצירה שלך הולכת לאיבוד כשהספרים נטענים מעותק ישן'),
    ('livebot.py', "        L = L[i[-1] + 1:] if i else [x for x in L if float(x.get('t') or 0.) > float(C.get('op_t') or 0.)]", '        L = L', 'test_v011_s2c.py', 'S2C T1: כל הפעלה מחדש עוצרת שוב מסלול שכבר נעצר'),
    ('livebot.py', "        L = L[i[-1] + 1:] if i else [x for x in L if float(x.get('t') or 0.) > float(C.get('op_t') or 0.)]", '        L = L[i[-1] + 1:] if i else L', 'test_v011_s2c.py', 'S2C T1: הפעלה ישנה ביומן מפעילה מסלול שעצרת אחריה (ספרים מתיקייה אחרת)'),
    ('engine.py', "    return b_.restart_sleeve(str(a_.get('sleeve') or ''),via='governance')", "    return b_.restart_sleeve(str(a_.get('sleeve') or ''),confirm=CNSN.CLICK)", 'test_v011_s2c.py', 'S2C T1: מסלול שנעצר לא חוזר לעולם (האישור נדחה אחרי 24 שעות)'),
    ('engine.py', "        last_word(n_,'האישור בוטל',route=r_); out_=route_approval(", '        out_=route_approval(', 'test_v011_s2c_fix2.py', 'S2C M9: אישור שממתין 24 שעות נכנס לתוקף גם אחרי שביטלת אותו'),
    ('engine.py', "last_word(n_,'המסלול נעצר',sleeve=s_); r_=dict(b_.stop_sleeve(s_),", 'r_=dict(b_.stop_sleeve(s_),', 'test_v011_s2c.py', 'S2C T1: בקשת הפעלה ישנה מפעילה מסלול שעצרת אחריה'),
    ('engine.py', '        raises_end(why)          # V0.11 stage 2 (S2C)', '        pass          # V0.11 stage 2 (S2C)', 'test_v011_s2c.py', 'S2C: עצירה כללית משאירה בקשות ממתינות של מסלולים'),
    ('livebot.py', '            try: self._stop_cancel(s, why=why); done = self._stop_finish(s)\n            except Exception as e_: self.log(', '            try: self._stop_cancel(s, why=why); done = self._stop_finish(s)\n            except ZeroDivisionError as e_: self.log(', 'test_v011_s2c.py', 'S2C T1: עצירה בזמן שהבורסה לא עונה נכשלת ולא נשמרת'),
    ('livebot.py', "            if accept and c.get('act', '') is None: return dict(ok=False,", '            if False: return dict(ok=False,', 'test_v011_s2c.py', 'S2C T5: אישור הורדה של הגדרה שלך "מצליח" ולא עושה כלום'),
    ('livebot.py', "                    if c.get('route') == 'experiment': self.stop_experiment('הורד לפי הצעת שומר הנזק, באישור שלך')\n", '', 'test_v011_s2c.py', 'S2C T5: הורדה של ניסוי לא מסיימת אותו'),
    ('livebot.py', "        elif self._en('envelope') != 'off' and c.get('env_t') is None and isinstance((self.plan or {}).get('envelope'), dict): c['env_t'] =", "        elif False: c['env_t'] =", 'test_v011_s2c.py', 'S2C M9: החלטה מלפני המעטפת נדחית עד למחרת'),
    ('engine.py', "                 step_ok=(A_.get('envelope_step') or {}).get('state')=='ok')", '                 step_ok=False)', 'test_v011_s2c.py', 'S2C M9: האישור לעלות ליעד בבת אחת לא עושה כלום'),
    ('promote.py', "harvest=sum(num(x.get('q')) for x in h.get('lots') or [] if isinstance(x, dict))", "harvest=num(sec('core').get('btc'))", 'test_v011_s2c.py', 'S2C T1: הכסף של המסלול במלאי הוא של הליבה'),
    ('pretrade.py', "deny('dup_intent', 'G_DUP_INTENT', 'אין מזהה כוונה לפקודה', 'intent_ids')", "deny('safety', 'G_DUP_INTENT', 'אין מזהה כוונה לפקודה')", 'test_v011_s2c.py', 'S2C M8: בדיקה 10 בצל מחזיקה קנייה דרך המתג של בדיקה אחרת'),
    ('livebot.py', " or (key is not None and r.get('exit_of') == key))\n", ')\n', 'test_v011_s2c.py', 'S2C M8: מרדף חדש באותה החלטה שולח עוד מכירה חוזרת כשהקודמות עוד לא ידועות'),
    ('livebot.py', "'sell') if sleeve == 'lab' else self._intent_key(", "'sell') if sleeve == '' else self._intent_key(", 'test_v011_s2c.py', 'S2C M8: מרדף מכירה חדש של המעבדה באותו יום שולח עוד מכירה חוזרת'),
    ('livebot.py', '        return (self._resend_buy(L, sleeve, qty, ref) if L else None) or self._after_end(sleeve, side, qty, ref, meta, lim, tif)\n', "        return (self._resend_buy(L, sleeve, qty, ref) if L else None) or (self._after_end(sleeve, side, qty, ref, meta, lim, tif) if side == 'buy' else None)\n", 'test_v011_s2c.py', 'S2C M8: מכירה אחרי מכירה שבוטלה נמכרת שוב, מהמנה הידנית'),
    ('livebot.py', '        return (self._resend_buy(L, sleeve, qty, ref) if L else None) or self._after_end(sleeve, side, qty, ref, meta, lim, tif)\n', "        return (self._resend_buy(L, sleeve, qty, ref) if L else None) or (self._after_end(sleeve, side, qty, ref, meta, lim, tif) if side == 'sell' else None)\n", 'test_v011_s2c.py', 'S2C M8: קנייה אחרי קנייה שבוטלה חוזרת על מה שכבר נקנה'),
    ('livebot.py', '        if self.last_bal is None or self._need_bal or float(self._bal_t or 0.) < ft_:\n', '        if self.last_bal is None:\n', 'test_v011_s2c.py', 'S2C M8: הגודל אחרי ביטול נקבע לפי יתרה ישנה'),
    ('livebot.py', "            sn_ = self.__dict__.get('_sold_n') or (None, ()); q = min(q, self._bot_free(self.last_bal, ok, sure=now - ft_ > (30 if abs(g_ - mine) <= tol else 5) * nx) - sum(rest_(r) for c_ in (sn_[1] if sn_[0] == self._bal_n else ()) for r in [self.st['orders'].get(c_) or {}] if not r.get('final')))\n", '            pass\n', 'test_v011_s2c.py', 'S2C M8: אחרי ביטול, מכירה שלא ידוע של מי המילוי יוצאת מהמנה הידנית'),
    ('livebot.py', 'for c_ in (sn_[1] if sn_[0] == self._bal_n else ())', 'for c_ in ()', 'test_v011_s2c.py', 'S2C M8: מכירה שיצאה אחרי קריאת היתרה לא נספרת בה'),
    ('livebot.py', "if id(r) not in skip and r.get('side') == side and not r.get('absent') and not r.get('released')\n", "if id(r) not in skip and r.get('side') == side\n", 'test_v011_s2c.py', 'S2C M8: פקודה שאושר שלא הגיעה מסתירה מילוי מאוחר'),
    ('livebot.py', " or (self.clock() - float(rec['final_t']) > 86400 and int(rec.get('settle_n') or 0) >= SETTLE_GIVE_UP)\n", ' or g_ is not None\n', 'test_v011_s2c.py', 'S2C M8: קריאה שלא נענתה 30 פעם נחשבת לקריאה (E18)'),
    ('livebot.py', " or float(self.clock()) - float(rec.get('settle_t') or 0.) < SP.settle_wait(k_): return False\n", ': return False\n', 'test_v011_s2c.py', 'S2C M8: פקודה שלא נענית נשאלת בכל צעד, בלי גבול'),
    ('livebot.py', "        ev, dbt = (0., False) if side == 'sell' and now - ft_ > 5 * nx else self._late_part(", '        ev, dbt = self._late_part(', 'test_v011_s2c.py', 'S2C M8: יציאה מוחזקת בלי סוף כשהפקודה הקודמת לא נקראת'),
    ('livebot.py', "rec.get('status') in ('sent', 'unknown') else rec.get('miss_t')\n", "rec.get('status') in ('sent', 'unknown') else None\n", 'test_v011_s2c.py', 'S2C M8: יציאה שנראתה פתוחה ונעלמה ממתינה 15 דקות'),
    ('livebot.py', '                    if now - ft_ >= st_ or self._books_btc() - mine <= tol: return None ', '                    if True: return None ', 'test_v011_s2c.py', 'S2C M8: בלי תשובת יתרה המכירה לא ממתינה, ונמכר ביטקוין שאינו שלה'),
    ('livebot.py', '                    if now - ft_ >= st_ or self._books_btc() - mine <= tol: return None ', '                    if self._books_btc() - mine <= tol: return None ', 'test_v011_s2c.py', 'S2C M8: בלי תשובת יתרה המכירה מוחזקת בלי סוף'),
    ('livebot.py', '                    if now - ft_ >= st_ or self._books_btc() - mine <= tol: return None ', '                    if now - ft_ >= st_: return None ', 'test_v011_s2c.py', 'S2C M8: בלי תשובת יתרה גם מכירה של כל מה שיש ממתינה'),
    ('livebot.py', "                return self._buy_wait(sleeve, qty, ref, c, 'ended', ", "                return None and self._buy_wait(sleeve, qty, ref, c, 'ended', ", 'test_v011_s2c.py', 'S2C M8: קנייה אחרי ביטול יוצאת בלי תשובת יתרה'),
    ('livebot.py', "                if lot is None and float(self.st['core'].get('btc') or 0.) < q - 1e-12: lot = min(L.lots, key=lambda l: abs(float(l['q']) - q), default=None)\n", '', 'test_v011_s2c.py', 'S2C M8: מילוי מאוחר של מנה שנגמרה לא נרשם, והספרים מחזיקים מנה שנמכרה'),
    ('livebot.py', "if not same(g, S['ok']) and S['s'] >= 120 and not dbt: S['ok'] = g", "if not same(g, S['ok']) and not dbt: S['ok'] = g", 'test_v011_s2c.py', 'S2C M8: הפרש ביתרה נכנס לייחוס מיד, לפני שעמד שתי דקות'),
    ('livebot.py', "if not same(g, S['ok']) and S['s'] >= 120 and not dbt: S['ok'] = g", "if not same(g, S['ok']) and S['s'] >= 120: S['ok'] = g", 'test_v011_s2c.py', 'S2C M8: מילוי נסתר של פקודה אבודה נכנס לייחוס ונעלם מהראיה'),
    ('livebot.py', "if not same(g, S['ok']) and S['s'] >= 120 and not dbt: S['ok'] = g", "if False: S['ok'] = g", 'test_v011_s2c.py', 'S2C M8: משיכה ישנה מחזיקה כל יציאה (הייחוס לא מתעדכן)'),
    ('livebot.py', 'M = ([] if sure else L) + N', 'M = [] if sure else L', 'test_v011_s2c.py', 'S2C M8: ליד מכירה אבודה ישנה, המילוי של המכירה שהסתיימה עכשיו לא נראה'),
    ('livebot.py', "                    done_ = (o_ is not None and o_.get('status') in ('filled', 'cancelled', 'expired', 'rejected') and float(o_.get('filled') or 0.) >= float(rec.get('filled') or 0.) - 1e-12) or", '                    done_ = o_ is not None or', 'test_v011_s2c.py', 'S2C M8: תשובה ישנה (פתוחה, בלי מילוי) נחשבת לקריאה השנייה'),
    ('livebot.py', '        if not wait: return sure, False\n', '        if True: return sure, False\n', 'test_v011_s2c.py', 'S2C M8: כשלא ידוע של מי המילוי, שני המסלולים שולחים שוב'),
    ('livebot.py', "        opp = sum(self._may_have(o_, ", "        opp = 0. * sum(self._may_have(o_, ", 'test_v011_s2c.py', 'S2C M8: מילוי נסתר בכיוון ההפוך מסתיר את המילוי'),
    ('livebot.py', '        gone_ = [-held] if held < -tol else []; oth', '        gone_ = []; oth', 'test_v011_s2c.py', 'S2C M8: מכירה פתוחה שכבר בוצעה מסתירה מילוי של קנייה'),
    ('livebot.py', '        if dbt and tif != \'IOC\': return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({c})', '        if False: return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({c})', 'test_v011_s2c.py', 'S2C M8: יציאה בספק יוצאת בחלקים ושאר הכמות ממתין רבע שעה'),
    ('livebot.py', '        if dbt and tif != \'IOC\': return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({c})', '        if dbt: return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({c})', 'test_v011_s2c.py', 'S2C M8: יציאה לשוק בספק לא שולחת גם את החלק הוודאי'),
    ('livebot.py', "        if dbt and side == 'buy': return self._buy_wait(", '        if False: return self._buy_wait(', 'test_v011_s2c.py', 'S2C M8: קנייה בספק לא ממתינה לקריאה'),
    ('livebot.py', "self._late_part(side, g_, held, mine, E, ids, tol, side == 'buy' or now - ft_ < nx)", 'self._late_part(side, g_, held, mine, E, ids, tol, True)', 'test_v011_s2c.py', 'S2C M8: יציאה בספק מוחזקת יותר מ-n_unknown_exit_s'),
    ('livebot.py', '            if dbt and tif != \'IOC\': return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({N[-1][\'cid\']})', '            if False: return self._exit_wait(sleeve, qty, ref, f"המכירה הקודמת ({N[-1][\'cid\']})', 'test_v011_s2c.py', 'S2C M8: יציאה חוזרת בספק לא ממתינה לקריאה'),
    ('livebot.py', "            blind += sum(rest_(r) for r in N if now - float(r['final_t']) < float(__import__('policy').param('gate.settle_s', self.cfg)))\n", '', 'test_v011_s2c.py', 'S2C M8: בלי יתרה, המילוי של המכירה שהסתיימה עכשיו לא נספר ונמכר ביטקוין של הבעלים'),
    ('livebot.py', '        return not self._old_fill_set(rec, delta, ex - books, tol)\n', '        return True\n', 'test_v011_s2c.py', 'S2C M8: קנייה ומכירה שבוצעו כשהמחשב כבוי לא נרשמות ונשלחות שוב'),
    ('livebot.py', ' and SP.unsettled(r, self.clock(), 0.) is None): continue', '): continue', 'test_v011_s2c.py', 'S2C M8: פקודה שהסתיימה לפני הנפילה ולא נקראה שוב לא נספרת בין המילויים הישנים'),
    ('livebot.py', 'set_ and (age_ > 0 or self._need_bal)', 'set_ and age_ > 0', 'test_v011_s2c.py', 'S2C M8: מילוי ישן נבדק מול יתרה שקדמה למילוי האחרון שנרשם'),
    ('livebot.py', 'set_ and (age_ > 0 or self._need_bal)', 'set_ and self._need_bal', 'test_v011_s2c.py', 'S2C M8: מילוי של עכשיו בפקודה ישנה נבדק מול יתרה משניות לפניו, לא נרשם ונמכר שוב'),
    ('livebot.py', "                if set_ and self.__dict__.get('_tx') is not None: raise      # no answer: the event waits for the next step (event_order)\n", '', 'test_v011_s2c.py', 'S2C M8: בלי תשובת יתרה מילוי ישן נבדק מול הקריאה הקודמת'),
    ('livebot.py', "need = gap + float(((self.st.get('gap0') or {}).get('ok') or [0.])[0]) - (", 'need = gap - (', 'test_v011_s2c.py', 'S2C M8: ביטקוין שמחוץ לספרים מבטל את הבדיקה המשותפת של מילויים ישנים'),
    ('livebot.py', "        if self.safe('late_fill_book', True) and __import__('sendpath').unsettled(r, self.clock(), 0.) is not None: return True\n", '', 'test_v011_s2c.py', 'S2C M8: פקודה מלפני יותר משלושה ימים שבוטלה עכשיו יוצאת מהספרים לפני הקריאה השנייה, והמילוי שלה נמכר שוב'),
    ('livebot.py', 'most = max(min(ev + opp, mine), 0.)\n', 'most = max(min(ev + opp, mine), 0.) if opp > 0 or not any(abs(y_ - ev) <= tol for y_ in oth) else 0.\n', 'test_v011_s2c.py', 'S2C M8: התאמה מדויקת לפקודה הקודמת של מסלול אחר משחררת יציאה שכבר בוצעה בחלקה'),
    ('livebot.py', 'ok=[min(g[0], 0.), 0.] if dbt else g,', 'ok=g,', 'test_v011_s2c.py', 'S2C M8: קובץ מצב מגרסה קודמת: המילוי של מכירה אבודה נכנס לייחוס הראשון ונמכר שוב'),
    ('livebot.py', "if side == 'sell' and g_ <= tol and self._in_told(-g_, tol): return None", "if side == 'sell' and g_ <= tol: return None", 'test_v011_s2c.py', 'S2C M8: קנייה שבוצעה באותן שניות מסתירה מילוי של מכירה שהסתיימה, והיא נמכרת שוב'),
    ('livebot.py', '        if g_ <= tol and not dbt: return None\n', '        if g_ <= tol: return None\n', 'test_v011_s2c.py', 'S2C M8: מכירה לשוק בספק יוצאת במלואה כשלא חסר ביטקוין'),
    ('livebot.py', '(ev > 0 or not self._in_told(-gone, tol)) and any(', 'ev > 0 and any(', 'test_v011_s2c.py', 'S2C M8: ביציאה חוזרת, קנייה של אותן שניות מסתירה את המילוי'),
    ('livebot.py', "self._just_ended('', o_, None)[0], open_=side == 'sell')", "self._just_ended('', o_, None)[0])", 'test_v011_s2c.py', 'S2C M8: קנייה נחה שבוצעה ועדיין מוצגת כפתוחה לא נספרת בספק'),
    ('livebot.py', "Y = self._may_have('buy', self._just_ended('', 'buy', None)[0], open_=True)[:10]", "Y = self._may_have('buy', self._just_ended('', 'buy', None)[0])[:10]", 'test_v011_s2c.py', 'S2C M8: קנייה נחה שבוצעה ועדיין מוצגת כפתוחה מסתירה מילוי של מכירה'),
    ('livebot.py', '        return not Y or any(abs(sum(y for i, y in enumerate(Y) if m >> i & 1) - x) <= tol for m in range(1 << len(Y)))\n', '        return not Y\n', 'test_v011_s2c.py', 'S2C M8: כל קנייה שהסתיימה מעכבת כל יציאה, גם כשהיתרה מסבירה הכול'),
    # V0.11 stage 2, batch S2C, fix round: the 15 issues of the verifier
    ('livebot.py', "        mu_ = max(float((self.st.get('manual') or {}).get('lot') or 0.) - max(miss, 0.) - ext_, 0.) + max(-miss, 0.)", "        mu_ = max(float((self.st.get('manual') or {}).get('lot') or 0.) - ext_, 0.) + max(-miss, 0.)", 'test_v011_s2c_fix.py', 'S2C תיקון 1: ביטקוין ידני שהבעלים משך עדיין מוגן, והיציאה מוחזקת בלי סוף'),
    ('livebot.py', "        mu_ = max(float((self.st.get('manual') or {}).get('lot') or 0.) - max(miss, 0.) - ext_, 0.) + max(-miss, 0.)", '        mu_ = max(-miss, 0.)', 'test_v011_s2c.py', 'S2C תיקון 1: המנה הידנית שעדיין בחשבון נמכרת עם היציאה'),
    ('livebot.py', '        miss = self._bal_split(b)[0] if sure else float(ok[0])', '        miss = float(ok[0])', 'test_v011_s2c_fix.py', 'S2C תיקון 1: אחרי עשר דקות של תשובות שאין מכירה קודמת, משיכה טרייה עדיין מחזיקה את היציאה'),
    ('livebot.py', "        return h[2] if h[:2] == (i, sleeve) and self.safe('chance_kept', True) else None\n", '        return None\n', 'test_v011_s2c_fix.py', 'S2C תיקון 2: קנייה שרק המתינה נחשבת לניצול ההזדמנות'),
    ('livebot.py', "                elif rec is None and self._waits('bid'): b['last_window'] = lw0_;", "                elif rec is None and self._waits('bid'):", 'test_v011_s2c_fix.py', 'S2C תיקון 2: חלון קניית הטווח מסומן כמנוצל בלי שיצאה פקודה'),
    ('livebot.py', "                if nr: rec['replaced'] = True; b['cid'] = nr['cid']", "                rec['replaced'] = True\n                if nr: b['cid'] = nr['cid']", 'test_v011_s2c_fix.py', 'S2C תיקון 2: ההחלפה היחידה של קניית הטווח נספרת בלי שיצאה פקודה'),
    ('livebot.py', "                if rec is None and self._waits('swing'): s['last_at'] = l0_;", "                if rec is None and self._waits('swing'):", 'test_v011_s2c_fix.py', 'S2C תיקון 2: האות של התנודה הקצרה מסומן כמנוצל בלי שיצאה פקודה'),
    ('livebot.py', "and self.blocked(entry=True, sleeve='swing') and self._entry_code('swing') in SHORT_HOLDS:", 'and False:', 'test_v011_s2c_fix.py', 'S2C תיקון 2: השהיה של דקות מבטלת אות של התנודה הקצרה'),
    ('livebot.py', "now - (_ts(w0_.get('k')) or now) > 3 * 3600): s['last_at']", "now - (_ts(w0_.get('k')) or now) > 30 * 3600): s['last_at']", 'test_v011_s2c_fix.py', 'S2C תיקון 2: כניסה של התנודה הקצרה נשלחת אחרי שגיל האות עבר'),
    ('livebot.py', "            if r_ is None and self._waits('liq'): lp['n'] = n_; return", "            if False: lp['n'] = n_; return", 'test_v011_s2c_fix.py', 'S2C תיקון 2: ניסיון של מכירת החירום נספר בלי שיצאה פקודה'),
    ('livebot.py', "                return self._passing(sleeve, 'points')\n", '                return None\n', 'test_v011_s2c_fix.py', 'S2C תיקון 2: פקודה שלא יצאה בגלל תקציב הנקודות נחשבת לדחייה סופית'),
    ('livebot.py', "            return self._passing(sleeve, 'pause') if 'daycap' not in ps_ else None", "            return self._passing(sleeve, 'pause')", 'test_v011_s2c_fix.py', 'S2C תיקון 2: דחייה סופית (תקרת היום) נחשבת להמתנה ונשאלת בכל צעד'),
    ('livebot.py', "            if b.get('wait'): self._wait_missed(b, 'bid') if", "            if b.get('wait'): None if", 'test_v011_s2c_fix.py', 'S2C תיקון 2: החלפה של קניית טווח שזמנה עבר בהמתנה לא נרשמת'),
    ('livebot.py', '        if self._update(rec, o) is not False: return True\n        for k, (had, v) in old.items():', '        self._update(rec, o); return True\n        for k, (had, v) in old.items():', 'test_v011_s2c_fix.py', 'S2C תיקון 3: פקודה שהרישום שלה נכשל יורדת מהמעקב, והמילוי שלה לא מגיע לספרים'),
    ('livebot.py', '_put_back(self.st, dict(s0, **{k: self.st[k] for k in TX_SKIP if k in self.st})); self._need_bal = nb_; self._jr_cred = jr_', '_put_back(self.st, dict(s0, **{k: self.st[k] for k in TX_SKIP if k in self.st})); self._need_bal = nb_', 'test_v011_s2c_fix.py', 'S2C תיקון 3: אירוע שהרישום שלו נכשל נרשם ביומן פעם נוספת או חסר בו'),
    ('engine.py', "    act_=not ok_ and (mode_=='on' or 'experiment' in (cx_.get('harmed') or ()))", '    act_=False', 'test_v011_s2c_fix.py', 'S2C תיקון 4: ניסוי שהמעטפת סירבה לו ממשיך להזיז את הליבה'),
    ('engine.py', "    act_=not ok_ and (mode_=='on' or 'experiment' in (cx_.get('harmed') or ()))", '    act_=not ok_', 'test_v011_s2c_fix.py', 'S2C תיקון 4: המעטפת בצל משנה את היעד של הניסוי'),
    ('envelope.py', "    if why is None and a.get('idea') is not None and str(a['idea']) != str(p.get('idea')): why = 'no_approval'", "    if False: why = 'no_approval'", 'test_v011_s2c_fix.py', 'S2C תיקון 4: אישור של ניסוי אחד מכסה ניסוי אחר'),
    ('envelope.py', "    if why is None and bud is not None and (use is None or x * use > bud + .01): why = 'budget'", "    if False: why = 'budget'", 'test_v011_s2c_fix.py', 'S2C תיקון 4: ניסוי חורג מהתקציב שאושר לו'),
    ('envelope.py', "or (bud is not None and cap is not None and lost is not None and lost > bud * cap / 100. + 1e-9)): why = 'loss_budget'", "): why = 'loss_budget'", 'test_v011_s2c_fix.py', 'S2C תיקון 4: ניסוי שתקרת ההפסד שלו נגמרה ממשיך'),
    ('envelope.py', "now - float(p['as_of']) > float(p['max_age_s'])): why = 'stale'\n    if why is None and c.get('manifest_ok') is False: why = 'manifest'\n    if why is None and r in (c.get('harmed') or ()): why = 'harm'\n    bud =", "False): why = 'stale'\n    if why is None and c.get('manifest_ok') is False: why = 'manifest'\n    if why is None and r in (c.get('harmed') or ()): why = 'harm'\n    bud =", 'test_v011_s2c_fix.py', 'S2C תיקון 4: הניסוי רץ על נתונים ישנים'),
    ('policy.py', 'אישור נעצרת רק כששלושת המתגים on יחד: enforce.gate, enforce.gate.envelope ו-enforce.envelope.', 'אישור נעצרת כשהמתג on.', 'test_v011_s2c_fix.py', 'S2C תיקון 5: ההסבר של המעטפת אומר שהיא לבדה עוצרת קנייה של שרוול'),
    ('envelope.py', '        if o is not None and (n is None or n > o + 1e-9): out.append(k)', '        if False: out.append(k)', 'test_v011_s2c_fix.py', 'S2C תיקון 6: חידוש של מסלול במספר גדול יותר נכנס לתוקף מיד'),
    ('engine.py', "'governance:'+k_,limits=a_.get('limits'))", "'governance:'+k_)", 'test_v011_s2c_fix.py', 'S2C תיקון 6: אישור שהמתין נכנס לתוקף במספרים שהבעלים לא ראה'),
    ('envelope.py', "        if why is None and tm and (_num((c.get('turned') or {}).get(r)) or 0.) > min(tm) + TOL: why = 'throttle'", "        if False: why = 'throttle'", 'test_v011_s2c_fix.py', 'S2C תיקון 6: ההזזה ביום לא מוגבלת במספר שאושר'),
    ('engine.py', '        if why_ and gov_delay_on(): return dict(route_ask(route,acct),', '        if False: return dict(route_ask(route,acct),', 'test_v011_s2c_fix.py', 'S2C תיקון 7: מסלול שהאישור שלו בוטל או שהורד חוזר מיד מכפתור אחר'),
    ('engine.py', '            try: r=route_note(r,route_clicked(bot,a,b,r,rules0_))', '            try: route_clicked(bot,a,b,r,rules0_)', 'test_v011_s2c_fix.py', 'S2C תיקון 7: הדף לא אומר שהאישור של המסלול ממתין 24 שעות'),
    ('livebot.py', '            e1 = min(eq + hv, cap) if cap > 0 else eq + hv;', '            e1 = eq;', 'test_v011_s2c_fix.py', 'S2C תיקון 8: תצוגת העצירה לא סופרת את הכסף שעובר לליבה'),
    ('livebot.py', '            (f": היא תקנה ביטקוין בכ-{u:.2f}$, כלומר החשיפה לביטקוין עולה." if d * p[\'px\'] >= .01 and u >= .01 else', "            ('' if d * p['px'] >= .01 and u >= .01 else", 'test_v011_s2c_fix.py', 'S2C תיקון 8: תצוגת העצירה לא אומרת שהליבה תקנה'),
    ('livebot.py', "                if self._lkb_on(): rec['sent_t'] =", "                rec['sent_t'] =", 'test_v011_s2c_fix.py', 'S2C תיקון 9: sent_t נכתב כשהמתג כבוי'),
    ('livebot.py', "            if self._en('envelope') != 'off': c['env_t'] =", "            if True: c['env_t'] =", 'test_v011_s2c_fix.py', 'S2C תיקון 9: env_t נכתב כשהמעטפת כבויה'),
    ('sendpath.py', 'return 0. if n < 3 else 300. if n >= 30 else (20., 40., 60.)[min(n - 3, 2)]', 'return 0. if n < 30 else 300.', 'test_v011_s2c_fix.py', 'S2C תיקון 10: ארבע פקודות שלא נענות מרוקנות את תקציב הנקודות'),
    ('livebot.py', "        return sum(x[1] for x in L) + float(need) <= float(self._sp('lookup_points')) + 1e-9", '        return True', 'test_v011_s2c_fix.py', 'S2C תיקון 10: הבדיקות לוקחות את הנקודות של היציאות'),
    ('livebot.py', "        for c in sorted(D, key=lambda c: (ask(c), O[c].get('side') != 'sell')):", '        for c in sorted(D):', 'test_v011_s2c_fix.py', 'S2C תיקון 10: אותן פקודות נבדקות תמיד, והאחרות אף פעם'),
    ('livebot.py', "        if not S or urgent or self._en('sleeve_ctl') == 'off': return False", "        if not S or self._en('sleeve_ctl') == 'off': return False", 'test_v011_s2c_fix.py', 'S2C תיקון 11: מכירה דחופה של מסלול שנעצר מוחזקת'),
    ('livebot.py', "        now, mx = float(self.clock()), float(self._sp('n_unknown_exit_s'))\n        return now - float(S.get('t')", "        now, mx = float(self.clock()), 600.\n        return now - float(S.get('t')", 'test_v011_s2c_fix.py', 'S2C תיקון 11: היציאות של מסלול שנעצר מוחזקות עשר דקות'),
    ('livebot.py', "        if c.get('by') != by_ and self.safe('exp_end_v7ns', True):", '        if False:', 'test_v011_s2c_fix.py', 'S2C תיקון 13: הליבה שומרת את היעד של ניסוי שנגמר, על כל החשבון'),
    ('livebot.py', "            if v7_: ex['to'] = 'v7ns'\n", '', 'test_v011_s2c_fix.py', 'S2C תיקון 13: ניסוי שהבעלים עצר מוכר את כל הביטקוין במקום לחזור ליעד של V7'),
    ('livebot.py', "        return None if t is None else (float(min(1., max(0., t))) * (self.dial() if src == 'v7ns' else 1.), use)", "        return None if t is None else (float(min(1., max(0., t))) * (self.dial() if src == 'v7ns' else 1.), eq)", 'test_v011_s2c_fix.py', 'S2C תיקון 13: אחרי הניסוי הליבה סוחרת בכל החשבון ולא בתקציב של הניסוי'),
    ('livebot.py', '            self._stop_step()                            # V0.11', '            pass                            # V0.11', 'test_v011_s2c_fix.py', 'S2C תיקון 14: עצירה מסתיימת רק אחרי שהמסלול שלח שוב'),
    ('livebot.py', '        if len(placed) - len(own_) <= n_h: placed = own_\n', '', 'test_v011_s2c_fix.py', 'S2C תיקון 14: ביטולים של עצירה שביקשת מפעילים את מתג ההשבתה'),
    ('livebot.py', '        if len(placed) - len(own_) <= n_h: placed = own_\n', '        placed = own_\n', 'test_v011_s2c_fix.py', 'S2C תיקון 14: לולאה של ביטולי עצירה לא נספרת בכלל'),
    ('livebot.py', 'S.update(again=round(now, 1), hold=2)', 'S.update(again=round(now, 1))', 'test_v011_s2c_fix.py', 'S2C תיקון 14: עצירה שהאריכה מבטלת כל יציאה חדשה בלולאה'),
    ('livebot.py', "            if s not in CTL_SLEEVES or (m_ == 'off' and not own_): return False\n", "            if s not in CTL_SLEEVES or m_ == 'off': return False\n", 'test_v011_s2c_fix.py', 'S2C תיקון 15: מתג שכובה אחרי העצירה מחזיר את הקניות של המסלול'),
    ('livebot.py', "            if not c.get('stopping'): continue\n            try: self._stop_finish(s)", "            if not c.get('stopping') or self._en('sleeve_ctl') == 'off': continue\n            try: self._stop_finish(s)", 'test_v011_s2c_fix.py', 'S2C תיקון 15: עצירה שנלחצה לא מסתיימת כשהמתג כובה'),
    ('livebot.py', 'any(lo_ - tol <= x <= hi_ + tol for x in S_): raise', 'False: raise', 'test_v011_s2c_fix.py', 'S2C תיקון 3: תשובה ישנה על פקודה אחרת, מהיתרה, גורמת למילוי אמיתי להידחות לתמיד (Trio 2181, 90761)'),
    # V0.11 stage 2, batch S2C, second fix round: the six issues of the re-check
    ('livebot.py', "        if self.safe('liq_parts', True): self._liq_parts(q, lp); return", '        if False: self._liq_parts(q, lp); return', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: מכירת החירום מחכה שכל הפקודות ייקראו'),
    ('livebot.py', "        if rec is not None and (not rec.get('final') or self._lk_exit_waits(rec.get('cid'))): return\n", '        pass\n', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: הקריאות שיציאה מחכה להן נספרות בחלק של הבדיקות'),
    ('livebot.py', "            if due_: (A if not r.get('final') or self._lk_exit_waits(c) else D).append(c)", '            if due_: D.append(c)', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: החלק של הבדיקות מחזיק מכירת חירום ומכירה של הליבה'),
    ('livebot.py', "        for c in sorted(A, key=lambda c: (not self._lk_exit_waits(c), O[c].get('side') != 'sell', ask(c))):", "        for c in sorted(A, key=lambda c: (not self._lk_exit_waits(c), O[c].get('side') == 'sell', ask(c))):", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: כשחסרות נקודות הקניות נקראות לפני המכירות'),
    ('livebot.py', "            if free - 10. >= (min(10., keep) if self._lk_exit_waits(c) else keep) or not (may or self.st.get('liq_pending')): may.add(c); free -= 10.", '            may.add(c); free -= 10.', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: הבדיקות לא משאירות נקודות ליציאות עצמן'),
    ('livebot.py', "                if self._waits('liq'): return  ", '                if False: return  ', 'test_v011_s2c_fix.py', 'S2C תיקון שני 1: ניסיון של מכירת החירום בלי נקודות נספר בחמשת הניסיונות'),
    ('livebot.py', "(free - 10. < keep and (may or self.st.get('liq_pending')))", 'free - 10. < keep', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: כשהנקודות קצרות הקריאה השנייה של פקודה שהסתיימה לא נעשית לעולם'),
    ('livebot.py', " or not (may or self.st.get('liq_pending')): may.add(c); free -= 10.", ': may.add(c); free -= 10.', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: כשהנקודות קצרות אף פקודה לא נבדקת, וקנייה שבוטלה לא מאושרת לעולם'),
    ('livebot.py', "r.get('final') and float(r.get('filled') or 0.) <= 1e-12)\n        if now - t0 > 900", "r.get('final'))\n        if now - t0 > 900", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: חלק שהתמלא נספר בחמשת הניסיונות של מכירת החירום'),
    ('livebot.py', "        elif not self._liq_open(now, t0): self.st.pop('liq_pending', None)", "        elif True: self.st.pop('liq_pending', None)", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: מכירת החירום מוכרזת גמורה לפני שכל הפקודות הסתיימו'),
    ('livebot.py', "        if any(not r.get('final') and r.get('status') in ('sent', 'unknown') and now - float(r['placed']) <= nx for r in own): return", '        if False: return', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: מכירת החירום לא מחכה לתשובה על המכירה הקודמת שלה'),
    ('livebot.py', "            if r.get('ev_q') or SP.unsettled(r, now, st_) is not None: return True\n", '            if SP.unsettled(r, now, st_) is not None: return True\n', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 2: פקודה שהרישום שלה עוד ממתין לא נחשבת בספק'),
    ('livebot.py', '        if kn > 1e-12:\n            q = lim.qty(max(float(qty) - kn, 0.) + 1e-12)', '        if False:\n            q = lim.qty(max(float(qty) - kn, 0.) + 1e-12)', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 2: מכירה שבוצעה והרישום שלה נכשל נשלחת שוב באותו צעד'),
    ('livebot.py', "            S['s'] = 0. if t_ is None else round(float(S.get('s') or 0.) + min(max(now - t_, 0.), 60.), 1)", "            S['s'] = now - float(S.get('t') or now)", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 2: השעות שהבוט היה כבוי נספרות בשתי הדקות של ההפרש'),
    ('livebot.py', "        if q_ and rec.get('old_fill') != r0.get('old_fill'): self._event(", '        if False: self._event(', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 2: האירוע אומר "נרשם במלואו" על מילוי שלא נרשם'),
    ('livebot.py', "        cf = self._cash_fill(L, b, lim, held) if sure and not blind and self.safe('exit_cash_check', True) else (None, None)", '        cf = (None, None)', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 5: מכירה שנייה נעשית מהביטקוין של הבעלים אחרי מכירה שבוצעה'),
    ('livebot.py', "        if not lo <= u <= hi: return 'unclear',", "        if False: return 'unclear',", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 5: משיכה של ביטקוין נרשמת כמכירה בלי שנכנסו דולרים'),
    ('engine.py', "        return 'new' if not W_ or str(W_.get('idea'))!=str(L_.get('idea')) or ENVL.larger(L_,W_) else 'clock'", "        return 'same'", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: הבקשה הראשונה נשארת עם המספרים שלה גם אחרי בקשה מאוחרת'),
    ('engine.py', "        return 'new' if not W_ or str(W_.get('idea'))!=str(L_.get('idea')) or ENVL.larger(L_,W_) else 'clock'", "        return 'new' if not W_ or str(W_.get('idea'))!=str(L_.get('idea')) else 'clock'", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: בקשה עם מספר גדול יותר מקבלת את השעון של הקטנה'),
    ('engine.py', "        return 'new' if not W_ or str(W_.get('idea'))!=str(L_.get('idea')) or ENVL.larger(L_,W_) else 'clock'", "        return 'new' if not W_ or ENVL.larger(L_,W_) else 'clock'", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: בקשה של ניסוי אחר מקבלת את השעון של הקודם'),
    ('engine.py', "            if w_ and hw_=='clock': n_.update({q_:w_.get(q_) for q_ in ('asked','at','asked_s','at_s')})\n", '', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: בקשה קטנה יותר מתחילה את השעון מחדש'),
    ('engine.py', "    if not p_ or (since is not None and float(p_.get('asked') or 0)>float(since)): return None\n", '    return None\n', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: אישור שחל מיד לא מבטל בקשה גדולה יותר שממתינה'),
    ('engine.py', "    if not p_ or (since is not None and float(p_.get('asked') or 0)>float(since)): return None\n", '    if not p_: return None\n', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: אישור ישן מבטל בקשה שנעשתה אחריו'),
    ('engine.py', "r_!='envelope_step' and b['seen']!=(route_limits(r_,n_) or {}):", 'False:', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: מאושרים מספרים שהבעלים לא ראה'),
    ('engine.py', "    if p_ and w_ and hw_!='new':\n", '    if False:\n', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: חלון האישור לא אומר מתי הבקשה נכנסת לתוקף'),
    ('engine.py', "last_word(bot.name,'הניסוי נעצר',route='experiment')", 'None', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: עצירת ניסוי משאירה את הבקשה שלו'),
    ('engine.py', "        return dict(id=(st_.get('experiment') or {}).get('id'),target=None,day=dday,error=type(x_).__name__) if EN('envelope')!='off' else None", '        return None', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 4: ניסוי שהכלל שלו נכשל ממשיך להחזיק את הליבה'),
    ('engine.py', "    if ex_ and ex_.get('error') and not ex_.get('refused'): ex_=None", '    pass', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 4: המעטפת בצל משנה את התוכנית כשהכלל של הניסוי נכשל'),
    ('envelope.py', "why = 'harm' if r in (c.get('harmed') or ()) else 'rule_error'", "why = 'rule_error'", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 4: הורדה בגלל נזק נעלמת כשהכלל של הניסוי נכשל'),
    ('livebot.py', " and (ex.get('start_equity') is None or not self.safe('exp_end_v7ns', True)): return None\n", ': return None\n', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 4: תקרת ההפסד לא נבדקת כשאין ניסוי בתוכנית'),
    ('livebot.py', "        if day is None and ex.get('stopped') == EXP_CAP and self.safe('exp_end_v7ns', True): day = 'loss_cap'", '        pass', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 4: המכירה אחרי תקרת ההפסד מחכה לתוכנית'),
    ('control.html', "put([...document.querySelectorAll('#groups td[data-k]')].find(x=>x.dataset.k===k),k)}}", '}}', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 6: התשובה מגיעה לשורה רק בציור הבא'),
    ('control.html', 'if(c0!==CLK||n0<LDONE)return;', '', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 6: ציור שהתחיל לפני הלחיצה כותב מצב ישן על תשובה חדשה'),
    ('control.html', "(r.wait_he?' ('+r.wait_he+')':'')", "''", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 3: הדף לא מראה את המספרים של הבקשה שממתינה'),
    ('livebot.py', "            if self._sync_fail is not None and not getattr(self, '_booted', True):", "            if self._sync_ok and not getattr(self, '_booted', True):", 'test_v011_s2c_fix2.py', 'S2C תיקון שני 2: אחרי הפעלה, רישום או בדיקה שנכשלו דוחים את החיבור של פקודה פתוחה למסלול שלה'),
    ('livebot.py', 'self._boot_relink(link_only=not all_)', 'self._boot_relink(link_only=False)', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 2: אחרי הפעלה נשלח ביטול לפקודה שעוד לא הצליחו לקרוא'),
    ('livebot.py', "all_ = self._sync_ok or (self._sync_fail == 'book' and self._lkb_on())", 'all_ = True', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 2: עם המתג כבוי החיבור אחרי הפעלה קורה גם כשהקריאה נכשלה'),
    ('cexapi.py', '        with self.lock: return min(self.cap, self.tokens + max(time.time() - self.t, 0.) * self.cap / 60.)', '        return self.cap', 'test_v011_s2c_fix2.py', 'S2C תיקון שני 1: הלקוח לא יודע כמה נקודות נשארו'),
    # V0.11 stage 2, S2B second fix round
    ('livebot.py', 'PT.effective(self._en, *k_)[0]', "PT.effective(self._en, PT.CODE_CHECK.get(r[0], 'safety'), PT.CODE_PROVIDER.get(r[0]))[0]", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: המתג של סיבה נבחר לפי הקוד שלה (קלט חסר של כל בדיקה עונה ל-gate.safety)'),
    ('pretrade.py', "        else: deny('collar', 'G_SAFETY_INPUT', 'רצועת המחיר פעילה ואין לה הקשר', 'collar')", "        else: deny('safety', 'G_SAFETY_INPUT', 'רצועת המחיר פעילה ואין לה הקשר')", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: קלט חסר של הרצועה שייך ל-gate.safety'),
    ('pretrade.py', "        else: deny('flow', 'G_SAFETY_INPUT', 'בלם הזרימה פעיל ואין לו הקשר', 'flow_brake')", "        else: deny('safety', 'G_SAFETY_INPUT', 'בלם הזרימה פעיל ואין לו הקשר')", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: קלט חסר של בלם הזרימה שייך ל-gate.safety'),
    ('pretrade.py', "        else: deny('exposure', 'G_SAFETY_INPUT', 'המרווח מתחת לתקרה פעיל ואין לו הקשר', 'headroom')", "        else: deny('exposure', 'G_SAFETY_INPUT', 'המרווח מתחת לתקרה פעיל ואין לו הקשר')", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: קלט חסר של המרווח לא עונה למתג enforce.headroom'),
    ('pretrade.py', "            if r_ is None: deny('exposure', 'G_SAFETY_INPUT', 'תקרת החשיפה לא מספר')", "            if r_ is None: deny('safety', 'G_SAFETY_INPUT', 'תקרת החשיפה לא מספר')", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: תקרת חשיפה שאיננה מספר שייכת ל-gate.safety'),
    ('pretrade.py', '            if at[0] is None or at[0] in bad: break', '            break', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: תקלה בקוד של בדיקה אחת מפילה את כל השער'),
    ('pretrade.py', "        (deny if ra else note)(ck, 'G_SAFETY_INPUT', bad[(ck, prov)], prov)", "        (deny if ra else note)('safety', 'G_SAFETY_INPUT', bad[(ck, prov)])", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: תקלה בקוד של בדיקה בצל עוצרת קנייה דרך gate.safety'),
    ('pretrade.py', "        (deny if ra else note)(ck, 'G_SAFETY_INPUT', bad[(ck, prov)], prov)\n", '', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: בדיקה שפועלת ונפלה עוברת בשקט'),
    ('pretrade.py', '        if at[0] in bad: is_exit = True', "        if 'side_size' in na: is_exit = False", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 O: כיבוי בדיקת הגודל משנה אם מכירה היא יציאה'),
    ('livebot.py', "        m_, by_ = PT.effective(self._en, check, prov); return dict(mode=m_, by=['enforce.' + k_ for k_ in by_])", '        m_, by_ = (self._en(prov) if prov else PT.effective(self._en, check)[0]), []; return dict(mode=m_, by=by_)', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: הדף מראה את המתג של המנגנון לבדו ("אוכפת" כשהשער בצל)'),
    ('livebot.py', '                seen_.add(m1_); c_, w_ = r_; cnt_(', '                seen_.update(PT.CHECKS); c_, w_ = r_; cnt_(', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 N: רק הממצא הנוסף הראשון של פקודה נספר'),
    ('livebot.py', "            cnt_(main_, ('deny' if vd_ != 'wait' else 'hold')", "            cnt_('safety', ('deny' if vd_ != 'wait' else 'hold')", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 N: ההחלטה לא נספרת אצל הבדיקה שהחליטה'),
    ('livebot.py', "                return None if w_ == PT.CODE_CHECK.get(c_) or c_ == 'G_HEADROOM' else (c_ + sfx, sl, w_)", '                return None', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 N: שתי בדיקות עם אותו קוד (קלט חסר) נרשמות כמקרה אחד'),
    ('livebot.py', "                try: mb, ob_ = self._core_room(float((self.last_quote or {})['mid']))", "                try: ob_ = 0. * float((self.last_quote or {})['mid'])", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 K: הליבה מבקשת את כל המקום מתחת לתקרה, ליד סולם שנח'),
    ('livebot.py', "        ob += sum(self._rest_btc(r) * mid for r in self.st['orders'].values() if isinstance(r, dict) and self._lost_wait(r))\n        return min(C['cap']", "        return min(C['cap']", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 K: קנייה אבודה של מסלול אחר לא נספרת במקום של הליבה'),
    ('livebot.py', " or (chase is not None and r.get('chase') == chase) or (chase is None and sleeve == 'core' and r.get('sleeve') == 'core' and r.get('chase') in chs) or ", ' or ', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 K: הליבה סופרת גם את הפקודה של עצמה'),
    ('livebot.py', "(chase is None and sleeve == 'core' and r.get('sleeve') == 'core' and r.get('chase') in chs)", "(sleeve == 'core' and r.get('sleeve') == 'core')", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 K: קניית ליבה פתוחה שלא שייכת למרדף לא נספרת'),
    ('livebot.py', '        base, ob = self._cap_base(C, mid, mine)\n', "        base, ob = C['room'], self._cap_base(C, mid, mine)[1]\n", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 K: מה שנקנה מאז החלטת הסיכון לא יורד מהמקום של הליבה'),
    ('livebot.py', '                    if rm_ is not None and left * pv_ > rm_[0] + .01:', '                    if False:', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 K: הפקודה הבאה של מרדף עוברת את התקרה כשהסולם קנה באמצע'),
    ('livebot.py', "                            if ch['sleeve'] == 'core': self.st['core'].update(gap_usd=round(u0_, 2), gap_why=why_, recheck_at=self.clock() + 3600)\n                            continue\n                        left = l1_", '                            continue\n                        left = l1_', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 K: מרדף שנגמר לו המקום לא נבדק שוב בתוך שעה'),
    ('livebot.py', 'V006_SAFE.update(core_room_open_buys=(True, ', 'V006_SAFE.update(core_room_open_buys=(False, ', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 C: המתג core_room_open_buys כבוי כברירת מחדל'),
    ('livebot.py', "since=max(bk - H['btc0'] if b_ is None else max(bk, tot or 0.) - b_, 0.))", "since=max(bk - H['btc0'], 0.))", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 B: מה שנקנה מאז ההחלטה נספר מהרגע שהמבצע ראה אותה'),
    ('risk.py', ", **({} if capa is None or _num(r.get('btc')) is None else dict(btc=round(float(r['btc']), 8)))", '', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 B: ההחלטה של רשות הסיכון לא אומרת כמה ביטקוין היא ספרה'),
    ('risk.py', "            cap_on = float(self.C('max_btc_exposure_pct')) / 100. < 1. or float(self.C('max_btc_usd') or 0) > 0", '            cap_on = True', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 B: ההחלטה אומרת שיש תקרה גם כשלא הוגדרה'),
    ('livebot.py', "            if keep and self._cap_none(): self.st.pop('hr', None)", "            if keep: self.st.pop('hr', None)", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 H: מה שהתוכנית הסבירה נשכח בכל הפעלה מחדש'),
    ('livebot.py', "        return isinstance(rk, dict) and rk.get('cap_set') is False", '        return False', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 H: מה שהתוכנית הסבירה לא נשכח גם כשהתקרה הוסרה'),
    ('venuewatch.py', "        both = {str(x.get('intro') or '') for x in O} & {str(x.get('intro') or '') for x in N}", '        both = set()', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 L: מסמכים עם אותה כותרת לא מזוהים לפי המשפט הראשון'),
    ('venuewatch.py', '        if bad: unclear.append(dict(title=ttl, was=len(O), now=len(N)))\n', '', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 L: מסמך שאי אפשר לזהות נעלם מההתראה'),
    ('venuewatch.py', '        if len(go) == len(gn): pairs.extend(zip(go, gn))', '        if False: pairs.extend(zip(go, gn))', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 L: מסמך עם תאריך חדש בין מסמכים זהים לא מזוהה'),
    ('venuewatch.py', "T[i][j] = T[i + 1][j + 1] + 1 if O[i].get('date') == N[j].get('date') else max(T[i + 1][j], T[i][j + 1])", 'T[i][j] = 0', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 L: סדר התאריכים לא מזהה מסמכים זהים'),
    ('engine.py', ',watch=venue_watch_view()))', ',watch=None))', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: הדף לא מקבל את מה שהבדיקה השעתית יודעת (L2b, L2c, L3)'),
    ('venuewatch.py', "    na = [dict(k=k, t=W.get(f + '_t')) for k, f in (('L2b', 'l2b'), ('L3', 'pairs')) if int(W.get(f + '_fail') or 0) > 0]", '    na = []', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: קריאה שנכשלה של המשיכות או הצמדים לא נאמרת בדף'),
    ('venuewatch.py', 'ran=t is not None and float(now) - float(t) <= stale_h * 3600', 'ran=True', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: בדיקה שלא רצה נחשבת כתקינה'),
    ('venuewatch.py', "    if pairs is None: W['pairs_fail'] = int(W.get('pairs_fail') or 0) + 1", "    if pairs is None: W['pairs_fail'] = int(W.get('pairs_fail') or 0) + 1; W['pair_gone'] = False", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: קריאה שנכשלה של הצמדים מבטלת את ההתראה'),
    ('venuewatch.py', "if any(ch[k] for k in ('changed', 'added', 'removed', 'unclear', 'notices')): P['chg'] = float(now); return ch", "if any(ch[k] for k in ('changed', 'added', 'removed', 'unclear', 'notices')): return ch", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: L2c פעיל לא נזכר עד הקריאה הבאה'),
    ('control.html', "(on.length?'פעיל: '+on.join(', ')+(na.length?' · ':''):na.length?'חלקי: ':'תקין')", "(v.na?'חלקי: ':'תקין')", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: השורה של סולם הזירה אומרת תקין כשיש אירוע או כשעמוד לא נקרא'),
    ('control.html', ".concat((W.on||[]).map(x=>x.k+(x.why?' ('+(PG[x.why]||x.why)+')':'')))", '', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: L2b, L2c ו-L3 לא נראים בשורה של סולם הזירה'),
    ('control.html', "weak=g.mode=='on'?held('shadow'):[],", 'weak=[],', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 P: הדף לא אומר אילו בדיקות של השער עוד בצל'),
    ('livebot.py', "        if w is None or T_.get('sz_t') == z.get('t'): return None", '        if True: return None', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 T: קנייה של הפקדה נחשבת לא מוסברת ועוצרת את הבוט'),
    ('livebot.py', "                if ch and float(ch.get('start') or now) < d0:", '                if False:', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 T: מרדף שחוצה חצות נספר כולו ביום החדש'),
    ('livebot.py', "(_f(T_.get('want')), _f(T_.get('h0')), _f(z.get('btc')))", "(_f(T_.get('want')),)", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 T: כל מה שהליבה מחזיקה נחשב מוסבר בכל יום'),
    ('livebot.py', "        if self.st.get('core_mode') == 'experiment': want = min(want or 0., float((self.st.get('experiment') or {}).get('budget_usd') or 0.) / mid)", '        pass', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: במצב ניסוי כל היעד של V7 מוסבר'),
    ('livebot.py', "        if self._en('headroom') == 'off': self.st.pop('hr', None); return          # turned on again later, it starts from what is held then", "        if self._en('headroom') == 'off': return", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: כיבוי המרווח לא שוכח את מה שהוסבר'),
    ('guardian.py', "    lot = float(pub.get('lot_usd') or 0.); pt = _num(pub.get('t')); m0 = _num(pub.get('mid')); k = mid / m0 if m0 else 1. ", "    lot = float(pub.get('lot_usd') or 0.); pt = _num(pub.get('t')); m0 = _num(pub.get('mid')); k = 1. ", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: השומר לא מתמחר מחדש את מה שהתוכנית מסבירה'),
    ('refprice.py', '    k = adj_ratio(R, int(now // 3600))', "    k = adj_ratio(R, R.get('hr'))", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: היחס של Binance בדקה הראשונה של שעה הוא של השעה הקודמת'),
    ('venuewatch.py', 'notices=sorted((seen or set()) | set(nt))[:NOTICES_MAX])', 'notices=sorted(set(nt))[:NOTICES_MAX])', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: משפט שחזר לעמוד משפטי נאמר כחדש'),
    ('livebot.py', '            tot_ = min(sum(X.values()) * mid + min(hv_x, hv_b), max', '            tot_ = min(sum(X.values()) * mid + hv_x, max', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: הקציר מוסבר מעבר לתקציב שלו'),
    ('guardian.py', "        stale_s = max(3 * float(self.cfg.get('every_s', 60) or 60), 180.)", '        stale_s = 3600.', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: השומר שופט רישום בן שעה'),
    ('livebot.py', "            mo_c = max([lot_usd, float(self.cfg.get('max_order_usd') or 0.)] + [usd_(r) for r in O if r.get('sleeve') != 'harvest'])", '            mo_c = 0.', 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: הסף של המרווח הוא התקרה עצמה, בלי הפקודה הגדולה'),
    ('livebot.py', "        q_ = float(r.get('qty') or 0.); return q_ if r.get('stop') else max(q_ - float(r.get('filled') or 0.), 0.)", "        q_ = float(r.get('qty') or 0.); return 0. if r.get('stop') else max(q_ - float(r.get('filled') or 0.), 0.)", 'test_v011_s2b_fix2.py', 'S2B תיקון 2 M: פקודת עצירת קנייה לא נספרת בחשיפה'),
    # V0.11 stage 2: the quick verdict of this runner itself (the texts are split so that each one occurs once in this file)
    ('tests/mutate.py', "r[0] != 0 and self." + "alone_ok(test, keep): how = 'sections'", "r[0] != 0: how = 'sections'", 'test_v011_mutquick.py', 'המריץ המהיר: קטע שנכשל גם על הקוד התקין נחשב תפיסה'),
    ('tests/mutate.py', "            elif isinstance(" + "r, tuple): r = None", "            else: pass", 'test_v011_mutquick.py', 'המריץ המהיר: "לא נתפס" בלי שכל הקובץ רץ'),
    ('tests/mutate.py', "(not self.whole and " + "test in self.green)", "(not self.whole)", 'test_v011_mutquick.py', 'המריץ המהיר: קובץ בלי ריצה ירוקה נעצר בכישלון הראשון'),
    ('tests/mutate.py', "            if (sub + os.sep)" + ".encode() in c: os.kill(int(q), signal.SIGKILL)", "            pass", 'test_v011_mutquick.py', 'המריץ המהיר: תהליך שהבדיקה הפעילה נשאר אחרי העצירה'),
    ('tests/mutate.py', "        cur = {t: {he: s for he, s in sorted(h.items()) if (t, " + "he) in labels}", "        cur = {t: {he: s for he, s in sorted(h.items())}", 'test_v011_mutquick.py', 'המריץ המהיר: רמז של שבירה שנמחקה נשאר בקובץ'),
    ('tests/mutate.py', "    for w in " + "(5, 2):", "    for w in (5,):", 'test_v011_mutquick.py', 'המריץ המהיר: בקשת עצירה שהלכה לאיבוד לא נשלחת שוב, והניקוי של הבדיקה לא רץ'),
    ('tests/mutate.py', "                for p_, sub_ in " + "list(LIVE.items()): _end(p_, sub_)", "                pass", 'test_v011_mutquick.py', 'המריץ המהיר: בקשת עצירה מחכה לסוף הבדיקות שרצות'),
    ('tests/mutate.py', "and (_busy() or 0) >= " + "max(1, (os.cpu_count() or 1)): time.sleep(2)", "and False: time.sleep(2)", 'test_v011_mutquick.py', 'המריץ המהיר: שבירה חדשה מתחילה גם כשהמעבד עמוס'),
    ('tests/mutate.py', "how == 'file' and not " + "self.base_ok(test):", "False:", 'test_v011_mutquick.py', 'המריץ המהיר: קובץ בדיקה שנכשל בעותק גם בלי שבירה נספר כאילו תפס'),
    ('tests/mutate.py', "                    if rc == 0: " + "break\n            return self.alone[k]", "                    break\n            return self.alone[k]", 'test_v011_mutquick.py', 'המריץ המהיר: ריצה נקייה שנכשלה פעם אחת במקרה פוסלת שבירה'),
    # V0.11 stage 2, batch S2D (B5): operations, data and security
    ('slo.py', '    return all(a is not None and a <= step_limit for a in step_ages)', '    return True', 'test_v011_s2d.py', 'S2D X3: שומר החיים שולח ping בלי לבדוק שהמבצע סיים צעד תקין'),
    ('slo.py', '        if not nl or not ns or bs < min_bad: continue', '        if not nl or not ns or bs < 1: continue', 'test_v011_s2d.py', 'S2D X3: נר מאחר אחד מצלצל'),
    ('livebot.py', "                    n_ = getattr(self.notify, 'critical' if f_[0] == 'alert' else 'digest', None)", "                    n_ = getattr(self.notify, 'digest', None)", 'test_v011_s2d.py', 'S2D X3: החלטה יומית שלא בוצעה נבלעת בסיכום במקום להתריע'),
    ('livebot.py', "                if f_ and self._en('slo') != 'off':", '                if f_:', 'test_v011_s2d.py', 'S2D X3: enforce.slo כבוי ועדיין מתריעים על החלטה מאחרת'),
    ('slo.py', '            if not live: self._save(); return out\n', '', 'test_v011_s2d.py', 'S2D X3: עצירה של הבעלים נרשמת כתקלה (אירוע, תקציב)'),
    ('slo.py', "r = self.st['hours' if live else 'idle'].setdefault(h, [0, 0])", "r = self.st['hours'].setdefault(h, [0, 0])", 'test_v011_s2d.py', 'S2D X3: נרות מזמן העצירה אוכלים את תקציב השגיאות'),
    ('slo.py', 'burn(rows, t, max(tgt, 1e-9), BURN_PAGE, mb, bar_s)', 'burn(rows, t, max(tgt, base), BURN_PAGE, mb, bar_s)', 'test_v011_s2d.py', 'S2D X3: היעד לומד מתקלה ארוכה ומשתיק את ההתראה הבאה'),
    ('slo.py', '            if kind not in PAGE: self.note(kind, key, text); return dict(sent=False, digest=True)\n', '', 'test_v011_s2d.py', 'S2D X3: סוג שלא מורשה לצלצל מצלצל'),
    ('slo.py', "            if same and now - float(same[-1]['last']) < 86400.:", '            if False:', 'test_v011_s2d.py', 'S2D X3: אותו אירוע מצלצל שוב ושוב'),
    ('slo.py', '        if send: self.page_(kind, t)', '        if send and not over: self.page_(kind, t)', 'test_v011_s2d.py', 'S2D X3: תקציב ההתראות בולע התראה'),
    ('slo.py', "            if self.st['told'].get('digest') == today: return None\n", '', 'test_v011_s2d.py', 'S2D X3: הסיכום היומי נשלח שוב ושוב'),
    ('slo.py', "if i.get('need') and not i.get('action')]", 'if False]', 'test_v011_s2d.py', 'S2D X3: אירוע גדול בלי סיכום לא מקפיא העלאת סיכון'),
    ('drills.py', '    if not r.get(\'ok\'): return False, f"תרגיל השחזור האחרון ({r.get(\'day\')}) נכשל: {r.get(\'why\')}"\n', '', 'test_v011_s2d.py', 'S2D X8: בדיקת השחרור מתעלמת מתרגיל שנכשל'),
    ('drills.py', "    if now - float(r['t']) > max_days * 86400.: return False", '    if False: return False', 'test_v011_s2d.py', 'S2D X8: תרגיל ישן פותח שחרור'),
    ('dqmon.py', 'np.all(X[1:] == X[:-1], axis=1)', '(X[1:, 3] == X[:-1, 3])', 'test_v011_s2d.py', 'S2D X1: בדיקת הנתון החוזר משווה רק את מחיר הסגירה'),
    ('dqmon.py', 'rolling(w, min_periods=w // 2).median().shift(1).values; dev = np.abs(lr - med)', 'rolling(w, min_periods=w // 2).median().values; dev = np.abs(lr - med)', 'test_v011_s2d.py', 'S2D X1: הדקה הנבדקת נמצאת בתוך החציון שלה'),
    ('dqmon.py', "            if r['t0'] < t1 and r['t1'] >= t0: out.append(r)", '            out.append(r)', 'test_v011_s2d.py', 'S2D X1: קטע שנפסל מחוץ לטווח נספר בכיול'),
    ('dqmon.py', "if h and mode == 'on' else None)", 'if h else None)', 'test_v011_s2d.py', 'S2D X1: ניטור הנתונים בצל חוסם כניסות'),
    ('livebot.py', "x.get('k') in eo_ + ('dq_monitor',))): return False", "x.get('k') in eo_)): return False", 'test_v011_s2d.py', 'S2D X1: ממצא בנתונים מעכב יציאה'),
    ('livebot.py', "            if mo_: bl = [x for x in bl if not (isinstance(x, dict) and x.get('k') == 'dq_monitor')]\n", '', 'test_v011_s2d.py', 'S2D X1: ממצא בנתונים עוצר גם מכירות'),
    ('dqmon.py', '    if canonical_hash([a]) == canonical_hash([b]): return True, []\n', '    return True, []\n', 'test_v011_s2d.py', 'S2D D10.5: שדה שהשתנה אחרי ההחלטה לא מתגלה'),
    ('dqmon.py', '    for ln in sorted(json.dumps(canon(r), sort_keys=True, ensure_ascii=False, default=str) for r in records):', '    for ln in (json.dumps(canon(r), sort_keys=True, ensure_ascii=False, default=str) for r in records):', 'test_v011_s2d.py', 'S2D D10.5: סדר הגעה אחר נראה כשינוי'),
    ('dqmon.py', '    if not weight or bn is None or not len(bn[0]): return float(c[i]), False', '    if bn is None or not len(bn[0]): return float(c[i]), False', 'test_v011_s2d.py', 'S2D D11.2: משקל 0 ל-Binance לא מחזיר את Bitstamp'),
    ('dqmon.py', "    if name in ('spx', 'dxy', 'vix', 'fred'): return z(_bday(d))", "    if name in ('spx', 'dxy', 'vix', 'fred'): return z(d)", 'test_v011_s2d.py', 'S2D D13.3: ערך של FRED נקרא ביום שלו'),
    ('dqmon.py', "'top_vs_crowd', 'onchain', 'mvrv', 'exflow'): return z(d + dt.timedelta(days=2))", "'top_vs_crowd', 'onchain', 'mvrv', 'exflow'): return z(d)", 'test_v011_s2d.py', 'S2D D13.3: נתון יומי של Binance נקרא לפני שפורסם'),
    ('engine.py', " and hold_lifts(op_,k_) and not consent_ok('hold_release',b): return", ' and False: return', 'test_v011_s2d.py', 'S2D X1: שחרור החזקה בלי אישור של הבעלים'),
    ('engine.py', "    if op_=='dq_ok': return EN('dq')=='on' and any(", "    if op_=='dq_ok': return any(", 'test_v011_s2d.py', 'S2D X1: בצל נדרש אישור למרות ששום דבר לא מוחזק'),
    ('forward.py', "with open(jp, 'ab') as f", "with open(jp, 'wb') as f", 'test_v011_s2d.py', 'S2D X5: pit_append דורס את הערך הקודם'),
    ('forward.py', "            if o: r['rev_of'] = o[1]; rev += 1\n            else: new += 1", '            new += 1', 'test_v011_s2d.py', 'S2D X5: ערך שתוקן לא אומר מה הוא מתקן'),
    ('forward.py', '        if K is None: K = self._known(name) ', '        if K is None: K = {} ', 'test_v011_s2d.py', 'S2D X5: אינדקס שאבד כותב הכול פעמיים'),
    ('recorder.py', "            if AGG['first'] and not self.kept_small(d, today): continue ", '            if False: continue ', 'test_v011_s2d.py', 'S2D X5: יום נמחק לפני שהשורות הקבועות שלו נכתבו'),
    ('recorder.py', '            if self.size_gb(now) <= budget and d >= time.strftime(', '            if False and d >= time.strftime(', 'test_v011_s2d.py', 'S2D X5: רצפת הדיסק מוחקת את השבוע האחרון'),
    ('privacy.py', "        try: self.n['line'] += 1; return self._one(lambda: self.balances(self.secrets_(t)))", "        if ' warning ' in t: return t\n        try: self.n['line'] += 1; return self._one(lambda: self.balances(self.secrets_(t)))", 'test_v011_s2d.py', 'S2D X6: רמת warning עוברת בלי ניקוי'),
    ('privacy.py', "        except Exception: self.n['refused'] += 1; return REFUSED\n\n    def walk", '        except Exception: return t\n\n    def walk', 'test_v011_s2d.py', 'S2D X6: שורה שהניקוי שלה נכשל יוצאת כמו שהיא'),
    ('privacy.py', "    t = unicodedata.normalize('NFKC', str(text or ''))", "    t = str(text or '')", 'test_v011_s2d.py', 'S2D X6: אותיות מתחזות בכותרת'),
    ('engine.py', "                if PRVC['sig'].get(x_.name)==g_: continue\n", "                if PRVC['sig'].get(x_.name): continue\n", 'test_v011_s2d.py', 'S2D X6: מפתח שהוחלף עכשיו לא מוסתר'),
    ('engine.py', "with PRVC['l']: PRVC['v']=PRVC['v']|{str(v_)", "with PRVC['l']: PRVC['v']=frozenset()|{str(v_)", 'test_v011_s2d.py', 'S2D X6: מפתח שהוחלף מפסיק להיות מוסתר'),
    ('security.py', '        for sub, B in sorted((seen or {}).items()):\n', '        for sub, B in sorted((seen or {}).items())[:1]:\n', 'test_v011_s2d.py', 'S2D X7: S3 לא רואה תתי-חשבון נוספים'),
    ('security.py', "return 'digest' if ans.get(asset) == 'me' else 'halt' if only else 'ask'", "return 'digest' if ans.get(asset) == 'me' else 'halt'", 'test_v011_s2d.py', 'S2D X7: S3 פועל על חשבון שהבעלים לא אישר'),
    ('security.py', "first = A['allow'] is None; out = []", 'first = False; out = []', 'test_v011_s2d.py', 'S2D X7: המבט הראשון כבר מתריע'),
    ('engine.py', "(('t','source','he','severity') if EN('security')!='off' else ('t','source','he','severity','title'))", "('t','source','he','severity','title')", 'test_v011_s2d.py', 'S2D X7: S11 מעביר כותרות למוח ה-AI'),
    ('livebot.py', "self.st.get('mode') == 'live' and self._en('security') != 'off' and self.clock() - float(getattr(self, '_t401', 0) or 0) > 86400:", "self.st.get('mode') == 'live' and self._en('security') != 'off':", 'test_v011_s2d.py', 'S2D X7: 401 מצלצל בכל צעד'),
    ('livebot.py', "            try: f_ and f_('money', f'🔐 הבורסה דוחה", "            try: None and f_('money', f'🔐 הבורסה דוחה", 'test_v011_s2d.py', 'S2D X7: מפתח שנדחה (401) לא מגיע לבעלים'),
    ('security.py', "            if lv != 'digest' and 0 <= now - _f(box('msg').get(asset)) < MSG_S:", '            if False:', 'test_v011_s2d.py', 'S2D X7: השומר חוזר על מה שהמנוע כבר אמר'),
    # V0.11 stage 2, batch S2D, the fix round: each break must fail tests/test_v011_s2d_fix.py (the label names the section that should notice it)
    ('security.py', "return 'digest' if ans.get(asset) == 'me' else", "return 'digest' if ans.get(asset) else", 'test_v011_s2d_fix.py', 'S2D תיקון A1: גם "לא אני" משתיק את הטלפון'),
    ('security.py', "            if lv != 'digest' and 0 <= now - _f(A['msg'].get(asset)) < MSG_S:", "            if lv != 'digest' and asset in A['msg']:", 'test_v011_s2d_fix.py', 'S2D תיקון A1: אחרי ההודעה הראשונה על נכס הטלפון לא מצלצל עליו יותר'),
    ('security.py', "            if lv != 'digest' and 0 <= now - _f(A['msg'].get(asset)) < MSG_S:", '            if False:', 'test_v011_s2d_fix.py', 'S2D תיקון A1: הודעה בכל מבט, בלי גבול של אחת לשעה'),
    ('security.py', "A['wait'][asset] = W; continue ", 'continue ', 'test_v011_s2d_fix.py', 'S2D תיקון A1: תנועות שקרו בתוך השעה לא נאמרות בהודעה הבאה'),
    ('security.py', '            if B and not first: ', '            if False: ', 'test_v011_s2d_fix.py', 'S2D תיקון A4: מטבע שיצא כולו מהחשבון לא מתגלה'),
    ('engine.py', "            if r_.get('tell'): alert('foreign' if r_['asset'] else 'engine',t_)", "            if r_.get('tell') and EN('slo')!='off': alert('foreign' if r_['asset'] else 'engine',t_)", 'test_v011_s2d_fix.py', 'S2D תיקון A5: בלי enforce.slo פעילות זרה לא מגיעה לטלפון'),
    ('engine.py', 'try: SEC.ops_merge(HOME,conf) ', "try: SEC.ops_merge(HOME,conf) if (conf.get('enforce') or {}).get('security')!='off' else None ", 'test_v011_s2d_fix.py', 'S2D תיקון B1: כשבדיקות האבטחה כבויות secrets/ops.json לא נקרא'),
    ('engine.py', "sec_=EN('security')!='off' or bool(ops_)", "sec_=EN('security')!='off'", 'test_v011_s2d_fix.py', 'S2D תיקון B1: הגדרה חדשה של טלגרם נכתבת ל-config.json והישנה ב-secrets מנצחת'),
    ('privacy.py', "in ('state', 'data', 'learn') and not PUBLIC.match(r)", "in ('state', 'data', 'learn') and bool(re.search(r'(?:live|margin|account|guardian)', r))", 'test_v011_s2d_fix.py', 'S2D תיקון C1: קובץ חדש או לא מוכר לא נחשב קובץ של חשבון'),
    ('privacy.py', 'o[self._free(o, self._ids(self.secrets_(n)))] = self.acct_walk(', 'o[n] = self.acct_walk(', 'test_v011_s2d_fix.py', 'S2D תיקון C11: מזהה שהוא מפתח של מילון יוצא'),
    ('privacy.py', '        while q in o: q = f', '        while False: q = f', 'test_v011_s2d_fix.py', 'S2D תיקון C11: שני מזהים מוסתרים דורסים זה את זה'),
    ('privacy.py', 'or not money and isinstance(x, int) and a < 100', 'or not money', 'test_v011_s2d_fix.py', 'S2D תיקון C10: מספר תחת שם שלא מוכר יוצא'),
    ('privacy.py', "        if k in ('ratio', 'price'): return True\n", '', 'test_v011_s2d_fix.py', 'S2D תיקון C10: המחירים והאחוזים מוסתרים והקובץ לא מסביר מה הבוט עשה'),
    ('privacy.py', "return 'amount'         # the code of a coin", "return ''         # the code of a coin", 'test_v011_s2d_fix.py', 'S2D תיקון C10: סכום תחת קוד של מטבע'),
    ('privacy.py', '                except ValueError: return self._cut(t, amts)', '                except ValueError: return self.balances(self.secrets_(t), amts)', 'test_v011_s2d_fix.py', 'S2D תיקון C13: סכומים בקובץ שנחתך'),
    ('privacy.py', "return '\\n'.join(self.acct_text(x, amts) for x in L)\n        o = io", 'return t\n        o = io', 'test_v011_s2d_fix.py', 'S2D תיקון C13: סכומים בטבלה בלי כותרת'),
    ('privacy.py', '        if MEASURE.match(R): return True\n', '        if MEASURE.match(R) or not cur: return True\n', 'test_v011_s2d_fix.py', 'S2D תיקון C12: סכום בלי יחידה בטקסט של חשבון'),
    ('privacy.py', "        if r == 'config.json': return self.settings(t)\n", "        if r == 'config.json': return self.out(t, kind=k)\n", 'test_v011_s2d_fix.py', 'S2D תיקון C1: סכום שהבעלים קבע בהגדרות יוצא'),
    ('privacy.py', 'least=6 if ', 'least=0 if ', 'test_v011_s2d_fix.py', 'S2D תיקון C1: 1,000$ של חשבון נייר מוסתר כאילו הוא של הבעלים'),
    ('unified.py', "completeness=json.loads(sc(J(snap.get('completeness') or {})))", "completeness=json.loads(sf('views/unified.json', J(snap.get('completeness') or {})))", 'test_v011_s2d_fix.py', 'S2D תיקון C1: הספירות של בדיקת השלמות בתמונת המערכת מוסתרות'),
    ('drills.py', "                c = P.pack(m, z.read(m), sw) if way == 'clean'", "                c = z.read(m) if way == 'clean'", 'test_v011_s2d_fix.py', 'S2D תיקון C7: העותק השבועי לדיסק אחר בלי המסנן'),
    ('drills.py', "(('cleaned/' if own else '') + m, c)", '(m, c)', 'test_v011_s2d_fix.py', 'S2D תיקון C7: קובץ מנוקה עומד בעותק במקום של קובץ לשחזור'),
    ('engine.py', 'r_=DRL.offsite(HOME,o_,clean=PRV)', 'r_=DRL.offsite(HOME,o_)', 'test_v011_s2d_fix.py', 'S2D תיקון C17: העותק השבועי בלי היתרות והמזהים שהמנוע מכיר'),
    ('tools.py', "if n != 'backup_manifest.json' and not n.startswith('cleaned/')]", "if n != 'backup_manifest.json']", 'test_v011_s2d_fix.py', 'S2D תיקון C7: שחזור כותב את הקבצים המנוקים לתיקייה'),
    ('tools.py', "if not info['manifest'].get('offsite') else ():", 'if True else ():', 'test_v011_s2d_fix.py', 'S2D תיקון C7: שחזור מהעותק השבועי מוחק את החשבון שעומד במקום'),
    ('engine.py', "scrub_ai('tool_'+name,out,name not in (", "scrub_ai('tool_'+name,out,name in (", 'test_v011_s2d_fix.py', 'S2D תיקון C17: סכומים של החשבון בתשובות של הכלים למוח ה-AI'),
    ('engine.py', "live_notify.breach=lambda cause_,t: _breach('main',cause_,t)", 'live_notify.breach=lambda cause_,t: None', 'test_v011_s2d_fix.py', 'S2D תיקון D1: הפרת שלמות לא מקפיאה העלאת סיכון'),
    ('livebot.py', "if self.st.get('mode') == 'live' and (cause or code) in INTEGRITY else None", 'if (cause or code) in INTEGRITY else None', 'test_v011_s2d_fix.py', 'S2D תיקון D1: חשבון שרק מעתיק מקפיא'),
    ('livebot.py', "CRIT_WARN = dict(dict.fromkeys(INTEGRITY, 'integrity'), expect='loss')", "CRIT_WARN = dict(balance='integrity', unknown='integrity', expect='loss')", 'test_v011_s2d_fix.py', 'S2D תיקון D1: שתי רשימות של הפרות שלמות'),
    ('engine.py', "        _breach(k_,'history',", "        False and _breach(k_,'history',", 'test_v011_s2d_fix.py', 'S2D תיקון D1: החלטות קודמות שהשתנו לא מקפיאות'),
    ('slo.py', "            if self.st['frozen'].pop(str(key), None): n += 1\n", '', 'test_v011_s2d_fix.py', 'S2D תיקון D1: הלחיצה של הבעלים לא מסירה את ההקפאה'),
    ('tools.py', "re.fullmatch(r'cex_keys(_[a-z0-9_]{2,20})?\\.json|ops\\.json', f)", "re.fullmatch(r'cex_keys(_[a-z0-9_]{2,20})?\\.json', f)", 'test_v011_s2d_fix.py', 'S2D תיקון E1: גיבוי עם מפתחות בלי פרטי ההתראות'),
    ('tools.py', "('backup_manifest.json', 'secrets/cex_keys.json', 'secrets/ops.json')", "('backup_manifest.json', 'secrets/cex_keys.json')", 'test_v011_s2d_fix.py', 'S2D תיקון E1: השחזור דוחה גיבוי שיש בו secrets/ops.json'),
    ('tools.py', "('' if include_keys else ' ' + NO_KEYS))\n", "'')\n", 'test_v011_s2d_fix.py', 'S2D תיקון E1: גיבוי בלי מפתחות לא אומר שצריך להגדיר שוב את ההתראות'),
    ('upgrade.py', "for p in (os.path.join(src, 'secrets', 'ops.json'),) if os.path.isfile(p)]", 'for p in ()]', 'test_v011_s2d_fix.py', 'S2D תיקון E1: הייבוא מתיקייה קודמת בלי פרטי ההתראות'),
    ('engine.py', "    D_=sorted(n_ for lv_,n_,_ in A_ if lv_=='deadline');", "    D_=sorted(n_ for lv_,n_,_ in A_ if lv_ in ('deadline','late'));", 'test_v011_s2d_fix.py', 'S2D תיקון F1: נתון מאחר מצלצל כבר בחצי החלון'),
    ('forward.py', "if win is not None and age > max(last * win, lim_) * DAY else 'late'", "if win is not None and age > 2 * win * DAY else 'late'", 'test_v011_s2d_fix.py', 'S2D תיקון F1: אין הודעה גם אחרי שלושה רבעים של החלון'),
    ('engine.py', 'queued=tg_configured(),note=nt_); OBW.set()', 'queued=tg_configured()); OBW.set() if not nt_ else OB.put(kind,t+nt_)', 'test_v011_s2d_fix.py', 'S2D תיקון G1: ההערה על התקציב מונעת איחוד בתיבת היציאה'),
    ('outbox.py', 'str(e.get(\'note\') or \'\') + (f"\\n(נשמר', '(f"\\n(נשמר', 'test_v011_s2d_fix.py', 'S2D תיקון G1: ההערה על התקציב לא נשלחת'),
    ('slo.py', "                    if r.get('sent') or kind is not None and r['kind'] != kind: continue", "                    if d < self._day(1) or r.get('sent') or kind is not None and r['kind'] != kind: continue", 'test_v011_s2d_fix.py', 'S2D תיקון H1: סיכום שלא נמסר נשכח'),
    ('engine.py', 'm_.on_ok=lambda: SLOX.delivered(day=d_); tg(m_)', 'SLOX.delivered(day=d_); tg(m_)', 'test_v011_s2d_fix.py', 'S2D תיקון H1: שורה יוצאת מהסיכום כשההודעה נכנסת לתור, לפני שנמסרה'),
    ('slo.py', 'DIGEST_DAYS = 14', 'DIGEST_DAYS = 3', 'test_v011_s2d_fix.py', 'S2D תיקון H1: השורות נשמרות פחות מ-14 ימים'),
    ('drills.py', "STATE = re.compile(r'state\\.json(\\.[12])?')", "STATE = re.compile(r'state\\.json')", 'test_v011_s2d_fix.py', 'S2D תיקון I1: התרגיל לא קורא את העותקים הישנים'),
    ('drills.py', "p[1].startswith(('live', 'margin_')) and STATE", "p[1].startswith('live') and STATE", 'test_v011_s2d_fix.py', "S2D תיקון I1: התרגיל לא קורא את חשבון המרג'ין"),
    ('drills.py', '        leftovers(tmp_root); path = path or newest(home)', '        path = path or newest(home)', 'test_v011_s2d_fix.py', 'S2D תיקון J1: תיקיות של תרגילים קודמים נשארות'),
    ('drills.py', 'or now - os.path.getmtime(p) < age: continue', 'or False: continue', 'test_v011_s2d_fix.py', 'S2D תיקון J1: תרגיל מוחק תיקייה של תרגיל שרץ עכשיו'),
    ('drills.py', '        if own: shutil.rmtree(own, ignore_errors=True)\n', '        pass\n', 'test_v011_s2d_fix.py', 'S2D תיקון J1: תרגיל שנחתך בזמן משאיר תיקייה'),
    ('drills.py', 'else RETRY_S if len(streak(home)) < FAILS else WEEK_S)', 'else RETRY_S)', 'test_v011_s2d_fix.py', 'S2D תיקון J1: אחרי שלושה כישלונות עדיין מנסים כל יום'),
    ('engine.py', "    if n_==DRL.FAILS: alert('drill',", "    if n_>=DRL.FAILS: alert('drill',", 'test_v011_s2d_fix.py', 'S2D תיקון J1: כל כישלון אחרי השלישי מצלצל'),
    ('guardian.py', "if k in PL.ENFORCE and isinstance(x, dict) and 'v' in x}", "if k in ('security',) and isinstance(x, dict) and 'v' in x}", 'test_v011_s2d_fix.py', 'S2D תיקון K1: השומר לא רואה את המתגים שנקבעו בדף, חוץ מאחד'),
    ('guardian.py', "self._set_bad = True; self._rec(ev='enforce_set_unreadable'", "self._rec(ev='enforce_set_unreadable'", 'test_v011_s2d_fix.py', 'S2D תיקון K1: קובץ מתגים פגום נרשם בכל קריאה'),
    ('guardian.py', 'c = self._conf(); text = self._clean(text, c); ok = False', 'c = self._conf(); ok = False', 'test_v011_s2d_fix.py', 'S2D תיקון L1: הטקסט של השומר בלי ניקוי'),
    ('guardian.py', '        except Exception: return FIXED_TEXT\n', "        except Exception: return ''\n", 'test_v011_s2d_fix.py', 'S2D תיקון L1: כשהמנקה לא נטען ההודעה הקריטית לא יוצאת'),
    ('security.py', 'return BACK_S if not t else min(BACK_S, max(0., now - t) + OVERLAP_S)', 'return 3600.', 'test_v011_s2d_fix.py', 'S2D תיקון M1: אחרי הפסקה נקראת רק השעה האחרונה של הפקודות'),
    ('security.py', "        elif b: self.st = b; self.bad = 'bak'\n", '', 'test_v011_s2d_fix.py', 'S2D תיקון M1: קובץ זיכרון פגום: רשימה חדשה במקום העותק הטוב האחרון'),
    ('security.py', "        if self.bad == 'bak' or self.bad and first:", '        if False:', 'test_v011_s2d_fix.py', 'S2D תיקון M1: קובץ זיכרון פגום לא נאמר לבעלים'),
    ('security.py', "            if self._read(self.path): os.replace(self.path, self.path + '.bak')", '            pass', 'test_v011_s2d_fix.py', 'S2D תיקון M1: אין עותק של קובץ הזיכרון'),
    ('forward.py', "nl = b'' if f.read(1) == b'\\n' else b'\\n'", "nl = b''", 'test_v011_s2d_fix.py', 'S2D תיקון N1: שורה חדשה נדבקת לשורה שנחתכה'),
    ('forward.py', '        if not lost: return 0\n', '        return 0\n', 'test_v011_s2d_fix.py', 'S2D תיקון N1: ערך שהשורה שלו נחתכה לא נאסף שוב'),
    ('security.py', '    for a in uncovered: out.append(', '    for a in (): out.append(', 'test_v011_s2d_fix.py', "S2D תיקון O1: הטבלה לא אומרת שחשבון המרג'ין לא מכוסה"),
    ('scorecard.py', "    for x in (e.get('security') or [])[:8]:", '    for x in []:', 'test_v011_s2d_fix.py', 'S2D תיקון O1: בלי enforce.slo שורות האבטחה לא יוצאות בדוח היומי'),
    # V0.11 stage 2, batch S2D, the second fix round: each break must fail tests/test_v011_s2d_fix2.py
    ('privacy.py', "r'^(?:research|(?:api_)?(?:registry|swings|", "r'^(?:research|modules|api_modules|api_factory|(?:api_)?(?:registry|swings|", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 A: תצוגה שקוראת חשבון נחשבת ציבורית'),
    ('privacy.py', '        if view and VIEW_PUBLIC.match(v): return self.out(t, kind=k)\n', "        if view and not re.search(r'live|account|margin', v): return self.out(t, kind=k)\n", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 A: תצוגה חדשה לא נחשבת של החשבון'),
    ('engine.py', 'def frozen_view():', 'def frozen_view(_a=lambda: list(ACCTS.values())):\n    _a()', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 A: תצוגה ברשימה הציבורית קוראת חשבון'),
    ('privacy.py', '        bad = {w for w in set(SWEEP_X.findall(t)) if len(w) >= 5 and any(spelled(w) in f for f in F)}', '        bad = set()', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: המעבר האחרון לא מוצא דבר'),
    ('privacy.py', "                for q in (f'{a:.{d}f}', f[:i + 1 + d]):", "                for q in (f'{a:.{d}f}',):", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: המעבר האחרון מפספס מספר שהספרה האחרונה שלו נחתכה'),
    ('privacy.py', '        if n[0]: self.files[r] = self.files.get(r, 0) + n[0]\n', '', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: המעבר האחרון לא מדווח מה מצא'),
    ('privacy.py', '            w = SWEEP_X.sub(num, q); return q if w == q else \'"\' + MASK + \'"\'', '            return SWEEP_X.sub(num, q)', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: המעבר האחרון שובר קובץ JSON'),
    ('privacy.py', "r.split('/')[0] not in ('state', 'data', 'learn', 'record_sample'); F = (self.long, self.short) if own else (self.long,)", 'True; F = (self.long, self.short)', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: מספרי שוק בני 5 ספרות מוסתרים במקרה'),
    ('privacy.py', 'sw.add(g[::-1][:n]); sw.add(g[::-1][n:], old=True)', 'sw.add(g[::-1])', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: שורות ישנות של טבלה מחופשות גם ב-5 ספרות'),
    ('tools.py', "            if rel not in ('files_listing.json', 'code_sha256.json'): b = swept(sw, rel, b)\n", '', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: הייצוא בלי המעבר האחרון'),
    ('tools.py', "**({'sweep': dict(sw.report(), note=SWEEP_HE)} if sw is not None else {}),", '', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: הייצוא לא אומר מה המעבר האחרון מצא'),
    ('drills.py', "            man['sweep'] = sw.report()\n", '', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: העותק השבועי לא אומר מה המעבר האחרון מצא'),
    ('privacy.py', 't = sw.text(r, t) if sw is not None and t not in (REFUSED, MASK) else t', 't = t', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: העותק השבועי בלי המעבר האחרון'),
    ('unified.py', "        if sw is not None: import tools as TL; zz.writestr('SWEEP.json',", "        if False: import tools as TL; zz.writestr('SWEEP.json',", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: תמונת המערכת לא אומרת מה המעבר האחרון מצא'),
    ('engine.py', "    if PRV.n['swept']>n_: log('privacy sweep',rel_,PRV.n['swept']-n_)\n", '', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: דליפה שרק המעבר האחרון תפס לא נרשמת ביומן'),
    ('engine.py', "on=lambda: EN('privacy')!='off',books=_prv_books)", "on=lambda: EN('privacy')!='off')", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 C: המעבר האחרון לא מכיר את ספרי החשבון'),
    ('privacy.py', "PAPER = re.compile(r'^(?:v7|", "PAPER = re.compile(r'^(?:ctl\\w*|v7|", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 D: ctl נחשב שוב חשבון נייר'),
    ('privacy.py', '        return self.account(t, k, paper=mixed)', "        return self.account(t, k, paper=mixed or ('', 'sleeves', 'ctl.sl', 'accounts', 'main'))", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 D: שם של חשבון נייר פותח חריג בתוך החשבון האמיתי'),
    ('privacy.py', "        o = io.StringIO(); w = csv.writer(o, lineterminator='\\n', delimiter=sep)\n        for i, q in", "        sep = ','; o = io.StringIO(); w = csv.writer(o, lineterminator='\\n', delimiter=sep)\n        for i, q in", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 E: טבלה עם מפריד אחר נקראת כאילו הוא פסיק'),
    ('privacy.py', '        if len(h) < 2 or len(known) < .6 * len(h) or', '        if len(h) < 2 or', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 E: שורה ראשונה לא מוכרת נחשבת כותרת'),
    ('privacy.py', '            if len(q) > len(h): w.writerow([self.acct_text(x, amts) for x in self.acct_text(sep.join(q), amts).split(sep)]); continue\n', '', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 E: שורה עם יותר תאים מכותרות'),
    ('privacy.py', '        if self._is_price(v) and not self._bal(d, v):', "        if c in '-\\u05be' and c or self._is_price(v) and not self._bal(d, v):\n            if c and c in '-\\u05be': return True", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 F: סכום אחרי אות עברית ומקף יוצא'),
    ('privacy.py', "if '\\\\u' in t else t)); gone = []", 'if False else t)); gone = []', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 F: סכום אחרי אות עברית שכתובה כ-\\u05de יוצא'),
    ('privacy.py', '        if PCT_R.match(R): return True\n', '', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 F: אחוז במשפט מוסתר'),
    ('privacy.py', '        if cur or OF_CUR.match(t[e:e + 40]): return False', '        if cur: return False', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 F: החלק הראשון של "27 מתוך 130$" יוצא'),
    ('privacy.py', "AMOUNT_N = set('day_start lo_left used_hi win_used_hi'.split())", 'AMOUNT_N = set()', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 G: day_start נקרא כשעה'),
    ('privacy.py', "tax income money dd drawdown'.split())", "tax income money drawdown'.split())", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 G: ירידה בדולרים (dd) יוצאת'),
    ('privacy.py', "        if k == 'time': return can_be_time(key, a)\n", "        if k == 'time': return True\n", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 G: שם של זמן שומר כל מספר'),
    ('privacy.py', "'limit_usd' if stop and n == 'limit' else n", 'n', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 G: גבול הפסד בדולרים נקרא כמחיר'),
    ('livebot.py', 'fills=[], t=self.clock(), dd=dd, limit=round(lim, 4),', 'fills=[], t=self.clock(), dd=dd, reach_day=eq, limit=round(lim, 4),', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 G: שם חדש בספרי החשבון שאיש לא קרא'),
    ('security.py', "A['wait'][asset] = dict(W, eng=1); continue          # V0.11 S2D", "A['wait'].pop(asset, None); continue          # V0.11 S2D", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 H: מה שהשומר שתק עליו נשכח'),
    ('security.py', "            if W.get('eng') and not R and", '            if False and', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 H: השומר חוזר אחרי שעה על כל מה שהמנוע אמר'),
    ('security.py', '<= max(dust, 1e-9 * abs(_f(allow.get(k)))) for k in set(allow)', '< 1e99 for k in set(allow)', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 H: השומר מניח שהמנוע ראה גם תנועה שלא ראה'),
    ('security.py', "all(i in (E.get('orders') or []) for i in W.get('ids') or [])", 'True', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 H: פקודה שהמנוע לא ראה נחשבת כאילו נאמרה'),
    ('engine.py', 'local_fn=LBR.decide,tool_fn=ai_tool_out)', 'local_fn=LBR.decide,tool_fn=ai_tool)', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 I: כלי של מוח ה-AI שולח את סכומי החשבון'),
    ('privacy.py', "TOOL_PUBLIC = set('rule_test ", "TOOL_PUBLIC = set('factory rule_test ", 'test_v011_s2d_fix2.py', 'S2D תיקון 2 I: כלי שקורא חשבון נחשב ציבורי'),
    ('privacy.py', '|lab|eth|fill_audit|', '|lab|eth|execlearn|fill_audit|', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 I: שווי הפקודות של החשבון בקובץ של לימוד הביצוע'),
    ('engine.py', "        try: D_[k_]=_brief(clean_('dossier_'+k_,fn_()),n_)", '        try: D_[k_]=_brief(fn_(),n_)', 'test_v011_s2d_fix2.py', 'S2D תיקון 2 I: התיק של המפקח עם סכומי החשבון'),
    # V0.11 stage 2, the fix round after the third check of S2A and S2B (batch THIRD): each break must fail tests/test_v011_third.py
    ('livebot.py', "            elif sleeve != 'core' and mb is not None and mb == mb and self.safe('cap_all_sleeves', True):", '            elif False:', 'test_v011_third.py', 'S2B סבב 3 A1: קנייה של מסלול שאינו הליבה לא משאירה מקום לקניות אחרות מתחת לתקרה'),
    ('livebot.py', "        if sleeve == 'bid': ob += self._core_due(mid)\n", '', 'test_v011_third.py', 'S2B סבב 3 A5: קניית הטווח לוקחת את המקום שהליבה עוד צריכה'),
    ('livebot.py', "cf = sleeve == 'core' and chase is None and self.safe('cap_core_first', True)", 'cf = False', 'test_v011_third.py', 'S2B סבב 3 A5: הליבה מוקטנת בגלל קניית טווח שמחכה'),
    ('livebot.py', "                if rm_ is None or self._rest_btc(rec) * b['level'] <= rm_[0] + lim.min_usd(q['mid']): return", '                return', 'test_v011_third.py', 'S2B סבב 3 A5: קניית טווח שמחכה לא מפנה מקום כשהליבה לוקחת יעד גבוה יותר'),
    ('livebot.py', "                if rm_ is not None and qx_ * b['level'] > rm_[0] + .01: qx_ = lim.qty(rm_[0] / b['level'])\n", '', 'test_v011_third.py', 'S2B סבב 3 A8: קניית טווח שהבורסה ביטלה נשלחת שוב שלמה אחרי שהליבה לקחה את המקום'),
    ('livebot.py', '        if over <= lot: return\n        deep', '        return\n        deep', 'test_v011_third.py', 'S2B סבב 3 A6: תקרה שהורדת לא מקטינה קניות שכבר מחכות בבורסה'),
    ('livebot.py', "nr = self._cap_again(rec, 'bid', b['level'], b['expire'])", 'nr = None', 'test_v011_third.py', 'S2B סבב 3 A6: קניית טווח שהוקטנה בגלל התקרה לא נשלחת שוב בגודל שנשאר'),
    ('livebot.py', '        return (min(want, max(room, 0.) / px) - have) * px < lot', '        return False', 'test_v011_third.py', 'S2B סבב 3 A7: קנייה שהתקרה חתכה מבוטלת ונשלחת מחדש בכל תזוזה של המחיר'),
    ('livebot.py', "        rm_ = self._cap_room(q['mid'], 'harvest', skip={rec['cid']} if rec and not rec.get('final') else ()) if self.safe('cap_all_sleeves', True) else None", '        rm_ = None', 'test_v011_third.py', 'S2B סבב 3 A7: קניית הסולם לא נחתכת למה שהתקרה משאירה'),
    ('livebot.py', '            lv, price, qty = want[len(deep)]; rm_ = room_()', '            lv, price, qty = want[len(deep)]; rm_ = None', 'test_v011_third.py', 'S2B סבב 3 A7: קנייה עמוקה של הסולם לא נחתכת למה שהתקרה משאירה'),
    ('livebot.py', '                if not ok_(_f(amt[0])) or amt[1] is not None and not ok_(_f(amt[1])): return', '                if False: return', 'test_v011_third.py', 'S2B סבב 3 B1: תקרה מוגדרת בלי סכום נקראת כמו בלי תקרה'),
    ('livebot.py', "                if rk.get('money') is not None and str(rk['money']) != self._cap_money() or rk.get('acct') is not None and rk['acct'] != self.name:", '                if False:', 'test_v011_third.py', 'S2B סבב 3 B5: ההחלטה של כסף הנייר משמשת לכסף האמיתי'),
    ('livebot.py', "        return 'תקרת החשיפה מוגדרת ואין החלטה של רשות הסיכון' if self._cap_set_now() else None", '        return None', 'test_v011_third.py', 'S2B סבב 3 B1: תקרה בהגדרות בלי אף החלטה נקראת כמו בלי תקרה'),
    ('livebot.py', "not in ('liq', 'test', 'manual', 'drill') and (cw_ := self._cap_why()):", "not in ('liq', 'test', 'manual', 'drill') and (cw_ := None):", 'test_v011_third.py', 'S2B סבב 3 A8: קניית טווח נשלחת שוב כשהסכום של התקרה לא ידוע'),
    ('livebot.py', "            if self.safe('cap_unknown_waits', True): self.last_bal = None\n", '', 'test_v011_third.py', 'S2B סבב 3 B5: היתרה של הנייר נשארת אחרי המעבר לכסף אמיתי'),
    ('livebot.py', '        self.plan = dict(self.plan, risk=d); return True', '        return True', 'test_v011_third.py', 'S2B סבב 3 B2: התשובה של רשות הסיכון באמצע הנר לא נכנסת לתוכנית'),
    ('engine.py', '    b_.risk_fn=risk_ask; b_.cap_cfg=lambda: dict(', '    b_.cap_cfg=lambda: dict(', 'test_v011_third.py', 'S2B סבב 3 B7: המנוע לא נותן לחשבון לשאול את רשות הסיכון בתוך הצעד'),
    ('risk.py', "cycle_id=cycle_id, t=round(now), cap_set=cap_on, acct=r['name'], money=r.get('key'),\n", 'cycle_id=cycle_id, t=round(now), cap_set=cap_on,\n', 'test_v011_third.py', 'S2B סבב 3 B5: ההחלטה לא אומרת לאיזה כסף היא נעשתה'),
    ('livebot.py', "        return None if age is not None and age <= PL.param('cap.decision_max_s', self.cfg) else", '        return None if True else', 'test_v011_third.py', 'S2B סבב 3 B6: החלטה ישנה על התקרה עוברת את בדיקה 9'),
    ('livebot.py', "                c['cap_missing'] = self._cap_miss()", '                pass', 'test_v011_third.py', 'S2B סבב 3 B6: בדיקה 9 שותקת כשהסכום של התקרה חסר'),
    ('pretrade.py', "        if c.get('cap_missing') and kind != 'test': deny('exposure', 'G_SAFETY_INPUT', str(c['cap_missing'])[:120])\n        elif room", '        if False: pass\n        elif room', 'test_v011_third.py', 'S2B סבב 3 B6: gate.exposure לא נסגר כשהסכום של התקרה חסר'),
    ('pretrade.py', "        if c.get('cap_missing') and kind != 'test': deny('exposure', 'G_SAFETY_INPUT', str(c['cap_missing'])[:120], 'headroom')\n        elif", '        if False: pass\n        elif', 'test_v011_third.py', 'S2B סבב 3 B6: gate.headroom לא נסגר כשהסכום של התקרה חסר'),
    ('livebot.py', "                    b9_, o9_ = self._cap_base(C_, mid); c['cap_inflight_usd'] = float(C_['room']) - b9_ + o9_", '                    pass', 'test_v011_third.py', 'S2B סבב 3 C1: בדיקה 9 לא סופרת קנייה אבודה'),
    ('pretrade.py', "        elif c.get('ctx_error') or not isinstance(c.get('books'), dict):", '        elif False:', 'test_v011_third.py', 'S2B סבב 3 D1: יציאה נדחית כשההקשר של השער לא נבנה'),
    ('pretrade.py', "        if c.get('ctx_error') and any(k_ not in c for k_ in CTX_NEEDS.get(ck, ())): return False", '        if False: return False', 'test_v011_third.py', 'S2B סבב 3 D1: בדיקה שהקלט שלה לא נקרא דוחה קנייה בגלל שגיאה בהקשר'),
    ('livebot.py', "            try: self._block('gate_ctx',", "            try: False and self._block('gate_ctx',", 'test_v011_third.py', 'S2B סבב 3 D1: שגיאה בהקשר של השער לא נרשמת'),
    ('livebot.py', "            try: sm_ = self._en('gate.safety')\n", '            try: sm_ = m_\n', 'test_v011_third.py', 'S2B סבב 3 D3: שגיאה של השער עצמו נשפטת לפי מצב השער ולא לפי gate.safety'),
    ('control.html', '.filter(k=>g.eff[k].mode==m)', '.filter(k=>g.eff[k].mode==m&&!(g.na||{})[k])', 'test_v011_third.py', 'S2B סבב 3 E1: בדיקה בצל שהייתה פעם לא רלוונטית לא מופיעה בשורת השער'),
    ('control.html', "shut=g.mode&&g.mode!='off'?held('off'):[];", 'shut=[];', 'test_v011_third.py', 'S2B סבב 3 E1: בדיקות כבויות לא נאמרות בשורת השער'),
    ('engine.py', "e_=b_._eff('envelope','envelope') if b_ is not None and hasattr(b_,'_eff') else dict(", 'e_=dict(', 'test_v011_third.py', 'S2B סבב 3 E2: שורת האישורים אומרת "אוכפת" כשהשער בצל'),
    ('livebot.py', "min(hv_x, hv_b), max(C['cap'] - man_, kept_))", 'min(hv_x, hv_b), 1e18)', 'test_v011_third.py', 'S2B סבב 3 F1: החשיפה המוסברת עוברת את התקרה בחלק של הסולם'),
    ('guardian.py', "        ep_ = min((ep or 0.) * k, max(cap, (_num(c.get('kept_usd')) or 0.) * k)) +", '        ep_ = (ep or 0.) * k +', 'test_v011_third.py', 'S2B סבב 3 F2: השומר מקבל חשיפה מוסברת שעוברת את התקרה'),
    ('livebot.py', '            elif w > b and C is not None:\n', '            elif False:\n', 'test_v011_third.py', 'S2B סבב 3 F3: מגבלת המחזור מסבירה את החלק של היעד שמעל התקרה'),
    ('livebot.py', "                elif co_.get('day') == day_ and tg_ != co_['target']:", '                elif False:', 'test_v011_third.py', 'S2A סבב 3 G1: השומר מחזיק את הליבה ליעד שהשתנה באמצע היום'),
    ('livebot.py', "        if mode_ == 'on':\n            was_ = float(c['target']);", "        if False:\n            was_ = float(c['target']);", 'test_v011_third.py', 'S2A סבב 3 G2: enforce.late_target במצב on לא לוקח את היעד'),
    ('livebot.py', "        if mode_ == 'on':\n            was_ = float(c['target']);", "        if mode_ != 'off':\n            was_ = float(c['target']);", 'test_v011_third.py', 'S2A סבב 3 G2: enforce.late_target מוכר גם בצל'),
    ('livebot.py', "        if float(t) >= float(c['target']) - 1e-9:\n", '        if False:\n', 'test_v011_third.py', 'S2A סבב 3 G2: יעד גבוה יותר נלקח באמצע היום'),
    ('livebot.py', "(h_.get('held') or h_.get('released') or h_.get('error'))) or any(tw.get(k_) for k_ in ('ai', 'champion', 'one')): return False", "(h_.get('held') or h_.get('released') or h_.get('error'))): return False", 'test_v011_third.py', 'S2A סבב 3 G2: יעד שהאלוף שינה נלקח באמצע היום'),
    ('policy.py', "    'late_target': (('off', 'shadow', 'on'), 'shadow',", "    'late_target': (('off', 'shadow', 'on'), 'on',", 'test_v011_third.py', 'S2A סבב 3 G2: enforce.late_target יוצא במצב on'),
    ('livebot.py', "                if self.safe('cap_down_sells', True): self.st['core']['owner_down'] = True", '                pass', 'test_v011_third.py', 'S2B סבב 3 G4: הורדת התקרה בלי יעד בתוכנית לא מוכרת'),
    ('livebot.py', "        if own_ and want > c['btc'] - 1e-12: return ", '        if False: return ', 'test_v011_third.py', 'S2B סבב 3 G4: בלי יעד בתוכנית הליבה גם קונה'),
    ('livebot.py', "            down_ = bool(noplan_ and co_.get('pending')", "            down_ = bool(False and co_.get('pending')", 'test_v011_third.py', 'S2B סבב 3 G5: יציאה שהתקרה גרמה בלי יעד בתוכנית לא נשמרת בשומר'),
    ('livebot.py', "rec['piece'] = True; ch['ioc_tries'] = max(int(ch.get('ioc_tries') or 0) - 1, 0)", "rec['piece'] = True", 'test_v011_third.py', 'S2B סבב 3 G6: יציאה בחלקים נעצרת אחרי חמישה חלקים מלאים'),
    ('livebot.py', "and float(rec.get('filled') or 0.) >= .5 * float(rec.get('qty') or 0.) > 0:", 'and True:', 'test_v011_third.py', 'S2B סבב 3 G7: ניסיון מיידי שלא התמלא לא נספר ביציאה בחלקים'),
    ('livebot.py', "float(S_['btc']) - float(W['to']) <= lot * (1 + 1e-6): W.clear()", "float(S_['btc']) - float(W['to']) <= lot * (1 + 1e-6): pass", 'test_v011_third.py', 'S2A סבב 3 G8: יציאה חדשה ממשיכה את השעון של היציאה הקודמת'),
    ('livebot.py', '            new_ids = [c_ for c_ in new_ids if mine_(c_)]\n', '', 'test_v011_third.py', 'S2A סבב 3 G9: המילוי האחרון של היציאה הקודמת נחשב ניסיון ראשון של החדשה'),
    ('livebot.py', "            if ref_ is not None and ref_['src'] == 'plan': a_ =", '            if False: a_ =', 'test_v011_third.py', 'S2A סבב 3 G10: פער שהליבה לא סוחרת נאמר כיציאה שנעצרה'),
    ('livebot.py', "                elif not K_.get('told') and now - float(K_['t']) > MO.P['plan_s'] and ref_['ans'] != 'sell':", '                elif False:', 'test_v011_third.py', 'S2A סבב 3 G10: ליבה שלא מצליחה לחשב את עצמה לא נאמרת'),
    ('livebot.py', "            if short_ <= .01 and self.safe('no_min_flip', True) and ls_.get('side') and ls_['side'] != sd_ and self.clock() - float(ls_.get('t') or 0) < 3 * 86400: return 'no_flip', 0.\n", '', 'test_v011_third.py', 'S2A סבב 3 G11: התשובה שהשומר מצפה לה בלי כלל האי-היפוך של הליבה'),
    ('livebot.py', '            if (ns_ or ow_) and gl_ > 0 and not few_(max(fb_ - mu_, 0.) + own_ + gl_):', '            if False:', 'test_v011_third.py', 'S2A סבב 3 G12: ביטקוין שכלוא בפקודה אבודה נאמר "אין ביטקוין פנוי" והבעלים לא נקרא'),
    ('engine.py', '        al_=set(phone_allow()); same_=', "        al_=set(phone_allow()) if str(conf.get('telegram_token'))==str(token) and EN('phone')!='off' else set(); same_=", 'test_v011_third.py', 'S2A סבב 3 H1: עם טוקן חדש או enforce.phone כבוי נלקח הצ׳אט של מי שכתב אחרון'),
    ('venuewatch.py', '        if o_ and n_:\n', '        if len(o_) == 1 and len(n_) == 1: pairs.append((o_[0], n_[0]))\n        elif o_ and n_:\n', 'test_v011_third.py', 'S2B סבב 3 I1: מסמך שהוסר ומסמך שנוסף נאמרים כעדכון של מסמך אחד'),
    ('venuewatch.py', '        if o_ and n_:\n', '        if len(O) == 1 and len(N) == 1 and o_ and n_: pairs.append((o_[0], n_[0]))\n        elif o_ and n_:\n', 'test_v011_third.py', 'S2B סבב 4 I1: מסמך יחיד בכותרת שגם המשפט הראשון שלו וגם התאריך השתנו נאמר כעדכון מתאריך לתאריך'),
    ('venuewatch.py', "if x.get('was') == x.get('now') == 1", 'if False', 'test_v011_third.py', 'S2B סבב 4 I1: על מסמך יחיד בכותרת נאמר "אחד המסמכים"'),
    ('livebot.py', "ch['ioc_max'] = int(ch.get('ioc_n') or 0) + max(", "if not ch.get('ioc_max'): ch['ioc_max'] = max(", 'test_v011_third.py', 'S2B סבב 4 G13: תקרת הפקודות המיידיות של יציאה בחלקים נספרת פעם אחת, ומילוי חלקי או תקרת פקודה שירדה עוצרים את היציאה'),
    ('livebot.py', "int(ch_.get('ioc_ok') or 0) + self._chase_slices(dict(ch_,", 'self._chase_slices(dict(ch_,', 'test_v011_third.py', 'S2A סבב 4 G13: שומר היציאות רושם "יותר ניסיונות מהקצב" על יציאה בחלקים שמתקדמת'),
    ('aisuper.py', 'a small account: its value now is capital.equity in the dossier;', 'an account;', 'test_v011_third.py', 'סבב 4 K1: המפקח לא יודע היכן גודל החשבון של עכשיו'),
    ('engine.py', "return dict(c_,**{k_:v_[k_] for k_ in ('equity','cliff','good') if k_ in v_})", 'return c_', 'test_v011_third.py', 'סבב 4 K1: גודל החשבון לא נמצא בתיק של המפקח'),
    ('venuewatch.py', "            if ok and (len(Ot) == len(Nt) == 1 or all(x.get('date') == y.get('date') for x, y in p)):", '            if ok:', 'test_v011_third.py', 'S2B סבב 3 I1: תאריך חדש נאמר על מסמך שיש לו מסמך זהה בכותרת ובמשפט הראשון'),
    ('livebot.py', 'V006_SAFE.update(cap_all_sleeves=(True,', 'V006_SAFE.update(cap_all_sleeves=(False,', 'test_v011_third.py', 'S2B סבב 3 J1: cap_all_sleeves יוצא כבוי'),
    # V0.11 stage 2, batch S2E (task 60): the modules between real money and shadow, the twins, the proposals
    ('proposals.py', "    t += f\"הורדות סיכון שלהן {say.get(lower, say['off'])}", "    t += f\"הורדות סיכון שלהן {say['on']}", 'test_v011_s2e.py', 'S2E: הדף אומר ששום דבר לא קורה לבד כשהלולאה עדיין משהה'),
    ('tools.py', "if x not in ('mirror', 'counter')]", 'if x]', 'test_v011_s2e.py', 'S2E: עותק הספרים של התאום נכנס לקובץ הייצוא'),
    ('authority.py', "                        if r1.get('code') == 'demote_wait':", '                        if False:', 'test_v011_s2e.py', 'S2E: הסמכות מדווחת הצעה שממתינה ככישלון, בכל מעבר'),
    ('privacy.py', '  | state/(?:lab|swings|forecasts|', '  | state/(?:twins|lab|swings|forecasts|', 'test_v011_s2e.py', 'S2E: הסכומים של עותק הספרים של התאום בקובץ הייצוא'),
    ('loop.py', "            if r.get('code') == 'raise_wait': act('ladder_hold',", "            if False: act('ladder_hold',", 'test_v011_s2e.py', 'S2E: הסולם מדווח הצעה שממתינה ככישלון'),
    ('livebot.py', "        if self.mod_off('core'): return 0.\n        if self.st.get('core_mode', 'v7') != 'conservative': return 1.", "        if self.st.get('core_mode', 'v7') != 'conservative': return 1.", 'test_v011_s2e.py', 'S2E: הליבה בצל לא נמכרת'),
    ('livebot.py', "        if any(h.get('kind') in HALT_BLOCK for h in self._hard()): return 'המסחר", "        if False: return 'המסחר", 'test_v011_s2e.py', 'S2E: מסלול חוזר לכסף אמיתי בחשבון עצור'),
    ('livebot.py', '                try: self.twin_feed(self, q)\n', '                self.twin_feed(self, q)\n                try: pass\n', 'test_v011_s2e.py', 'S2E: תקלה בתאום מפילה את הצעד של החשבון האמיתי'),
    ('proposals.py', "        elif y.get('alarm') and v == 'pass':", "        elif y.get('alarm'):", 'test_v011_s2e.py', 'S2E: הצעת קידום לפי תאום שלא הוכח נאמן'),
    ('twins.py', 'out.append(dict(series=i + 1, ', 'out.append(dict(series=n, ', 'test_v011_s2e.py', 'S2E: שם החשבון בקובץ שמותר לפרסם'),
    ('twins.py', '    def _block(self, *a, **k): return None', '    pass', 'test_v011_s2e.py', 'S2E: רישומי התאום נכתבים ליומן'),
    ('livebot.py', "        if sleeve and self.mod_off(sleeve): return ('module_shadow', MOD_WHY)", "        if False: return ('module_shadow', MOD_WHY)", 'test_v011_s2e.py', 'S2E: שער הכניסה לא יודע על מסלול בצל'),
    ('livebot.py', "        if side == 'buy' and self.mod_off(sleeve):\n", '        if False:\n', 'test_v011_s2e.py', 'S2E: קנייה של מסלול בצל עוברת את _place'),
    ('livebot.py', "        if self.mod_off('lab'): tgt = 0.", '        if False: tgt = 0.', 'test_v011_s2e.py', 'S2E: המעבדה בצל ממשיכה להחזיק'),
    ('livebot.py', "        if self.mod_off('harvest'): no = MOD_WHY; nc = 'module_shadow'", "        if False: no = MOD_WHY; nc = 'module_shadow'", 'test_v011_s2e.py', 'S2E: הקציר בצל ממשיך להניח קניות'),
    ('livebot.py', "        if self._mod('harvest').get('state') == 'shadow': return 'mod'\n", '', 'test_v011_s2e.py', 'S2E: הכסף של קציר שהועבר לצל לא נשמר בצד'),
    ('livebot.py', "        return 'on' if self._en('hv_move_cash') == 'on' else 'held' if", "        return 'held' if", 'test_v011_s2e.py', 'S2E: hv_move_cash על on לא שומר את הכסף'),
    ('livebot.py', '            if (o or ch) and not self._mod_orders(s): continue', '            if (o or ch): continue', 'test_v011_s2e.py', 'S2E: ביטול שהבורסה לא ענתה עליו לא נשלח שוב'),
    ('livebot.py', "self._mod_set(s, t, d.get('why') or 'העברת לצל')\n            if w_:", "0\n            if False:", 'test_v011_s2e.py', 'S2E: אחרי שחזור מצב ישן המסלול חוזר לקנות'),
    ('livebot.py', "room = float(x.get('cap') or 0.) - float(x.get('used') or 0.); free = min(self.hv_reserved(booked=True), room)", 'room = 1e9; free = min(self.hv_reserved(booked=True), room)', 'test_v011_s2e.py', 'S2E: השחרור מעביר יותר ממה שאושר'),
    ('livebot.py', "                    if self.mod_off('harvest'): return dict(ok=False, code='module_shadow'", "                    if False: return dict(ok=False, code='module_shadow'", 'test_v011_s2e.py', 'S2E: הלולאה מחזירה לכסף אמיתי קציר שהועבר לצל'),
    ('livebot.py', "        if budget is None or not self.mod_off('harvest') or not R or self._hv_new_ladder(h): return None", '        return None', 'test_v011_s2e.py', 'S2E: החזרת הקציר עם תקציב קטן מעבירה את ההפרש לליבה'),
    ('livebot.py', "        m = self._en('raise_by_owner')\n        if m != 'on':", "        m = self._en('raise_by_owner')\n        if True:", 'test_v011_s2e.py', 'S2E: הסולם מעלה את הקציר לבד גם כשהעלאה היא הצעה'),
    ('livebot.py', "        if m == 'off': return self.set_harvest('paused')\n", "        if m != 'shadow': return self.set_harvest('paused')\n", 'test_v011_s2e.py', 'S2E: ההשהיה האוטומטית מתבצעת גם כשהיא הצעה'),
    ('livebot.py', "                if to == 'shadow' and stream in MODULES: r = self.module_shadow(", '                if False: r = self.module_shadow(', 'test_v011_s2e.py', 'S2E: אישור הורדה מהרשימה מעביר את כסף הקציר לליבה'),
    ('engine.py', "        return gov_request('module:'+s_+':'+n_,", "        return b_.module_real(s_) or gov_request('module:'+s_+':'+n_,", 'test_v011_s2e.py', 'S2E: חזרה לכסף אמיתי בלי 24 שעות'),
    ('engine.py', "        return gov_request('hv_release:'+n_,", "        return b_.hv_move_release(u_) or gov_request('hv_release:'+n_,", 'test_v011_s2e.py', 'S2E: שחרור הכסף של הקציר בלי 24 שעות'),
    ('engine.py', "        for k_ in [f'module:{s_}:{n_}']+(", '        for k_ in []+(', 'test_v011_s2e.py', 'S2E: בקשה שממתינה נשארת אחרי העברה לצל'),
    ('engine.py', "str(k_).startswith(('sleeve:','route:','module:','hv_release:','raise:'))", "str(k_).startswith(('sleeve:','route:'))", 'test_v011_s2e.py', 'S2E: עצירה כללית לא מבטלת חזרה לכסף אמיתי שממתינה'),
    ('engine.py', "    if sc_=='enforce' and k_ in POL.ENFORCE_WAITS and gov_delay_on():", '    if False:', 'test_v011_s2e.py', 'S2E: demote_by_owner נדלק בלי 24 שעות'),
    ('twins.py', '        if A: self.m.anchor(s, mods=A)\n', '', 'test_v011_s2e.py', 'S2E: התאום לא מיושר אחרי פעולה שלך'),
    ('twins.py', '        elif self.ask or self.m is None or (dt is not None and dt > lim) or', '        elif self.ask or self.m is None or', 'test_v011_s2e.py', 'S2E: הפסקה במחירים נספרת כתוצאה'),
    ('twins.py', "P.get('budget') == s['set'] and ", '', 'test_v011_s2e.py', 'S2E: שינוי תקציב בזמן שהתאום נפל לא מיישר אותו'),
    ('twins.py', "if ok(first) and ok(last) else 'fail'", "if ok(first) else 'fail'", 'test_v011_s2e.py', 'S2E: תאום שהפסיק להיות נאמן נשאר "עבר"'),
    ('twins.py', "if x.get('fills', 0) >= param('dense_fills')}", '}', 'test_v011_s2e.py', 'S2E: כיול מהמילויים של המסלול גם כשהם מעטים'),
    ('twins.py', "if isinstance(audit, dict) and _f(audit.get('filled')) >= param('dense_fills') else None", 'if isinstance(audit, dict) else None', 'test_v011_s2e.py', 'S2E: כיול ממודל המילויים גם כשהוא דליל'),
    ('proposals.py', 'G1_FALSE = .148', 'G1_FALSE = .05', 'test_v011_s2e.py', 'S2E: הצעת G1 מציגה שיעור טעות שגוי'),
    ('engine.py', 'AUTH.mode_fn=EN; AUTH.note_fn=lambda *a: auto_note(*a)', 'AUTH.note_fn=lambda *a: auto_note(*a)', 'test_v011_s2e.py', 'S2E: אחרי הפעלה מחדש הסמכות לא מכירה את המתגים עד הריצה היומית'),
    ('livebot.py', "        if op == 'mod_real' and s == 'harvest':\n", '        if False:\n', 'test_v011_s2e.py', 'S2E: שחזור מגיבוי ישן מוחק את ההעברה של הקציר ומשאיר אותו מושהה: הכסף שלו עובר לליבה'),
    ('livebot.py', "            if w_:\n                self._mod_set(s, t, 'חזרה לכסף אמיתי שלא שוחזרה')", "            if False:\n                self._mod_set(s, t, 'חזרה לכסף אמיתי שלא שוחזרה')", 'test_v011_s2e.py', 'S2E: קציר שאי אפשר לשחזר בוודאות חוזר לקנות בכסף אמיתי'),
    ('livebot.py', "            if s == 'core': self.st['core'].update(pending=True); self.st['core'].pop('owner_down', None)          # as module_real", "            if s == 'core': self.st['core'].update(pending=True)", 'test_v011_s2e.py', 'S2E: בשחזור, הליבה שחזרה לכסף אמיתי נשארת עם פקודת היציאה של ההעברה לצל'),
    ('livebot.py', '            R.update(cash=max(c_, 0.), budget_in=b)\n', '', 'test_v011_s2e.py', 'S2E: השחזור מחזיר את הקציר עם תקציב אחר מזה שאושר'),
    ('livebot.py', "            if m_ and not self._mod('harvest'):\n", '            if False:\n', 'test_v011_s2e.py', 'S2E: חזרה לכסף אמיתי שבוטלה באמצע חוזרת אחרי שחזור'),
    ('livebot.py', '            if abs(gap) < band and short_ <= .01 and not mo_:', '            if abs(gap) < band and short_ <= .01:', 'test_v011_s2e.py', 'S2E: ליבה קטנה בצל לא נמכרת אף פעם (הרצועה של V7)'),
    ('livebot.py', "        if (not mo_[2]) if mo_ else abs(delta) * q['mid']", "        if abs(delta) * q['mid']", 'test_v011_s2e.py', 'S2E: שארית של כלל המעבדה בצל לא נמכרת'),
    ('livebot.py', "            if u < .01:\n                x.pop('dust', None)", "            if u < 50.:\n                x.pop('dust', None)", 'test_v011_s2e.py', 'S2E: הדף אומר שהמסלול יצא לגמרי כשנשארה בו שארית שאי אפשר למכור'),
    ('livebot.py', "== 'on' else 'held' if (self.st.get('harvest') or {}).get('held') else None", "== 'on' else None", 'test_v011_s2e.py', 'S2E: הכסף שכבר נשמר בצד עובר לליבה כשהמתג hv_move_cash יורד מ-on'),
    ('livebot.py', "        if not answer and not self.safe('module_moves', True):", "        if not self.safe('module_moves', True):", 'test_v011_s2e.py', 'S2E: אישור של הורדת סיכון נדחה כשהכפתורים כבויים'),
    ('livebot.py', "        return 'התאום שלו ממשיך על הנייר. ' if self._en('twins') != 'off' else", "        return 'התאום שלו ממשיך על הנייר. ' if True else", 'test_v011_s2e.py', 'S2E: הדף מבטיח תאום על הנייר כשהתאומים כבויים'),
    ('livebot.py', "            if m not in ('real', 'paused'): return dict(ok=False, state=m, error=", "            if m not in ('real', 'paused') or self.venue is None: return dict(ok=False, state=m, error=", 'test_v011_s2e.py', 'S2E: אי אפשר להעביר לצל כשאין חיבור לבורסה'),
    ('livebot.py', "            if (w_ := self._mod_wait_say(s)): say += ' ' + w_\n", '', 'test_v011_s2e.py', 'S2E: הדף לא אומר שהפקודות עוד מחכות לביטול בבורסה'),
    ('authority.py', "        if m == 'on':\n            if d != 'lower' and self.A.get('frozen'): return []", "        if False:\n            if d != 'lower' and self.A.get('frozen'): return []", 'test_v011_s2e.py', 'S2E: הסמכות משנה כסף אמיתי לבד גם כשהמתגים על on'),
    ('authority.py', "            if d != 'lower' and self.A.get('frozen'): return []", '            if False: return []', 'test_v011_s2e.py', 'S2E: סמכות קפואה מציעה להעלות סיכון'),
    ('authority.py', "acts += self._auto('cons_off', 'raise',", "acts += self._auto('cons_off', 'lower',", 'test_v011_s2e.py', 'S2E: החזרה מ-V8 ל-V7 נחשבת הורדת סיכון וחלה מיד'),
    ('authority.py', "float(a) > float(v) + 1e-9 else 'raise'", "float(a) > float(v) + 1e-9 else 'lower'", 'test_v011_s2e.py', 'S2E: סיום מעקב שמעלה את החשיפה נחשב הורדת סיכון'),
    ('authority.py', "self._auto('hv_variant', 'raise' if w_ else 'lower',", "self._auto('hv_variant', 'lower',", 'test_v011_s2e.py', 'S2E: החלפת השער של הקציר נחשבת הורדת סיכון'),
    ('authority.py', "            why = self._holds(kind, a, {f for f, v in vv.items() if v.get('verdict') == 'מועמד לקידום'}, day)\n", '            why = None\n', 'test_v011_s2e.py', 'S2E: אישור של הסמכות לא נבדק שוב אחרי 24 השעות'),
    ('authority.py', 'x is not None and self._age(day, x) < REJECT_DAYS', 'False', 'test_v011_s2e.py', 'S2E: הצעה שדחית חוזרת למחרת'),
    ('authority.py', "        if self._mode('raise') != 'on' or a is None or float(a)", '        if True or float(a)', 'test_v011_s2e.py', 'S2E: ההקפאה של הסמכות מעלה את הליבה לבד מהיעד הנמוך של האלוף'),
    ('authority.py', "                        if self._mode('raise') == 'on': self._cash_ask(n, b, cut, props); cut = 0.", '                        if False: cut = 0.', 'test_v011_s2e.py', 'S2E: הסמכות מעבירה את הכסף של הקציר לליבה לבד גם כשהמתג על on'),
    ('authority.py', "        return bool(self.lim.get('expand_auto')) and self._mode('raise') != 'on'", "        return bool(self.lim.get('expand_auto'))", 'test_v011_s2e.py', 'S2E: עם expand_auto הליבה מתחילה לעקוב אחרי אלוף לבד גם כשהמתג על on'),
    ('authority.py', "        hv_t = t_of(vv.get('hv_shadow'))\n        for n, b in", "        hv_t = t_of(vv.get('hv_shadow'))\n        if (routes or {}).get('margin'): routes['margin'](1)\n        for n, b in", 'test_v011_s2e.py', 'S2E: פעולה אוטומטית חדשה בכסף אמיתי שלא רשומה בטבלה'),
    ('lessons.py', "        return m != 'on'\n", '        return True\n', 'test_v011_s2e.py', 'S2E: לקח מהדק נכנס לתוקף לבד גם כש-demote_by_owner על on'),
    ('loop.py', "        if v != 'מועמד לקידום': return f'פסק הדין של הלולאה עכשיו", "        if False: return f'פסק הדין של הלולאה עכשיו", 'test_v011_s2e.py', 'S2E: העלאה של הסולם שהסיבה שלה נגמרה עדיין ניתנת לאישור'),
    ('engine.py', "    if e_: return dict(ok=False,code='reason',", "    if False: return dict(ok=False,code='reason',", 'test_v011_s2e.py', 'S2E: העלאה של הסולם חלה אחרי 24 שעות בלי בדיקה חוזרת'),
    ('engine.py', "    if m_=='on':\n        o_=LOOP.st.get('ai_off') or {}", "    if False:\n        o_=LOOP.st.get('ai_off') or {}", 'test_v011_s2e.py', 'S2E: הסמכות של מוח ה-AI נגמרת לבד גם כשהמתג על on'),
    ('engine.py', "float(h_[-1][1])>float(v7_)+1e-9 else 'raise'", "float(h_[-1][1])>float(v7_)+1e-9 else 'lower'", 'test_v011_s2e.py', 'S2E: סיום סמכות AI שמעלה את החשיפה חל מיד'),
    ('engine.py', "        if m_: out_.append(dict(family=f_,he=v_.get('label') or f_,", "        if m_==PRP.NO_ROUTE: out_.append(dict(family=f_,he=v_.get('label') or f_,", 'test_v011_s2e.py', 'S2E: מועמד שהדרך שלו לכסף אמיתי כבויה לא מופיע ברשימה'),
    ('engine.py', 'lpause=loop_pause_row(b_,md_)', 'lpause=None', 'test_v011_s2e.py', 'S2E: פסק דין להשהות את הקציר לא מופיע ברשימה כשהמעטפת כבויה'),
    ('engine.py', "    if P_.get('dir')=='lower' or not gov_delay_on():", '    if not gov_delay_on():', 'test_v011_s2e.py', 'S2E: הורדת סיכון של הסמכות שאישרת מחכה 24 שעות'),
    ('engine.py', "    if (args or {}).get('dir')=='raise' and b_ is not None", '    if False and b_ is not None', 'test_v011_s2e.py', 'S2E: העלאה של הסמכות חלה בחשבון עצור'),
    ('engine.py', "if (str(k_).startswith('authority:') or k_=='ai_off') and acct in (None,'main')]", 'if False]', 'test_v011_s2e.py', 'S2E: עצירה כללית לא מבטלת העלאה של הסמכות שממתינה'),
    ('engine.py', "    if k_!='hv_move_cash' or EN(k_)!='on' or new_=='on': return ''\n", "    return ''\n", 'test_v011_s2e.py', 'S2E: הבקשה לכבות את hv_move_cash לא אומרת כמה כסף יעבור'),
    ('proposals.py', "        lo = p.get('dir') == 'lower'", '        lo = False', 'test_v011_s2e.py', 'S2E: הורדת סיכון של הסמכות מוצגת כקידום'),
    ('proposals.py', "    if x and x.get('state') == 'waiting' and x.get('gone'):", '    if False:', 'test_v011_s2e.py', 'S2E: לסולם שהסיבה שלו נגמרה יש כפתור אישור'),
    ('policy.py', "'hv_move_cash', 'raise_by_owner'}", '}', 'test_v011_s2e.py', 'S2E: יציאה מ-on של hv_move_cash ושל raise_by_owner בלי 24 שעות'),
    ('policy.py', "    'raise_by_owner': (('off', 'shadow', 'on'), 'on', True,", "    'raise_by_owner': (('off', 'shadow', 'on'), 'shadow', True,", 'test_v011_s2e.py', 'S2E: raise_by_owner יוצא בצל במקום ב-on'),
    ('livebot.py', 'return d if g is None else min(d, max(.05, g))', 'return d if g is None else max(.05, g)', 'test_v011_s2f.py', 'S2F: החוגה מעלה את החשיפה מעל זו שקבעת'),
    ('livebot.py', "        if self._en('glide') != 'on': return d\n", "        if self._en('glide') == 'off': return d\n", 'test_v011_s2f.py', 'S2F: הצל של החוגה משנה פקודות'),
    ('livebot.py', "        if why is None and (G.get('day') != day or g0 is None or (m0 is not None and m < m0 - 1e-9)):", '        if why is None:', 'test_v011_s2f.py', 'S2F: החוגה מחושבת בכל צעד ולא פעם ביום'),
    ('livebot.py', "            if G.get('day') == day and g0 is not None: g = min(g, g0)          # (a plan raised inside the day waits for the next decision)\n", '', 'test_v011_s2f.py', 'S2F: שווי שירד באמצע היום מעלה את החוגה כשהתוכנית יורדת'),
    ('livebot.py', "        if mode == 'on' and now < own - 1e-9 and (first or (same and was is not None and now < was - 1e-9)):", '        if False:', 'test_v011_s2f.py', 'S2F: ההפעלה של החוגה לא מוכרת את ההפרש מיד'),
    ('livebot.py', "        why = 'no_plan' if m is None else 'no_equity' if g is None else 'no_day' if day is None else None\n", "        why = 'no_plan' if m is None else 'no_equity' if g is None else 'no_day' if day is None else None\n        if why: G.pop('g', None)\n", 'test_v011_s2f.py', 'S2F: תוכנית שלא נקראת מחזירה את החשיפה למעלה'),
    ('livebot.py', "G = self.st.get('glide'); g = _f(G.get('g')) if isinstance(G, dict) else None; return d", "G = self.st.get('glide') or {}; g = _f(G.get('g')); return d", 'test_v011_s2f.py', 'S2F: רשומה פגומה של החוגה מפילה את חישוב הגודל'),
    ('livebot.py', "        except Exception: self.log('live glide', traceback.format_exc()[-300:])\n", '        except ZeroDivisionError: raise\n', 'test_v011_s2f.py', 'S2F: שגיאה בחוגה עוצרת את הליבה'),
    ('livebot.py', '            k_ = self.dial_own()                               # (S2F', '            k_ = self.dial()                               # (S2F', 'test_v011_s2f.py', 'S2F: קווי הציפייה זזים עם החוגה'),
    ('livebot.py', 'risk=dict(dial=self.dial_own(), max_equity_usd=', 'risk=dict(dial=self.dial(), max_equity_usd=', 'test_v011_s2f.py', 'S2F: שמירת הדף הופכת את החוגה לחשיפה הקבועה שלך'),
    ('goalcards.py', 'GLIDE_DIAL = .75 ', 'GLIDE_DIAL = .85 ', 'test_v011_s2f.py', 'S2F: חוגה אחרת מזו שנבדקה'),
    ('goalcards.py', 'NOT_YET if v is None and usd is None else v', "'0' if v is None and usd is None else v", 'test_v011_s2f.py', 'S2F: נתון חסר מוצג כמספר'),
    ('goalcards.py', "def _r(he, v, note=None): return dict(he=he, value=v, src='research', note=note)", "def _r(he, v, note=None): return dict(he=he, value=v, src='own', note=note)", 'test_v011_s2f.py', 'S2F: מספר של המחקר מסומן כשלך'),
    ('goalcards.py', "'50': (9.3, 34.2, 59.3), '65': (.7, 6.5, 15.1)}, '0.75'", "'50': (9.3, 24.2, 59.3), '65': (.7, 6.5, 15.1)}, '0.75'", 'test_v011_s2f.py', 'S2F: מספר של המחקר שונה מהקובץ שלו'),
    ('goalcards.py', "'לא נקבע', 'נקבע בדף הכללים.", "'ישראל', 'נקבע בדף הכללים.", 'test_v011_s2f.py', 'S2F: הכרטיס לרואה החשבון מנחש מדינה'),
    ('policy.py', "ENFORCE_CUTS_ON = {'glide', ", 'ENFORCE_CUTS_ON = {', 'test_v011_s2f.py', 'S2F: יציאה מהחוגה בלי 24 שעות'),
    ('policy.py', "float(MODES.index(v) != 2) if r == 'modecut'", "float(2 - MODES.index(v)) if r == 'modecut'", 'test_v011_s2f.py', 'S2F: מעבר בין כבוי לצל ממתין כאילו הוא מגדיל סיכון'),
    ('engine.py', "        if m0_ is None: return dict(ok=False,code='no_plan'", "        if False: return dict(ok=False,code='no_plan'", 'test_v011_s2f.py', 'S2F: החוגה נדלקת בלי תוכנית הפקדות'),
    ('engine.py', "    if agg_ and (ES('rules_gov',True) or (sc_=='enforce' and k_ in POL.ENFORCE_WAITS)) and gov_delay_on():", "    if agg_ and ES('rules_gov',True) and gov_delay_on():", 'test_v011_s2f.py', 'S2F: כשהממשל של דף הכללים כבוי, היציאה מהחוגה מיידית'),
    ('engine.py', "    if EN('glide')=='on' and up_ and gov_delay_on():", '    if False:', 'test_v011_s2f.py', 'S2F: תוכנית גבוהה יותר חלה בלי 24 שעות'),
    ('engine.py', "gov_cancel('glide:plan','שמרת תוכנית הפקדות חדשה אחרי הבקשה'); r_['cancelled']=True", "r_['cancelled']=True", 'test_v011_s2f.py', 'S2F: העלאה שממתינה נשארת אחרי שהקטנת'),
    ('engine.py', 'dict(monthly_deposit=round(v_,2)),over=ov_)', 'dict(monthly_deposit=round(v_,2)))', 'test_v011_s2f.py', 'S2F: המספר האחרון שכתבת לא מחליף את זה שממתין'),
    ('engine.py', "r_=gov_request('glide:plan','חוגת הגלישה: תוכנית הפקדות גבוהה יותר (חשיפה גבוהה יותר)',", "r_=gov_request('glide:plan',f'חוגת הגלישה: תוכנית הפקדות גבוהה יותר ({v_}$)',", 'test_v011_s2f.py', 'S2F: סכום ההפקדה נכנס להודעה וליומן'),
    ('engine.py', "    except Exception as e_: print('glide plan:',type(e_).__name__); return None\n", "    except Exception as e_: return float(conf.get('monthly_deposit') or 0) or None\n", 'test_v011_s2f.py', 'S2F: קובץ תוכנית פגום מוחלף במספר אחר'),
    ('engine.py', "    if name=='main': c['glide_monthly']=glide_plan()", "    c['glide_monthly']=glide_plan()", 'test_v011_s2f.py', 'S2F: גם חשבון אחר מקבל את תוכנית ההפקדות'),
    ('engine.py', "    if h_: v_['verdict_he']['costs']=f'{h_} ({G1_NOT})'\n", '', 'test_v011_s2f.py', 'S2F: פסק G1 בלי "לא ברמת הכספת"'),
    ('engine.py', "    v_=json.loads(json.dumps(v_,default=str)); h_=(v_.get('verdict_he') or {}).get('costs')\n", "    h_=(v_.get('verdict_he') or {}).get('costs')\n", 'test_v011_s2f.py', 'S2F: התווית של G1 משנה את הרשומה של הלולאה'),
    ('engine.py', "R99.pop('bpd',None)          # a half-made state", 'pass          # a half-made state', 'test_v011_s2f.py', 'S2F: אחרי שגיאה הפס ממשיך ממצב חלקי'),
    ('engine.py', "    if EN('band_pid')=='off': return None\n    if R99", '    if R99', 'test_v011_s2f.py', 'S2F: הפס מחושב גם כשהוא כבוי'),
    ('bandpid.py', '        if not 0 <= late <= self.late_s or (self.wrote is not None and t <= self.wrote): return None', '        if self.wrote is not None and t <= self.wrote: return None', 'test_v011_s2f.py', 'S2F: פס שנכתב באיחור נכנס לרשומה'),
    ('bandpid.py', 'or (self.wrote is not None and t <= self.wrote): return None', 'or False: return None', 'test_v011_s2f.py', 'S2F: שעה נרשמת פעמיים אחרי הפעלה מחדש'),
    ('bandpid.py', '        if len(self.zq) > 2:\n', '        if len(self.zq) > 0:\n', 'test_v011_s2f.py', 'S2F: הבריכה של הפס בלי הטיהור של המחקר'),
    ('bandpid.py', "        while self.pend and self.pend[0]['i'] + H <= i:\n", "        while self.pend and self.pend[0]['i'] + H <= i + 1:\n", 'test_v011_s2f.py', 'S2F: הפס לומד מפספוס לפני שהוא נסגר'),
    ('bandpid.py', 'D = pd.Timedelta(hours=H); nx =', 'D = pd.Timedelta(hours=1); nx =', 'test_v011_s2f.py', 'S2F: פספוס אחרי פספוס נספר בין פסים חופפים'),
    ('bandpid.py', '            if e > self.last: continue\n', '            if e > self.last + pd.Timedelta(hours=1): continue\n', 'test_v011_s2f.py', 'S2F: פס נבדק לפני שארבע השעות שלו נסגרו'),
    ('bandpid.py', 'pooled=_part(S), phases=', "pooled=_part([r for r in S if r['phase'] == 0]), phases=", 'test_v011_s2f.py', 'S2F: הציון רק בפאזה שעברה במחקר'),
    ('privacy.py', '|ranges|bandpid|horizons|', '|ranges|horizons|', 'test_v011_s2f.py', 'S2F: יומן הפס מסומן כקובץ של חשבון'),
    ('engine.py', "    if not CNSN.ok('rules_edit',b.get('confirm')): return dict(ok=False,error=CNSN.err('rules_edit'),need_confirm=True)\n    try: v_=float(b.get('monthly'))\n", "    try: v_=float(b.get('monthly'))\n", 'test_v011_s2f.py', 'S2F: תוכנית הפקדות נשמרת בלי אישור בלחיצה'),
    ('engine.py', "    if not ES('goal_cards',True): return dict(ok=True,on=False,cards=[])\n", '', 'test_v011_s2f.py', 'S2F: המתג של הכרטיסים לא מכבה אותם'),
    ('engine.py', "(' '+PRP.G1_NOTE if ES('goal_cards',True) else '')", "''", 'test_v011_s2f.py', 'S2F: הודעת הטלפון על G1 בלי "לא ברמת הכספת"'),
    ('engine.py', "dict(r_,label=PRP.G1_NOTE) if r_.get('family')=='harvest_gate'", "r_ if r_.get('family')=='harvest_gate'", 'test_v011_s2f.py', 'S2F: רשימת הניסויים בלי "לא ברמת הכספת"'),
    ('engine.py', "if EN('band_pid')=='off' or BHX.get('pid4')==hc_: return False", "if EN('band_pid')=='off' or BHX.get('pid4'): return False", 'test_v011_s2f.py', 'S2F: הפס נרשם רק פעם אחת ולא כל שעה'),
    ('engine.py', "return (b_.dial_own() if k_=='risk_dial'", "return (b_.dial() if k_=='risk_dial'", 'test_v011_s2f.py', 'S2F: דף הכללים מציג את החוגה כחשיפה שקבעת'),
]


def _root():
    """V0.11 stage 1 (MB1B, D9): this run's temporary root (tools/ci/tmproot.py), or None when the tools folder is not there"""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'tools', 'ci')); import tmproot as TMR
        return TMR.Root('mutate', log=print).start()
    except Exception as e: print('(no temporary root:', type(e).__name__, '- each mutant uses the system temporary folder as before)'); return None


def _target(d, f):
    """the file an entry breaks, in the copy: app/<f>, or a path from the bot folder for the CI bots (tools/ci/...)"""
    return os.path.join(d, f) if f.startswith(('tools/', 'tests/')) or f.endswith('.cmd') else os.path.join(d, 'app', f)


# ================================================================ V0.11 stage 2: the quick verdict
# With 870 entries a run took about 35 hours one entry after another; 27 of them were the 250 entries of test_v011_stage0.py, a file that runs
# for 6 minutes and was asked about one break at a time. Three things shorten it without asking less of the tests:
#   * sections first. A test file made of sect('name', fn) calls runs first with only the sections that should notice the break: the one
#     that noticed it last time (tests/mutate_hints.json), else the ones its label names. A FAIL there counts only if the same sections
#     pass alone on the code without the break (checked once per set). Nothing noticed: the whole file runs, as before.
#   * the first FAIL line ends the run of a file, if the file's last suite run (app/test_results.json) printed none.
#   * --jobs N: up to N entries side by side, each in its own copy with its own temporary folder. Many tests hold real waits, and on a crowded
#     machine such a test can fail without a break, which would count as a catch: so a new entry starts only while fewer processes than
#     processors want to run (_busy), and N is an upper limit.
# MISSED still means one thing only: the whole test file ran to its end on the broken code and passed. --whole turns the first two off.
HINTS = os.path.join(here, 'mutate_hints.json')         # which section noticed an entry last time: it saves time and is never evidence
ALL_LABELS = {(m[3], m[4]) for m in MUT}               # as the file lists them: a caller that cuts MUT down to a few entries must not wipe the hints of the others


def _calls(src):
    """[(name, first byte, last byte)] of the module-level sect('name', ...) statements of a test file"""
    b = src.encode('utf-8'); at = [0]
    for ln in b.splitlines(keepends=True): at.append(at[-1] + len(ln))
    out = []
    for x in ast.parse(src).body:
        c = x.value if isinstance(x, ast.Expr) else None
        if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id == 'sect' and c.args and isinstance(c.args[0], ast.Constant) and isinstance(c.args[0].value, str):
            out.append((c.args[0].value, at[x.lineno - 1] + x.col_offset, at[x.end_lineno - 1] + x.end_col_offset))
    return out


def _marked(src, keep=None):
    """the test file with a line '@SECT <name>' printed before each section, so a FAIL line can be placed; keep = only these sections run
    (every other sect() call is blanked). Line numbers do not move"""
    b = src.encode('utf-8'); out = []; i = 0
    for name, a, z in _calls(src):
        call = b[a:z]
        new = b"[print('@SECT ' + " + repr(name).encode('utf-8') + b', flush=True), ' + call + b']' if keep is None or name in keep else b'(None' + b'\n' * call.count(b'\n') + b')'
        out += [b[i:a], new]; i = z
    return (b''.join(out) + b[i:]).decode('utf-8')


def _guess(he, names):
    """the sections an entry's label names: 'S0-23 ...' -> 'S0-23' and 'S0-23 fix round'; 'B2x: ...' -> 'B2x-1', 'B2x-2', ...; 'RISK-2x: ...' ->
    'RISK-2' and its fix round"""
    out = []
    for t in re.findall(r'[A-Za-z][A-Za-z0-9]*(?:-[0-9]+[a-z]?)?', he[:80]):
        if not re.search(r'\d', t): continue
        for u in (t, re.sub(r'x$', '', t)):
            out += [n for n in names if n not in out and re.match(re.escape(u) + r'(?![0-9])', n, re.I)]
    return out


LIVE = {}                                               # the test processes running now: {Popen: its sub-root}; an interrupted run ends them


def _busy():
    """how many processes of ordinary priority want a processor now (the mean of five looks in half a second); None where /proc is missing.
    Work with a nice value of 5 or more gives way to the tests and is not counted"""
    if not os.path.isdir('/proc/self'): return None
    n = 0
    for _ in range(5):
        for q in os.listdir('/proc'):
            if not q.isdigit(): continue
            try:
                with open(f'/proc/{q}/stat', encoding='utf-8', errors='replace') as f: x = f.read().rsplit(')', 1)[1].split()
                n += x[0] == 'R' and int(x[16]) < 5
            except Exception: pass
        time.sleep(.1)
    return n / 5 - 1                                    # without this process itself


def _end(p, sub):
    """ends a test run early: Ctrl+C first (its finally blocks run), then its process group, then what still runs from this entry's folder"""
    if os.name == 'nt': subprocess.run(['taskkill', '/T', '/F', '/PID', str(p.pid)], capture_output=True); return
    for w in (5, 2):                                    # a second Ctrl+C after five seconds: about one in a thousand got lost in the test file's own process (a file it was just closing), and nothing ended its run
        try: p.send_signal(signal.SIGINT); p.wait(timeout=w); break
        except Exception: pass
    try: os.killpg(p.pid, signal.SIGKILL)
    except Exception: pass
    if not sub or not os.path.isdir('/proc'): return
    for q in os.listdir('/proc'):
        if not q.isdigit() or int(q) == os.getpid(): continue
        try:
            with open(f'/proc/{q}/cmdline', 'rb') as f: c = f.read()
            if (sub + os.sep).encode() in c: os.kill(int(q), signal.SIGKILL)
        except Exception: pass


def _run_test(path, env, stop, sub, timeout=2400):
    """runs one test file: (exit status, its FAIL lines, the section of the first one). stop = the first FAIL line ends the run"""
    p = subprocess.Popen([sys.executable, '-u', '-X', 'utf8', path], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env, text=True,
                         encoding='utf-8', errors='replace', **({} if os.name == 'nt' else dict(start_new_session=True)))
    LIVE[p] = sub; late = []; tm = threading.Timer(timeout, lambda: (late.append(1), _end(p, sub))); tm.daemon = True; tm.start()
    fails, sec, cur = [], None, None
    try:
        for ln in p.stdout:
            if ln.startswith('@SECT '): cur = ln[6:].rstrip('\r\n')
            elif ln.startswith('FAIL '):
                if not fails: sec = cur
                fails.append(ln[5:90].rstrip('\r\n'))
                if stop: _end(p, sub); break
        rc = p.wait()
    finally: tm.cancel(); p.stdout.close(); LIVE.pop(p, None)
    if late: return 124, fails or ['timeout (a broken loop is caught too)'], sec or cur
    return (1 if stop and fails else rc), fails, sec


def _copy(d):
    """what the tests need of the bot folder, in d"""
    shutil.copytree(os.path.join(ROOT, 'app'), os.path.join(d, 'app')); shutil.copytree(here, os.path.join(d, 'tests')); shutil.copy(os.path.join(ROOT, 'config.example.json'), d)
    # V0.10: and frozen/ (read only): the engine tests (eng993.make_home: test_v004, test_v006_money/_loop/_research, test_v007_aitools, ...) copy it
    # into their bot folder. Without it they stopped at the copy before any check, and every break they were meant to notice counted as caught.
    shutil.copytree(os.path.join(ROOT, 'frozen'), os.path.join(d, 'frozen'), ignore=shutil.ignore_patterns('__pycache__'))
    # V0.11 (MB1B): and tools/ (the CI bots and the harness's temporary root), so the bots' own entries break a copy and their self-tests run
    if os.path.isdir(os.path.join(ROOT, 'tools')): shutil.copytree(os.path.join(ROOT, 'tools'), os.path.join(d, 'tools'), ignore=shutil.ignore_patterns('__pycache__'))
    # the bot folder's own texts and start files, all of them: test_v006_ai.py reads START_WINDOWS.cmd, which a list of names here had left out, so its
    # one entry counted as caught without being asked. Never config.json (it can hold keys)
    for c_ in sorted(os.listdir(ROOT)):
        if c_.endswith(('.txt', '.cmd')) and os.path.isfile(os.path.join(ROOT, c_)): shutil.copy(os.path.join(ROOT, c_), d)


class _Run:
    """one mutation run: what its entries share"""

    def __init__(self, R, whole=False):
        self.R = R; self.whole = whole; self.lock = threading.Lock(); self.alone = {}; self.locks = {}; self.nb = 0; self.new = {}; self.unsaved = 0; self.why = {}; self.off = False      # off = the run was stopped: nothing new starts, and what was ended is no verdict
        try: self.hints = json.load(open(HINTS, encoding='utf-8'))
        except Exception: self.hints = {}
        try: t = json.load(open(os.path.join(ROOT, 'app', 'test_results.json'), encoding='utf-8'))
        except Exception: t = {}
        self.green = {k for k, v in t.items() if k.endswith('.py') and isinstance(v, dict) and v.get('pass') and v.get('fail') == 0}

    def place(self, name, go):
        """go(copy folder, environment, sub-root) in a fresh copy of the bot; the copy and everything its test made are removed afterwards"""
        # V0.11 (MB1B, D9): each mutant's copy and its suite's temporary files live in one sub-root of the run's root, removed with it
        # (also after a timeout); stage 0 (tmp_root off): a mkdtemp() copy, and the suite's own temporary files stayed behind
        R = self.R; sub = R.sub(name) if R is not None and R.path else None
        d = os.path.join(sub, 'copy') if sub else tempfile.mkdtemp(); os.makedirs(d, exist_ok=True)
        try:
            _copy(d); mr = os.path.join(d, 'app', 'mutation_report.json')
            if not os.path.exists(mr): json.dump(dict(n=len(MUT), caught=len(MUT), missed=[]), open(mr, 'w'))
            env = dict(os.environ, BOT_HALT_MODE='stop', BOT_NO_CONTINUE='1')
            if sub: env.update({k: os.path.join(sub, 'tmp') for k in ('TMPDIR', 'TEMP', 'TMP')})
            return go(d, env, sub)
        finally:
            if sub: R.remove_sub(sub)
            else: shutil.rmtree(d, ignore_errors=True)

    def alone_ok(self, test, keep):
        """True when these sections pass alone on the code without the break, so a FAIL in them comes from the break (checked once per set)"""
        k = (test, tuple(keep))
        with self.lock: L = self.locks.setdefault(k, threading.Lock())
        with L:
            if self.off: return False
            if k not in self.alone:
                with self.lock: self.nb += 1; n = self.nb
                def go(d, env, sub):
                    p = os.path.join(d, 'tests', test); s = _marked(open(p, encoding='utf-8').read(), keep); open(p, 'w', encoding='utf-8').write(s)
                    rc, fails, _ = _run_test(p, env, True, sub); return rc == 0 and not fails
                self.alone[k] = self.place(f'b{n}', go)
            return self.alone[k]

    def base_ok(self, test):
        """True when the whole test file passes in a copy without any break (asked once per file, a second time after a failure): without it a file
        that fails in the copy for a reason of its own (a file the copy lacks) would count every one of its entries as caught"""
        k = ('base', test)
        with self.lock: L = self.locks.setdefault(k, threading.Lock())
        with L:
            if k not in self.alone:
                def go(d, env, sub): return _run_test(os.path.join(d, 'tests', test), env, False, sub)
                for _ in range(2):
                    if self.off: return False
                    with self.lock: self.nb += 1; n = self.nb
                    rc, fails, _s = self.place(f'b{n}', go); self.alone[k] = rc == 0; self.why[test] = '; '.join(fails[:2])[:160] or f'exit {rc}'
                    if rc == 0: break
            return self.alone[k]

    def entry(self, i, m):
        """one entry: the break in a copy, the sections that should notice it, and the whole file unless they did"""
        f, a, b, test, he = m
        def run(name, keep):
            def go(d, env, sub):
                p = _target(d, f); t = open(p, encoding='utf-8').read()
                if t.count(a) != 1: return t.count(a)
                open(p, 'w', encoding='utf-8').write(t.replace(a, b)); q = os.path.join(d, 'tests', test); stop = keep is not None or (not self.whole and test in self.green)
                if stop:
                    try: s = _marked(open(q, encoding='utf-8').read(), keep)
                    except SyntaxError: s = None
                    if s: open(q, 'w', encoding='utf-8').write(s)
                return _run_test(q, env, stop, sub)
            return self.place(name, go)
        names = []
        if not self.whole:
            try: names = [n for n, _, _ in _calls(open(os.path.join(here, test), encoding='utf-8').read())]
            except Exception: pass
        keep = [n for n in ((self.hints.get(test) or {}).get(he) or _guess(he, names)) if n in names] if len(set(names)) == len(names) else []
        r = None; how = 'file'
        if keep:
            r = run(f'q{i}', keep)
            if isinstance(r, tuple) and r[0] != 0 and self.alone_ok(test, keep): how = 'sections'
            elif isinstance(r, tuple): r = None
        if self.off: return None
        if r is None: r = run(f'm{i}', None)
        if not isinstance(r, tuple): return dict(file=f, he=he, test=test, caught=None, note=f'המקום לשבירה לא נמצא ({r})')
        rc, failed, sec = r
        if self.off: return None
        if rc != 0 and how == 'file' and not self.base_ok(test):
            if self.off: return None
            print('NO BASE ' + f + ': ' + he + ' | ' + self.why[test] + '\n', end='', flush=True)
            return dict(file=f, he=he, test=test, caught=None, by=failed[:2], how=how, note='קובץ הבדיקה נכשל בעותק גם בלי השבירה: ' + self.why[test])
        if rc != 0 and sec in names:
            with self.lock:
                self.new.setdefault(test, {})[he] = [sec]; self.unsaved += 1
                if self.unsaved >= 25: self.unsaved = 0; self.save_hints()        # a run that is cut short keeps what it learned
        print(('CAUGHT ' if rc != 0 else 'MISSED ') + f + ': ' + he + ' | ' + '; '.join(failed[:2])[:160] + '\n', end='', flush=True)      # one write: entries run side by side, and two lines written in parts ran into each other
        return dict(file=f, he=he, test=test, caught=bool(rc != 0), by=failed[:2], how=how)

    def save_hints(self):
        """adds what this run learned to tests/mutate_hints.json (only when something changed)"""
        if not self.new: return
        try: cur = json.load(open(HINTS, encoding='utf-8'))
        except Exception: cur = {}
        old = json.dumps(cur, sort_keys=True)
        for t, h in self.new.items(): cur.setdefault(t, {}).update(h)
        labels = ALL_LABELS | {(m[3], m[4]) for m in MUT}
        cur = {t: {he: s for he, s in sorted(h.items()) if (t, he) in labels} for t, h in sorted(cur.items())}; cur = {t: h for t, h in cur.items() if h}
        if json.dumps(cur, sort_keys=True) == old: return
        tmp = HINTS + f'.{os.getpid()}.tmp'
        with open(tmp, 'w', encoding='utf-8') as f: json.dump(cur, f, ensure_ascii=False, indent=0)
        os.replace(tmp, HINTS)


def bases(only=None, jobs=1):
    """--base: only the baselines, one line per test file of MUT; returns the files that fail in a copy without a break"""
    R = _root(); X = _Run(R); L = sorted({m[3] for m in MUT if only is None or m[3] in only or m[0] in only}); bad = []
    def one(t):
        t0 = time.time(); ok = X.base_ok(t)
        if not ok: bad.append(t)
        print(('BASE OK ' if ok else 'BASE FAILS ') + f'{t} {time.time() - t0:.0f}s' + ('' if ok else ' | ' + X.why[t]) + '\n', end='', flush=True)
    try:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(jobs) as ex: list(ex.map(one, L))
    finally:
        if R is not None: R.close()
    print('test files', len(L), 'fail without a break', sorted(bad)); return sorted(bad)


def main(only=None, jobs=1, whole=False):
    t0 = time.time(); R = _root(); L = [m for m in MUT if only is None or m[3] in only or m[0] in only]; X = _Run(R, whole); res = [None] * len(L); stopped = None; gate = threading.Lock()
    def one(i):
        nonlocal stopped
        if jobs > 1:
            with gate:                                  # one look at the machine at a time; an entry that has just started is seen by the next look
                t1 = time.time()
                while not stopped and time.time() - t1 < 900 and (_busy() or 0) >= max(1, (os.cpu_count() or 1)): time.sleep(2)
                if not stopped: time.sleep(1)
        if stopped: return
        # V0.11 (MB1B fix round, D9): the disk floor, as app/checkrun.py and tests/run_all.py have it: the run does not start, and stops
        # before the next mutant, when the free disk is below both floors (its root is removed in the finally below); tools/ci/rules.toml
        # [harness] disk_floor off (or BOT_TEST_DISK_FLOOR=off) = stage 0 (no floor). Until this round a mutation run never looked.
        if R is not None:
            ok_, why_ = R.floor_ok()
            if not ok_: stopped = why_; print('STOPPED:', why_, flush=True); return
        res[i] = X.entry(i, L[i])
    try:
        if jobs > 1:
            from concurrent.futures import ThreadPoolExecutor
            ex = ThreadPoolExecutor(jobs)
            try: list(ex.map(one, range(len(L))))
            except BaseException:                       # Ctrl+C, a stopped CI job: no new entry, and the running tests end with what they started
                stopped = 'interrupted'; X.off = True
                for p_, sub_ in list(LIVE.items()): _end(p_, sub_)
                raise
            finally: ex.shutdown(wait=True, cancel_futures=True)
        else:
            for i in range(len(L)): one(i)
    finally:
        try: X.save_hints()
        except Exception as e: print('(the hints were not saved:', type(e).__name__, ')')
        if R is not None: R.close()
    res = [x for x in res if x is not None]
    out = dict(n=len(res), caught=sum(1 for x in res if x['caught']), missed=[x['he'] for x in res if not x['caught']], rows=res, made=time.strftime('%Y-%m-%d', time.gmtime()), secs=round(time.time() - t0),
               jobs=jobs, by_sections=sum(1 for x in res if x.get('how') == 'sections'))
    if stopped: out['stopped'] = stopped
    # a full run writes the report; one the disk floor stopped part way does not (the last full report stays)
    if only is None and not stopped: json.dump(out, open(os.path.join(ROOT, 'app', 'mutation_report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('caught', out['caught'], 'of', out['n'], 'missed', out['missed'] + ([f'stopped before the end: {stopped}'] if stopped else []))
    return out


# V0.11 (MB1B): python tests/mutate.py <test file or broken file> ... runs only those entries (the report is written only by a full run).
# V0.11 stage 2: --jobs N runs N entries side by side; --whole runs every test file to its end, without the sections-first step;
# --base runs no break at all: every test file once in a clean copy, where it has to pass
if __name__ == '__main__':
    a_ = sys.argv[1:]; j_ = 1
    if '--jobs' in a_: k_ = a_.index('--jobs'); j_ = int(a_[k_ + 1]); del a_[k_:k_ + 2]
    o_ = {x for x in a_ if not x.startswith('--')} or None
    if '--base' in a_: sys.exit(1 if bases(o_, max(1, j_)) else 0)
    sys.exit(1 if main(o_, max(1, j_), '--whole' in a_).get('stopped') else 0)
