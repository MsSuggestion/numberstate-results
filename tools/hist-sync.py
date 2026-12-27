import json,re,datetime as dt,sys
import os
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')+'/'
H=json.load(open(sys.argv[1]))
ORD=['Earlybird','Morning','1pm','Day','Midday','Drivetime','4pm','Afternoon','Evening','7pm','Night','10pm','Late']
def okey(dr):
  m=re.match(r"(.*?)\s*(\d*)$",dr.strip());b=m.group(1).strip() or dr;n=int(m.group(2) or 0) if m.group(1).strip() else 0
  i=ORD.index(b) if b in ORD else 50
  return (i,n,dr)
rows={}
for f in ['daily-results.js','island-results.js']:
  for ln in open(R+f):
    p=ln.strip().split('|')
    if len(p)!=5 or not re.match(r'\d{4}-\d\d-\d\d$',p[0]): continue
    g=re.search(r'(\d)',p[2]); 
    if not g: continue
    rows.setdefault((p[1],g.group(1)),{}).setdefault(p[0],{})[p[3]]=p[4]
try:
  _p=open(R+'p5-results.js').read();_P=json.loads(_p.split('window.P5_ALL=')[1].rstrip().rstrip(';'))
  for _st,_L in _P.items():
    for _d,_dr,_n in _L: rows.setdefault((_st,'5'),{}).setdefault(_d,{})[_dr]=_n
except Exception as e: print('p5 skip',e)
E0=dt.date(1970,1,1);rep=[];add=0
for (st,g),days in rows.items():
  if st not in H or g not in H[st]['g']: continue
  x=H[st]['g'][g];p=[int(a) for a in x['dd'].split(',')];n=int(g)
  cum=[];a=0
  for v in p: a+=v;cum.append(a)
  last=cum[-1];k=sum(1 for c in cum if c==last);lastd=str(E0+dt.timedelta(last))
  newl=[]
  for d in sorted(days):
    if d<lastd: continue
    seq=[days[d][dr] for dr in sorted(days[d],key=okey)]
    if any(len(s)!=n for s in seq): continue
    if d==lastd:
      have=[x['v'][(len(cum)-k+i)*n:(len(cum)-k+i+1)*n] for i in range(k)]
      rest=list(seq)
      try:
        for h in have: rest.remove(h)
      except ValueError: rep.append(f'CHECK {st} P{g} {d}: app has {have}, results {seq}'); continue
      seq=rest
    for s in seq: newl.append((d,s))
  if not newl: continue
  prev=last
  for d,s in newl:
    dn=(dt.date.fromisoformat(d)-E0).days; p.append(dn-prev); prev=dn; x['v']+=s
  x['dd']=','.join(map(str,p)); add+=len(newl)
  rep.append(f'{st} P{g}: +{len(newl)} ({newl[0][0]}..{newl[-1][0]}, last {newl[-1][1]})')
json.dump(H,open(sys.argv[2],'w'),separators=(',',':'),ensure_ascii=False)
print(add);print('\n'.join(sorted(rep)))
