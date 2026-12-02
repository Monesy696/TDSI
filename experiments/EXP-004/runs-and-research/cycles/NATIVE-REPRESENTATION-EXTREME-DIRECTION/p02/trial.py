import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
from codec import assemble,gcd_ray,row
from corpus import CAP,MODES,corpus,refs
def ser(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def build(data,domain,mode):
 unique={};r=[];s=[];events=[]
 for i,v in enumerate(data):
  k=gcd_ray(v,"fraction" if mode=="ordinary-semantic" else "frexp")
  alias=k if mode in ("ray-only","ray-hybrid","ordinary-semantic") else (i,)
  new=alias not in unique
  p=row(v,k,mode);j=len(r) if new else unique[alias]
  rtry=r+[p] if new else r;stry=s+[(i,j)]
  b=assemble(domain,rtry,stry,mode=="ordinary-zlib")
  accept=len(b)<=CAP
  events.append(dict(id=i,proposed=len(b),payload_bytes=len(p),alias=not new,accepted=accept,
                     pivot_bits=max(map(int.bit_length,k))))
  if accept:
   r,s=rtry,stry;unique[alias]=j
 return assemble(domain,r,s,mode=="ordinary-zlib"),events,len(r)
def child(path,scope,q,hash_):
 packet=ser(dict(scope=scope,sha=hash_,queries=q))
 r=subprocess.run([sys.executable,"-I","-B",str(Path(__file__).with_name("worker.py")),str(path)],input=packet,
                  stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=10)
 assert not r.stderr
 return json.loads(r.stdout),[len(packet),len(r.stdout)]
def run(base):
 worlds={}
 for d in range(3):
  data=corpus(d);r={}
  q={str(j):[[x.hex() for x in w] for w in refs(j)] for j in range(len(data))}
  for mode in MODES:
   b,events,u=build(data,d,mode)
   p=base/"actual"
   with p.open("wb") as f:
    n=f.write(b);f.flush();os.fsync(f.fileno())
   assert n==p.stat().st_size<=CAP
   out,ipc=child(p,d,q,sha(b))
   stale,ipc_stale=child(p,3,{"0":q["0"]},sha(b))
   assert out["bytes"]==stale["bytes"]==n
   r[mode]=dict(data=b.hex(),written=n,read_current=out["bytes"],read_scope_test=stale["bytes"],
                exact_bytes=n,objects=u,events=events,result=out["outputs"],bad_scope=stale["outputs"]["0"],
                ipc=[ipc,ipc_stale])
  worlds[str(d)]=dict(sources=[[x.hex() for x in t] for t in data],queries=q,arms=r)
 return dict(cap=CAP,worlds=worlds)
if __name__=="__main__":
 with tempfile.TemporaryDirectory() as t:print(ser(run(Path(t))).decode())
