import hashlib,itertools,json,os,sys,tempfile
from pathlib import Path
from jsonschema import Draft202012Validator
OLD={"type":"object","required":["label","unit","samples","source"],"additionalProperties":False,
 "properties":{"label":{"type":"string","minLength":2,"maxLength":24},"unit":{"enum":["mm","kg","s"]},
 "samples":{"type":"array","items":{"type":"number"},"minItems":1,"maxItems":5},
 "source":{"type":"object","required":["batch"],"additionalProperties":False,"properties":{"batch":{"type":"integer","minimum":0}}},
 "notes":{"type":"string","maxLength":32}}}
PROBES=[[],[1],[True,1],[1,1.0],[[1,2],[2,1]],[{"k":True},{"k":1}],
        [{"r":[2,3],"s":4},{"s":4,"r":[2,3]}],[2,2],[0,"0"]]
TERM=[[False,0],[3,3.0],[[4,5],[5,4]],[{"b":[1,True]},{"b":[1,1]}],
      [{"z":4,"a":1},{"a":1,"z":4}],[[]],["m","m"],[{"t":1},{"t":"1"}]]
OBASE=dict(label="run",unit="mm",samples=[1.5,2],source={"batch":4})
OTERM=[OBASE,OBASE|{'label':'a'},OBASE|{'notes':'note'},OBASE|{'samples':[]},OBASE|{'unit':'bad'},OBASE|{'source':{'batch':-1}}]
def ser(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def typed(x):
    if isinstance(x,bool) or x is None:return (type(x).__name__,x)
    if isinstance(x,(int,float)):return ('number',x)
    if isinstance(x,str):return ('string',x)
    if isinstance(x,list):return ('array',tuple(map(typed,x)))
    return ('object',tuple(sorted((k,typed(v)) for k,v in x.items())))
def loose_arrays(x):
    y=typed(x)
    if y[0]=='array':return ('array',tuple(sorted((loose_arrays(z) for z in x),key=repr)))
    if y[0]=='object':return ('object',tuple(sorted((k,loose_arrays(v)) for k,v in x.items())))
    return y
def predicts(h,x):
    lo,kind=h
    if len(x)<lo:return False
    for a,b in itertools.combinations(x,2):
        same=a==b if kind=='python' else ser(a)==ser(b) if kind=='serial' else loose_arrays(a)==loose_arrays(b) if kind=='unordered' else typed(a)==typed(b)
        if same:return False
    return True
class Ledger:
    def __init__(self,cap,path):self.cap=cap;self.path=path;self.trace=[];self.total=0
    def fits(self,n):return self.total+n<=self.cap
    def move(self,name,packet,quote=None):
        if isinstance(packet,Path):size=packet.stat().st_size;p=packet
        else:
            size=len(packet);p=self.path/'packet';p.write_bytes(packet)
        q=size if quote is None else quote
        assert q>=size
        if not self.fits(q):
            self.trace.append([name,q,0,self.total,None]);return None
        with p.open('rb') as f:raw=os.pread(f.fileno(),size,0)
        assert len(raw)==size
        self.total+=len(raw)
        self.trace.append([name,q,len(raw),self.total,raw.decode()]);return raw
def fixture(root,w):
    root.mkdir();a=root/'old';b=root/'new'
    ob=ser(OLD);nb=ser({"type":"array","minItems":2*w,"uniqueItems":True})
    a.write_bytes(ob);b.write_bytes(nb)
    stamp0=ser({"epoch":0,"old":sha(ob),"role":"validator"})
    stamp1=ser({"epoch":1,"old":sha(ob),"new":sha(nb),"role":"validator"})
    common=3*len(ob)+len(nb)+len(stamp0)+len(stamp1)
    return a,b,common+len(ob)+70
def learn(method,permitted):
    # No source schema, validator instance, terminal data or truth in this callable.
    h=list(itertools.product((0,2),('typed','python','serial','unordered')))
    seq=list(PROBES);obs=[]
    while len(h)>1 and seq:
        def count(p):return sum(predicts(k,p) for k in h)
        p=(min(seq,key=lambda a:max(count(a),len(h)-count(a))) if method=='ordinary'
           else max(seq,key=lambda a:count(a)*(len(h)-count(a))))
        k=count(p)
        if k in (0,len(h)):break
        seq.remove(p)
        r=permitted(p)
        if r is None:break
        h=[z for z in h if predicts(z,r['x'])==r['y']];obs.append(r)
    return h[0] if len(h)==1 else None,obs
def run(root,w,method):
    old,new,cap=fixture(root,w);L=Ledger(cap,root)
    ob=L.move('producer-old-v0',old);p0=L.move('auth-v0',ser({'epoch':0,'old':sha(ob),'role':'validator'}));load=L.move('client-old-initial',old)
    assert sha(ob)==json.loads(p0)['old']==sha(load)
    kept=Draft202012Validator(json.loads(load))
    old0=[kept.is_valid(t) for t in OTERM]
    o=L.move('producer-old-v1',old);n=L.move('producer-new-v1',new);manifest=L.move('auth-v1',ser({'epoch':1,'old':sha(o),'new':sha(n),'role':'validator'}))
    seen=json.loads(manifest);assert seen['role']=='validator' and seen['old']==sha(o) and seen['new']==sha(n)
    assert seen['old']==sha(load)
    if method=='full-recheck':
        b=L.move('client-old-repeat',old);assert b and sha(b)==seen['old'];kept=Draft202012Validator(json.loads(b))
    before=L.total
    side=Draft202012Validator(json.loads(n))
    def obtain(p):
        packet=lambda b:ser({"x":p,"y":b})
        q=max(len(packet(True)),len(packet(False)))
        if not L.fits(q):
            L.trace.append(['native-observation',q,0,L.total,None]);return None
        return json.loads(L.move('native-observation',packet(side.is_valid(p)),q))
    model=None;basis=None;obs=[]
    if method=='source-direct':
        b=L.move('authorized-whole-new-schema',new)
        if b:
            assert sha(b)==seen['new'];model=Draft202012Validator(json.loads(b));basis='native-schema'
    elif method!='only-save':
        basis,obs=learn(method,obtain)
    def ask(v,epoch,role):
        if epoch!=seen['epoch'] or role!=seen['role'] or not isinstance(v,list):return None
        return model.is_valid(v) if model else predicts(basis,v) if basis and basis!='native-schema' else None
    return dict(cap=cap,events=L.trace,total=L.total,old_before=old0,old_after=[kept.is_valid(t) for t in OTERM],
      new=[ask(v,1,'validator') for v in TERM],guards=[ask([],0,'validator'),ask([],1,'draft'),ask({},1,'validator')],
      observed=obs,model=basis,pre_new=before,retained_old_body_bytes=len(load))
def main(tmp):
    worlds={}
    for w in (0,1):
        arms={n:run(Path(tmp)/f'{w}-{n}',w,n) for n in ('retained','ordinary','only-save','full-recheck','source-direct')}
        # Separately observed/scored after all policies finalize; no feedback to policy.
        true=Draft202012Validator({"type":"array","minItems":2*w,"uniqueItems":True})
        worlds[str(w)]=dict(arms=arms,older=[Draft202012Validator(OLD).is_valid(v) for v in OTERM],
        terminal=[true.is_valid(v) for v in TERM])
    return dict(worlds=worlds,old_terms=OTERM,terms=TERM)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:print(ser(main(t)).decode())
