"""New independent learner subprocess. Only stdin receipt, no filter graph or held frames."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from operations import planes,rotate,wire
def fit(q):
 x,y=map(bytes.fromhex,(q["source"],q["reply"]))
 w,h=q["shape"];p=q["pixel_format"];role=q["role"]
 if role=="rotation":
  assert p=="gray"
  k=[v for v in ("clock","cclock") if rotate(x,w,h,v)==y]
 else:
  assert role=="plane"
  k=[v for v,(_,z) in planes(x,p,w,h).items() if z==y]
 return dict(port=q["port"],role=role,identified=k[0] if len(k)==1 else None)
if __name__=="__main__":
 print(wire(fit(json.load(sys.stdin))).decode())
