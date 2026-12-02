"""Independent evaluation; no import of candidate generator or selectors."""
from collections import Counter
import json,os,subprocess,sys
from pathlib import Path
from fixture import BASE,BOOST,TARGETS,CAP,OLD,source,wire,sha,past,held
def v(model,n):
 return model[n] if n<24 else model[24+(n-24)%300]
def group(models,menu):
 keys=[]
 for f in models:keys.append(bytes(v(f,n) for n in menu))
 return sorted(Counter(keys).values(),reverse=True)
def tally(pred,answers):
 assert len(pred)==len(answers)
 return dict(correct=sum(x==y for x,y in zip(pred,answers)),wrong=sum(x is not None and x!=y for x,y in zip(pred,answers)),
             refused=sum(x is None for x in pred))
def audit(d):
 assert d["holdout"]==held() and d["cap"]==CAP and d["prior_native"]==past()["prior_total_native"]
 M=d["candidates"]; assert len(M)==d["candidate_count"]==len({tuple(m) for m in M})
 assert d["preflight_partition"]==group(M,BASE)
 out={}
 for k,w in d["scopes"].items():
  cat=source(k);B=w["common"];assert len(B)<=CAP-1 and len({n for n,_ in B})==len(B)
  for n,s in B:assert n in BASE and cat.plural(n)==s
  live=[i for i,z in enumerate(M) if all(v(z,n)==s for n,s in B)]
  L=[M[i] for i in live];assert live==w["survivors"]
  cert=w["cert"]
  assert cert==dict(base=group(L,BASE),extended=group(L,BASE+BOOST),
              separating_prefix=[n for n in BOOST if len({v(z,n) for z in L})>1])
  Y=[cat.plural(n) for n in range(10000)]
  actual_models=[i for i,z in enumerate(M) if all(v(z,n)==y for n,y in enumerate(Y))]
  H=d["holdout"]; truth=[Y[n] for n in H]
  poses=sorted({q[0] for q in cat._catalog if isinstance(q,tuple) and "\x04" not in q[0]})
  msg="no-plural-message"
  if poses:
   key=next((s for s in ("%s bit","%s byte") if s in poses),poses[0])
   fall="%s bits" if key=="%s bit" else "%s bytes" if key=="%s byte" else key
   lib=json.loads(subprocess.check_output([sys.executable,"-I","-B",str(OLD/"libc_score.py")],
              env=os.environ|dict(LC_ALL=TARGETS[k]+".UTF-8",LANGUAGE=k),
              input=wire(dict(sing=key,plur=fall,n=H)),timeout=10))
   msg=sum(x==sha(cat.ngettext(key,fall,n).encode()) for n,x in zip(H,lib))
  res={}
  for label,z in w["arms"].items():
   E=z["extra"];assert len(E)<=1 and len(B)+len(E)<=CAP
   for n,s in E:assert n in BOOST and cat.plural(n)==s
   if label=="no-extension":assert not E
   if label in ("targeted-pairs","ordinary-minimax") and E:
    buckets=Counter(v(t,E[0][0]) for t in L);assert len(buckets)>1
   current=[i for i in live if all(v(M[i],n)==s for n,s in E)]
   if label!="authorized-header":
    assert z["remaining"]==len(current)
    expected=current[0] if len(current)==1 else None
    assert z["admitted"]==expected and z["predictions"]==[v(M[expected],n) if expected is not None else None for n in H]
   else:expected=None
   h=z["header"]
   assert z["receipt_bytes"]==sum(len(wire(dict(n=n,form=s))) for n,s in B+E)+(h["bytes"] if h else 0)
   res[label]=dict(outcome=tally(z["predictions"],truth),queries=len(B)+len(E)+(1 if h else 0),
        receipt_bytes=z["receipt_bytes"],extra=E,full_domain_ok=(expected in actual_models if expected is not None else None))
  out[k]=dict(cert=cert,actual_library_coverage=actual_models,libc_messages_matching=msg,arms=res)
 return dict(initial=d["preflight_partition"],scopes=out)
if __name__=="__main__":print(json.dumps(audit(json.loads(Path(sys.argv[1]).read_bytes())),indent=2,sort_keys=True))
