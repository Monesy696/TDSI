import sys,json
from collections import defaultdict
from contract import sha,wire,EPOCH
def base(rows):
    d=defaultdict(set)
    for a,b in rows:d[a].add(b)
    return {a:sorted(b) for a,b in sorted(d.items())}
def observe(rows,impl):
    assert impl["program"]==["forward-set",0,1] and impl["epoch"]==EPOCH
    m=base(rows); trace=[(a,b) for a,ys in m.items() for b in ys]
    return m,trace
def prepare(req):
    n=req["receipt"]; rows=n["rows"]; assert sha(rows)==n["digest"]
    impl=dict(program=["forward-set",0,1],source=n["digest"],epoch=EPOCH,
              interface=["scoped-relational-rows","forward-index"])
    old,_=observe(rows,impl)
    return dict(impl=impl,old=old)
def nominate(req):
    n=req["receipt"]; rows=n["rows"]; impl=req["impl"]
    assert sha(rows)==n["digest"]==impl["source"] and req["grant"]==sha(impl)
    old,called=observe(rows,impl)
    # Check both orientations for loss under a single-result assumption.
    residual={}; rules=[]
    for k in (0,1):
        probe=defaultdict(set)
        for x in called:probe[x[k]].add(x[1-k])
        failed=[(w,sorted(s)) for w,s in sorted(probe.items()) if len(s)>1]
        residual[str(k)]=dict(collision_n=len(failed),evidence=failed[:8])
        if failed and k!=impl["program"][1]:
            rules.append(dict(key=k,member=1-k,cardinality="set",selector="committed-domain",
                 rationale=sha(failed),depends=sha(impl),epoch=EPOCH))
    if not rules:return dict(impl=impl,residual=residual,proposal=None,used=len(old),trace_id=sha(called))
    return dict(impl=impl,residual=residual,proposal=min(rules,key=sha),used=len(old),trace_id=sha(called))
def execute(req):
    imp=req["impl"]; p=req["proposal"]
    assert p["depends"]==sha(imp)==req["grant"] and imp["epoch"]==EPOCH==p["epoch"]
    assert p["key"]!=p["member"] and set((p["key"],p["member"]))=={0,1}
    assert p["selector"]=="committed-domain"
    old,actual=observe(req["receipt"]["rows"],imp)
    assert sha(req["receipt"]["rows"])==req["receipt"]["digest"]
    buckets=defaultdict(set)
    for x in actual:buckets[x[p["key"]]].add(x[p["member"]])
    all_= {k:sorted(v) for k,v in sorted(buckets.items())}
    if p["cardinality"]=="first":all_={k:v[:1] for k,v in all_.items()}
    return dict(outputs=all_,actual_old_calls=len(old),actual_old_return_rows=len(actual),lineage=sha(imp))
if __name__=="__main__":
    r=json.load(sys.stdin)
    print(wire({"prepare":prepare,"nominate":nominate,"execute":execute}[sys.argv[1]](r)).decode())
