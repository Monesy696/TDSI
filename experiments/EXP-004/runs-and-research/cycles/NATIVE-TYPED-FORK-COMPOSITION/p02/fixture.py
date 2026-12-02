import base64,json,lzma,sys
from pathlib import Path
P=Path(__file__).resolve().parent.parent/"p01"
sys.path.insert(0,str(P))
from native import native
from operations import generated,planes,rotate,wire,stamp,chroma
FORMAT=("yuv422p","yuv420p")
OLD_DIR=("clock","cclock")
OLD_PLANE=("u","v")
SHAPES=((10,8),(12,10),(14,12),(16,10))
CAP=408
PAST="472034d3a793246221262410a96ecf317fb46124c7cec8da0cf52377b8d0208f"
def prior():
 raw=lzma.decompress(base64.b64decode((P/"results"/"primary.json.xz.b64").read_bytes()))
 assert stamp(raw)==PAST
 return {k:[v["receipts"][p] for p in ("rot-v0","local-v0")] for k,v in json.loads(raw)["worlds"].items()}
def frames(i,p):
 out={}
 for name,w,h in (("neutral",4,6),("split",8,6)):
  z=generated(p,w,h,7120+i*2+(name=="split"))
  y=z[:w*h]; u=planes(z,p,w,h)["u"][1]
  v=u if name=="neutral" else bytes((b+67)%224+16 for b in u)
  out[name]=dict(raw=y+u+v,shape=(w,h),quote=len(y)+3*len(u))
 return out
def held(i,kind):
 for j,(w,h) in enumerate(SHAPES):
  yield w,h,generated(kind,w,h,8220+i*100+j)
