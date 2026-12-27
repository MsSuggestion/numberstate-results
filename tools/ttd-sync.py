#!/usr/bin/env python3
"""Tic Tap Due sync: copy draws from the ONE results source (daily-results.js + p5-results.js)
into a Tic Tap Due ttd-draws.js. Idempotent: a slot (state, game, session, date) already in TTD is never
duplicated; a slot whose number differs is reported, not overwritten (fix it in the results repo first).
usage: ttd-sync.py <ttd-draws.js in> <ttd-draws.js out> [from-date]"""
import json, re, sys
from collections import Counter, defaultdict
import os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..') + '/'
src, dst = sys.argv[1], sys.argv[2]
since = sys.argv[3] if len(sys.argv) > 3 else None
t = open(src).read()
m = re.search(r'TTD_STATES\s*=\s*(\{.*?\})', t, re.S)
ST = json.loads(m.group(1))                        # abbr -> state name
CODE = {'Morning': 'a', 'Midday': 'm', 'Day': 'd', 'Evening': 'e', 'Night': 'n', '1pm': '1', '4pm': '4', '7pm': '7', '10pm': '0'}
TOK = re.compile(r'^([A-Z]+)([345])([a-z0-9])(\d+)$')
lines = t.split('\n')
dates = {}                                          # date -> line index
have = {}                                           # (state, game, sess, date) -> number
use = defaultdict(Counter)                          # state -> abbr counts ; (state,game) -> session codes
sess = defaultdict(Counter)
for i, l in enumerate(lines):
    p = l.strip().split()
    if not p or not re.match(r'^\d{4}-\d\d-\d\d$', p[0]): continue
    dates[p[0]] = i
    for tok in p[1:]:
        x = TOK.match(tok)
        if not x or x.group(1) not in ST: continue
        name = ST[x.group(1)]
        use[name][x.group(1)] += 1; sess[(name, x.group(2))][x.group(3)] += 1
        have[(name, x.group(2), x.group(3), p[0])] = x.group(4)
last = max(dates)
since = since or last
rows = []
for l in open(R + 'daily-results.js').read().split('\n'):
    p = l.strip().strip('",').split('|')
    if len(p) == 5 and re.match(r'^\d{4}-\d\d-\d\d$', p[0]) and p[0] >= since and p[2] in ('Pick 3', 'Pick 4', 'Pick 5'):
        rows.append((p[0], p[1], p[2][-1], p[3], p[4]))
P5 = json.loads(open(R + 'p5-results.js').read().split('window.P5_ALL=')[1].strip().rstrip(';'))
for name, L in P5.items():
    for d, s, n in L:
        if d >= since: rows.append((d, name, '5', s, n))
add = defaultdict(list); skipped = Counter(); conflict = []
for d, name, g, s, n in sorted(set(rows)):
    if name == 'Germany': skipped['Germany left out'] += 1; continue
    if not use.get(name): skipped['state not in TTD: ' + name] += 1; continue
    if len(n) != int(g) or not n.isdigit(): skipped['bad number'] += 1; continue
    ab = use[name].most_common(1)[0][0]
    c = CODE.get(s)
    known = sess.get((name, g))
    if known and c not in known:                     # TTD stores this state's day draw under another label
        alt = {'m': 'd', 'd': 'm'}.get(c)
        c = alt if alt in known else c
    if c is None: skipped['unknown session ' + s] += 1; continue
    k = (name, g, c, d)
    if k in have:
        if have[k] != n: conflict.append((k, have[k], n))
        continue
    add[d].append(f'{ab}{g}{c}{n}'); have[k] = n
for d in sorted(add):
    if d in dates: lines[dates[d]] = lines[dates[d]].rstrip() + ' ' + ' '.join(add[d])
    else:
        # new date line goes right after the newest date line
        j = dates[max(x for x in dates if x < d)] if any(x < d for x in dates) else 0
        lines.insert(j + 1, d + ' ' + ' '.join(add[d])); dates = {k2: (v if v <= j else v + 1) for k2, v in dates.items()}; dates[d] = j + 1
open(dst, 'w').write('\n'.join(lines))
print('added', {d: len(v) for d, v in add.items()}, 'conflicts', conflict, 'skipped', dict(skipped))
