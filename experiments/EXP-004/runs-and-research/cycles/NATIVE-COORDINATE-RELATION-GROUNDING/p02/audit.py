import json,os,subprocess,sys,tempfile
from pathlib import Path
from source import world,sidecar,coords,OLD,HOLD,FIRST,SECOND,shift,opened,wire
def path_value(f,pt,new,override):
 order="WORLDFILE,INTERNAL" if new and override else "INTERNAL"
 env=os.environ|dict(GDAL_GEOREF_SOURCES=order,GTIFF_POINT_GEO_IGNORE="TRUE" if new else "FALSE",LC_ALL="C")
 return int(subprocess.check_output(["gdallocationinfo","-valonly","-geoloc",str(f),*map(str,pt)],env=env,timeout=5))
def tally(x,y):
 assert len(x)==len(y)
 return dict(correct=sum(a==b for a,b in zip(x,y)),wrong=sum(a is not None and a!=b for a,b in zip(x,y)),
             refused=sum(a is None for a in x))
def check(raw,root):
 result={}
 for code,data in raw["worlds"].items():
  g,k=map(int,code);f,sha=world(root/code,g,k);assert sha==data["asset"]
  if k:assert sidecar(f,shift(opened(f,"old").GetGeoTransform()))==data["sidecar"]
  else:assert data["sidecar"] is None
  old=[path_value(f,p,False,k) for p in coords(g,OLD)]
  new=[path_value(f,p,True,k) for p in coords(g,HOLD)]
  ordinary=[path_value(f,p,True,False) for p in coords(g,HOLD)]
  first,second=coords(g,[FIRST,SECOND])
  probe={str(q):[path_value(f,p,True,i) for i in (False,True)] for q,p in enumerate([first,second])}
  rows={}
  for kind,a in data["arms"].items():
   assert len(a["events"])<=raw["cap"] and a["unknown"] is None
   assert [x["call"] for x in a["events"][:3]]==["old-landmark"]*3
   for e in a["events"]:
    c=e["call"];b=len(wire({k:v for k,v in e.items() if k!="bytes"}))
    assert b==e["bytes"]
    if c.startswith("native-witness-"):
     i=int(c[-1])-1;assert e["value"]==probe[str(i)][1]
     assert e["request"]==[first,second][i]
   rows[kind]=dict(old=tally(a["old"],old),new=tally(a["new"],new),
             operations=len(a["events"]),receipt_bytes=sum(e["bytes"] for e in a["events"]),pixel_calls=a["pixel_reads"])
  result[code]=dict(arms=rows,values=dict(old=old,new=new,native_internal=ordinary),
                    native_probes=probe,different_held=sum(a!=b for a,b in zip(new,ordinary)))
 return result
if __name__=="__main__":
 with tempfile.TemporaryDirectory() as t:
  print(json.dumps(check(json.loads(Path(sys.argv[1]).read_text()),Path(t)),indent=2,sort_keys=True))
