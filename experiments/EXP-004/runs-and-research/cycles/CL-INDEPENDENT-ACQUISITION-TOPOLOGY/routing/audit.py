import json,sys,base64,zlib,struct
from collections import Counter
def assess(r):
    c=Counter()
    block={}
    for key,z in r["cases"].items():
        a=z["utc_a"]; m=len(a); quotes=z["quotes"]
        for k,v in quotes.items():
            i,j=map(int,k.split(":")); assert v["bounds"]==[a[i][0],a[j][1]]
            raw=base64.b64decode(v["raw"]); b=bytes.fromhex(v["packet"])
            assert v["prices"]==[len(raw),len(zlib.compress(raw,9)),len(b)]
            first,n=struct.unpack_from(">iH",b);assert len(b)==6+8*n
            assert len(v["rows"])==1+n and v["rows"][0][2]==first
            for k2,x in enumerate(v["rows"][1:]):
                dt,offset=struct.unpack_from(">Ii",b,6+8*k2)
                assert [x[0],x[2]]==[v["bounds"][0]+dt,offset]
        price=lambda i,j:min(quotes[f"{i}:{j}"]["prices"])
        for overhead,field in ((0,"opt_reply"),(16,"opt_with_16b_request")):
            # Enumerate every split, not the learner dynamic program.
            opts=[]
            for bit in range(2**(m-1)):
                edges=[0]+[i for i in range(1,m) if bit & (1<<(i-1))]+[m]
                routes=[[i,j-1] for i,j in zip(edges,edges[1:])]
                opts.append((sum(price(i,j)+overhead for i,j in routes),routes))
            optimum=min(opts)
            assert (z[field]["total"],z[field]["partition"])==optimum
        bulk=price(0,m-1); individually=sum(price(k,k) for k in range(m))
        c["bulk_better_vs_components"]+=bulk<individually
        c["components_better_vs_bulk"]+=individually<bulk
        c["tie"]+=individually==bulk
        c["opt_reply_strictly_better_than_bulk"]+=z["opt_reply"]["total"]<bulk
        c["opt_with_request_strictly_better_than_bulk"]+=z["opt_with_16b_request"]["total"]<bulk+16
        block[key]=dict(components=m,b_count=len(z["result"]),bulk=bulk,individual=individually,
          optimum=z["opt_reply"]["total"],with_req=z["opt_with_16b_request"]["total"])
    return dict(metrics=dict(c),cases=block)
if __name__=="__main__":
    with open(sys.argv[1]) as f:print(json.dumps(assess(json.load(f)),sort_keys=True,separators=(",",":")))
