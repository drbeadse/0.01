"""V0.11 stage 2, batch S2E (second fix round, S2E-R5): who writes the state that real money reads. scan() reads every app/*.py and lists each call of a function
that changes real money and each write of the state itself, with the function it stands in; WRITERS is the list of those that may. One more function or file is a failure
of test_v011_s2e.py E14 until it is read and added here.

What it sees: a call by the function's own name (x.set_swing(...)); a write by the key's own name (x['core_mode'] = ..., del, update, pop, setdefault, clear), on the
thing itself, through .get('experiment') or {}, and through a local name that was given to it in the same function.
What it does not see: a key or a function name that is built at run time (getattr, x[k]); a part of the state that was handed to another function or kept under another name there; one more line
inside a function that is allowed; and a value that comes from the settings file."""
import ast, os, re

BOX = ('experiment', 'modules', 'champion', 'swing_ok', 'harvest')          # a part of the state with its own dictionary: any write into it counts ('harvest': only the keys of HARVEST)
KEYS = ('core_mode', 'budget_in', 'lab_rules', 'lab_trial_share', 'hv_variant') + BOX          # a key that says by itself what it is
HARVEST = ('mode', 'confirmed', 'real', 'budget')
W = dict(  # what: 'file:function,function file:function'. Dictionaries of a page, a plan or a paper twin stand here too, because their names are the same; the note beside them says so
    call_set_harvest='authority.py:daily engine.py:_gov_harvest_apply,do_POST livebot.py:_hv_release,auto_pause,auto_raise,hv_owner_real,raise_answer loop.py:_ladder,_raise,accept,decide',
    call__set_harvest='livebot.py:set_harvest', call_auto_pause='authority.py:daily loop.py:_ladder,decide', call_auto_raise='loop.py:_raise', call_hv_sell_all='engine.py:do_POST',
    call_hv_owner_real='engine.py:_gov_harvest_apply,do_POST,module_set livebot.py:raise_answer loop.py:accept', call_hv_restore='engine.py:_gov_harvest_apply',
    call_hv_release_cash='authority.py:daily livebot.py:_hv_rel_step,_hv_release,_stop_finish', call_hv_move_release='engine.py:_gov_module_apply,auth_routes,module_set',
    call_module_shadow='engine.py:module_set,proposal_answer livebot.py:demote_answer,harm_answer', call_module_real='engine.py:_gov_module_apply,module_set', call_module_set='engine.py:do_POST,proposal_answer',
    call_set_swing='engine.py:do_POST', call_set_core_mode='engine.py:auth_routes,do_POST', call_set_risk='engine.py:do_POST,rules_apply', call_liquidate='engine.py:do_POST', call_set_halt_mode='engine.py:do_POST',
    call_set_mode='authority.py:set engine.py:do_POST',          # (authority.set: the mode of the lessons)
    call_set_experiment='engine.py:auth_routes,do_POST', call_stop_experiment='engine.py:do_POST,rc99_daily,sleeve_set livebot.py:harm_answer',
    call_stop_sleeve='engine.py:sleeve_set livebot.py:harm_answer', call_restart_sleeve='engine.py:_gov_sleeve_apply,sleeve_set', call_sleeve_set='engine.py:do_POST,proposal_answer',
    call_harm_answer='engine.py:proposal_answer,sleeve_set', call_demote_answer='engine.py:proposal_answer', call_raise_answer='engine.py:_gov_module_apply,proposal_answer', call_proposal_answer='engine.py:module_set',
    call_set_envelope='authority.py:set engine.py:do_POST', call_set_autonomy='authority.py:_ladder_own,release,set engine.py:do_POST', call_set_loss_stop='engine.py:_gov_loss_stop_apply,loss_stop_route',
    call_set_authority='authority.py:daily,set engine.py:_gov_ai_apply,authority_approve,do_POST,gov_tick',
    write_account_mode='lessons.py:set_mode livebot.py:_switch_mode twins.py:anchor upgrade.py:turn_live_off',          # (lessons, upgrade, twins: the mode of the lessons, an upgrade that turns real money off, the paper twin)
    write_ai_authority='aibrain.py:check_authority,set_authority authority.py:A engine.py:_gov_ai_undo',          # (authority.A: its own record)
    write_budget_in='livebot.py:_hv_cash_check,_hv_replay_set,_set_harvest,hv_release_cash',
    write_champion='arena.py:step authority.py:_connect,_do,_ended,apply,champion_target engine.py:hold_champion_down,live_plan_one',          # (arena, live_plan_one: the paper arena and the plan)
    write_core_mode='livebot.py:_mod_apply,_mod_facts,set_core_mode,set_experiment',          # (_mod_facts: the line of the journal)
    write_enforce='engine.py:_enforce_set,auth_routes',          # (_enforce_set: the owner's switches; auth_routes: the gates)
    write_experiment='allocator.py:want_of authority.py:_connect,apply engine.py:env_exp,env_plan,requirements_view livebot.py:_ctl_boot,_experiment_target,_mod_apply,_mod_replay,set_experiment,stop_experiment',          # (allocator, env_*, requirements_view: the plan and a page)
    write_harvest_budget='livebot.py:_hv_cash_check,_hv_replay_last,_hv_replay_set,_set_harvest,hv_release_cash',
    write_harvest_confirmed='livebot.py:_hv_replay_last,_set_harvest',
    write_harvest_mode='livebot.py:_hv_liquidate,_hv_rel_step,_hv_replay_last,_hv_replay_set,_mod_replay,_mod_set,_set_harvest,_stop_finish,hv_sell_all twins.py:_unshadow',          # (twins: the paper twin's own books)
    write_harvest_real='livebot.py:_hv_replay_set,_set_harvest',
    write_harvest_whole='livebot.py:_hv,_hv_replay_last,_hv_unrefuse,hv_restore',
    write_hv_variant='authority.py:_do',
    write_lab_rules='livebot.py:_mod_apply,set_risk',
    write_lab_trial_share='livebot.py:_mod_apply',          # (set_risk writes it by a name that is built at run time: not seen)
    write_modules='livebot.py:_hv_replay_last,_mod_replay,_mod_set,hv_owner_real,hv_restore,module_real twins.py:_acts,_full,_unshadow,anchor',          # (twins: the paper twin's own books)
    write_swing_ok='livebot.py:_mod_apply,_mod_replay,set_swing',
)


def table(w=None):
    return {k: {(f, n) for part in v.split() for f, ns in [part.split(':')] for n in ns.split(',')} for k, v in (w or W).items()}


def _boxed(text):
    """which part of the state an expression is, or None: st['experiment'], self.st.get('experiment') or {}, st.setdefault('modules', {}), self._hv()"""
    t = re.sub(r"(\s+or\s+\{\}\)?)+$", '', text.strip()).strip('()') if text.rstrip(')').endswith('or {}') else text.strip()
    if re.search(r'_hv\(?\)?$', t): return 'harvest'
    m = re.search(r"(?:\[|get\(|setdefault\()'(%s)'(?:, [^()]*(?:\(\))?)?[\])]?$" % '|'.join(BOX), t)
    return m.group(1) if m else None


def scan(app):
    calls = {k[5:] for k in W if k.startswith('call_')}; out = {}
    for f in sorted(x for x in os.listdir(app) if x.endswith('.py')):
        def visit(n, fn, names):
            for c in ast.iter_child_nodes(n):
                g, nm = fn, names
                if fn is None and isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    g, nm = c.name, {'C': "get('champion')"} if f == 'authority.py' else {}          # (authority.py hands the champion's record on under this name)
                put = lambda what: out.setdefault(what, set()).add((f, g or '<module>'))

                def write(x, k):
                    s = ast.unparse(x); b = _boxed(nm.get(s, s))
                    if b and (b != 'harvest' or k in HARVEST or k is None): put('write_' + (b if b != 'harvest' else 'harvest_' + (k or 'whole')))
                    if k in KEYS and k != 'harvest': put('write_' + k)
                    if k == 'harvest' and re.search(r'\bst$', s): put('write_harvest_whole')
                    if k == 'enforce' and re.search(r'cfg$', s): put('write_enforce')
                    if k in ('mode', 'authority') and re.search(r'\bst$', s): put('write_account_mode' if k == 'mode' else 'write_ai_authority')

                if isinstance(c, (ast.Assign, ast.NamedExpr)):
                    for x in (c.targets if isinstance(c, ast.Assign) else [c.target]):
                        for l, r in (zip(x.elts, c.value.elts) if isinstance(x, ast.Tuple) and isinstance(c.value, ast.Tuple) and len(x.elts) == len(c.value.elts) else [(x, c.value)]):
                            if isinstance(l, ast.Name):
                                s = ast.unparse(r)
                                if _boxed(s): nm[l.id] = s
                                elif l.id in nm and f != 'authority.py': nm.pop(l.id)
                if isinstance(c, ast.Call):
                    F = c.func; a = F.attr if isinstance(F, ast.Attribute) else F.id if isinstance(F, ast.Name) else None
                    if a in calls: put('call_' + a)
                    if isinstance(F, ast.Attribute) and a in ('update', 'pop', 'setdefault', 'clear'):
                        if a == 'update': ks = [k.arg for k in c.keywords] + [getattr(k, 'value', None) for x in c.args for d in ast.walk(x) if isinstance(d, ast.Dict) for k in d.keys]
                        else: ks = [getattr(c.args[0], 'value', None)] if c.args else []
                        for k in ks or [None]: write(F.value, k)
                for x in (c.targets if isinstance(c, (ast.Assign, ast.Delete)) else [c.target] if isinstance(c, (ast.AugAssign, ast.AnnAssign)) else []):
                    for z in ast.walk(x):
                        if isinstance(z, ast.Subscript) and isinstance(z.ctx, (ast.Store, ast.Del)): write(z.value, getattr(z.slice, 'value', None))
                visit(c, g, nm)
        with open(os.path.join(app, f), encoding='utf-8') as fh: tree = ast.parse(fh.read())
        for n in tree.body: visit(n if isinstance(n, ast.ClassDef) else ast.Module(body=[n], type_ignores=[]), None, {})
    return out


if __name__ == '__main__':
    import sys
    o = scan(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'app')); T = table()
    for k in sorted(set(o) | set(T)):
        if o.get(k, set()) != T.get(k, set()): print(k, 'not in the list:', sorted(o.get(k, set()) - T.get(k, set())), 'not in the code:', sorted(T.get(k, set()) - o.get(k, set())))
