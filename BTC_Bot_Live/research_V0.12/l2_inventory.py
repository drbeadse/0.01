"""research_V0.12 batch L2, acceptance check K13 (PREREG-2 2.9 and section 3): the inventory of the earlier trials that V0.11's register
does not hold, rebuilt from the app snapshot, with its counts per family beside 2.9's planning values.

What 2.9 asks for. 'Earlier trials outside V0.11's register are added to N by lib from a table that L2 builds from (i) the BACKFILL lines
of app/trials.py, (ii) every row of TESTS in app/registry.py (74 rows; the factory's automatic rows are added too if registry.AUTO holds
any in the snapshot), each counted once, or by the number of cases its result names where it names one, and (iii) the charter's section 3
counts. A row that never ran (R36) does not count. Overlaps are removed explicitly.' This file builds that table; l2_accept.py writes it to
out/L2_earlier_trials.json in the acceptance run, and lib.earlier_trials() reads it.

How it is rebuilt (nothing is copied from 2.9 without a source behind it):
  * the planning values, the ids and their counts are parsed from PREREG.md itself (planning());
  * every registry row is read from the snapshot. Which list a row belongs to follows from the row's own `parts` field (GROUP_RULE), and the
    ids that rule gives must be the ids 2.9 names. A row's count is read from its own result text: a number of cases it names (NAMED), or
    the cases it reports one by one under their own labels where 2.9 counts them so (LABELLED); otherwise 1. A row whose result says that
    it was not run again counts 0;
  * the counts of the studies that are no registry row are read from their own files: research_9.9.24 (276 cells, the learner's 28 frames),
    research_9.3 (R38's 124 and R39's 54 cases), D12.1's lookbacks (V0.11), the charter;
  * overlaps. 9.9.24's cells hold BACKFILL's `frames28`, so CMR, which carries the cells, does not add the 28 again. R38 and R39 are inside
    tf28.md 1.2's 513 and are not counted a second time. The charter's 292 minute rules are part of its 348 variants (documented:
    zero_fee_edge.md, 348 = 56 + 292), so they are not added to them; whether the 348 overlap with `lab`'s 386 rules is documented nowhere,
    so both are counted, which can only raise N (2.9).
Beside each list, shown and not used: the total if every result that a row lists counted as a case of its own (LISTED).

It reads counts, ids and labels only: no return, score or test statistic. No S3 row, no network, no git; nothing is written by build().

Run (development):  python3 -I l2_inventory.py      (prints the table, writes cache/dev/accept/earlier_trials.json)"""
import sys; sys.dont_write_bytecode = True
import csv, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib

V011 = os.path.join(lib.ROOT, 'research_V0.11')
CHARTER = os.path.join(lib.NOTES, '00_charter.md')
ZERO_FEE = os.path.join(os.path.dirname(lib.NOTES), 'מחקר תחרותי לפי המטרה', 'zero_fee_edge.md')
GROUPS = ('harvest', 'direction', 'band_range', 'volatility', 'execution', 'frames28', 'b3_3_keys')
# which arms carry which lists (2.9's planning inventory and its Family N table): arms -> (family, lists, planning DSR N of that table)
ARMS = {'HV1, HV2, MV1, HVG, CML-F': ('F-SLEEVE', ('harvest',), 129), 'CMR': ('F-SLEEVE', ('harvest', 'direction'), 1482), 'TFB': ('F-DIST', ('band_range', 'frames28'), 109),
        'CMQ': ('F-DIST', ('band_range', 'frames28', 'b3_3_keys'), 113), 'TFR': ('F-VOL', ('volatility', 'frames28'), 95), 'TWF': ('F-EXEC', ('execution',), 25)}
# which BACKFILL lines enter a V0.11 family's DSR N (P 2.9's mapping; the lines by family name, and by their own name where two families share one)
BACKFILL_MAP = {'F-CRASH': (('tail', ''),), 'F-SLEEVE': (('range_buy', ''),), 'F-RISK': (('range_buy', ''), ('vol_cap', '')), 'F-EXEC': (('execution', ''),), 'F-SHORT': (('carry', ''),),
                'F-VOL': (('magnitude', ''),), 'F-DIST': (('magnitude', 'HAR magnitude mag_'),), 'F-FALLBACK': (), 'F-MULTI': ()}

# ------------------------------------------------------------------ the registry rows: their list, their count
def ran(t):
    """False for a row whose result says that it was not run again (R36, R43: answered by an earlier row)"""
    return 'לא הורץ שוב' not in t['result']

def parts(t): return set(t.get('parts') or ())

GROUP_RULE = {       # the list a row belongs to, from the row's own `parts` field
    'harvest': lambda t: bool(parts(t) & {'harvest', 'hv_gate'}),                                                       # the harvest ladder and its earlier buy gates
    'direction': lambda t: t['id'] == 'lab' or (bool(parts(t) & {'dir', 'steps', 'path'}) and 'sources' not in parts(t)),      # direction from price; a signal from other data (part `sources`) is none
    'band_range': lambda t: bool(parts(t) & {'fmap', 'levels', 'range', 'forecast'}),
    'volatility': lambda t: 'forecast' in parts(t),
    'execution': lambda t: 'exec' in parts(t) and 'harvest' not in parts(t)}

NAMED = (r'(\d+) כללים נבדקו', r'^0 מתוך (\d+)', r'^(\d+) מתוך \1 נכשלו', r'^0 מ-(\d+)', r'^כל (\d+) הגרסאות', r'^(\d+) גרסאות', r'^(\d+) צירופים', r'^עבר ל-(\d+) תכונות')      # 'N rules were tested', '0 of N', 'N of N failed', 'all N versions', 'N versions', 'N combinations', 'passed for N features'
LABELLED = {'R3b': (r'\d+ מנות: t', 3), 'R10': (r'(?:יום|שבוע):', 2), 'R12d': (r'\d+ שעות:', 2), 'R40': (r'[\d,]+(?= / | מול)', 3)}      # one result per case, each under its own label: lots; day and week; 4 and 24 hours; three shares
LISTED = {'R8': (r'[\d,]+(?= ו-| מול)', 2), 'R12': (r'-[\d.]+%', 2), 'R42': (r'שווה סיכון|תקרה 60%|קבוע 70/30', 3), 'R59': (r'הקציר|השורט בחצי', 2), 'R61': (r'\d%:', 2), 'R63': (r'פי \d:', 2),
          'R24': (r'\d+ ימים:', 2), 'R24b': (r'\d+ ימים:', 2), 'R53': (r'שעה:|\d שעות:', 2), 'R62': (r'(?:^|, |; )(?:דקה|יום|שבוע|חודש|מסלול:|5 דקות עד 4 שעות)|; 5 דקות עד 4 שעות', 6)}      # shown only: rows that list more results than the number of cases counted for them

INSIDE_513 = ('R38', 'R39')                # rows of the direction list that 2.9 counts through tf28.md 1.2, with the cases of their own result files

def count_of(t):
    """(count, how it is read) of a registry row by 2.9's rule, from its own result text; ValueError when a labelled row no longer reads as recorded"""
    if not ran(t): return 0, 'not run again (its result says so)'
    s = t['result'].replace('‎', '').replace('‏', '')
    for rx in NAMED:
        m = re.search(rx, s)
        if m: return int(m.group(1)), 'the number of cases its result names'
    if t['id'] in LABELLED:
        rx, n = LABELLED[t['id']]; k = len(re.findall(rx, s))
        if k != n: raise ValueError(f"registry row {t['id']}: {k} labelled cases in its result, {n} recorded")
        return n, 'the cases its result reports one by one'
    return 1, 'once'

def listed_of(t, n):
    """the count if every result the row lists were a case of its own (LISTED); shown beside the count, not used"""
    if t['id'] not in LISTED or not n: return n
    rx, want = LISTED[t['id']]; k = len(re.findall(rx, t['result'].replace('‎', '').replace('‏', '')))
    if k != want: raise ValueError(f"registry row {t['id']}: {k} listed results, {want} recorded")
    return max(n, k)

def registry_rows(R):
    """the rows of registry.TESTS and registry.AUTO of the snapshot as dicts: id, automatic, parts, ran, count, how, listed, lists"""
    out = []
    for auto, rows in ((False, R.TESTS), (True, R.AUTO)):
        for t in rows:
            n, how = count_of(t); g = [k for k, rule in GROUP_RULE.items() if n and rule(t)]
            r = dict(id=t['id'], automatic=auto, parts=sorted(parts(t)), ran=ran(t), count=n, how=how, listed=listed_of(t, n), lists=g)
            if t['id'] in INSIDE_513: r['counted_in'] = "tf28.md 1.2's 513, by the cases of its own file (other_sources); its count here is not added"
            out.append(r)
    return out


# ------------------------------------------------------------------ the planning values, parsed from PREREG.md
def planning(text=None):
    """2.9's planning inventory as PREREG.md writes it: {list: dict(total, ids {id: count})}, the 513's parts, and the keys planned per
    family (the bold totals of the Family N table)"""
    L = (text or open(lib.PREREG_FILE, encoding='utf-8').read()).splitlines(); line = lambda a: next(x for x in L if x.strip().startswith(a))
    num = lambda s: int(s.replace(',', '')); tok = r'(?<![\w-])(R\d+[a-z]?|M\d+|F\d)(?![\w-])'
    h = line('- **harvest rows**'); h = h[h.index('): ') + 3:]; ids = re.findall(tok, h); cases = dict(re.findall(r'(R\d+[a-z]?) \((\d+) cases\)', h))
    out = dict(harvest=dict(total=num(re.search(r'\*\*([\d,]+)\*\*', h).group(1)), ids={i: int(cases.get(i, 1)) for i in ids}))
    d = line('- **direction inventory**'); body = d[d.index(': ') + 2:]; five = re.search(r"513 \((\d+\.\d+\.\d+)'s (\d+) cells, its learner's (\d+) frames, R38's (\d+) cases, R39's (\d+) cases, BACKFILL `direction` (\d+)\); (.*)", body)
    rows = {k.strip('`'): int(v) for k, v in re.findall(r'(`lab`|(?<![\w-])(?:R\d+[a-z]?|F\d)) (\d+)(?![\d.]| cases)', five.group(7))}
    out['direction'] = dict(total=num(re.findall(r'\*\*([\d,]+)\*\*', body)[-1]), ids=rows, tf28=dict(cells=int(five.group(2)), learner=int(five.group(3)), R38=int(five.group(4)), R39=int(five.group(5)), backfill_direction=int(five.group(6)), total=513),
                            charter_variants=int(re.search(r"§3's (\d+) variants", body).group(1)), d12_1_lookbacks=int(re.search(r"D12\.1's (\d+) Zarattini lookbacks", body).group(1)))
    b = line('- **band and range rows**'); p = b.split('; **')
    for k, x in zip(('band_range', 'volatility', 'execution'), p): out[k] = dict(total=int(re.search(r'\*\*(\d+)\*\*', x).group(1)), ids={i: 1 for i in re.findall(tok, x)})
    f = line('- `frames28` ('); out['frames28'] = dict(total=int(re.search(r'`frames28` \((\d+)\)', f).group(1)), ids={}); out['b3_3_keys'] = dict(total=int(re.search(r"B3\.3's (\d+) keys", f).group(1)), ids={})
    keys = {}
    for x in L:
        m = re.match(r'\| (F-[A-Z]+)[^|]*\| (\d+) \| (.*?) \| ', x)
        if m and m.group(1) in ('F-SLEEVE', 'F-DIST', 'F-VOL', 'F-EXEC') and re.search(r'\*\*(\d+)\*\*$|= \*\*(\d+)\*\*|: \*\*(\d+)\*\*', m.group(3)): keys[m.group(1)] = dict(v011_dsr_n=int(m.group(2)), planned_keys=int(re.findall(r'\*\*(\d+)\*\*', m.group(3))[-1]))
    return dict(lists=out, keys=keys)


# ------------------------------------------------------------------ the studies that are no registry row, read from their own files
def other_sources():
    """[dict(source, count, ok, how)] of the counts 2.9 takes from outside the registry; each is read from the study's own file"""
    TR = lib.snap('trials'); TF = lib.snap('tf28'); out = []; rd = lambda *p: open(os.path.join(*p), encoding='utf-8').read()
    add = lambda source, count, ok, how: out.append(dict(source=source, count=int(count), ok=bool(ok), how=how))
    bf = lambda fam, name='': [b for b in TR.BACKFILL if b['family'] == fam and b['name'].startswith(name)]; n = lambda B: sum(int(b.get('n') or 1) for b in B)
    add('BACKFILL direction', n(bf('direction')), len(bf('direction')) == 2, 'trials.BACKFILL of the snapshot: two lines, n = 30 and 1')
    add('BACKFILL frames28', n(bf('frames28')), len(bf('frames28')) == 1, 'trials.BACKFILL of the snapshot: one line, n = 28')
    res, pre = rd(lib.ROOT, 'research_9.9.24', 'RESULTS.md'), rd(lib.ROOT, 'research_9.9.24', 'PREREG.md')
    m = re.search(r'(\d+) תאים נבדקו \((\d+) טווחים × (\d+) סוגי כניסה × (\d+) גדלי פקודה', res); q = re.search(r'cells = (\d+) frames x (\d+) entries x (\d+) sizes \+ (\d+) rolling frames x (\d+) sizes\s+= (\d+)', pre)
    c = [int(x) for x in q.groups()]; add('9.9.24 cells', m.group(1), int(m.group(1)) == c[5] == c[0] * c[1] * c[2] + c[3] * c[4], "research_9.9.24: RESULTS.md's count and PREREG.md's arithmetic (28 x 2 x 4 + 13 x 4)")
    k = int(re.search(r'הלומד על (\d+) הטווחים', res).group(1)); add("9.9.24 learner's frames", k, k == len(TF.NAMES), "research_9.9.24/RESULTS.md's section on the learner; the frames of the snapshot's tf28")
    for rid, f in (('R38', 'r9p.json'), ('R39', 'r9o.json')):
        with open(os.path.join(lib.ROOT, 'research_9.3', f), encoding='utf-8') as fh: k = len(json.load(fh)['cases'])
        add(f'{rid} cases', k, k > 0, f'research_9.3/{f}: the number of its cases (keys only)')
    with open(os.path.join(V011, 'out', 'D12', 'D12_1_lookbacks.csv'), encoding='utf-8', newline='') as fh:
        r = csv.reader(fh); i = next(r).index('lookback'); lb = {int(x[i]) for x in r}
    add('D12.1 lookbacks', len(lb), 20 in lb and min(lb) == 5 and max(lb) == 360, "research_V0.11/out/D12/D12_1_lookbacks.csv: the distinct lookbacks (that column only), 5 to 360 days with 20 among them; D12.1 is in the `deterministic` family, so no F-SLEEVE key holds them")
    ch = re.search(r'\((\d+) טווחים, (\d+) כללי דקה, (\d+) וריאנטים\)', rd(CHARTER)); a, b, v = (int(x) for x in ch.groups()); z = re.search(r'Per cost level (\d+) variants \((\d+) F1 \+ (\d+) F2-F4\)', rd(ZERO_FEE)); z = [int(x) for x in z.groups()]
    add('charter variants', v, z[0] == v == z[1] + z[2] and z[2] == b, "the charter's section 3 (348 variants); its 292 minute rules are part of them (zero_fee_edge.md: 348 = 56 + 292) and are not added; its 28 frames are 9.9.24's")
    add('charter minute rules (inside the variants)', 0, z[2] == b == 292, "292 rules, counted inside the 348 variants: a documented overlap")
    add('charter frames (9.9.24)', 0, a == n(bf('frames28')), '28 frames, the study that BACKFILL frames28 and the 276 cells hold: not counted twice')
    rows = lib.register_prefix_rows(); b33 = {}
    for x in rows:
        if str(x.get('name', '')).startswith('B3.3-'): b33.setdefault(x['key'], x)
    arms = [x for x in b33.values() if x['kind'] == 'test' and x['family'] == 'F-SLEEVE']
    add('B3.3 keys', len(arms), len(arms) == 4 and all(x['family'] == 'F-SLEEVE' for x in b33.values()), f"the V0.11 register: B3.3's four arms (kind test), as 2.9 counts them; with the {len(b33) - len(arms)} keys of its reruns (kind variant) the register holds {len(b33)}. CMQ's N is printed only")
    return out

def v011_n():
    """{family: (register keys, BACKFILL trials mapped to it by P 2.9, their sum = V0.11's DSR N)} from the register copy and the snapshot's BACKFILL"""
    TR = lib.snap('trials'); T = TR.Trials(lib.OUT); T.path = lib.REGISTER; T._rows = lib.register_prefix_rows(); out = {}
    for f, m in BACKFILL_MAP.items():
        k = T.count(f); b = sum(int(x.get('n') or 1) for x in TR.BACKFILL if any(x['family'] == fam and x['name'].startswith(nm) for fam, nm in m)); out[f] = (k, b, k + b)
    return out


# ------------------------------------------------------------------ the table
V011_DSR_N = {'F-CRASH': 33, 'F-SLEEVE': 37, 'F-RISK': 77, 'F-FALLBACK': 68, 'F-EXEC': 18, 'F-SHORT': 3, 'F-VOL': 58, 'F-DIST': 65, 'F-MULTI': 11}      # R 1.6 (PREREG-2 A-1)

def build():
    """the table (nothing is written): every registry row with its list and count, the other sources, each list's rebuilt count beside
    2.9's planning value, the counts per family and arm, and the checks. ok: every row is classified, every list holds exactly the rows
    2.9 names, every count is read from its source, no overlap is counted twice"""
    R = lib.snap('registry'); P = planning(); rows = registry_rows(R); src = other_sources(); S = {x['source']: x for x in src}; by = {r['id']: r for r in rows}; lists = {}; pl = P['lists']
    for g in ('harvest', 'band_range', 'volatility', 'execution'):
        mine = {r['id']: r['count'] for r in rows if g in r['lists']}
        lists[g] = dict(count=sum(mine.values()), rows=mine, listed=sum(r['listed'] for r in rows if g in r['lists']), same_rows_as_2_9=set(mine) == set(pl[g]['ids']), same_counts_as_2_9=mine == pl[g]['ids'])
    # the direction inventory: tf28.md 1.2's five studies, the registry's rows (R38 and R39 are inside the first), the charter's variants, D12.1's lookbacks
    five = {'9.9.24 cells': 'cells', "9.9.24 learner's frames": 'learner', 'R38 cases': 'R38', 'R39 cases': 'R39', 'BACKFILL direction': 'backfill_direction'}; tf = pl['direction']['tf28']
    mine = {r['id']: r['count'] for r in rows if 'direction' in r['lists']}; own = {k: v for k, v in mine.items() if k not in INSIDE_513}; extra = {k: S[k]['count'] for k in ('charter variants', 'D12.1 lookbacks')}; fs = {k: S[k]['count'] for k in five}
    lists['direction'] = dict(count=sum(fs.values()) + sum(own.values()) + sum(extra.values()), rows=own, other=dict(fs, **extra), listed=sum(fs.values()) + sum(by[k]['listed'] for k in own) + sum(extra.values()),
                              same_rows_as_2_9=set(own) == set(pl['direction']['ids']) and set(INSIDE_513) <= set(mine), same_counts_as_2_9=own == pl['direction']['ids'] and all(fs[k] == tf[v] for k, v in five.items()) and sum(fs.values()) == tf['total']
                              and extra == {'charter variants': pl['direction']['charter_variants'], 'D12.1 lookbacks': pl['direction']['d12_1_lookbacks']} and by['R38']['count'] == fs['R38 cases'])
    for g, s in (('frames28', 'BACKFILL frames28'), ('b3_3_keys', 'B3.3 keys')): lists[g] = dict(count=S[s]['count'], rows={}, listed=S[s]['count'], same_rows_as_2_9=True, same_counts_as_2_9=S[s]['count'] == pl[g]['total'])
    for g in GROUPS: lists[g].update(planning=pl[g]['total'], equal=lists[g]['count'] == pl[g]['total'])
    v11 = v011_n(); arms = {}
    for a, (fam, use, want) in ARMS.items():
        e = sum(lists[g]['count'] for g in use); k = P['keys'][fam]; arms[a] = dict(family=fam, lists=list(use), earlier_trials=e, v011_dsr_n=v11[fam][2], keys_planned_in_2_9=k['planned_keys'], planning_n_from_the_parts=v11[fam][2] + k['planned_keys'] + e, planning_n_of_2_9=want)
    free = [dict(id=r['id'], parts=r['parts'], count=r['count'], ran=r['ran']) for r in rows if not r['lists']]
    checks = dict(rows=len(rows), registry_rows=len(R.TESTS), automatic_rows=len(R.AUTO), ids_distinct=len(by) == len(rows), rows_as_2_9_says=len(R.TESTS) == 74, never_ran=[r['id'] for r in rows if not r['ran']], every_source_read=all(x['ok'] for x in src),
                  lists_hold_the_rows_2_9_names=all(v['same_rows_as_2_9'] for v in lists.values()), counts_as_2_9=all(v['same_counts_as_2_9'] for v in lists.values()), automatic_rows_in_a_list=sum(bool(r['lists']) for r in rows if r['automatic']),
                  v011_n_as_r_1_6={f: v[2] for f, v in v11.items()} == V011_DSR_N and all(P['keys'][f]['v011_dsr_n'] == v11[f][2] for f in P['keys']) and len(P['keys']) == 4, arm_n_as_2_9=all(x['planning_n_from_the_parts'] == x['planning_n_of_2_9'] for x in arms.values()))
    ok = bool(checks['ids_distinct'] and checks['every_source_read'] and checks['lists_hold_the_rows_2_9_names'] and checks['v011_n_as_r_1_6'] and set(checks['never_ran']) == {'R36', 'R43'} and sum(1 for r in rows if r['ran'] and r['count'] < 1) == 0)
    return dict(item='K13: the earlier trials outside V0.11\'s register (PREREG-2 2.9), rebuilt from the app snapshot', lists=lists, arms=arms, registry_rows=rows, in_no_list=free, other_sources=src,
                v011_dsr_n={f: dict(register_keys=v[0], backfill=v[1], dsr_n=v[2]) for f, v in v11.items()}, checks=checks, equal_to_planning={g: lists[g]['equal'] for g in GROUPS}, ok=ok,
                app_snapshot_sha256=lib.sha256_file(lib.SNAP_HASHES), prereg_sha256=lib.sha256_file(lib.PREREG_FILE),
                note=('counts only. `count` is the number that enters N; `listed` is shown and not used, for the rows of the lists: the count if every result a row lists were a case of its own. A row in no list is a study that no family of 2.9 names (the core, the margin short, '
                      'the planner, the protective exits, funding and other signals that are not the price, measurements). planning_n_from_the_parts repeats the arithmetic of the Family N table of 2.9; the bar N that binds is the one L2 writes to out/power.csv'))

def line(t):
    """the pass line of K13: counts and booleans"""
    L = t['lists']; c = t['checks']; s = lambda g: f"{L[g]['count']:,} (2.9: {L[g]['planning']:,})"
    return (f"rebuilt from the snapshot: {c['registry_rows']} rows of registry.TESTS and {c['automatic_rows']} of registry.AUTO, {len(c['never_ran'])} of them never ran again ({', '.join(c['never_ran'])}) and count 0; every row is in the list its own parts name or in none "
            f"({len(t['in_no_list'])} in none), and each list holds exactly the rows 2.9 names {c['lists_hold_the_rows_2_9_names']}; every count is read from its source {c['every_source_read']}. F-SLEEVE harvest arms: harvest rows {s('harvest')}; CMR also the direction inventory "
            f"{s('direction')}; F-DIST: band and range rows {s('band_range')}; F-VOL: volatility rows {s('volatility')}; F-EXEC: execution rows {s('execution')}; frames28 {s('frames28')} for CMQ, TFR and TFB (CMR's is inside the inventory); B3.3's keys for CMQ {s('b3_3_keys')}. "
            f"Every list equals its planning value {all(t['equal_to_planning'].values())}; V0.11's DSR N per family (register keys and mapped BACKFILL lines) as R 1.6 {c['v011_n_as_r_1_6']}; the planning N of 2.9's table follows from the parts for all {len(t['arms'])} arm groups {c['arm_n_as_2_9']}")

def main():
    t = build(); d = os.path.join(lib.CACHE, 'dev', 'accept'); os.makedirs(d, exist_ok=True)
    for r in t['registry_rows']: print(f"[K13] {r['id']:<4} {'' if r['ran'] else '(not run) '}count {r['count']} ({r['how']}); listed {r['listed']}; parts {','.join(r['parts'])}; lists {','.join(r['lists']) or '-'}")
    for x in t['other_sources']: print(f"[K13] {x['source']}: {x['count']} {'ok' if x['ok'] else 'NOT AS EXPECTED'}: {x['how']}")
    for g, v in t['lists'].items(): print(f"[K13] {g}: {v['count']:,} rebuilt, {v['planning']:,} in 2.9, equal {v['equal']}; if every listed result counted {v['listed']:,}")
    for a, v in t['arms'].items(): print(f"[K13] {a} ({v['family']}): earlier trials {v['earlier_trials']:,}; N from the parts {v['planning_n_from_the_parts']:,}, in 2.9 {v['planning_n_of_2_9']:,}")
    print('[K13]', t['checks']); print(f"[K13] {'PASS' if t['ok'] else 'FAIL'} K13: {line(t)}")
    with open(os.path.join(d, 'earlier_trials.json'), 'w', encoding='utf-8') as f: json.dump(t, f, indent=1, ensure_ascii=False)
    return 0 if t['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
