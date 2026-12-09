#!/usr/bin/env python3
"""Dec 9 2026 (owner: "one number, everywhere"): the ONE way new or corrected draw results go into NumberState.
- daily-results.js stays the single result record every app reads (format unchanged: date|state|game|draw|number).
- One line per draw (date + state + game + draw). A corrected number REPLACES the old line and the change is logged in
  draw-log.json (old, new, when, sources). Running the same input twice changes nothing (idempotent).
- Only rows marked VERIFIED (two independent sources) are loaded. Numbers keep their leading zeros.
- Pick 5 rows go to p5-results.js (P5_ALL) too; Georgia/Ohio/Pennsylvania Pick 5 also live in daily-results.js (existing rule).
- draw-log.json keeps, per draw id, the sources, verification status and when it was added/changed (the record's
  source/status/update/correction history, kept beside the line file so no app has to change).
- DATA_VERSION changes only when the data changed. Then run tools/results-out step for results-recent.json (below).
usage: python3 tools/apply-results.py <results.csv> [--date YYYY-MM-DD]
CSV columns: state,game,draw,number,status,source1,source2[,note][,date]"""
import csv, json, os, re, sys, datetime as dt
from zoneinfo import ZoneInfo
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CT = ZoneInfo('America/Chicago')
now = dt.datetime.now(CT)
args = sys.argv[1:]; date_default = None
if '--date' in args: i = args.index('--date'); date_default = args[i + 1]; del args[i:i + 2]
src = args[0]
# the app's own draw names for states whose lottery calls the daytime draw something else
LABEL = {('Pennsylvania', 'Day'): 'Midday', ('Tri State', 'Day'): 'Midday', ('Virginia', 'Day'): 'Midday',
         ('Connecticut', 'Day'): 'Midday', ('Delaware', 'Day'): 'Midday', ('Idaho', 'Day'): 'Midday', ('New Mexico', 'Day'): 'Midday',
         ('North Carolina', 'Day'): 'Midday'}
P5_IN_DAILY = {'Georgia', 'Ohio', 'Pennsylvania'}
LEN = {'Pick 3': 3, 'Pick 4': 4, 'Pick 5': 5}
def load_daily():
    s = open(os.path.join(ROOT, 'daily-results.js'), encoding='utf-8').read()
    head, rest = s.split('const DAILY_RESULTS = `'); body, tail = rest.split('`', 1)
    return head, [l for l in body.strip('\n').split('\n') if l.strip()], tail
head, lines, tail = load_daily()
# existing draw slots: the app keeps the LAST line for a slot, so we do too
idx = {}
for i, l in enumerate(lines): idx[tuple(l.split('|')[:4])] = i
p5path = os.path.join(ROOT, 'p5-results.js'); ps = open(p5path, encoding='utf-8').read()
pre, js = ps.split('window.P5_ALL='); js = js.rstrip(); semi = js.endswith(';'); P5 = json.loads(js.rstrip(';'))
logp = os.path.join(ROOT, 'draw-log.json'); LOG = json.load(open(logp)) if os.path.exists(logp) else {}
added = changed = same = skipped = 0; report = []
for r in csv.DictReader(open(src, encoding='utf-8')):
    st, g, dr, n, status = r['state'].strip(), r['game'].strip(), r['draw'].strip(), r['number'].strip(), r['status'].strip().upper()
    d = (r.get('date') or date_default or '').strip()
    if status != 'VERIFIED': skipped += 1; continue
    if g not in LEN or not re.fullmatch(r'\d{%d}' % LEN[g], n) or not re.fullmatch(r'\d{4}-\d\d-\d\d', d):
        report.append(f'REFUSED (bad row): {r}'); skipped += 1; continue
    dr = LABEL.get((st, dr), dr)
    did = f'{d}|{st}|{g}|{dr}'; sources = [x for x in (r.get('source1'), r.get('source2')) if x]
    ent = LOG.get(did)
    targets = []
    if g != 'Pick 5' or st in P5_IN_DAILY: targets.append('daily')
    if g == 'Pick 5': targets.append('p5')
    action = 'same'
    if 'daily' in targets:
        key = (d, st, g, dr); line = '|'.join((d, st, g, dr, n))
        if key in idx:
            old = lines[idx[key]].split('|')[4]
            if old != n: lines[idx[key]] = line; action = 'changed'; report.append(f'CORRECTED {did}: {old} -> {n}')
        else: idx[key] = len(lines); lines.append(line); action = 'added'
    if 'p5' in targets:
        L = P5.setdefault(st, []); hit = [x for x in L if x[0] == d and x[1] == dr]
        if hit:
            if hit[-1][2] != n: report.append(f'CORRECTED P5 {did}: {hit[-1][2]} -> {n}'); hit[-1][2] = n; action = 'changed'
        else: L.append([d, dr, n]); L.sort(key=lambda x: (x[0], {'Midday': 0, 'Day': 0, 'Evening': 1, 'Night': 2}.get(x[1], 1))); action = 'added' if action == 'same' else action
    stamp = now.strftime('%Y-%m-%d %H:%M CT')
    if action == 'same': same += 1
    else:
        added += action == 'added'; changed += action == 'changed'
        hist = (ent or {}).get('history', [])
        if ent and ent.get('number') != n: hist.append({'was': ent.get('number'), 'at': stamp})
        LOG[did] = {'number': n, 'status': 'verified', 'sources': sources, 'updated': stamp, 'added': (ent or {}).get('added', stamp), 'history': hist}
if added or changed:
    ver = now.strftime('%Y-%m-%d.%H%M')
    head = re.sub(r"DATA_VERSION='[^']*'", f"DATA_VERSION='{ver}'", head)
    open(os.path.join(ROOT, 'daily-results.js'), 'w', encoding='utf-8').write(head + 'const DAILY_RESULTS = `\n' + '\n'.join(lines) + '\n`' + tail)
    open(p5path, 'w', encoding='utf-8').write(pre + 'window.P5_ALL=' + json.dumps(P5, separators=(',', ':')) + (';' if semi else '') + '\n')
    json.dump(LOG, open(logp, 'w'), indent=0, sort_keys=True)
    print('DATA_VERSION', ver)
# duplicate-slot check (must be 0)
seen = {}; dup = 0
for l in lines:
    k = tuple(l.split('|')[:4]); dup += k in seen; seen[k] = 1
print(f'added {added} · corrected {changed} · already there {same} · skipped (not verified) {skipped} · duplicate slots {dup}')
for x in report: print(x)
if dup: sys.exit(1)
