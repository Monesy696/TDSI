from datetime import date
from fixture import RULES,ARMS,ONLY_MONTH,BOUNDS,DEV,OLDTEST,months,index,wire
from native import native,leaf
from model import fit,combine,solve
def mask(s):return sum(1<<(d-1) for d in s)
def cycle(spec,method,f):
 mm=list(months(index(2000,1),index(2400,1)))
 if method=="ordinary-native":
  state={}
  for d in native(spec,[1999,1,1],[2399,12,31]):
   state.setdefault((d.year,d.month),[]).append(d.day)
  return [mask(state.get(z,[])) for z in mm]
 if method=="no-composition":return None
 return [mask(combine(f,y,m,spec,method)) for y,m in mm]
def bounded(name,spec,start,lo,hi,N,method,f):
 if method=="no-composition":return None
 select_month=ONLY_MONTH.get(name);s,l,h=map(lambda x:date(*x),(start,lo,hi))
 if method=="ordinary-native":
  rd=native(spec,start,hi if N is None else None,N,select_month)
  return [x.date().isoformat() for x in rd if l<=x.date()<=h]
 out=[];eligible=0
 # Cap is externally scored; count before the independent output view selection.
 for y,m in months(index(s.year,s.month),index(h.year,h.month)+1):
  if select_month and m!=select_month:continue
  q=combine(f,y,m,spec,method,(l,h))
  for day in q:
   dt=date(y,m,day)
   if dt<s or dt>h: continue
   if N is not None and eligible>=N:return out
   eligible+=1
   if l<=dt<=h:out.append(dt.isoformat())
  if N is not None and method=="count-empty" and not q:
   eligible+=1
  if N is not None and eligible>=N:return out
 return out
def run():
 rec=[dict(request=v,response=leaf(v[1],v[2],v[3])) for v in DEV]
 f=fit(rec)
 results={}
 for a in ARMS:
  results[a]=dict(cycle={key:cycle(rule,a,f) for key,rule in RULES.items()},
    bounds={x[0]:bounded(*x,a,f) for x in BOUNDS},
    old=[solve(role,y,m,rule,f[role]) for role,y,m,rule in OLDTEST])
 return dict(receipts=rec,learned=f,native_observations=len(rec),serialized_receipt_bytes=sum(len(wire(t)) for t in rec),
             results=results)
if __name__=="__main__":print(wire(run()).decode())
