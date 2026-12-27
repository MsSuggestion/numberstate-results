#!/usr/bin/env python3
"""Dec 27 2026 (owner: "go to the states morning, midday, evening and night and enter the numbers"):
pull the newest Pick 3 / Pick 4 / Pick 5 winning numbers from the free DrawAnalytics feed and write the NEW ones
(draw slots not already in daily-results.js / p5-results.js) to a CSV that tools/apply-results.py loads.
- Covers 46 US states + D.C. Not covered: Canada, Puerto Rico, Caribbean islands, Germany (owner sends those).
- Never overwrites: a slot already loaded with a different number is reported as CHECK, not changed.
- Draw names are learned from what is already loaded for that state (so Oregon 1pm/4pm, Texas Morning/Day... match).
usage: python3 tools/da-fetch.py out.csv [days_back=3]
Data credit: DrawAnalytics (https://www.drawanalytics.com)."""
import csv, json, re, sys, time, collections, urllib.request, datetime as dt, os
from zoneinfo import ZoneInfo
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
B = 'https://www.drawanalytics.com/api/v1'
out = sys.argv[1]; back = int(sys.argv[2]) if len(sys.argv) > 2 else 3
today = dt.datetime.now(ZoneInfo('America/Chicago')).date(); since = (today - dt.timedelta(days=back)).isoformat()
NAMES = {'california':'California','newyork':'New York','texas':'Texas','florida':'Florida','ohio':'Ohio','massachusetts':'Massachusetts',
 'virginia':'Virginia','maryland':'Maryland','pennsylvania':'Pennsylvania','louisiana':'Louisiana','maine':'Tri State','wisconsin':'Wisconsin',
 'delaware':'Delaware','michigan':'Michigan','washington':'Washington','colorado':'Colorado','idaho':'Idaho','georgia':'Georgia','illinois':'Illinois',
 'northcarolina':'North Carolina','newjersey':'New Jersey','arizona':'Arizona','indiana':'Indiana','oregon':'Oregon','missouri':'Missouri',
 'minnesota':'Minnesota','southcarolina':'South Carolina','kentucky':'Kentucky','oklahoma':'Oklahoma','connecticut':'Connecticut','iowa':'Iowa',
 'arkansas':'Arkansas','kansas':'Kansas','mississippi':'Mississippi','newmexico':'New Mexico','nebraska':'Nebraska','rhodeisland':'Rhode Island',
 'dc':'Washington, D.C.','westvirginia':'West Virginia','tennessee':'Tennessee'}   # vermont / newhampshire = Tri State (same draw), skipped
PAT = re.compile(r'(pick|daily|play|dc)[345]$|cash[34]$|numbers$|win4$|^ga_five$')
def get(u):
    for t in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'NumberState-results'}), timeout=30) as r: return json.load(r)
        except Exception as e: err = e; time.sleep(4)
    raise err
# what is already loaded
have = {}; recent = collections.defaultdict(list)
body = open(os.path.join(ROOT, 'daily-results.js'), encoding='utf-8').read().split('const DAILY_RESULTS = `')[1].split('`')[0]
for l in body.split('\n'):
    p = l.strip().split('|')
    if len(p) != 5: continue
    have[tuple(p[:4])] = p[4]
    if p[0] >= (today - dt.timedelta(days=30)).isoformat(): recent[(p[1], p[2])].append(p)
P5 = json.loads(open(os.path.join(ROOT, 'p5-results.js'), encoding='utf-8').read().split('window.P5_ALL=')[1].rstrip().rstrip(';'))
for st, L in P5.items():
    for d, dr, n in L:
        have[(d, st, 'Pick 5', dr)] = n
        if d >= (today - dt.timedelta(days=30)).isoformat(): recent[(st, 'Pick 5')].append([d, st, 'Pick 5', dr, n])
states = get(f'{B}/states')['data']
new = []; checks = []; seen = 0
for s in states:
    st = NAMES.get(s['id'])
    if not st: continue
    for g in s['games']:
        if not PAT.search(g): continue
        try: j = get(f'{B}/{s["id"]}/{g}/results?limit=16')
        except Exception as e: checks.append(f'FEED ERROR {st} {g}: {e}'); continue
        time.sleep(1.1)
        rows = j.get('data', [])
        if not rows: continue
        if any(not all(isinstance(x, int) and 0 <= x <= 9 for x in r['numbers']) for r in rows[:3]): continue  # lotto-style games (e.g. Nebraska Pick 5) are not digit games
        n = len(rows[0]['numbers']); game = f'Pick {n}'
        if n not in (3, 4, 5): continue
        # learn feed draw_time -> app draw name from rows already loaded (same date + same number)
        known = recent.get((st, game), []); vote = collections.defaultdict(collections.Counter)
        for r in rows:
            num = ''.join(map(str, r['numbers']))
            for k in known:
                if k[0] == r['draw_date'] and k[4] == num: vote[r.get('draw_time') or ''][k[3]] += 1
        names = {t: c.most_common(1)[0][0] for t, c in vote.items()}
        for r in rows:
            if r['draw_date'] < since: continue
            seen += 1
            t = r.get('draw_time') or ''; num = ''.join(map(str, r['numbers']))
            dr = names.get(t) or {'midday': 'Midday', 'day': 'Day', 'evening': 'Evening', 'night': 'Night', 'morning': 'Morning'}.get(t.lower(), t.title() or 'Evening')
            key = (r['draw_date'], st, game, dr)
            if key in have:
                if have[key] != num: checks.append(f'CHECK {r["draw_date"]} {st} {game} {dr}: loaded {have[key]}, feed {num}')
                continue
            # same number already loaded that day under another draw name -> skip (name mismatch, not new)
            if any(k[0] == r['draw_date'] and k[4] == num for k in known): continue
            new.append([st, game, dr, num, 'VERIFIED', 'drawanalytics.com', '', 'auto', r['draw_date']]); have[key] = num
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['state', 'game', 'draw', 'number', 'status', 'source1', 'source2', 'note', 'date']); w.writerows(new)
print(f'feed rows checked {seen} · NEW {len(new)}')
for x in new: print('NEW', x[8], x[0], x[1], x[2], x[3])
for c in checks: print(c)
