"""9.9: the cause chain (the map's white "every change in the account is linked to the signal that caused it"). For every fill in the live
journal (state/<account>/journal.csv): the order it filled, the sleeve that sent it, and the signal behind that sleeve's decision:
  core      V7's target that day (from V7's own days) and the change from the day before, plus the manager's answer of that day;
  harvest   the lot's level (the journal note) and the day's volatility;
  margin    the half short (V7's short size that day);
  ai        the AI brain's decision closest before the order, with its reason;
  manual    the user.
And the effect: the order's size against the account at that moment. Built from files only; nothing here trades."""
import csv, json, os
import pandas as pd


def read_journal(path):
    out = []
    if not os.path.exists(path): return out
    try:
        with open(path, encoding='utf-8') as f:
            for r in csv.DictReader(f): out.append(r)
    except Exception: pass
    return out


def chain(journal, days7=None, ai_decisions=None, manager=None, limit=40):
    """journal: rows of journal.csv; days7: V7's days (target as a fraction, short_btc); ai_decisions: the AI brain's records; manager: the
    manager's daily records (portfolio.load). Returns the newest `limit` fills with their chain."""
    places = {r.get('cid'): r for r in journal if r.get('kind') == 'place'}; out = []
    tg = None
    if days7 is not None and len(days7) and 'target' in days7:
        tg = pd.to_numeric(days7['target'], errors='coerce'); tg = tg * 100 if tg.abs().max() <= 1.0001 else tg
        tg.index = pd.DatetimeIndex(tg.index).strftime('%Y-%m-%d')
    mg = {m.get('day'): m for m in (manager or [])}; ai = sorted(ai_decisions or [], key=lambda d: str(d.get('when') or d.get('t') or ''))
    for r in [x for x in journal if x.get('kind') == 'fill'][-limit:][::-1]:
        t = r.get('t') or ''; day = t[:10]; sl = r.get('sleeve') or ''; p = places.get(r.get('cid')) or {}
        sig = dict(kind=sl, text='')
        if sl == 'core' and tg is not None:
            prev_days = [d for d in tg.index if d <= day]
            if prev_days:
                d0 = prev_days[-1]; i = list(tg.index).index(d0); now_ = float(tg.iloc[i]); before = float(tg.iloc[i - 1]) if i > 0 else None
                sig.update(text=f'יעד V7 ביום {d0}: {now_:.0f}%' + (f' (לפני: {before:.0f}%)' if before is not None else ''), v7_target_pct=now_, v7_prev_pct=before)
        elif sl == 'harvest': sig.update(text='מנת קציר: ' + (r.get('note') or p.get('note') or 'רמה לפי התנודתיות'))
        elif sl in ('margin', 'short'): sig.update(text='השורט בחצי גודל של V7')
        elif sl == 'ai':
            prior = [d for d in ai if str(d.get('when') or d.get('t') or '') <= t]
            if prior: d = prior[-1]; sig.update(text='החלטת המוח: ' + str(d.get('why') or '')[:160], decided=str(d.get('when') or d.get('t')))
        elif sl == 'manual': sig.update(text='פקודה שלך')
        m = mg.get(day); out.append(dict(t=t, sleeve=sl, side=r.get('side'), qty=r.get('qty'), price=r.get('price'), usd=r.get('usd'), fee=r.get('fee'), cid=r.get('cid'),
                                       order=dict(placed=p.get('t'), note=p.get('note')), signal=sig, manager=(m or {}).get('action')))
    return out


def view(home, days7=None, ai_decisions=None, manager=None, account='main'):
    jp = os.path.join(home, 'state', 'live' if account == 'main' else f'live_{account}', 'journal.csv')
    rows = chain(read_journal(jp), days7, ai_decisions, manager)
    return dict(ok=True, rows=rows, journal=os.path.relpath(jp, home), n=len(rows), note='כל מילוי בחשבון האמיתי, עם הפקודה, השרוול והאות שגרם לו' if rows else 'עוד אין מילויים בחשבון האמיתי')
