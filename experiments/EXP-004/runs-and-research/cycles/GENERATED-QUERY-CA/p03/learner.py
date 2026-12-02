import itertools,json
req=json.loads(input())
old=json.load(open('/snapshot.json'))['program']
corners=325  # bits 0,2,6,8
def signature(x):
    if x&16 or x.bit_count()!=3:
        return None
    points=[divmod(i,3) for i in range(9) if x>>i&1]
    if sorted(sum((u-v)**2 for u,v in zip(p,q)) for p,q in itertools.combinations(points,2))!=[1,4,5]:
        return None
    return 0 if (x&corners).bit_count()==2 else 1
def legal(x):
    return not req['corners_only'] or (x&corners).bit_count()>=2
def base(x):
    c=x>>4&1
    return old[9*c+x.bit_count()-c]
def send(x):
    print(json.dumps(x),flush=True)
mode=req['mode']
hyp=list(itertools.product((0,1),repeat=2))
scans=fit_calls=0
events=[]
for step in range(2):
    if len(hyp)==1:
        break
    if mode=='fixed':
        x=(13,7)[step]
        if not legal(x):continue
    else:
        options=[]
        for x in ((13,41) if mode=='quotient' else range(512)):
            scans+=1
            if not legal(x):continue
            k=signature(x)
            if k is None: continue
            m=sum(p[k] for p in hyp)
            if 0<m<len(hyp):
                options.append((-(m*(len(hyp)-m)),x))
        if not options:break
        _,x=min(options)
    send({'op':'probe','x':x})
    v=json.loads(input())
    if not v['ok']:raise ValueError('denied probe')
    k=signature(x)
    b=base(x)
    fit_calls+=1
    hyp=[p for p in hyp if v['bit']==(b if k is None else b^p[k])]
    events.append([x,len(hyp)])
send({'op':'commit','program':hyp[0] if len(hyp)==1 else None,
      'remaining':hyp,'examined_masks':scans,'fit_calls':fit_calls,'remaining_trace':events})
