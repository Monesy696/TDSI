import hashlib,json,sys,tempfile,types
from pathlib import Path
from itertools import product
P=Path(__file__).resolve().parent
G=P.parents[1]/'W00/gate'
FORE=[
    [['a','b','i'],['c','j'],['k']],
    [['a','b','i'],['d','j'],['k']],
    [['a','b','i'],['c','d'],['j','k']],
    [['a','b','i'],['j'],['k']],
]
NAMES=['A','B','AB','none','stale']
FIELDS={'a':[37],'b':[43],'c':[69],'d':[13],'i':[29,19],'j':[71,83],'k':[23,31]}
ANCHORS=dict(zip('abcdijk',[4,8,10,5,9,12,9]))
GR=dict(A='ac',B='bd',I='i',J='j',K='k')
Q=[(k,x) for k in 'OABIJK' for x in (17,43,61,87)]
CAPS=[540,650]
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def wire(x):return len(enc(x))+1
def packet(x,version='v1'):
    return dict(key=x,version=version,fields=[f'{i:02x}' for i in FIELDS[x]],anchors=[[i,(3*i+7)%101] for i in range(ANCHORS[x])])
PRICES={k:wire({'buy':k})+wire(packet(k)) for k in FIELDS}
COEFF={k:[x for p in g for x in FIELDS[p]] for k,g in GR.items()}
def truth(k,x):
    t=(3*x+7)%101
    return t if k=='O' else (COEFF[k][0]*t+COEFF[k][1])%101
def launch(iso,w,arm,cap):
    sched=FORE[min(w,2) if w==4 else w]
    snap=iso.HERE/'snapshot.json'
    s=dict(verified=[3,7,101],have={},menus=[],left=cap,cap=cap,expired=[])
    stages=[]
    for p,menu in enumerate(sched):
        snap.write_bytes(enc(s)); before=s; t=[]; nxt=None; attempts=None; states=None
        def handle(m):
            nonlocal nxt,attempts,states
            if 'commit' in m:nxt=m['commit'];attempts=m['attempts'];states=m['lookahead_states'];return
            k=m['buy'];assert k in menu and k not in [v['req']['buy'] for v in t] and len(t)<2
            rep=packet(k,'v0' if w==4 and k=='c' else 'v1')
            cost=wire(m)+wire(rep)
            assert cost==PRICES[k] and sum(x['wire'] for x in t)+cost<=min(380,before['left'])
            t.append(dict(req=m,rep=rep,wire=cost));return rep
        iso.child(dict(mode='work',stage=p,arm=arm,menu=menu,forecasts=FORE,prices=PRICES),handle,snap)
        assert nxt is not None and attempts==len(t) and nxt['left']==before['left']-sum(x['wire'] for x in t)
        assert len(enc(nxt))<=8192
        assert nxt['have']==(before['have']|{r['req']['buy']:r['rep'] for r in t if r['rep']['version']=='v1'})
        stages.append(dict(menu=menu,transactions=t,stored=len(enc(nxt)),lookahead=states,snapshot_sha256=sha(enc(nxt))))
        s=nxt
    snap.write_bytes(enc(s)); outs=[]
    iso.child(dict(mode='terminal',qs=Q),lambda r:outs.extend(r['out']),snap)
    correct=list(v==truth(k,x) for v,(k,x) in zip(outs,Q,strict=True))
    qg={k:all(f for f,(a,_x) in zip(correct,Q) if a==k) for k in 'OABIJK'}
    return dict(world=NAMES[w],arm=arm,cap=cap,stages=stages,output=outs,terminal_contracts=qg,
       net=sum(qg[k] for k in GR)-int(not qg['O']),wrong=sum(v is not None and not k for v,k in zip(outs,correct)),
       refused=outs.count(None),bytes_paid=cap-s['left'],expired=len(s['expired']))
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('byte_gate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d);(iso.HERE/'learner.py').write_bytes((P/'learner.py').read_bytes())
        rows=[launch(iso,w,a,c) for c,w,a in product(CAPS,range(5),['reserve','no-reserve','bayes','robust'])]
        print(enc(dict(forecast=FORE,prices=PRICES,questions=Q,rows=rows,terminal=[truth(k,x) for k,x in Q])).decode())
