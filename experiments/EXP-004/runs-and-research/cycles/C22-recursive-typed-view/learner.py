import hashlib
import itertools
import json
import sys

ARMS=("reuse","fused","joint","denied")


def create_index(rows,types):
    out=[[{},{}] for _ in range(types)]
    for t,x,y in rows:
        out[t][0].setdefault(str(x),[]).append(y)
        out[t][1].setdefault(str(y),[]).append(x)
    return out


class Engine:
    def __init__(self,st):
        self.st=st
        self.ct=dict(tests=0,queries=0,lookups=0,visits=0,prior_calls=0)

    def seek(self,idx,r,d,x):
        self.ct["lookups"]+=1
        return idx[r][d].get(str(x),[])

    def lower(self,rule,x):
        self.ct["prior_calls"]+=1
        r,d,s,e=rule
        old=self.st["base"]
        lower=[]
        for h in self.seek(old,r,d,x):
            self.ct["visits"]+=1
            if h%5 in (1,2):
                for y in self.seek(old,s,e,h):
                    self.ct["visits"]+=1
                    if y%5 in (3,4):
                        lower.append((h,y))
        return lower

    def query(self,rule,orientation,x,t):
        self.ct["queries"]+=1
        new=self.st["link"]
        if self.st["arm"]=="reuse":
            witness=[]
            for h,y in self.lower(rule,x):
                vs=self.seek(new,0,orientation,y)
                self.ct["visits"]+=len(vs)
                if t in vs:
                    witness.append((h,y))
        else:
            r,d,s,e=rule
            old=self.st["base"]
            hs=self.seek(old,r,d,x)
            ys=self.seek(new,0,1-orientation,t)
            self.ct["visits"]+=len(hs)+len(ys)
            witness=[]
            # Ordinary fused join works backward from the target port.
            for y in ys:
                if y%5 not in (3,4):
                    continue
                back=self.seek(old,s,1-e,y)
                self.ct["visits"]+=len(back)
                for h in set(hs).intersection(back):
                    if h%5 in (1,2):
                        witness.append((h,y))
        return sorted(witness)


def main():
    a=json.loads(sys.stdin.readline())
    phase=a["phase"]
    if phase=="build":
        b=a["prior_index"]
        w=a["old_view"]
        z=create_index([(0,*e) for e in a["links"]],1)
        st=dict(arm=a["arm"],base=b,rule=w,link=z,epoch=0,upper=None,labels=[])
        ans=dict(state=st,link_index_rows=len(a["links"]),read_bytes=0)
    else:
        raw=open("/snapshot.json","rb").read()
        assert hashlib.sha256(raw).hexdigest()==a["sha"]
        st=json.loads(raw)
        eng=Engine(st)
        if phase=="learn":
            assert st["epoch"]+1==a["epoch"]
            st["labels"]+=a["labels"]
            keys=[]
            if st["rule"] is not None:
                keys=[st["rule"]]
            elif st["arm"]=="joint":
                keys=[list(p) for p in itertools.product(range(4),(0,1),range(4),(0,1))]
            found=[]
            for rule,i in itertools.product(keys,(0,1)):
                eng.ct["tests"]+=1
                if all(bool(eng.query(rule,i,x,t))==lbl for x,t,lbl in st["labels"]):
                    found.append([rule,i])
            st["upper"]=found[0] if len(found)==1 else None
            st["epoch"]+=1
            ans=dict(state=st,surviving=found)
        else:
            assert phase=="apply"
            result=[]
            for x,t in a["queries"]:
                if st["epoch"]!=a["epoch"] or st["upper"] is None or x%5!=0 or t%5 not in (3,4):
                    result.append(None)
                    continue
                opt=eng.query(*st["upper"],x,t)
                result.append([bool(opt),list(opt[0]) if opt else None])
            ans=dict(output=result)
        ans["counts"]=eng.ct
        ans["read_bytes"]=len(raw)
    print(json.dumps(ans,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
