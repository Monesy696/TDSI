from fractions import Fraction
from fixture import prior,native,generated,planes,rotate,wire,stamp,chroma,FORMAT,OLD_PLANE,frames,held,CAP
from fit_node import fit
ARMS=("active-transfer","ordinary-exact","cheap-first","cheap-first-assume-old","save-only")
def r_len(packet):
 return sum(len(bytes.fromhex(packet[k])) for k in ("source","reply"))
def execute(i,fmt,arm,origin,oracle):
 felt=[fit(x) for x in origin]
 d,oldp=[x["identified"] for x in felt]
 assert d and oldp in ("u","v")
 total=sum(map(r_len,origin));assert total==288
 paid=0; ledger=[]; models=["u","v"]; offers=frames(i,fmt); pred={}
 for name,f in offers.items():
  w,h=f["shape"]
  opts={c:planes(f["raw"],fmt,w,h)[c][1] for c in models}
  if arm=="active-transfer":
   cw,ch=chroma(fmt,w,h)
   opts={c:rotate(a,cw,ch,d) for c,a in opts.items()}
  pred[name]=len(set(opts.values()))
 order=sorted(offers,key=lambda k:(-Fraction(pred[k]-1,offers[k]["quote"]),k)) if arm in ("active-transfer","ordinary-exact") else ["neutral","split"]
 if arm=="save-only":order=[]
 for k in order:
  f=offers[k];q=f["quote"];denied=total+q>CAP
  if denied:
   ledger.append(dict(name=k,quote=q,new_bytes=0,total=total,denied=True,reply=None));continue
  w,h=f["shape"];answer=oracle(f["raw"],w,h)
  assert len(f["raw"])+len(answer)==q
  total+=q;paid+=1
  ledger.append(dict(name=k,quote=q,new_bytes=q,total=total,denied=False,reply=answer.hex()))
  models=[c for c in models if planes(f["raw"],fmt,w,h)[c][1]==answer]
  if len(models)==1:break
 p=models[0] if len(models)==1 else oldp if arm=="cheap-first-assume-old" else None
 def perform(kind,c):
  results=[]
  for w,h,raw in held(i,kind):
   if c is None:
    results.append(None);continue
   if kind=="gray":cw,ch,z=w,h,raw
   else:(cw,ch),z=planes(raw,kind,w,h)[c]
   results.append(dict(shape=[ch,cw],sha=stamp(rotate(z,cw,ch,d)),length=cw*ch))
  return results
 return dict(evidence=ledger,candidate_count=len(models),fit=p,total=total,native_queries=paid,
             selection_partitions=pred,old_rot=perform("gray","fixed"),old_comp=perform("yuv444p",oldp),
             new=perform(fmt,p),unknown_port=None)
def run():
 start=prior();both={}
 for i,fmt in enumerate(FORMAT):
  for change in (0,1):
   truth=OLD_PLANE[i] if not change else ("v" if i==0 else "u")
   def authority(a,w,h):
    code,b,err=native(a,fmt,w,h,f"extractplanes={truth}");assert not code and err is None
    return b
   k=f"{i}{change}"
   both[k]=dict(format=fmt,arms={m:execute(i,fmt,m,start[str(i)],authority) for m in ARMS},
        menu={k:dict(v,raw=v["raw"].hex()) for k,v in frames(i,fmt).items()})
 return dict(worlds=both,old_bytes=288,cap=CAP)
if __name__=="__main__":print(wire(run()).decode())
