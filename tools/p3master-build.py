#!/usr/bin/env python3
"""Add today's Master Pick 3 Triple List to p3-master-data.js (window.P3_MASTER_LISTS), keeping the 5 newest lists.
Item = [state, triple, overdue x, signals (a count), triggered 1/0]. Triples that came in that state in the last 7 days are
taken out (owner, Dec 31: "take out all winning numbers"). Numbers and counts only.
usage: p3master-build.py <history.json> <export.json> <live p3-master-data.js> <out p3-master-data.js> <YYYY-MM-DD today>"""
import json, sys, datetime as dt
from collections import defaultdict
HIST, EXP, LIVE, OUT, TODAY = sys.argv[1:6]
H = json.load(open(HIST)); X = json.load(open(EXP)); E0 = dt.date(1970, 1, 1)
def draws(st):
    x = H[st]['g'].get('3')
    if not x: return []
    d = 0; out = []; i = 0
    for k in x['dd'].split(','):
        if k == '': continue
        d += int(k); out.append((str(E0 + dt.timedelta(d)), x['v'][i * 3:(i + 1) * 3])); i += 1
    return out
LAST = max(draws('Georgia')[-1][0], TODAY if False else '0')
cut = str(dt.date.fromisoformat(LAST) - dt.timedelta(days=7))
trig = defaultdict(dict)
for it in X['states']:
    if it['c'] == 'C': trig[it['state']][it['n']] = it
items = []
for st in sorted(H):
    if st == 'Germany': continue
    L = draws(st)
    if not L or L[-1][0] < str(dt.date.fromisoformat(LAST) - dt.timedelta(days=21)): continue
    came = {n for d, n in L if d > cut}
    for D in '0123456789':
        t = D * 3
        if t in came: continue
        g = next((len(L) - 1 - i for i in range(len(L) - 1, -1, -1) if L[i][1] == t), len(L))
        due = round(g / 1000, 2)
        w = trig[st].get(t)
        if w and (w.get('last') or {}).get('d') and any(n == t and d > w['last']['d'] for d, n in L): w = None   # came after its newest trigger: that trigger is done
        if w is None and any(n == t and d > cut for d, n in L): continue
        sig = len(w.get('src') or []) if w else 0
        if sig == 0 and due < 1.3: continue
        items.append([st, t, round(float(w['due']), 2) if w and w.get('due') is not None else due, sig, 1 if sig >= 2 else 0])
items.sort(key=lambda a: (-a[3], -a[2], a[0], a[1]))
s = open(LIVE).read(); head = s[:s.index('window.P3_MASTER_LISTS')]
L0 = json.loads(s[s.index('=', s.index('window.P3_MASTER_LISTS')) + 1:s.rstrip().rstrip(';').rindex(']') + 1])
td = dt.date.fromisoformat(TODAY)
new = dict(date=TODAY, label=td.strftime('%a %b ') + str(td.day), through=LAST, items=items)
L0 = [x for x in L0 if x['date'] != TODAY] + [new]
open(OUT, 'w').write(head + 'window.P3_MASTER_LISTS=' + json.dumps(L0[-5:], ensure_ascii=False) + ';\n')
print('Master Pick 3 Triple List', TODAY, 'through', LAST, '·', len(items), 'items ·', sum(a[4] for a in items), 'triggered')
