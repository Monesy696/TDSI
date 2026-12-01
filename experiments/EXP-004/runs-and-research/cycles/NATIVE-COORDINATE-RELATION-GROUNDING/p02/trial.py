import math,tempfile
from pathlib import Path
from source import (TRAIN,OLD,HOLD,FIRST,SECOND,coords,opened,sidecar,world,digest,
                    shift,fit,wire,read,unproject,gdal)
ARMS=("single-witness","two-witness","native-source-guard","native-direct","no-purchase")
CAP=5
class Log:
 def __init__(self):self.e=[];self.n=0
 def observe(self,kind,req,oracle):
  assert len(self.e)<CAP
  ans=oracle()
  row=dict(call=kind,request=req,value=ans)
  self.e.append(dict(row,bytes=len(wire(row))))
  return ans
 def sample(self,ds,idx):
  self.n+=1;return read(ds,idx)
def study(path,asset,m,override):
 ds0=opened(path,"old")
 logs={a:Log() for a in ARMS}
 models={}
 for kind,l in logs.items():
  models[kind]=fit([l.observe("old-landmark",list(z),lambda z=z:list(gdal.ApplyGeoTransform(ds0.GetGeoTransform(),*z))) for z in TRAIN])
 installed=sidecar(path,shift(models[ARMS[0]])) if override else None
 assert digest(path.read_bytes())==asset
 ds=opened(path,"new")
 out={}
 for kind,l in logs.items():
  old=models[kind];hs=[old,shift(old)];new=None;basis=None;checks=[]
  def pval(gt,p):return l.sample(ds0,unproject(gt,p))
  def fresh(p):
   gt=gdal.InvGeoTransform(ds.GetGeoTransform());px,py=gdal.ApplyGeoTransform(gt,*p)
   return l.sample(ds,(math.floor(px),math.floor(py)))
  def evidence(n,allowed):
   p=coords(m,[FIRST,SECOND])[n]
   actual=l.observe(f"native-witness-{n+1}",p,lambda:fresh(p))
   forecast=[pval(h,p) for h in hs]
   remain=[i for i in allowed if actual==forecast[i]]
   checks.append(dict(actual=actual,forecast=forecast,remaining=remain))
   return remain
  if kind in ("single-witness","two-witness","native-source-guard"):
   compatible=True
   if kind=="native-source-guard":
    f=l.observe("native-source-list","current",lambda:sorted(Path(v).suffix for v in ds.GetFileList()))
    compatible=f==[".tif"]
    if not compatible:basis="source-class-disagrees"
   if compatible:
    remain=evidence(0,[0,1])
    if kind=="two-witness" and remain:
     remain=evidence(1,remain)
    if len(remain)==1:new=hs[remain[0]];basis=f"candidate-{remain[0]}"
    else:basis="not-identified"
  if kind=="native-direct":
   new=l.observe("native-direct-transform","current",lambda:list(ds.GetGeoTransform()))
   basis="exact-authorized-native"
  def act(role,p):
   if role=="old":return pval(old,p)
   if role=="current" and new is not None:return pval(new,p)
   return None
  out[kind]=dict(sampler_basis=basis,checks=checks,pixel_reads=l.n,
      events=l.e,old=[act("old",p) for p in coords(m,OLD)],
      new=[act("current",p) for p in coords(m,HOLD)],unknown=act("other-role",coords(m,HOLD)[0]))
  out[kind]["pixel_reads"]=l.n
 return dict(asset=asset,sidecar=installed,arms=out)
def run(root):
 data={}
 for m in range(2):
  for override in (0,1):
   k=f"{m}{override}";f,sha=world(root/k,m,override)
   data[k]=study(f,sha,m,override)
  assert data[f"{m}0"]["asset"]==data[f"{m}1"]["asset"]
 return dict(cap=CAP,gdal=gdal.VersionInfo(),worlds=data)
if __name__=="__main__":
 with tempfile.TemporaryDirectory() as t:print(wire(run(Path(t))).decode())
