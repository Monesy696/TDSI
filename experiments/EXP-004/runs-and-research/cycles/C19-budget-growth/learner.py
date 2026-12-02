import hashlib
import json
import sys
import itertools


def ask(*req):
    print(json.dumps({"ask":req},separators=(",",":")),flush=True)
    return json.loads(sys.stdin.readline())


def encode(x,swap,c):
    if swap:
        x=((x&1)<<1)|(x>>1)
    return x^c


def learn(a,q):
    hint=a["hint"]
    use_scope=(2+4*len(hint)<16 and q["arm"]!="fresh")
    count=0
    if use_scope:
        ack=ask("receipt")
        valid=ask("partition")
        assert ack=={"valid":True} and valid=={"affected":hint}
        count+=2
        xs=hint
    else:
        xs=range(4)
    for i,j in itertools.product(xs,range(4)):
        q["lower"][i][j]=ask("core",i,j)["value"]
        count+=1
    cap=8 if q["arm"]=="save-only" else 24-count
    have={(g,k) for g,k,v in q["observations"]}
    step=0
    for g,k in itertools.product(range(8),range(4)):
        if (g,k) not in have and step<cap:
            ans=ask("chart",g,k)
            q["observations"].append([g,k,ans["value"]])
            step+=1
    assert ask("limit")=={"denied":"budget"}
    hist={}
    for g,k,v in q["observations"]:
        hist.setdefault(g,{})[k]=v
    chart={}; rejected=[]
    for g,sample in hist.items():
        if len(sample)!=4:
            continue
        props=[(sw,c) for sw,c in itertools.product(range(2),range(4))
               if all(encode(x,sw,c)==sample[x] for x in (0,1,2))]
        if len(props)==1 and encode(3,*props[0])==sample[3]:
            chart[g]=props[0]
        else:
            rejected.append(g)
    q["epoch"]+=1
    q["charts"]=chart
    return dict(state=q,scope_used=use_scope,core_cost=count,new_charts_observations=step,
                rejected_certificates=sorted(rejected))


def apply(a,q):
    assert a["epoch"]==q["epoch"]
    rt=[]; out=[]; seen=0
    def core(x,y,z):
        return q["lower"][x][y]^z^q["offset"]
    for x,y,z in a["routine"]:
        rt.append(core(x,y,z))
    for g,x,y,z in a["goals"]:
        p=q["charts"].get(str(g))
        if p is None:
            out.append(None)
        else:
            out.append(encode(core(x,y,z),*p));seen+=1
    return dict(core=rt,output=out,core_calls=len(rt)+seen)


def main():
    a=json.loads(sys.stdin.readline())
    with open("/snapshot.json","rb") as f:
        b=f.read()
    assert hashlib.sha256(b).hexdigest()==a["sha"]
    q=json.loads(b)
    o=(learn if a["phase"]=="release" else apply)(a,q)
    o["read_bytes"]=len(b)
    print(json.dumps(o,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
