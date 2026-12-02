from calendar import monthrange
from datetime import date
def signed_days(d,L,mode):
 if d is None:return set(range(1,L+1))
 x={v if v>0 else L+v+(0 if mode=="off" else 1) for v in d}
 if mode=="clamp":x={max(1,min(v,L)) for v in x}
 return {v for v in x if 1<=v<=L}
def weekday(w,y,m,L,shift):
 return {d for d in range(1,L+1) if w is None or (date(y,m,d).weekday()+shift)%7 in w}
def pick(B,p,ord_):
 if p is None:return sorted(B)
 s=sorted(B); n=len(s)
 idx=[(a-1 if a>0 else n+a) if ord_=="signed" else abs(a)-1 if ord_=="absolute" else (a if a>=0 else n+a) for a in p]
 return sorted({s[i] for i in idx if 0<=i<n})
def solve(role,y,m,rule,arg):
 W,D,P=rule;L=monthrange(y,m)[1]
 if role=="weekday":return sorted(weekday(W,y,m,L,arg))
 if role=="signed-day":return sorted(signed_days(D,L,arg))
 if role=="ordinal":return pick(signed_days(D,L,"signed"),P,arg)
 raise ValueError(role)
def fit(receipts):
 forms={"weekday":(0,1,6),"signed-day":("signed","off","clamp"),"ordinal":("signed","absolute","zero")}
 result={}
 for q in receipts:
  role,y,m,spec=q["request"]
  k=[a for a in forms[role] if solve(role,y,m,spec,a)==q["response"]]
  assert len(k)==1
  result[role]=k[0]
 assert set(result)==set(forms)
 return result
def combine(f,y,m,rule,method="learned-typed",view=None):
 w,d,p=rule;L=monthrange(y,m)[1]
 ok=signed_days(d,L,f["signed-day"])&weekday(w,y,m,L,f["weekday"])
 if view is not None and method=="clip-before-position":
  lo,hi=view;ok={k for k in ok if lo<=date(y,m,k)<=hi}
 if method=="position-before-filters":
  return sorted(set(pick(range(1,L+1),p,f["ordinal"]))&ok)
 return pick(ok,p,f["ordinal"])
