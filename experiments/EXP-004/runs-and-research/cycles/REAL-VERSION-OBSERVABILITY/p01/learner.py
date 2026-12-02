import itertools,json
req=json.loads(input())
old=json.load(open('/snapshot.json'))
s,f=[r[0] for r in old['edges']]
def old_probe(t):
    value=old['offset']
    for at,_,new in old['edges']:
        if t>=at:value=new
    return value
def score(p,t):
    if req['arm']=='shift':
        return old_probe(t-p[0])
    a,b=p
    return old['edges'][0][2] if s+a<=t<f+b else old['offset']
def emit(msg):
    print(json.dumps(msg,separators=(',',':')),flush=True)
shifts=(-3600,0,3600)
pairs=list(itertools.product(shifts,repeat=2)) if req['arm']=='independent' else [(i,i) for i in shifts]
menu=[s-3600] if req['limited'] else [s-3600,s]
steps=0; trace=[]
while len(pairs)>1 and menu:
    ranked=[]
    for t in menu:
        left=sum(score(h,t)==old['offset'] for h in pairs)
        steps+=len(pairs)
        if 0<left<len(pairs):
            ranked.append((-left*(len(pairs)-left),t))
    if not ranked:break
    _,t=min(ranked)
    menu.remove(t)
    emit({'op':'query','t':t})
    ans=json.loads(input())
    if not ans['ok']:raise ValueError('denied lawful request')
    pairs=[p for p in pairs if score(p,t)==ans['offset']]
    trace.append([t,len(pairs)])
emit({'op':'commit','program':list(pairs[0]) if len(pairs)==1 else None,
      'remaining':pairs,'score_calls':steps,'trace':trace})
