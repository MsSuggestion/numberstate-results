#!/usr/bin/env python3
"""Builds the daily NumberState display data from the loaded results (no books, no rules changed):
  out/pairs-today.js   -> window.NS_PAIRS (pairs card)
  out/mb-data.js       -> window.NS_MB (Morning Board card: last night + morning checks)
  out/mdl-data.json    -> Master Double List data (rows/top/key/asof) for double-list.js
Usage: morning-build.py <history.json> <engine-export.json> <prev-mdl.json or -> <outdir> [YYYY-MM-DD today]
Counts are draws since last seen (box). Draw history only; it doesn't change the chance."""
import json, re, sys, os, datetime as dt, itertools, html
from collections import defaultdict, Counter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST, EXP, PREV, OUT = sys.argv[1:5]
TODAY = sys.argv[5] if len(sys.argv) > 5 else dt.datetime.now(dt.timezone(dt.timedelta(hours=-6))).date().isoformat()
os.makedirs(OUT, exist_ok=True)
E0 = dt.date(1970, 1, 1)
ORD = ['Earlybird', 'Morning', '1pm', 'Day', 'Midday', 'Drivetime', '4pm', 'Afternoon', 'Evening', '7pm', 'Night', '10pm', 'Late']
def okey(dr):
    m = re.match(r'(.*?)\s*(\d*)$', dr.strip()); b = m.group(1).strip() or dr
    return (ORD.index(b) if b in ORD else 50, int(m.group(2) or 0) if m.group(1).strip() else 0)
mir = lambda n: ''.join(str((int(c) + 5) % 10) for c in n)
bx = lambda n: ''.join(sorted(n))
ISL = {'Caribbean Multi-Island', 'Dominica', 'Grenada', 'Guyana', 'Jamaica', 'Saint Lucia', 'Saint Vincent and the Grenadines', 'Trinidad and Tobago'}
CAN = {'Ontario', 'Québec', 'Atlantic Canada', 'Western Canada'}
ABR = {'Washington, D.C.': 'D.C.', 'Caribbean Multi-Island': 'Caribbean', 'Saint Vincent and the Grenadines': 'St. Vincent', 'Trinidad and Tobago': 'Trinidad'}
nm = lambda s: ABR.get(s, s)
fmtn = lambda x: f'{x:,}'

# ---------- results: long history + the loaded rows ----------
H = json.load(open(HIST))
seq = defaultdict(list)        # (state, game) -> [(date, n)] in draw order
for st, o in H.items():
    for g, x in o['g'].items():
        p = [int(a) for a in x['dd'].split(',')]; n = int(g); a = 0
        for i, v in enumerate(p):
            a += v; seq[(st, g)].append((str(E0 + dt.timedelta(a)), x['v'][i * n:(i + 1) * n]))
rows = []                      # loaded rows with draw names (for yesterday / P4 inside)
for f in ['daily-results.js', 'island-results.js']:
    for ln in open(os.path.join(R, f), encoding='utf-8'):
        q = ln.strip().split('|')
        if len(q) == 5 and re.match(r'\d{4}-\d\d-\d\d$', q[0]) and re.fullmatch(r'\d{3,5}', q[4]):
            g = re.search(r'(\d)', q[2])
            if g and len(q[4]) == int(g.group(1)): rows.append(dict(d=q[0], s=q[1], g=g.group(1), dr=q[3], n=q[4]))
rows.sort(key=lambda r: (r['d'], okey(r['dr'])))
LAST = max(r['d'] for r in rows if r['g'] in '34')
lastd = dt.date.fromisoformat(LAST); tod = dt.date.fromisoformat(TODAY)
lab = lambda d: dt.date.fromisoformat(d).strftime('%a %b ') + str(dt.date.fromisoformat(d).day)
labl = lambda d: dt.date.fromisoformat(d).strftime('%A, %b ') + str(dt.date.fromisoformat(d).day)

# date digit
ds = f'{tod.month:02d}{tod.day:02d}{tod.year}'; dsum = sum(map(int, ds)); DD = dsum % 10; DM = (DD + 5) % 10
DDMATH = '+'.join(ds) + f' = {dsum}'

# ---------- combined stream (all states, US + PR + islands; Canada and Germany left out of pairs) ----------
def stream(g, keep):
    out = []
    for (st, gg), L in seq.items():
        if gg == g and keep(st):
            for d, n in L: out.append((d, st, n))
    # order inside a day doesn't matter for gaps measured in days*draws; sort by date only (stable)
    out.sort(key=lambda t: t[0]); return out
P3ALL = stream('3', lambda s: s not in CAN and s != 'Germany')
P4ALL = stream('4', lambda s: s not in CAN and s != 'Germany')

def since(L, test):
    """draws since the last draw where test(n) is true (counting back from the end), None if never"""
    for i in range(len(L) - 1, -1, -1):
        if test(L[i][-1]): return len(L) - 1 - i, L[i]
    return None, None

# ---------- pairs ----------
PAIRS = [f'{a}{b}' for a in range(10) for b in range(a, 10)]
def haspair(n, p):
    c = Counter(n); a, b = p[0], p[1]
    return c[a] >= 2 if a == b else (c[a] >= 1 and c[b] >= 1)
USUALP = lambda p: 1 / 0.028 if p[0] == p[1] else 1 / 0.054
def pflames(g, p):
    r = g / USUALP(p); return 3 if r >= 5 else 2 if r >= 3 else 1 if r >= 2 else 0
yest3 = [r for r in rows if r['d'] == LAST and r['g'] == '3' and r['s'] not in CAN and r['s'] != 'Germany']
ycnt = {p: sum(haspair(r['n'], p) for r in yest3) for p in PAIRS}
pg = {p: since(P3ALL, lambda n, p=p: haspair(n, p))[0] for p in PAIRS}
mp = lambda p: bx(mir(p))
didnt = sorted([p for p in PAIRS if ycnt[p] == 0], key=lambda p: -pg[p])
didnt_rows = [[p, pg[p], pflames(pg[p], p), mp(p), ('very late double' if pflames(pg[p], p) >= 2 else 'late double') if p[0] == p[1] else ''] for p in didnt]
over = sorted([p for p in PAIRS if ycnt[p] > 0 and pflames(pg[p], p) >= 1], key=lambda p: -pg[p] / USUALP(p))[:6]
over_rows = [[p, pg[p], pflames(pg[p], p), mp(p)] for p in over]
close = sorted([p for p in PAIRS if p[0] == p[1] and p not in didnt], key=lambda p: -pg[p])[:3]
once = [p for p in PAIRS if ycnt[p] == 1]; twice = [p for p in PAIRS if ycnt[p] == 2]
top = (didnt[:2] + [p for p in over if p not in didnt])[:5]

# ---------- morning checks (combined, box) ----------
def best(L, cands, k=3):
    out = []
    for c in cands:
        g, hit = since(L, lambda n, c=c: bx(n) == c)
        out.append((g if g is not None else len(L), c))
    return sorted(out, reverse=True)[:k]
trips3 = [str(d) * 3 for d in range(10)]
quads = [str(d) * 4 for d in range(10)]
fam4 = {}
for d in range(10):
    D = str(d); g, _ = since(P4ALL, lambda n, D=D: n.count(D) == 3); fam4[D * 3 + 'X'] = g
famtop = sorted(fam4.items(), key=lambda kv: -(kv[1] or 0))[:3]
t4single = best(P4ALL, sorted({bx(str(a) * 3 + str(b)) for a in range(10) for b in range(10) if a != b}), 3)
qtop = best(P4ALL, quads, 2); t3top = best(P3ALL, trips3, 2)
ddtop = best(P4ALL, sorted({bx(str(a) * 2 + str(b) * 2) for a in range(10) for b in range(10) if a < b}), 1)
dbl3 = sorted({bx(str(a) * 2 + str(b)) for a in range(10) for b in range(10) if a != b})
d3top = best(P3ALL, dbl3, 5)
sing3 = best(P3ALL, sorted({bx(f'{a}{b}{c}') for a, b, c in itertools.combinations(range(10), 3)}), 2)

# lines up today: date digit / its mirror in the top late items
lu = []
for p in top:
    if str(DD) in p or str(DM) in p: lu.append(f'pair {p}')
for g, c in t3top + d3top:
    if str(DD) in c or str(DM) in c: lu.append(c)
for f, g in famtop[:2]:
    if f[0] in (str(DD), str(DM)): lu.append(f)

notes = [
    f"<b>P4 trips:</b> most due family ★ {famtop[0][0]} at {fmtn(famtop[0][1])} draws · next {famtop[1][0]} ({fmtn(famtop[1][1])}) · {famtop[2][0]} ({fmtn(famtop[2][1])}). Most overdue single trip: {t4single[0][1]} at {fmtn(t4single[0][0])} (mirror {bx(mir(t4single[0][1]))}).",
    f"<b>Quads:</b> ★ {qtop[0][1]} at {fmtn(qtop[0][0])} (mirror {mir(qtop[0][1])}) · next {qtop[1][1]} at {fmtn(qtop[1][0])}.",
    f"<b>P3 trips:</b> {t3top[0][1]} at {fmtn(t3top[0][0])} (mirror {mir(t3top[0][1])}) · {t3top[1][1]} at {fmtn(t3top[1][0])}.",
    f"<b>P4 double-double:</b> {ddtop[0][1]} at {fmtn(ddtop[0][0])} (mirror {bx(mir(ddtop[0][1]))}).",
    "<b>Most overdue P3 doubles:</b> " + ' · '.join(f'{c}: {fmtn(g)}' for g, c in d3top[:3]) + ". <b>P3 singles:</b> " + ' · '.join(f'{c}: {fmtn(g)}' for g, c in sing3) + ".",
    "<b>What lines up today:</b> " + (', '.join(dict.fromkeys(lu)) + f' carry the date digit {DD} or its mirror {DM}.' if lu else f'nothing in the top late lists carries {DD} or {DM} today.'),
    "Draws are random, so this shows what's late, not what has to come."]
NS_PAIRS = dict(date=TODAY, label=labl(TODAY), through=lab(LAST) + ' night', draws='US + Puerto Rico + Caribbean',
                dd=dict(math=DDMATH, digit=DD, mirror=DM), didnt=didnt_rows[:6], overdue=over_rows,
                overdueNote='', notes=notes, closeLabel='Doubles getting close', close=[[p, pg[p]] for p in close], doubles=[], doublesNote='',
                once=once, twice=twice, top=top, play=f"{famtop[0][0]}, then {famtop[1][0]} · Quad {qtop[0][1]}")
open(os.path.join(OUT, 'pairs-today.js'), 'w').write('window.NS_PAIRS=' + json.dumps(NS_PAIRS, ensure_ascii=False) + ';\n')

# ---------- Morning Board: last night ----------
X = json.load(open(EXP)) if EXP != '-' else {'states': [], 'islands': []}
CAME = []
prevexp = sys.argv[6] if len(sys.argv) > 6 else None
yrows = [r for r in rows if r['d'] == LAST]
def tripinfo(n):
    c = Counter(n); m = max(c.values()); return m
came = []
for r in yrows:
    n = r['n']
    if r['g'] == '3' and tripinfo(n) == 3: came.append((0, f"<b>{n}</b> {nm(r['s'])} {r['dr']} · Pick 3 triple"))
    if r['g'] == '4' and tripinfo(n) == 4: came.append((0, f"<b>{n}</b> {nm(r['s'])} {r['dr']} · quad"))
    elif r['g'] == '4' and tripinfo(n) == 3: came.append((1, f"<b>{n}</b> {nm(r['s'])} {r['dr']} · Pick 4 trip"))
    elif r['g'] == '4' and sorted(Counter(n).values()) == [2, 2]: came.append((2, f"<b>{n}</b> {nm(r['s'])} {r['dr']} · double-double"))
came.sort(key=lambda t: t[0])
hits = []
if prevexp:
    best_src = {}
    PXL = [x for f in prevexp.split(',') for PX in [json.load(open(f))] for x in PX['states'] + PX.get('islands', [])]
    for x in PXL:
        k = (x['state'], bx(x['n']))
        if k not in best_src or len(x['src']) > len(best_src[k]['src']): best_src[k] = x
    CLS = {'A': 'Pick 4 trip', 'B': 'double-double', 'C': 'Pick 3 triple', 'Q': 'quad', 'D': 'Pick 3 double'}
    for r in yrows:
        x = best_src.get((r['s'], bx(r['n'])))
        if x and x['c'] in CLS and len(x['n']) == len(r['n']):
            if any(h.startswith(f"<b>{r['n']}</b> {nm(r['s'])} {r['dr']}") for h in hits): continue
            hits.append(f"<b>{r['n']}</b> {nm(r['s'])} {r['dr']} · came for {x['n']} ({CLS[x['c']]} on watch, {len(x['src'])} source{'s' if len(x['src']) > 1 else ''})")
# set off (triggered) yesterday from the app's watch export: last trigger date = LAST
setoff = []
for x in X['states'] + X.get('islands', []):
    if x['c'] in ('A', 'B', 'C', 'Q') and x.get('last', {}).get('d') == LAST and (
            (x['state'] not in ISL and len(x['src']) >= 4 and (x['due'] or 0) >= 2) or (x['state'] in ISL and len(x['src']) >= 7)):
        setoff.append(x)
seen = set(); so = []
for x in sorted(setoff, key=lambda x: (-(x['due'] or 0), -len(x['src']))):
    k = (x['state'], x['n'])
    if k in seen: continue
    seen.add(k); so.append(x)
fl = lambda d: '' if not d else '🔥🔥🔥🔥🔥' if d >= 3 else '🔥🔥🔥🔥' if d >= 2.5 else '🔥🔥🔥' if d >= 2 else '🔥🔥' if d >= 1.5 else '🔥' if d >= 1.3 else ''
solines = [f"<b>{x['n']}</b> (mirror {mir(x['n'])}) {nm(x['state'])} · {len(x['src'])} sources" + (f" · gone {x['due']:.1f}x its usual gap {fl(x['due'])}" if x['due'] and x['due'] >= 1.3 else '') for x in so[:12]]
# Owner's own pairs (Dec 28): if KEEP_MB points at the live mb-data.js for today and its pairs carry no draw counts, keep them.
_keep = os.environ.get('KEEP_MB')
_mbpairs = dict(didnt=didnt_rows[:6], overdue=over_rows, close=[[p, pg[p]] for p in close], once=once, twice=twice, top=top)
if _keep and os.path.exists(_keep):
    try:
        _s = open(_keep, encoding='utf-8').read(); _o = json.loads(_s[_s.index('=') + 1:_s.rindex(';')])
        if _o.get('date') == TODAY and any(x[1] is None for x in (_o['pairs'].get('didnt', []) + _o['pairs'].get('overdue', []))):
            _mbpairs = _o['pairs']; print('kept owner pairs')
    except Exception as e: print('keep failed', e)
# Per-state blocks (Dec 28 owner: "every board needs to be under its state")
BYS = defaultdict(lambda: dict(hits=[], came=[], setoff=[]))
for r in yrows:
    n = r['n']; t = None
    if r['g'] == '3' and tripinfo(n) == 3: t = 'Pick 3 triple'
    elif r['g'] == '4' and tripinfo(n) == 4: t = 'quad'
    elif r['g'] == '4' and tripinfo(n) == 3: t = 'Pick 4 trip'
    elif r['g'] == '4' and sorted(Counter(n).values()) == [2, 2]: t = 'double-double'
    if t: BYS[r['s']]['came'].append(f"<b>{n}</b> {r['dr']} · {t}")
for h in hits:
    m = re.match(r'<b>(\d+)</b> (.+?) (\S+) · (.*)$', h)
for r in yrows:
    pass
_hs = []
if prevexp:
    for r in yrows:
        x = best_src.get((r['s'], bx(r['n'])))
        if x and x['c'] in CLS and len(x['n']) == len(r['n']):
            line = f"<b>{r['n']}</b> {r['dr']} · came for {x['n']} ({CLS[x['c']]} on watch, {len(x['src'])} source{'s' if len(x['src']) > 1 else ''})"
            if line not in BYS[r['s']]['hits']: BYS[r['s']]['hits'].append(line)
_seen = set()
for x in sorted([x for x in X['states'] + X.get('islands', []) if x['c'] in ('A', 'B', 'C', 'Q') and x.get('last', {}).get('d') == LAST and len(x['src']) >= 4],
                key=lambda x: (-(x['due'] or 0), -len(x['src']))):
    k = (x['state'], x['n'])
    if k in _seen or len(BYS[x['state']]['setoff']) >= 4: continue
    _seen.add(k)
    BYS[x['state']]['setoff'].append(f"<b>{x['n']}</b> (mirror {mir(x['n'])}) · {len(x['src'])} sources" + (f" · gone {x['due']:.1f}x its usual gap {fl(x['due'])}" if x['due'] and x['due'] >= 1.3 else ''))
NS_MB = dict(date=TODAY, label=lab(TODAY), last=LAST, lastLabel=labl(LAST), dd=dict(math=DDMATH, digit=DD, mirror=DM),
             hits=hits, came=[c for _, c in came][:14], setoff=solines, pairs=_mbpairs,
             checks=notes[:5], lines=notes[5],
             bystate={k: v for k, v in BYS.items()},
             latest=sorted([[r['s'], r['dr'], r['d'], r['n']] for r in {r['s']: r for r in rows if r['g'] == '3' and r['s'] != 'Germany'}.values()], key=lambda x: x[0].lower()))
open(os.path.join(OUT, 'mb-data.js'), 'w').write('window.NS_MB=' + json.dumps(NS_MB, ensure_ascii=False) + ';\n')

# ---------- Master Double List ----------
isdbl = lambda n: sorted(Counter(n).values()) == [1, 2]
DBL = [bx(str(a) * 2 + str(b)) for a in range(10) for b in range(10) if a != b]
USUALD = 1000 / 3
prev = json.load(open(PREV)) if PREV != '-' else {}
PREVD = prev.get('date') or '2026-12-11'   # owner (Dec 31): 📋 = on the previous list (yesterday's), not played since
prevnums = {}
for st, r in prev.get('rows', {}).items():
    prevnums[st] = re.findall(r'<b>(\d{3})</b>', r.get('d', ''))
p4y = defaultdict(list)
for r in yrows:
    if r['g'] == '4':
        for i, j, k in itertools.combinations(range(4), 3):
            s = r['n'][i] + r['n'][j] + r['n'][k]
            if isdbl(s): p4y[r['s']].append((r['n'], s))
watch = defaultdict(set)
for x in X['states']:
    if x['c'] == 'D':
        d0 = (x.get('last') or {}).get('d') or ''
        Lw = seq.get((x['state'], '3'), [])
        if d0 and any(d > d0 and bx(m) == bx(x['n']) for d, m in Lw[-300:]): continue   # owner (Dec 31): came after its newest trigger = off
        watch[x['state']].add(bx(x['n']))
states = sorted({st for (st, g) in seq if g == '3' and st not in ISL and st != 'Germany'}, key=str.lower)
rowsout = {}
for st in states:
    L = seq[(st, '3')]
    if not L or L[-1][0] < (lastd - dt.timedelta(days=10)).isoformat(): continue
    gap = {}
    for c in DBL:
        g, _ = since(L, lambda n, c=c: bx(n) == c)
        gap[c] = g if g is not None else len(L)
    ratio = {c: gap[c] / USUALD for c in DBL}
    ins = {bx(s) for _, s in p4y.get(st, [])}
    carry = set()
    for n in prevnums.get(st, []):
        b = bx(n)
        # still not played in that state since the Dec 11 list
        if b in DBL and not any(bx(m) == b for d, m in L if d >= str(dt.date.fromisoformat(PREVD) - dt.timedelta(days=1))): carry.add(b)
    listed = {c for c in DBL if c in watch[st] or c in ins or ratio[c] >= 1.3 or c in carry}
    def chipn(c):
        f = fl(ratio[c]) if ratio[c] >= 1.3 else ''
        t = ' '.join(x for x in [f, '🎯' if c in watch[st] else '', '📋' if (c in carry and c not in watch[st] and c not in ins and ratio[c] < 1.3) else '', '🔗' if c in ins else '', '🪞' if bx(mir(c)) in listed else ''] if x)
        return f'<span class=c><b>{c}</b> {t}<i>{ratio[c]:.1f}x</i></span>'
    order = sorted(listed, key=lambda c: (-(c in watch[st]), -ratio[c]))
    mirs = sorted({bx(mir(c)) for c in listed if c in watch[st]} - listed)
    gdbl, _ = since(L, isdbl); gtrip, _ = since(L, lambda n: len(set(n)) == 1)
    stars = ''
    if gdbl is not None and gdbl >= 1.3 * 3.7: stars += '<span class=star>★ DOUBLE</span>'
    if gtrip is not None and gtrip >= 1.3 * 100: stars += '<span class=star>★ TRIP</span>'
    rowsout[st] = dict(stars=stars, d=''.join(chipn(c) for c in order), m=' '.join(f'<span class=c><b>{m}</b> <i>←{bx(mir(m))}</i></span>' for m in mirs))
insl = ' · '.join(f'{nm(st)} {n} → <b>{s}</b> (mirror {mir(s)})' for st in sorted(p4y, key=str.lower) for n, s in p4y[st])
wl_pairs = ['255', '077', '229', '004', '233', '366', '334', '005', '011']
def wgap(n):
    g, _ = since(P3ALL, lambda m, n=n: bx(m) in (bx(n), bx(mir(n)))); return g
wl = sorted(((wgap(n), n) for n in wl_pairs), reverse=True)
toph = (f"<div class=pk><h3>📌 Pairs for {labl(TODAY)}</h3><div class=dd><b>📅 Date Digit · {lab(TODAY)}:</b> {DDMATH} → <b>date digit {DD} · mirror {DM}</b></div>"
        f"<div class=lab>❗ Didn't play yesterday ({lab(LAST)}, all states)</div><div>" + (' · '.join(f"{'🔥' * f} <b>{p}</b> / {m}: {g}" + (f' ({t})' if t else '') for p, g, f, m, t in didnt_rows[:6]) or 'every pair played') + "</div>"
        f"<div><b>Overdue:</b> " + ' · '.join(f"{'🔥' * f} {p} / {m}: {g}" for p, g, f, m in over_rows) + "</div>"
        f"<div><b>Doubles getting close:</b> " + ' · '.join(f'{p} ({pg[p]})' for p in close) + "</div>"
        f"<div><b>Came only once yesterday:</b> {' · '.join(once) or '—'} &nbsp;|&nbsp; <b>Came only twice:</b> {' · '.join(twice) or '—'}</div>"
        f"<div><b>⭐ Top pairs for today:</b> {' · '.join(top)}</div></div>"
        f"<div class=gb><h3>🔗 P3 doubles found inside yesterday's Pick 4 ({lab(LAST)}) · {sum(len(v) for v in p4y.values())}</h3><p>Every 3 digits in original order from each Pick 4 winner. Shown with 🔗 in that state's row. A pattern inside a Pick 4 is draw history, not a Pick 3 win.</p><p>{insl}</p></div>"
        f"<div class=gb><h3>⭐ Your watch</h3><p>" + ' · '.join(f"{n} / {mir(n)} — {fmtn(g)}" for g, n in wl) + "</p>"
        "<p><b>Your 30-number list (all kept):</b> 008 030 060 090 112 121 225 242 255 266 337 339 344 353 366 373 424 448 599 636 664 696 737 771 799 855 881 955 959 977.</p></div>")
legend = ("States A–Z · number + flames · 🔥 = gone longer than its usual gap in that state (🔥 1.3× · 🔥🔥 1.5× · 🔥🔥🔥 2× · 🔥🔥🔥🔥 2.5× · 🔥🔥🔥🔥🔥 3×+) · "
          "🎯 = on the app's Pick 3 doubles watch, still open · 📋 = kept from the " + (lab(PREVD) if PREVD else 'earlier') + " list (not played since in that state) · 🔗 = found inside yesterday's Pick 4 in that state · "
          "🪞 = its +5 mirror is also listed · Mirrors (related only · not watched) = the +5 mirror of a 🎯 number (← which one) · small = times its usual gap · "
          "★ DOUBLE = state gone 1.3×+ its usual gap for any double · ★ TRIP = same for any triple · "
          f"draws through {lab(LAST)} night · Draw history, past results. It doesn't change the chance. 18+ · 1-800-MY-RESET")
MDL = dict(asof=f"{labl(TODAY)}, {tod.year} · results through {lab(LAST)} night (Central)", top=toph, rows=rowsout, legend=legend, date=TODAY)
json.dump(MDL, open(os.path.join(OUT, 'mdl-data.json'), 'w'), ensure_ascii=False)
print('today', TODAY, 'last', LAST, 'dd', DD, DM, 'states', len(rowsout), 'didnt', didnt[:6], 'top', top)
print('\n'.join(notes)); print('came', len(came), 'setoff', len(so))
