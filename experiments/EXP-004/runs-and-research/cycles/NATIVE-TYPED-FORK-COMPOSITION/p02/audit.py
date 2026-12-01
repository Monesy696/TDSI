import json,sys
from pathlib import Path
from fixture import FORMAT,OLD_DIR,OLD_PLANE,held,native,stamp,CAP
def score(outputs,true):
 assert len(outputs)==len(true)
 return dict(exact=sum(a==b for a,b in zip(outputs,true)),wrong=sum(a is not None and a!=b for a,b in zip(outputs,true)),
             refused=sum(a is None for a in outputs))
def answer(i,d,p,f):
 out=[]
 for w,h,z in held(i,f):
  cmd=f"transpose={d}" if f=="gray" else f"extractplanes={p},transpose={d}"
  r,b,err=native(z,f,w,h,cmd); assert not r and err is None
  shape={"gray": [h,w],"yuv444p":[h,w],"yuv420p":[h//2,w//2],"yuv422p":[h,w//2]}[f]
  assert len(b)==shape[0]*shape[1]
  out.append(dict(shape=shape,sha=stamp(b),length=len(b)))
 return out
def audit(snapshot):
 assert snapshot["cap"]==CAP and snapshot["old_bytes"]==288
 result={}
 for key,x in snapshot["worlds"].items():
  i,drift=map(int,key)
  f=x["format"];assert f==FORMAT[i]
  p=OLD_PLANE[i];c=({"u":"v","v":"u"}[p] if drift else p);d=OLD_DIR[i]
  old,rot,new=answer(i,d,p,"yuv444p"),answer(i,d,p,"gray"),answer(i,d,c,f)
  native_receipts={}
  menus={}
  for name,q in x["menu"].items():
   a=bytes.fromhex(q["raw"]);w,h=q["shape"];u,v=[],[]
   for k,z in (("u",u),("v",v)):
    rc,raw,err=native(a,f,w,h,f"extractplanes={k}");assert not rc and err is None
    assert len(a)+len(raw)==q["quote"]
    z.extend(raw)
   native_receipts[name]=bytes(u if c=="u" else v).hex()
   menus[name]=dict(equal=u==v,price=q["quote"])
  vals={}
  for name,t in x["arms"].items():
   total=288;paid=0
   for e in t["evidence"]:
    n=e["name"];q=e["quote"];assert q==x["menu"][n]["quote"]
    if e["denied"]:
     assert total+q>CAP and e["reply"] is None and e["new_bytes"]==0
    else:
     assert total+q<=CAP and e["new_bytes"]==q and e["reply"]==native_receipts[n]
     total+=q;paid+=1
    assert e["total"]==total
   assert t["total"]==total and paid==t["native_queries"] and t["unknown_port"] is None
   vals[name]=dict(total=total,current_bytes=total-288,paid=paid,decisions=[(e["name"],e["denied"]) for e in t["evidence"]],
                   gray=score(t["old_rot"],rot),old=score(t["old_comp"],old),new=score(t["new"],new))
  result[key]=dict(arms=vals,native_inputs=menus)
 return result
if __name__=="__main__":print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_bytes())),sort_keys=True,indent=2))
