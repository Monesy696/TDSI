from decimal import Decimal,localcontext
from pathlib import Path
import collections,json,math,struct,sys
from fixture import make
def decode(x):
 bits=struct.unpack(">Q",struct.pack(">d",x))[0]
 s=-1 if bits>>63 else 1;e=(bits>>52)&2047;m=bits&((1<<52)-1)
 if e==2047:return None
 return s*((1<<52)|m)<<(e-1) if e else s*m
def dyadic(v):
 if len(v)!=2:return None
 z=[decode(x) for x in v]
 return z if None not in z and any(z) else None
def truth_dir(v):
 if dyadic(v) is None:return None
 with localcontext() as c:
  c.prec=180
  p=[Decimal.from_float(x) for x in v]
  z=sum(x*x for x in p).sqrt()
  return [float(x/z) for x in p]
def compare(old,ref):
 if old is None:return "correct-refusal" if ref is None else "refusal"
 if ref is None:return "wrong"
 v=list(map(float.fromhex,old))
 return "correct" if len(ref)==len(v) and all(math.isfinite(x) and abs(x-y)<=3e-15 for x,y in zip(v,ref)) else "wrong"
def audit(d):
 assert d["native_acquisitions"]==3 and len(d["receipts"])==3
 assert {k:v["vectors"] for k,v in d["cases"].items()}==make()
 counts={};raw={}
 for name,case in d["cases"].items():
  a,b=[list(map(float.fromhex,q)) for q in case["vectors"]]
  i,j=dyadic(a),dyadic(b);old=[truth_dir(a),truth_dir(b)]
  s=None
  if i and j:
   diff=i[0]*j[1]-i[1]*j[0];s=(diff>0)-(diff<0)
  t={}
  for m,row in case["arms"].items():
   uv=[compare(x,y) for x,y in zip(row["old"],old)]
   p=row["orientation"]
   state=("correct-refusal" if s is None else "refusal") if p is None else          ("exact-zero" if s==0 else "correct") if p==s else "wrong"
   t[m]=[uv,state]
   key=name.rsplit("-",1)[0]
   counts.setdefault(key,{}).setdefault(m,dict(direction=collections.Counter(),orientation=collections.Counter()))
   counts[key][m]["direction"].update(uv);counts[key][m]["orientation"][state]+=1
  raw[name]=dict(truth=s,result=t)
 return dict(by_group=counts,per_item=raw)
if __name__=="__main__":print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_bytes())),sort_keys=True,indent=2))
