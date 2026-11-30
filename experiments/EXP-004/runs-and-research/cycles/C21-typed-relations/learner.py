"""Discover an oriented relationship using a persisted typed evidence layer."""
import hashlib
import itertools
import json
import sys

SIGNS=list(itertools.product(range(4),(0,1)))


def node_type(i):
    return ("source","bridge","bridge","sink","sink")[i%5]


class Calls:
    def __init__(self,base,mode):
        self.base=base
        self.mode=mode
        self.count=dict(visits=0,lookups=0,templates=0,pairs=0)

    def native(self,rel,orient,node):
        self.count["lookups"]+=1
        return self.base[rel][orient].get(str(node),[])

    def raw(self,rel,orient,node):
        out=[]
        for r,x,y in self.base:
            self.count["visits"]+=1
            if rel==r and (y if orient else x)==node:
                out.append(x if orient else y)
        return out

    def query(self,t,x,y):
        self.count["pairs"]+=1
        if self.mode=="indexed":
            r,a,s,b=t
            mid=self.native(r,a,x)
            return sorted(h for h in mid if node_type(h)=="bridge" and y in self.native(s,b,h))
        if self.mode=="ordinary":
            r,a,s,b=t
            left=self.native(r,a,x)
            right=self.native(s,1-b,y)
            self.count["visits"]+=len(left)+len(right)
            return sorted(h for h in set(left).intersection(right) if node_type(h)=="bridge")
        r,a,s,b=t
        mid=self.raw(r,a,x)
        return sorted(h for h in mid if node_type(h)=="bridge" and y in self.raw(s,b,h))


def load_base(a,edges):
    mode=a["arm"]
    if mode in ("indexed","ordinary"):
        result=[[{},{}] for _ in range(4)]
        for r,x,y in edges:
            result[r][0].setdefault(str(x),[]).append(y)
            result[r][1].setdefault(str(y),[]).append(x)
    elif mode=="inline":
        result=edges
    else:
        assert not edges
        result=None
    return dict(base=result,arm=mode,epoch=0,labels=[],view=None),len(edges)


def main():
    a=json.loads(sys.stdin.readline())
    read=0; visits=0
    if a["phase"]=="build":
        st,visits=load_base(a,a["legal_edges"])
        ans=dict(state=st,build_edges=visits)
    else:
        raw=open("/snapshot.json","rb").read()
        read=len(raw)
        assert hashlib.sha256(raw).hexdigest()==a["sha"]
        st=json.loads(raw)
        calls=Calls(st["base"],st["arm"])
        if a["phase"]=="fit":
            assert a["epoch"]==st["epoch"]+1
            st["labels"]+=a["legal_labels"]
            surviving=[]
            if st["base"] is not None:
                for (r,o),(s,b) in itertools.product(SIGNS,repeat=2):
                    trial=[r,o,s,b]
                    calls.count["templates"]+=1
                    if all(bool(calls.query(trial,x,y))==truth for x,y,truth in st["labels"]):
                        surviving.append(trial)
            st["view"]=surviving[0] if len(surviving)==1 else None
            st["epoch"]+=1
            ans=dict(state=st,surviving=surviving,counts=calls.count)
        else:
            assert a["phase"]=="apply"
            can=st["epoch"]==a["epoch"] and st["view"] is not None
            result=[]
            for x,y in a["pairs"]:
                if not can or node_type(x)!="source" or node_type(y)!="sink":
                    result.append(None)
                else:
                    hs=calls.query(st["view"],x,y)
                    result.append([bool(hs),hs[0] if hs else None])
            ans=dict(result=result,counts=calls.count)
    ans["read_bytes"]=read
    print(json.dumps(ans,sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main()
