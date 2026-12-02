import base64,hashlib,importlib.util,itertools,json,lzma,sys,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent; prior=P.parent/'p01'
spec=importlib.util.spec_from_file_location('prior',prior/'trial.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
D=[('c','l'),('x','p')];H=[('b','z'),('n','v'),('dz','r'),('k','mg')]
SHA='568783c78e397df5d74b0a826c48d6b351c9bc0a65846fb7e1c82d72c35923e4'
def choose(pool,mode):
    def key(t):
        p,s=t
        a,b=p;k=(s*(4-s) if mode!='consensus' else s)
        return -k,min((ord(x) for x in a+b if ord(x)>127),default=0),a,b
    return [p for same,num in ((False,2),(True,10))
        for p,s in sorted((e for e in pool.items() if (len(e[0][0])==len(e[0][1]))==same),key=key)[:num]]
def main(tmp):
    q=lzma.decompress(base64.b64decode((prior/'results/primary.json.xz.b64').read_bytes()))
    assert hashlib.sha256(q).hexdigest()==SHA
    used={tuple(p) for a in json.loads(q)['arms'].values() for p in a['chosen']}
    S,T=m.prior_pool();assert len(T)==4
    out={};primary={}
    for mode in ('consensus','disagreement','ordinary-sort','withheld'):
        p,w=m.menu('ordinary-sort' if mode=='ordinary-sort' else 'withheld' if mode=='withheld' else 'indexed',S,T)
        p={k:v for k,v in p.items() if k not in used};chosen=choose(p,mode)
        out[mode]=dict(pool=len(p),work=w,chosen=chosen,rank_values=[p[t] for t in chosen])
        primary[mode]=set(chosen)
    assert primary['disagreement']==primary['ordinary-sort']
    delta=len(primary['disagreement']-primary['consensus'])
    gate=delta>=4 and len(primary['consensus'])==len(primary['disagreement'])==12
    pairs=set()
    for mode,a in out.items():
        bought=[];goals=[]
        if gate:
            for p in a['chosen']:
                r=[m.compare(p,f) for f in D];bought.append([p,r])
                v0,v1=map(m.values,r)
                if v0==v1:
                    for i,j in itertools.combinations(range(3),2):
                        x,y=v0[i],v0[j]
                        if None not in (x,y) and x!=y:goals.append([p,[i,j],[x,y]])
        assert len(bought)<=12
        f=Path(tmp)/(mode+'.json');f.write_text(json.dumps(goals,ensure_ascii=True));compiled=json.loads(f.read_text())
        def call(name,frame,epoch):
            if epoch!=2 or frame not in H:return None
            return next((z[2] for z in compiled if z[:2]==name),None)
        for g in compiled:pairs.add(tuple(g[0]))
        a.update(bought=bought,goals=goals,model_bytes=f.stat().st_size,
                 calls=[[g,[call(g[:2],frame,2) for frame in H]] for g in compiled],
                 guards=[call(compiled[0][:2] if compiled else [],H[0],1),
                         call(compiled[0][:2] if compiled else [],('q','h'),2),
                         call([['x','q'],[0,2]],H[0],2)])
    truth=[[p,[m.compare(p,f) for f in H]] for p in sorted(pairs)]
    return dict(prior=SHA,scalars=len(S),excluded=len(used),exclusive_per_primary=delta,decision_gate=gate,arms=out,truth=truth,
                idna=m.idna.__version__,python=list(sys.version_info[:3]))
if __name__=='__main__':
    assert m.idna.__version__=='3.18'
    with tempfile.TemporaryDirectory() as t:print(json.dumps(main(t),sort_keys=True,separators=(',',':')))
