#!/usr/bin/env python3
"""Bring forward the state straight/box overdue lists (xx-p3-overdue.js, xx-p4-overdue.js, allstate-*, texas-/tn-overdue-data.js,
nc-/pa- ALL_HISTORY files) from History Search data, in the SAME format each file already has (owner, Dec 31, 2026:
"do 1 2 3 5"). Snapshot = the last FULL day (the app adds every draw after the snapshot date on top by itself).
Numbers only; no sources.
usage: overdue-build.py <history.json> <folder with the live files> <outdir> <snapshot YYYY-MM-DD>"""
import json, sys, os, re, glob, datetime as dt, itertools, math
from collections import defaultdict
HIST, LIVE, OUT, SNAP = sys.argv[1:5]
H = json.load(open(HIST)); E0 = dt.date(1970, 1, 1)
AB = {'ar': 'Arkansas', 'atl': 'Atlantic Canada', 'az': 'Arizona', 'ca': 'California', 'co': 'Colorado', 'ct': 'Connecticut',
      'dc': 'Washington, D.C.', 'de': 'Delaware', 'fl': 'Florida', 'ga': 'Georgia', 'ia': 'Iowa', 'id': 'Idaho', 'il': 'Illinois',
      'in': 'Indiana', 'ks': 'Kansas', 'ky': 'Kentucky', 'la': 'Louisiana', 'ma': 'Massachusetts', 'md': 'Maryland', 'mi': 'Michigan',
      'mn': 'Minnesota', 'mo': 'Missouri', 'ms': 'Mississippi', 'nc': 'North Carolina', 'ne': 'Nebraska', 'nj': 'New Jersey',
      'nm': 'New Mexico', 'ny': 'New York', 'oh': 'Ohio', 'ok': 'Oklahoma', 'on': 'Ontario', 'or': 'Oregon', 'pa': 'Pennsylvania',
      'pr': 'Puerto Rico', 'qc': 'Québec', 'ri': 'Rhode Island', 'sc': 'South Carolina', 'tn': 'Tennessee', 'ts': 'Tri State',
      'tx': 'Texas', 'va': 'Virginia', 'wa': 'Washington', 'wc': 'Western Canada', 'wi': 'Wisconsin', 'wv': 'West Virginia'}
bx = lambda n: ''.join(sorted(n))
def draws(st, g):
    x = H.get(st, {}).get('g', {}).get(g)
    if not x: return []
    d = 0; out = []; L = int(g); i = 0
    for k in x['dd'].split(','):
        if k == '': continue
        d += int(k); day = str(E0 + dt.timedelta(d))
        if day <= SNAP: out.append((day, x['v'][i * L:(i + 1) * L]))
        i += 1
    return out
BOX = {3: sorted({bx(''.join(p)) for p in itertools.product('0123456789', repeat=3)}),
       4: sorted({bx(''.join(p)) for p in itertools.product('0123456789', repeat=4)})}
def perms(b): return len(set(itertools.permutations(b)))
def stats(L, g):
    """box -> (times, draws since, last date); never seen -> times 0, since = len(L), last None"""
    last = {}; times = defaultdict(int)
    for i, (d, n) in enumerate(L): b = bx(n); last[b] = (i, d); times[b] += 1
    N = len(L); res = {}
    for b in BOX[g]:
        if b in last: res[b] = (times[b], N - 1 - last[b][0], last[b][1])
        else: res[b] = (0, N, None)
    return N, res
fmtd = lambda d: (dt.date.fromisoformat(d).strftime('%b ') + str(dt.date.fromisoformat(d).day) + dt.date.fromisoformat(d).strftime(', %Y')) if d else 'Never'
os.makedirs(OUT, exist_ok=True); done = []
for f in sorted(glob.glob(os.path.join(LIVE, '*-overdue.js')) + [os.path.join(LIVE, 'texas-overdue-data.js'), os.path.join(LIVE, 'tn-overdue-data.js')]):
    name = os.path.basename(f); s = open(f, encoding='utf-8').read()
    if name in ('pa-p3-overdue.js', 'nc-p3-overdue.js', 'nc-p4-overdue.js'): continue   # their snapshot date is fixed inside the app code; the app adds new draws itself
    m = re.match(r'([a-z]+)-p([34])-overdue\.js$', name)
    if name == 'texas-overdue-data.js': st, g = 'Texas', 3
    elif name == 'tn-overdue-data.js': st, g = 'Tennessee', 4
    elif m and m.group(1) == 'allstate': st, g = '*', int(m.group(2))
    elif m and m.group(1) in AB: st, g = AB[m.group(1)], int(m.group(2))
    else: continue
    # old snapshot date of this file
    ms = re.search(r"snap:'(\d{4}-\d\d-\d\d)'", s) or re.search(r'"date":\s*"(\d{4}-\d\d-\d\d)"', s) or re.search(r"_OVERDUE_SNAPSHOT=\{date:'(\d{4}-\d\d-\d\d)'", s)
    if not ms: print('skip (no snapshot date):', name); continue
    OLD = ms.group(1)
    if st == '*':
        L = []
        for s2 in H:
            if s2 == 'Germany': continue
            L += draws(s2, str(g))
        L.sort(key=lambda x: x[0])
    else:
        L = draws(st, str(g))
    NEW = [(d, n) for d, n in L if OLD < d <= SNAP]          # draws after the old snapshot, up to the new one
    k = len(NEW); lastnew = {}
    for i, (d, n) in enumerate(NEW): lastnew[bx(n)] = (i, d)
    tnew = defaultdict(int)
    for d, n in NEW: tnew[bx(n)] += 1
    def upd(b, since, times=None, last=None):
        if b in lastnew: return k - 1 - lastnew[b][0], (times or 0) + tnew[b], lastnew[b][1], True
        return since + k, times, last, False
    combos = 10 ** g
    new = s
    mA = re.search(r"const ([A-Z0-9_]+)\s*=\s*\{snap:'[^']*',draws:(\d+),.*?rows:\{(.*?)\}\};", s, re.S)
    mB = re.search(r"const ([A-Z0-9_]+_ALL_HISTORY_OVERDUE)\s*=\s*Object\.freeze\(\{(.*?)\}\);", s, re.S)
    mC = re.search(r"const ([A-Z_]+_OVERDUE_SNAPSHOT)\s*=\s*(\{\"date\".*?\});", s, re.S)
    if mA:
        var, N0, body = mA.group(1), int(mA.group(2)), mA.group(0)
        N = N0 + k; ex = lambda b: round(N * perms(b) / combos, 2)
        rows = {b: int(v) for b, v in re.findall(r"'(\d+)':\[[\d.]+,(\d+)\]", mA.group(3))}
        nvm = re.search(r"never:(\[[^\]]*\])", body); never = json.loads(nvm.group(1).replace("'", '"')) if nvm else []
        out = {}
        for b, sn in rows.items(): out[b] = upd(b, sn)[0]
        nv2 = []
        for b in never:
            if b in lastnew: out[b] = k - 1 - lastnew[b][0]
            else: nv2.append(b)
        gm = re.search(r"games:(\d+)", body)
        rs = ','.join(f"'{b}':[{ex(b)},{out[b]}]" for b in sorted(out, key=lambda b: -out[b]))
        new = s[:mA.start()] + f"const {var}={{snap:'{SNAP}',draws:{N},{('never:' + json.dumps(nv2) + ',') if nvm else ''}{('games:' + gm.group(1) + ',') if gm else ''}rows:{{{rs}}}}};" + s[mA.end():]
    elif mB:
        var = mB.group(1); items = re.findall(r'"(\d+)":\{times:(\d+),expected:([\d.]+),lastSeen:"([^"]*)",drawsSince:(\d+)\}', mB.group(2))
        N0 = max(int(x[4]) for x in items) if items else 0
        out = []
        for b, t, e, ls, sn in items:
            sn2, t2, l2, hit = upd(b, int(sn), int(t), ls)
            ratio_e = float(e) * (1 + k / max(1, N0)) if N0 else float(e)
            out.append((b, t2, round(ratio_e, 2), fmtd(l2) if hit else l2, sn2))
        out.sort(key=lambda x: -x[4])
        rows = ',\n  '.join(f'"{b}":{{times:{t},expected:{e},lastSeen:"{l}",drawsSince:{sn}}}' for b, t, e, l, sn in out)
        new = s[:mB.start()] + f"const {var} = Object.freeze({{\n  {rows}\n}});" + s[mB.end():]
        new = re.sub(r"_OVERDUE_SNAPSHOT=\{date:'[^']*',draw:'[^']*'\}", f"_OVERDUE_SNAPSHOT={{date:'{SNAP}',draw:'Night'}}", new)
        N = N0 + k
    elif mC:
        var = mC.group(1); o = json.loads(mC.group(2)); N = o['drawings'] + k
        rows = []
        for r in o['rows']:
            sn2, t2, l2, hit = upd(r['family'], r['gap'], r['times'], r['last'])
            rows.append({'family': r['family'], 'times': t2, 'expected': round(N * perms(r['family']) / combos, 2), 'last': l2, 'gap': sn2})
        nv2 = []
        for b in o.get('never', []):
            if b in lastnew: rows.append({'family': b, 'times': tnew[b], 'expected': round(N * perms(b) / combos, 2), 'last': lastnew[b][1], 'gap': k - 1 - lastnew[b][0]})
            else: nv2.append(b)
        rows.sort(key=lambda r: -r['gap'])
        o2 = {'date': SNAP, 'drawings': N, 'source': o.get('source', 'results history')}
        if 'never' in o: o2['never'] = nv2
        o2['rows'] = rows
        new = s[:mC.start()] + f"const {var}={json.dumps(o2)};" + s[mC.end():]
    else:
        print('skip (format not known):', name); continue
    open(os.path.join(OUT, name), 'w', encoding='utf-8').write(new); done.append((name, st, OLD, k))
print('rebuilt', len(done), 'files through', SNAP)
for x in done[:5]: print(' ', x)
