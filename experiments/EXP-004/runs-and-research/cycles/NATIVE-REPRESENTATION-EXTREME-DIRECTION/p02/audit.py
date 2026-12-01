from pathlib import Path
from decimal import Decimal,localcontext
from fractions import Fraction
import json,sys
from corpus import CAP,corpus,refs
def score(source,out,qs):
 if out is None:return (False,0,0)
 a,b=source
 x,y=map(Fraction,source)
 desired=[]
 for z,w in qs:
  f=x*Fraction(w)-y*Fraction(z);desired.append((f>0)-(f<0))
 assert len(out["direction"])==2 and len(out["sign"])==3
 with localcontext() as ctx:
  ctx.prec=180;p=[Decimal.from_float(z) for z in source];n=sum(t*t for t in p).sqrt()
  ok=all(abs(float.fromhex(t)-float(j/n))<=3e-15 for t,j in zip(out["direction"],p))
 return ok,sum(i==j for i,j in zip(out["sign"],desired)),sum(i!=j for i,j in zip(out["sign"],desired))
def calc(raw):
 assert raw["cap"]==CAP
 report={}
 for d,w in raw["worlds"].items():
  p={}
  sources=corpus(int(d));assert w["sources"]==[[x.hex() for x in v] for v in sources]
  for mode,a in w["arms"].items():
   size=len(bytes.fromhex(a["data"]))
   assert size==a["written"]==a["read_current"]==a["read_scope_test"]<=CAP and a["bad_scope"] is None
   assert [e["accepted"] for e in a["events"]]==[e["proposed"]<=CAP for e in a["events"]]
   ok=wrong=exact=wrong_sign=ref=0
   for j,v in enumerate(sources):
    r=a["result"][str(j)]
    assert (r is not None)==a["events"][j]["accepted"]
    c,e,b=score(v,r,refs(j));ok+=c;wrong+=r is not None and not c;ref+=r is None;exact+=e;wrong_sign+=b
   p[mode]=dict(checkpoint_bytes=size,objects=a["objects"],correct_old=ok,wrong_old=wrong,refused_records=ref,
     exact_sign=exact,wrong_sign=wrong_sign,peak_encoded_record=max(e["payload_bytes"] for e in a["events"]),
     biggest_source_ray_bits=max(e["pivot_bits"] for e in a["events"]))
  report[d]=p
 return report
if __name__=="__main__":print(json.dumps(calc(json.loads(Path(sys.argv[1]).read_bytes())),indent=2,sort_keys=True))
