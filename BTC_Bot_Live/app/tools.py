#!/usr/bin/env python3
"""7.3 tools: backup and restore (move the bot to another computer), the full export file for Claude, the unified order
ledger (paper + real), and the performance report (trading, execution, forecasts, system) with recommendations.
Nothing here places or changes an order."""
import os, io, json, time, zipfile, hashlib, shutil, re, math, datetime as dt

BOT = 'BTC_Bot_Live'
# what a backup carries: everything that cannot be downloaded again. History candles, Python and the code are not in it.
BACKUP_DIRS = ('state', 'data/collect', 'learn')                  # backup.full = false (V0.01 and earlier)
BACKUP_FILES = ('data/live_1min.csv', 'config.json')
# V0.02 (backup.full, on by default): everything the bot made itself. Every folder under data/ goes in, except what is downloaded again
# from public sources or rebuilt from them; a folder added in a later version goes in by itself. The recordings and the time machine are
# kept by day: the last record_days / snapshot_days days (14; the daily automatic backup keeps auto_record_days of recordings, 2, so 14 of
# them do not fill the disk). The manifest says what is left out and why.
DATA_PUBLIC = {'historical': 'היסטוריית הדקות של Bitstamp: ציבורית, יורדת מחדש', 'updates': 'עדכוני הדקות: ציבוריים, יורדים מחדש',
               'official': 'קובץ הדקות הרשמי: ציבורי, יורד מחדש', 'eth': 'נרות האתריום: ציבוריים, יורדים מחדש',
               'coins': 'נרות ודמי מימון של 15 מטבעות: ציבוריים, יורדים מחדש', 'hist': 'המאגר של 28 הטווחים (כחצי GB): נבנה מחדש מהקבצים הציבוריים'}
DAY_DIRS = ('data/record', 'state/snapshots')                       # kept by day, and merged on restore (older days on this computer stay)
BACKUP_CFG = dict(full=True, record_days=14, auto_record_days=2, snapshot_days=14,
                  # V0.11 stage 1, batch F4 (FB-17): sure = the automatic backup is written straight to the disk (not built in memory), opened and
                  # checked before it counts, made first_after_s after every start when today has none, retried every retry_min minutes after a
                  # failure, and its result is kept for the pages (state/backup_status.json); auto_keys: the keys go in only when asked (false)
                  sure=True, first_after_s=120, retry_min=20, auto_keys=False, keep=14,
                  # F4 fix round: min_free_mb = what the disk keeps free beyond the backup's own size (the money path's state writes need it);
                  # under it nothing is written and the try fails with 'no disk space' (the retries back off: retry_min, x2, x4, x8)
                  min_free_mb=200)
SKIP_PARTS = ('__pycache__',)
MAX_RESTORE = 2_000_000_000          # 2 GB uncompressed, a sanity limit
TEXT_EXT = ('.csv', '.json', '.log', '.txt', '.md', '.jsonl')


def _now(): return dt.datetime.now().strftime('%Y%m%d_%H%M')


# V0.11 (stage 0, S0-17): a restore writes every file it extracts and every state file it changes atomically (a temporary file flushed to the
# disk, then renamed; V0.10 wrote the state files in place and the extracted ones without a flush), and real money is turned off in the
# executor's older copies state.json.1/.2 too (live.safety.state_gens), so a fallback to one of them never trades. config.json
# "backup": {"atomic_state": false}, or ATOMIC_STATE = False here, gives V0.10. (Read from config.json itself: a restore runs before the
# engine reads its settings.) Fix round: only the settings, the keys and the state files are flushed one by one (_sync_member; a flush per
# file made a full backup slow to restore), and state/restored.json carries an id the executor compares instead of file times.
ATOMIC_STATE = True


def _wbytes(path, data, atomic):
    tmp = f'{path}.tmp'
    try:
        with open(tmp, 'wb') as fh:
            fh.write(data)
            if atomic: fh.flush(); os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        try: os.remove(tmp)
        except OSError: pass
        raise


def _sync_member(n):
    """V0.11 (S0-17 fix round): the members a restore flushes to the disk one by one: the settings, the keys and the state files (state/*.json,
    the executor's state.json and its older copies; not the time machine's snapshots). The rest (recordings, snapshots, results) is written
    through a temporary file and a rename without a flush each: a flush per file made a full backup of thousands of files slow to restore."""
    b = n.rsplit('/', 1)[-1]
    return n == 'config.json' or n.startswith('secrets/') or (n.startswith('state/') and '/snapshots/' not in n and (b.endswith('.json') or '.json.' in b))


def _wjson(path, obj, atomic, **kw):
    if not atomic: json.dump(obj, open(path, 'w', encoding='utf-8'), **kw); return
    _wbytes(path, json.dumps(obj, **kw).encode('utf-8'), True)


def _full(): return bool(BACKUP_CFG.get('full', True))


def _cont(home, key, default=True):
    """V0.11: continuity.<key> of that folder (config.json, else config.example.json); a missing key gives the default"""
    for f in ('config.json', 'config.example.json'):
        try:
            v = (json.load(open(os.path.join(home, f), encoding='utf-8')).get('continuity') or {}).get(key, default)
            return default if v is None else bool(v)
        except Exception: continue
    return default


def _backup_dirs(home):
    """the folders a backup carries: V0.01's three, or (backup.full) state, learn and every folder under data/ that is not public"""
    if not _full(): return list(BACKUP_DIRS)
    out = ['state', 'learn']; dd = os.path.join(home, 'data')
    for x in sorted(os.listdir(dd)) if os.path.isdir(dd) else []:
        if os.path.isdir(os.path.join(dd, x)) and x not in DATA_PUBLIC and not x.startswith('.') and x not in SKIP_PARTS: out.append(f'data/{x}')
    return out


def _day_of(name):
    m = re.match(r'^(\d{4}-\d{2}-\d{2})', name or '')
    return m.group(1) if m else None


def _keep_day(name, days):
    """a file of a day folder: kept when its day is one of the last `days` days (a file with no day in its name is kept)"""
    d = _day_of(name)
    if d is None: return True
    if days is None or days <= 0: return False
    return d >= (dt.date.today() - dt.timedelta(days=int(days) - 1)).isoformat()


def _iter_backup_files(home, record_days=None, snapshot_days=None, left=None):
    full = _full(); rd = int(BACKUP_CFG.get('record_days', 14) if record_days is None else record_days); sd = int(BACKUP_CFG.get('snapshot_days', 14) if snapshot_days is None else snapshot_days)
    for d in _backup_dirs(home):
        p = os.path.join(home, d)
        if not os.path.isdir(p): continue
        for root, dirs, files in os.walk(p):
            rel_root = os.path.relpath(root, home).replace(os.sep, '/')
            # 8.0: the time machine (up to 1.5 GB) stays out of backups; V0.02 (backup.full): its last snapshot_days days go in
            dirs[:] = [x for x in dirs if x not in SKIP_PARTS and (full or x not in ('snapshots',))]
            day_dir = next((dd for dd in DAY_DIRS if rel_root == dd or rel_root.startswith(dd + '/')), None)
            for f in sorted(files):
                if f.endswith('.tmp') or f.endswith('.part'): continue
                full_ = os.path.join(root, f); rel = os.path.relpath(full_, home).replace(os.sep, '/')
                if day_dir and not _keep_day(f, rd if day_dir == 'data/record' else sd):
                    if left is not None:
                        k = left.setdefault(day_dir, dict(files=0, mb=0.)); k['files'] += 1
                        try: k['mb'] = round(k['mb'] + os.path.getsize(full_) / 1e6, 2)
                        except OSError: pass
                    continue
                yield full_, rel
    for f in BACKUP_FILES:
        full_ = os.path.join(home, f)
        if os.path.isfile(full_): yield full_, f


def _read(full, tries=3):
    for k in range(tries):
        try:
            with open(full, 'rb') as fh: return fh.read()
        except OSError:
            if k == tries - 1: raise
            time.sleep(.3)


STREAM_MB = 8.          # V0.11 F4 (FB-17): a file larger than this goes into a backup written to the disk in pieces (never whole in memory)


def _snap_copy(full, target):
    """F4 fix round (FB-17): a copy of a large file next to the backup being written (<target>.copy), or None when it cannot be made (the
    file is then compressed from where it is, as before)"""
    tn = getattr(target, 'name', None)
    if not isinstance(tn, str): return None
    cp = tn + '.copy'
    try: shutil.copyfile(full, cp); return cp
    except OSError:
        try: os.remove(cp)
        except OSError: pass
        return None


NO_KEYS = 'אחרי שחזור במחשב אחר צריך להגדיר שוב את המפתחות, את ההתראות לטלפון (טלגרם) ואת הדופק החיצוני: הם לא בגיבוי הזה.'


def make_backup(home, version, include_keys=False, conf=None, record_days=None, snapshot_days=None, target=None):
    """ZIP bytes. Without include_keys the API keys are left out and the Telegram token is blanked in config.json.
    V0.11 F4 (FB-17): target = an open file to write the ZIP to (the automatic backup): the ZIP is never held in memory and a large file is
    copied in pieces; returns (None, manifest). Without target: as before (the bytes, for the download)."""
    buf = io.BytesIO() if target is None else target; files = []; total = 0; left = {}
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for full, rel in _iter_backup_files(home, record_days, snapshot_days, left):
            if target is not None and rel != 'config.json':
                try:
                    sz_ = os.path.getsize(full)
                    if sz_ > STREAM_MB * 1e6:
                        # F4 fix round (FB-17): a copy first (the source file is open only while it is copied, not while it is compressed: on
                        # Windows the engine's os.replace onto a file open elsewhere waits, and its retry is 2 s), then the copy is compressed
                        cp_ = _snap_copy(full, target)
                        try: z.write(cp_ or full, rel)
                        finally:
                            if cp_:
                                try: os.remove(cp_)
                                except OSError: pass
                        files.append(dict(path=rel, bytes=sz_)); total += sz_; continue
                except OSError: continue
            try: b = _read(full)
            except OSError: continue
            if rel == 'config.json':
                # V0.11 (release check): a file with a mistake in it is not copied as it is (its credentials could not be taken out, and a restore
                # could not read it): the settings the bot runs on stand in for it, and without those it stays out of a backup without keys
                try: json.loads(b.decode('utf-8'))
                except Exception:
                    try: import confload as CFL_; b = json.dumps(CFL_.load(full, os.path.join(home, CFL_.KEEP), write=False)[0], ensure_ascii=False, indent=1).encode()
                    except Exception:
                        if PRIVACY_ON() and not include_keys: continue
            if rel == 'config.json' and not include_keys:
                try:
                    c = json.loads(b.decode('utf-8')); c['telegram_token'] = ''; c['telegram_chat_id'] = ''
                    if PRIVACY_ON() and (c.get('ops') or {}).get('heartbeat_url'): c['ops']['heartbeat_url'] = ''      # V0.11 S2D (X7 S4): the heartbeat's address is a credential
                    b = json.dumps(c, ensure_ascii=False, indent=1).encode()
                except Exception: pass
            z.writestr(rel, b); files.append(dict(path=rel, bytes=len(b))); total += len(b)
        if include_keys:                                       # 7.8: every account's keys file (main and the others)
            sd = os.path.join(home, 'secrets')
            for f in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
                if re.fullmatch(r'cex_keys(_[a-z0-9_]{2,20})?\.json|ops\.json', f):          # V0.11 S2D fix round: ops.json = Telegram and the heartbeat (X7 S4)
                    b = _read(os.path.join(sd, f)); z.writestr(f'secrets/{f}', b); files.append(dict(path=f'secrets/{f}', bytes=len(b)))
        man = dict(bot=BOT, kind='backup', version=version, created=dt.datetime.now(dt.timezone.utc).isoformat()[:19], include_keys=bool(include_keys),
                   files=len(files), bytes=total, note='גיבוי של בוט ביטקוין. לשחזור: דף "גיבוי וייצוא" ← שחזור מגיבוי.' + ('' if include_keys else ' ' + NO_KEYS))
        if _full():                                            # V0.02: what is in it, and what is not and why
            rd_ = int(BACKUP_CFG.get('record_days', 14) if record_days is None else record_days); sd_ = int(BACKUP_CFG.get('snapshot_days', 14) if snapshot_days is None else snapshot_days)
            dd_ = os.path.join(home, 'data'); pub = {}
            for x, why in DATA_PUBLIC.items():
                p_ = os.path.join(dd_, x)
                if os.path.isdir(p_):
                    mb_ = 0.
                    for r_, _, fs_ in os.walk(p_):
                        for f_ in fs_:
                            try: mb_ += os.path.getsize(os.path.join(r_, f_)) / 1e6
                            except OSError: pass
                    pub[f'data/{x}'] = dict(why=why, mb=round(mb_, 1))
            man.update(full=True, folders=_backup_dirs(home), days=dict(record=rd_, snapshots=sd_),
                       left_out=dict(public=pub, older_days={k: dict(v, why=f'ימים ישנים מ-{rd_ if k == "data/record" else sd_} הימים האחרונים: נשארים במחשב, ונשמרים בהעתקת התיקייה כולה') for k, v in left.items()},
                                     program='הקוד, הדפים והבדיקות: באים מקובץ ההתקנה', keys=None if include_keys else 'המפתחות: רק כשמבקשים גיבוי עם מפתחות. ' + NO_KEYS))
        else: man.update(full=False)
        # V0.11 (stage 0, S0-24, continuity.live_strict): the fingerprint of each key file of this folder (12 characters, never a key), so the
        # history merge brings a backup's real-account files only into a folder of the same main account; off: V0.10 (none)
        if _cont(home, 'live_strict'):
            try:
                import upgrade as UPG_
                fp_ = UPG_.key_fps(home)
                if fp_: man['key_fp'] = fp_
            except Exception: pass
        z.writestr('backup_manifest.json', json.dumps(man, ensure_ascii=False, indent=1))
    return (buf.getvalue() if target is None else None), man


def _safe(rel):
    rel = rel.replace('\\', '/')
    if rel.startswith('/') or re.match(r'^[A-Za-z]:', rel) or any(p in ('..', '') for p in rel.split('/')): return False
    if rel in BACKUP_FILES or rel in ('backup_manifest.json', 'secrets/cex_keys.json', 'secrets/ops.json') or re.fullmatch(r'secrets/cex_keys_[a-z0-9_]{2,20}\.json', rel): return True
    if any(rel.startswith(d + '/') for d in BACKUP_DIRS): return True
    # V0.02: a full backup's folders: state, learn and data/<folder> that is not public (a folder name of letters, digits, _ and -)
    p = rel.split('/')
    return len(p) >= 3 and p[0] == 'data' and re.fullmatch(r'[A-Za-z0-9_-]{1,40}', p[1]) is not None and p[1] not in DATA_PUBLIC


def check_backup(data):
    """Validates an uploaded backup without writing anything. Returns (ok, info or error)."""
    try: z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile: return False, 'הקובץ אינו ZIP תקין.'
    names = [n for n in z.namelist() if not n.startswith('cleaned/')]          # V0.11 S2D fix round: the cleaned files of a weekly copy (drills.offsite) are for reading, never restored
    if 'backup_manifest.json' not in names: return False, 'זה לא קובץ גיבוי של הבוט (חסר backup_manifest.json). קובץ הייצוא ל-Claude אינו גיבוי.'
    try: man = json.loads(z.read('backup_manifest.json').decode('utf-8'))
    except Exception: return False, 'קובץ התיאור בגיבוי פגום.'
    if man.get('bot') != BOT or man.get('kind') != 'backup': return False, 'הגיבוי אינו של בוט ביטקוין.'
    bad = [n for n in names if not _safe(n)]
    if bad: return False, 'בגיבוי יש נתיבים לא מותרים: ' + ', '.join(bad[:5])
    size = sum(i.file_size for i in z.infolist())
    if size > MAX_RESTORE: return False, 'הגיבוי גדול מדי.'
    t = z.testzip()
    if t: return False, f'קובץ פגום בגיבוי: {t}'
    has_live = 'state/live/state.json' in names
    return True, dict(manifest=man, files=len(names) - 1, mb=round(size / 1e6, 2), has_live=has_live, has_keys=any(n.startswith('secrets/cex_keys') for n in names))


def stage_restore(home, data):
    ok, info = check_backup(data)
    if not ok: return dict(ok=False, error=info)
    d = os.path.join(home, 'restore'); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'pending.zip.tmp'), 'wb').write(data); os.replace(os.path.join(d, 'pending.zip.tmp'), os.path.join(d, 'pending.zip'))
    json.dump(info, open(os.path.join(d, 'pending.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    return dict(ok=True, info=info)


def apply_pending_restore(home, version, log=print):
    """Runs at start-up before any state is read. The current state is saved first to backups/before_restore_*.zip."""
    pz = os.path.join(home, 'restore', 'pending.zip')
    if not os.path.isfile(pz): return None
    data = open(pz, 'rb').read(); ok, info = check_backup(data); stamp = _now()
    done = os.path.join(home, 'restore', f'applied_{stamp}.zip')
    if not ok:
        os.replace(pz, os.path.join(home, 'restore', f'rejected_{stamp}.zip')); log('restore rejected:', info); return dict(ok=False, error=info)
    bdir = os.path.join(home, 'backups'); os.makedirs(bdir, exist_ok=True)
    try:
        cur, _ = make_backup(home, version, include_keys=True); open(os.path.join(bdir, f'before_restore_{stamp}.zip'), 'wb').write(cur)
    except Exception as e: log('restore: could not save the current state first:', type(e).__name__); return dict(ok=False, error='לא ניתן היה לשמור את המצב הנוכחי לפני השחזור; השחזור לא בוצע.')
    z = zipfile.ZipFile(io.BytesIO(data)); names = [n for n in z.namelist() if n != 'backup_manifest.json' and not n.startswith('cleaned/')]
    old_conf = {}
    try: old_conf = json.load(open(os.path.join(home, 'config.json'), encoding='utf-8'))
    except ValueError:          # V0.11 (release check): a mistake in it: the settings the bot ran on, so a restore without keys keeps this computer's Telegram
        try: import confload as CFL_; old_conf = CFL_.load(os.path.join(home, 'config.json'), os.path.join(home, CFL_.KEEP), write=False)[0]
        except Exception: pass
    except Exception: pass
    at_ = ATOMIC_STATE and (old_conf.get('backup') or {}).get('atomic_state', True) is not False if isinstance(old_conf, dict) else ATOMIC_STATE      # V0.11 (S0-17)
    tops = set()
    for n in names:
        p_ = n.split('/')
        if p_[0] in ('state', 'learn') and len(p_) > 1: tops.add(p_[0])
        elif p_[0] == 'data' and len(p_) > 2: tops.add('data/' + p_[1])
    for d in sorted(tops | {d for d in BACKUP_DIRS if any(n.startswith(d + '/') for n in names)}) if not info['manifest'].get('offsite') else ():   # (a weekly copy has no account in it: it adds and deletes nothing) replace these folders as a whole, so nothing from the old state stays mixed in
        if d in DAY_DIRS: continue                          # V0.02: the recordings are merged (older days on this computer stay)
        p = os.path.join(home, d)
        if not os.path.isdir(p): continue
        keep = None
        if d == 'state' and os.path.isdir(os.path.join(p, 'snapshots')):         # V0.02: and the time machine too
            keep = os.path.join(home, 'restore', f'snapshots_keep_{stamp}'); os.makedirs(os.path.dirname(keep), exist_ok=True); shutil.move(os.path.join(p, 'snapshots'), keep)
        shutil.rmtree(p, ignore_errors=True)
        if keep: os.makedirs(p, exist_ok=True); shutil.move(keep, os.path.join(p, 'snapshots'))
    if 'config.json' in names:          # V0.11 (release check): the copy of the settings read last (confload.py) is of the file that is replaced here
        try: os.remove(os.path.join(home, 'upgrades', 'config_last_good.json'))
        except OSError: pass
    for n in names:
        tgt = os.path.join(home, *n.split('/')); os.makedirs(os.path.dirname(tgt), exist_ok=True)
        _wbytes(tgt, z.read(n), at_ and _sync_member(n))
        if n.startswith('secrets/'):                        # V0.11 S2D fix round: as every other writer of this folder
            try: os.chmod(tgt, 0o600)
            except OSError: pass
    if 'config.json' in names:                              # a backup without keys keeps this computer's Telegram details
        try:
            c = json.load(open(os.path.join(home, 'config.json'), encoding='utf-8'))
            for k in ('telegram_token', 'telegram_chat_id'):
                if not c.get(k) and old_conf.get(k): c[k] = old_conf[k]
            hb_ = (old_conf.get('ops') or {}).get('heartbeat_url')
            if hb_ and isinstance(c.get('ops'), dict) and c['ops'].get('heartbeat_url') == '': c['ops']['heartbeat_url'] = hb_      # V0.11 S2D: and its heartbeat address
            _wjson(os.path.join(home, 'config.json'), c, at_, ensure_ascii=False, indent=1)
        except Exception: pass
    was = None                                              # real trading is always off after a restore: two computers must never trade one sub-account
    import glob as _g
    for lp in [os.path.join(home, 'state', 'live', 'state.json')] + sorted(_g.glob(os.path.join(home, 'state', 'live_*', 'state.json'))):   # 7.8: every spot account
        if not os.path.isfile(lp): continue
        try:
            s = json.load(open(lp, encoding='utf-8'))
            if lp == os.path.join(home, 'state', 'live', 'state.json'): was = s.get('mode')
            s['mode'] = 'off'
            s.setdefault('events', []).append(dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), kind='restore', text=f'שוחזר מגיבוי מ-{info["manifest"].get("created")}. המסחר האמיתי כבוי עד הפעלה מחדש.'))
            _wjson(lp, s, at_, ensure_ascii=False, default=str)
        except Exception:
            if at_:
                # V0.11 (S0-17): real money must be off after a restore. When 'off' cannot be written the restored file is set aside (kept,
                # renamed); the executor then reads the older copy with real money off, or starts empty (V0.10: a half-written file)
                try: os.replace(lp, lp + '.restore_failed')
                except OSError: pass
        for g_ in ((lp + '.1', lp + '.2') if at_ else ()):              # V0.11 (S0-17): the older copies too
            try:
                if not os.path.isfile(g_): continue
                s = json.load(open(g_, encoding='utf-8'))
                if isinstance(s, dict) and s.get('mode') != 'off': s['mode'] = 'off'; _wjson(g_, s, True, ensure_ascii=False, default=str)
            except Exception: pass
    for mp in sorted(_g.glob(os.path.join(home, 'state', 'margin_*', 'state.json'))):                                                     # and every margin account back to reading
        try:
            s = json.load(open(mp, encoding='utf-8'))
            if s.get('stage') == 'live': s['stage'] = 'read'
            s.setdefault('events', []).append(dict(t=time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), kind='restore', text='שוחזר מגיבוי; כסף אמיתי במרג\'ין כבוי.'))
            _wjson(mp, s, at_, ensure_ascii=False, default=str)
        except Exception: pass
    rec = dict(**(dict(id=os.urandom(8).hex()) if at_ else {}), applied=dt.datetime.now(dt.timezone.utc).isoformat()[:19], backup_created=info['manifest'].get('created'), backup_version=info['manifest'].get('version'),
               files=info['files'], live_was=was, keys_included=info['has_keys'], saved_before=f'backups/before_restore_{stamp}.zip', **(dict(offsite=True) if info['manifest'].get('offsite') else {}))          # (offsite: a weekly copy, which brought no account and no request back)
    _wjson(os.path.join(home, 'state', 'restored.json'), rec, at_, ensure_ascii=False)
    os.replace(pz, done)
    try: os.remove(os.path.join(home, 'restore', 'pending.json'))
    except OSError: pass
    log('restore applied:', rec); return dict(ok=True, **rec)


def verify_backup(path, man=None):
    """V0.11 F4 (FB-17): a backup counts only when it opens: every member's checksum holds (testzip), its manifest is there and says it is
    a backup of this bot, and it holds as many files as the manifest says (plus the keys files when they were asked for)"""
    try:
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            if bad is not None: return dict(ok=False, why=f'קובץ פגום בגיבוי: {bad}')
            names = z.namelist()
            if 'backup_manifest.json' not in names: return dict(ok=False, why='אין קובץ תיאור בגיבוי')
            m = json.loads(z.read('backup_manifest.json').decode('utf-8'))
            if m.get('bot') != BOT or m.get('kind') != 'backup': return dict(ok=False, why='הקובץ אינו גיבוי של הבוט')
            n_keys = sum(1 for x in names if x.startswith('secrets/'))
            if len(names) - 1 != int(m.get('files') or 0): return dict(ok=False, why=f"מספר הקבצים ({len(names) - 1}) שונה מהתיאור ({m.get('files')})")      # the keys files are in the count
            return dict(ok=True, files=int(m.get('files') or 0) - n_keys, keys=n_keys, created=m.get('created'))
    except Exception as e: return dict(ok=False, why=f'{type(e).__name__}: {str(e)[:120]}')


def _status_path(home): return os.path.join(home, 'state', 'backup_status.json')


def backup_status(home):
    """V0.11 F4 (FB-17): the automatic backup as the pages show it: the last good one (time, size, files, checked), the last failure and
    when the next try is, and how many backups the folder holds"""
    try: st = json.load(open(_status_path(home), encoding='utf-8'))
    except Exception: st = {}
    bdir = os.path.join(home, 'backups'); n = 0
    try: n = sum(1 for f in os.listdir(bdir) if f.endswith('.zip'))
    except OSError: pass
    st['count'] = n; st['sure'] = bool(BACKUP_CFG.get('sure', True)); return st


def auto_backup_v2(home, version, keep=None, log=print, now=None, force=False):
    """V0.11 stage 1, batch F4 (FB-17, backup.sure): the daily automatic backup, made so that it really exists.
    The owner's computer showed 0 backups. Stage 0 made it in the hourly heavy-job slot (priority 7 of 8, tries=0) only after 10 minutes of
    running, built the whole ZIP in memory, and on a 4 GB computer with 356 MB free the job waited for memory or for the slot and was dropped
    until the next hour, every hour (reproduced in tests/test_v011_f4.py); a failure was in the log only. Now: written to backups/ through a
    .part file (a large file in pieces), opened and checked (verify_backup) before it is renamed into place, the oldest beyond `keep`
    removed only after a good one exists, and every try kept in state/backup_status.json (ok or the reason, the next try). Keys only with
    backup.auto_keys. Returns the record, or None when today's backup already exists (force: make one anyway)."""
    keep = int(BACKUP_CFG.get('keep', 14) if keep is None else keep); now = time.time() if now is None else now
    bdir = os.path.join(home, 'backups'); os.makedirs(bdir, exist_ok=True); day = time.strftime('%Y-%m-%d', time.localtime(now))
    if not force and any(f.startswith(f'auto_{day}') and f.endswith('.zip') for f in os.listdir(bdir)): return None
    try: st = json.load(open(_status_path(home), encoding='utf-8'))
    except Exception: st = {}
    for f in os.listdir(bdir):          # F4 fix round (FB-17): what a crash left (a .part or a .copy of an earlier try, more than an hour old)
        if f.startswith('auto_') and (f.endswith('.part') or f.endswith('.copy')):
            try:
                if now - os.path.getmtime(os.path.join(bdir, f)) > 3600: os.remove(os.path.join(bdir, f))
            except OSError: pass
    st['last_try'] = time.strftime('%Y-%m-%d %H:%M', time.localtime(now)); name = f'auto_{day}.zip' if not force or not os.path.exists(os.path.join(bdir, f'auto_{day}.zip')) else f'auto_{day}_{time.strftime("%H%M%S", time.localtime(now))}.zip'
    p = os.path.join(bdir, name); tmp = p + '.part'; t0 = time.time()
    try:
        need_ = _backup_need_mb(st)            # F4 fix round (FB-17): the backup's size (the last one's, x1.5) and what the disk must keep free
        try: free_ = shutil.disk_usage(bdir).free / 1e6
        except OSError: free_ = None
        if free_ is not None and free_ < need_: raise OSError(28, f'No space left: {free_:.0f} MB free, {need_:.0f} MB needed')
        with open(tmp, 'wb') as fh:
            _, man = make_backup(home, version, include_keys=bool(BACKUP_CFG.get('auto_keys')), record_days=int(BACKUP_CFG.get('auto_record_days', 2)) if _full() else None, target=fh)
            fh.flush(); os.fsync(fh.fileno())
        v = verify_backup(tmp, man)
        if not v.get('ok'): raise RuntimeError('הגיבוי נכתב אבל לא נפתח תקין: ' + str(v.get('why')))
        os.replace(tmp, p)
    except BaseException as e:
        try: os.remove(tmp)
        except OSError: pass
        why = ('חסר זיכרון' if isinstance(e, MemoryError) else 'אין מקום בדיסק' if 'No space' in str(e) or getattr(e, 'errno', None) == 28 else f'{type(e).__name__}: {str(e)[:160]}')
        # F4 fix round (FB-17): fails = failures in a row (a good backup sets it back to 0; fails_total keeps the count); the next try backs off
        st.update(last_error=why, last_error_t=st['last_try'], fails=int(st.get('fails') or 0) + 1, fails_total=int(st.get('fails_total') or 0) + 1)
        st['retry_s'] = retry_s(st['fails']); st['next'] = time.strftime('%Y-%m-%d %H:%M', time.localtime(now + st['retry_s']))
        _wjson(_status_path(home), st, True, ensure_ascii=False); log('auto backup failed', why)
        if isinstance(e, (KeyboardInterrupt, SystemExit)): raise
        return dict(ok=False, error=why)
    mb = round(os.path.getsize(p) / 1e6, 2)
    old = sorted(f for f in os.listdir(bdir) if f.startswith('auto_') and f.endswith('.zip'))
    for f in old[:-keep] if keep > 0 else []:
        try: os.remove(os.path.join(bdir, f))
        except OSError: pass
    st.update(last_ok=time.strftime('%Y-%m-%d %H:%M', time.localtime(now)), path=f'backups/{name}', mb=mb, files=v.get('files'), keys=bool(v.get('keys')), verified=True, secs=round(time.time() - t0, 1),
              last_error=None, next=None, oks=int(st.get('oks') or 0) + 1, fails=0, retry_s=None)
    if not st.get('first'): st['first'] = st['last_ok']
    _wjson(_status_path(home), st, True, ensure_ascii=False); log('auto backup', name, mb, 'MB', v.get('files'), 'files, verified')
    return dict(ok=True, path=f'backups/{name}', mb=mb, files=v.get('files'), verified=True)


def retry_s(fails):
    """F4 fix round (FB-17): seconds to the next try after `fails` failures in a row: retry_min, then x2, x4, x8 (at most)"""
    return 60. * float(BACKUP_CFG.get('retry_min', 20) or 20) * min(2 ** max(int(fails or 1) - 1, 0), 8)


def _backup_need_mb(st):
    """F4 fix round (FB-17): the free MB a backup needs: the last good one's size x1.5 (50 MB when there is none yet) + min_free_mb"""
    try: last = float(st.get('mb') or 0.)
    except (TypeError, ValueError): last = 0.
    return (last * 1.5 if last > 0 else 50.) + float(BACKUP_CFG.get('min_free_mb', 200) or 0)


def auto_backup(home, version, keep=14, log=print):
    """Once a day: state only (small), kept for 14 days in backups/auto_*.zip. Keys are not included.
    V0.02 (backup.full): everything the bot made, with auto_record_days (2) of recordings, so 14 of them do not fill the disk."""
    bdir = os.path.join(home, 'backups'); os.makedirs(bdir, exist_ok=True); day = dt.date.today().isoformat()
    if any(f.startswith(f'auto_{day}') for f in os.listdir(bdir)): return None
    b, man = make_backup(home, version, include_keys=False, record_days=int(BACKUP_CFG.get('auto_record_days', 2)) if _full() else None); p = os.path.join(bdir, f'auto_{day}.zip'); open(p + '.tmp', 'wb').write(b); os.replace(p + '.tmp', p)
    old = sorted(f for f in os.listdir(bdir) if f.startswith('auto_'))
    for f in old[:-keep]:
        try: os.remove(os.path.join(bdir, f))
        except OSError: pass
    return dict(path=f'backups/auto_{day}.zip', mb=round(len(b) / 1e6, 2))


def _safe_list():
    """V0.11 stage 1 (FB-4): engine_safety.view_tmp_safe through atomicio (on when atomicio cannot be read)"""
    try:
        import atomicio as AIO; return AIO.safe_on()
    except Exception: return True


def _transient(name):
    try:
        import atomicio as AIO; return AIO.transient(name)
    except Exception: return str(name).endswith(('.tmp', '.part'))


def _stat(p):
    try: st = os.stat(p)
    except OSError: return None
    return st.st_size, st.st_mtime


def list_backups(home):
    bdir = os.path.join(home, 'backups'); out = []
    if os.path.isdir(bdir):
        for f in sorted(os.listdir(bdir), reverse=True):
            if f.endswith('.zip') and _safe_list():          # V0.11 stage 1 (FB-4): a backup the retention deletes while the page lists them is skipped
                s_ = _stat(os.path.join(bdir, f))
                if s_ is not None: out.append(dict(name=f, mb=round(s_[0] / 1e6, 2), time=dt.datetime.fromtimestamp(s_[1]).isoformat()[:16]))
                continue
            if f.endswith('.zip'): p = os.path.join(bdir, f); out.append(dict(name=f, mb=round(os.path.getsize(p) / 1e6, 2), time=dt.datetime.fromtimestamp(os.path.getmtime(p)).isoformat()[:16]))
    rp = os.path.join(home, 'state', 'restored.json'); last = None
    if os.path.isfile(rp):
        try: last = json.load(open(rp, encoding='utf-8'))
        except Exception: pass
    pend = os.path.isfile(os.path.join(home, 'restore', 'pending.zip'))
    if BACKUP_CFG.get('sure', True): return dict(backups=out[:40], restored=last, pending=pend, auto=backup_status(home))      # V0.11 F4 (FB-17)
    return dict(backups=out[:40], restored=last, pending=pend)


def read_backup_file(home, name):
    if not re.match(r'^[A-Za-z0-9_.-]+\.zip$', name or ''): return None
    p = os.path.join(home, 'backups', name)
    return open(p, 'rb').read() if os.path.isfile(p) else None


# ---------------------------------------------------------------- export for Claude
def _tail(b, limit):
    if len(b) <= limit: return b, False
    cut = b[-limit:]; nl = cut.find(b'\n'); head = b[:b.find(b'\n') + 1] if b.find(b'\n') > 0 else b''
    return head + cut[nl + 1:], True


PRIVACY_ON = lambda: False              # V0.11 S2D (X6): the engine gives enforce.privacy here; False = stage 1
EXPORT_DATA_OUT = {'historical': 'היסטוריית הדקות של Bitstamp: ציבורית וגדולה (מורידים אותה מחדש)', 'updates': 'עדכוני הדקות: ציבוריים',
                   'record': 'ההקלטות: נכנסת דגימה של יומיים ב-record_sample/',
                   'hist': 'המאגר המלא של נרות הדקה ו-28 הטווחים (9.9.24): כחצי GB, נבנה מחדש מהקבצים הציבוריים; הסיכום שלו נמצא ב-state/hist28.json',
                   'raw': 'התשובות הגולמיות של המקורות הציבוריים (V0.11): הערכים עצמם נמצאים ב-data/pit'}
EXPORT_INCLUDES = ['views/: כל תצוגה שדף של הבוט קורא (כל ה-API), החשבונות, המעגל, המפעל, הלמידה, הטעויות, המרשם של המבחנים, מנוע התרחישים, מצב משימות הלמידה',
                   'files/state/: כל קובצי המצב (חשבונות, פקודות, מעגל, תחזיות, החלטות, משימות)',
                   'files/data/: כל מה שהבוט אסף וכתב (מקורות, יומן התרחישים, המפעל, הלמידה, הטווחים, האופקים, מבחני קדימה)',
                   'files/learn/: השכבה הלומדת', 'files/app/: תוצאות הבדיקות במחשב הזה וסיכומי המחקר', 'files/config*.json: ההגדרות (בלי מפתחות)',
                   'record_sample/: יומיים של הקלטות', 'snapshots/: יומיים של מכונת הזמן', 'code_sha256.json: טביעות האצבע של הקוד']


def export_prompt(version, man):
    """9.9.9: the text to paste with the export: what the system is, what the file holds and what does not, and what to check first."""
    no = man.get('not_included') or []
    return '\n'.join([
        f'# ייצוא לשיפור: בוט ביטקוין חי, {version}', '',
        'צירפתי קובץ ייצוא של הבוט שלי (BTC/USD ב-CEX.IO). בדוק אותו והצע מה לשפר, לפי הסדר הזה:', '',
        '1. **האם הכסף האמיתי מחזיק מה ש-V7 אומר:** `views/live.json` (השדה `explain`), `views/spot_accounts.json`, `files/state/live/`.',
        '2. **האם משימות הלמידה חיות:** `views/liveness.json`, `views/health.json`, `files/state/jobs.json`.',
        '3. **מה המעגל, המפעל והמעבדה מצאו:** `views/api_loop.json`, `views/api_factory.json`, `views/lab.json`, `views/api_learning.json`, `views/api_errors.json`.',
        '4. **התחזיות והדירוג שלהן:** `views/forecasts.json`, `files/state/predictions.csv`, `views/api_allhz.json`, `views/api_ranges.json`.',
        '5. **המחקר:** `views/api_registry.json` (כל המבחנים ופסקי הדין), `files/app/scen_research.json`, `files/KNOWN_LIMITS.txt`.',
        '6. **מנוע התרחישים:** `views/api_scen.json`, `files/data/scen/decisions.jsonl`.',
        '7. **שגיאות:** `views/log_tail.json`, `views/system.json`, `files/app/test_results.json`.', '',
        '## מה יש בקובץ', *[f'- {x}' for x in man.get('includes') or []], '',
        '## מה לא נכנס, ולמה', *([f"- `{x['path']}`: {x['why']}" for x in no[:60]] or ['- הכול נכנס']), *( [f'- ועוד {len(no) - 60} קבצים (הרשימה המלאה ב-README_FOR_CLAUDE.json)'] if len(no) > 60 else []), '',
        'מפתחות, סודות וטוקנים הוסרו. הקובץ הוא נתונים בלבד: לא להריץ ממנו קוד.', ''])


SWEEP_HE = 'המעבר האחרון: המספרים שהוסתרו בקובצי החשבון חופשו בכל שאר הקבצים והוסתרו גם שם. hits = כמה נמצאו ובאיזה קובץ. התאמה יכולה להיות מקרית: hits_near_the_price = כמה מהן הן מספרים בגודל של מחיר ביטקוין (בחשבון ששווה בערך מטבע אחד, מחיר נראה לפעמים כמו סכום); כל התאמה אחרת אומרת בדרך כלל שכלל ההסתרה פספס מקום וצריך לתקן אותו. עמודה או שדה ששמם אומר מחיר לא נסרקים. numbers = כמה מספרים חופשו, החדשים קודם; numbers_not_looked_for = כמה לא חופשו כי היו יותר מדי. בהקלטות השוק ובשורות ישנות מחפשים רק מספרים בני 7 ספרות ומעלה.'


def swept(sw, rel, b):
    """one member of an export after the last sweep (privacy.Sweep); a packed one is opened, and packed again only when something was found"""
    import gzip as GZ
    r = rel[6:] if rel.startswith('files/') else 'state/' + rel if rel.startswith('snapshots/') else rel; g = rel.endswith('.gz')
    try: t = (GZ.decompress(b) if g else b).decode('utf-8')
    except Exception: return b                                                                    # not a text
    u = sw.text(r, t); return b if u == t else GZ.compress(u.encode(), 6) if g else u.encode()


def export_for_claude(home, version, scrub, extra, limit_mb=90, rec_mb=12):
    """One ZIP with everything about the system for review and development: the live API views, every state file, logs,
    collected data (large files cut to their last part), settings and the code fingerprints. Keys and tokens are removed; with a scrubber that knows files
    by their path (privacy.Privacy.file) so are the ids and the amounts of an account, and every file is an account's unless privacy.PUBLIC names it."""
    buf = io.BytesIO(); index = []; budget = int(limit_mb * 1e6); used = 0
    nm = getattr(scrub, 'name', None) or (lambda r: r); by_path = getattr(scrub, 'file', None)          # V0.11 S2D (X6): the scrubber that knows by its path which file belongs to an account; None = stage 1
    # V0.11 S2D second fix round: the last step is a sweep: the numbers masked in the account's own files are looked for in everything else, so nothing is written
    # to the ZIP before the last file was cleaned (the budget above bounds what is held)
    sw = scrub.sweep() if by_path is not None and hasattr(scrub, 'sweep') else None; held = []
    clean = (lambda rel, t: scrub.collect(sw, rel, t)) if sw is not None else by_path or (lambda rel, t: scrub(t))
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        def put(rel, b, note=''):
            nonlocal used
            used += len(b); index.append(dict(path=rel, bytes=len(b), note=note))
            if sw is None: z.writestr(rel, b)
            else: held.append((rel, b))
        for k, v in extra.items():
            try: put(f'views/{k}.json', clean(f'views/{k}.json', json.dumps(v, ensure_ascii=False, indent=1, default=str)).encode())
            except Exception as e: put(f'views/{k}.error.txt', scrub(f'{type(e).__name__}: {e}').encode())
        files = []
        # 9.9.9: every folder the bot writes, not a list of three (9.9.8 left out data/scen, data/factory, data/learning, data/ranges,
        # data/horizons, data/forward and anything added later). Out: the price history (it is public), the recordings and the
        # time machine (their own samples below).
        dd = [f'data/{x}' for x in sorted(os.listdir(os.path.join(home, 'data'))) if x not in EXPORT_DATA_OUT] if os.path.isdir(os.path.join(home, 'data')) else []
        safe_ = _safe_list(); mt_ = {}
        for d in ['state'] + dd + ['learn', 'backups', 'restore']:
            p = os.path.join(home, d)
            if not os.path.isdir(p): continue
            for root, dirs, fs in os.walk(p):
                dirs[:] = [x for x in dirs if x not in SKIP_PARTS and x != 'snapshots']     # 8.1: snapshots go in their own sample below
                if os.path.basename(os.path.dirname(root)) == 'twins': dirs[:] = [x for x in dirs if x not in ('mirror', 'counter')]     # V0.11 stage 2 (S2E): the paper twins' books are a copy of the account's own: they stay on this computer
                for f in fs:
                    full = os.path.join(root, f); rel = nm(os.path.relpath(full, home).replace(os.sep, '/'))
                    if safe_:              # V0.11 stage 1 (FB-4): the temporary file of an atomic write (or a file deleted meanwhile) no longer fails the export
                        if _transient(f): continue
                        s_ = _stat(full)
                        if s_ is None: continue
                        files.append((full, rel, s_[0])); mt_[full] = s_[1]; continue
                    files.append((full, rel, os.path.getsize(full)))
        listing = [dict(path=r, bytes=s, modified=dt.datetime.fromtimestamp(mt_[f] if safe_ else os.path.getmtime(f)).isoformat()[:16]) for f, r, s in files]
        put('files_listing.json', json.dumps(listing, ensure_ascii=False, indent=1).encode(), 'all files with size and time, including ones not copied')
        files.sort(key=lambda x: (x[1].startswith('data/collect'), x[2]))      # small state files first
        left_out = []
        for f_ in ('app/test_results.json', 'app/research.json', 'app/scen_research.json', 'CHANGELOG.txt', 'KNOWN_LIMITS.txt', 'CHECKLIST.txt'):      # 9.9.9: the tests' result on this computer and the research summaries
            q_ = os.path.join(home, f_)
            if os.path.isfile(q_):
                try: put(f'files/{f_}', _read(q_), 'package: tests, research, limits')
                except OSError: pass
        for full, rel, size in files:
            if rel.startswith(('backups/', 'restore/')): continue
            if not rel.endswith(TEXT_EXT): left_out.append(dict(path=rel, bytes=size, why='קובץ בינארי (מצב פנימי); התוכן שלו נמצא בתצוגות views/')); continue
            try: b = _read(full)
            except OSError: continue
            per = 6_000_000 if rel.startswith('data/collect') else 12_000_000
            b, cut = _tail(b, min(per, max(budget - used, 200_000)))
            try: b = clean(rel, b.decode('utf-8', 'replace')).encode()
            except Exception:
                if by_path is not None: left_out.append(dict(path=rel, bytes=size, why='לא נוקה, ולכן לא נכלל')); continue      # V0.11 S2D (X6): what could not be scrubbed stays on this computer
            put(f'files/{rel}', b, 'cut: last part only' if cut else '')
            if cut: left_out.append(dict(path=rel, bytes=size, why='קובץ גדול: נכנס רק הסוף שלו'))
            if used > budget:
                left_out += [dict(path=r_, bytes=s_, why='תקציב הגודל של הייצוא נגמר') for _, r_, s_ in files[files.index((full, rel, size)) + 1:] if r_.endswith(TEXT_EXT) and not r_.startswith(('backups/', 'restore/'))]
                break
        for f in ('config.json', 'config.example.json'):
            p = os.path.join(home, f)
            if os.path.isfile(p):
                try:
                    c = json.load(open(p, encoding='utf-8')); c['telegram_token'] = '***' if c.get('telegram_token') else ''; c['telegram_chat_id'] = '***' if c.get('telegram_chat_id') else ''
                    if by_path is not None: b = by_path(f, json.dumps(c, ensure_ascii=False, indent=1)); put(f'files/{f}', b.encode()); continue
                    put(f'files/{f}', json.dumps(c, ensure_ascii=False, indent=1).encode())
                except Exception: pass
        # 7.6: a sample of the recording (the newest complete day and today), as the gzip files themselves, up to rec_mb
        import privacy as PRV; rec = os.path.join(home, 'data', 'record'); rec_used = 0; rec_cap = int(rec_mb * 1e6)
        if os.path.isdir(rec):
            fl = []
            for st_ in sorted(os.listdir(rec)):
                q = os.path.join(rec, st_)
                if os.path.isdir(q) and safe_: fl += [(f[:10], st_, f, s_[0]) for f in os.listdir(q) if f[:4].isdigit() and f.endswith('.gz') for s_ in [_stat(os.path.join(q, f))] if s_ is not None]
                elif os.path.isdir(q): fl += [(f[:10], st_, f, os.path.getsize(os.path.join(q, f))) for f in os.listdir(q) if f[:4].isdigit() and f.endswith('.gz')]
            days = sorted({x[0] for x in fl})[-2:]
            for d_, st_, f, sz in sorted([x for x in fl if x[0] in days], key=lambda x: (x[0] != days[-1], x[3])):
                if rec_used + sz > rec_cap: index.append(dict(path=f'record_sample/{st_}/{f}', bytes=sz, note='not copied: over the recording budget of the export')); continue
                if by_path is not None and PRV.is_account(f'data/record/{st_}/{f}'): left_out.append(dict(path=f'record_sample/{st_}/{f}', bytes=sz, why='לא הקלטה מוכרת, ולכן לא נכלל')); continue          # V0.11 fix round FIND (S2D-D6): these go as they are, so only a file that a recorder is known to write
                try: put(f'record_sample/{st_}/{f}', _read(os.path.join(rec, st_, f)), 'recording sample (gzip CSV)'); rec_used += sz
                except OSError: pass
        # 8.0: the time machine's last two days (gzip or the running day's JSON lines), up to 8 MB, so a review sees the minute-by-minute state
        sd = os.path.join(home, 'state', 'snapshots'); s_used = 0
        if os.path.isdir(sd):
            for f in sorted(x for x in os.listdir(sd) if not (safe_ and _transient(x)))[-2:][::-1]:
                q = os.path.join(sd, f)
                if safe_:
                    s_ = _stat(q)
                    if s_ is None: continue
                    sz = s_[0]
                else: sz = os.path.getsize(q)
                if s_used + sz > 8_000_000: index.append(dict(path=f'snapshots/{f}', bytes=sz, note='not copied: over the snapshot budget of the export')); continue
                try:
                    b = _read(q)
                    if by_path is not None:            # V0.11 S2D (X6): every line of the time machine, also of a packed day (stage 1 sent it as it was)
                        import gzip as GZ
                        t_ = by_path(f'state/snapshots/{f[:-3] if f.endswith(".gz") else f}', (GZ.decompress(b) if f.endswith('.gz') else b).decode('utf-8', 'replace')); b = GZ.compress(t_.encode()) if f.endswith('.gz') else t_.encode()
                    elif f.endswith('.jsonl'): b = scrub(b.decode('utf-8', 'replace')).encode()
                    put(f'snapshots/{f}', b, 'time machine: one line a minute plus events'); s_used += sz
                except OSError: pass
        rl = os.path.join(home, 'state', 'restarts.log')
        code = {}
        for d in ('app', 'frozen', 'tests'):
            p = os.path.join(home, d)
            if os.path.isdir(p):
                for f in sorted(os.listdir(p)):
                    q = os.path.join(p, f)
                    if os.path.isfile(q): code[f'{d}/{f}'] = hashlib.sha256(open(q, 'rb').read()).hexdigest()
        put('code_sha256.json', json.dumps(code, indent=1).encode(), 'fingerprints of the code that runs, to match it to a version')
        for rel, b in held:
            if rel not in ('files_listing.json', 'code_sha256.json'): b = swept(sw, rel, b)
            z.writestr(rel, b)
        held.clear()
        man = dict(bot=BOT, kind='export_for_claude', version=version, created=dt.datetime.now(dt.timezone.utc).isoformat()[:19], files=len(index) + 1, mb=round(used / 1e6, 2),
                   removed='מפתחות, טוקנים, מזהי חשבון ופקודה ונתיבים אישיים הוסרו מכל הקבצים (***). כל קובץ של state ו-data נחשב קובץ של החשבון, חוץ מנתוני שוק, מודלים וחשבונות נייר: בקובץ של החשבון נשארו רק מספרים ששמם אומר מחיר, אחוז, יחס, זמן או ספירה, וכל מספר אחר הוסתר, גם בתוך משפט ובתצוגות של המנוע (חוץ מתצוגות של שוק ומחקר). לא מזוהה: סכום שכתוב במילים. סיכום בלי יחידות: views/aggregates.json' if by_path is not None else 'מפתחות API, סוד, טוקן וצ׳אט של טלגרם הוסרו מכל הקבצים. מזהה תת-החשבון מוצג חלקית.',
                   **({'sweep': dict(sw.report(), note=SWEEP_HE)} if sw is not None else {}),
                   how='לצרף את הקובץ לשיחה עם Claude. זה לא גיבוי ואי אפשר לשחזר ממנו.',
                   includes=EXPORT_INCLUDES, views=sorted(extra), not_included=[dict(path=f'data/{x}', why=EXPORT_DATA_OUT[x]) for x in EXPORT_DATA_OUT] + left_out, contents=index)
        z.writestr('PROMPT_FOR_CLAUDE.md', export_prompt(version, man))
        z.writestr('README_FOR_CLAUDE.json', json.dumps(man, ensure_ascii=False, indent=1))
    return buf.getvalue(), man


# ---------------------------------------------------------------- order ledger
PAPER_NAMES = {'v7': 'V7 (ראשי)', 'v6': 'V6', 'v5': 'V5', 'v4': 'V4', 'v3': 'V3 ליבה', 'd': 'D', 'v7s': 'V7 בלי קניית טווח', 'v7q': 'V7 ספוטי, רבע קניית טווח', 'v7z': 'V7 ספוטי בלי קניית טווח', 'v7ns': 'V7 ספוטי', 'v6c': 'V7 בלי טווח ושורט',
               'v7n': 'V7 בלי ריבית', 'v7v': 'V8 מועמד', 's1': 'תנודות קצרות'}
TRACK_HE = {'GAL': 'גל', 'HARVEST': 'קציר', 'CORE': 'ליבה', 'BID': 'קניית טווח', 'SHORT': 'שורט', 'SWING': 'תנודות'}
SLEEVE_HE = {'core': 'ליבה', 'bid': 'קניית טווח', 'swing': 'תנודה קצרה', 'manual': 'ידני', 'test': 'בדיקה', 'liquidate': 'מכירת חירום', 'liq': 'מכירת חירום', 'lab': 'כלל מהמעבדה', 'harvest': 'קציר טווח'}   # 7.9: lab sleeve; 8.1: range harvest
STATUS_HE = {'open': 'פתוחה', 'filled': 'בוצעה', 'partial': 'בוצעה חלקית', 'cancelled': 'בוטלה', 'expired': 'פג תוקף', 'rejected': 'נדחתה', 'unknown': 'לא ידוע', 'lost': 'לא נמצאה', 'sent': 'נשלחה'}


def _paper_fee(exch_fees, maker, track):
    if not exch_fees: return None
    return exch_fees.get('fm' if maker else 'ft')


def live_extra_rows(live_dir, known, acct='CEX.IO תת-חשבון', acct_key='real'):
    """8.1: the real account's archived orders (orders_archive.jsonl) and the exchange's own history on every pair (exchange_history.json),
    without the ones already listed."""
    rows = []; known = set(known or ())
    try:
        with open(os.path.join(live_dir, 'orders_archive.jsonl'), encoding='utf-8') as fh:
            for line in fh:
                try: o = json.loads(line)
                except Exception: continue
                cid = o.get('cid')
                if not cid or cid in known: continue
                known.add(cid); qty = o.get('qty') or 0; fl = o.get('filled') or 0; px = o.get('avg') or o.get('price')
                rows.append(dict(src='אמיתי', acct=acct, acct_key=acct_key, t=_t(o.get('placed')), part=SLEEVE_HE.get(o.get('sleeve'), o.get('sleeve')), pair='BTC-USD',
                                 side='קנייה' if o.get('side') == 'buy' else 'מכירה', type=f"{o.get('type') or ''} {o.get('tif') or ''}".strip(), price=None if px is None else round(float(px), 2), limit=o.get('price'),
                                 qty=round(float(qty), 8), usd=round(fl * (o.get('avg') or 0), 2) if fl else round(float(qty) * float(o.get('price') or 0), 2), filled=round(float(fl), 8), fee=round(float(o.get('fee') or 0), 6),
                                 fee_est=False, status=STATUS_HE.get(o.get('status'), o.get('status')), final=True, id=cid, note=(o.get('note') or '') + ' · מהארכיון'))
    except FileNotFoundError: pass
    except Exception: pass
    try: H = json.load(open(os.path.join(live_dir, 'exchange_history.json'), encoding='utf-8'))
    except Exception: H = {}
    for k, o in (H.get('rows') or {}).items():
        cid = o.get('cid')
        if cid and cid in known: continue
        known.add(cid or k); fl = o.get('filled') or 0; px = o.get('avg') or o.get('price')
        rows.append(dict(src='אמיתי', acct=acct + ' (מהבורסה)', acct_key=acct_key, t=_t(o.get('t')), part=SLEEVE_HE.get(o.get('sleeve'), o.get('sleeve')) if o.get('mine') else ('הבוט' if o.get('mine') else 'אתר הבורסה / אחר'),
                         pair=o.get('pair'), side='קנייה' if o.get('side') == 'buy' else 'מכירה', type=o.get('type') or '', price=None if px is None else round(float(px), 6), qty=o.get('qty'),
                         usd=round(float(fl) * float(o.get('avg') or 0), 2) if fl and o.get('avg') else None, filled=fl, fee=o.get('fee'), fee_est=False,
                         status=STATUS_HE.get(o.get('status'), o.get('status')) if not o.get('open') else 'פתוחה', id=cid or o.get('oid'), note=('צמד אחר: ' + str(o.get('pair'))) if o.get('pair') not in (None, 'BTC-USD') else ''))
    return rows


def orders_ledger(home, ledgers, live_state, exch_fees=None, exchange=''):
    """Every order and fill: the paper accounts' ledgers (each row is a fill), the real sub-account's orders (bot, manual and
    orders made on the CEX.IO site) and the exchange's own list. Fees on paper rows are estimated from the paper exchange setting."""
    rows = []
    import csv
    for name, path in ledgers.items():
        if not os.path.isfile(path): continue
        try:
            with open(path, encoding='utf-8') as fh:
                for i, r in enumerate(csv.DictReader(fh), 1):
                    try:
                        px = float(r['price']); q = float(r['btc']); usd = float(r.get('usd') or px * q); mk = str(r.get('maker', '')).strip() in ('1', 'True', 'true')
                    except (TypeError, ValueError): continue
                    fr = _paper_fee(exch_fees, mk, r.get('track'))
                    rows.append(dict(src='נייר', acct=PAPER_NAMES.get(name, name), acct_key=name, t=str(r['time'])[:16].replace('T', ' '), part=TRACK_HE.get(r.get('track'), r.get('track')),
                                     side='קנייה' if r['side'] == 'BUY' else 'מכירה', type='maker' if mk else ('taker' if 'maker' in r else ''), price=round(px, 2), qty=round(q, 8), usd=round(usd, 2),
                                     filled=round(q, 8), fee=None if fr is None else round(usd * fr, 4), fee_est=True, status='בוצעה', id=f'{name}#{i}', note=f'עמלה משוערת לפי {exchange}' if fr is not None else ''))
        except Exception: continue
    st = live_state or {}
    for cid, o in (st.get('orders') or {}).items():
        qty = o.get('qty') or 0; px = o.get('avg') or o.get('price'); fl = o.get('filled') or 0
        rows.append(dict(src='אמיתי', acct='CEX.IO תת-חשבון', acct_key='real', t=_t(o.get('placed')), part=SLEEVE_HE.get(o.get('sleeve'), o.get('sleeve')),
                         side='קנייה' if o.get('side') == 'buy' else 'מכירה', type=f"{o.get('type') or ''} {o.get('tif') or ''}".strip(), price=None if px is None else round(px, 2),
                         limit=o.get('price'), qty=round(qty, 8), usd=round(fl * (o.get('avg') or 0), 2) if fl else round(qty * (o.get('price') or 0), 2), filled=round(fl, 8),
                         fee=round(o.get('fee') or 0, 6), fee_est=False, status=STATUS_HE.get(o.get('status'), o.get('status')), final=bool(o.get('final')), id=cid,
                         note=(o.get('note') or '') + (' · נקלטה מאתר הבורסה' if o.get('external') else '') + (' · limit שעוקב אחרי המחיר' if o.get('chase') else '')))
    seen = set(st.get('orders') or {})
    for o in st.get('exchange_orders') or []:
        cid = o.get('cid') or o.get('clientOrderId')
        if cid in seen: continue
        rows.append(dict(src='אמיתי', acct='CEX.IO תת-חשבון (מהבורסה)', acct_key='real', t=_t(o.get('t') or o.get('time')), part='מהבורסה', side='קנייה' if str(o.get('side', '')).lower() == 'buy' else 'מכירה',
                         type=o.get('type') or '', price=o.get('avg') or o.get('price'), qty=o.get('qty'), usd=o.get('usd'), filled=o.get('filled'), fee=o.get('fee'), fee_est=False,
                         status=STATUS_HE.get(o.get('status'), o.get('status')), id=cid or o.get('id'), note=o.get('note') or ''))
    rows.sort(key=lambda r: r.get('t') or '', reverse=True)
    return rows


def _t(x):
    if x is None: return ''
    try:
        x = float(x)
        if x > 1e11: x /= 1000.
        return dt.datetime.fromtimestamp(x, dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
    except (TypeError, ValueError): return str(x)[:16].replace('T', ' ')


# ---------------------------------------------------------------- performance
def series_stats(v, hold=None, per_year=None, px=None):
    """v: list of values in time order with timestamps per point (t, value). Daily resampling is done by the caller."""
    import numpy as np
    v = [x for x in v if x is not None and x == x]
    if len(v) < 2: return None
    a = np.asarray(v, float); r = a[1:] / a[:-1] - 1; dd = (a / np.maximum.accumulate(a) - 1).min() * 100
    o = dict(start=round(float(a[0]), 2), end=round(float(a[-1]), 2), ret_pct=round(float(a[-1] / a[0] - 1) * 100, 2), max_dd_pct=round(float(dd), 2), n=len(a))
    if per_year and len(r) >= 20 and r.std() > 0: o['sharpe'] = round(float(r.mean() / r.std() * math.sqrt(per_year)), 2)
    if px is not None:                                  # 7.4: the account measured in bitcoin: x2 = twice the bitcoin it could buy at the start
        pp = np.asarray(px, float)
        if len(pp) == len(a) and pp[0] > 0 and pp[-1] > 0: o['btc_mult'] = round(float((a[-1] / pp[-1]) / (a[0] / pp[0])), 3)
    if hold is not None:
        h = [x for x in hold if x is not None and x == x]
        if len(h) >= 2: o['hold_pct'] = round(float(h[-1] / h[0] - 1) * 100, 2); o['vs_hold_pp'] = round(o['ret_pct'] - o['hold_pct'], 2)
    return o


def daily_from_csv(path, col, hold_col='hold'):
    import pandas as pd
    if not os.path.isfile(path): return None
    try:
        d = pd.read_csv(path, usecols=lambda c: c in ('t', col, hold_col, 'px')); d['t'] = pd.to_datetime(d['t'], utc=True, errors='coerce'); d = d.dropna(subset=['t']).set_index('t').sort_index()
        if col not in d: return None
        if hold_col not in d and 'px' in d and d[col].notna().any():          # some history files have only the price
            v0 = d[col].dropna(); d[hold_col] = float(v0.iloc[0]) * d.px / float(d.px[v0.index[0]])
        if 'px' not in d: d['px'] = np.nan
        g = d.resample('D').last().dropna(subset=[col])
        return g
    except Exception: return None


def prediction_quality(path):
    """Live prediction log (state/predictions.csv): per kind, rule and horizon, the share that came true and the Brier score."""
    import pandas as pd, numpy as np
    if not os.path.isfile(path): return []
    try: d = pd.read_csv(path)
    except Exception: return []
    if 'outcome' not in d: return []
    d = d[d.outcome.notna() & (d.outcome.astype(str) != '')].copy()
    if d.empty: return []
    d['o'] = pd.to_numeric(d.outcome, errors='coerce'); d['pr'] = pd.to_numeric(d.prob, errors='coerce')
    if 'p' in d: d['pr'] = d['pr'].fillna(pd.to_numeric(d.p, errors='coerce') * 100)
    out = []
    for (k, rule, side), g in d.groupby([d.kind.fillna(''), d.rule.fillna(''), d.side.fillna('')]):
        g = g.dropna(subset=['o'])
        if g.empty: continue
        pr = (g.pr / 100.).clip(0, 1); o = g.o.clip(0, 1)
        row = dict(kind=k, rule=rule, side=side, n=int(len(g)), happened_pct=round(float(o.mean()) * 100, 1))
        if pr.notna().any():
            row['said_pct'] = round(float(pr.mean()) * 100, 1); row['brier'] = round(float(((pr - o) ** 2).mean()), 4)
            base = float(o.mean()); row['brier_base'] = round(float(((base - o) ** 2).mean()), 4)
        out.append(row)
    return sorted(out, key=lambda r: (-r['n']))[:80]


def execution_quality(live_state):
    """Real orders: how they were filled (maker share, time to fill, price against the limit at placement, fees)."""
    st = live_state or {}; fills = []; rej = 0; lost = 0
    for o in (st.get('orders') or {}).values():
        if o.get('status') == 'rejected': rej += 1
        if o.get('status') == 'lost': lost += 1
        if (o.get('filled') or 0) <= 0 or not o.get('avg'): continue
        ref = o.get('mid'); sd = 1 if o.get('side') == 'buy' else -1
        fills.append(dict(sleeve=o.get('sleeve'), usd=(o.get('filled') or 0) * o['avg'], fee=o.get('fee') or 0, maker=bool(o.get('maker')) if o.get('maker') is not None else ('Limit' in str(o.get('type')) and 'IOC' not in str(o.get('tif'))),
                          slip_bp=None if not ref else round(sd * (o['avg'] / ref - 1) * 1e4, 1), mins=None if not (o.get('first_fill_at') or o.get('filled_at')) or not o.get('placed') else round(((o.get('first_fill_at') or o['filled_at']) - o['placed']) / 60, 1)))
    if not fills: return dict(fills=0, rejected=rej, lost=lost)
    import numpy as np
    usd = sum(f['usd'] for f in fills); fee = sum(f['fee'] for f in fills)
    sl = [f['slip_bp'] for f in fills if f['slip_bp'] is not None]; mn = [f['mins'] for f in fills if f['mins'] is not None]
    return dict(fills=len(fills), usd=round(usd, 2), fees=round(fee, 4), fee_pct=round(fee / usd * 100, 3) if usd else None, maker_pct=round(sum(f['maker'] for f in fills) / len(fills) * 100, 1),
                slip_bp_mean=round(float(np.mean(sl)), 1) if sl else None, mins_median=round(float(np.median(mn)), 1) if mn else None, rejected=rej, lost=lost)


def recommendations(ctx):
    """Rules on the live numbers. Each item: level (פעולה / שים לב / מידע), text, why, and where to look. Research findings are separate."""
    R = []
    def add(level, text, why, where=''): R.append(dict(level=level, text=text, why=why, where=where))
    sysi = ctx.get('system') or {}; live = ctx.get('live') or {}; exe = ctx.get('execution') or {}; acc = ctx.get('accounts') or []
    if (sysi.get('exchange') or 'binance') not in ('cex', 'account'):      # 8.0: 'account' = the paper accounts pay the real account's own fee
        add('שים לב', 'חשבונות הנייר מחושבים בעמלות של ' + str(sysi.get('exchange')) + ', והכסף האמיתי נסחר ב-CEX.IO.',
            'העמלות של CEX.IO גבוהות יותר, ולכן הנייר מראה רווח גבוה ממה שהחשבון האמיתי יכול להשיג באותן החלטות. התאום של החשבון האמיתי כבר מחושב בעמלות של החשבון שלך.',
            'config.json, שדה exchange: "cex", ואז הפעלה מחדש. הסכומים בחשבונות הנייר יחושבו מחדש מנקודת ההתחלה שלהם בעמלות החדשות, ולכן תופיע פעם אחת התראה "החלטות קודמות השתנו". החשבון האמיתי לא מושפע.')
    mode = live.get('mode')
    if mode == 'live':
        rc = live.get('reconcile') or {}
        if rc and not rc.get('ok'): add('פעולה', 'ספרי הבוט לא תואמים ליתרה בבורסה.', 'כל עוד אין התאמה, הבוט עוצר את המסחר.', 'חשבון אמיתי ← "יישר ספרים ליתרה" אחרי שבדקת מה השתנה.')
        if live.get('halts'): add('פעולה', 'המסחר האמיתי עצור: ' + ', '.join(str(h.get('text') or h.get('kind')) for h in live['halts'])[:200], 'בזמן עצירה הבוט לא פותח פקודות חדשות.', 'חשבון אמיתי ← שמירות.')
        g = (live.get('health') or {})
        if g.get('gtd') is False: add('מידע', 'הבורסה לא מקבלת פקודות עם תפוגה. הבוט שולח GTC ומבטל בעצמו בזמן.', 'אם המחשב כבוי בזמן התפוגה, הפקודה נשארת פתוחה עד שהבוט עולה.', 'השאר את המחשב דלוק, או בדוק פקודות פתוחות באתר.')
        if (exe.get('rejected') or 0) >= 3: add('שים לב', f"{exe['rejected']} פקודות נדחו בבורסה.", 'דחיות חוזרות מעידות על בעיה קבועה (יתרה, מינימום, פורמט).', 'דף פקודות ← סינון לפי מצב "נדחתה" ← עמודת הערה.')
        if exe.get('fee_pct') and exe['fee_pct'] > .3: add('שים לב', f"העמלה בפועל {exe['fee_pct']}% מהמחזור.", 'מעל 0.25% פירושו שרוב הפקודות מתבצעות כ-taker.', 'שקול מצב "limit בלבד" (במחקר לא עלה כלום).')
        dv = live.get('divergence_pct')
        if dv is not None and abs(dv) > 3: add('שים לב', f'החשבון האמיתי רחוק {dv:+.1f} נקודות מהתאום על נייר.', 'פער גדול נובע מפקודות שלא בוצעו, דחיות או פקודות ידניות.', 'ביצועים ← אמיתי מול תאום.')
    elif mode in (None, 'off'):
        add('מידע', 'המסחר האמיתי כבוי.', 'שום פקודה לא נשלחת לבורסה.', 'חשבון אמיתי ← משפט אישור ← הפעל.')
    u7 = ((sysi.get('uptime') or {}).get('7') or {}).get('pct')
    if u7 is not None and u7 < 95:
        add('פעולה', f"הבוט רץ רק {u7}% מהזמן בשבוע האחרון.", 'כשהמחשב כבוי אין עצירת הפסד לתנודות ואין מעקב אחרי פקודות.', 'INSTALL_AUTOSTART.cmd, ושינה: אף פעם כשמחובר לחשמל.')
    if not sysi.get('telegram'): add('מידע', 'טלגרם לא מוגדר.', 'בלי טלגרם לא תדע על מילוי, עצירה או דחייה כשאתה לא מול המחשב.', 'config.json: telegram_token ו-telegram_chat_id.')
    for a in acc:
        if a.get('key') == 'v7' and a.get('stats') and a['stats'].get('n', 0) > 60 and a['stats'].get('vs_hold_pp') is not None and a['stats']['vs_hold_pp'] < -20:
            add('מידע', f"V7 על נייר מאחורי ההחזקה ב-{-a['stats']['vs_hold_pp']:.0f} נקודות מאז ההתחלה.", 'בשווקים עולים חזקים V7 מפגר בגלל חשיפה חלקית. היתרון שלו בהגנה בירידות (ירידה מרבית 27.7% מול 67% להחזקה מ-2022 בבדיקה).', 'אין פעולה; זה התנהגות צפויה.')
    return R


def bot_running(home, port_env=0):
    """True if a bot already answers on its port (then a pending restore waits for the next clean start)."""
    import http.client
    ports = []
    for p in (port_env,):
        if p: ports.append(int(p))
    try: ports.append(int(open(os.path.join(home, 'state', 'port.txt')).read().strip()))
    except Exception: pass
    try: ports.append(int(json.load(open(os.path.join(home, 'config.json'), encoding='utf-8')).get('port') or 8765))
    except Exception: ports.append(8765)
    for p in dict.fromkeys(ports):
        try:
            c = http.client.HTTPConnection('127.0.0.1', p, timeout=1.5); c.request('GET', '/api/ping'); r = c.getresponse(); b = r.read(2000); c.close()
            if r.status == 200 and b'BTC_Bot_Live' in b: return True
        except Exception: pass
    return False


# expected range of the real account from $100 (round 7 configuration: spot V7 + funding gate + swing on idle cash, CEX.IO 0.25% + 0.05%,
# stationary block bootstrap of 2022+ daily returns, 20,000 paths, half of BTC's drift removed). Re-run on 2026-11-13: same numbers.
EXPECT = [dict(days=91, p10=88.8, p50=105.9, p90=136.0, below100=34.9, touch75=1.2), dict(days=182, p10=87.2, p50=114.2, p90=159.4, below100=27.5, touch75=4.9),
          dict(days=365, p10=89.0, p50=133.3, p90=211.6, below100=18.6, touch75=10.2)]


def expect_at(days):
    """Percentiles at a given day, interpolated in log space from 100 at day 0 (an approximation between the computed horizons)."""
    pts = [dict(days=0, p10=100., p50=100., p90=100.)] + EXPECT
    days = max(0., min(float(days), 365.))
    for a, b in zip(pts, pts[1:]):
        if a['days'] <= days <= b['days']:
            w = (days - a['days']) / (b['days'] - a['days'])
            return {k: round(math.exp(math.log(a[k]) * (1 - w) + math.log(b[k]) * w), 1) for k in ('p10', 'p50', 'p90')}
    return {k: pts[-1][k] for k in ('p10', 'p50', 'p90')}


ROUND8 = [
    dict(name='מינימום פקודה בחשבון של 100$', status='עובדה: אין השפעה',
         result='במחקר הון של 1,000$ (המינימום 1% מההון); בחשבון קטן של 100$ (10%). נבדק: אותה תוצאה בדיוק ב-100$, 200$, 300$, 500$ ו-1,000$ (מ-2022: פי 4.38, ירידה מרבית 27.7%). יעד הליבה זז בצעדים של 25%, ולכן כל שינוי הוא לפחות 25$. עיגול שינויים קטנים ל-10$ לא שיפר (p ‏0.65). הבוט נשאר כמו שהוא.'),
    dict(name='V8 (חשיפה לפי תנודתיות) בתנאי החשבון האמיתי', status='נכשל: נשאר על נייר בלבד',
         result='בתנאים האמיתיים (מסחר רק כשהיעד משתנה, עמלות CEX.IO, מינימום 10$): מ-2022 פי 3.70 מול 4.38 ל-V7, שארפ 1.08 מול 1.10. ב-95% מהדגימות V7 מסיים גבוה יותר (p ‏0.05). גרסה מעוגלת לצעדים של 25%: גרועה יותר (פי 3.47). לא להעביר את V8 לכסף אמיתי.'),
    dict(name='תחזיות כיוון (עלייה/ירידה)', status='עובדה: בלי יתרון',
         result='על 10 שנים, כל תחזית רק ממה שהיה ידוע לפניה: פגיעה 52.7% ליום, 54.4% לשבוע, 56.1% לחודש, ציון Brier ‏0.247–0.249 (מטבע: 0.250). לא לסחור לפי תחזית כיוון. הרווח של V7 בא מניהול החשיפה ומרמות טווח, לא מניחוש כיוון.'),
    dict(name='תחזיות טווח (סיכוי נגיעה ברמה)', status='עובדה: מכוילות',
         result='מ-2022, 1,776 חלונות: רמה עם סיכוי 20% נגעה ב-20.2%, 50% ב-49.3%, 80% ב-79.3%. זה הבסיס האמין של קניית הטווח ושל הרמות בתוכנית היומית.'),
    dict(name='טווח צפוי לחשבון האמיתי', status='עובדה (על ההיסטוריה)',
         result='מ-100$: אחרי 3 חודשים 89$/106$/136$ (10%/חציון/90%), אחרי חצי שנה 87$/114$/159$, אחרי שנה 89$/133$/212$. סיכוי להיות מתחת ל-100$: 35% / 28% / 19%. הדף "ביצועים" מראה איפה החשבון עומד מול הטווח.'),
]


def proc_mem_mb():
    """(current, peak) memory of this process in MB, on Windows and Linux; None if unknown."""
    try:
        if os.name == 'nt':
            import ctypes, ctypes.wintypes as w
            class PMC(ctypes.Structure):
                _fields_ = [('cb', w.DWORD), ('PageFaultCount', w.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t), ('WorkingSetSize', ctypes.c_size_t),
                            ('QuotaPeakPagedPoolUsage', ctypes.c_size_t), ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                            ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t), ('PeakPagefileUsage', ctypes.c_size_t)]
            c = PMC(); c.cb = ctypes.sizeof(PMC)
            if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(c), c.cb):
                return round(c.WorkingSetSize / 1e6), round(c.PeakWorkingSetSize / 1e6)
            return None
        d = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/self/status') if l.startswith(('VmRSS', 'VmHWM'))}
        return round(d['VmRSS'] / 1024), round(d['VmHWM'] / 1024)
    except Exception: return None


# ---------------------------------------------------------------- heavy child jobs die with the engine
# 7.3: the reconcile check (frozen V7, about 1.2 GB), the learning layer and the ETH replication run as child processes. Before 7.3 a
# child kept running after the engine stopped (error, restart, restore), and the next start launched another, so two could use memory
# at once. On Windows each child is put in a Job Object that closes when the engine ends; on Linux the child gets SIGKILL when its parent
# dies. If either mechanism is unavailable the job runs as before.
import subprocess, signal
_JOB = [None]


def _win_job():
    if _JOB[0] is not None: return _JOB[0] or None
    try:
        import ctypes, ctypes.wintypes as w
        k = ctypes.windll.kernel32; k.CreateJobObjectW.restype = w.HANDLE; k.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        k.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]; k.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]

        class IOC(ctypes.Structure): _fields_ = [(n, ctypes.c_ulonglong) for n in ('a', 'b', 'c', 'd', 'e', 'f')]

        class BASIC(ctypes.Structure):
            _fields_ = [('PerProcessUserTimeLimit', ctypes.c_int64), ('PerJobUserTimeLimit', ctypes.c_int64), ('LimitFlags', ctypes.c_uint32), ('MinimumWorkingSetSize', ctypes.c_size_t),
                        ('MaximumWorkingSetSize', ctypes.c_size_t), ('ActiveProcessLimit', ctypes.c_uint32), ('Affinity', ctypes.c_size_t), ('PriorityClass', ctypes.c_uint32), ('SchedulingClass', ctypes.c_uint32)]

        class EXT(ctypes.Structure):
            _fields_ = [('Basic', BASIC), ('Io', IOC), ('ProcessMemoryLimit', ctypes.c_size_t), ('JobMemoryLimit', ctypes.c_size_t), ('PeakProcessMemoryUsed', ctypes.c_size_t), ('PeakJobMemoryUsed', ctypes.c_size_t)]
        job = k.CreateJobObjectW(None, None)
        if not job: _JOB[0] = False; return None
        e = EXT(); e.Basic.LimitFlags = 0x2000                    # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not k.SetInformationJobObject(job, 9, ctypes.byref(e), ctypes.sizeof(e)): _JOB[0] = False; return None
        _JOB[0] = job; return job
    except Exception: _JOB[0] = False; return None


def _pdeathsig():
    try:
        import ctypes; ctypes.CDLL('libc.so.6').prctl(1, signal.SIGKILL)   # PR_SET_PDEATHSIG
    except Exception: pass


JOBS = {}


def run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=None, env=None, **_):
    """subprocess.run with the child tied to this process (see above). Same return value; on timeout the child is killed and TimeoutExpired raised."""
    kw = dict(stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=text, encoding=encoding, errors=errors, env=env)
    if os.name == 'nt': kw['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    elif os.path.exists('/proc'): kw['preexec_fn'] = _pdeathsig
    p = subprocess.Popen(args, **kw); name = os.path.basename(str(args[3] if len(args) > 3 else args[-1]))
    if os.name == 'nt':
        j = _win_job()
        if j:
            try:
                import ctypes; ctypes.windll.kernel32.AssignProcessToJobObject(j, int(p._handle))
            except Exception: pass
    JOBS[p.pid] = dict(name=name, started=time.time())
    try: out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill(); out, err = p.communicate(); raise
    finally: JOBS.pop(p.pid, None)
    return subprocess.CompletedProcess(args, p.returncode, out, err)


ROUND9 = [
    dict(name='בדיקת כל הפספוסים (2013–2026, תנועות של 20%)', status='עובדה',
         result='בעליות מ-2022 פוספסו 1,985$ לכל 1,000$: אישור 1,969$, רמה חלקית 374$, והמוח עצמו הקדים (‎-264$). המוח הסתובב בחציון אחרי 2.5 ימים, והיעד אחרי 18.5 ימים, כי האישור דורש אותה רמה 5 ימים ברצף. בירידות מ-2022 הפסד שלא נחסך 1,271$: אישור 1,005$, רמה 343$. ב-2013–2021 הרמה החלקית היא הגורם הגדול בשני הכיוונים.'),
    dict(name='תיקונים לאישור (3 או 4 ימים, מהיר לכיוון אחד, אישור לפי כיוון, האצה לפי טווחי יום ושבוע)', status='נכשל: האישור נשאר',
         result='כל שבע הגרסאות הרוויחו פחות: מ-2022 פי 2.54 עד 4.36 מול 4.38, p ‏0.006 עד 0.48. האישור מסנן אותות שווא בשוק בלי כיוון; הפספוס בתנועות החזקות הוא המחיר שלו.'),
    dict(name='מסנן המימון: מה הוא חסם', status='עובדה: חוסך הפסדים',
         result='חסם 22 קניות טווח, שהיו מסיימות בממוצע ‎-0.66% (2013–2021) ו-‎-0.35% (מ-2022). הקניות שבוצעו: ממוצע +2.19% ו-+1.52%, 61% ברווח.'),
    dict(name='כל טווחי הזמן ושילובים (108 הגדרות, דקה עד שבוע, 2012–2026)', status='נכשל מול V7',
         result='דקה, 5 דקות, 15 דקות ושעה מפסידים הכול בעלות 0.30% לצד (מאות עד עשרות אלפי עסקאות בשנה). 4 שעות סביב אפס. יום ושבוע מרוויחים אבל פחות מ-V7: השילוב שנבחר מראש (יום+שבוע) פי 1.72 מ-2022, מול 4.38 ל-V7 ו-1.61 להחזקה.'),
    dict(name='צבירת ביטקוין כשאין דרך להרוויח דולרים', status='עובדה: הבוט כבר צובר',
         result='מ-2013: 24 תקופות בלי יתרון (יעד ליבה 25% או פחות), 740 ימים. ביטקוין ירד בהן 82% בסך הכול; החשבון עלה כ-10% בדולרים, ובביטקוין פי 6: הוא מחזיק דולרים בירידה וקונה בחזרה יותר ביטקוין. מ-2022 החשבון מחזיק פי 2.74 מהביטקוין של מי שהחזיק.'),
    dict(name='ערימת ביטקוין שלא נמכרת (קנייה בתקופות בלי יתרון, או כשהיתרון חוזר)', status='נכשל: לא אומץ',
         result='יותר ביטקוין ביד בסוף (1.68–1.96 מול 1.29), אבל פחות ביטקוין בשווי כולל (פי 1.9–2.2 מול 2.74), פחות דולרים (19%–31% פחות) וירידה מרבית 37%–51% מול 28%. קנייה בירידה קונה מוקדם מדי.'),
]


ROUND10 = [
    dict(name='כל התנודות בכל קנה מידה, גם בתוך הנר (נתוני דקה 2012–2026)', status='עובדה (בדיעבד)',
         result='תנודות של 0.5% ומעלה: כ-13,400 בשנה; של 1%: כ-4,200. בתוך נר של 4 שעות יש בממוצע 6 תפניות של 0.5% ו-1.9 של 1%; לשליש מהנרות יש 2 ומעלה של 1%. נר 4 שעות: טווח חציוני 1.44% (1.13% מ-2022) מול תנועה נטו 0.51%. סוחר מושלם בדיעבד היה לוקח אלפי אחוזים בשנה. זה מה שזז, לא מה שאפשר לדעת מראש.'),
    dict(name='קציר תנודות בתוך הנר (972 הגדרות: שעה, 4 שעות ויום; קנייה מתחת לפתיחה או מכירת ביטקוין מעליה)', status='נכשל',
         result='מ-2022 אף הגדרה בנרות של שעה או 4 שעות לא ברווח אחרי עמלות (‎-0.25% עד ‎-0.6% לסבב). ביום: 1 עד 5 מתוך 81 חיוביות, אף אחת לא מובהקת. ההגדרות שנבחרו מראש על 2016–2021: סביב אפס או הפסד מ-2022.'),
    dict(name='אותן הגדרות בלי עמלות בכלל, וגם בכיוון ההפוך (פריצה)', status='עובדה: אין דפוס',
         result='בלי עמלות, בתוך נרות של שעה ו-4 שעות: חציון ‎-0.06% עד ‎+0.05% לסבב, בשני הכיוונים. כלומר התנועה בתוך הנר כמעט אקראית מול מה שידוע בפתיחה. פריצה יומית שנבחרה מראש: +1.03% לסבב ב-2016–2021 (t ‏3.5) ו-‎-0.10% מ-2022.'),
    dict(name='מה הרבע הראשון של הנר אומר על השאר; שעה ביום; יום בשבוע', status='נכשל',
         result='ב-2016–2021 היה ריבאונד קל אחרי ירידה בינונית בנר של שעה ו-4 שעות (t ‏4.6 ו-4.5). מ-2022 הוא נעלם (‎-0.02% ו-+0.01%), והכלל מפסיד 0.54%–0.62% לעסקה אחרי עמלות. שעה ויום בשבוע: אין דפוס יציב שאפשר לסחור בו.'),
    dict(name='ריבאונד אחרי בהלה בתוך היום (6 השעות הראשונות ירדו יותר מסטייה אחת)', status='לא נתמך',
         result='מ-2022 ‏+2.1% לעסקה אחרי עמלות, אבל רק 15 ימים, וב-2013–2015 (תקופה שלא נגעו בה) ‏-0.13% על 8 ימים. זו בדיוק התופעה שקניית הטווח קוצרת ברמות מכוילות: +1.5% עד +2.2% לסבב, 61% ברווח.'),
    dict(name='מודל לומד עם כל הנתונים בתוך הנר וסביבו (תנועה, טווח, נפח, 4 טווחי זמן, שעה, יום, יעד V7)', status='נכשל',
         result='נר של שעה: מתאם 0.04 מ-2022, והעשירון הבטוח ביותר נותן +0.016% לפני עמלות, פי 35 פחות מעלות סבב; המודל לא מצא אפילו עסקה אחת שעוברת את העלות. 4 שעות: מתאם 0.003. יום: כל העסקאות מפסידות 0.33%–0.52%.'),
    dict(name='שורה תחתונה לתנודות קצרות', status='עובדה',
         result='בדיעבד היה אפשר להרוויח הרבה יותר, אבל מה שאפשר לדעת מראש בתוך נר קטן פי 20–40 מעלות המסחר ב-CEX.IO. החלק שכן אפשר לקצור, ירידות בהלה עמוקות, כבר נקצר בקניית הטווח. הרווח של הבוט בא מטווח של ימים ושבועות (ליבה) ומרמות מכוילות (קניית טווח).'),
]


# 7.9: rounds 11a, 11b, 12 and the lab history (13), from v17/r11a.json, r11b.json, r12.json, r12_o1b_check.json and v18/lab_hist.json
ROUND11 = [
    dict(n='11א', name='תפיסת כל תנודה בזמן אמת, בלי נרות: קנייה X% מעל השפל, מכירה Y% מתחת לשיא (121 הגדרות, נתוני דקה 2012–2026)', status='נכשל מול V7',
         result='מ-2022 בעלות אמיתית (0.30% לצד): 24 מתוך 121 הגדרות ברווח, 2 מנצחות את ההחזקה ואף אחת לא את V7 (פי 4.31). ההגדרה שנבחרה מראש על 2016–2021 (1.5%/15%, t ‏2.65, פי 88) נתנה מ-2022 פי 1.17 בלבד: ‏+1.9% לסבב, t ‏0.66, ירידה מרבית 71%. גם בעלות 0.15% (מייקר, שאי אפשר לקבל בפקודות עצירה): פי 1.34.'),
    dict(n='11א', name='האם יש סדר בתנודות? אותן דקות בסדר מעורבב בתוך כל חודש (20 ערבובים)', status='עובדה: מ-2022 אין סדר שאפשר לסחור בו',
         result='ב-2016–2021 העוקב עשה יותר מאשר על מסלול אקראי מתנודות של 1% ומעלה, אבל לפני עמלות רק ‎-0.01% עד ‎+0.5% לסבב בתנודות של 1%–5%, מתחת לעלות סבב (0.6%). מ-2022 בשום גודל התוצאה לא מעל כל הערבובים (למשל 1%: ‏+0.026% מול +0.011%, בתוך טווח הערבובים). רק בתנודות של 15% ומעלה היה מומנטום ברור, ורק לפני 2022.'),
    dict(n='11ב', name='אילו תנודות עוקב בזמן אמת באמת תופס (כל סבב מ-2022 לפי גודל התנודה בדיעבד)', status='עובדה',
         result='בעוקב 1%/1%: ‏5,500 סבבים מ-2022. ‏75% מהם על תנודות של פחות מ-2.5%, וכולן מפסידות (‎-0.4% עד ‎-1.4% לסבב). רק תנודות של 3% ומעלה משתלמות (+1% עד +3.3%). תנועה כמו 70,000→73,500 (5%) נתפסת רק אחרי +1% מהשפל ונמכרת 1% מתחת לשיא, כלומר כ-3% פחות 0.6% עלות, אבל משלמים על שלושת רבעי הסבבים שמתהפכים מוקדם. אי אפשר לדעת מראש איזו תנודה תגדל.'),
    dict(n='11ב', name='עוקב לפי תנודתיות (σ של 30 יום, 36 הגדרות)', status='נכשל',
         result='נבחר 0.25σ/3σ: ב-2016–2021 ‏t ‏2.3 ופי 28; מ-2022 פי 0.38 (‎-62%). רק 2 מ-36 חיוביות מ-2022, אף אחת לא מעל V7.'),
    dict(n='11ב', name='עוקב רק במגמה (V7 ליבה 50%+ או מעל ממוצע 50 יום, 50 הגדרות)', status='נכשל',
         result='נבחר ממוצע 50 יום, 1%/10%: ב-2016–2021 ‏t ‏2.44 ופי 26.5; מ-2022 פי 0.65. ‏11 מ-50 חיוביות, אף אחת לא מעל V7.'),
    dict(n='11ב', name='עוקב רק על המזומן ש-V7 לא משתמש בו', status='נכשל',
         result='כל השילובים מתחת ל-V7. הטוב ביותר (7.5%/15%): פי 2.27 מ-2022 מול 4.31, וירידה מרבית 48.5% מול 27.7%. העוקב 1%/1% מחסל את החשבון.'),
    dict(n='11ב', name='רשת פקודות מוגבלות קבועה (15 הגדרות, עמלה 0.15% ו-0.25%)', status='נכשל',
         result='נבחר 2% × 5: מ-2022 פי 1.50 בעמלה 0.15% (פי 1.35 ב-0.25%), פחות מהחזקה (פי 1.62) ומ-V7, וירידה מרבית 64%. אף הגדרה לא מעל V7.'),
    dict(n='11ב', name='שכבת הגנה על V7: יציאה בירידה של D% מהשיא, חזרה בעלייה של R% (28 הגדרות)', status='נכשל',
         result='אף אחת מ-28 לא מעל V7 מ-2022. שלוש הטובות פשוט לא הופעלו מ-2022 (אותו פי 4.31), וב-2016–2021 הן עלו 34%–40% מהרווח של V7, והירידה המרבית אפילו גדלה (59%–61% מול 55%).'),
    dict(n='11ב', name='שורט לירידות (נייר, נגזרים, עם מימון; 49 הגדרות)', status='נכשל',
         result='נבחר 15%/2%: מ-2022 ‏‎-0.37% לסבב בעלות 0.10% (t ‏‎-1.32) ו-‎-0.77% בעלות 0.30%. רק 4 מ-49 חיוביות בעלות הנמוכה, אף אחת לא מובהקת.'),
    dict(n='11ב', name='מסנן לומד נגד התחלות שווא (מודל עם כל מה שידוע בדקת הכניסה)', status='נכשל',
         result='נבחר 3%: ב-2016–2021 ‏+0.30% לעסקה (t ‏1.69); מ-2022 ‏‎-0.37% (t ‏‎-1.57). המתאם בין התחזית לתוצאה 0.02: המודל לא מבדיל בין התחלה אמיתית להתחלת שווא.'),
]

ROUND12 = [
    dict(n='12', name='אירועי מאקרו: מה קורה סביב הודעות הפד (FOMC) ומדד המחירים (CPI), 2016–2026', status='עובדה: יותר תנודה, בלי כיוון',
         result='מ-2022, בשעתיים שאחרי הודעת הפד התנועה 1.58% מול 0.59% באותה שעה בימים אחרים, והטווח 3.0% מול 1.2%; אחרי מדד המחירים 1.60% מול 0.76%. ב-2016–2021 ההבדל קטן או אין. הכיוון אחרי 24 שעות לא מובהק (t ‏‎-0.95 בפד, ‏+0.54 במדד).'),
    dict(n='12', name='מסחר סביב האירועים: קנייה אחרי נפילה או עלייה, V7 יוצא לפני, עוקב רק אחרי אירוע', status='נכשל',
         result='קנייה אחרי נפילה בהודעת הפד מ-2022: ‏‎-1.7% לעסקה (t ‏‎-2.15). קנייה אחרי עלייה: חיובית אבל לא מובהקת (11 עסקאות). V7 שיוצא שעה לפני עד שעתיים אחרי: פי 3.89 (פד) ופי 2.70 (מדד) מול 4.30. העוקב רק אחרי אירוע מפסיד בכל הגדלים. לכן מגן האירועים בנתב כבוי כברירת מחדל.'),
    dict(n='12', name='נתוני שרשרת (Coin Metrics): מודל לומד, MVRV, hash ribbons', status='נכשל (O1b עבר רק את הסף הקל)',
         result='מודל לומד מחזיק או במזומן: פי 1.98 (2022 עד 2026-05) מול 3.94 ל-V7. MVRV קלאסי: פי 3.42, ירידה 49.7%. hash ribbons כמסנן ל-V7: פי 3.13. ‏V7 בחצי חשיפה כשהמודל שלילי (O1b): פי 4.15 מול 3.94 עם ירידה 28.9% מול 27.7%, כלומר עבר את הסף שנקבע מראש.'),
    dict(n='12', name='בדיקת יציבות ל-O1b לפני שמאמצים', status='נכשל: לא אומץ',
         result='הסתברות לפי דגימה חוזרת שהוא טוב מ-V7: 0.66 (נדרש 0.9). ב-2016–2021 הוא נתן פי 61.6 מול 131 (הסתברות 0.02). מ-2022 הוא מנצח רק ב-2022 ו-2024. בגרסת המעבדה (פחות נתונים, עד 2026-11): ‏‎-109 נקודות מול השחזור של V7, ‏t ‏‎-2.79. נשאר במעבדה כמבחן קדימה בלבד.'),
    dict(n='12', name='מצבי השוק של הבוט: עוקב רק במצב אחד; V7 בחוץ בירידה חדה', status='נכשל',
         result='עוקב לפי מצב (15 הגדרות): נבחר "עלייה 5%", מ-2022 ‏+0.29% לעסקה, t ‏0.41; רק 1 מ-15 חיובית. ‏V7 מחוץ לשוק במצב "ירידה חדה": פי 3.53 מול 4.30, אותה ירידה מרבית. המצבים מתארים את מה שקרה, לא את מה שיקרה.'),
    dict(n='12', name='למידת חיזוק (Q-learning) על נרות של 4 שעות ויום, 5 זרעים אקראיים', status='נכשל',
         result='4 שעות: הזרע החציוני פי 0.93 מ-2022; יום: פי 0.35. כל 5 הזרעים מתחת ל-V7 בשני טווחי הזמן, והתוצאה ב-2016–2021 תלויה מאוד בזרע (ביום: פי 4 עד 26): סימן ללמידת רעש.'),
]

ROUND13 = [
    dict(n='13', name='המעבדה על כל ההיסטוריה: 386 כללים מ-16 משפחות על אותן דקות אמיתיות, 2016 עד 2026-11-08', status='עובדה: אף כלל לא עבר',
         result='כל הכללים רצו באותו קוד שרץ במחשב שלך קדימה, עם 0.15% במוגבלת ו-0.30% בשוק. ‏0 עברו את מבחן הקידום (t ‏2.4, דגימה חוזרת 0.9, ירידה, Sharpe מנופה). ‏126 התרוקנו כמעט לגמרי: עוקבים למיניהם (89), נרות (18), בהלה (11), שורט (7), מאקרו (1). שני כללים (V8 מועמד, V7 נייר) לא רצו כאן כי הם נשענים על חשבונות הנייר שבמחשב שלך.'),
    dict(n='13', name='השוואה הוגנת: כלל שמבוסס על V7 מושווה לשחזור של V7 במעבדה', status='עובדה',
         result='השחזור של V7 במעבדה נותן פי 3.06 מ-2022 מול פי 4.30 לתאום היומי, אז כלל שמשנה את V7 מושווה לשחזור הזה, וכלל ביצוע מושווה לביצוע כמו היום (מוגבלת במחיר, עד 4 שעות, פי 3.43). כך הבדל בדרך החישוב לא נספר כיתרון או כחיסרון של הכלל.'),
    dict(n='13', name='הקרובים ביותר לעבור', status='לא עבר: קרוב אבל לא מובהק',
         result='V7 בחשיפה ×1.25 (מינוף, נייר): ‏+14 נקודות מ-2022, t ‏1.07, הסתברות 0.60, ירידה 40% מול 32%. ‏×1.5: ‏+13 נקודות, ירידה 48%. מוגבלת 20 נק\' בסיס עד 240 דקות: ‏+8 נקודות, t ‏0.81, הסתברות 0.81, אותה ירידה בערך: הכי קרוב, ורחוק מ-t ‏2.4. ‏MVRV ‏0.8/3: פי 4.30 כמו התאום, אבל ירידה 53%.'),
    dict(n='13', name='פחד ותאוות בצע, זרימת הזמנות מ-Binance, CEX.IO מול Bitstamp (סבב 13 חלקים א–ג)', status='ממתין לנתונים במחשב שלך',
         result='אין כאן היסטוריה של המדד, של Binance ושל מחירי CEX.IO, ולכן הכללים האלה הראו כאן 0 שינוי. הקוד רץ במחשב שלך כל יום אחרי שהאיסוף מתחיל, והתוצאות מופיעות בעמוד המעבדה תחת "סבב 13". מבחן קדימה צריך חודשים לפני שאפשר להחליט.'),
    dict(n='13', name='שורה תחתונה אחרי סבבים 11–13', status='עובדה',
         result='בכל מה שנבדק (תנודות בכל גודל, בזמן אמת, עם וחוץ מנרות, לומד, מאקרו, שרשרת, מצבים, למידת חיזוק, 386 כללים במעבדה) לא נמצא דבר שמנצח את V7 מ-2022 אחרי עמלות של CEX.IO באופן מובהק. ההמלצה: להשאיר את V7 בכסף האמיתי, לתת למעבדה לרוץ קדימה, ולאמץ כלל רק אם יעבור את המבחן גם על הימים שאחרי שנכתב.'),
]
