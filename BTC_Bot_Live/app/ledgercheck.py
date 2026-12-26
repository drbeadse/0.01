"""V0.11 stage 1 (FB-2): the paper accounts' integrity check ("previous decisions changed"), made truthful.

What is compared. Every paper account (D, V3, V4, V5, V6, V7, the control accounts and V8) is recomputed by its frozen code from its own
start at each of its runs, and the new ledger is compared with the one it replaces (state/ledger*.csv when the engine starts, then the
last run in memory). A past decision that moved is an integrity alarm: the inputs or the code changed under the bot.

Why the owner's V0.10 PC showed "-1" for V3/V4/V5/V6/D on every bar (field report A4):
  1. -1 is not a count. Stage 0 sorted the old ledger, cut the new one to the old one's length and returned -1 whenever the new run had
     FEWER rows than the old file, whatever the reason.
  2. The old file was not this account's record. V0.10's lineage merge (lineage.UNION_CSV_GLOB, key None) unioned state/ledger*.csv of
     every older install (9.9.22, 9.9.24, 7.9, 0.01, v0.06 on that PC): rows of other starts, capitals and fees, sorted by time. The
     recomputed ledger of this folder has fewer rows than that union, so the first comparison after every merge said -1 (and a merged
     source whose files change, an old install started now and then, is merged again at the next start: lineage.Source.sig is made of
     mtimes). Stage 0 (S0-25, continuity.safe_chains) stopped merging the ledgers, but a ledger merged before stays on disk until the
     engine rewrites it, and nothing told a merged or restored file from the engine's own.
  3. The alarm repeated on every bar. With engine_safety.paper_daily (default on) D, V3, V4, V5 and V6 run once per daily preparation;
     between runs D and V3 re-report the cached result of their last comparison (PXD), and integrity_alarms() sent the Telegram alarm
     and set the error again on every bar until the next run. V7 runs every bar, so its own -1 cleared at the next bar: that is why the
     field log lists V3/V4/V5/V6/D and not V7.

The fix (engine_safety.integrity_truthful, default on; off = stage 0 exactly, kept in legacy()):
  * compare() counts the past decisions that moved: the old record's rows and the new run's rows up to the old record's last time are
    matched by (time, side[, track]) with the stage-0 amount tolerance; changed = the larger of the unmatched counts on either side.
    A removed, added or changed past decision counts 1 each; nothing moved = 0. Never -1. An amount that is not a number (NaN) matches the
    row left at the same time and side, as stage 0 ignored it (NaN > tol is False), so it never raises a standing false alarm.
  * provenance(): the engine stamps every ledger it writes (state/ledger_stamps.json: sha256, the account's start, rows). A file read at
    start whose bytes are not the ones the engine wrote (a merge, a restore, a copy, an edit), or whose account start changed, or that
    has no stamp yet while state/lineage.json says a merge added rows to it, is not this account's record: the first run starts a new
    comparison (recorded with its reason, no alarm) instead of comparing against foreign rows.
  * the engine raises the alarm only for accounts whose comparison ran in this bar (a cached result is shown, not re-alarmed).
Reads and writes only state/ledger_stamps.json and reads state/lineage.json; no network, no money path."""
import os, json, time, hashlib
import numpy as np, pandas as pd

KEY = ['time', 'track', 'side', 'price', 'btc']
STAMPS = 'state/ledger_stamps.json'


def _tol(usd, mode):
    """the amount tolerance of stage 0: 1e-6 USD (D, V3, V4, V5) or max(5 cents, 0.2%) where interest revisions move amounts (V6, V7, controls)"""
    return np.full(len(usd), 1e-6) if mode == 'abs' else np.maximum(.05, .002 * np.abs(np.asarray(usd, float)))


def legacy(prev, new, mode='abs', track=False):
    """the stage-0 count, exactly: the old ledger sorted, the new one cut to its length; -1 when the new run has fewer rows"""
    p_ = prev.sort_values(KEY, kind='mergesort').reset_index(drop=True); n_ = new.iloc[:len(p_)]
    if len(n_) != len(p_): return -1
    m_ = (n_.time.values != p_.time.values) | (n_.side.values != p_.side.values)
    if track: m_ = m_ | (n_.track.values != p_.track.values)
    return int((m_ | (np.abs(n_.usd.values - p_.usd.values) > _tol(p_.usd.values, mode))).sum())


def _ns(s):
    """nanoseconds since 1970 whatever the unit the frame carries (pandas 2+ keeps s/ms/us/ns: a CSV read back and a frozen run's index may differ)"""
    if not len(s): return np.array([], dtype='int64')
    ix = pd.DatetimeIndex(pd.to_datetime(s, utc=True))
    try: ix = ix.as_unit('ns')
    except AttributeError: pass                          # pandas < 2: always nanoseconds
    return np.asarray(ix.asi8, dtype='int64')


def compare(prev, new, mode='abs', track=False):
    """the past decisions that moved between the old record (prev) and the new run (new): dict(changed, removed, added, compared, first, last).
    Only the new run's rows up to the old record's last time are the past; later rows are new decisions."""
    out = dict(changed=0, removed=0, added=0, compared=int(len(prev)), first=None, last=None)
    if prev is None or not len(prev): return out
    tp = _ns(prev.time); tn = _ns(new.time) if new is not None and len(new) else np.array([], dtype='int64'); last = int(tp.max()); out['last'] = str(pd.Timestamp(last, tz='UTC'))[:16]
    def groups(df, t):
        g = {}
        tr_ = df.track.astype(str).values if track else None
        for i, (ti, si, ui) in enumerate(zip(t, df.side.astype(str).values, df.usd.astype(float).values)):
            k = (int(ti), si, tr_[i] if track else '')
            g.setdefault(k, []).append(ui)
        return g
    P = groups(prev, tp); keep = tn <= last; N = groups(new[keep], tn[keep]) if len(tn) else {}
    rem = add = 0; first = None
    nan_last = lambda v: (v != v, v)                     # NaN amounts sorted last (Python's sort does not order NaN)
    for k in sorted(set(P) | set(N)):
        a = sorted(P.get(k, []), key=nan_last); b = sorted(N.get(k, []), key=nan_last); used = [False] * len(b); miss = 0
        tol = _tol(a, mode) if a else []; left = []
        for j, x in enumerate(a):
            hit = None
            for i, y in enumerate(b):
                if not used[i] and abs(y - x) <= tol[j]: hit = i; break
            if hit is None: left.append(x)
            else: used[hit] = True
        # an amount that is not a number (NaN) on either side cannot be said to have moved: stage 0's abs(new - old) > tol is False for it,
        # so the row is matched to one left over at the same time and side (the decision itself is there) instead of being counted twice
        for x in left:
            hit = next((i for i, y in enumerate(b) if not used[i] and (x != x or y != y)), None)
            if hit is None: miss += 1
            else: used[hit] = True
        extra = used.count(False)
        if miss or extra:
            rem += miss; add += extra; first = k[0] if first is None else min(first, k[0])
    out.update(removed=rem, added=add, changed=max(rem, add), first=None if first is None else str(pd.Timestamp(first, tz='UTC'))[:16])
    return out


def _rel(home, path):
    return os.path.relpath(os.path.abspath(path), os.path.abspath(home)).replace(os.sep, '/')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def load_stamps(home):
    try:
        d = json.load(open(os.path.join(home, *STAMPS.split('/')), encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except Exception: return {}


def stamp(home, path, start, rows=None):
    """after the engine wrote a ledger: its bytes' hash and the account's start, so a later start can tell its own file from one changed outside"""
    S = load_stamps(home); S[_rel(home, path)] = dict(sha=sha(path), start=None if start is None else str(start), rows=None if rows is None else int(rows), t=time.strftime('%Y-%m-%d %H:%M:%S'))
    p = os.path.join(home, *STAMPS.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True); tmp = p + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f: json.dump(S, f, ensure_ascii=False)
    os.replace(tmp, p)
    return S[_rel(home, path)]


def merged_into(home, rel):
    """the sources (name, version) whose lineage merge added rows to this file (state/lineage.json)"""
    try: L = json.load(open(os.path.join(home, 'state', 'lineage.json'), encoding='utf-8'))
    except Exception: return []
    return [f"{x.get('name') or '?'} {x.get('version') or ''}".strip() for x in (L.get('merged') or {}).values() if isinstance(x, dict) and ((x.get('added') or {}).get(rel) or 0) > 0]


def provenance(home, path, start):
    """(own, why): is the ledger on disk the one the engine wrote for this account's start? why (Hebrew) says what it is otherwise."""
    if not os.path.exists(path): return True, None
    rel = _rel(home, path); st = load_stamps(home).get(rel)
    if isinstance(st, dict) and st.get('sha'):
        if st.get('start') is not None and start is not None and str(st['start']) != str(start):
            return False, f"ההתחלה של החשבון השתנתה מאז שהפנקס נכתב ({st['start']} -> {start}): ההשוואה מתחילה מחדש"
        try: h = sha(path)
        except OSError: return True, None
        if h != st['sha']: return False, 'הפנקס השתנה מחוץ למנוע מאז שהמנוע כתב אותו (איחוד היסטוריה, שחזור, העתקה או עריכה): הוא לא הרשומה של החשבון הזה, וההשוואה מתחילה מחדש'
        return True, None
    src = merged_into(home, rel)
    if src: return False, f"הפנקס קיבל שורות מתיקיות קודמות באיחוד ההיסטוריה ({', '.join(src[:5])}; זה קרה לפני V0.11, היום האיחוד כבר לא ממזג פנקסים): הוא לא הרשומה של החשבון הזה, וההשוואה מתחילה מחדש"
    return True, None
