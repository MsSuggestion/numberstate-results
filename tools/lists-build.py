#!/usr/bin/env python3
"""Daily rebuild of two NumberState cards (owner, Dec 31, 2026: "rebuild states everyday"):
  1. Lists by State  -> state-lists-data.js (window.NS_LISTS)
  2. Reports · Most Due Trips -> the data part of todays-reports.js (TR_FAMS, TR_DATA trips/fam/bystate, TR_ASOF, date label)
Inputs : hist/history.json (results), an engine export json (watch items; '-' if none), pairs-today.js (window.NS_PAIRS),
         the live todays-reports.js, today's date YYYY-MM-DD (Central).
Numbers and states only. Source names are never written, only counts ("3 sources").
usage: lists-build.py <history.json> <export.json|-> <pairs-today.js> <todays-reports.js in> <outdir> <YYYY-MM-DD>"""
import json, sys, os, re, datetime as dt, html
from collections import defaultdict, Counter

HIST, EXP, PAIRS, TRIN, OUT, TODAY = sys.argv[1:7]
E = html.escape
E0 = dt.date(1970, 1, 1)
H = json.load(open(HIST))
X = json.load(open(EXP)) if EXP != '-' else None
pj = open(PAIRS).read(); P = json.loads(pj[pj.index('=') + 1:pj.rindex(';')])
CAN_SKIP = {'Germany'}
bx = lambda n: ''.join(sorted(n))
mir = lambda n: ''.join(str((int(c) + 5) % 10) for c in n)

def draws(st, g):
    x = H[st]['g'].get(g)
    if not x: return []
    d = 0; out = []; L = int(g); i = 0
    for k in x['dd'].split(','):
        if k == '': continue
        d += int(k); out.append((str(E0 + dt.timedelta(d)), x['v'][i * L:(i + 1) * L])); i += 1
    return out

D3 = {st: draws(st, '3') for st in H if st not in CAN_SKIP}
D4 = {st: draws(st, '4') for st in H if st not in CAN_SKIP}
LAST = max(d for L in D4.values() for d, _ in L[-1:]) if D4 else TODAY
recent = lambda L: L and L[-1][0] >= str(dt.date.fromisoformat(LAST) - dt.timedelta(days=21))
ST3 = sorted(s for s, L in D3.items() if recent(L))
ST4 = sorted(s for s, L in D4.items() if recent(L))
lab = lambda d: dt.date.fromisoformat(d).strftime('%a %b ') + str(dt.date.fromisoformat(d).day)
TL = lab(LAST) + (' midday' if LAST >= TODAY else ' night')
THRU = f"draws through {TL}"

def since(L, test):
    for i in range(len(L) - 1, -1, -1):
        if test(L[i][1]): return len(L) - 1 - i
    return None

def fire(r):
    return '🔥🔥🔥🔥🔥' if r >= 5 else '🔥🔥🔥🔥' if r >= 4 else '🔥🔥🔥' if r >= 3 else '🔥🔥' if r >= 2 else '🔥' if r >= 1.3 else ''

# ---------------- watch items from the app's engine export ----------------
W = defaultdict(list)   # (cat, state) -> items
if X:
    for it in X.get('states', []):
        if it.get('state') in CAN_SKIP: continue
        W[(it['c'], it['state'])].append(it)

def chip(it, listed, fmt_n=None):
    n = it['n']; src = len(it.get('src') or []); r = float(it.get('due') or 0)
    trig = src >= 2
    m = ' 🪞' if bx(mir(n)) in listed and bx(mir(n)) != bx(n) else ''
    small = [f"{r:.2f}x"] + ([f"{src} sources"] if src else [])
    return f"<span class=it>{'🎯' if trig else ''}<b>{E(n)}</b> {fire(r)}{m}<small>{' · '.join(small)}</small></span>"

# owner (Dec 31): take out every number that already came — a watch number whose box came in that state in the last 7 days is off the list
CAME = defaultdict(set)
_cut = str(dt.date.fromisoformat(LAST) - dt.timedelta(days=7))
for _D in (D3, D4):
    for _st, _L in _D.items():
        for _d, _n in _L:
            if _d > _cut: CAME[_st].add(bx(_n))
def came_after(it):
    # owner (Dec 31): a watch number that came (any order) after its newest trigger is off
    d0 = (it.get('last') or {}).get('d')
    if not d0: return False
    L = D3.get(it['state']) if it.get('game') == 'Pick 3' or len(it['n']) == 3 else D4.get(it['state'])
    b = bx(it['n'])
    return any(d > d0 and bx(n) == b for d, n in (L or [])[-400:])
def pick(items, cap=20):
    items = [it for it in items if bx(it['n']) not in CAME.get(it.get('state'), set()) and not came_after(it)]
    keep = [it for it in items if len(it.get('src') or []) >= 2 or float(it.get('due') or 0) >= 1.3]
    keep.sort(key=lambda it: (-(len(it.get('src') or []) >= 2), -min(5, int(float(it.get('due') or 0))), -len(it.get('src') or []), -float(it.get('due') or 0), it['n']))
    seen, out = set(), []
    for it in keep:
        if bx(it['n']) in seen: continue
        seen.add(bx(it['n'])); out.append(it)
    return out[:cap]

def catrows(cats, states, star):
    rows = {}
    for st in states:
        items = pick([it for c in cats for it in W.get((c, st), [])])
        if not items: continue
        listed = {bx(it['n']) for it in items}
        stars = [s for s, f in star if any(f(it) for it in items)]
        rows[st] = dict(stars=stars, h="<div class=main>" + ' '.join(chip(it, listed) for it in items) + "</div>")
    return rows

hot = lambda it: len(it.get('src') or []) >= 2 and float(it.get('due') or 0) >= 2
reports = []
reports.append(dict(id='mdl', title='Pick 3 Doubles & Triples', rows=catrows(['D', 'C'], ST3, [('★ DOUBLE', lambda it: it['c'] == 'D' and hot(it)), ('★ TRIP', lambda it: it['c'] == 'C' and hot(it))]),
    leg=f"States A–Z · number + flames · 🔥 gone longer than its usual gap in that state (1.3× 🔥 · 2× 🔥🔥 · 3× 🔥🔥🔥 · 4× 🔥🔥🔥🔥 · 5×+ 🔥🔥🔥🔥🔥) · 🎯 triggered: 2+ sources agree, still open · 🪞 mirror also listed · small = times its usual wait · {THRU}"))

# overdue now: Pick 3 pairs per state (gap ÷ usual) + the most overdue Pick 3 watch numbers
PAIRS_ALL = [f'{a}{b}' for a in range(10) for b in range(a, 10)]
def haspair(n, p):
    c = Counter(n); a, b = p[0], p[1]
    return c[a] >= 2 if a == b else (c[a] >= 1 and c[b] >= 1)
USUALP = lambda p: 1 / 0.028 if p[0] == p[1] else 1 / 0.054
od = {}
for st in ST3:
    L = D3[st]; pr = []
    for p in PAIRS_ALL:
        g = since(L, lambda n, p=p: haspair(n, p))
        if g is None: continue
        pr.append((g / USUALP(p), g, p))
    pr.sort(reverse=True); top = [x for x in pr if x[0] >= 1.3][:6]
    nums = sorted([it for c in ('D', 'C') for it in W.get((c, st), [])], key=lambda it: -float(it.get('due') or 0))
    seen, nn = set(), []
    for it in nums:
        if bx(it['n']) in seen or float(it.get('due') or 0) < 1.3 or bx(it['n']) in CAME.get(st, set()): continue
        seen.add(bx(it['n'])); nn.append(it)
        if len(nn) == 6: break
    if not top and not nn: continue
    h = "<div class=main>"
    if top:
        h += "<span class=it><span class=tag>Pick 3 pairs</span></span>" + ' '.join(f"<span class=it><b>{p}</b> {fire(r)}<small>{r:.1f}x · {g:,} draws · 🪞{bx(mir(p))}</small></span>" for r, g, p in top)
    if nn:
        h += " <span class=it><span class=tag>Pick 3</span></span>" + ' '.join(f"<span class=it>{'🎯' if len(it.get('src') or []) >= 2 else ''}<b>{E(it['n'])}</b> {fire(float(it['due']))}<small>{float(it['due']):.1f}x</small></span>" for it in nn)
    od[st] = dict(stars=[], h=h + "</div>")
reports.append(dict(id='od', title='🔥 Overdue now · pairs & numbers', rows=od,
    leg=f"{THRU} · top 6 in each row · Pairs = two digits together in one winning number (a double counts when the digit shows twice) · 🪞 = mirror pair · 🔥 = gap ÷ usual gap (🔥 1.3× · 🔥🔥 2× · 🔥🔥🔥 3× · 🔥🔥🔥🔥 4× · 🔥🔥🔥🔥🔥 5×+) · 🎯 = also triggered · a long gap does not make a number more likely"))
# owner (Dec 31): a pair missing in EVERY draw of a state (Morning / Midday / Evening / Night counted on their own)
_RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'daily-results.js')
SESS = defaultdict(lambda: defaultdict(list))
for _l in open(_RES, encoding='utf-8'):
    _p = _l.strip().split('|')
    if len(_p) == 5 and _p[2] == 'Pick 3' and _p[1] not in CAN_SKIP: SESS[_p[1]][_p[3]].append((_p[0], _p[4]))
_ORD = {'Morning': 0, 'Day': 1, 'Midday': 1, 'Evening': 2, 'Night': 3}
md = {}
for st, S in SESS.items():
    draws = sorted((d for d in S if len(S[d]) >= 20), key=lambda d: _ORD.get(d, 9))
    if len(draws) < 2: continue
    out = []
    for p in PAIRS_ALL:
        g = {}
        for d in draws:
            L = sorted(S[d]); k = since(L, lambda n, p=p: haspair(n, p)); g[d] = (len(L) if k is None else k, k is None)
        r = {d: g[d][0] / USUALP(p) for d in draws}
        if min(r.values()) >= 1.3: out.append((min(r.values()), p, g, r))
    out.sort(reverse=True)
    if not out: continue
    h = "<div class=main><span class=it><span class=tag>Missing in every draw · " + ' · '.join(draws) + "</span></span>" + ' '.join(
        f"<span class=it><b>{p}</b> {fire(mn)}<small>" + ' · '.join(f"{d} {g[d][0]}{'+' if g[d][1] else ''} ({r[d]:.1f}x)" for d in draws) + f" · 🪞{bx(mir(p))}</small></span>" for mn, p, g, r in out[:8]) + "</div>"
    md[st] = dict(stars=['★ MISSING EVERY DRAW'] if out and out[0][0] >= 2 else [], h=h)
reports.append(dict(id='md', title='Pairs missing in every draw', rows=md,
    leg=f"States with more than one Pick 3 draw · each draw (Morning, Midday/Day, Evening, Night) counted on its own · a pair shows only when it is gone 1.3× its usual gap or more in EVERY draw of that state · 🔥 = the smallest of those · + = not seen since the draw-by-draw records start (early October) · {THRU} · a long gap does not make a pair more likely"))
reports.append(dict(id='dd', title='Pick 4 Double-Doubles', rows=catrows(['B'], ST4, [('★ DD', hot)]),
    leg=f"States A–Z · each number = a double-double box (all 6 orders count) · 🎯 triggered: 2+ sources agree, still open · 🔥 gone longer than its usual gap in that state · 🪞 mirror also listed · {THRU}"))
reports.append(dict(id='t', title='Pick 4 Triples', rows=catrows(['A'], ST4, [('★ P4 TRIP', hot)]),
    leg=f"States A–Z · Pick 4 triples in box form (any order counts) · 🎯 triggered: 2+ sources agree, still open · 🔥 gone longer than its usual gap in that state · 🪞 mirror also listed · {THRU}"))
reports.append(dict(id='q', title='Pick 4 Quads', rows=catrows(['Q'], ST4, [('★ QUAD', lambda it: len(it.get('src') or []) >= 2)]),
    leg=f"States A–Z · quads on watch in each state · 🎯 triggered: 2+ sources agree, open until the quad comes · 🔥 gone longer than its usual gap (its usual wait is about 10,000 draws) · {THRU}"))

# pairs header (today's pairs card, same look as before)
td = dt.date.fromisoformat(TODAY); tlab = td.strftime('%A, %b ') + str(td.day)
dd = P.get('dd', {})
li = lambda rows: ''.join(f"<li>{'🔥' * int(r[2])} {r[0]}: {r[1]} · mirror {r[3]}{' (' + r[4] + ')' if len(r) > 4 and r[4] else ''}</li>" for r in rows)
pairs = ("<style>#slCard .it.n{display:inline-block!important;width:auto!important;margin:2px 8px 2px 0;white-space:nowrap}#slCard .n small{font-size:.75em;color:#6b5a7a;margin-left:3px}#slCard .n.dim{opacity:.7}#slCard .mr{font-size:.85em}</style>"
    f"<div class=pairs><h2>📌 Pairs for {E(tlab)} (Pick 3)</h2>"
    f"<p style='font-size:13px;background:#efe6ff;border:1px solid #b9a3e8;border-radius:8px;padding:6px 10px;color:#22152E'><b>📅 Date Digit · {td.strftime('%a')} {td.month}/{td.day}/{td.year}:</b> {E(dd.get('math', ''))} → last digit <b>{dd.get('digit', '')}</b> · mirror <b>{dd.get('mirror', '')}</b></p>"
    f"<p><b>⭐ Top pairs:</b> {' · '.join(P.get('top', []))}</p>"
    + (f"<p><b>❗ More to come (didn't come yesterday)</b></p><ul>{li(P.get('didnt', []))}</ul>" if P.get('didnt') else '')
    + (f"<p><b>🔥 Overdue</b></p><ul>{li(P.get('overdue', []))}</ul>" if P.get('overdue') else '')
    + (f"<p><b>{E(P.get('closeLabel', 'Doubles getting close'))}:</b> {' · '.join(f'{a} ({b})' for a, b in P.get('close', []))}</p>" if P.get('close') else '')
    + f"<p><b>📋 Came only once yesterday:</b> {' · '.join(P.get('once', []))}</p><p><b>📋 Came only twice:</b> {' · '.join(P.get('twice', []))}</p></div>")
asof = f"{td.strftime('%a %b ')}{td.day}, {td.year} · {THRU} · rebuilt every day"
NS_LISTS = dict(asof=asof, reports=reports, pairs=pairs)
os.makedirs(OUT, exist_ok=True)
open(os.path.join(OUT, 'state-lists-data.js'), 'w').write('window.NS_LISTS=' + json.dumps(NS_LISTS, ensure_ascii=False).replace('</', '<\\/') + ';\n')

# ---------------- Most Due Trips (family lateness, same method as before: draws since ÷ 277.78) ----------------
USUALF = 1 / 0.0036
fams = {f'{d}{d}{d}X': str(d) for d in range(10)}
famr = defaultdict(list)   # fam -> [(ratio, state, atleast)]
for st in ST4:
    L = D4[st]
    for f, D in fams.items():
        g = since(L, lambda n, D=D: n.count(D) == 3)
        atl = g is None
        if atl: g = len(L)
        famr[f].append((round(g / USUALF, 2), st, atl))
for f in famr: famr[f].sort(reverse=True)
def trig_nums(st, D):
    its = [it for it in W.get(('A', st), []) if it['n'].count(D) == 3 and bx(it['n']) not in CAME.get(st, set())]
    its.sort(key=lambda it: (-int(it.get('t') or 0), it['n']))
    return [[it['n'], int(it.get('t') or 0), False] for it in its[:3]]
TR_FAMS = {f: [[st, r, trig_nums(st, fams[f])] for r, st, a in famr[f][:6]] for f in sorted(famr)}
best = sorted(((famr[f][0][0], f, famr[f][0][1]) for f in famr), reverse=True)
s = open(TRIN).read()
def getc(name):
    i = s.index('const ' + name + '='); j = s.index('=', i) + 1
    dec = json.JSONDecoder(); v, end = dec.raw_decode(s, j); return i, end, v
i, j, D_old = getc('TR_DATA')
D_old['trips'] = [[f, st, r, fire5] for r, f, st in best[:8] for fire5 in [('🔥🔥🔥🔥🔥' if r >= 3 else '🔥🔥🔥🔥' if r >= 2.5 else '🔥🔥🔥' if r >= 2 else '🔥🔥' if r >= 1.5 else '🔥' if r >= 1.3 else '')]]
D_old['fam'] = {f: [[st, r] for r, st, a in famr[f][:5]] for f in sorted(famr)}
bys = []
for st in ST4:
    r, f, a = max(((r, f, a) for f in famr for r, s2, a in famr[f] if s2 == st), default=(0, '', False))
    fl = ' (at least)' if a else ('🔥🔥🔥🔥🔥' if r >= 3 else '🔥🔥🔥🔥' if r >= 2.5 else '🔥🔥🔥' if r >= 2 else '🔥🔥' if r >= 1.5 else '🔥' if r >= 1.3 else '')
    bys.append([st, f, r, fl])
D_old['bystate'] = bys
s = s[:i] + 'const TR_DATA=' + json.dumps(D_old, ensure_ascii=False) + s[j:]
i, j, _ = getc('TR_FAMS'); s = s[:i] + 'const TR_FAMS=' + json.dumps(TR_FAMS, ensure_ascii=False) + s[j:]
s = re.sub(r"const TR_ASOF='Flames and lateness: results through [^(']*\(Central\)", f"const TR_ASOF='Flames and lateness: results through {TL} (Central)", s)
s = re.sub(r"Reports · Most Due Trips · results through [A-Za-z]{3} [A-Za-z]{3} \d{1,2} night\$\{__old\('\d{4}-\d\d-\d\d'\)\}",
           f"Reports · Most Due Trips · results through {TL}${{__old('{TODAY}')}}", s)
s = re.sub(r"\(results through [A-Za-z]{3} \d{1,2}\)", f"(results through {dt.date.fromisoformat(LAST).strftime('%b ')}{dt.date.fromisoformat(LAST).day})", s)
s = s.replace("most overdue states (Dec 9) · which number (by triggers, Nov 8)", "most overdue states · which number (by triggers)")
s = re.sub(r"Every family · most overdue states \([^)]*\) · which number \(by triggers[^)]*\)", f"Every family · most overdue states ({TL}) · which number (by triggers, {TL})", s)
s = s.replace('<span class="tr-m">Nov 8:</span>', '<span class="tr-m">triggered:</span>').replace('not on the Nov 8 trigger list', 'no open trigger now')
s = s.replace('"which number (by triggers)": from the Nov 8 report', '"which number (by triggers)": open triggers now, numbers that came taken out')
open(os.path.join(OUT, 'todays-reports.js'), 'w').write(s)
print('Lists by State:', asof, '|', {r['id']: len(r['rows']) for r in reports}, '| export:', 'yes' if X else 'NO (no 🎯 marks)')
print('Most Due Trips top:', best[:5])
