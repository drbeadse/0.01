"""9.1: the local brain. It decides without any connection: no Anthropic, no internet beyond the price feed. It is not a language model.
It is the evidence policy of this bot, written as code, on top of the models that are trained on this computer (pathmodel.py):
  * the BTC share: V7's own core target (the only allocation rule that passed its test); kept as it is when the target is unknown;
  * the short (9.2): half of V7's own short size while V7's short window is open, on paper (R6b passed in both periods; the full size,
    R6, failed its drawdown gate); the harvest on unless the account is halted (R3 passed);
  * what it expects in the next 4 hours: up more than 0.5%, down more than 0.5%, or neither, each with a probability from the local direction
    model (9.2: the rich model when it is trained and its recent score is not negative, else the 9.0 model; weighted by its own live
    score) and the measured share of quiet 4-hour windows at this volatility. The most likely one is stated and graded like every expectation;
  * limit plans: the engine's plans whose expected value is above 0.05% and that no lesson blocks (up to 3), on paper.
It answers in the same shape as Claude, so it runs on the same paper account, is graded the same way, and is one family of the closed loop.
When Claude is not reachable (no key, the daily cap, the service down) the main brain uses it at once instead of waiting.

9.9.4 (the brain did not learn from anything: on a real install its hourly grading failed every hour, and when it did run, this brain
wrote no lesson and never used its own record):
  * its stated chance is corrected by its own graded record: in the band of chances it said, what happened, shrunk toward what it said
    (weight 10) once that band has at least 15 graded expectations;
  * a lesson from its own record every 10 graded expectations (hit rate against the chance it gave, and the skill against a constant guess);
  * the four views come from every horizon at once (allhz.py: a day to a year, the position in each range, the day's 80% band, the chance
    of a move larger than a round trip, how many horizons are calibrated) when that view is ready; the share of BTC is still V7's."""


def decide(ctx, brain):
    mk = ctx.get('market') or {}; pl = ctx.get('plan') or {}; e9 = ctx.get('engine9') or {}; acc = ctx.get('account') or {}
    prev = float(brain.st['paper'].get('exposure') or 0.); tgt = (pl.get('core') or {}).get('target')
    if tgt is None: tgt = mk.get('v7_core_target')
    x = float(tgt) if tgt is not None else prev
    now = e9.get('now') or {}; sk = e9.get('skill') or {}; de = sk.get('dir0e') or {}; expect = None; flat = now.get('flat4')
    rich = de.get('now_pct') is not None and float(de.get('trust', 1.)) > 0; d0 = de if rich else (sk.get('dir0') or {})
    sf = mk.get('v7_short_frac'); short = round(min(.5, max(0., .5 * float(sf))), 4) if sf else 0.               # 9.2: R6b, half of V7's short
    ev = (ctx.get('events') or {}).get('now') or {}; evt = ', '.join(f"{a['name']} (פי {a['mult']})" for a in (ev.get('active') or []) if a.get('mult'))
    if flat is not None and d0.get('now_pct') is not None and d0.get('base_pct') is not None:
        b = d0['base_pct'] / 100; p = b + float(d0.get('trust', 1.)) * (d0['now_pct'] / 100 - b)
        best = max((('flat', flat), ('up', (1 - flat) * p), ('down', (1 - flat) * (1 - p))), key=lambda z: z[1])
        expect = dict(dir=best[0], p=round(float(best[1]), 3), h=4, move_pct=.5)
    cal_note = None
    if expect is not None:
        try:
            cal = brain.calibration(); p0 = expect['p']
            for row in cal.get('table') or []:
                lo, hi = (float(x) / 100 for x in row['said'].rstrip('%').split('-'))
                if lo <= p0 < (hi if hi < 1 else 1.01) and row['n'] >= 15:
                    p1 = (row['n'] * row['happened_pct'] / 100 + 10 * p0) / (row['n'] + 10)
                    expect['p'] = round(float(min(.95, max(.05, p1))), 3); cal_note = f"הסיכוי תוקן לפי הכיול שלי: {p0 * 100:.0f}% → {expect['p'] * 100:.0f}% ({row['n']} ציפיות בטווח הזה, קרה {row['happened_pct']}%). "
                    break
        except Exception: pass
    lessons = []
    try:
        rec = brain.record(); n = int(rec.get('n') or 0)
        if n >= 10:
            lessons.append(f"אחרי {n // 10 * 10} ציפיות שנבדקו: פגעתי ב-{rec['hit_pct']}% כשהסיכוי הממוצע שנתתי היה {rec['mean_p_pct']}%; "
                           + (f"יכולת מול ניחוש קבוע {rec['skill']}%" if rec.get('skill') is not None else 'עוד אין יכולת שאפשר למדוד') + '.')
    except Exception: pass
    plans = [dict(off=q['off'], tp=q['tp'], sl=q['sl']) for q in sorted(now.get('plans') or [], key=lambda q: -q['ev_pct']) if q['ev_pct'] > .05 and q.get('lesson') != 'bad'][:3]
    halted = bool(acc.get('halts')); f = lambda v, n=1: '—' if v is None else f'{v:+.{n}f}%'
    views = dict(trend=f"30 יום {f(mk.get('ret_30d_pct'))}, מרחק מממוצע 200 יום {f(mk.get('ma200_dist_pct'))}",
                 meanrev=f"מיקום בטווח 90 יום: {mk.get('pos90', '—')} (0 = תחתית, 1 = שיא)", vol=f"תנודתיות יומית {mk.get('vol30_daily_pct', '—')}%" + (f", {now.get('cell_text')}" if now.get('cell_text') else '') + (f'; עכשיו: {evt}' if evt else ''),
                 risk=f"ירידה מהשיא {f(mk.get('dd_from_ath_pct'))}" + ('; החשבון בעצירה' if halted else ''))
    hl = ctx.get('horizons_lines')
    if isinstance(hl, list): hl = None                                         # 9.9.5: only the dict of 9.9.4 (a list here is from a broken caller)
    if hl:                                                                     # 9.9.4: every horizon at once
        views = dict(trend=hl['trend'], meanrev=hl['meanrev'], vol=hl['vol'] + (f'; עכשיו: {evt}' if evt else ''),
                     risk=hl['risk'] + f"; ירידה מהשיא {f(mk.get('dd_from_ath_pct'))}" + ('; החשבון בעצירה' if halted else ''))
    dvb = ctx.get('dvol_bands')
    if dvb and isinstance(dvb, list): views['vol'] = views['vol'] + '; ' + str(dvb[0])          # 9.9.5: the 7-day DVOL range (passed C11)
    why = ('מוח מקומי (בלי חיבור): ' + (f'יעד הליבה של V7 הוא {x * 100:.0f}%, הכלל היחיד שעבר מבחן. ' if tgt is not None else f'יעד V7 לא ידוע עכשיו, נשאר על {x * 100:.0f}%. ')
           + (f'שורט על נייר: {short * 100:.0f}% מהחשבון, חצי מהגודל של V7 (R6b עבר). ' if short > 0 else 'חלון השורט של V7 סגור: בלי שורט. ')
           + (f"ציפייה ל-4 שעות מ{'המודל העשיר' if rich else 'המודל המקומי'}: {expect['dir']} בסיכוי {expect['p'] * 100:.0f}%. " if expect else 'מנוע הניבוי עוד לא מאומן, אין ציפייה. ')
           + (cal_note or '')
           + (f'{len(plans)} תוכניות לימיט עם רווח צפוי חיובי, על נייר.' if plans else 'אין תוכנית לימיט עם רווח צפוי מעל 0.05%.'))
    return dict(exposure=round(min(1., max(0., x)), 4), short=short, harvest='off' if halted else 'on', next_h=int(brain.st['cfg'].get('every_h') or 24), expect=expect, why=why,
                rules=[], views=views, plans=plans, lessons=lessons, conds=[])
