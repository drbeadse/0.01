"""research_V0.12 batch L2, item L2-7, fix round of sub-batch R3: an addendum to the venues' API terms record (out/venue_api_terms.json).

Why. The R3 verifier found that the first record (written by l2_smoke.py before the smoke requests of 2026-12-22 09:07 UTC) does not
say which pages were read on the allowed hosts and which were not: CEX.IO's general Terms of Use were read from cex.io, a host that
is neither in lib.ALLOWED_HOSTS nor a smoke host, and only partly (sections 1 to 8.2); OKX's documentation section for the
lending-rate-history endpoint was not in the served text; both hosts were recorded as terms_read True by hand.

What this script does. It sends NO request. It writes out/venue_api_terms_fix1.json (+ .sha256), beside the first record, which is
not changed: every page of the first record with its host, whether that host is on the allow-list, and how much of it was read; what
the fix round read again (two portions of OKX's documentation page, through the session's page reader, on 2026-12-22: the endpoint's
section is still not in the served text); and, per host, whether the venue's API terms were read in full from a page on the allowed
hosts. That value is derived from the page list by derive() below (tests_l2/test_r3.py L2-7-terms recomputes it), not set by hand.
The departure from the rule 'from the venue's own documentation pages on the allowed hosts' is deviation D-V12-L2-8 (L2_OWNER_SESSION.md).

Run once:  python3 -I l2_terms_fix1.py          (registered in out/trials.jsonl first, as an infrastructure key; refuses to run twice)
           python3 -I l2_terms_fix1.py --dev    (writes cache/dev/r3/venue_api_terms_fix1.json; no registration)
No git, no network."""
import sys; sys.dont_write_bytecode = True
import hashlib, json, os, time, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import lib

DEVIATION = 'D-V12-L2-8'
# what a page of the first record is, for the question 'were the venue's API terms read': 'api_terms' = the venue's own statement of
# the terms of its API (its API documentation for CEX.IO, whose documentation states them; the API Agreement for OKX, which the
# documentation names as governing); 'general_terms' = the venue's general Terms of Use; 'api_documentation' = technical reference
KIND = {
    'https://trade.cex.io/docs/': 'api_terms',
    'https://cex.io/terms': 'general_terms', 'https://cex.io/legal/terms': 'general_terms', 'https://cex.io/terms-of-use': 'general_terms',
    'https://www.okx.com/docs-v5/en/': 'api_documentation',
    'https://www.okx.com/help/okx-api-agreement': 'api_terms',
}
# what the fix round read again (the session's page reader, 2026-12-22, about 12:15 UTC; documentation pages on an allowed host only)
REREAD = {
    'https://www.okx.com/docs-v5/en/': dict(
        read='partly', served_characters=405109, portions_read=[[0, 100000], [300000, 400000]],
        found=['"Public unauthenticated REST rate limits are based on IP address." (characters 0 to 100,000)',
               'the notice that the OKX API Agreement governs and that continued use means acceptance (characters 0 to 100,000)',
               "the navigation menu lists 'GET / Public borrow history (public)' under Simple Earn Flexible"],
        not_found=("the endpoint's own section (GET /api/v5/finance/savings/lending-rate-history: its rate limit and permission lines): the served text ends inside the "
                   "Trading Account section, before the Financial Product section; neither portion read again holds the string 'lending-rate-history'")),
}
NOT_READ = {
    'trade.cex.io': ["CEX.IO's general Terms of Use after section 8.2 (the text served from cex.io ended inside 8.2); they live on cex.io, a host outside the allow-list, "
                     "so they were not read again in the fix round"],
    'www.okx.com': ["the documentation section of the lending-rate-history endpoint (its own rate limit and permission lines): not in the served text of the documentation page"],
}
BASIS = {
    'trade.cex.io': ("the API documentation on trade.cex.io, read in full before the request: public calls need no API key and are limited to 100 points a minute by IP; "
                     "the smoke page was one public call of cost 1. The general Terms of Use (cex.io) add nothing to that basis: they were read from a host outside the "
                     "allow-list and only through section 8.2 (deviation " + DEVIATION + ")"),
    'www.okx.com': ("the OKX API Agreement on www.okx.com, read in full before the request (3.2(a) and 9.4: public market-data endpoints are accessible without a key or "
                    "an account and remain subject to the Agreement; market data for personal, non-commercial use, no redistribution), and the documentation's rule that "
                    "public unauthenticated REST limits are by IP; the endpoint's own documentation section was not served"),
}


def host_of(url): return urllib.parse.urlparse(url).hostname


def derive(pages):
    """from a host's page list: (pages outside the allowed hosts, pages on the allowed hosts read in full, whether the venue's API terms
    were read in full from a page on the allowed hosts)"""
    outside = [p['url'] for p in pages if not p['on_allowed_host']]
    full = [p['url'] for p in pages if p['on_allowed_host'] and p['read'] is True]
    return outside, full, any(p['on_allowed_host'] and p['read'] is True and p['kind'] == 'api_terms' for p in pages)


def build():
    tp = os.path.join(lib.OUT, 'venue_api_terms.json'); sp = os.path.join(lib.OUT, 'smoke_pages.json')
    for p in (tp, sp):
        if open(p[:-5] + '.sha256').read().split()[0] != lib.sha256_file(p): raise SystemExit(f'{os.path.basename(p)} does not match its .sha256')
    first = json.load(open(tp, encoding='utf-8')); smoke = json.load(open(sp, encoding='utf-8')); hosts = {}
    for h, t in first['hosts'].items():
        pages = []
        for p in t['pages_read']:
            u = p['url']; ph = host_of(u)
            pages.append(dict(url=u, host=ph, on_allowed_host=ph in lib.ALLOWED_HOSTS, same_host_as_the_request=ph == h, read=p['read'], kind=KIND[u], what=p['what'],
                              read_when='before the smoke request (the first record)', read_again_in_the_fix_round=REREAD.get(u)))
        outside, full, ok = derive(pages)
        hosts[h] = dict(first_record=dict(terms_read=t['terms_read'], decision=t['decision']), pages=pages, pages_outside_the_allowed_hosts=outside,
                        pages_on_the_allowed_hosts_read_in_full=full, api_terms_read_in_full_from_the_allowed_hosts=ok, basis_of_the_send_decision=BASIS[h], not_read=NOT_READ[h],
                        smoke_request=dict(sent_utc=smoke['hosts'][h].get('sent_utc'), status=smoke['hosts'][h]['status']))
    return dict(
        item='L2-7: addendum to the venues\' API terms record (fix round of sub-batch R3)',
        first_record=dict(file='out/venue_api_terms.json', sha256=lib.sha256_file(tp), recorded_utc=first['recorded_utc'], unchanged=True),
        rule="the venues' API terms are read from the venue's own documentation pages on the allowed hosts (lib.ALLOWED_HOSTS) and recorded before any request; if they cannot be read, that is recorded and nothing is sent",
        allowed_hosts=list(lib.ALLOWED_HOSTS), hosts=hosts,
        finding=("the first record did not separate the pages by host: three of its six pages are on cex.io, a host outside the allow-list, and two of those were only "
                 "partly served; its terms_read values were written by hand"),
        deviation=DEVIATION,
        deviation_text=("CEX.IO's general Terms of Use were read from cex.io (outside the allowed hosts) and only through section 8.2 before the smoke request was sent; the send "
                        "decision rests on the API documentation on trade.cex.io, which was read in full. The request cannot be unsent; its page is byte-identical to V0.11's "
                        "cached copy and nothing but booleans, counts and hashes was recorded from it"),
        requests_in_the_fix_round='none: no API request and no request of the research client; two portions of one documentation page on www.okx.com were read again through the session\'s page reader',
        for_the_owner=("before a later batch downloads CEX.IO trade prints, the rest of CEX.IO's general Terms of Use (from section 8.2 on) should be read, which needs cex.io "
                       "on the allow-list or the owner's own reading; OKX market data may not be published or redistributed (API Agreement 9.4), as the first record says"),
        recorded_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))


def main():
    dev = '--dev' in sys.argv[1:]
    lib.check_prereg(); lib.check_env(); lib.check_snapshot(); lib.check_register()
    outp = os.path.join(lib.CACHE, 'dev', 'r3', 'venue_api_terms_fix1.json') if dev else os.path.join(lib.OUT, 'venue_api_terms_fix1.json')
    if not dev and os.path.exists(outp): raise SystemExit('out/venue_api_terms_fix1.json exists: the addendum was already written (it is written once)')
    run = None
    if not dev:
        run = lib.begin_run('infrastructure', 'L2-7 fix (R3 fix round): addendum to the venues\' API terms record, pages by host (no request sent; not a hypothesis test)',
                            dict(item='L2-7', fix='terms addendum', first_record_sha256=lib.sha256_file(os.path.join(lib.OUT, 'venue_api_terms.json')), deviation=DEVIATION), None,
                            [os.path.join(HERE, 'l2_terms_fix1.py'), os.path.join(HERE, 'lib.py')], prereg=lib.prereg_id('L2.1'))
    rec = build()
    data = (json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + '\n').encode('utf-8')
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp + '.tmp', 'wb') as f: f.write(data)
    os.replace(outp + '.tmp', outp)
    if not dev:
        with open(os.path.join(lib.OUT, 'venue_api_terms_fix1.sha256'), 'w', encoding='utf-8') as f: f.write(f'{hashlib.sha256(data).hexdigest()}  out/venue_api_terms_fix1.json\n')
    for h, v in rec['hosts'].items():
        print(f"[L2-7 fix] {h}: pages on the allowed hosts read in full {len(v['pages_on_the_allowed_hosts_read_in_full'])}; pages outside the allowed hosts "
              f"{len(v['pages_outside_the_allowed_hosts'])}; API terms read in full from the allowed hosts: {v['api_terms_read_in_full_from_the_allowed_hosts']}; "
              f"first record: terms_read {v['first_record']['terms_read']}, decision {v['first_record']['decision']}", flush=True)
    ok = all(v['api_terms_read_in_full_from_the_allowed_hosts'] == (v['first_record']['decision'] == 'send') for v in rec['hosts'].values())
    if run is not None: run.done('ran', n=len(rec['hosts']), note=f"no request sent; deviation {DEVIATION}; the send decisions rest on API terms read in full from the allowed hosts: {ok}")
    print(f"[L2-7 fix] wrote {os.path.relpath(outp, HERE)}" + ('' if dev else ' and out/venue_api_terms_fix1.sha256') + f"; deviation {DEVIATION}; no request sent", flush=True)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
