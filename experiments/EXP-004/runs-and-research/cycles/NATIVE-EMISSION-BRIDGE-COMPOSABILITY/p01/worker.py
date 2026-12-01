import json
def emit(x): print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
x=json.loads(input())
def go(g,w):
    j=0
    for a in w:j=g['trans'][j][a]
    return g['out'][j]
def project(w,b):
    if len(w)>7 or set(w)-set('ABDQTV') or 'V' in w[:-1]:return None
    g=x['utf'];v=x['csv']
    if 'V' in w and x['policy']!='no-validity' and go(g,'DQQ')!='O':return 'BYTE'
    if 'T' in w and go(g,'DQQQ')!='O':return None
    p=''.join('A' if t in 'TVB' else t for i,t in enumerate(w) if t!='B' or b[int(i!=0)])
    return go(v,p)
def ans(w,states):
    p={project(w,b) for b in states}
    return next(iter(p)) if len(p)==1 else None
all_h=[[0,0],[0,1],[1,0],[1,1]]
if x['phase']=='fit':
    states=all_h;menu=x['menu'][:];asks=[]
    for _ in range(x['budget']):
        if not menu or len(states)<=1:break
        if x['policy']=='fixed':w=menu[0]
        elif x['policy']=='ordinary':
            # Exact deterministic partition (minimum expected survivors under uniform priors).
            def risk(w):
                labels=[project(w,s) for s in states]
                return sum(labels.count(y)**2 for y in set(labels))
            w=min(menu,key=risk)
        else:
            def score(w):
                vals=[project(w,b) for b in states]
                return sum(1 for j,y in enumerate(vals) for z in vals[:j] if z!=y)
            w=max(menu,key=score)
        if x['policy']!='fixed' and len({project(w,s) for s in states})==1:break
        emit(dict(op='buy',word=w));m=json.loads(input()); menu.remove(w)
        states=[b for b in states if project(w,b)==m['value']]
        asks.append([w,m['value'],states])
    emit(dict(op='snapshot',states=states,asks=asks,epoch=x['epoch']))
else:
    with open('/snapshot.json') as f:s=json.load(f)
    # Old scope may persist; changed scope cannot use this bridge unless deliberately bypassed.
    if s['epoch']!=x['epoch'] and x['policy']!='blind-stale': states=all_h
    else: states=s['states']
    emit(dict(op='predictions',calls=[ans(w,states) for w in x['words']]))
