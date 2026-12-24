"""research_V0.12 batch MV0: how often the owner's fixed 0.5% move changes a decision, and the gate for MV1 (PREREG.md section 6; deterministic).

The harvest target is lv x (1 + max(m x vol, floor)) with m = 2 and vol = the SD of the last 30 daily log returns at the previous engine close, so
a floor decides exactly when vol < floor / m. MV0 counts the days of 2018-01-01..2025-12-08 below each of the three limits, from the
frozen harvest's own volatility series and nothing else: no ladder, lot, fill, price or return is read. It prints counts and shares only.

  floor 0.3%  stage 0 at the 0% fee        vol below 0.15% a day
  floor 0.5%  the policy                   vol below 0.25% a day        MV1 runs when this holds on at least 5% of the days
  floor 0.8%  stage 0 at the 0.25% fee     vol below 0.40% a day

The other decisions of minmove.DECISIONS: missed_need and cost_gate have constant limits on both sides, so they differ on every decision by a
constant; swing_target is counted forward only (livebot._swing_levels was not ported by L2). The forward half comes from the owner's machine
and never opens MV1.

gate.json, read by HV: mv1_runs, share, mv1_keys_registered_by. Closed: this batch registers MV1's five keys and archives them ('not run: the
policy does not bind'). Open: HV registers them, with mv1_arms() of this file, and runs MV1 (as an estimate: L2's power gate leaves the harvest arms no test).

  python3 -B b_mv0.py                          the real run (needs out/run_ok_MV0.json and a complete TF0)
  python3 -B b_mv0.py --dry PW-closed --to DIR (or PW-open)"""
import sys; sys.dont_write_bytecode = True
import os, pickle

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import v12_run as R
import numpy as np, pandas as pd
import lib, lib_engine
import v12_worlds as VW
import l2_c1_worlds as W

M_TARGET, POLICY, SHARE_MIN = 2., .005, .05                      # harvest m, the policy's move, MV1's gate
FEES = (0., .0025); STAGE0 = {0.: .003, .0025: .008}             # stage 0's floor: 2 x fee + 0.3%
DAY_A, DAY_B, SPLIT = '2018-01-01', '2025-12-08', '2022-01-01'
CLOSED = 'not run: the policy does not bind'

ARMS = [R.Arm('MV0', 'deterministic', 'MV0 census of the decisions the 0.5% move changes', 'MV0', dict(entry='MV0', m=M_TARGET, policy=POLICY, stage0={str(k): v for k, v in STAGE0.items()}, gate=SHARE_MIN, input="the frozen harvest's 30-day volatility"), (DAY_A, DAY_B))]

def mv1_arms(archived=None):
    """MV1's five keys (2.9): the arm at the 0% fee, the 0.25% fee readout and the three other fill rules, at 1,000 USD only"""
    c = dict(entry='MV1', account=1000, m=M_TARGET, policy=POLICY); a = lambda i, name, kind='variant', note='readout', **k: R.Arm(i, 'F-SLEEVE', name, 'MV1', dict(c, **k), (DAY_A, DAY_B), kind=kind, note=note, seen=False, archived=archived)
    return [a('MV1', 'MV1 policy against stage 0 at the 0% fee', 'test', 'related R61, not a re-test', fee=0., stage0=STAGE0[0.], fill='0.05%'),
            a('MV1-fee25', 'MV1 at the 0.25% fee', fee=.0025, stage0=STAGE0[.0025], fill='0.05%')] + [a(f'MV1-fill-{f}', f'MV1 with a trade-through of {f}', note='reading', fee=0., stage0=STAGE0[0.], fill=f) for f in ('0.10%', '0.15%', '1bp')]


def vol_by_day():
    """the volatility known on each day of the census: the frozen build's 30-day SD at the previous engine close. The cached series is cut before
    S3 before anything is computed from it"""
    p = lib_engine._input_file('I.pkl')
    with open(p, 'rb') as f: v = pickle.load(f)['vol']
    v = lib.s3_cut(v, "the harvest's volatility", src=(p,)); i = pd.DatetimeIndex(v.index); i = (i if i.tz is not None else i.tz_localize('UTC')).normalize()
    return pd.Series(np.asarray(v, float), index=i + pd.Timedelta(days=1)).reindex(pd.date_range(DAY_A, DAY_B, tz='UTC', freq='D'))

def count(v):
    """days per window with the volatility below floor / m, for the three floors"""
    rows = []; late = v.index >= pd.Timestamp(SPLIT, tz='UTC')
    for w, k in (('S1i', ~late), ('S2', late), ('S1i+S2', np.ones(len(v), bool))):
        x = v[k].to_numpy(); n = int(np.isfinite(x).sum())
        for what, fee, fl in (('stage 0', 0., STAGE0[0.]), ('policy', None, POLICY), ('stage 0', .0025, STAGE0[.0025])):
            b = int((x < fl / M_TARGET).sum()); rows.append(dict(window=w, rule=what, fee_pct='any' if fee is None else fee * 100, floor_pct=fl * 100, binds_below_vol_pct=fl / M_TARGET * 100, days=n, days_without_vol=len(x) - n, days_floor_binds=b, share=b / n if n else None))
    return rows

def decisions(rows):
    """every decision of minmove.DECISIONS: both thresholds, the largest difference in points, and on how many decisions it is that or smaller"""
    MM = lib.snap('minmove'); all_ = {x['floor_pct']: x for x in rows if x['window'] == 'S1i+S2'}; out = []
    for kind in MM.DECISIONS:
        for fee in FEES if kind == 'hv_target' else FEES[:1]:
            t = MM.thresholds(dict(mode='on'), fee=fee)[kind]; s0, pol = t['stage0'], t['policy']
            if abs(pol - POLICY) > 1e-12 or (kind == 'hv_target' and abs(s0 - STAGE0[fee]) > 1e-12): raise RuntimeError(f'{kind}: the snapshot of minmove does not give the thresholds of section 6')
            r = dict(decision=kind, money=bool(t['money']), fee_pct=fee * 100 if kind == 'hv_target' else '', stage0_pct=None if s0 is None else s0 * 100, policy_pct=pol * 100, largest_difference_points=pol * 100 - (s0 or 0.) * 100, counted='', differs='', share='', by_the_largest='', by_less='', note='')
            if kind == 'hv_target':
                lo, hi = all_[min(s0, pol) * 100], all_[max(s0, pol) * 100]; r.update(counted=hi['days'], differs=hi['days_floor_binds'], share=hi['share'], by_the_largest=lo['days_floor_binds'], by_less=hi['days_floor_binds'] - lo['days_floor_binds'], note='days')
            elif kind == 'swing_target': r.update(note='counted forward only: livebot._swing_levels was not ported')
            else: r.update(share=1. if t['differs'] else 0., note='two constants: every decision')
            out.append(r)
    return out

def census(ctx):
    rows = count(vol_by_day()); return dict(counts=rows, decisions=decisions(rows))


def finish(ctx, r):
    c = r['census']; g = next(x for x in c['counts'] if x['window'] == 'S1i+S2' and x['rule'] == 'policy')
    if not g['days']: raise RuntimeError('no day has a volatility: the census cannot decide the gate')
    opens = g['share'] >= SHARE_MIN; pc = lambda x: f"{x['days_floor_binds']} of {x['days']} days ({x['share']:.2%})" if x['days'] else 'no day'
    say = [f"MV0 {x['window']}: the floor of {x['floor_pct']:g}% ({x['rule']}{'' if x['fee_pct'] == 'any' else ' at the ' + format(x['fee_pct'], 'g') + '% fee'}) binds on {pc(x)}" for x in c['counts']]
    say += [f"MV0 {x['decision']}{'' if x['fee_pct'] == '' else ' at the ' + format(x['fee_pct'], 'g') + '% fee'}: " + (x['note'] if x['decision'] == 'swing_target' else f"differs on {x['share']:.2%} of the decisions, by up to {x['largest_difference_points']:+.2f} points" + (f" ({x['by_the_largest']} days by that, {x['by_less']} days by less)" if x['decision'] == 'hv_target' else '')) for x in c['decisions']]
    say += [f"MV1 {'runs inside HV' if opens else 'is registered and archived, ' + CLOSED} (gate: at least {SHARE_MIN:.0%} of days at the 0% fee)"]
    gate = dict(passed=True, mv1_runs=opens, share=g['share'], days=g['days'], limit=SHARE_MIN, mv1_keys_registered_by='HV' if opens else 'MV0')
    return R.Result(files={'MV0_counts.csv': c['counts'], 'MV0_decisions.csv': c['decisions']}, outcomes={'MV0': R.Outcome('ran', n=g['days'], note='the policy binds: MV1 runs' if opens else 'the policy does not bind: MV1 does not run')}, summary=say, gate=gate, late_arms=[] if opens else mv1_arms(CLOSED))


def vol_world(sigma):
    """a cached engine input with nothing but a volatility series, built from the daily closes of a PW path at `sigma` a day"""
    def build(ctx, folder):
        i = pd.date_range('2014-01-01', '2026-12-08', tz='UTC', freq='D'); dc = W.pw_bars(VW.words(ctx.seed(0, R.W_PW)), len(i), sigma, 0., W.profile('flat'), W.NOTRADE)[4]
        v = pd.Series(np.log(dc), index=i).diff().rolling(30, min_periods=30).std(); os.makedirs(os.path.join(folder, 'cache'), exist_ok=True)
        with open(os.path.join(folder, 'cache', 'I.pkl'), 'wb') as f: pickle.dump(dict(vol=v, idx=i), f)
    return build

OK = {'TF0': dict(passed=True)}
WORLDS = {'PW-closed': R.World(vol_world(.03), gates=OK, about='3% a day: the floors never bind, MV1 is archived'), 'PW-open': R.World(vol_world(.0025), gates=OK, about='0.25% a day: the policy binds on more than 5% of days, MV1 opens')}
BATCH = R.Batch('MV0', b=4, script=__file__, arms=ARMS, steps=[('census', census)], finish=finish, needs=('TF0',), worlds=WORLDS, planned={'deterministic': 1}, about='MV0: the census of the 0.5% move and the gate for MV1')

if __name__ == '__main__': sys.exit(R.main(BATCH))
