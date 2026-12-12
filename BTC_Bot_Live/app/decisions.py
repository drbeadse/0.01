"""9.9.3 (audit stage 2.1, component 12): the decision record. One line per 5-minute bar (decision cycle) in
state/decisions/YYYY-MM.jsonl, append only: the cycle id that every plan carries, the age and quality of the inputs, V7's target and the
AI's when it has authority, what each account was told, the time of every stage and what failed. Each line holds the hash of the line
before it (prev_hash) and its own (hash, sha256 of the line without 'hash'), so a line changed or removed afterwards breaks the chain,
which verify() finds. Nothing here trades or feeds back into a decision."""
import hashlib, json, os, threading, time

GENESIS = '0' * 64


def _body(rec):
    return json.dumps({k: v for k, v in rec.items() if k != 'hash'}, sort_keys=True, ensure_ascii=False, separators=(',', ':'), default=str)


def rec_hash(rec):
    return hashlib.sha256(_body(rec).encode('utf-8')).hexdigest()


class DecisionLog:
    def __init__(self, home, fsync=True, clock=time.time):
        self.dir = os.path.join(home, 'state', 'decisions'); os.makedirs(self.dir, exist_ok=True)
        self.fsync = fsync; self.clock = clock; self.lock = threading.Lock(); self.last = None; self.n = 0; self.error = None

    def files(self):
        return sorted(f for f in os.listdir(self.dir) if f.endswith('.jsonl') and len(f) == 13)

    def _tail(self):
        """The hash of the newest line on disk (the chain goes on across restarts and months)."""
        for f in reversed(self.files()):
            try:
                with open(os.path.join(self.dir, f), 'rb') as fh:
                    fh.seek(0, 2); size = fh.tell(); fh.seek(max(0, size - 65536)); lines = [l for l in fh.read().splitlines() if l.strip()]
                if lines: return json.loads(lines[-1].decode('utf-8')).get('hash') or GENESIS
            except Exception: continue
        return GENESIS

    def append(self, rec):
        with self.lock:
            if self.last is None: self.last = self._tail()
            r = dict(rec); r['prev_hash'] = self.last; r.setdefault('written', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(self.clock())))
            r['hash'] = rec_hash(r); line = json.dumps(r, sort_keys=True, ensure_ascii=False, separators=(',', ':'), default=str) + '\n'
            p = os.path.join(self.dir, time.strftime('%Y-%m', time.gmtime(self.clock())) + '.jsonl')
            with open(p, 'a', encoding='utf-8') as f:
                f.write(line); f.flush()
                if self.fsync: os.fsync(f.fileno())
            self.last = r['hash']; self.n += 1
            return r

    def read(self, n=50):
        out = []
        for f in reversed(self.files()):
            try:
                with open(os.path.join(self.dir, f), encoding='utf-8') as fh: li = [json.loads(l) for l in fh if l.strip()]
            except Exception: continue
            out = li + out
            if len(out) >= n: break
        return out[-n:]


def verify(home):
    """Walks every file in order. ok = every line's hash is right and links to the line before. bad = where the first break is."""
    d = os.path.join(home, 'state', 'decisions'); prev = GENESIS; n = 0
    if not os.path.isdir(d): return dict(ok=True, n=0, bad=None)
    for f in sorted(x for x in os.listdir(d) if x.endswith('.jsonl') and len(x) == 13):
        with open(os.path.join(d, f), encoding='utf-8') as fh:
            for i, l in enumerate(fh, 1):
                if not l.strip(): continue
                try: r = json.loads(l)
                except Exception: return dict(ok=False, n=n, bad=f'{f}:{i}', why='שורה לא קריאה')
                if r.get('prev_hash') != prev: return dict(ok=False, n=n, bad=f'{f}:{i}', why='השרשרת נקטעה (שורה נמחקה או הוזזה)')
                if rec_hash(r) != r.get('hash'): return dict(ok=False, n=n, bad=f'{f}:{i}', why='השורה שונתה אחרי שנכתבה')
                prev = r['hash']; n += 1
    return dict(ok=True, n=n, bad=None, last=prev)
