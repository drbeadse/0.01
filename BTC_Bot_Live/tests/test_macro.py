"""7.6: the macro calendar: built-in dates, New York times in UTC with daylight saving, the fedratecalc files, windows."""
import os, sys, json, tempfile, shutil
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'app'))
import pandas as pd, macro as M
fails = []
def check(n, c, i=''): print(('PASS ' if c else 'FAIL ') + n, str(i)[:300]); (None if c else fails.append(n))
ev = M.events()
check('FOMC 2016-2027: 8 a year plus 2 unscheduled in 2020 (one 2020 meeting was replaced); 9.9 added the tentative 2027 dates to the one list', len(ev['FOMC']) == 8 * 12 - 1 + 2, len(ev['FOMC']))
check('CPI dates every month, 2016-02 to 2026-12 (October 2025 had no release)', 125 <= len(ev['CPI']) <= 132, len(ev['CPI']))
t = [x for x in ev['FOMC'] if str(x)[:10] == '2026-03-18'][0]; w = [x for x in ev['FOMC'] if str(x)[:10] == '2026-01-28'][0]
check('FOMC 14:00 New York = 18:00 UTC in summer time, 19:00 UTC in winter', t.hour == 18 and w.hour == 19, (t, w))
c = [x for x in ev['CPI'] if str(x)[:10] == '2026-01-13'][0]
check('CPI 08:30 New York = 13:30 UTC in winter (the fedratecalc sample row says 2026-01-13T13:30:00Z)', (c.hour, c.minute) == (13, 30), c)
check('unscheduled cut 2020-03-15 17:00 New York = 21:00 UTC', any(str(x)[:16] == '2020-03-15 21:00' for x in ev['FOMC']))
fo = 'meeting_id,year,meeting_start_date,meeting_end_date,statement_time_et,statement_time_zone,statement_utc_offset,statement_datetime_utc,sep,status,source_url\n2026-12-09,2026,2026-12-08,2026-12-09,14:00,America/New_York,-05:00,2026-12-09T19:00:00Z,yes,scheduled,x\n2027-01-27,2027,2027-01-26,2027-01-27,14:00,America/New_York,-05:00,2027-01-27T19:00:00Z,no,tentative,x\n'
rel = 'release_id,release_name,release_type,release_date,time_et,time_et_24h,datetime_utc,reference_period,agency,source_url\ncpi-2027-01-13-december-2026,Consumer Price Index (CPI),cpi,2027-01-13,8:30 AM,08:30,2027-01-13T13:30:00Z,December 2026,BLS,x\nemployment-2027-01-08,Employment Situation,employment,2027-01-08,8:30 AM,08:30,2027-01-08T13:30:00Z,December 2026,BLS,x\nfomc-2027-03-17,FOMC Rate Decision,fomc,2027-03-17,2:00 PM,14:00,2027-03-17T18:00:00Z,March meeting,Fed,x\n'
g = M.parse_fedratecalc(fo, rel)
check('fedratecalc meeting list: meeting_end_date, tentative kept', g['FOMC'] == ['2026-12-09', '2027-01-27', '2027-03-17'], g)
check('fedratecalc release calendar: release_type cpi only (employment ignored)', g['CPI'] == ['2027-01-13'], g)
home = tempfile.mkdtemp(); n = M.merge_extra(home, g)
check('merge adds only dates not already known (2026-12-09 and, from 9.9, the 2027 meetings are built in: only the CPI date is new)', n == 1, n)
check('merge is idempotent', M.merge_extra(home, g) == 0)
ev2 = M.events(home)
check('added dates become events in UTC (2027-01-27 19:00, 2027-03-17 18:00 after the March switch)', any(str(x)[:16] == '2027-01-27 19:00' for x in ev2['FOMC']) and any(str(x)[:16] == '2027-03-17 18:00' for x in ev2['FOMC']))
check('last known moves forward', M.last_known(home)['FOMC'] >= '2027-03-17' and M.last_known(home)['CPI'] >= '2027-01-13', M.last_known(home))
nr = M.near('2026-12-09 17:00', home, before_h=6, after_h=6)
check('near: two hours before the December decision', nr and nr['kind'] == 'FOMC' and nr['hours'] == 2.0, nr)
check('near: nothing within 6 hours on a quiet day', M.near('2026-12-02 12:00', home, before_h=6, after_h=6) is None)
idx = pd.date_range('2026-12-09 00:00', periods=72, freq='1h', tz='UTC'); m = M.mask(idx, home, before_h=2, after_h=3)
check('mask: 17:00-22:00 around FOMC and 11:30-16:30 around CPI next day', list(idx[m].strftime('%d %H')) == ['09 17', '09 18', '09 19', '09 20', '09 21', '09 22', '10 12', '10 13', '10 14', '10 15', '10 16'], list(idx[m].strftime('%d %H')))
check('mask works on microsecond and nanosecond indexes', M.mask(idx.as_unit('ns'), home, 2, 3).sum() == M.mask(idx.as_unit('us'), home, 2, 3).sum() == 11)
up = M.upcoming(home, pd.Timestamp('2026-12-08', tz='UTC'), 7)
check('upcoming lists the December decision and CPI with hours to go', [x['kind'] for x in up] == ['FOMC', 'CPI'] and up[0]['in_hours'] == 43.0, up)
check('urls for this year, last and next', any('fomc-meetings-2026-2027' in u for u in M.frc_urls(pd.Timestamp('2026-11-13', tz='UTC'))['fomc']))
shutil.rmtree(home, ignore_errors=True)
print('\nFAILED:' if fails else '\nALL PASSED', fails or ''); sys.exit(1 if fails else 0)
