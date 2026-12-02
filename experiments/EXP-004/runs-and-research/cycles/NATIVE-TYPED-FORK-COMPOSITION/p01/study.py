import json,subprocess,sys
from pathlib import Path
from operations import planes,rotate,wire,stamp,generated,chroma
from native import native
from fit_node import fit
ARMS=["fork-typed","central-native","no-fusion","native-untyped","unsafe-reuse"]
WORLDS=[("clock","u","yuv422p"),("cclock","v","yuv420p")]
SHAPES=[(8,6),(12,8),(10,14),(14,10)]
CAP=3
def acquire(i,d,c,target):
 acquired={}
 defs=[("rotation","rot-v0","gray",f"transpose={d}"),("plane","local-v0","yuv444p",f"extractplanes={c}"),
       ("plane","local-v1",target,f"extractplanes={c}")]
 for j,(role,port,p,filters) in enumerate(defs):
  assert len(acquired)<CAP
  a=generated(p,8,6,200+i*20+j)
  code,b,err=native(a,p,8,6,filters);assert not code and b and err is None
  acquired[port]=dict(role=role,port=port,pixel_format=p,shape=[8,6],source=a.hex(),reply=b.hex())
 return acquired
def worker(q):
 raw=wire(q)
 p=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).with_name("fit_node.py"))],
                  input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=10)
 assert not p.stderr
 return json.loads(p.stdout),[len(raw),len(p.stdout)]
def signatures(raw,dim,code,reason):
 return dict(hash=stamp(raw) if not code else None,shape=list(dim) if not code else None,
             bytes=len(raw),code=code,reason=reason)
def arm(i,mode,target,packets):
 comm=[]; active={}; tomb=set(); deliveries=[]; fitted={}
 permits={k:stamp(wire(q)) for k,q in packets.items()}
 def add(port,q):
  key=stamp(wire(q))
  ok=q["port"]==port and key==permits[port] and key not in tomb
  if ok:
   if port not in fitted:
    if mode=="central-native":fitted[port]=fit(q)
    else:
     fitted[port],counts=worker(q);comm.append(dict(port=port,request_reply_bytes=counts))
   active[port]=fitted[port]["identified"]
  deliveries.append(dict(delivery=port,packet_port=q["port"],accepted=ok))
 def invoke(shape,fmt,seed,stage):
  w,h=shape;a=generated(fmt,w,h,seed)
  rp="local-v0" if fmt=="yuv444p" else "local-v1"
  admitted=active.get(rp)
  if mode=="unsafe-reuse":admitted=active.get("local-v0")
  if not admitted or not active.get("rot-v0") or mode=="no-fusion":
   return None
  d=active["rot-v0"];c=admitted;cw,ch=chroma(fmt,w,h) if c!="y" else (w,h)
  if mode in ("central-native","native-untyped"):
   fil=f"extractplanes={c},transpose={d}" if mode=="central-native" else f"transpose={d},extractplanes={c}"
   code,b,err=native(a,fmt,w,h,fil)
   return signatures(b,(ch,cw),code,err)
  _,b=planes(a,fmt,w,h)[c]
  return signatures(rotate(b,cw,ch,d),(ch,cw),0,None)
 def score(p,stage):
  return [invoke(s,p,i*1000+2000+idx,stage) for idx,s in enumerate(SHAPES)]
 def old():
  # Independently retain an original leaf capability even in the no-merge control.
  rows=[];d=active["rot-v0"]
  for j,(w,h) in enumerate(SHAPES):
   a=generated("gray",w,h,2300+i*1000+j)
   rows.append(signatures(rotate(a,w,h,d),(h,w),0,None))
  return rows
 add("rot-v0",packets["rot-v0"]);add("local-v0",packets["local-v0"])
 stage={};old_stage={}
 for name,pending in (("initial",None),("stale",0),("admitted",1),("revoked",2),("replay",3)):
  if pending==0:add("local-v1",packets["local-v0"])
  if pending==1:add("local-v1",packets["local-v1"])
  if pending==2:
   tomb.add(permits["local-v1"]);active.pop("local-v1")
  if pending==3:add("local-v1",packets["local-v1"])
  old_stage[name]=old()
  stage[name]=dict(current=None if name=="initial" else score(target,name),
                   original_geometry=score("yuv444p",name))
 qbytes=sum(len(bytes.fromhex(q[k])) for q in packets.values() for k in ("source","reply"))
 return dict(stage=stage,old=old_stage,transport=comm,delivery=deliveries,acquisition_frames_bytes=qbytes,
             acquisitions_accounted=len(packets))
def run():
 out={}
 for i,(d,c,p) in enumerate(WORLDS):
  a=acquire(i,d,c,p)
  out[str(i)]=dict(contract=p,receipts=a,arms={v:arm(i,v,p,a) for v in ARMS})
 return dict(cap=CAP,worlds=out)
if __name__=="__main__":print(wire(run()).decode())
