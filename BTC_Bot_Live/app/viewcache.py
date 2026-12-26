"""V0.11 stage 1, batch F3 (FB-11 of the owner's V0.10 run): the pages' heavy views answer from a cache, computed off the request.

What the field report saw: /api/x28, /api/books, /api/scorecard, /api/goal and /api/accounts took 6-22 s, and /api/bar (the top bar of every
page, about 100 ms when the bot is idle) 6-13 s under load. The cause in the code: the engine's server is threaded (ThreadingHTTPServer), but
every view was computed inside its request, again for every request (concurrent requests of one view each computed it), beside the money step
and the research jobs of the same process. A browser keeps at most 6 connections to one host: every page asks for /api/bar every 10 s, the
books chip every 60 s, the x28 card every 120 s and its own views, so 6 heavy requests in flight left /api/bar queued in the browser behind
them for as long as the slowest took (tests/test_v011_f3.py FB-11a reproduces it with a 6-connection client).

Here (engine_safety.view_cache, default on; off = stage 0: computed in the request):
  - stale-while-revalidate: a view younger than its age limit is served from memory; an older one is served at once, marked stale with its
    age, and computed again in the background;
  - one computation per view at a time (single flight), at most `workers` views at once, each in its own thread (low priority, after the
    money step: `before`); a slow view cannot hold the others, and no request waits for it longer than its time budget;
  - the time budget: a request for a view that has no usable value (the first after the start, or after a POST that changed something) waits
    at most budget_s; then it gets the last value marked stale, or a short 'computing' answer that says so;
  - every answer carries "_view": its age in seconds, whether it is fresh, stale or still computing, and how long the last computation took;
    the cards show the age (x28.js, ui.js);
  - a POST marks every view stale (invalidate), so a page that changed something reads the new value, not the cached one.
The view functions are unchanged: tests and jobs that call them directly get a fresh computation, as before.
F3 fix round (the verifier): a view that raised after a POST spun. The POST left the old value marked dirty; the next computation failed,
so the value stayed dirty, and get() started a new computation at once, again and again until the request's budget was used (14,580
computations and log lines in 2 s; 179,272 in the export's 25 s; every request the full budget). Now a computation that ends with an error
is final for the request: the request answers at once as stage 0 did (the view's error answer, or the last value marked stale when there
is no error answer), one computation and one log line per request; get() starts another computation in the same request only when the one
that ended had begun before the last POST, and at most MAX_ROUNDS times."""
import json, threading, time

MAX_ROUNDS = 3      # computations one request may start (the first, and again only for one that had begun before the last POST)


class ViewCache:
    def __init__(self, log=None, workers=2, clock=time.time, before=None, max_keys=200):
        self.E = {}; self.lock = threading.Lock(); self.sem = threading.BoundedSemaphore(max(1, int(workers or 1)))
        self.log = log or (lambda *a: None); self.clock = clock; self.before = before; self.max_keys = int(max_keys); self.gen = 0
        self.stats = dict(fresh=0, stale=0, waited=0, computing=0, errors=0, computes=0, over_budget=0)

    def _entry(self, key):
        e = self.E.get(key)
        if e is None:
            if len(self.E) >= self.max_keys:                          # bounded: the oldest idle entry gives way
                old = min((k for k, v in self.E.items() if v['ev'] is None), key=lambda k: self.E[k]['made'] or 0, default=None)
                if old is not None: self.E.pop(old, None)
            e = self.E[key] = dict(body=None, made=None, secs=None, max_secs=0., err=None, err_body=None, err_gen=-1, dirty=False, ev=None, n=0, over=0, gen=0, served=0)
        return e

    def _start(self, key, fn, budget, err_body):
        """single flight: one computation per key at a time; returns the Event its end sets"""
        with self.lock:
            e = self._entry(key)
            if e['ev'] is not None: return e['ev']
            ev = e['ev'] = threading.Event(); gen = self.gen
        threading.Thread(target=self._run, args=(key, fn, ev, budget, err_body, gen), name='view' + key.split('?')[0].replace('/', '_'), daemon=True).start()
        return ev

    def _run(self, key, fn, ev, budget, err_body, gen):
        try:
            with self.sem:
                if self.before:
                    try: self.before()
                    except Exception: pass
                t0 = time.time(); body = None; eb = None; err = None
                try: body = fn()
                except Exception as e_:
                    err = f'{type(e_).__name__}: {str(e_)[:160]}'
                    try: eb = err_body(e_) if err_body else None
                    except Exception: eb = None
                    self.log('view', key, err)
                secs = time.time() - t0
            with self.lock:
                e = self._entry(key); e.update(secs=round(secs, 3), max_secs=round(max(float(e['max_secs'] or 0), secs), 3), n=e['n'] + 1)
                self.stats['computes'] += 1
                if budget and secs > budget: e['over'] += 1; self.stats['over_budget'] += 1
                if body is not None: e.update(body=body, made=self.clock(), err=None, err_body=None, dirty=gen != self.gen, gen=gen)
                else: e.update(err=err, err_body=eb, err_gen=gen); self.stats['errors'] += 1      # err_gen: the POST generation this failed computation began in
        finally:
            with self.lock:
                e = self.E.get(key)
                if e is not None and e['ev'] is ev: e['ev'] = None
            ev.set()

    def _meta(self, e, now, state, budget):
        m = dict(state=state, age_s=None if e['made'] is None else round(max(0., now - e['made']), 1), secs=e['secs'], computing=e['ev'] is not None, budget_s=budget,
                 dirty=bool(e['dirty']))                       # F3 fix round: the value is from before a change (a POST); the page marks it and asks again
        if e['err']: m['error'] = e['err']
        return m

    def get(self, key, fn, ttl, budget, err_body=None):
        """(body or None, meta). fn() returns the view's bytes; err_body(exc) the bytes stage 0 answered when the view raised."""
        now = self.clock(); t_end = time.time() + max(0., float(budget or 0))
        with self.lock:
            e = self._entry(key)
            if e['body'] is not None and not e['dirty'] and now - e['made'] < ttl:
                self.stats['fresh'] += 1; e['served'] += 1; return e['body'], self._meta(e, now, 'fresh', budget)
        rounds = 0
        while True:
            ev = self._start(key, fn, budget, err_body); rounds += 1
            with self.lock:
                e = self._entry(key); now = self.clock()
                if e['body'] is not None and not e['dirty']:          # stale: at once, computed again in the background (or just made: fresh)
                    fr_ = now - e['made'] < ttl; self.stats['fresh' if fr_ else 'stale'] += 1; e['served'] += 1
                    return e['body'], self._meta(e, now, 'fresh' if fr_ else 'stale', budget)
            ev.wait(max(0., t_end - time.time()))
            with self.lock:
                e = self._entry(key); now = self.clock()
                if e['body'] is not None and not e['dirty']:
                    self.stats['waited'] += 1; e['served'] += 1; return e['body'], self._meta(e, now, 'fresh', budget)
                failed = ev.is_set() and e['err'] is not None and (e['body'] is None or e['err_gen'] == self.gen)
                if failed:                                             # it ended without a value (the view raised): final for this request
                    if e['err_body'] is not None: return e['err_body'], self._meta(e, now, 'error', budget)
                    if e['body'] is not None:                          # no error answer: the last value, marked stale, with the error
                        self.stats['stale'] += 1; e['served'] += 1; return e['body'], self._meta(e, now, 'stale', budget)
                    self.stats['computing'] += 1; return None, self._meta(e, now, 'computing', budget)
                late = time.time() >= t_end or rounds >= MAX_ROUNDS
                if late and e['body'] is not None:                     # dirty (after a POST) and the new value not ready within the budget
                    self.stats['stale'] += 1; e['served'] += 1; return e['body'], self._meta(e, now, 'stale', budget)
                if late: self.stats['computing'] += 1; return None, self._meta(e, now, 'computing', budget)
            # the computation that ended had started before the last invalidate: another one, within what is left of the budget

    def invalidate(self):
        """after a POST: every view is computed again before it is served as fresh (the old value stays as the stale fallback)"""
        with self.lock:
            self.gen += 1
            for e in self.E.values(): e['dirty'] = True

    def view(self):
        now = self.clock()
        with self.lock:
            rows = {k: dict(age_s=None if e['made'] is None else round(now - e['made'], 1), secs=e['secs'], max_secs=e['max_secs'], n=e['n'], over_budget=e['over'],
                            computing=e['ev'] is not None, stale=bool(e['dirty']), error=e['err'], served=e['served']) for k, e in self.E.items()}
            return dict(on=True, stats=dict(self.stats), views=rows)


def splice(body, meta):
    """the view's JSON object with "_view": meta as its first key (no re-encoding of the cached body)"""
    m = json.dumps(meta, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    if not body or body[:1] != b'{': return body
    rest = body[1:]
    return b'{"_view":' + m + (b'' if rest.lstrip()[:1] == b'}' else b',') + rest
