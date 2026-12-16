"""9.9.22: the tests are tested. Each entry breaks the code in one place, on a copy, the way a real mistake would (a look ahead, a
missing cost, a lock left open), and runs the test file that should notice. A break that no test notices is a hole in the tests.
Run by the developer before a release; the result is shipped as app/mutation_report.json and shown on the learning page."""
import os, sys, shutil, subprocess, tempfile, json, time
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
    ('livebot.py', "            if abs(gap) < band and short_ <= .01:", "            if False:", 'test_v006_money.py', 'הליבה בלי רצועה (מאזנת כל סחף)'),      # V0.10: the line gained the reserve's shortfall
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
    ('engine.py', "    try: return json.loads(scrub(json.dumps(out,ensure_ascii=False,default=str)))", "    try: return json.loads(json.dumps(out,ensure_ascii=False,default=str))", 'test_v007_aitools.py', 'תוצאת כלי בלי ניקוי מפתחות'),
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
    ('engine.py', "        if p0_: return _gov_already(he,kind,p0_)", "        pass", 'test_v006_research.py', 'לחיצה שנייה על בקשה ממתינה עונה "לא בוצע" כשהבדיקה נכשלת לרגע'),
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
    # V0.11 stage 0, B1 (S0-01, S0-10, S0-17)
    ('livebot.py', "        if self.safe('wal_place', True) and isinstance(self.venue, RealVenue) and not isinstance(self.venue, SimVenue):", "        if False:", 'test_v011_stage0.py', 'S0-01: הפקודה נשמרת בספרים רק בסוף הצעד (קריסה אחרי השליחה משאירה ביטקוין שהספרים לא מכירים)'),
    ('livebot.py', "                if side == 'buy' and not force and sleeve != 'liq':\n                    self.st['orders'].pop(cid, None)", "                if False:\n                    self.st['orders'].pop(cid, None)", 'test_v011_stage0.py', 'S0-01: קנייה נשלחת גם כשהספרים לא נשמרו לפני השליחה'),
    ('livebot.py', "                if not live_((h.get('buy') or {}).get('cid')): h['buy'] = dict(cid=cid,", "                if False: h['buy'] = dict(cid=cid,", 'test_v011_stage0.py', 'S0-01: אחרי הפעלה קניית הקציר של הריצה הקודמת מבוטלת ונשלחת מחדש במקום לחבור חזרה לסולם'),
    ('livebot.py', "        ks_ = ('cid', 'tp_cid', 'sl_cid') if self.safe('wal_place', True) else ('cid', 'tp_cid')", "        ks_ = ('cid', 'tp_cid')", 'test_v011_stage0.py', 'S0-01: החיבור אחרי הפעלה מבטל את העצירה של התנודה בבורסה'),
    ('livebot.py', "            try: self._orphan_scan(arch)                 # V0.11 (S0-01): own fills the books never saw", "            try: pass", 'test_v011_stage0.py', 'S0-01: מילוי של פקודת הבוט שלא נשמר לפני העצירה לא נרשם לעולם'),
    ('livebot.py', "        if not ok or abs(gap_ - S) > tol:", "        if not ok:", 'test_v011_stage0.py', 'S0-01: מילוי יתום נרשם גם כשהיתרה בבורסה מראה משהו אחר'),
    ('livebot.py', "        elif s == 'test' and rec.get('verify') and self.safe('verify_books', True):", "        elif False:", 'test_v011_stage0.py', 'S0-01: הביטקוין של פקודות אימות הביצוע לא בשום ספר'),
    ('livebot.py', "            jq_ = self._jr_take(rec, delta)", "            jq_ = None", 'test_v011_stage0.py', 'S0-01: מילוי שכבר נכתב ביומן לפני קריסה נכתב בו פעם שנייה'),
    ('livebot.py', "                held_ = self._lost_held(ch['sleeve'])", "                held_ = 0.", 'test_v011_stage0.py', 'S0-10: פקודה אבודה: המרדף קונה שוב מיד (שתי קניות להחלטה אחת)'),
    ('livebot.py', "        if delta > 1e-12 and self.safe('lost_hold', True) and (lh_ := self._lost_held('core')) > 1e-12:", "        if False:", 'test_v011_stage0.py', 'S0-10: יעד יומי חדש בזמן שקנייה של הליבה אבודה שולח את כל המהלך שוב'),
    ('livebot.py', "        if not no and self.safe('lost_hold', True) and any(r_.get('sleeve') == 'harvest' and self._lost_wait(r_) for r_ in self.st['orders'].values()):", "        if False:", 'test_v011_stage0.py', 'S0-10: הקציר קונה שוב מיד כשהקנייה הקודמת שלו אבודה'),
    ('livebot.py', "        return self._late_keep(cid)", "        return False", 'test_v011_stage0.py', 'S0-10: פקודה אבודה נמחקת מהספרים ביום השלישי, ומילוי מאוחר שלה לא נרשם'),
    ('livebot.py', "                    if fs: os.fsync(f_.fileno())", "                    pass", 'test_v011_stage0.py', 'S0-17: קובץ המצב מוחלף בלי fsync (הפסקת חשמל משאירה קובץ ריק)'),
    ('livebot.py', "        names = ['state.json'] + (['state.json.1', 'state.json.2'] if self.safe('state_gens', True) else [])", "        names = ['state.json']", 'test_v011_stage0.py', 'S0-17: קובץ מצב לא קריא נטען כחשבון ריק במקום מהעותק הקודם'),
    ('livebot.py', "        if seen and self.safe('state_unreadable_halt', True):", "        if False:", 'test_v011_stage0.py', 'S0-17: כשאף עותק לא קריא החשבון עולה ריק בשקט, בלי עצירה'),
    ('livebot.py', "            after_restore = os.path.exists(rp_) and os.path.getmtime(rp_) > mt_", "            after_restore = False", 'test_v011_stage0.py', 'S0-17: קובץ מצב בכסף אמיתי ישן מהשחזור עולה בכסף אמיתי'),
    ('upgrade.py', "    if not atomic: json.dump(obj, open(path, 'w', encoding='utf-8'), **kw); return", "    if True: json.dump(obj, open(path, 'w', encoding='utf-8'), **kw); return", 'test_v011_stage0.py', 'S0-17: כיבוי הכסף האמיתי אחרי העברה כותב את קובץ המצב במקום (כתיבה שנקטעה משאירה קובץ שבור)'),
    ('tools.py', "        for g_ in ((lp + '.1', lp + '.2') if at_ else ()):", "        for g_ in ():", 'test_v011_stage0.py', 'S0-17: שחזור משאיר את העותק הקודם של קובץ המצב בכסף אמיתי'),    # V0.11 stage 0, B2 (S0-02, S0-07, S0-11)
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
    ('livebot.py', "        halted_ = any(h['kind'] == 'twin' and not (twe_ and h.get('entry_only')) for h in self.st['halts'])", "        halted_ = any(h['kind'] == 'twin' for h in self.st['halts'])", 'test_v011_stage0.py', 'S0-11: בזמן חסימת עותק נוסף פקודה ישנה של הבוט עצמו נלקחת לעותק השני ולא מבוטלת'),
    # V0.11 stage 0, B3 (S0-03, S0-04, S0-08)
    ('livebot.py', "                    if self.safe('manual_reset', True): self._manual_restart(mode, b['BTC']['total'])      # V0.11 (S0-03)", '                    pass', 'test_v011_stage0.py', 'S0-03: אחרי החלפת מצב הביטקוין הידני שלך נספר פעמיים (בליבה ובמנה הידנית)'),
    ('livebot.py', "        if mode == 'shadow': src = self.st.setdefault('manual_live', dict(self.st.get('manual') or {}))", "        if mode == 'shadow': src = {}", 'test_v011_stage0.py', 'S0-03: כסף אמיתי -> הצללה -> כסף אמיתי: המנה הידנית שלך הופכת לביטקוין של הליבה'),
    ('livebot.py', "                if self.safe('manual_reset', True): self._manual_after_liq(b)          # V0.11 (S0-03): the manual lot and the lab's lots too", '                pass', 'test_v011_stage0.py', 'S0-03: אחרי "מכור הכול" המנה הידנית נשארת בספרים כשבבורסה 0'),
    ('livebot.py', "m0_ = self.st.get('manual') or {}; lot = float(min(ext_, tot_))", "m0_ = self.st.get('manual') or {}; lot = 0.", 'test_v011_stage0.py', 'S0-03: אחרי מכירת חירום הביטקוין שמוחזק לפקודת מכירה מהאתר לא בשום ספר'),
    ('livebot.py', '        if force: return qty\n', '        if False: return qty\n', 'test_v011_stage0.py', 'S0-04: מכירה מאולצת (עצירה, יציאה דחופה) נחתכת בתקרת הפקודה'),
    ('livebot.py', '        return max(qc, min(qmin, qty))', '        return qc', 'test_v011_stage0.py', 'S0-04: תקרת פקודה מתחת למינימום דוחה כל מכירה, גם של V7 ושל יעד הקציר'),
    ('livebot.py', '                if mn_ and mo_ < mn_ * 1.02 - 1e-6:', '                if False:', 'test_v011_stage0.py', 'S0-04: ההגדרות מקבלות תקרת פקודה מתחת למינימום של הבורסה'),
    ('livebot.py', "abs(float(rec['qty']) / qk_ - 1) <= .10", "abs(float(rec['qty']) / qty - 1) <= .10", 'test_v011_stage0.py', 'S0-04: תקרת פקודה שחותכת את קניית הקציר מבטלת ושולחת אותה מחדש כל צעד שני'),
    ('livebot.py', "        if not lim.ok(qty, price) and self.safe('fit_min', True):", '        if False:', 'test_v011_stage0.py', 'S0-08: קציר שהמנה שלו מתחת למינימום במחיר הקנייה נרשם כ"מתחת למינימום" בכל צעד, לא כ"אין מזומן"'),
    ('livebot.py', "                fm_ = self.safe('fit_min', True)\n", '                fm_ = False\n', 'test_v011_stage0.py', 'S0-08: החלוקה לפי עומק חותכת פקודה לחלק מתחת למינימום של הבורסה'),
    ('livebot.py', "            if 0 < tgt * eq < mn_ * 1.02 and L.get('lot', 0.) * q['mid'] < mn_: self._dormant('lab', tgt * eq, mn_)", "            if 0 < tgt * eq < mn_ * 1.02 and L.get('lot', 0.) * q['mid'] < mn_: pass", 'test_v011_stage0.py', 'S0-08: כלל מעבדה קטן מהמינימום לא סוחר ולא אומר דבר'),
    ('livebot.py', "        elif side == 'buy': self._dormant_clear(sleeve)    # V0.11 (S0-08): the sleeve buys again (its dormant record goes)", '        elif False: pass', 'test_v011_stage0.py', 'S0-08: מסלול שחזר לקנות נשאר מסומן רדום'),
    ('livebot.py', "                elif self.safe('bid_window_retry', True): self._bid_retry(b, w, lw0_, rec, qty, level, now)", '                elif False: pass', 'test_v011_stage0.py', 'S0-08: קניית טווח שנדחתה פעם אחת מאבדת את החלון של כל היום'),
    ('livebot.py', "                if wt_.get('w') == w and now < float(wt_.get('next') or 0) and self.safe('bid_window_retry', True): return      # V0.11 (S0-08): the next try comes later", '                pass', 'test_v011_stage0.py', 'S0-08: קניית טווח שנדחתה נשלחת שוב בכל צעד (דחיות שמפעילות את מתג העצירה)'),
    ('livebot.py', "        if n >= 3 or 'insufficient' in nl or small:", '        if small:', 'test_v011_stage0.py', 'S0-08: קניית טווח שנדחתה מנוסה שוב בלי סוף, גם כשחסר כסף'),
    # V0.11 stage 0, B4 (S0-05, S0-06, S0-09, S0-12)
    ('livebot.py', "            paused = h.get('mode') != 'real'; failing = not paused and self.st.get('mode') == 'live' and self._hv_lasting(code_)", "            paused = h.get('mode') != 'real'; failing = not paused and 'R3' in str(h.get('no_buy') or '')", 'test_v011_stage0.py', 'S0-05: קציר שתקרת ההפסד עוצרת אותו לא מחזיר את המזומן לליבה (רק הודעה עם R3 משחררת)'),
    ('livebot.py', '            r = self.hv_release_cash(free, save=False)          # the cash itself moves (once); the budget never under what the open lots cost', '            r = self.set_harvest(budget=new_b)', 'test_v011_stage0.py', 'S0-05: שחרור הקציר משאיר את הרווח מאחור ו"מחזיר" אותו שוב כל שעה'),
    ('livebot.py', "            R['budget_in'] = round(max(bi - free, min(cost_, bi), 0.), 2); h['budget'] = R['budget_in']", "            R['budget_in'] = round(max(bi - free, 0.), 2); h['budget'] = R['budget_in']", 'test_v011_stage0.py', 'S0-05: אחרי שחרור התקציב יורד מתחת לעלות המנות הפתוחות (תקרת ההפסד שלהן מאבדת משמעות)'),
    ('livebot.py', "        if not R or (h.get('mode') not in ('real', 'paused') and not (v2_ and R.get('lots'))): h.pop('blocked_since', None); return None", "        if not R or h.get('mode') not in ('real', 'paused'): h.pop('blocked_since', None); return None", 'test_v011_stage0.py', 'S0-05: קציר בצל עם מנות אמיתיות לא מחזיר את המזומן האמיתי שלו'),
    ('livebot.py', "        if not code or code in HV_TRANSIENT or str(code).startswith('pause_') or code == 'hv_all_lots': return False", '        if not code: return False', 'test_v011_stage0.py', 'S0-05: סיבה שעוברת לבד (השהיה, דחייה של 10 דקות, סולם מלא) משחררת את הכסף של הקציר'),
    ('livebot.py', "            if self.safe('hv_release_v2', True): h['no_buy_code'] = 'pause_' + str(next(iter(self._pauses())))      # V0.11 (S0-05): a pause passes (no release)", '            pass', 'test_v011_stage0.py', 'S0-05: השהיה אחרי סיבה שנמשכת משאירה את הקוד הישן, והכסף משתחרר בזמן השהיה'),
    ('livebot.py', "        if self.safe('one_free_usd', True): res += self._unbooked_buys()", '        pass', 'test_v011_stage0.py', 'S0-06: אחרי קניית קציר המסלולים האחרים רואים את הדולרים שלה כפנויים (דחיות בבורסה)'),
    ('livebot.py', "        return max(float(R.get('cash') or 0.) + (self.hv_pending_usd() if v2_ else 0.) - on, 0.)", "        return max(float(R.get('cash') or 0.) - on, 0.)", 'test_v011_stage0.py', 'S0-06: מילוי חלקי של קניית קציר נספר פעמיים בדולרים הפנויים'),
    ('livebot.py', "        if not R or (h.get('mode') not in ('real', 'paused') and not (v2_ and R.get('lots'))): return 0.", "        if not R or h.get('mode') not in ('real', 'paused'): return 0.", 'test_v011_stage0.py', 'S0-06: המזומן של קציר בצל עם מנות אמיתיות פנוי למסלולים האחרים'),
    ('livebot.py', "            if self.safe('usd_reconcile', True):\n                try: self._usd_drift(", '            if False:\n                try: self._usd_drift(', 'test_v011_stage0.py', 'S0-09: אין ספרי דולרים: דולרים שנעלמו בלי מילוי לא נראים'),
    ('livebot.py', '        return (booked - float(r)) / float(notional) <= tk * 1.25 + .0001', '        return True', 'test_v011_stage0.py', 'S0-09: משיכה קטנה בחלון של מילוי נרשמת כעמלה נסתרת של הבורסה'),
    ('livebot.py', "        if abs(cb) > tb and (n <= 3 or (n <= 240 and self._unresolved())): self.st['usd_carry'] = dict(u=round(cu, 6), b=round(cb, 10), n=n); return", '        pass', 'test_v011_stage0.py', 'S0-09: מילוי שהיתרה ראתה לפני קריאת הפקודות מפעיל אזהרת פער דולרים שקרית'),
    ('livebot.py', '(n <= 3 or (n <= 240 and self._unresolved()))', '(n <= 3)', 'test_v011_stage0.py', 'S0-09: חלון שממתין לפקודה שהתוצאה שלה לא ידועה נספר כפער דולרים אחרי 3 חלונות (אזהרה שקרית)'),
    ('livebot.py', "            if abs(ud_) > max(.25, .002 * float(self.equity(q, b) or 0.)) and self.st.get('_usd_drift_day') != d:", '            if False:', 'test_v011_stage0.py', 'S0-09: פער בדולרים בין הבורסה לספרים בלי אזהרה'),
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
    ('livebot.py', "                eo_ = ('clock', 'dq_error') if self.safe('plan_parts_gate', True) else ('clock',)", "                eo_ = ('clock',)", 'test_v011_stage0.py', 'S0-13: בדיקת איכות נתונים שנכשלה עוצרת גם את המכירות של V7'),
    ('livebot.py', "        except Exception as e: return self._lessons_error(sleeve, f'החלק של הלקחים בתוכנית לא נקרא ({type(e).__name__})')", "        except Exception as e: return None", 'test_v011_stage0.py', 'S0-15: חלק לקחים שהמבצע לא קורא מתיר כניסה'),
    ('livebot.py', "                if pg_ and sleeve != 'core': u = 0.; notes.append(f'מקצה: התקרה של", "                if False: u = 0.; notes.append(f'מקצה: התקרה של", 'test_v011_stage0.py', 'S0-15: תקרת מקצה שאינה מספר מתירה קנייה בגודל מלא'),
    ('lessons.py', "            s = {}; self.load_error = f'{type(e).__name__}: {e}'[:200]", "            s = {}", 'test_v011_stage0.py', 'S0-15: קובץ לקחים שלא נקרא נטען כ"אין לקחים" בשקט'),
    ('livebot.py', "            if self.safe('guards_failclosed', True): self._guards_safe(q)      # V0.11 (S0-16)", "            if False: self._guards_safe(q)      # V0.11 (S0-16)", 'test_v011_stage0.py', 'S0-16: שגיאה בבדיקות הבטיחות עוצרת כל צעד בשקט (בלי שמירה ובלי דף)'),
    ('livebot.py', "        if n_ <= 0 or self._step_fails < n_: return", "        return", 'test_v011_stage0.py', 'S0-16: צעדים שנכשלים ברצף בלי הודעה ובלי סטטוס'),
    ('guardian.py', "            return self._exec_watch() if self.cfg.get('watch_executor', True) else None      # V0.11 (S0-16)", "            return None", 'test_v011_stage0.py', 'S0-16: השומר לא רואה מבצע תקוע כשהמנוע חי'),
    ('guardian.py', "        if t is None or st0 is None or t < st0: return None", "        if t is None: return None", 'test_v011_stage0.py', 'S0-16: השומר מבטל קניות אחרי כל הפעלה (חותמת מלפני ההפעלה)'),
    ('engine.py', "    elif SIMRT is None and ES('simrt_money_fail',True) and money_trades():", "    elif False:", 'test_v011_stage0.py', 'S0-16: תאום שלא נטען: הנר נחשב כמוחלט בלי תוכנית לכסף האמיתי'),
]


def main():
    py = sys.executable; res = []; t0 = time.time()
    for f, a, b, test, he in MUT:
        d = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, 'app'), os.path.join(d, 'app')); shutil.copytree(here, os.path.join(d, 'tests')); shutil.copy(os.path.join(ROOT, 'config.example.json'), d)
        # V0.10: and frozen/ (read only): the engine tests (eng993.make_home: test_v004, test_v006_money/_loop/_research, test_v007_aitools, ...) copy it
        # into their bot folder. Without it they stopped at the copy before any check, and every break they were meant to notice counted as caught.
        shutil.copytree(os.path.join(ROOT, 'frozen'), os.path.join(d, 'frozen'), ignore=shutil.ignore_patterns('__pycache__'))
        if os.path.exists(os.path.join(ROOT, 'HISTORY.cmd')): shutil.copy(os.path.join(ROOT, 'HISTORY.cmd'), d)
        p = os.path.join(d, 'app', f); t = open(p, encoding='utf-8').read()
        if t.count(a) != 1: res.append(dict(file=f, he=he, test=test, caught=None, note=f'המקום לשבירה לא נמצא ({t.count(a)})')); shutil.rmtree(d, ignore_errors=True); continue
        open(p, 'w', encoding='utf-8').write(t.replace(a, b)); mr = os.path.join(d, 'app', 'mutation_report.json')
        if not os.path.exists(mr): json.dump(dict(n=len(MUT), caught=len(MUT), missed=[]), open(mr, 'w'))
        try:
            r = subprocess.run([py, '-X', 'utf8', os.path.join(d, 'tests', test)], capture_output=True, text=True, timeout=2400, env=dict(os.environ, BOT_HALT_MODE='stop', BOT_NO_CONTINUE='1'))
            rc, so = r.returncode, r.stdout
        except subprocess.TimeoutExpired: rc, so = 124, 'FAIL timeout (a broken loop is caught too)'
        failed = [l[5:90] for l in so.splitlines() if l.startswith('FAIL ')]; res.append(dict(file=f, he=he, test=test, caught=bool(rc != 0), by=failed[:2]))
        print(('CAUGHT ' if rc != 0 else 'MISSED ') + f + ': ' + he, '|', '; '.join(failed[:2])[:160], flush=True); shutil.rmtree(d, ignore_errors=True)
    out = dict(n=len(res), caught=sum(1 for x in res if x['caught']), missed=[x['he'] for x in res if not x['caught']], rows=res, made=time.strftime('%Y-%m-%d', time.gmtime()), secs=round(time.time() - t0))
    json.dump(out, open(os.path.join(ROOT, 'app', 'mutation_report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('caught', out['caught'], 'of', out['n'], 'missed', out['missed'])


if __name__ == '__main__': main()
