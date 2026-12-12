"""9.2: the allocator, in shadow. One paper account that holds a mix of the trading families that passed their pre-registered test
(today: V7's core, the range harvest, and V7 with the half-size margin short), each weighted by its score in the audit (research +
live record + where it stands). The weights are set again once a week; a change of weights costs 0.3% of what moved.
It cannot be tested on the past (the weights depend on live records that did not exist then), so it is judged forward only, as one more
family of the closed loop, for at least 56 days. Nothing here moves money."""

MAP = {'core': 'v6c', 'harvest': 'hv_shadow', 'margin': 'v7m_half'}       # audit item -> the loop family that carries its daily value
MIN_RESEARCH = 45                                                          # only items whose pre-registered test passed


def weights(rank_rows):
    sc = {MAP[r['key']]: float(r['score']) for r in (rank_rows or []) if r.get('key') in MAP and (r.get('research') or 0) >= MIN_RESEARCH}
    tot = sum(sc.values()); return {f: round(v / tot, 4) for f, v in sc.items()} if tot else {}


def step(st, ledger, day, w_target, rebalance=False, cost=.003):
    """One day. st: dict(value, w, day, hist). ledger: the loop's {family: [[day, value], ...]}. The value moves by each held family's own
    move since its previous row; on a rebalance day (and on the first day) the weights are set to w_target and the turnover is charged."""
    if st.get('day') == day: return st
    r = 0.; held = st.get('w') or {}
    for f, w in held.items():
        L = ledger.get(f) or []
        if len(L) >= 2 and L[-1][0] == day and L[-2][1] > 0: r += w * (L[-1][1] / L[-2][1] - 1)
    st['value'] = float(st.get('value') or 1000.) * (1 + r)
    if w_target and (rebalance or not held):
        have = {f: w for f, w in w_target.items() if len(ledger.get(f) or []) >= 1}               # a family with no record yet cannot be held
        tot = sum(have.values()); have = {f: round(w / tot, 4) for f, w in have.items()} if tot else {}
        if have:
            turn = sum(abs(have.get(f, 0.) - held.get(f, 0.)) for f in set(have) | set(held)) / 2
            st['value'] *= (1 - cost * turn); st['w'] = have; st['hist'] = (st.get('hist') or []) + [[day, have, round(turn, 4)]]; st['hist'] = st['hist'][-60:]
    st['day'] = day; return st
