#!/usr/bin/env python3
"""Rebuild state-pairs-report.js (window.NS_STATE_PAIRS, the "📌 Overdue pairs" box on each state page) from the app's own
results every day (owner, Dec 31, 2026). Each state on its own draws. Pairs: draws since the pair was last in a Pick 3 winner
(a double counts when the digit shows twice), 🔥 at 2x its usual gap, 🔥🔥 at 3x. P4 trips: most overdue families and the last trip.
usage: statepairs-build.py <history.json> <out state-pairs-report.js> <YYYY-MM-DD today>"""
import json, sys, datetime as dt
from collections import Counter
HIST, OUT, TODAY = sys.argv[1:4]
H = json.load(open(HIST)); E0 = dt.date(1970, 1, 1)
def draws(st, g):
    x = H[st]['g'].get(g)
    if not x: return []
    d = 0; out = []; L = int(g); i = 0
    for k in x['dd'].split(','):
        if k == '': continue
        d += int(k); out.append((str(E0 + dt.timedelta(d)), x['v'][i * L:(i + 1) * L])); i += 1
    return out
PAIRS = [f'{a}{b}' for a in range(10) for b in range(a, 10)]
def haspair(n, p):
    c = Counter(n); return c[p[0]] >= 2 if p[0] == p[1] else (c[p[0]] >= 1 and c[p[1]] >= 1)
USUAL = lambda p: 1 / 0.028 if p[0] == p[1] else 1 / 0.054
mir = lambda p: ''.join(sorted(str((int(c) + 5) % 10) for c in p))
def since(L, test):
    for i in range(len(L) - 1, -1, -1):
        if test(L[i][1]): return len(L) - 1 - i, L[i]
    return None, None
lab = lambda d: dt.date.fromisoformat(d).strftime('%b ') + str(dt.date.fromisoformat(d).day)
LAST = max(draws('Georgia', '3')[-1][0], '0')
recent = lambda L: L and L[-1][0] >= str(dt.date.fromisoformat(LAST) - dt.timedelta(days=21))
states = {}
for st in sorted(H):
    if st == 'Germany': continue
    P3, P4 = draws(st, '3'), draws(st, '4')
    p3ok, p4ok = recent(P3), recent(P4)
    if not p3ok and not p4ok: continue
    o = {'pairs': [], 'most': None, 'last': None, 'noP3': not p3ok, 'noP4': not p4ok, 'noTrip': ''}
    if p3ok:
        rows = []
        for p in PAIRS:
            g, _ = since(P3, lambda n, p=p: haspair(n, p))
            if g is None: g = len(P3)
            r = g / USUAL(p); fl = 2 if r >= 3 else 1 if r >= 2 else 0
            if fl: rows.append((r, [p, g, 1 if p[0] == p[1] else 0, fl, mir(p)]))
        o['pairs'] = [x for _, x in sorted(rows, key=lambda t: -t[0])[:6]]
    if p4ok:
        fam = []
        for D in '0123456789':
            g, hit = since(P4, lambda n, D=D: n.count(D) == 3)
            fam.append((g if g is not None else len(P4), D))
        fam.sort(reverse=True)
        o['most'] = [fam[0][1] * 3 + 'x', str(fam[0][0]), fam[1][1] * 3 + 'x', str(fam[1][0])]
        g, hit = since(P4, lambda n: max(Counter(n).values()) >= 3)
        if hit: o['last'] = [hit[1], str(g), lab(hit[0])]
        yr = str(dt.date.fromisoformat(LAST) - dt.timedelta(days=365))
        seen = {max(Counter(n).items(), key=lambda kv: kv[1])[0] for d, n in P4 if d > yr and max(Counter(n).values()) >= 3}
        o['noTrip'] = ', '.join(D * 3 + 'x' for D in '0123456789' if D not in seen)
    states[st] = o
td = dt.date.fromisoformat(TODAY)
R = dict(date=TODAY, label=td.strftime('%A, %b ') + str(td.day), through=lab(LAST) + (' midday' if LAST >= TODAY else ' night'),
         src='State by State · Overdue P3 Pairs & P4 Trips · from the app\'s own results · each state on its own draws · rebuilt every day', states=states)
open(OUT, 'w').write('window.NS_STATE_PAIRS=' + json.dumps(R, ensure_ascii=False) + ';\n')
print('state pairs', TODAY, 'through', R['through'], len(states), 'states')
