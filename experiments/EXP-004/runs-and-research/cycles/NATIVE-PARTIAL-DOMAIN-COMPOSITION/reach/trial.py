from fractions import Fraction as Q
from hashlib import sha256
from pathlib import Path
from subprocess import check_output
import os,json,sys,tempfile
import sympy as s
from spec import CAP,F,IDS,ARMS,X,OLD,PRIOR_SIZE,PRIOR_SHA,wire

def load():
    blob=Path(__file__).resolve().parent.parent/"results/primary.json"
    raw=blob.read_bytes()
    assert sha256(raw).hexdigest()==PRIOR_SHA
    traces=json.loads(raw)
    selected=[traces[z]["reinvest"] for z in ("complete-a","complete-b")]
    assert sum(r["spent"] for r in selected)==PRIOR_SIZE
    options=[]
    for r in selected:
        key,= [F.unpack(bytes.fromhex(row[-1]))[2:] for row in r["receipt_log"]
               if row[0:2]==[2,"new-outer"] and row[-1]]
        options.append(dict(key=key,node=r["new_node"],parent_sha=r["state_sha"][2]))
    assert options[0]["node"]["value"]==options[1]["node"]["value"]
    return options,len(raw)

def apply(node,x):
    a,b,c,d=node["value"]
    if x in set(map(Q,node["hole"])) or not c*x+d:return "UNDEFINED"
    return str((a*x+b)/(c*x+d))

def persist(p,o):
    b=wire(o)
    with p.open("wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    a=p.read_bytes();assert a==b
    return json.loads(a),len(a),sha256(a).hexdigest()

def run(w,arm,prior,d):
    opts,nraw=prior
    before=[[apply(o["node"],Q(x)) for x in OLD] for o in opts]
    spent=0;log=[];state=None;keep=None;relevant=None;calib=None;bound=None
    diff=set(map(Q,opts[0]["node"]["hole"]))^set(map(Q,opts[1]["node"]["hole"]))
    def buy(phase,k):
        nonlocal spent
        pre=spent;called=pre+F.size<=CAP
        z=check_output([sys.executable,str(Path(__file__).with_name("native.py")),w,str(phase),k],
                        timeout=5) if called else b""
        assert len(z) in (0,F.size)
        spent+=len(z); log.append([phase,k,pre,spent,called,z.hex() or None])
        return F.unpack(z) if z else None
    r=buy(1,"range")
    checks=[]
    if r and r[:2]==(1,2) and r[4:]==(2,1,0,1):
        bound=Q(r[2],r[3])
        for delta in sorted(diff):
            if arm=="ordinary-exact":
                x=s.Symbol("x",real=True)
                hits=s.solveset(x*x + s.Rational(bound.numerator,bound.denominator)
                                - s.Rational(delta.numerator,delta.denominator), x, domain=s.S.Reals)
                ok=hits!=s.S.EmptySet
            elif arm=="open-edge":ok=delta>bound
            else:ok=delta>=bound
            checks.append([str(delta),bool(ok)])
        relevant=any(c[1] for c in checks)
        if relevant or arm=="always-buy":
            chosen=buy(2,"source")
            if chosen and chosen[:2]==(2,2):
                matches=[o for o in opts if tuple(o["key"])==chosen[2:]]
                if len(matches)==1:keep=matches[0]
        if keep is None and not relevant:keep=opts[0]
        if keep is not None and arm!="no-reinvest":
            c=buy(3,"scale")
            if c and c[:2]==(3,2) and c[4:]==(1,1,0,0):calib=c[2:4]
        if keep:
            state,b,h=persist(d/"state.json",dict(offset=str(bound),leaf=keep["node"],affine=calib,
                                               parent_sha=keep["parent_sha"]))
    if not state:b=0;h=None
    def eval_many(cal):
        if not state or (cal and state["affine"] is None):return ["REFUSE"]*len(X)
        result=[]
        for x in map(Q,X):
            y=apply(state["leaf"],x*x+Q(state["offset"]))
            if cal and y!="UNDEFINED":y=str(state["affine"][0]*Q(y)+state["affine"][1])
            result.append(y)
        return result
    after=[[apply(o["node"],Q(x)) for x in OLD] for o in opts]
    return dict(ledger=log,spent=spent,prior_bytes=PRIOR_SIZE,c_lifetime=spent+PRIOR_SIZE,
        old_pre=before,old_post=after,archive_read=nraw,checks=checks,relevant=relevant,
        base=eval_many(False),scaled=eval_many(True),state=state,state_bytes=b,state_hash=h)
if __name__=="__main__":
    prior=load()
    with tempfile.TemporaryDirectory() as p:
        print(wire({w:{a:run(w,a,prior,Path(p)) for a in ARMS} for w in IDS}).decode())
