import json,sys,collections
def audit(r):
    counts=collections.Counter()
    groups=collections.defaultdict(set)
    for x in r["examples"]:
        before=x["left"]+x["right"]
        after=x["whole"]
        actual="none"
        if before!=after:
            if len(before)>len(after):actual="boundary-composition"
            elif sorted(before)==sorted(after):actual="boundary-reorder"
            else:actual="other-boundary-change"
        assert actual==x["goal"]
        assert x["response_wire_bytes"]==[1+4*len(x[k]) for k in ("left","right","whole")]
        counts[actual]+=1
        groups[actual].add(x["group"])
        counts["independent_native_agree"]+=x["second_native"]==after
    counts["nominations"]=sum(v for k,v in counts.items() if k.startswith("boundary") or k.startswith("other"))
    assert counts["nominations"]>0
    return dict(counts=counts,example_rows=len(r["examples"]),
        group_counts={k:len(v) for k,v in groups.items()},held_policy_run=False)
if __name__=="__main__":
    with open(sys.argv[1]) as f:print(json.dumps(audit(json.load(f)),sort_keys=True,separators=(",",":")))
