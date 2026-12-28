import json,sys,datetime as dt
from collections import defaultdict
src,dst=sys.argv[1],sys.argv[2]
H=json.load(open(src))
def dec(x,k):
  p=[int(a) for a in x['dd'].split(',')];a=0;L=[]
  for i,v in enumerate(p): a+=v;L.append((a,x['v'][i*k:(i+1)*k]))
  return L
def enc(L):
  out=[];prev=0
  for i,(d,n) in enumerate(L): out.append(d if i==0 else d-prev);prev=d
  return {'dd':','.join(map(str,out)),'v':''.join(n for _,n in L)}
removed=0
for g in [x for x in ('3','4') if x in H.get('Iowa',{}).get('g',{}) and x in H.get('Indiana',{}).get('g',{})]:
  k=int(g);I=defaultdict(list);W=defaultdict(list)
  IL=dec(H['Indiana']['g'][g],k);WL=dec(H['Iowa']['g'][g],k)
  for d,n in IL: I[d].append(n)
  for d,n in WL: W[d].append(n)
  bad={d for d in W if d in I and W[d]==I[d]}
  keep=[(d,n) for d,n in WL if d not in bad]
  removed+=len(WL)-len(keep)
  extra={kk:vv for kk,vv in H['Iowa']['g'][g].items() if kk not in ('dd','v')}
  H['Iowa']['g'][g]=dict(enc(keep),**extra)
json.dump(H,open(dst,'w'),separators=(',',':'),ensure_ascii=False)
print('removed',removed)
