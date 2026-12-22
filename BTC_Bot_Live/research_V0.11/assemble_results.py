"""Assemble research_V0.11/RESULTS.md from every out/*/RESULTS_*.md (PREREG.md section 1 order) and apply the program-level steps.

What it does (no test is run, no market data, S3 or forward data is read, no trial is registered, no verdict is re-chosen):
  1. checks PREREG.md against out/prereg.sha256 (before and after writing);
  2. copies, verbatim, each batch file's verdict, summary/outcome, family-test, consequence and verification-log sections, demoting
     their headings, and indexes every deviation id (D-...) of its deviation section with its first words (full text stays in the
     batch file);
  3. counts the trials of out/trials.jsonl with app/trials.py's count() semantics (a key counts once, 'proposed' lines do not count),
     per family, with the trials.BACKFILL lines mapped to families as PREREG 2.9 fixes them, and lists every key (2.9);
  4. computes two pieces of arithmetic on p-values printed in the batch files: the final F-CRASH-wide Holm with B8.4-tail at its run p,
     and the Holm across the families' gate p-values (2.8 (iii); construction in D-RES-2);
  5. writes RESULTS.md and out/assembly/assembly.json.
The program-level text (sections 1 and 4-7 of RESULTS.md) is written here by hand from the batch files; every number in it is quoted
from a batch file or computed in steps 3-4.
"""
import hashlib, json, os, re, sys, collections, time

R = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(R, 'out')
PREREG = os.path.join(R, 'PREREG.md')


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        h.update(f.read())
    return h.hexdigest()


def check_prereg():
    want = open(os.path.join(OUT, 'prereg.sha256'), encoding='utf-8').read().split()[0]
    got = sha(PREREG)
    if got != want:
        sys.exit('PREREG.md hash mismatch: %s vs %s' % (got, want))
    return got


# PREREG section 1 order (the batch table), D5b after D5
BATCHES = [
    ('L', 'L/RESULTS_L.md', 'the shared library (lib.py) and L.1 gap_verify_added_direction_notes-H4'),
    ('B1', 'B1/RESULTS_B1.md', 'crash model: price/vol and implied-vol layers (crash_tail_model-H1, -H2, -H8, -H5)'),
    ('B2', 'B2/RESULTS_B2.md', 'crash model: crypto flags and the Crypto Carry replication (crash_tail_model-H4, derivatives_positioning-H12V, onchain_valuation-H1, sentiment_attention_news-H2)'),
    ('B3', 'B3/RESULTS_B3.md', 'crash gating of short-vol sleeves, sleeve risk controls, core partial cut (crash_tail_model-H6, -H7, tricks_lore-H4, sizing_risk_drawdown-H6)'),
    ('B4', 'B4/RESULTS_B4.md', 'core risk overlays, sleeve-limit firing audit, core claim (sizing_risk_drawdown-H1, tricks_lore-H7, trend_momentum-H1, books_crypto-H11V, methodology-H6)'),
    ('B5', 'B5/RESULTS_B5.md', 'execution fidelity on CEX.IO quotes (execution_small-H1, -H2, -H3, microstructure_orderflow-H4, -H6, venue_counterparty_risk-H2)'),
    ('B6', 'B6/RESULTS_B6.md', 'the short leg at real venues (venue_decision_integrated-H1, volatility_regimes-H4; short_leg_small_venue-H3, instruments_venues-H11V, -H12V)'),
    ('B7', 'B7/RESULTS_B7.md', 'volatility, distribution and band forecasts (volatility_regimes-H1, -H3, forecast_science-H1, -H2, -H4, -H6)'),
    ('B8', 'B8/RESULTS_B8.md', 'HAR add-ons from data on disk (onchain_valuation-H13V, seasonality_calendar-H4, -H16V, books_crypto-H13V)'),
    ('B9', 'B9/RESULTS_B9.md', 'HAR add-ons from new public downloads (microstructure_orderflow-H11V, sentiment_attention_news-H1, forward_data_plan-H2)'),
    ('B10', 'B10/RESULTS_B10.md', 'multi-asset trend at matched risk (multi_asset-H8, -H1V, -H2V, books_systematic-H8)'),
    ('D1', 'D1/RESULTS_D1.md', 'deposit policy (deposits_custody_tax-H1, -H2, -H3, out_of_box-H5)'),
    ('D2', 'D2/RESULTS_D2.md', 'tax lots and after-tax comparisons, generic rule types (gap_after_tax_goal_by_rule_type-H1, -H3, -H5, deposits_custody_tax-H5, out_of_box-H7)'),
    ('D3', 'D3/RESULTS_D3.md', 'custody, venue-loss math, venue alarms (deposits_custody_tax-H6, venue_counterparty_risk-H1, -H3, continuous_learning-H8)'),
    ('D4', 'D4/RESULTS_D4.md', 'short-leg cost screens and venue data (instruments_venues-H13V, -H5, short_leg_small_venue-H5, forward_data_plan-H7, goal_feasibility-H5)'),
    ('D5', 'D5/RESULTS_D5.md', 'forward-test machinery A (methodology-H1, -H2, -H3, -H14V, -H15V, -H17V)'),
    ('D5b', 'D5b/RESULTS_D5b.md', 'forward-vault power and MDE per family (post-B step of D5)'),
    ('D6', 'D6/RESULTS_D6.md', 'forward-test machinery B (methodology-H4, -H5, -H9, -H10, continuous_learning-H10V, -H11V)'),
    ('D7', 'D7/RESULTS_D7.md', 'monitors and simulator calibration (continuous_learning-H12V, goal_feasibility-H3, sizing_risk_drawdown-H8V, gap_verify_added_direction_notes-H2)'),
    ('D8', 'D8/RESULTS_D8.md', 'order-path guards under injected faults (rule_enforcement_reliability-H1, -H14V, -H15V, -H8V, patents_formal-H7, -H10V)'),
    ('D9', 'D9/RESULTS_D9.md', 'fail policy, restart and reconcile guards (rule_enforcement_reliability-H2, -H6, -H7, oss_bots_architecture-H9V, -H10V, patents_formal-H11V)'),
    ('D10', 'D10/RESULTS_D10.md', 'data-integrity and price guards (rule_enforcement_reliability-H3, -H4V, patents_formal-H6, -H9V, -H13V, oss_bots_architecture-H4)'),
    ('D11', 'D11/RESULTS_D11.md', 'execution and rounding simulations (execution_small-H4, patents_formal-H8, tricks_lore-H10, -H11V, books_systematic-H6V, sizing_risk_drawdown-H4)'),
    ('D12', 'D12/RESULTS_D12.md', 'diagnostics: core and trend (trend_momentum-H3V, -H7, -H9V, ml_forecasting-H9, books_systematic-H12V)'),
    ('D13', 'D13/RESULTS_D13.md', 'diagnostics: data integrity and gates (volatility_regimes-H11V, -H12V, ml_forecasting-H14V, onchain_valuation-H14V)'),
    ('D14', 'D14/RESULTS_D14.md', 'diagnostics: on-chain pruning and timing luck (onchain_valuation-H9, -H12, -H15V, books_systematic-H9V)'),
]
EXTRA_FILES = ['D2/RESULTS_D2_text.md']   # a partial duplicate of RESULTS_D2.md (its sections from line 296 on, without trial records)

# verification-log outcome per batch, written by hand from each batch's verification log (section 2 prints the logs verbatim)
VLOG = {
    'L': 'adversarial verification: 2 serious, 8 minor findings; fixed before any B batch ran (power table rebuilt for B3.4 / B8.2-guard in their own worlds, trial wrapper extended to 32 entry points); no power label changed; A5 reading decided by the coordinator (D-L19)',
    'B1': '4 minor; lib.split_assets unit bug fixed by a corrected copy, B1.1 and B1.4 rerun as counted variants; no verdict changed; D-B1-3 reading still awaits approval (the arm fails either way)',
    'B2': '4 minor (+1 found in the fix round); B2.4 rerun under the from-origin event (co-primary) and B2.1 era Brier added; no verdict changed',
    'B3': '6 minor; B3.3 minimum-order bug fixed and its 4 arms rerun as counted variants; no verdict changed (every B3 arm fails)',
    'B4': 'fix round 1 (self-found, B4.2 sleeve metric) and fix round 2 (8 minor: F-SLEEVE gate on the union, B4.4 input audit, B4.5 block check); no verdict changed',
    'B5': '3 minor; B5.1 D_nf arms rerun with the PREREG static limit; no verdict changed',
    'B6': '1 serious, 5 minor; B6.5 split-vs-single-venue comparator matched and rerun; B6.3 recorded ADL-exposed (was: not decidable); no B6.1, B6.2 or B6.4 verdict changed; one read-only git status by the operator disclosed',
    'B7': 'fix round 1 (B7.6 logistic bug) and fix round 2 (adversarial: B7.6 label-closure fix, B7.5 phase robustness, B7.1 j1/j2 on the 2.3 windows); no verdict changed; B7.5-4h status stays passed but is labelled not robust across phases',
    'B8': '3 minor; guard relabelled not run (gated), B8.3 alternative reading stated and not adopted; no verdict changed',
    'B9': '4 minor; B9.1-s2 relabelled not run (gated by stage 1); no verdict or registered number changed',
    'B10': '8 minor; timing, fixed-lot and rebalance-cost readings run as counted variants; no verdict changed; one read-only git status by the operator disclosed',
    'D1': 'fix round 1 (6 minor; D1.3 rerun) and fix round 2 (D1.2 ratio path rerun, complete cross-family Holm); no verdict changed',
    'D2': 'fix round 1 (6 minor; 2.6 minimum-order variant) and fix round 2 (D2.5 verdict cells only); no verdict changed',
    'D3': 'fix round 1 (lib.cex_quotes staleness bug; D3.4 rerun) and fix round 2 (6 minor; D3.1 (iii) on expected values, D3.3 Monte Carlo replicates); no verdict changed',
    'D4': '1 serious, 5 minor; **D4.3-a changed from PASSED to FAILED** under the realized reading of the 2023-03-11 mark (coordinator or architect may overrule); labels of D4.4 and D4.5 corrected',
    'D5': 'verification round 2: 1 serious (null-construction dependence, chosen after run 1 was read) and minor findings; joint-world bug fixed and every arm rerun; construction sensitivity reported; D5.2 and D5.3 adoptions marked for owner or architect review',
    'D5b': 'two rounds; round 1 census and wording, round 2 plan rescaled to the in-sample (long-run) scale as one counted variant; the label (forward-descriptive) did not change',
    'D6': '2 serious, 4 minor; D6.1 (c) relabelled not met; exposure-alignment bug fixed and D6.1 and D6.6 rerun as counted variants; the switch to Holm stands',
    'D7': '7 minor; documentation only, nothing rerun, no number or verdict changed',
    'D8': '8 minor; D8.1, D8.2 and a D8.4 transit probe rerun as counted variants; no verdict changed; literal readings labelled not met',
    'D9': 'fix round 1 (D9.1 Coin Metrics rule bug: failed -> passed, pending sign-off) and fix round 2 (**D9.4 pass withdrawn -> failed** under a multi-kill harness; GuardStoreFix2 passes, pending sign-off)',
    'D10': 'fix round 1: D10.4 reference-robustness bug fixed and rerun; the composite reference (H12V) adoption withdrawn; D10.2 diagnostics; no other verdict changed',
    'D11': '6 minor; no entry rerun; D11.1 labelled inconclusive (registered status failed is mechanical); cross-family Holm completed',
    'D12': 'fix round 1 (D12.1 zero-variance bug, counted rerun) and fix round 2 (5 minor; studentized CI for D12.1, D12.4 rerun with the Coin Metrics S3 window for p9_dir0e); no verdict changed',
    'D13': 'minor findings; EGARCH optimizer bug fixed and D13.1 rerun as a counted variant; reading dependence of the ABSENT label disclosed; no verdict changed',
    'D14': 'fix round 1: **D14.4 (b) changed from passed to failed** after the construction fix (one account with tranches re-sized to 1/4); other verdicts unchanged',
}

INCLUDE = re.compile(r'^(Summary|Verdicts?|Outcome|Family|Consequences|Verification log|Owner summary|Coordinator decision|'
                     r'Vault spec fields|Acceptance checks|D6\.4 )')
DEVSEC = re.compile(r'^(Deviation|Choices)')
DEVID = re.compile(r'(D-(?:L\d+|[A-Z][A-Za-z0-9]*-R?\d+))')


def sections(text):
    L = text.split('\n')
    heads = [(i, l) for i, l in enumerate(L) if l.startswith('## ')]
    pre = L[:heads[0][0]] if heads else L
    out = []
    for k, (i, l) in enumerate(heads):
        j = heads[k + 1][0] if k + 1 < len(heads) else len(L)
        out.append((l[3:].strip(), L[i + 1:j]))
    return pre, out


def demote(lines, by=2):
    """add `by` levels to markdown headings outside code fences"""
    out, fence = [], False
    for l in lines:
        if l.lstrip().startswith('```'):
            fence = not fence
        if not fence and re.match(r'#{1,6} ', l):
            l = '#' * by + l
        out.append(l)
    # trim blank edges
    while out and not out[0].strip():
        out.pop(0)
    while out and not out[-1].strip():
        out.pop()
    return out


def dev_index(body):
    seen, out = set(), []
    for l in body:
        if l.startswith('  '):          # continuation lines of docstring blocks
            continue
        s = l.strip().lstrip('-*|` ').replace('**', '')
        m = DEVID.search(s[:60])
        if not m:
            continue
        did = m.group(1)
        if did in seen:
            continue
        seen.add(did)
        rest = s[m.end():].lstrip(' |.:').rstrip(' |')
        pre = s[:m.start()].strip(' (')
        if rest.startswith(')'):
            rest = rest.lstrip(').: ')
            if pre:
                rest = pre + ': ' + rest
        rest = re.sub(r'\s+', ' ', rest)
        if len(rest) > 170:
            cut = rest[:170].rsplit(' ', 1)[0]
            rest = cut + ' ...'
        out.append((did, rest.replace('|', '/')))
    return out


def holm(p):
    """Holm-adjusted p-values (step-down, monotone, capped at 1), same order as p"""
    m = len(p)
    order = sorted(range(m), key=lambda i: p[i])
    adj = [0.] * m
    run = 0.
    for r, i in enumerate(order):
        run = max(run, min(1., (m - r) * p[i]))
        adj[i] = run
    return adj


# ---------------------------------------------------------------- trials (2.9)
PLANNED = collections.OrderedDict([
    ('F-CRASH', '21 (+2 earlier: V0.06 test 7, in BACKFILL `tail`)'),
    ('F-SLEEVE', '16 (+1 descriptive replay; +9 M* composition choices)'),
    ('F-RISK', '6 (+4 descriptive component runs; +21 + 44 core-shape gate trials)'),
    ('F-FALLBACK', '3 (+21 + 44 core-shape gate trials)'),
    ('F-CORECLAIM', '10 runs (descriptive)'),
    ('F-EXEC', '12'),
    ('F-SHORT', '2'),
    ('F-VOL', '33 (+3 C11 DVOL horizons; V0.06 test 6 in BACKFILL `magnitude`)'),
    ('F-DIST', '28'),
    ('F-MULTI', '3'),
    ('descriptive', '5'),
    ('deterministic', '77 entries (more where arms are listed) + D5b one per planned family (0 planned)'),
])
BACKFILL_MAP = {   # PREREG 2.9: BACKFILL family -> (V0.11 families, n used)
    'F-CRASH': [('tail', 'V0.06 test 7', 2)],
    'F-SLEEVE': [('range_buy', 'V0.06 test 4', 1)],
    'F-RISK': [('range_buy', 'V0.06 test 4', 1), ('vol_cap', 'V0.06 test 5', 1)],
    'F-EXEC': [('execution', 'V0.05 smart entry', 1)],
    'F-SHORT': [('carry', 'V0.05 cash and carry', 1)],
    'F-VOL': [('magnitude', 'V0.06 test 6 (n = 7)', 7), ('magnitude', 'mag_1d (V0.05)', 1), ('magnitude', 'mag_7d (V0.05)', 1)],
    'F-DIST': [('magnitude', 'mag_1d (V0.05)', 1), ('magnitude', 'mag_7d (V0.05)', 1)],
}


def trials():
    P = os.path.join(OUT, 'trials.jsonl')
    rows = [json.loads(l) for l in open(P, encoding='utf-8') if l.strip()]
    first, final, srv, nv = collections.OrderedDict(), {}, {}, {}
    for r in rows:
        if r.get('status') == 'proposed':
            continue
        k = r['key']
        first.setdefault(k, r)
        final[k] = r
        if r.get('sr') is not None:
            srv[k] = r['sr']
        if r.get('n') is not None:
            nv[k] = r['n']

    def earlier(k):
        r = first[k]
        return k.startswith('earlier|') or 'earlier trial' in (r.get('note') or '') or 'earlier/choice' in (r.get('name') or '')

    fam = collections.OrderedDict()
    for k, r in first.items():
        fam.setdefault(r['family'], []).append(k)
    stats = collections.OrderedDict()
    for f, ks in fam.items():
        st = collections.Counter(final[k]['status'] for k in ks)
        stats[f] = dict(keys=len(ks), earlier=sum(earlier(k) for k in ks),
                        tests=sum(first[k]['kind'] == 'test' for k in ks),
                        variants=sum(first[k]['kind'] == 'variant' and not earlier(k) for k in ks),
                        final=dict(st))
    listing = [dict(key=k[:16], kind=first[k]['kind'], family=first[k]['family'], name=first[k]['name'],
                    status=final[k]['status'], sr=srv.get(k), n=nv.get(k), t=first[k]['t']) for k in first]
    vault = [dict(t=first[k]['t'], name=first[k]['name']) for k in first if first[k]['kind'] == 'vault_open']
    return dict(lines=len(rows), keys=len(first), stats=stats, listing=listing, vault=vault)


# ---------------------------------------------------------------- p-value arithmetic (2.8)
FCRASH_P = collections.OrderedDict([   # out/B2/RESULTS_B2.md (fix round 1) with B8.4-tail at its run p (out/B8/RESULTS_B8.md)
    ('B1.1-F3F4', 0.1900), ('B1.1-F4b', 0.0004), ('B1.2-bottom', 0.2667), ('B1.2-top', 0.2595), ('B1.3', 1.0),
    ('B1.4-drop3sd-E7', 0.3763), ('B1.4-drop3sd-E30', 0.7223), ('B1.4-oiflush-E7', 1.0), ('B1.4-oiflush-E30', 0.0016),
    ('B2.1-F7', 0.8640), ('B2.1-F30', 0.9926), ('B2.2-BTC-skew1m', 0.5396), ('B2.2-BTC-skew3m', 0.2232), ('B2.2-BTC-ret1m', 0.6567),
    ('B2.2-BTC-ret3m', 0.3295), ('B2.2-ETH-skew1m', 0.3003), ('B2.2-ETH-skew3m', 0.5971), ('B2.3', 0.5747), ('B2.4-A', 0.7694),
    ('B2.4-B', 0.7021), ('B8.4-tail', 0.0942), ('B2.4-A-fromorigin', 0.6795), ('B2.4-B-fromorigin', 0.1832),
])
FAMILY_GATE = [   # (family, gate p, what it is, source)
    ('F-RISK', 0.0002, 'SPA gate, largest over windows (S1 0.0002, S2 0.0000)', 'out/B4/RESULTS_B4.md'),
    ('F-SLEEVE', 0.0108, 'SPA gate on the union of 25 cells, largest over windows (S1 0.0100, S2 0.0108)', 'out/B4/RESULTS_B4.md (fix round 2)'),
    ('F-SHORT', 0.1688, 'SPA gate, largest over windows (S1 0.1688, S2 0.0938)', 'out/B6/RESULTS_B6.md'),
    ('F-MULTI', 0.5398, 'SPA gate, largest over windows (S1 0.4258, S2 0.5398)', 'out/B10/RESULTS_B10.md'),
    ('F-FALLBACK', 1.0, 'smallest Holm-adjusted member p (B4.4-PL 1.0000, B4.4-VWAP 1.0000)', 'out/B4/RESULTS_B4.md'),
    ('F-CRASH', 0.0352, 'smallest F-CRASH-wide Holm p in the direction a pass needs (B1.4-oiflush-E30; B1.1-F4b 0.0092 is in the harmful direction)', 'computed here (table 1.3a)'),
    ('F-VOL', 0.0499, 'smallest final F-VOL Holm p over 32 passable members (B8.3-holiday)', 'out/B9/RESULTS_B9.md'),
    ('F-DIST', 0.0018, 'smallest F-DIST Holm p, largest over S1 and S2 (B7.3-mag_1d_cal-platt; B7.5-4h 0.0224)', 'out/B7/RESULTS_B7.md'),
    ('F-EXEC', 0.0012, 'smallest F-EXEC Holm p (B5.1-policy)', 'out/B5/RESULTS_B5.md'),
]


def fmt(x, d=4):
    return 'n/a' if x is None else ('%.*f' % (d, x))


def esc(s):
    return str(s).replace('|', '\\|').replace('\n', ' ')


def main():
    h0 = check_prereg()
    T = trials()
    fc_adj = holm(list(FCRASH_P.values()))
    fg_adj = holm([g[1] for g in FAMILY_GATE])

    # ---------------- batch extracts
    files = {}
    parts = []
    devcount = collections.OrderedDict()
    for bid, rel, title in BATCHES:
        p = os.path.join(OUT, rel)
        text = open(p, encoding='utf-8').read()
        files[rel] = dict(sha256=sha(p), bytes=len(text.encode('utf-8')), prereg_cited=('full' if h0 in text else ('first 16 hex' if h0[:16] in text else 'no')))
        pre, secs = sections(text)
        parts.append('')
        parts.append('### 2.%d Batch %s: %s' % (len(devcount) + 1, bid, title))
        parts.append('')
        parts.append('Source: `out/%s` (SHA-256 %s..., %d bytes; cites the PREREG hash: %s). Verification-log outcome: %s.' % (
            rel, files[rel]['sha256'][:16], files[rel]['bytes'], files[rel]['prereg_cited'], VLOG[bid]))
        devs = []
        for name, body in secs:
            if INCLUDE.match(name):
                parts.append('')
                parts.append('#### %s (%s, verbatim)' % (name, bid))
                parts.append('')
                parts.extend(demote(body, 2))
            if DEVSEC.match(name):
                devs.extend(dev_index(body))
        devcount[bid] = len(devs)
        parts.append('')
        parts.append('#### Deviations of %s (index: id and first words; full text under "Deviations" in `out/%s`)' % (bid, rel))
        parts.append('')
        if devs:
            for did, rest in devs:
                parts.append('- %s %s' % (did, rest))
        else:
            parts.append('- none listed')
    for rel in EXTRA_FILES:
        p = os.path.join(OUT, rel)
        tx = open(p, encoding='utf-8').read()
        files[rel] = dict(sha256=sha(p), bytes=os.path.getsize(p), prereg_cited=('full' if h0 in tx else ('first 16 hex' if h0[:16] in tx else 'no (fragment)')))
    batch_text = '\n'.join(parts)

    # ---------------- trial tables
    S = T['stats']
    fam_rows = []
    order = list(PLANNED.keys()) + ['vault_2025', 'infrastructure']
    for f in order:
        s = S.get(f, dict(keys=0, earlier=0, tests=0, variants=0, final={}))
        bf = BACKFILL_MAP.get(f, [])
        bfn = sum(x[2] for x in bf)
        bft = '; '.join('`%s` %s: %d' % x for x in bf) if bf else '-'
        if f == 'vault_2025':
            bft, bfn = '4 counted openings (9.9.24, V0.03, V0.05, V0.06): not in any N, they feed D6.3', 0
        nN = (s['keys'] + bfn) if f.startswith('F-') and f != 'F-CORECLAIM' else None
        fin = ', '.join('%s %d' % (k, v) for k, v in sorted(s['final'].items()))
        fam_rows.append('| %s | %s | %d | %d | %d | %d | %s | %s | %s |' % (
            f, PLANNED.get(f, '-'), s['keys'], s['tests'], s['variants'], s['earlier'], fin, bft,
            str(nN) if nN is not None else '-'))
    tot = T['keys']
    infra = S.get('infrastructure', {}).get('keys', 0)
    vo = S.get('vault_2025', {}).get('keys', 0)
    earl = sum(s['earlier'] for s in S.values())
    own = tot - infra - vo - earl
    hyp_tests = sum(s['tests'] for f, s in S.items() if f not in ('infrastructure', 'vault_2025'))
    hyp_var = sum(s['variants'] for f, s in S.items() if f not in ('infrastructure', 'vault_2025'))

    trial_list = ['| # | key (first 16) | kind | family | name | final status | sr | n |', '|---|---|---|---|---|---|---|---|']
    for i, r in enumerate(T['listing'], 1):
        nm = esc(r['name'])
        if len(nm) > 110:
            nm = nm[:110].rsplit(' ', 1)[0] + ' ...'
        trial_list.append('| %d | %s | %s | %s | %s | %s | %s | %s |' % (
            i, esc(r['key']), r['kind'], r['family'], nm, r['status'], '' if r['sr'] is None else r['sr'], '' if r['n'] is None else r['n']))

    # BACKFILL hand-over lines (for the V0.11 code work; app/ is not edited here)
    bf_lines = []
    notes = {
        'F-CRASH': 'B1, B2, B8.4-tail; 0 passed (B1.4-oiflush-E30 killed in S3)',
        'F-SLEEVE': 'B3, B4.2, B8.2 guard (not run); 0 passed; includes the 9 M* composition choices',
        'F-RISK': 'B3.2, B4.1, B4.3; 0 passed; includes the core-shape gate 21 + 44 earlier trials',
        'F-FALLBACK': 'B4.4; 0 passed; includes the core-shape gate 21 + 44 earlier trials',
        'F-CORECLAIM': 'B4.5 descriptive runs (no alpha)',
        'F-EXEC': 'B5; 0 passed',
        'F-SHORT': 'B6.2; 0 passed',
        'F-VOL': 'B7.1, B8, B9; 0 passed; includes C11 3 earlier trials',
        'F-DIST': 'B7.2-B7.6; 1 passed (B7.5-4h, pre-set phase only; weight-0 source, forward-descriptive)',
        'F-MULTI': 'B10.2, B10.3; 0 passed',
        'descriptive': 'B6.1 and B4.2 crash-buy replay (no alpha)',
        'deterministic': 'L.1, B6.3-B6.5, B10.1, B10.4, D1-D14, D5b (no alpha)',
    }
    for f in PLANNED:
        s = S.get(f)
        if not s:
            continue
        st = 'ran' if f in ('deterministic', 'descriptive', 'F-CORECLAIM') else ('passed' if s['final'].get('passed') else ('failed' if s['final'].get('failed') else 'ran'))
        bf_lines.append("    dict(kind='research', family='%s', name='research_V0.11 %s (register out/trials.jsonl)', by='backfill', status='%s', n=%d, note='%s'),"
                        % (f, f, st, s['keys'], notes.get(f, '')))
    for v in T['vault']:
        bf_lines.append("    dict(kind='vault_open', family='vault_2025', name='%s', by='backfill', status='ran', note='research_V0.11 %s'),"
                        % (v['name'].replace("'", ''), v['t'][:10]))

    # ---------------- p-value tables
    fc_tab = ['| member | p (as printed) | F-CRASH-wide Holm (23) |', '|---|---|---|']
    for (k, p), a in zip(FCRASH_P.items(), fc_adj):
        fc_tab.append('| %s | %s | %s |' % (k, fmt(p), fmt(a)))
    fg_tab = ['| family | family-gate p | what it is | source | Holm across the 9 families |', '|---|---|---|---|---|']
    for (f, p, what, src), a in zip(FAMILY_GATE, fg_adj):
        fg_tab.append('| %s | %s | %s | %s | %s |' % (f, fmt(p), what, src, fmt(a)))
    file_tab = ['| file | SHA-256 (first 16) | bytes | cites the PREREG hash |', '|---|---|---|---|']
    for rel, d in files.items():
        file_tab.append('| out/%s | %s | %d | %s |' % (rel, d['sha256'][:16], d['bytes'], d['prereg_cited']))

    text = TEMPLATE
    rep = {
        '@@PREREG@@': h0, '@@DATE@@': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()),
        '@@FILES@@': '\n'.join(file_tab), '@@FCRASH@@': '\n'.join(fc_tab), '@@FGATE@@': '\n'.join(fg_tab),
        '@@FAMROWS@@': '\n'.join(fam_rows), '@@TOT@@': str(tot), '@@LINES@@': str(T['lines']), '@@INFRA@@': str(infra),
        '@@VO@@': str(vo), '@@EARL@@': str(earl), '@@OWN@@': str(own), '@@HT@@': str(hyp_tests), '@@HV@@': str(hyp_var),
        '@@BFLINES@@': '\n'.join(bf_lines), '@@BATCHES@@': batch_text, '@@TRIALS@@': '\n'.join(trial_list),
        '@@VAULTLIST@@': '; '.join('%s (%s)' % (v['name'].replace('vault opened: research_V0.11 ', ''), v['t'][:10]) for v in T['vault']),
        '@@DEVCOUNT@@': ', '.join('%s %d' % kv for kv in devcount.items()), '@@DEVTOT@@': str(sum(devcount.values())),
    }
    for k, v in rep.items():
        text = text.replace(k, v)
    assert '@@' not in text, re.findall(r'@@\w+@@', text)
    with open(os.path.join(R, 'RESULTS.md'), 'w', encoding='utf-8') as f:
        f.write(text)
    os.makedirs(os.path.join(OUT, 'assembly'), exist_ok=True)
    js = dict(prereg_sha256=h0, files=files, trials=dict(lines=T['lines'], keys=tot, infrastructure=infra, vault_open=vo,
              earlier_choice=earl, v011_own=own, per_family=S, vault_opens=T['vault']),
              fcrash_holm=dict(zip(FCRASH_P.keys(), fc_adj)),
              family_gate_holm={g[0]: dict(p=g[1], holm=a, what=g[2]) for g, a in zip(FAMILY_GATE, fg_adj)},
              deviations_indexed=devcount)
    with open(os.path.join(OUT, 'assembly', 'assembly.json'), 'w', encoding='utf-8') as f:
        json.dump(js, f, indent=1, ensure_ascii=False)
    h1 = check_prereg()
    print('RESULTS.md written: %d bytes; PREREG before/after %s / %s' % (len(text.encode('utf-8')), h0[:16], h1[:16]))
    print('trials: keys %d, infra %d, vault %d, earlier %d, own %d' % (tot, infra, vo, earl, own))
    print('family gate holm', [(g[0], round(a, 4)) for g, a in zip(FAMILY_GATE, fg_adj)])
    print('fcrash holm <0.05', [(k, round(a, 4)) for k, a in zip(FCRASH_P, fc_adj) if a < 0.05])
    print('deviations indexed', dict(devcount))


TEMPLATE = open(os.path.join(R, 'assemble_results_template.md'), encoding='utf-8').read() if os.path.exists(
    os.path.join(R, 'assemble_results_template.md')) else ''

if __name__ == '__main__':
    if not TEMPLATE:
        sys.exit('template missing')
    main()
