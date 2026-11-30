"""Frozen external contracts. Never mounted into a learner."""
import hashlib
import random

# No trained view, saved object or form is used to generate these truth tables.
CHART=[("map",True),("mask",True),("mask",False),("map",True),("mask",True),("map",False)]
REVISIONS={"sparse":((0,),(2,)), "wide":((0,1,2,3,4,5),(2,3,4,5,6,7)),
           "partial":((0,4),(3,6))}


def seeded(name):
    seed=int.from_bytes(hashlib.sha256(("CL-DEV001-A01:"+name).encode()).digest(),"big")
    rng=random.Random(seed)
    masks=rng.sample(range(3),3)
    offsets=rng.sample(range(1,8),3)
    table={}
    for i,(kind,_) in enumerate(CHART):
        if kind=="map":
            k=offsets.pop(); table[i]=[(a+k)%8 for a in range(8)]
        else:
            m=masks.pop(); table[i]=[int(bool(a&(1<<m)))^1 for a in range(8)]
            if i==1: table[i][7]^=1
    return table


def oracle_port(rows,i):
    hop=next(b for k,a,b in rows if (k,a)==(0,i))
    return next(b-20 for k,a,b in rows if (k,a)==(1,hop))


def revise(rows,name):
    out=[rows]
    for ep,affected in enumerate(REVISIONS[name],1):
        upstream={10+i for i in affected}
        out.append([[k,a, 20+((b-20+ep+1)%8) if k==1 and a in upstream else b]
                    for k,a,b in out[-1]])
    return out


# All code slots sampled using separate, fixed held-out x/c tuples.
def heldout():
    return [[g,2+g,u] for g in range(len(CHART)) for u in range(8)]


def oracle_chart(table,rows,g,x,c):
    p=oracle_port(rows,x) if CHART[g][1] else x
    return table[g][(p+c)%8]
