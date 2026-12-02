from fractions import Fraction as F
from math import sqrt
from graph import digest

CAPS=(1,3,21)

def safe(bits):
    n=len(bits); s=sum(bits)
    if n<20: return False
    r=s/n; z=1.959963984540054
    lo=(r+z*z/(2*n)-z*sqrt(r*(1-r)/n+z*z/(4*n*n)))/(1+z*z/n)
    return 20*s>=17*n and lo>=.60

def tscore(bits, weighted):
    s=sum(bits); n=len(bits)
    return F(s+2,4+s+2*(n-s)) if weighted else F(s+2,4+n)

class Authority:
    def __init__(self,spec,edges,txn):
        self._s,self._g,self._txn=spec,edges,txn
        self.bits={}
        self.cert={}
        self.vers={k:1 for k in ("A","B","C")}
        self.debits=[0]*3
        self.trace=[]
        self.health=None
        self.piece=None
        self.receipt=None
        self.cap=None

    def valid_chain(self,path):
        return int(all(b in self._g.get(a,()) for a,b in zip(path,path[1:])))

    def pay(self,epoch,amt,action):
        if self.debits[epoch]+amt>CAPS[epoch] or sum(self.debits)+amt>25:
            self.trace.append(["budget_reject",action])
            return False
        self._txn(epoch,amt,action)
        self.debits[epoch]+=amt
        return True

    def seed(self):
        for k,q in self._s["triples"].items():
            self.bits[k]=[self.valid_chain(q["prefix"]+[x]) for x in q["history"]]
            self.cert[k]=safe(self.bits[k])
        assert all(self.cert.values())
        return self.bits.copy()

    def review(self,k):
        if not self.pay(0,1,"review:"+k): return False
        q=self._s["triples"][k]
        path=q["prefix"]+[q["review"]]
        v=self.valid_chain(path)
        self.bits[k]=self.bits[k]+[v]
        assert self.trace==[]
        self.cert[k]=safe(self.bits[k])
        self.trace.append(["review",k,path,v,self.bits[k],dict(self.cert)])
        return True

    def change(self):
        for k in self._s["revoke"]:
            self.cert[k]=False; self.vers[k]+=1
            self.trace.append(["revoked",k,self.vers[k]])

    def offer(self):
        out=[]
        for k in self._s["events"]:
            ds=[(j,0 if k in self._s["stale"] else 1) for j in self._s["deps"][k]]
            rid=digest([self._s["raw"],k,ds])
            out.append([k,rid,ds,1,2])
        return out

    def legal(self,packet):
        return all(self.cert[k] and self.vers[k]==v for k,v in packet[2])

    def buy(self,packet):
        if packet not in self.offer() or not self.legal(packet) or not self.pay(1,2,"suffix:"+packet[0]):
            self.trace.append(["purchase_refused",packet[0]])
            return None
        route=packet[0]; owner=self._s["owner"][route]
        aliases=self._s["triples"][owner]
        edges=[n for n in sorted(aliases["train"]+aliases["hold"]) if n in self._g[aliases["prefix"][1]]]
        payload=[route,packet[1],owner,packet[2],edges]
        self.trace.append(["receipt",payload])
        self.receipt=payload
        return payload

    def prefix(self,piece,receipt):
        route,_,owner,deps,_=receipt
        if receipt!=self.receipt or any(not self.cert[k] or self.vers[k]!=v for k,v in deps):
            return None
        if piece!=self._s["triples"][owner]["prefix"] or not self.valid_chain(piece):
            return None
        self.trace.append(["actual_prior_call",owner,self.vers[owner],piece])
        return piece

    def deploy(self,receipt,piece):
        if not self.pay(2,1,"deploy:"+receipt[0]): return None
        piece=self.prefix(piece,receipt)
        if not piece: return None
        q=self._s["triples"][receipt[2]]
        allow=set(receipt[-1]); bits=[]
        results=[]
        for x in q["train"]:
            if not self.pay(2,1,"validate:"+receipt[0]+":"+str(x)): break
            path=piece+[x] if x in allow else None
            passed=self.valid_chain(path) if path else 0
            bits.append(passed); results.append([x,path,passed])
        self.trace.append(["independent_full_path",receipt[0],results,safe(bits)])
        if safe(bits):
            self.cap=[receipt[0],piece,sorted(allow)]
        return self.cap
