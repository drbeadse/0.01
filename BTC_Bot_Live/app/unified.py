"""Unified System Snapshot (9.9.24): one export of the whole system, with a completeness check that fails loudly.

The export of 9.9.9 (tools.export_for_claude) collects what the pages read, but nothing checks that it is whole: a page added
without its view, a route nobody reads, a state folder that stopped being written or an order without its confidence stamp all
passed silently. This module builds one snapshot and checks it against the system itself:

  pages      every page the engine serves: its file exists, and every view it reads (fetch('/api/...')) is in the snapshot, or is
             left out for a reason that is written down (an action, a download, a view that needs a parameter)
  routes     every GET route of the engine: in the snapshot, or left out for a written reason
  modules    every module of app/ with its sha256
  tests      the results of the tests and of the mutation run on this computer
  state      every folder under state/ and learn/ (and the data folders the bot writes): files, bytes, last change
  lessons    every lesson of the error loop is linked to its source (the kind of source and its signature; its events when it has any)
  orders     every order of the last 30 days carries a confidence stamp, or the reason it does not
  parts      the parts of 9.9.24 themselves: the history store, the measured percents, the learner, the gap audit, the loop, the stamp

ok is True only when nothing is missing. The engine gives the views (its own export_extra()), the page names and its own source;
this module reads files and never opens the network. Secrets are removed by the engine's scrub() before anything is written."""
import os, re, io, json, time, hashlib, zipfile

SKIP_WHY = (('/api/tools', 'כלים: הורדה או פעולה, לא תצוגה'), ('/api/live', 'החשבון האמיתי: נכנס דרך התצוגות live ו-spot_accounts, בלי מפתחות'), ('/api/ping', 'בדיקת חיים בלבד'),
            ('/api/glossary', 'מילון: טקסט קבוע שנמצא בקוד'), ('/api/report/', 'תצוגה מקדימה של דוח: נבנית לפי בקשה'), ('/api/candles', 'נרות לגרף: דורש פרמטרים (טווח ותאריכים)'),
            ('/api/history', 'היסטוריית החשבונות: דורש תאריך התחלה; דגימה אחת נכנסת כ-history_*'), ('/api/tm/', 'מכונת הזמן: דורש רגע'), ('preview', 'תצוגה מקדימה: נבנית לפי בקשה'),
            ('relay', 'ממסר למוח AI: נבנה לפי בקשה'), ('/test', 'בדיקת חיבור: פעולה'), ('/api/hist28/candles', 'נרות מהמאגר המלא: דורש טווח'), ('/api/candlex', 'מבנה נר: דורש טווח ונר'),
            ('/api/measure/frame', 'מדידה של טווח אחד: דורש טווח; הסיכום של כל הטווחים נמצא ב-measure'), ('/api/bar', 'הפס העליון של הדפים: מורכב מהתצוגה state'),
            ('/api/state', 'נמצא בתמונה כתצוגה state'), ('/api/system', 'נמצא בתמונה כתצוגה system'), ('/api/account', 'חשבון נייר אחד: כל החשבונות נמצאים כ-account_*'),
            ('/api/diagnostics', 'אבחון: רץ לפי בקשה'), ('/api/pathwin', 'חלון מסלול: דורש פרמטרים'), ('/api/margin', 'חשבון מרווח: נמצא כ-margin_accounts'), ('/api/', 'השורש של ה-API: אין לו תצוגה'))
ALIAS = {'/api/perf': 'perf', '/api/orders': 'orders', '/api/opps': 'opps', '/api/data': 'data', '/api/lab': 'lab', '/api/swings': 'swings', '/api/forecasts': 'forecasts', '/api/whynot': 'whynot',
         '/api/accounts': 'accounts', '/api/scorecard': 'scorecard', '/api/health': 'health', '/api/requirements': 'requirements', '/api/missed': 'missed', '/api/installs': 'installs', '/api/liveness': 'liveness'}
PARTS = (('hist28', 'state/hist28.json', 'המאגר המלא ו-28 הטווחים'), ('costs', 'state/costs.json', 'פונקציית העלות'), ('measure', 'state/measure/summary.json', 'ברוטו, נטו ובר-מימוש'),
         ('learn28', 'state/learn28/summary.json', 'הלומד על 28 הטווחים'), ('candlex', 'state/candlex/summary.json', 'מבנה הנרות'), ('gap', 'state/gap/latest.json', 'פער הזדמנות מול ביצוע'),
         ('lessons', 'state/lessons/lessons.json', 'מעגל הטעויות'), ('stamp', 'state/stamp.json', 'חותמת האמון'))
DATA_OUT = ('historical', 'updates', 'record', 'hist')              # public or large: listed with their size, never copied
ORDER_DAYS = 30


def _sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def _iso(t): return time.strftime('%Y-%m-%d %H:%M', time.gmtime(float(t)))


def view_name(url):
    """the name a view has in the snapshot: the engine's own name where it has one, else api_<path>"""
    u = url.split('?')[0].rstrip('/'); return ALIAS.get(u) or 'api_' + u[5:].strip('/').replace('/', '_')


def skip_why(url, skip=SKIP_WHY):
    """the written reason a view is not in the snapshot, or None. The longest matching rule wins; '/api/' matches only the bare root."""
    u = url.split('?')[0]; best = None
    for k, why in skip:
        hit = (u.rstrip('/') == '/api') if k == '/api/' else (k in u)
        if hit and (best is None or len(k) > len(best[0])): best = (k, why)
    return best[1] if best else None


def page_fetches(app_dir, names=None):
    """{page: the views it reads}: every fetch('/api/...') in the page, with or without a query string. A fetch that is sent with
    method POST is an action, not a view: it is listed in actions (page_actions) and never asked for."""
    out = {}
    for f in sorted(os.listdir(app_dir)):
        if not f.endswith('.html'): continue
        k = f[:-5]
        if names is not None and k not in names: continue
        try: s = open(os.path.join(app_dir, f), encoding='utf-8').read()
        except Exception: continue
        gets = set(); posts = set()
        for m in re.finditer(r"""fetch\(\s*[`'"](/api/[a-zA-Z0-9_/]+)[^`'"]*[`'"]([^;]{0,160})""", s):
            (posts if re.match(r"""\s*,\s*\{[^}]*method\s*:\s*['"]POST""", m.group(2)) else gets).add(m.group(1))
        out[k] = sorted(gets); _ACTIONS[k] = sorted(posts - gets)
    return out


_ACTIONS = {}
def page_actions(app_dir, names=None):
    """{page: the actions it sends (POST)}: listed in the check, never collected"""
    page_fetches(app_dir, names); return {k: v for k, v in _ACTIONS.items() if names is None or k in names}


def routes_of(engine_src):
    """every GET route the engine answers, read from its own source: the body of do_GET up to do_POST"""
    try: a = engine_src.index('def do_GET'); b = engine_src.index('def do_POST', a)
    except ValueError: return []
    return sorted(set(re.findall(r"'(/api/[a-zA-Z0-9_/]*)'", engine_src[a:b])))


def pages_of(engine_src):
    """the pages the engine serves: the tuple of its GET handler, read from its own source"""
    m = re.search(r"for k in \(('monitor'[^:\n]*)\):", engine_src)                  # one tuple, or tuples joined by + (the 9.9.24 pages are a second one)
    return re.findall(r"'([a-z0-9_]+)'", m.group(1)) if m else []


def modules(app_dir):
    out = []
    for f in sorted(os.listdir(app_dir)):
        if f.endswith(('.py', '.html', '.js', '.css')):
            p = os.path.join(app_dir, f)
            try: out.append(dict(file=f, bytes=os.path.getsize(p), sha256=_sha(p)))
            except Exception as e: out.append(dict(file=f, error=type(e).__name__))
    return out


def folders(home):
    """every folder the bot writes, one level under state/, learn/ and data/: files, bytes and the last change"""
    out = []; now = time.time()
    for top in ('state', 'learn', 'data'):
        base = os.path.join(home, top)
        if not os.path.isdir(base): out.append(dict(path=top, missing=True)); continue
        loose = dict(path=top + '/ (קבצים בשורש)', files=0, bytes=0, last=None)
        for x in sorted(os.listdir(base)):
            p = os.path.join(base, x)
            if os.path.isfile(p):
                try: loose['files'] += 1; loose['bytes'] += os.path.getsize(p); loose['last'] = max(loose['last'] or 0, os.path.getmtime(p))
                except OSError: pass
                continue
            n = 0; b = 0; last = None
            for root, dirs, fs in os.walk(p):
                for f in fs:
                    try: q = os.path.join(root, f); n += 1; b += os.path.getsize(q); m = os.path.getmtime(q); last = m if last is None or m > last else last
                    except OSError: pass
            out.append(dict(path=f'{top}/{x}', files=n, bytes=b, last=None if last is None else _iso(last), age_h=None if last is None else round((now - last) / 3600, 1),
                            copied=not (top == 'data' and x in DATA_OUT), **({'why_not_copied': 'ציבורי או גדול: נבנה מחדש מהמקור'} if top == 'data' and x in DATA_OUT else {})))
        if loose['files']: loose['last'] = _iso(loose['last']); out.append(loose)
    return out


def _load(path):
    try: return json.load(open(path, encoding='utf-8'))
    except Exception: return None


def parts(home, off=()):
    """the parts of 9.9.24: is each one's file there, when was it written, and its own ok"""
    out = []; now = time.time()
    for k, rel, he in PARTS:
        p = os.path.join(home, *rel.split('/'))
        if k in off: out.append(dict(part=k, he=he, file=rel, off=True, why='כבוי בהגדרות')); continue
        if not os.path.exists(p): out.append(dict(part=k, he=he, file=rel, missing=True, why='עוד לא נכתב (העבודה שלו עוד לא רצה)')); continue
        v = _load(p); out.append(dict(part=k, he=he, file=rel, at=_iso(os.path.getmtime(p)), age_h=round((now - os.path.getmtime(p)) / 3600, 1), ok=None if not isinstance(v, dict) else v.get('ok', True), bytes=os.path.getsize(p), unreadable=v is None))
    return out


def lessons_links(view):
    """every lesson with what it came from. A lesson is linked when it names the kind of its source and its signature."""
    rows = []; bad = []
    for L in (view or {}).get('lessons') or []:
        link = dict(id=L.get('id'), src=L.get('src'), key=L.get('key'), events=L.get('events') or [], n_samples=L.get('n_samples'), status=L.get('status'), code=L.get('code'), tf=L.get('tf'))
        rows.append(link)
        if not L.get('src') or not L.get('key'): bad.append(L.get('id'))
    return rows, bad


def orders_check(orders, stamp_since=None, stamp_on=True, now=None, days=ORDER_DAYS):
    """orders: [dict(acct, cid, placed, sleeve, stamp)] of every account. An order of the last `days` days without a stamp must have a
    reason: the switch was off, or it was sent before the engine began to put a stamp in the plan. Anything else is missing."""
    now = float(now or time.time()); t0 = now - days * 86400.; rows = []; miss = []
    for o in orders or []:
        try: t = float(o.get('placed') or 0)
        except Exception: t = 0.
        if t < t0: continue
        r = dict(acct=o.get('acct'), cid=o.get('cid'), placed=_iso(t), sleeve=o.get('sleeve'), stamped=bool(o.get('stamp')), grade=(o.get('stamp') or {}).get('grade') if isinstance(o.get('stamp'), dict) else None)
        if not r['stamped']:
            r['why'] = 'המתג safety.stamp_orders או stamp.on כבוי' if not stamp_on else 'נשלחה לפני שהמנוע התחיל לשים חותמת בתוכנית' if (stamp_since is None or t < float(stamp_since)) else None
            if r['why'] is None: miss.append(r['cid'])
        rows.append(r)
    return rows, miss


def completeness(home, app_dir, views, page_names, engine_src, lessons_view=None, orders=None, stamp_since=None, stamp_on=True, off=(), skip=SKIP_WHY, now=None):
    """The check itself. Returns dict(ok, missing=[...], ...) with one row per page, route, part and order."""
    views = views or {}; missing = []
    def have(url):
        n = view_name(url); v = views.get(n)
        if v is None and n.startswith('api_'): v = views.get(n[4:])
        if v is None: return None
        return 'error' if isinstance(v, dict) and set(v) == {'error'} else 'ok'
    pf = page_fetches(app_dir); prow = []
    for k in page_names:
        if k not in pf:
            prow.append(dict(page=k, file=False)); missing.append(f'page:{k}: אין קובץ לדף'); continue
        rs = []
        for u in pf[k]:
            h = have(u); why = None if h else skip_why(u, skip)
            rs.append(dict(url=u, view=view_name(u), state=h or ('skipped' if why else 'missing'), why=why))
            if not h and not why: missing.append(f'page:{k}: התצוגה {u} לא בתמונה ואין לה סיבת דילוג')
            elif h == 'error': missing.append(f'page:{k}: התצוגה {u} נכשלה כשנאספה')
        prow.append(dict(page=k, file=True, views=rs, n=len(rs), actions=_ACTIONS.get(k) or []))
    for k in sorted(set(pf) - set(page_names)):
        if k != 'index': missing.append(f'page:{k}: קובץ דף שהמנוע לא מגיש')
    rrow = []
    for u in routes_of(engine_src):
        h = have(u); why = None if h else skip_why(u, skip)
        rrow.append(dict(url=u, view=view_name(u), state=h or ('skipped' if why else 'missing'), why=why))
        if not h and not why: missing.append(f'route:{u}: נתיב GET שלא בתמונה ואין לו סיבת דילוג')
        elif h == 'error' and not any(m.endswith(f'התצוגה {u} נכשלה כשנאספה') for m in missing): missing.append(f'route:{u}: התצוגה נכשלה כשנאספה')
    if not rrow: missing.append('routes: לא נמצאו נתיבי GET במקור של המנוע')
    mods = modules(app_dir)
    for m in mods:
        if m.get('error'): missing.append(f"module:{m['file']}: לא נקרא")
    tests = {}
    for nm, rel in (('tests', 'test_results.json'), ('mutation', 'mutation_report.json')):
        v = _load(os.path.join(app_dir, rel))
        if v is None: tests[nm] = dict(missing=True); missing.append(f'tests:{rel}: אין קובץ תוצאות'); continue
        if nm == 'tests': tests[nm] = dict(total=v.get('_total'), n_failed=v.get('_failed'), files=sum(1 for k in v if not k.startswith('_')), failed={k: x.get('fail') for k, x in v.items() if isinstance(x, dict) and x.get('fail')}, made=v.get('_made'))
        else: tests[nm] = dict(total=v.get('n'), caught=v.get('caught'), missed=v.get('missed'), made=v.get('made'))
    fl = folders(home)
    for f in fl:
        if f.get('missing'): missing.append(f"state:{f['path']}: התיקייה לא קיימת")
    prt = parts(home, off)
    for p in prt:
        if p.get('unreadable'): missing.append(f"part:{p['part']}: הקובץ {p['file']} לא נקרא")
    ll, bad = lessons_links(lessons_view)
    for b in bad: missing.append(f'lesson:{b}: לקח בלי מקור')
    orow, om = orders_check(orders, stamp_since, stamp_on, now)
    for c in om: missing.append(f'order:{c}: פקודה בלי חותמת ובלי סיבה')
    return dict(ok=not missing, missing=missing, n_missing=len(missing), pages=prow, routes=rrow, modules=mods, tests=tests, folders=fl, parts=prt, lessons=ll, orders=orow,
                counts=dict(pages=len(prow), page_views=sum(p.get('n', 0) for p in prow), routes=len(rrow), routes_in=sum(1 for r in rrow if r['state'] == 'ok'), routes_skipped=sum(1 for r in rrow if r['state'] == 'skipped'),
                            modules=len(mods), folders=len(fl), lessons=len(ll), orders=len(orow), orders_stamped=sum(1 for o in orow if o['stamped']), parts_written=sum(1 for p in prt if p.get('at'))),
                note='ok רק כשלא חסר דבר: לכל דף ולכל נתיב יש תצוגה בתמונה או סיבת דילוג כתובה, לכל לקח יש מקור, ולכל פקודה מ-30 הימים האחרונים יש חותמת או סיבה.')


def build(home, version, views, page_names, engine_src, scrub=None, lessons_view=None, orders=None, stamp_since=None, stamp_on=True, off=(), app_dir=None, now=None, save=True):
    """The snapshot: what the system is and says now (views), and the completeness check. Written to state/unified/latest.json (the
    views, scrubbed) and state/unified/summary.json (the check alone, what the page reads)."""
    now = float(now or time.time()); app_dir = app_dir or os.path.join(home, 'app')
    comp = completeness(home, app_dir, views, page_names, engine_src, lessons_view, orders, stamp_since, stamp_on, off, now=now)
    summ = dict(ok=comp['ok'], at=_iso(now), t=round(now), version=version, n_views=len(views or {}), completeness=comp,
                order=['1. ברוטו: מה שהשוק עשה', '2. נטו: אחרי עמלה והחלקה לפי גודל הפקודה', '3. בר-מימוש: מה שזוג פקודות מכני בלי ידיעת העתיד היה לוקח'],
                headline='התמונה שלמה: לא חסר דבר.' if comp['ok'] else f"חסרים {comp['n_missing']} דברים בתמונה: " + '; '.join(comp['missing'][:4]))
    snap = dict(summ, views=views or {})
    if save:
        d = os.path.join(home, 'state', 'unified'); os.makedirs(d, exist_ok=True)
        for name, obj in (('summary.json', summ), ('latest.json', snap)):
            b = json.dumps(obj, ensure_ascii=False, default=str)
            if scrub is not None: b = scrub(b)
            p = os.path.join(d, name)
            with open(p + '.tmp', 'w', encoding='utf-8') as f: f.write(b)
            os.replace(p + '.tmp', p)
    return snap


def zip_bytes(home, snap, scrub=None, extra_files=('CHANGELOG.txt', 'KNOWN_LIMITS.txt', 'CHECKLIST.txt', 'app/test_results.json', 'app/mutation_report.json', 'config.example.json')):
    """the snapshot as one ZIP: the check first, then every view in its own file, the summaries of the parts of 9.9.24 and the
    documents. Small on purpose: the folders are listed in the check with their sizes, and the full files are in the export for Claude."""
    sc = scrub or (lambda s: s); buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr('UNIFIED_SNAPSHOT.json', sc(json.dumps({k: v for k, v in snap.items() if k != 'views'}, ensure_ascii=False, indent=1, default=str)))
        for k, v in (snap.get('views') or {}).items():
            try: z.writestr(f'views/{k}.json', sc(json.dumps(v, ensure_ascii=False, indent=1, default=str)))
            except Exception as e: z.writestr(f'views/{k}.error.txt', f'{type(e).__name__}: {e}')
        for _, rel, _he in PARTS:
            p = os.path.join(home, *rel.split('/'))
            if os.path.isfile(p) and os.path.getsize(p) < 30e6:
                try: z.writestr('parts/' + rel, sc(open(p, encoding='utf-8').read()))
                except Exception: pass
        for sub in ('state/measure', 'state/learn28', 'state/candlex'):
            d = os.path.join(home, *sub.split('/'))
            if os.path.isdir(d):
                for f in sorted(os.listdir(d)):
                    p = os.path.join(d, f)
                    if f.endswith('.json') and f != 'summary.json' and os.path.getsize(p) < 30e6:
                        try: z.writestr(f'parts/{sub}/{f}', sc(open(p, encoding='utf-8').read()))
                        except Exception: pass
        for rel in extra_files:
            p = os.path.join(home, *rel.split('/'))
            if os.path.isfile(p):
                try: z.writestr('files/' + rel, sc(open(p, encoding='utf-8', errors='replace').read()))
                except Exception: pass
    return buf.getvalue()


def view(home):
    """what the page reads: the last check, without the views"""
    v = _load(os.path.join(home, 'state', 'unified', 'summary.json'))
    return v if v is not None else dict(ok=False, never=True, why='התמונה המאוחדת עוד לא נבנתה: היא נבנית פעם ביום, או בלחיצה על "בנה עכשיו"')


def digest(v):
    if not v or v.get('never'): return ['התמונה המאוחדת עוד לא נבנתה']
    c = (v.get('completeness') or {}).get('counts') or {}
    return [f"תמונת מערכת מאוחדת ({v.get('at')}): {v.get('headline')}", f"{c.get('pages')} דפים, {c.get('routes')} נתיבים ({c.get('routes_in')} בתמונה, {c.get('routes_skipped')} עם סיבת דילוג), {c.get('modules')} מודולים, {c.get('lessons')} לקחים, {c.get('orders_stamped')}/{c.get('orders')} פקודות עם חותמת"]
