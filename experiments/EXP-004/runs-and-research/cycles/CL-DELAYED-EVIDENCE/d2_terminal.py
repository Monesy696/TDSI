"""Replaces only the D1 terminal in the frozen worker. Stage path remains byte-identical."""
def terminal(i,s):
    known,gate=know(i["offers"],s["raw"],i["live"])
    graph=i["panel"]
    backend=Backend(graph["rows"],"index")
    held=s["lower"]
    gate=(gate and graph["source"]==i["source_hash"] and graph["repo"]==i["commit"] and
          hashlib.sha256(enc(held).encode()).hexdigest()==i["lower_digest"] and held["contract"]=="lower/v1")
    results={}
    for key,typ,req in i["cases"]:
        if typ=="ancestry":
            results[key]=int(backend.lower(held["form"],req)) if gate else None
            continue
        m,dep,*v=req
        if m not in known or (dep and not gate):
            results[key]=None
            continue
        bit=known[m]
        if typ=="sides":
            if bit: v[0],v[1]=v[1],v[0]
            out=int(backend.upper("left",held,v))
        elif typ=="signed":
            x,y=v
            out=(int(backend.lower(held["form"],(x,y)))-int(backend.lower(held["form"],(y,x))))*(-1 if bit else 1)
        elif typ=="directional-edge":
            x,y=v
            if bit:x,y=y,x
            out=int(y in backend.parents[x])
        elif typ=="parent-degree":
            out=len(backend.parents[v[0]])*(-1 if bit else 1)
        elif typ=="parent-position":
            x,y=v
            p=backend.parents[x]
            out=0 if y not in p else (p.index(y)+1)*(-1 if bit else 1)
        else:
            raise AssertionError(typ)
        results[key]=out
    return results, backend.calls
