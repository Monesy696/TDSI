import collections,gettext,re,sys
from fixture import BASE,BOOST,TARGETS,CAP,OLD,source,wire,sha,past,held
sys.path.insert(0,str(OLD))
from learner import at,compile_library
ARMS=("no-extension","targeted-pairs","ordinary-minimax","fixed-prefix","authorized-header")
def keypair(cands,n):
 c=collections.Counter(at(z,n) for z in cands)
 return (sum(v*v for v in c.values()),n)
def keymin(cands,n):
 c=collections.Counter(at(z,n) for z in cands)
 return (max(c.values()),n)
def certificate(cands,menu):
 records=collections.Counter(tuple(at(model,n) for n in menu) for model in cands)
 return sorted(records.values(),reverse=True)
def observe(q,groups,allowed,ledger):
 assert q in allowed and len(ledger)<CAP
 b=groups(q)
 ledger.append([q,b])
 return b
def projected(cands,menu):
 return [n for n in menu if len({at(m,n) for m in cands})>1]
def run():
 p=past();r=compile_library({k:x["representation"] for k,x in p["donors"].items()},True)
 H=held();assert not set(H)&set(BASE+BOOST)
 public=certificate(r,BASE);scope={}
 for k in TARGETS:
  catalog=source(k);obs=[];live=list(r)
  # One common restricted prefix; no held answer or catalog header used.
  while len(live)>1 and len(obs)<CAP-1:
   can=projected(live,BASE)
   if not can:break
   n=min(can,key=lambda n:keypair(live,n))
   b=observe(n,catalog.plural,BASE,obs);live=[m for m in live if at(m,n)==b]
  post=dict(base=certificate(live,BASE),extended=certificate(live,BASE+BOOST),
          separating_prefix=projected(live,BOOST))
  ar={}
  for m in ARMS:
   cur=live[:];extra=[];header=None;route=None
   if m=="authorized-header":
    s=catalog.info()["plural-forms"];header=dict(bytes=len(s.encode()),sha=sha(s.encode()))
    fn=gettext.c2py(re.search(r"\bplural\s*=\s*([^;]+)",s).group(1).strip())
    predictions=list(map(fn,H))
   else:
    if len(cur)>1 and m!="no-extension":
     choices=post["separating_prefix"]
     if m=="fixed-prefix":q=BOOST[0]
     elif choices:q=min(choices,key=lambda n:(keypair if m=="targeted-pairs" else keymin)(cur,n))
     else:q=None
     if q is not None:
      reply=observe(q,catalog.plural,BOOST,extra);cur=[z for z in cur if at(z,q)==reply]
    if len(cur)==1:route=list(r).index(cur[0])
    predictions=[at(cur[0],n) if len(cur)==1 else None for n in H]
   ar[m]=dict(extra=extra,admitted=route,predictions=predictions,remaining=(None if header else len(cur)),
     receipt_bytes=sum(len(wire(dict(n=n,form=b))) for n,b in obs+extra)+(header["bytes"] if header else 0),
     header=header)
  scope[k]=dict(common=obs,cert=post,arms=ar,survivors=[list(r).index(z) for z in live])
 return dict(prior_native=p["prior_total_native"],preflight_partition=public,candidates=list(r),candidate_count=len(r),
             cap=CAP,holdout=H,scopes=scope)
if __name__=="__main__":print(wire(run()).decode())
