#!/usr/bin/env python3
"""Refresh the Quad column of "Most due" (const QUADS in state-overdue.js) from the app's results (owner, Dec 31, 2026).
Row = [flames 0-3, draws since any quad, 'last quad · date', note]. A state normally gets one quad about every 1,000 draws.
usage: quads-build.py <history.json> <live state-overdue.js> <out state-overdue.js> <YYYY-MM-DD today>"""
import json, sys, re, datetime as dt
HIST, LIVE, OUT, TODAY = sys.argv[1:5]
H = json.load(open(HIST)); E0 = dt.date(1970, 1, 1)
def draws(st):
    x = H.get(st, {}).get('g', {}).get('4')
    if not x: return []
    d = 0; out = []; i = 0
    for k in x['dd'].split(','):
        if k == '': continue
        d += int(k); out.append((str(E0 + dt.timedelta(d)), x['v'][i * 4:(i + 1) * 4])); i += 1
    return out
fmt = lambda d: dt.date.fromisoformat(d).strftime('%b ') + str(dt.date.fromisoformat(d).day) + dt.date.fromisoformat(d).strftime(', %Y')
s = open(LIVE).read()
m = re.search(r"const QUADS=\{asof:'[^']*',rows:\{(.*?)\}\};", s, re.S)
states = re.findall(r"'([^']+)':\[", m.group(1))
OLDNOTE = dict(re.findall(r"'([^']+)':\[\d+,\d+,'[^']*','([^']*)'\]", m.group(1)))   # keep the owner's own note (longer history than the app's records)
rows = []
for st in states:
    L = draws(st)
    if not L: continue
    g = next((len(L) - 1 - i for i in range(len(L) - 1, -1, -1) if len(set(L[i][1])) == 1), None)
    if g is None: last, g = 'none in the records', len(L)
    else: last = f"{L[len(L)-1-g][1]} · {fmt(L[len(L)-1-g][0])}"
    r = g / 1000; fl = 3 if r >= 2.5 else 2 if r >= 1.8 else 1 if r >= 1.3 else 0
    seen = {}
    for i, (d, n) in enumerate(L):
        if len(set(n)) == 1: seen[n] = i
    never = [q for q in [str(k) * 4 for k in range(10)] if q not in seen]
    gaps = sorted(((len(L) - 1 - i, q) for q, i in seen.items()), reverse=True)
    note = ((', '.join(never) + ' none in the records') if never else '') + ((' · ' if never else '') + f"{gaps[0][1]} at {gaps[0][0]:,}" if gaps else '')
    note = OLDNOTE.get(st, note) if fl else ''
    rows.append(f" '{st}':[{fl},{g},'{last}','{note}']")
td = dt.date.fromisoformat(TODAY)
new = f"const QUADS={{asof:'{td.strftime('%a %b ')}{td.day}, {td.year}',rows:{{\n" + ',\n'.join(rows) + "}};"
s = s[:m.start()] + new + s[m.end():]
s = s.replace('Replace this block when he sends a new list.', 'Rebuilt every day from the results (Dec 31).')
open(OUT, 'w').write(s); print('quads', len(rows), 'states', td)
