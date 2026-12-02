import json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def p(model,paths,adds,bans):
    active=[path for path,bit in zip(paths,adds) if bit]
    if model=='plain':return bool(active)
    if model=='veto':return bool(active) and not any(bit and ban for bit,ban in zip(adds,bans))
    return any(bit and not ban for bit,ban in zip(adds,bans))
if r['phase']=='fit':
    g=r['g'];paths=[]
    for branch in r['branches']:
        path=[branch]
        while path[-1]!=r['goal']:
            assert len(path)<5 and len(g[path[-1]])==1
            path+=g[path[-1]]
        paths.append(path)
    send(dict(op='commit',model=dict(paths=paths,mode=None,epoch=r['epoch'])))
else:
    s=json.load(open('/snapshot.json'))
    if r['phase']=='extend':
        b=['plain','veto','local'];left=list(r['menu']);arm=r['arm']
        if arm in ('declared','plain','veto'):
            m='local' if arm=='declared' else arm
        else:
            for i in range(2):
                def key(z):
                    pred=[p(k,s['paths'],[1,1],z) for k in b]
                    return (-(len(set(pred))) if arm=='active' else 0,max(pred.count(y) for y in set(pred)),z)
                z=r['menu'][i] if arm=='fixed' else min(left,key=key)
                left.remove(z);send(dict(op='probe',bans=z))
                obs=json.loads(input())
                if obs['epoch']==s['epoch']:b=[k for k in b if p(k,s['paths'],[1,1],z)==obs['present']]
                assert b
            m=b[0] if len(b)==1 else None
        send(dict(op='commit',model=dict(s,mode=m)))
    else:
        out=[]
        for includes,bans in r['terminal']:
            out.append(None if s['mode'] is None else p(s['mode'],s['paths'],includes,bans))
        p1,p2=r['coverage']
        def cov(parts):
            if s['mode']!='local':return None
            if True in parts:return True
            return None if None in parts else False
        send(dict(op='output',predictions=out,coverage=[cov(p1),cov(p2)]))
