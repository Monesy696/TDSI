import sys,json,statistics
def review(x):
    assert len(x["dev"])+x["unopened_names_count"]==x["total_zones"]
    direct={str(b):[0,0,0] for b in x["thresholds"]}
    out=dict(zones=len(x["dev"]),years=0,events=0,flat_endpoint_false=0,flat_endpoint_false_zones=0,
             positive_jumps=0,negative_jumps=0,subhour=0,political_jumps_2h_or_larger=0,
             not_explicit_transitions=0,bytes_by_route={},direct_fit_counts=direct)
    examples=[]
    for k,v in x["dev"].items():
        out["years"]+=len(v["years"]); out["events"]+=len(v["events"])
        changed=[r for r in v["years"] if r[-1]]
        for y,a,b,e,h in v["years"]:
            assert h==(a==b and e>0)
        out["flat_endpoint_false"]+=len(changed)
        out["flat_endpoint_false_zones"]+=bool(changed)
        for t,before,after,d,present in v["events"]:
            assert after-before==d and d
            out["positive_jumps"]+=d>0
            out["negative_jumps"]+=d<0
            out["subhour"]+=abs(d)<3600
            out["political_jumps_2h_or_larger"]+=abs(d)>=7200
            out["not_explicit_transitions"]+=not present
        for b in direct:
            for i,field in enumerate(("source_bytes","full_native_bytes","native_2016_bytes")):
                direct[b][i]+=v[field]<=int(b)
        if changed:examples.append([k,changed[0]])
    for field in ("source_bytes","full_native_bytes","native_2016_bytes"):
        a=[v[field] for v in x["dev"].values()]
        out["bytes_by_route"][field]=[min(a),statistics.median(a),max(a)]
    out["examples_first_12"]=examples[:12]
    assert out["events"]==out["positive_jumps"]+out["negative_jumps"]
    return out
if __name__=="__main__":
    with open(sys.argv[1]) as f: print(json.dumps(review(json.load(f)),sort_keys=True,separators=(",",":")))
