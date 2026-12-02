import json,math,struct,tempfile
from pathlib import Path
from osgeo import gdal
from fixture import make,open_ds,coords,OLD,HOLD,CHALLENGE,TRAIN
ARMS=("bridge-active","ordinary-profile","stale-copy","one-landmark-refit","metadata-direct","no-purchase")
CAP=4
def wire(x):
 return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def fit(pts):
 a,b,c=pts
 return [a[0],b[0]-a[0],c[0]-a[0],a[1],b[1]-a[1],c[1]-a[1]]
def shift(a):
 p,q,r,s,t,u=a
 return [p+(q+r)/2,q,r,s+(t+u)/2,t,u]
def unproject(a,w):
 p,q,r,s,t,u=a;x,y=w[0]-p,w[1]-s
 d=q*u-r*t
 return math.floor((u*x-r*y)/d),math.floor((-t*x+q*y)/d)
def read(ds,idx):
 x,y=idx
 if not 0<=x<ds.RasterXSize or not 0<=y<ds.RasterYSize:return None
 return struct.unpack("<H",ds.GetRasterBand(1).ReadRaster(x,y,1,1,buf_type=gdal.GDT_UInt16))[0]
def trial(path,asset,m,arm):
 events=[];look=0
 with_legacy=lambda:open_ds(path,True)
 standard=open_ds(path,False)
 old_scope=[asset,"standard","world-value"]
 new_scope=[asset,"compat","world-value"]
 def legal(kind,request,authority):
  if len(events)>=CAP:
   raise RuntimeError("refused before native observation")
  result=authority()
  item=dict(kind=kind,request=request,output=result,units=1)
  item['packet_bytes']=len(wire(dict(kind=kind,request=request,output=result)))
  events.append(item)
  return result
 pts=[legal("old-landmark",list(t),lambda t=t:list(gdal.ApplyGeoTransform(standard.GetGeoTransform(),*t))) for t in TRAIN]
 old=fit(pts);new=None;probe=None
 def pixel(gt,w):
  nonlocal look
  look+=1
  return read(standard,unproject(gt,w))
 def bridge(query):
  ds=with_legacy()
  ix,iy=gdal.ApplyGeoTransform(gdal.InvGeoTransform(ds.GetGeoTransform()),*query)
  return read(ds,(math.floor(ix),math.floor(iy)))
 if arm in ("bridge-active","ordinary-profile"):
  ct=[old,shift(old)]
  for p in coords(m,CHALLENGE):
   predictions=[pixel(a,p) for a in ct]
   if len(set(predictions))<2:continue
   val=legal("new-native-value",p,lambda:bridge(p))
   remain=[i for i,y in enumerate(predictions) if y==val]
   if len(remain)==1:new=ct[remain[0]]
   probe=dict(query=p,predictions=predictions,matches=remain)
   break
 elif arm=="stale-copy":
  new=old
 elif arm=="one-landmark-refit":
  legal("new-landmark",[0,0],lambda:list(gdal.ApplyGeoTransform(with_legacy().GetGeoTransform(),0,0)))
 elif arm=="metadata-direct":
  new=legal("new-authorized-metadata","affine",lambda:list(with_legacy().GetGeoTransform()))
 def ask(scope,p):
  if scope==old_scope:return pixel(old,p)
  if scope==new_scope and new is not None:return pixel(new,p)
  return None
 scores=dict(old=[ask(old_scope,p) for p in coords(m,OLD)],new=[ask(new_scope,p) for p in coords(m,HOLD)])
 guards=[ask([asset,"compat","diagnostic"],coords(m,CHALLENGE)[0]),
         ask(["wrong-asset","compat","world-value"],coords(m,CHALLENGE)[0])]
 return dict(scores=scores,guards=guards,events=events,old_affine=old,new_affine=new,pixel_reads=look,
             stage2_profile="compat-tag-with-raster-type-withheld",probe=probe,units=len(events),receipt_bytes=sum(x["packet_bytes"] for x in events))
def run(root):
 records={}
 for m in range(2):
  for k in range(2):
   file,asset=make(root,m,k)
   records[f'{m}{k}']=dict(asset=asset,source_file_bytes=file.stat().st_size,arms={a:trial(file,asset,m,a) for a in ARMS})
 return dict(gdal=gdal.VersionInfo(),cap=CAP,worlds=records)
if __name__=='__main__':
 with tempfile.TemporaryDirectory() as t:print(wire(run(Path(t))).decode())
