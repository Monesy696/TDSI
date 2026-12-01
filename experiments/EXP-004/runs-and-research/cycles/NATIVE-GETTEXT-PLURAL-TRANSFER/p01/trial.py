import gettext,re
from learner import at,fit_period,get,compile_library,admit
from setup import DEV,TEST,COST,open_mo,menu,held,wire,sha
def study():
 evidence={}
 for k in DEV:
  old=open_mo(k)
  vals=[old.plural(n) for n in range(300)]
  evidence[k]=dict(raw=vals,representation=fit_period(vals))
 bank={k:v["representation"] for k,v in evidence.items()}
 library=compile_library(bank,True)
 donor=compile_library(bank,False)
 ts=held();queries=menu();result={}
 assert not set(ts)&set(queries)
 for k in TEST:
  opened=open_mo(k);arms={}
  for name,lib,metric in [("recombine-active",library,"active-pairs"),("ordinary-minimax",library,"minimax"),
      ("donor-active",donor,"active-pairs"),("fixed-small",library,"fixed-small")]:
   model,calls,left=admit(opened.plural,lib,queries,COST,metric)
   arms[name]=dict(calls=calls,remaining=left,route=lib.get(model),predictions=[at(model,t) if model else None for t in ts],
                   receipt_bytes=sum(len(wire(dict(n=x["n"],form=x["v"]))) for x in calls))
  # Explicit different authorized horizon: access real catalog metadata, not a free observation.
  h=opened.info()["plural-forms"];txt=h.encode()
  f=gettext.c2py(re.search(r"\bplural\s*=\s*([^;]+)",h).group(1).strip())
  arms["authorized-header"]=dict(calls=[],metadata_sha=sha(txt),receipt_bytes=len(txt),native_metadata=1,
                  predictions=[f(t) for t in ts],route="catalog-compiler")
  # Retained model audit separate from fitting; don't use as held target results.
  result[k]=arms
 return dict(donors=evidence,worlds=result,held=ts,menu=queries,capacity=COST,derived_models=len(library),
             donor_models=len(donor),prior_total_native=sum(len(v["raw"]) for v in evidence.values()))
if __name__=="__main__":print(wire(study()).decode())
