import base64, hashlib,json,lzma,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent
G=P.parents[2]/'W00/gate'
INPUT=P.parent.parent/'NOVEL-EVIDENCE-ECONOMICS/p02/results/primary.json.xz.b64'
PIN='418ecc59c2f238ba9e07075db369740d0642a0a08870f8240501eaf54ed06b6d'
X=[2,3,11,13,19,29,31]; S='cart-v1'
ARMS=[('candidate',True,[7]),('ordinary',True,[7]),('cold',False,[7]),('no_probe',True,[]),
      ('repeat',True,[5]),('stale_receipt',True,[7]),('stale_anchor',True,[7]),('cold_two',False,[7,17])]
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def size(o):return len(enc(o))+1
def prior():
    b=lzma.decompress(base64.b64decode(INPUT.read_bytes()))
    assert sha(b)==PIN
    r,=[r for r in json.loads(b)['rows'] if r['world']=='timely' and r['arm']=='reserve' and r['prior_n']==3]
    allrep={t['req']['buy']:t['rep'] for s in r['stages'] for t in s['transactions']}
    mod=r['stages'][-1]['programs']
    assert mod['R']==['A','K'] and all(r['terminal_contracts'][k] for k in 'OAKR')
    for k,ns in [('A','ac'),('K','k')]:
        assert all(allrep[n]['version']=='v1' for n in ns)
        assert mod[k]==[int(f,16) for n in ns for f in allrep[n]['fields']]
    return dict(O=[3,7,101],A=mod['A'],K=mod['K'],R=mod['R'],scope=S),r['stages'][-1]['snapshot_sha256']
def main(dev):
    full,prior_sha=prior()
    def child(req, snapdata, handler=None):
        with tempfile.TemporaryDirectory() as z:
            dev.HERE=Path(z);(dev.HERE/'learner.py').write_bytes((P/'learner.py').read_bytes())
            snap=dev.HERE/'snapshot.json';snap.write_bytes(enc(snapdata));out=[]
            def cb(msg):
                if 'ask' in msg:
                    assert handler is not None
                    return handler(msg)
                out.append(msg)
            dev.child(req,cb,snap)
            assert len(out)==1;return out[0]
    def o(x):return (3*x+7)%101
    def f(k,x):
        a,b=full[k];return (a*x+b)%101
    def truth(k,x):return o(x) if k=='O' else f('K',f('A',o(x))) if k=='R' else f(k,o(x))
    anchor=child(dict(mode='anchor',x=5),full)
    assert anchor==dict(x=5,r=truth('R',5))
    base={k:full[k] for k in ('O','K','scope')}
    residual=dict(base,rel=dict(**anchor,scope=S))
    z=child(dict(mode='score',xs=X),residual)
    assert z['out']['A']==z['out']['R']==[None]*len(X)
    assert z['out']['O']==[o(x) for x in X] and z['out']['K']==[f('K',o(x)) for x in X]
    rows=[]
    for arm,share,legal in ARMS:
        before=residual if share else base
        if arm=='stale_anchor':before=dict(before,rel=dict(before['rel'],scope='cart-v0'))
        steps=[]
        def reply(m):
            x=m['ask'];assert x==legal[len(steps)]
            ack=dict(a=f('A',o(x)),x=x,scope='cart-v0' if arm=='stale_receipt' else S)
            steps.append(dict(req=m,ack=ack,wire=size(m)+size(ack)));return ack
        after=child(dict(mode='rebuild',arm=arm,legal=legal),before,reply)
        assert len(steps)==len(legal) and sum(t['wire'] for t in steps)<=(160 if arm=='cold_two' else 80)
        final=child(dict(mode='score',xs=X),after['state'])['out']
        assert all(after['state'][k]==before[k] for k in before)
        scores={}
        for k,v in final.items():
            correct=[p==truth(k,x) for p,x in zip(v,X,strict=True)]
            scores[k]=dict(correct=sum(correct),wrong=sum(x is not None and not ok for x,ok in zip(v,correct)),refuse=v.count(None))
        rows.append(dict(arm=arm,before=before,before_bytes=len(enc(before)),before_sha=sha(enc(before)),after=after,output=final,scores=scores,
                         receipt_events=steps,wire=sum(t['wire'] for t in steps),after_bytes=len(enc(after['state']))))
    return dict(prior_pin=PIN,prior_snapshot_sha=prior_sha,anchor=anchor,anchor_mounted_bytes=len(enc(full)),
                terminal_x=X,initial_deprivation=z,rows=rows)
if __name__=='__main__':
    sys.path.insert(0,str(G));d=types.ModuleType('cart_gate');d.__file__=str(G/'run.py')
    exec(compile(Path(d.__file__).read_text(),d.__file__,'exec'),d.__dict__)
    print(enc(main(d)).decode())
