# Appended to the frozen generic P01 interpreter prefix, without any P01 model.
if r['phase']=='fit':
    base=json.load(open('/snapshot.json'))
    m=dict(atoms=base['atoms'],direction={},unary=base['unary'],binary=base['binary'],scope=r['scope'])
    obs={q:ask(q) for q in r['legal']}
    bank={}; nwork=0
    for q,out in obs.items():
        if q.startswith('turn '):continue
        v,*tail=q.split(); u=m['atoms'][v][0];d=m['atoms']['turn '+tail[-1]][0]
        if mode=='ordinary':
            raw=list(itertools.product((0,1),repeat=len(out)));nwork+=len(raw)
            fits=[p for p in raw if [(u,d)[i] for i in p]==out]
        else:
            nwork+=len(out);fits=[tuple((u,d).index(t) for t in out)] if all(t in (u,d) for t in out) else []
        key=' '.join(tail)
        if len(fits)==1:bank.setdefault(key,[]).append(fits[0])
    m['direction']={k:list(vs[0]) for k,vs in bank.items() if all(x==vs[0] for x in vs)}
    shields=[m['direction'].get(leader+' left')==m['direction'].get(leader+' right')!=None
             for leader in ('opposite',)]
    plain=m['direction'].get('left')==m['direction'].get('right')!=None
    raw=obs['turn around left'];left=m['atoms']['turn left'];rt=m['atoms']['turn right']
    rpts=[i for i in range(1,9) if i*left==raw]
    m['atoms']['turn around left']=raw
    if mode!='separate' and all(shields) and plain and len(rpts)==1 and 'around left' in m['direction']:
        m['direction']['around right']=m['direction']['around left']
        m['atoms']['turn around right']=rt*rpts[0]
    println(dict(op='commit',program=m,bridge=bool('around right' in m['direction']),fit_work=nwork+8,
                 admitted_siblings=[plain,*shields],prior_atoms=len(base['atoms'])))
else:
    m=json.load(open('/snapshot.json'));calls=[0]
    result=[evalq(q,m,calls) if m['scope']==r['scope'] else None for q in r['items']]
    println(dict(op='predictions',out=result,calls=calls[0]))
