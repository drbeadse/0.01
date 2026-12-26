"""V0.03 (9.1.7, 9.2.20): an automatic news source. Until now only the events the user typed reached the brain and the plan. Free RSS
feeds are read every hour (CoinDesk, Cointelegraph, Decrypt by default; config "news.feeds"), each headline is sorted by keywords into
a kind and a severity, kept once (state/news.jsonl), and the recent ones go to the events page and to the AI brain's digest. A severe
one (a hack, an exchange that stops withdrawals, a ban) is also sent as a message. Nothing here trades or changes a rule: the news is
context, as the user's own notes are. Safety: a feed larger than 2 MB, or one that declares a DOCTYPE or ENTITY, is not parsed."""
import os, re, json, time, hashlib, urllib.request
import xml.etree.ElementTree as ET

FEEDS = ('https://www.coindesk.com/arc/outboundfeeds/rss/', 'https://cointelegraph.com/rss', 'https://decrypt.co/feed')
MAX_BYTES = 2_000_000
# kind: (Hebrew, severity 1-3, words; any one in the headline, case-insensitive)
RULES = (
    ('hack', 'פריצה או גניבה', 3, ('hack', 'hacked', 'exploit', 'stolen', 'drained', 'breach')),
    ('exchange', 'בורסה: עצירה או קריסה', 3, ('halts withdrawals', 'suspends withdrawals', 'withdrawals paused', 'insolvent', 'bankrupt', 'outage', 'goes down')),
    ('ban', 'איסור או צעד חריף של רגולטור', 3, ('ban ', 'bans ', 'banned', 'crackdown')),
    ('regulation', 'רגולציה ותביעות', 2, ('sec ', 'regulat', 'lawsuit', 'court', 'cftc', 'mica', 'congress', 'senate')),
    ('etf', 'קרנות סל', 2, ('etf',)),
    ('macro', 'מאקרו: ריבית ואינפלציה', 2, ('fed ', 'fomc', 'rate cut', 'rate hike', 'cpi', 'inflation', 'powell', 'treasury')),
    ('market', 'תנועה חדה בשוק', 1, ('crash', 'plunge', 'surge', 'soar', 'tumble', 'rally', 'liquidat', 'record high', 'all-time high')),
)
CRYPTO = ('bitcoin', 'btc', 'crypto', 'ethereum', 'stablecoin', 'binance', 'coinbase', 'cex.io', 'tether')


def classify(title):
    t = ' ' + (title or '').lower() + ' '
    for k, he, sev, words in RULES:
        if any(w in t for w in words):
            if k in ('macro',) or any(c in t for c in CRYPTO): return dict(kind=k, he=he, severity=sev)
    return dict(kind='other', he='אחר', severity=0) if any(c in t for c in CRYPTO) else None


def parse(raw):
    """RSS items or Atom entries: [(title, link, published)]. Refuses what could be an entity bomb or is too large."""
    if not raw or len(raw) > MAX_BYTES: return []
    head = raw[:4000].decode('utf-8', 'replace').upper()
    if '<!DOCTYPE' in head or '<!ENTITY' in raw.decode('utf-8', 'replace').upper(): return []
    try: root = ET.fromstring(raw)
    except Exception: return []
    out = []
    for it in root.iter():
        tag = it.tag.split('}')[-1]
        if tag not in ('item', 'entry'): continue
        f = {c.tag.split('}')[-1]: c for c in it}
        title = (f.get('title').text if f.get('title') is not None else '') or ''
        lk = f.get('link'); link = ((lk.text or lk.get('href') or '') if lk is not None else '').strip()
        pub = next(((f[k].text or '') for k in ('pubDate', 'published', 'updated', 'date') if f.get(k) is not None), '')
        if title.strip(): out.append((re.sub(r'\s+', ' ', title).strip()[:240], link[:400], pub.strip()[:40]))
    return out


class News:
    def __init__(self, home, cfg=None, log=None, notify=None, fetch=None):
        self.clean = None; self.home = home; self.cfg = dict(on=True, feeds=list(FEEDS), timeout_s=15, keep=600); self.cfg.update({k: v for k, v in (cfg or {}).items() if not k.startswith('_')}); self.log = log or (lambda *a: None); self.notify = notify
        self.path = os.path.join(home, 'state', 'news.jsonl'); self.fetch = fetch or self._fetch; self.err = {}; self.last = None
        self.seen = set()
        for r in self.rows(5000): self.seen.add(r.get('id'))

    def _fetch(self, url):
        req = urllib.request.Request(url, headers={'User-Agent': 'BTC-Bot-Live/news-reader', 'Accept': 'application/rss+xml, application/atom+xml, text/xml'})
        with urllib.request.urlopen(req, timeout=float(self.cfg['timeout_s'])) as r: return r.read(MAX_BYTES + 1)

    def rows(self, n=200):
        try: L = open(self.path, encoding='utf-8').read().splitlines()[-int(n):]
        except Exception: return []
        out = []
        for l in L:
            try: out.append(json.loads(l))
            except Exception: pass
        return out

    def poll(self):
        """reads every feed once; returns the new headlines (each kept once, by its link or title)"""
        if not self.cfg.get('on', True): return []
        new = []
        for url in self.cfg.get('feeds') or []:
            try: items = parse(self.fetch(url)); self.err.pop(url, None)
            except Exception as e: self.err[url] = f'{type(e).__name__}: {e}'[:160]; continue
            src = re.sub(r'^https?://(www\.)?', '', url).split('/')[0]
            for title, link, pub in items:
                c = classify(title)
                if not c: continue
                i = hashlib.sha1((link or title).encode('utf-8')).hexdigest()[:16]
                if i in self.seen: continue
                self.seen.add(i); new.append(dict(id=i, t=time.strftime('%Y-%m-%d %H:%M'), published=pub, source=src, title=title, link=link, **c))
        if new:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, 'a', encoding='utf-8') as f:
                for r in new: f.write(json.dumps(r, ensure_ascii=False) + '\n')
            L = self.rows(10 ** 6)
            if len(L) > int(self.cfg['keep']) * 2:
                tmp = self.path + '.tmp'; open(tmp, 'w', encoding='utf-8').write(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in L[-int(self.cfg['keep']):])); os.replace(tmp, self.path)
            hot = [r for r in new if r['severity'] >= 3]
            if hot and self.notify:
                try:
                    ti = (lambda r: self.clean(r['title'])) if self.clean else (lambda r: r['title'])          # V0.11 S2D (X6): a headline is outside text: normalized, no links, marked
                    self.notify('חדשות חמורות (הקשר בלבד, לא משנה שום כלל): ' + ' | '.join(f"{r['he']}: {ti(r)}" for r in hot[:3]))
                except Exception: pass
        self.last = time.strftime('%Y-%m-%d %H:%M'); return new

    def recent(self, n=20, min_sev=1):
        return [r for r in reversed(self.rows(400)) if int(r.get('severity') or 0) >= min_sev][:n]

    def view(self):
        R = self.rows(400); cnt = {}
        for r in R: cnt[r.get('kind')] = cnt.get(r.get('kind'), 0) + 1
        return dict(ok=True, on=bool(self.cfg.get('on', True)), feeds=self.cfg.get('feeds'), last=self.last, errors=self.err, counts=cnt, recent=self.recent(30, 0),
                    note='חדשות הן הקשר בלבד: הן מגיעות לדף האירועים ולמוח ה-AI, ולא משנות שום כלל ושום פקודה.')
