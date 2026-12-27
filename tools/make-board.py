#!/usr/bin/env python3
"""Dec 27 2026 (owner: "a board like Lottery Post that says daily winning numbers, for each app"):
builds winning-board.js — the last 7 days of every state's and island's Pick 3 / Pick 4 / Pick 5 winning numbers
(from daily-results.js, island-results.js, p5-results.js) plus the card that shows them. One file, same in every app.
usage: python3 tools/make-board.py out/winning-board.js"""
import json, re, os, sys, collections, datetime as dt
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
ORD = ['Earlybird','Morning','1pm','Day','Midday','Drivetime','4pm','Afternoon','Evening','7pm','Night','10pm','Late']
def okey(dr):
    m = re.match(r'(.*?)\s*(\d*)$', dr.strip()); b = m.group(1).strip() or dr; n = int(m.group(2) or 0) if m.group(1).strip() else 0
    return (ORD.index(b) if b in ORD else 50, n, dr)
rows = []
for f in ['daily-results.js', 'island-results.js']:
    for l in open(os.path.join(ROOT, f), encoding='utf-8'):
        p = l.strip().split('|')
        if len(p) == 5 and re.match(r'\d{4}-\d\d-\d\d$', p[0]) and re.fullmatch(r'\d{3,5}', p[4]) and p[2] in ('Pick 3', 'Pick 4', 'Pick 5'): rows.append(p)
P5 = json.loads(open(os.path.join(ROOT, 'p5-results.js'), encoding='utf-8').read().split('window.P5_ALL=')[1].rstrip().rstrip(';'))
for st, L in P5.items():
    for d, dr, n in L: rows.append([d, st, 'Pick 5', dr, n])
days = sorted({r[0] for r in rows})[-7:]
data = []
for d in reversed(days):
    by = collections.defaultdict(lambda: {'3': {}, '4': {}, '5': {}})
    for r in rows:
        if r[0] == d: by[r[1]][r[2][-1]][r[3]] = r[4]
    data.append({'d': d, 's': {st: {g: sorted(v.items(), key=lambda kv: okey(kv[0])) for g, v in x.items() if v} for st, x in sorted(by.items())}})
JS = r"""/* Daily Draw Board (Dec 27, owner): every state's winning numbers already drawn, like a results board. Built from the NumberState results file. */
window.NS_BOARD=__DATA__;
(()=>{const B=window.NS_BOARD;if(!B||!B.length)return;
const CSS=`#wbCard{margin:0 0 16px;border:2px solid #d4a72c;border-radius:16px;background:#1c0f2e;color:#fff;overflow:hidden;font-family:inherit}
#wbCard>summary{cursor:pointer;padding:14px 16px;font-weight:900;font-size:1.15rem;color:#ffd166;min-height:44px}
#wbCard .wb-b{padding:0 14px 14px}#wbCard .wb-bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin:0 0 10px}
#wbCard select,#wbCard input{min-height:40px;border-radius:10px;border:1px solid #7a4bb8;background:#120822;color:#fff;padding:0 10px;font-weight:700}
#wbCard .wb-w{overflow-x:auto}#wbCard table{width:100%;border-collapse:collapse;font-size:.95rem}
#wbCard th{background:#3b1c5a;color:#ffd166;text-align:left;padding:8px;position:sticky;top:0}#wbCard td{padding:7px 8px;border-top:1px solid #3a2752;vertical-align:top}
#wbCard td:first-child{font-weight:800;white-space:nowrap}#wbCard .n{display:inline-block;font-weight:900;letter-spacing:.1em;margin:0 10px 2px 0;white-space:nowrap}
#wbCard .n small{display:block;font-size:.68rem;letter-spacing:0;color:#bba6d6;font-weight:700}#wbCard .nd{color:#6f5a8a}
#wbCard .wb-f{font-size:.78rem;color:#bba6d6;margin-top:10px}`;
const fmt=d=>new Date(d+'T12:00:00Z').toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric',year:'numeric',timeZone:'UTC'});
let cur=0,q='';
function draw(c){const day=B[cur],s=day.s,keys=Object.keys(s).filter(k=>!q||k.toLowerCase().includes(q));
 const cell=a=>a&&a.length?a.map(([dr,n])=>`<span class="n">${n}<small>${dr}</small></span>`).join(''):'<span class="nd">—</span>';
 c.querySelector('.wb-w').innerHTML=`<table><thead><tr><th>State</th><th>Pick 3</th><th>Pick 4</th><th>Pick 5</th></tr></thead><tbody>${keys.map(k=>`<tr><td>${k}</td><td>${cell(s[k]['3'])}</td><td>${cell(s[k]['4'])}</td><td>${cell(s[k]['5'])}</td></tr>`).join('')}</tbody></table>`;
 c.querySelector('.wb-n').textContent=`${keys.length} states and islands`}
function mount(){if(document.getElementById('wbCard'))return true;const a=document.getElementById('ttBar')||document.querySelector('header');if(!a||!document.body)return false;
 const st=document.createElement('style');st.textContent=CSS;document.head.append(st);
 const c=document.createElement('details');c.id='wbCard';c.open=true;
 c.innerHTML=`<summary>📋 Daily Draw Board · winning numbers already drawn</summary><div class="wb-b"><div class="wb-bar"><select aria-label="Day">${B.map((d,i)=>`<option value="${i}">${fmt(d.d)}</option>`).join('')}</select><input type="search" placeholder="Find a state" aria-label="Find a state"><span class="wb-n"></span></div><div class="wb-w"></div><p class="wb-f">Draw history, past results. This shows past results; it doesn't change the chance. 18+ · 1-800-MY-RESET (1-800-697-3738)</p></div>`;
 a.after(c);c.querySelector('select').onchange=e=>{cur=+e.target.value;draw(c)};c.querySelector('input').oninput=e=>{q=e.target.value.toLowerCase();draw(c)};draw(c);return true}
if(!mount()){let n=0;const t=setInterval(()=>{if(mount()||++n>40)clearInterval(t)},400)}
})();
"""
open(sys.argv[1], 'w', encoding='utf-8').write(JS.replace('__DATA__', json.dumps(data, ensure_ascii=False, separators=(',', ':'))))
print('board days', [x['d'] for x in data], 'states on latest', len(data[0]['s']))
