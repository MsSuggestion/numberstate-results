#!/usr/bin/env python3
"""Adds any Pick 5 draws from p5-results.js (last N days) that the P5 engine's daily-p5-results.js does not have yet.
Never removes or changes a line. usage: python3 tools/p5-append.py <daily-p5-results.js in> <out> [days=4]"""
import json, os, sys, datetime as dt
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
src, dst = sys.argv[1], sys.argv[2]; days = int(sys.argv[3]) if len(sys.argv) > 3 else 4
since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
P = json.loads(open(os.path.join(ROOT, 'p5-results.js')).read().split('window.P5_ALL=')[1].rstrip().rstrip(';'))
s = open(src, encoding='utf-8').read(); lines = s.split('\n')
slots = {tuple(l.strip().split('|')[:3]) for l in lines if l.count('|') == 3}
add = sorted(f'{d}|{st}|{dr}|{n}' for st, L in P.items() for d, dr, n in L if d >= since and (d, st, dr) not in slots)
if add:
    idx = max(i for i, l in enumerate(lines) if l[:4].isdigit() and l.count('|') == 3)
    lines[idx + 1:idx + 1] = add
open(dst, 'w', encoding='utf-8').write('\n'.join(lines))
print('added', len(add)); [print(' ', a) for a in add]
