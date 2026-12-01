import json
def send(a):print(json.dumps(a,sort_keys=True,separators=(',',':')),flush=True)
def ask(**r):
    send(r);m=json.loads(input())
    if 'deny' in m:raise Stop(m['deny'])
    return m
class Stop(Exception):pass
x=json.loads(input());A=x['alphabet']
if x['phase']=='eval':
    with open('/snapshot.json') as f:s=json.load(f)
    h=s['graph'];p=[]
    for w in x['tests']:
        if not set(w)<=set(A) or len(w)>7:y=None
        elif h is None:y=1 if s['warm'] and w and 'Q' not in w else None
        else:
            q=0
            for a in w:q=h['trans'][q][a]
            y=h['out'][q]
        p.append(y)
    send(dict(op='prediction',values=p));raise SystemExit
S=[''];E=[''];memory={};inferred={};history=[]
warm=x['warm'];mode=x['mode']
def member(w):
    if len(w)>x['horizon']:
        ask(op='blocked-depth',word=w)
        raise Stop('derived-horizon')
    if w in memory:return memory[w]
    if warm and w and 'Q' not in w:
        inferred[w]=1;v=1
    else:v=ask(op='member',word=w)['value']
    memory[w]=v;return v
def row(w):return tuple(member(w+e) for e in E)
def synth():
    while True:
        M={s:row(s) for s in S}
        key=set(M.values())
        ext=next((s+a for s in S for a in A if row(s+a) not in key),None)
        if ext is not None:S.append(ext);continue
        needed=None
        if mode=='prefix':
            for i,u in enumerate(S):
                for v in S[i+1:]:
                    if M[u]!=M[v]:continue
                    for a in A:
                        if row(u+a)!=row(v+a):
                            needed=next(a+e for e in E if member(u+a+e)!=member(v+a+e));break
                    if needed is not None:break
                if needed is not None:break
        if needed is not None:
            assert needed not in E;E.append(needed);continue
        reps={}
        for s in S:reps.setdefault(M[s],s)
        roots=list(reps.values());index={v:i for i,v in enumerate(reps)}
        h=dict(out=[member(z) for z in roots],trans=[{a:index[row(s+a)] for a in A} for s in roots])
        return roots,h
result=None;failed=None
try:
    for _ in range(12):
        reps,h=synth()
        r=ask(op='conform',graph=h)
        if not r['witness'] and r['witness'] is None:
            result=h;break
        w=r['witness'];note={'word':w,'states_before':len(h['out'])}
        if mode=='prefix':
            extra=[w[:j] for j in range(1,len(w)+1) if w[:j] not in S]
            S.extend(extra);note['edit']=extra;assert extra
        else:
            path=[0]
            for a in w:path.append(h['trans'][path[-1]][a])
            lo,hi=0,len(w)
            y=member(w);assert y!=h['out'][path[-1]]
            while hi-lo>1:
                m=(lo+hi)//2;v=member(reps[path[m]]+w[m:])
                if v==y:lo=m
                else:hi=m
            e=w[hi:];assert e and e not in E
            note['edit']=e;E.append(e)
        history.append(note)
    else:failed='round-limit'
except Stop as e:failed=str(e)
send(dict(op='state',state=dict(graph=result,warm=warm,reason=failed,history=history,inferred=sorted(inferred),prefixes=S,suffixes=E)))
