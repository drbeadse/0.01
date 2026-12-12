"""V0.06 (the research, package 4): one register of every trial, so that the number of things tried is known and every result is judged
against it, and the forward vault.

Why: the vault of 2025-12 to 2026-12 was opened three times without being counted (9.9.24, V0.03, V0.05), the loop judges 30 families
every day, the factory, the arena and the lessons each tried many things, and no part knew how many tries stood behind a result. A
result's t means little without that number.

The register (state/trials.jsonl, one line per trial; appended, never rewritten):
  t, kind (family | variant | test | research | vault_open | lesson | idea | proposal), family (the test family it counts in),
  name, by (loop | factory | arena | lessons | magnitude | research | aisuper | user | backfill), status (registered | proposed | ran |
  passed | failed | archived), sr (the result's Sharpe or t when known), n (its observations), note.
What it gives back:
  count(family)  N, the number of trials in a test family (a proposal counts once it runs)
  dsr(sr, n, N)  the deflated Sharpe ratio (Bailey and Lopez de Prado): the chance the true Sharpe is above zero once the best of N
                 tries is expected by luck alone (skew and kurtosis assumed normal)
  haircut(t, N)  Harvey and Liu's Bonferroni haircut: the t a result keeps after N tries (and the share of its Sharpe that survives)

The forward vault (state/vaults.json): a period that no study may open before its fixed date. The first runs from 2026-12-13; its
specification is hashed when it is made (what is tested, how it is judged, the evaluation dates), and each opening of any vault is a
trial in the register. The old vault (2025-12 to 2026-12) may still be opened, but every opening counts."""
import hashlib, json, math, os, time

KINDS = ('family', 'variant', 'test', 'research', 'vault_open', 'lesson', 'idea', 'proposal')
STATUS = ('registered', 'proposed', 'ran', 'passed', 'failed', 'archived')
# what was tried before this register, written once (the research of V0.06 counted it from the repository's own records)
BACKFILL = (
    dict(kind='vault_open', family='vault_2025', name='vault opened: 9.9.24 (28 frames, measured percent)', by='backfill', status='ran', note='research_9.9.24'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: V0.03 (re-measure at the measured fee, R3, grid, routes)', by='backfill', status='ran', note='research_V0.03'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: V0.05 (magnitude, crowd, interest bias)', by='backfill', status='ran', note='research_V0.05'),
    dict(kind='vault_open', family='vault_2025', name='vault opened: V0.06 (tests 4-7 of research_V0.06)', by='backfill', status='ran', note='research_V0.06'),
    dict(kind='research', family='range_buy', name='spot V7: range buy at a quarter / none (V0.06 test 4)', by='backfill', status='passed', note='lower MDD and CVaR, same CAGR, both periods'),
    dict(kind='research', family='vol_cap', name='spot V7 with a cap from mag_1d (V0.06 test 5, approximate)', by='backfill', status='failed', note='IR -0.84 before the vault'),
    dict(kind='research', family='magnitude', name='HAR + 7 candidates (V0.06 test 6)', by='backfill', status='ran', n=7, note='weekend and Monday passed; 5 failed'),
    dict(kind='research', family='tail', name='funding and premium as a tail signal (V0.06 test 7)', by='backfill', status='failed', n=2, note='no top-decile days in the vault'),
    dict(kind='research', family='direction', name='direction from 10 positioning measures x 3 horizons (V0.05)', by='backfill', status='failed', n=30, note='best t=-1.83, bar 3.14'),
    dict(kind='research', family='direction', name='direction from volatility and returns (V0.05)', by='backfill', status='failed', note='t=0.59'),
    dict(kind='research', family='execution', name='smart entry of V7 on the forecast range (V0.05)', by='backfill', status='failed', note='6-66 bp dearer'),
    dict(kind='research', family='carry', name='cash and carry (V0.05)', by='backfill', status='failed', note='3-5% in 2025-26, as the interest'),
    dict(kind='research', family='magnitude', name='HAR magnitude mag_1d (V0.05)', by='backfill', status='passed', sr=5.59, note='vault t=5.59'),
    dict(kind='research', family='magnitude', name='HAR magnitude mag_7d (V0.05)', by='backfill', status='ran'),
    dict(kind='research', family='frames28', name='28 frames x sizes x grids: no realizable percent (9.9.24)', by='backfill', status='failed', n=28),
)


def _now(): return time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())


class Trials:
    def __init__(self, home):
        self.home = home; self.path = os.path.join(home, 'state', 'trials.jsonl'); self.vpath = os.path.join(home, 'state', 'vaults.json')
        self._rows = None

    # ---- the register
    def rows(self):
        if self._rows is None:
            out = []
            try:
                with open(self.path, encoding='utf-8') as f:
                    for x in f:
                        x = x.strip()
                        if x:
                            try: out.append(json.loads(x))
                            except Exception: pass
            except Exception: pass
            self._rows = out
        return self._rows

    def add(self, kind, family, name, by, status='registered', sr=None, n=None, note=None, key=None, **extra):
        """one trial; with `key`, a trial already in the register under that key is not added again (returns it)"""
        if kind not in KINDS: raise ValueError(kind)
        if status not in STATUS: raise ValueError(status)
        k = key or f'{kind}|{family}|{name}'
        old = next((r for r in self.rows() if r.get('key') == k and r.get('status') == status), None)
        if old is not None and key is not None: return old
        r = dict(t=_now(), key=k, kind=kind, family=str(family), name=str(name)[:200], by=str(by), status=status)
        if sr is not None: r['sr'] = round(float(sr), 4)
        if n is not None: r['n'] = int(n)
        if note: r['note'] = str(note)[:300]
        r.update({a: b for a, b in extra.items() if b is not None})
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, 'a', encoding='utf-8') as f: f.write(json.dumps(r, ensure_ascii=False) + '\n')
        self.rows().append(r); return r

    def backfill(self):
        """the trials made before the register, once (a line with by=backfill marks it done)"""
        if any(r.get('by') == 'backfill' for r in self.rows()): return 0
        for b in BACKFILL: self.add(**{**b, 'key': 'backfill|' + b['name']})
        return len(BACKFILL)

    def count(self, family=None, kinds=None):
        """N: the trials of a test family that ran (a proposal that never ran does not count); without family, all"""
        seen = set(); n = 0
        for r in self.rows():
            if family is not None and r.get('family') != family: continue
            if kinds and r.get('kind') not in kinds: continue
            if r.get('status') == 'proposed': continue
            k = r.get('key')
            if k in seen: continue
            seen.add(k); n += 1
        return n

    def families(self):
        out = {}
        for r in self.rows(): out.setdefault(r.get('family'), set()).add(r.get('key'))
        return {f: len(v) for f, v in out.items()}

    def view(self):
        R = self.rows()
        return dict(ok=True, n=len({r.get('key') for r in R}), families=self.families(), vault_opens=self.count('vault_2025', ('vault_open',)),
                    last=R[-20:][::-1], vaults=self.vaults().get('vaults'))

    # ---- deflation
    @staticmethod
    def expected_max_sr(N, var_sr=1.):
        """the Sharpe the best of N independent tries reaches by luck (Bailey and Lopez de Prado's approximation, Euler-Mascheroni gamma)"""
        if N <= 1: return 0.
        g = .5772156649; from statistics import NormalDist as ND
        z = ND().inv_cdf
        return math.sqrt(var_sr) * ((1 - g) * z(1 - 1. / N) + g * z(1 - 1. / (N * math.e)))

    @classmethod
    def dsr(cls, sr, n, N, skew=0., kurt=3., var_sr=None):
        """the deflated Sharpe ratio: P(true Sharpe > the best-of-N luck level). sr per observation (not annual), n observations"""
        if sr is None or not n or n < 3: return None
        from statistics import NormalDist as ND
        v = var_sr if var_sr is not None else 1. / n
        sr0 = cls.expected_max_sr(max(int(N), 1), v)
        den = math.sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) / 4. * sr * sr))
        return round(ND().cdf((sr - sr0) * math.sqrt(n - 1) / den), 4)

    @staticmethod
    def haircut(t, N):
        """Harvey and Liu (Bonferroni): the t a result keeps after N tries, and the share of its Sharpe that is left"""
        if t is None or N is None: return None
        from statistics import NormalDist as ND
        nd = ND(); p = 2 * (1 - nd.cdf(abs(float(t))))
        pa = min(1., p * max(int(N), 1)); ta = nd.inv_cdf(1 - pa / 2) if pa < 1 else 0.
        return dict(t=round(float(t), 3), N=int(N), p=round(p, 6), p_adj=round(pa, 6), t_adj=round(ta * (1 if t >= 0 else -1), 3), kept=round(ta / abs(float(t)), 3) if t else 0.)

    # ---- the vaults
    def vaults(self):
        try: return json.load(open(self.vpath, encoding='utf-8'))
        except Exception: return dict(vaults=[])

    def make_vault(self, name, start, spec, eval_every_days=28, first_eval=None):
        """a forward vault from `start`: its spec hashed now; the evaluation dates fixed. Made once per name."""
        V = self.vaults(); L = V.setdefault('vaults', [])
        if any(v.get('name') == name for v in L): return next(v for v in L if v.get('name') == name)
        blob = json.dumps(dict(name=name, start=start, spec=spec, every=eval_every_days), ensure_ascii=False, sort_keys=True)
        v = dict(name=name, start=start, made=_now(), spec=spec, every=int(eval_every_days), first_eval=first_eval, sha=hashlib.sha256(blob.encode('utf-8')).hexdigest(), opened=[])
        L.append(v); self._save_vaults(V); return v

    def _save_vaults(self, V):
        os.makedirs(os.path.dirname(self.vpath), exist_ok=True)
        tmp = self.vpath + '.tmp'; json.dump(V, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, self.vpath)

    def eval_dates(self, name, until):
        v = next((v for v in self.vaults().get('vaults', []) if v.get('name') == name), None)
        if not v: return []
        import datetime as dt
        d0 = dt.date.fromisoformat(v.get('first_eval') or v['start']); end = dt.date.fromisoformat(until); out = []
        while d0 <= end: out.append(d0.isoformat()); d0 += dt.timedelta(days=int(v['every']))
        return out

    def can_open(self, name, day, by, why):
        """may a study open this vault today? A forward vault: only on or after one of its evaluation dates (each opening is recorded and
        counted). The old vault: yes, and the opening is counted."""
        v = next((v for v in self.vaults().get('vaults', []) if v.get('name') == name), None)
        if v is None:
            self.add('vault_open', 'vault_2025', f'vault opened: {why}', by, status='ran'); return dict(ok=True, counted=True, opens=self.count('vault_2025', ('vault_open',)))
        due = [d for d in self.eval_dates(name, day) if d <= day and d > v['start']]
        if not due: return dict(ok=False, why=f'הכספת {name} נפתחת רק בתאריך ההערכה הראשון', next=next(iter(self.eval_dates(name, '2100-01-01')[1:2]), None))
        V = self.vaults(); vv = next(x for x in V['vaults'] if x.get('name') == name); vv.setdefault('opened', []).append(dict(t=_now(), by=by, why=str(why)[:200], eval=due[-1])); self._save_vaults(V)
        self.add('vault_open', f'vault_{name}', f'vault {name} opened at {due[-1]}: {why}', by, status='ran')
        return dict(ok=True, counted=True, eval=due[-1])


FORWARD = dict(name='fwd_2026_12', start='2026-12-13', first_eval='2027-01-10', every=28,
               spec=dict(what='every family of the loop and every source of the board, forward from 2026-12-13',
                         judged='loop rules L4: the live record alone, an anytime-valid test (seqtest.py) at alpha 0.05 with a futility stop; '
                                'promotion only on the evaluation dates, a capital ramp of 0/10/25/50%',
                         bench='v7ns (spot V7: no interest, no short)', note='the old vault (2025-12..2026-12) stays openable; every opening counts'))
