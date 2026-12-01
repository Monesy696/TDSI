import json,os,subprocess,sys,tempfile
from pathlib import Path
from fixture import make,coords,OLD,HOLD,CHALLENGE
def cli(path,point,legacy):
 env=os.environ|{"GTIFF_POINT_GEO_IGNORE": "TRUE" if legacy else "FALSE","LC_ALL":"C"}
 x,y=map(str,point)
 return int(subprocess.check_output(["gdallocationinfo","-valonly","-geoloc",str(path),x,y],env=env,timeout=6))
def tally(x,y):
 assert len(x)==len(y)
 return dict(correct=sum(a==b for a,b in zip(x,y)),wrong=sum(a is not None and a!=b for a,b in zip(x,y)),
             refused=sum(a is None for a in x))
def assess(doc,root):
 final={}
 for w,rec in doc["worlds"].items():
  m,k=map(int,w)
  f,sha=make(root,m,k);assert sha==rec["asset"]
  exact_old=[cli(f,p,False) for p in coords(m,OLD)]
  exact_new=[cli(f,p,True) for p in coords(m,HOLD)]
  exact_stale=[cli(f,p,False) for p in coords(m,HOLD)]
  contrasts=sum(a!=b for a,b in zip(exact_new,exact_stale))
  rows={}
  for arm,a in rec["arms"].items():
   assert sum(row["units"] for row in a["events"])==a["units"]<=doc["cap"]
   assert a["guards"]==[None,None] and len(a["events"]) in (3,4)
   assert [e["kind"] for e in a["events"][:3]]==["old-landmark"]*3
   for row in a["events"]:
    sz=len(json.dumps({k:v for k,v in row.items() if k not in ("units","packet_bytes")},sort_keys=True,separators=(",",":")).encode())
    assert sz==row["packet_bytes"]
    if row["kind"]=="new-native-value":
     assert row["request"] in coords(m,CHALLENGE) and row["output"]==cli(f,row["request"],True)
   assert sum(r["packet_bytes"] for r in a["events"])==a["receipt_bytes"]
   rows[arm]=dict(old=tally(a["scores"]["old"],exact_old),new=tally(a["scores"]["new"],exact_new),
                  units=a["units"],receipt_bytes=a["receipt_bytes"],pixel_reads=a["pixel_reads"])
  assert len(rows)==6
  final[w]=dict(held_native_profile_disagreements=contrasts,answers=[exact_old,exact_new,exact_stale],arms=rows)
 return final
with tempfile.TemporaryDirectory() as t:
 print(json.dumps(assess(json.loads(Path(sys.argv[1]).read_bytes()),Path(t)),sort_keys=True,indent=2))
