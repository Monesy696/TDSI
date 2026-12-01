import itertools,collections
WINDOW=24;G=300;SPAN=WINDOW+G
def fit_period(v):
 for p in range(1,101):
  if G%p:continue
  bad=[i for i in range(len(v)-p) if v[i]!=v[i+p]]
  k=max(bad,default=-1)+1
  if k<=WINDOW and k+2*p<=len(v):return (k,p,tuple(v[:k+p]))
def get(b,n):
 k,p,seq=b
 return seq[n] if n<k else seq[k+(n-k)%p]
def at(model,n):
 return model[n] if n<WINDOW else model[WINDOW+(n-WINDOW)%G]
def compile_library(bank,graft):
 base={name:tuple(get(b,n) for n in range(SPAN)) for name,b in bank.items() if b}
 gen={m:("copy",k) for k,m in base.items()}
 if graft:
  for i,j in itertools.permutations(base,2):
   a,b=base[i],base[j]
   if set(a)!=set(b):continue
   for k in range(1,7):
    m=a[:k]+b[k:];gen.setdefault(m,("join",i,j,k))
  extra=dict(gen)
  for m,route in tuple(gen.items()):
   x=sorted(set(m))
   if len(x)>4:continue
   for y in itertools.permutations(x):
    tab=dict(zip(x,y));v=tuple(tab[z] for z in m);extra.setdefault(v,("permute",route,y))
  gen=extra
 return gen
def choose(candidates,available,metric):
 if metric=="fixed-small":return available[0]
 scored=[]
 for n in available:
  c=collections.Counter(m[n] for m in candidates)
  largest=max(c.values())
  if len(c)>1:
   k=-(len(candidates)**2-sum(v*v for v in c.values())) if metric=="active-pairs" else largest
   scored.append((k,n))
 return min(scored)[1] if scored else None
def admit(source,library,slots,limit,metric):
 remain=list(library);ledger=[];menu=list(slots)
 for _ in range(limit):
  if len(remain)<=1:break
  n=choose(remain,menu,metric)
  if n is None:break
  v=source(n);menu.remove(n)
  remain=[m for m in remain if at(m,n)==v]
  ledger.append(dict(n=n,v=v,remaining=len(remain)))
 return (remain[0] if len(remain)==1 else None),ledger,len(remain)
