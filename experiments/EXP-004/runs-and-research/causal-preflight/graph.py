import gzip, hashlib, json, sys
from collections import defaultdict
from pathlib import Path

PIN={
 "wiki":("wiki-Vote.txt.gz","7d3e53626e14b8b09fb3b396bece9d481ad606bd64ceab066349ff57d4ada7fc"),
 "grqc":("ca-GrQc.txt.gz","a254442cdf5d684712578b630c2e0d7543518ab154ef2341cabb607572ce7230"),
}
MODES=("gain","loss","neutral","same","revoked","absent","duplicate","stale")
def packed(v): return json.dumps(v,sort_keys=True,separators=(",",":")).encode()
def digest(v): return hashlib.sha256(packed(v)).hexdigest()
def load(family, path):
    f=Path(path)/PIN[family][0]
    assert hashlib.sha256(f.read_bytes()).hexdigest()==PIN[family][1]
    g=defaultdict(set); parents=defaultdict(set)
    with gzip.open(f,"rt") as src:
        for row in src:
            if row.startswith("#") or not row.strip(): continue
            a,b=map(int,row.split())
            if a!=b:
                g[a].add(b); parents[b].add(a)
                if family=="grqc": g[b].add(a); parents[a].add(b)
    return g, parents

def build(family,path):
    g,back=load(family,path); all_nodes=sorted(set(g)|set(back))
    centers=sorted((m for m in g if len(g[m])>=53 and back[m]))
    assert len(centers)>=9, len(centers)
    for i,mode in enumerate(MODES):
        triples={}
        for j,key in enumerate(("A","B","C")):
            mid=centers[(3*i+j)%len(centers)]; hub=min(back[mid])
            good=[x for x in sorted(g[mid]) if x!=hub]
            bad=[x for x in all_nodes if x not in g[mid] and x not in (mid,hub)][:8]
            n,s={"A":(22,19),"B":(28,24),"C":(20,20)}[key]
            if mode=="same" and key=="B": n,s=22,19
            good_result=not (mode=="gain" and key=="A" or mode=="loss" and key=="B")
            hist=good[:s]+bad[:n-s]
            review=good[48] if good_result else bad[-1]
            pairs={**dict(train=good[25:45],hold=good[45:48],oldhold=good[49:52]),
                   "prefix":[hub,mid],"history":hist,"review":review,"result":good_result}
            assert len(good)>=52 and len(set(hist+[review]+pairs["train"]+pairs["hold"]+pairs["oldhold"]))==len(hist)+1+26
            triples[key]=pairs
        owner={"P":"B" if mode=="loss" else "A","X":"A" if mode=="loss" else "B","Y":"C"}
        deps={k:[v] for k,v in owner.items()}
        if family=="grqc": deps["P"]=["A","B"]
        events=(("P","X","Y") if mode not in ("absent","revoked") else
                ("X","Y") if mode=="absent" else ("P","X","Y"))
        if mode=="duplicate": events=("P","P","X","Y")
        # "Likelihood of a passing audit": common design prior, not provider truth.
        pri={"A":4,"B":5}
        if mode=="gain": pri={"A":2,"B":9}
        if mode=="loss": pri={"A":9,"B":2}
        yield dict(family=family,mode=mode,triples=triples,owner=owner,deps=deps,
                   events=events,pri=pri,stale=["P"] if mode=="stale" else [],
                   revoke=["A"] if mode=="revoked" else [],
                   raw=digest([family,mode,triples,owner,deps,events,pri]))

if __name__=="__main__":
    for spec in build(sys.argv[1],sys.argv[2]):
        print(packed(spec).decode())
