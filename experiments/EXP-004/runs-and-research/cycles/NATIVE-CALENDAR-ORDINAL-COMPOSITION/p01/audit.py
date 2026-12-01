"""Independent proleptic-Gregorian count/weekday and ordinal enumerator."""
import json,sys
from pathlib import Path
from fixture import DEV,OLDTEST,RULES,BOUNDS,ONLY_MONTH
OFFSET=(0,3,2,5,0,3,5,1,4,6,2,4)
def monday0(y,m,d):
 n=y-(m<3); sun0=(n+n//4-n//100+n//400+OFFSET[m-1]+d)%7
 return (sun0+6)%7
def span(y,m):
 return (31,29 if y%4==0 and (y%100!=0 or y%400==0) else 28,31,30,31,30,31,31,30,31,30,31)[m-1]
def spec_days(y,m,r):
 w,days,pos=r;L=span(y,m)
 sol=[d for d in range(1,L+1) if (w is None or monday0(y,m,d) in w) and
                 (days is None or d in days or (d-(L+1)) in days)]
 if pos is None:return sol
 return [d for i,d in enumerate(sol) if (i+1) in pos or (i-len(sol)) in pos]
def boundary(entry):
 ident,spec,s,lo,hi,k=entry;s,lo,hi=map(tuple,(s,lo,hi))
 dates=[(y,m,d) for y in range(s[0],hi[0]+1) for m in range(1,13)
        if ident not in ONLY_MONTH or m==ONLY_MONTH[ident] for d in spec_days(y,m,spec)]
 dates=[t for t in dates if s<=t<=hi]
 if k is not None:
  assert dates and dates[0]==s and len(dates)>=k
  dates=dates[:k]
 return [f"{y:04d}-{m:02d}-{d:02d}" for y,m,d in dates if lo<=(y,m,d)<=hi]
def assess(data):
 total={}
 for r,request in zip(data["receipts"],DEV):
  assert r["request"]==request
  _,y,m,rule=request
  assert spec_days(y,m,rule)==r["response"]
 maps={k:[sum(2**(d-1) for d in spec_days(y,m,r)) for y in range(2000,2400) for m in range(1,13)]
           for k,r in RULES.items()}
 win={x[0]:boundary(x) for x in BOUNDS}
 old=[spec_days(y,m,rule) for _,y,m,rule in OLDTEST]
 for a,r in data["results"].items():
  by={}
  for k,reference in maps.items():
   z=r["cycle"][k];assert z is None or len(z)==4800
   by[k]=dict(matches=sum(x==y for x,y in zip(z,reference)) if z is not None else 0,
      refused=4800 if z is None else 0,empty=reference.count(0),
      wrong=sum(x!=y for x,y in zip(z,reference)) if z is not None else 0)
  w={k:dict(state="refused" if r["bounds"][k] is None else "exact" if r["bounds"][k]==v else "wrong",
            expected=v) for k,v in win.items()}
  total[a]=dict(cycle=by,boundaries=w,old=sum(x==y for x,y in zip(r["old"],old)))
 return total
if __name__=="__main__":print(json.dumps(assess(json.loads(Path(sys.argv[1]).read_bytes())),sort_keys=True,indent=2))
