import hashlib,json,os,subprocess,sys
from pathlib import Path
from setup import DEV,TEST,COST,open_mo,held,menu,wire,sha
def old_scorer(d):
 audit={}
 for k,row in d.items():
  c=open_mo(k)
  assert row["raw"]==[c.plural(n) for n in range(300)]
  if row["representation"] is None:audit[k]=None;continue
  k0,p,b=row["representation"]
  more=tuple(range(300,360))
  checks=[b[k0+(n-k0)%p]==c.plural(n) for n in more]
  audit[k]=dict(correct=sum(checks),total=len(checks),onset=k0,period=p)
 return audit
def score(data):
 assert data["held"]==held() and data["menu"]==menu() and data["capacity"]==COST
 result={}
 for lang,arms in data["worlds"].items():
  out={};c=open_mo(lang);nums=held();truth=[c.plural(t) for t in nums]
  # Prefer explicitly registered two simple genuine keys. Use any real plural key only
  # by deterministic ordering if BOTH are absent. This selection is evaluator-side.
  possible=sorted({k[0] for k in c._catalog if isinstance(k,tuple) and "\x04" not in k[0]})
  assert possible
  key=next((k for k in ("%s bit","%s byte") if k in possible),possible[0])
  plural=("%s bits" if key=="%s bit" else "%s bytes" if key=="%s byte" else key)
  raw=wire(dict(sing=key,plur=plural,n=nums))
  env=os.environ|dict(LC_ALL=TEST[lang]+".UTF-8",LANGUAGE=lang)
  native=json.loads(subprocess.check_output([sys.executable,"-I","-B",str(Path(__file__).with_name("libc_score.py"))],
                                         env=env,input=raw,timeout=10))
  py=[sha(c.ngettext(key,plural,n).encode()) for n in nums]
  msg_matches=sum(a==b for a,b in zip(native,py))
  for name,row in arms.items():
   calls=row["calls"];xs=[q["n"] for q in calls]
   assert len(xs)<=COST and len(xs)==len(set(xs)) and set(xs)<=set(menu())
   assert all(c.plural(q["n"])==q["v"] for q in calls)
   y=row["predictions"];assert len(y)==len(truth)
   emit=[sha(c._catalog.get((key,x),key if nums[j]==1 else plural).encode()) if x is not None else None for j,x in enumerate(y)]
   out[name]=dict(correct=sum(a==b for a,b in zip(y,truth)),
       wrong=sum(a is not None and a!=b for a,b in zip(y,truth)),refused=sum(a is None for a in y),
       observations=len(calls),receipt_bytes=row["receipt_bytes"],
       selected_msg_matches=sum(a==b for a,b in zip(emit,native)))
  result[lang]=dict(arms=out,truth=truth,libc_msg_matches=msg_matches,keys=len(possible),
      message_key_sha=sha(key.encode()),source_form_collision=len(set(py))<len(set(truth)))
 return dict(old=old_scorer(data["donors"]),targets=result)
if __name__=="__main__":print(json.dumps(score(json.loads(Path(sys.argv[1]).read_bytes())),sort_keys=True,indent=2))
