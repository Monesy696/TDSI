import itertools,json,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
# Topologically ranked training declarations; graph shape is public, method presence/tokens are not.
graph={'A':[],'B':['A'],'C':['A'],'X':[],'Y':['X'],'Z':[]}
tokens={'A':'ka','C':'mc','X':'px','Z':'rz'}
epoch='scope-7'
arms=['indexed','ordinary','fixed','bfs','standalone','stale','overrun','authority']
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def own(t):
    def fn(self,arg):return ['ok',t,arg]
    return fn
def native(g,node,anchor,payload):
    cs={}
    try:
        for k,b in g.items():
            d={'m':own(tokens[k])} if k in tokens else {}
            cs[k]=type(k,tuple(cs[j] for j in b),d)
    except TypeError:return ['impossible']
    root=cs[node]()
    if anchor is not None:
        try:root=super(cs[anchor],root)
        except (TypeError,KeyError):return ['outside']
    m=getattr(root,'m',None)
    return m(payload) if m else ['missing']
def main(iso):
    old=[dict(kind='old',root=k,anchor=None,payload=f'held-{k}') for k in graph]
    js=[({'D':['B','C','X']},'D',[None,'B','C','A','X']),
        ({'F':['Y','B','Z']},'F',[None,'Y','X','B','A','Z']),
        ({'T':['B','C'],'U':['C','B'],'F':['T','U']},'F',[None])]
    terminal=[dict(kind='joint',extensions=e,root=r,anchor=a,payload=f'fresh-{i}-{j}')
              for i,(e,r,an) in enumerate(js) for j,a in enumerate(an)]
    allowed=set()
    def parents(k):return {i for b in graph[k] for i in [b,*parents(b)]}
    for l,r in itertools.permutations(graph,2):
        if r not in parents(l) and l not in parents(r):allowed.add((l,r))
    def step(phase,mode,state=None,cases=None):
        ip=dict(phase=phase,arm=mode,graph=graph,epoch=epoch,mounted=state is not None)
        if cases is not None:ip['cases']=cases
        out=[];trace=[];paid=0;seen=set();snap=iso.HERE/'snapshot.json'
        if state is not None:snap.write_bytes(enc(state));assert snap.stat().st_size<=4096
        def handle(m):
            nonlocal paid
            if m['op'] not in ('old','joint'):out.append(m);return
            assert not out
            if phase=='old':
                k=m['node'];assert m['op']=='old' and k in graph and k not in seen;seen.add(k)
                p={'epoch':epoch,'value':native(graph,k,None,'teach')};paid+=1
            else:
                assert phase=='fit' and m['op']=='joint' and tuple(m['bases']) in allowed
                if paid>=2:p={'deny':'budget'}
                else:
                    g={**graph,'Q':m['bases']};p={'epoch':'scope-5' if mode=='stale' and paid==1 else epoch,'value':native(g,'Q',None,'probe')};paid+=1
            trace.append([m,p,len(enc(m))+len(enc(p))+2]);return p
        iso.child(ip,handle,snap if state is not None else None)
        assert len(out)==1
        return dict(input=ip,output=out[0],ledger=trace,paid=paid,wire=len(enc(ip))+len(enc(out[0]))+2+sum(w[2] for w in trace),snapshot=len(enc(state)) if state else 0)
    init=step('old','teach');assert init['paid']==6
    old_state=init['output']['state'];legacy=step('call','qual',old_state,old)
    truth={t['payload']:native({**graph,**t.get('extensions',{})},t['root'],t['anchor'],t['payload']) for t in old+terminal}
    assert legacy['output']['out']==[truth[t['payload']] for t in old]
    rows={}
    for arm in arms:
        fit=step('fit',arm,old_state)
        act=step('call',arm,fit['output']['state'],old+terminal)
        assert init['paid']+fit['paid']<=8 and init['wire']+legacy['wire']+fit['wire']+act['wire']<=16384
        rows[arm]=dict(fit=fit,call=act)
    return dict(version=list(sys.version_info[:3]),graph=graph,tokens=tokens,truth=truth,init=init,legacy=legacy,arms=rows)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('mrogate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(main(iso)).decode())
