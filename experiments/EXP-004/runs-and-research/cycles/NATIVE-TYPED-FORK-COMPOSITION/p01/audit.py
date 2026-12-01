import json,sys
from pathlib import Path
from native import native
from operations import generated,stamp
# Independent endpoint specification, without importing learner or primary driver.
WORLDS=[("clock","u","yuv422p"),("cclock","v","yuv420p")]
SHAPES=[(8,6),(12,8),(10,14),(14,10)]
def answers(i,d,c,p):
 out=[]
 for j,(w,h) in enumerate(SHAPES):
  a=generated(p,w,h,i*1000+(2300 if p=="gray" else 2000)+j)
  filt=f"transpose={d}" if p=="gray" else f"extractplanes={c},transpose={d}"
  code,b,err=native(a,p,w,h,filt);assert code==0 and err is None
  shape={"gray":(h,w),"yuv444p":(h,w),"yuv420p":(h//2,w//2),"yuv422p":(h,w//2)}[p]
  assert len(b)==shape[0]*shape[1]
  out.append((stamp(b),list(shape),len(b)))
 return out
def tally(a,b,authorized=True):
 assert len(a)==len(b)
 o=dict(exact=0,wrong=0,refusal=0,native_error=0,unauthorized=0)
 for x,y in zip(a,b):
  if x is None:o["refusal"]+=1
  elif x["code"]:o["native_error"]+=1
  elif not authorized:o["unauthorized"]+=1
  elif (x["hash"],x["shape"],x["bytes"])==y:o["exact"]+=1
  else:o["wrong"]+=1
 return o
def audit(raw):
 summ={}
 for i,(d,c,p) in enumerate(WORLDS):
  world=raw["worlds"][str(i)];assert world["contract"]==p
  assert len(world["receipts"])==raw["cap"]==3
  for q in world["receipts"].values():
   fmt=q["pixel_format"];w,h=q["shape"];f=f"transpose={d}" if fmt=="gray" else f"extractplanes={c}"
   code,out,err=native(bytes.fromhex(q["source"]),fmt,w,h,f)
   assert not code and err is None and out.hex()==q["reply"]
  now,old,leaf=[answers(i,d,c,fmt) for fmt in (p,"yuv444p","gray")]
  vals={}
  for mode,a in world["arms"].items():
   assert [x["accepted"] for x in a["delivery"]]==[True,True,False,True,False]
   assert a["acquisitions_accounted"]==3
   vals[mode]=dict(old={k:tally(v,leaf) for k,v in a["old"].items()},
       original={k:tally(v["original_geometry"],old) for k,v in a["stage"].items()},
       current={k:tally(v["current"],now,k=="admitted") for k,v in a["stage"].items() if v["current"] is not None},
       evidence_frames=a["acquisition_frames_bytes"],
       pipe_envelopes=sum(sum(x["request_reply_bytes"]) for x in a["transport"]),
       workers=len(a["transport"]))
  summ[str(i)]=vals
 return summ
if __name__=="__main__":print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_bytes())),indent=2,sort_keys=True))
