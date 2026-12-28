#!/usr/bin/env python3
"""Owner alert check: finds Pick 4 draws (states + islands) whose box or mirror box is on tools/alert-watch.json,
not yet listed in tools/alert-log.txt. Prints NEW lines and appends them to the log. Read-only on results."""
import json,os
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(H)
W=json.load(open(os.path.join(H,'alert-watch.json')))
box=lambda n:''.join(sorted(n))
B={}
for w in W['watch']:
  B[box(w['box'])]=(w,'box');B[box(w['mirror'])]=(w,'mirror')
S=set((W.get('straights') or {}).get('list') or [])
log=os.path.join(H,'alert-log.txt');seen=set(open(log).read().split('\n')) if os.path.exists(log) else set()
new=[]
for f in ('daily-results.js','island-results.js'):
  for l in open(os.path.join(R,f),encoding='utf8'):
    p=l.strip().split('|')
    if len(p)!=5 or p[2]!=W['game'] or not (W['from']<=p[0]<=W['until']) or len(p[4])!=4: continue
    k=box(p[4]);key='|'.join(p)
    if p[4] in S and key not in seen:
      new.append(key);seen.add(key);extra=''
      if k in B:
        w,kind=B[k];extra=f" · also on the box list ({w['box'] if kind=='box' else 'mirror of '+w['box']}{', ⭐ star state' if p[1] in w['star'] else ''})"
      print(f"HIT {p[0]} {p[1]} {p[3]} {p[4]} = EXACT straight from the Sum 18 sheet{extra}");continue
    if k in B:
      w,kind=B[k];key='|'.join(p)
      if key in seen: continue
      new.append(key)
      star='⭐ star state' if p[1] in w['star'] else 'other state'
      print(f"HIT {p[0]} {p[1]} {p[3]} {p[4]} = {w['box'] if kind=='box' else w['mirror']+' (mirror of '+w['box']+')'} · {star}")
if new:
  open(log,'a').write('\n'.join(new)+'\n')
else: print('NONE')
