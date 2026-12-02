import itertools,json
r=json.loads(input()); mode=r['arm']
def println(x):
    print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def ask(q):
    println({'op':'query','in':q})
    x=json.loads(input())
    return x['out'] if x['ok'] else None
def dirkey(x):
    t=x.split()
    return ' '.join(t[1:])
def evalq(q,m,work):
    if mode=='literal':
        return m['lookup'].get(q)
    work[0]+=1
    for word in m['binary']:
        sep=' '+word+' '
        if sep in q:
            parts=q.split(sep)
            if len(parts)!=2:return None
            children=[evalq(p,m,work) for p in parts]
            if None in children:return None
            return [v for i in m['binary'][word] for v in children[i]]
    words=q.split()
    if words[-1] in m['unary']:
        seq=evalq(' '.join(words[:-1]),m,work)
        return None if seq is None else seq*m['unary'][words[-1]]
    if q in m['atoms']:
        return m['atoms'][q]
    s=m['direction'].get(dirkey(q))
    a=m['atoms'].get(words[0]); d=m['atoms'].get('turn '+words[-1])
    if s is None or a is None or d is None:return None
    return [x for i in s for x in (a,d)[i]]
if r['phase']=='atoms':
    obs={q:ask(q) for q in r['items']}
    println({'op':'commit','atoms':{q:x for q,x in obs.items() if x is not None}})
elif r['phase']=='operators':
    a=json.load(open('/snapshot.json'))['atoms']
    model=dict(atoms=a,direction={},unary={},binary={},scope=r['scope'])
    if mode=='literal':model['lookup']=dict(a)
    w=0;reads=0
    for fmt,qs in r['groups']:
        examples=[(q,ask(q)) for q in qs]
        if mode=='literal':
            model['lookup'].update(examples)
            continue
        if fmt=='dir':
            _,out=examples[0]; k=dirkey(qs[0])
            def slots(q):
                return [a[q.split()[0]][0],a['turn '+q.split()[-1]][0]]
            if mode=='ordinary':
                candidates=list(itertools.product((0,1),repeat=len(out)));w+=len(candidates)
            else:
                base=slots(qs[0]);candidates=[tuple(base.index(x) for x in out)];w+=len(out)
            valid=[r for r in candidates if all([slots(q)[i] for i in r]==v for q,v in examples)]
            if len(valid)==1:model['direction'][k]=valid[0]
            reads+=2*len(examples)
        elif fmt=='repeat':
            suffix=qs[0].split()[-1]
            c=[i for i in range(1,5) if all(a[q.split()[0]]*i==out for q,out in examples)]
            w+=4;reads+=len(examples)
            if len(c)==1:model['unary'][suffix]=c[0]
        else:
            link=qs[0].split()[1]
            possible=((0,1),(1,0));w+=2;reads+=2*len(examples)
            valid=[k for k in possible if all([x for i in k for x in a[q.split()[i*2]]]==v for q,v in examples)]
            if len(valid)==1:model['binary'][link]=valid[0]
    println({'op':'commit','program':model,'fit_work':w,'atom_dependencies':reads})
else:
    m=json.load(open('/snapshot.json')); counter=[0]
    preds=[None if r['scope']!=m['scope'] else evalq(x,m,counter) for x in r['items']]
    println({'op':'predictions','out':preds,'calls':counter[0]})
