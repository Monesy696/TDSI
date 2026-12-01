import itertools,json
from collections import Counter
def send(z):print(json.dumps(z,sort_keys=True,separators=(',',':')),flush=True)
def obtain(**q):send(q);return json.loads(input())
x=json.loads(input());phase=x['phase'];arm=x['arm']
if x['mounted']:
    with open('/snapshot.json') as f:s=json.load(f)
else:s={}
def lin(g,v,model):
    if model in ('bfs','dfs'):
        out=[];todo=[v]
        while todo:
            k=todo.pop(0)
            if k in out:continue
            out.append(k)
            todo=(todo+g[k]) if model=='bfs' else (g[k]+todo)
        return out
    preds=[]
    for p in g[v]:
        t=lin(g,p,model)
        if t is None:return None
        preds.append(t)
    q=preds+[g[v][:]];out=[v]
    while any(q):
        q=[t for t in q if t]
        nxt=next((t[0] for t in q if all(t[0] not in o[1:] for o in q)),None)
        if nxt is None:return None
        out.append(nxt);q=[t[1:] if t[0]==nxt else t for t in q]
    return out
def owner(g,receiver,anchor,model,t,tag,local=False):
    if local and anchor is not None:
        g=s['graph'];receiver=anchor
    order=lin(g,receiver,model)
    if order is None:return ['impossible']
    if anchor is not None:
        if anchor not in order:return ['outside']
        order=order[order.index(anchor)+1:]
    winner=next((t[z] for z in order if z in t),None)
    return ['missing'] if winner is None else ['ok',winner,tag]
old=x['graph']
if phase=='old':
    tab={};direct={}
    for k,b in old.items():
        q=obtain(op='old',node=k)['value'];assert q[0] in ('ok','missing')
        t=q[1] if q[0]=='ok' else None;tab[k]=t
        if t is not None and (not b or tab[b[0]]!=t):direct[k]=t
    send(dict(op='snapshot',state={'graph':old,'labels':direct,'previous':tab,'epoch':x['epoch'],'chosen':None}))
elif phase=='fit':
    names=['dfs','bfs','c3'];pool=[]
    for u,v in itertools.permutations(old,2):
        if v not in lin(old,u,'dfs') and u not in lin(old,v,'dfs'):
            gg={**old,'Q':[u,v]}
            pool.append(((u,v),{k:tuple(owner(gg,'Q',None,k,s['labels'],'probe')) for k in names}))
    if arm=='authority':names=['c3']
    else:
        for k in range(2):
            if len(names)<=1:break
            def rank(pair):
                cell=pair[1]
                if arm=='ordinary':
                    worst=max(sum(cell[a]==key for a in names) for key in [cell[z] for z in names])
                else:
                    worst=max(Counter(cell[a] for a in names).values())
                return worst,pair[0]
            item=min(pool,key=(lambda p:p[0]) if arm=='fixed' else rank);pool.remove(item)
            q=obtain(op='joint',bases=item[0])
            if q['epoch']==s['epoch']:names=[n for n in names if item[1][n]==tuple(q['value'])]
    if arm=='overrun':
        q=obtain(op='joint',bases=pool[0][0]);assert q=={'deny':'budget'}
    z=names[0] if len(names)==1 else None
    if arm=='bfs':z='bfs'
    send(dict(op='snapshot',state={**s,'chosen':z,'surviving':names}))
else:
    seq=[]
    for c in x['cases']:
        if c['kind']=='old':
            g=old;method='dfs'
        else:
            g={**old,**c['extensions']};method=s['chosen'] if s['epoch']==x['epoch'] else None
        if method is None:seq.append(None)
        else:seq.append(owner(g,c['root'],c['anchor'],method,s['labels'],c['payload'],arm=='standalone' and c['kind']!='old' and c['anchor'] is not None))
    send(dict(op='answer',out=seq))
