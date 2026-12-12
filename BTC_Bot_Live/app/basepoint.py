"""V0.03: the baseline point. A frozen record of where the bot stands, written once at the first start of each version (after the
folders were continued and the history merged) and on request: the version and day, how far back each record reaches, the loop's days and
verdicts, the real account, the research, the tests, the rating and the lessons. The rating and ready pages show "since the baseline",
and the backup and the export to Claude carry it, so the next version starts from the user's real numbers and not from made-up ones.
A written point is never rewritten (a new one gets a new file)."""
import os, csv, io, json, time, glob

COVER = {'הלולאה': ('state/loop.json', None), 'החשבון האמיתי (יומן)': ('state/live/journal.csv', 't'), 'החשבון האמיתי (שווי)': ('state/live/equity.csv', 't'),
         'חשבונות הנייר': ('state/history_v7.csv', 't'), 'תחזיות': ('state/predictions.csv', 'made'), 'הלוח': ('state/consensus.jsonl', 'day'),
         'החלטות': ('state/decisions/*.jsonl', 'bar'), 'אירועים': ('state/events.csv', 0), 'הקלטות': ('data/record', None)}


def _t(v):
    try:
        f = float(v); f = f / 1000. if f > 1e11 else f; return time.strftime('%Y-%m-%d', time.gmtime(f))
    except Exception: return str(v)[:10] if v else None


def _csv_span(p, col):
    try:
        t = open(p, encoding='utf-8', errors='replace').read().splitlines()
        if not t: return None
        if isinstance(col, int): rows = [l.split('\t')[0].split(',')[0] for l in t if l.strip()]
        else:
            r = list(csv.reader(io.StringIO('\n'.join(t)))); i = r[0].index(col); rows = [x[i] for x in r[1:] if len(x) > i and x[i]]
        return dict(first=_t(rows[0]), last=_t(rows[-1]), rows=len(rows)) if rows else None
    except Exception: return None


def coverage(home):
    out = {}
    for he, (rel, col) in COVER.items():
        p = os.path.join(home, *rel.split('/'))
        try:
            if rel == 'state/loop.json':
                L = (json.load(open(p, encoding='utf-8')).get('ledger') or {}).get('v7') or []
                out[he] = dict(first=L[0][0][:10], last=L[-1][0][:10], rows=len(L)) if L else None
            elif rel == 'data/record':
                d = sorted({f[:10] for f in os.listdir(p) if f[:4].isdigit()}) if os.path.isdir(p) else []
                out[he] = dict(first=d[0], last=d[-1], rows=len(d)) if d else None
            elif '*' in rel:
                ds = []
                for q in sorted(glob.glob(p)):
                    for l in open(q, encoding='utf-8', errors='replace'):
                        try: ds.append(json.loads(l).get(col))
                        except Exception: pass
                ds = [x for x in ds if x]; out[he] = dict(first=_t(ds[0]), last=_t(ds[-1]), rows=len(ds)) if ds else None
            elif rel.endswith('.jsonl'):
                ds = []
                for l in open(p, encoding='utf-8', errors='replace'):
                    try: ds.append(json.loads(l).get(col))
                    except Exception: pass
                ds = [x for x in ds if x]; out[he] = dict(first=_t(ds[0]), last=_t(ds[-1]), rows=len(ds)) if ds else None
            else: out[he] = _csv_span(p, col)
        except Exception: out[he] = None
    return out


def _j(home, rel):
    try: return json.load(open(os.path.join(home, *rel.split('/')), encoding='utf-8'))
    except Exception: return None


def build(home, version, extra=None):
    """the point: files read here; what only the running engine knows (the rating, the registry, the live account's equity) comes in extra"""
    L = _j(home, 'state/loop.json') or {}; V = L.get('verdicts') or {}
    loop = {f: dict(days=len(rows or []), verdict=(V.get(f) or {}).get('verdict'), t=((V.get(f) or {}).get('vs_bench') or {}).get('t'),
                    from_older=sum(((L.get('lineage') or {}).get(f) or {}).get('days_from', {}).values()))
            for f, rows in (L.get('ledger') or {}).items()}
    lv = _j(home, 'state/live/state.json') or {}
    costs = [c for c in lv.get('costs') or [] if c.get('mode') == 'live']
    live = dict(mode=lv.get('mode'), started=_t(lv.get('started_at')), fills=len(costs), fills_fee_checked=sum(1 for c in costs if c.get('fee_verified')),
                harvest=dict(mode=(lv.get('harvest') or {}).get('mode'), budget=(lv.get('harvest') or {}).get('budget')))
    T = _j(home, 'app/test_results.json') or {}; M = _j(home, 'app/mutation_report.json') or {}
    les = ((_j(home, 'state/lessons/lessons.json') or {}).get('lessons') or {}).values()
    st = {}
    for x in les: st[x.get('status')] = st.get(x.get('status'), 0) + 1
    lin = _j(home, 'state/lineage.json') or {}
    return dict(version=version, made=time.strftime('%Y-%m-%d %H:%M:%S'), day=time.strftime('%Y-%m-%d'), coverage=coverage(home),
                loop=loop, loop_max_days=max([v['days'] for v in loop.values()] or [0]), live=live, lessons=st,
                authority=(L.get('authority') or {}).get('on'), tests=dict(files=T.get('_files'), total=T.get('_total'), failed=T.get('_failed')),
                mutations=dict(n=M.get('n'), caught=M.get('caught')), merged_sources=[dict(name=x.get('name'), version=x.get('version'), added=x.get('total')) for x in (lin.get('merged') or {}).values()],
                **(extra or {}))


def folder(home): return os.path.join(home, 'state', 'basepoint')


def points(home):
    out = []
    for p in sorted(glob.glob(os.path.join(folder(home), '*.json'))):
        try: d = json.load(open(p, encoding='utf-8')); d['_file'] = os.path.basename(p); out.append(d)
        except Exception: pass
    return out


def write(home, version, extra=None, once_per_version=True):
    """writes a new point; with once_per_version, only when this version has none yet. Returns the point (or None)."""
    if once_per_version and any(p.get('version') == version for p in points(home)): return None
    d = build(home, version, extra); os.makedirs(folder(home), exist_ok=True)
    base = os.path.join(folder(home), f"{str(version).replace('/', '_')}_{time.strftime('%Y%m%d_%H%M%S')}"); p = base + '.json'; i = 1
    while os.path.exists(p): p = f'{base}_{i}.json'; i += 1            # a written point is never overwritten
    tmp = p + '.tmp'; json.dump(d, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, p); return d


def since(home, now):
    """what changed from the first point of the newest version that has one (or the newest point) to now"""
    P = points(home)
    if not P: return dict(ok=False, note='אין עדיין נקודת בסיס')
    b = P[-1]
    first_of_v = [p for p in P if p.get('version') == b.get('version')]
    b = first_of_v[0] if first_of_v else b
    def d(a, c): return None if a is None or c is None else round(c - a, 2)
    gr0 = (b.get('rating') or {}); gr1 = (now.get('rating') or {})
    return dict(ok=True, base=dict(version=b.get('version'), day=b.get('day'), file=b.get('_file')),
                rating_real=dict(was=gr0.get('real'), now=gr1.get('real'), change=d(gr0.get('real'), gr1.get('real'))),
                rating_total=dict(was=gr0.get('total'), now=gr1.get('total'), change=d(gr0.get('total'), gr1.get('total'))),
                loop_max_days=dict(was=b.get('loop_max_days'), now=now.get('loop_max_days'), change=d(b.get('loop_max_days'), now.get('loop_max_days'))),
                live_fills=dict(was=(b.get('live') or {}).get('fills'), now=(now.get('live') or {}).get('fills')),
                lessons=dict(was=b.get('lessons'), now=now.get('lessons')), points=len(P))
