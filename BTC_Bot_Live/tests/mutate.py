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
]


def main():
    py = sys.executable; res = []; t0 = time.time()
    for f, a, b, test, he in MUT:
        d = tempfile.mkdtemp(); shutil.copytree(os.path.join(ROOT, 'app'), os.path.join(d, 'app')); shutil.copytree(here, os.path.join(d, 'tests')); shutil.copy(os.path.join(ROOT, 'config.example.json'), d)
        p = os.path.join(d, 'app', f); t = open(p, encoding='utf-8').read()
        if t.count(a) != 1: res.append(dict(file=f, he=he, test=test, caught=None, note=f'המקום לשבירה לא נמצא ({t.count(a)})')); shutil.rmtree(d, ignore_errors=True); continue
        open(p, 'w', encoding='utf-8').write(t.replace(a, b)); mr = os.path.join(d, 'app', 'mutation_report.json')
        if not os.path.exists(mr): json.dump(dict(n=len(MUT), caught=len(MUT), missed=[]), open(mr, 'w'))
        r = subprocess.run([py, '-X', 'utf8', os.path.join(d, 'tests', test)], capture_output=True, text=True, timeout=1500, env=dict(os.environ, BOT_HALT_MODE='stop'))
        failed = [l[5:90] for l in r.stdout.splitlines() if l.startswith('FAIL ')]; res.append(dict(file=f, he=he, test=test, caught=bool(r.returncode != 0), by=failed[:2]))
        print(('CAUGHT ' if r.returncode != 0 else 'MISSED ') + f + ': ' + he, '|', '; '.join(failed[:2])[:160], flush=True); shutil.rmtree(d, ignore_errors=True)
    out = dict(n=len(res), caught=sum(1 for x in res if x['caught']), missed=[x['he'] for x in res if not x['caught']], rows=res, made=time.strftime('%Y-%m-%d', time.gmtime()), secs=round(time.time() - t0))
    json.dump(out, open(os.path.join(ROOT, 'app', 'mutation_report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print('caught', out['caught'], 'of', out['n'], 'missed', out['missed'])


if __name__ == '__main__': main()
