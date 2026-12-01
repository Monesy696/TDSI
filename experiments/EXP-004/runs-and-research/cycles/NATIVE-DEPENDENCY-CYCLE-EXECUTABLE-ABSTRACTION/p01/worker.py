import itertools,json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def descend(v,g):
    seen={v};todo=[v]
    while todo:
        w=todo.pop()
        for z in g[w]-seen:seen.add(z);todo.append(z)
    return seen
ns=r['nodes'];g={v:set() for v in ns};now={v:set() for v in ns};known=True
for n,(i,j) in enumerate(r['edges']):
    g[i].add(j)
    if r['arm']=='missing' and n==len(r['edges'])-1:known=False;continue
    send(dict(op='edge',i=n))
    t=json.loads(input())
    if t['scope']!=r['scope']:known=False;continue
    if t['event']=='statement':now[i].add(j)
    else:assert t['event']=='commit'
reach={v:descend(v,g) for v in ns}
scc=sorted(set(tuple(z for z in ns if z in reach[v] and v in reach[z]) for v in ns))
order=None;checked=0
if known:
    if r['arm']=='ordinary':
        for p in itertools.permutations(ns):
            checked+=1
            if all(p.index(j)<p.index(i) for i in p for j in now[i]):
                order=p;break
    elif r['arm']=='flat':
        order=ns
    else:
        todo=set(ns);order=[]
        while todo:
            ready=sorted(v for v in todo if not now[v].intersection(todo))
            checked+=len(todo)
            if not ready:
                order=None;break
            order.append(ready[0]);todo.remove(ready[0])
send(dict(op='program',scc=scc,order=order,complete=known,effort_checks=checked))
