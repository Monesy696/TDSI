import bisect,itertools,json
def emit(x):
    print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
r=json.loads(input())
a=r['arm'];scope=r['scope']
snap=json.load(open('/snapshot.json'))
def ask(key):
    emit({'op':'read','key':key})
    p=json.loads(input())
    return p['values'] if p.get('ok') and p.get('scope')==scope and p.get('key')==key else None
local=snap.get('orange') if snap.get('scope')==scope else None
valid=local is not None
orange=local if valid else ask('orange')
blue=ask('blue') if orange is not None else None
data=ask('topology') if valid and blue is not None and a!='save' else None
out=None; cost=0
if data is not None:
    out=[]
    for d in r['days']:
        ids=set(orange[d]+blue[d])
        for cutoff in r['cutoffs']:
            for direction in (0,1):
                first,second=[[v for v in data[str(2*direction+k)] if v[1] in ids] for k in (0,1)]
                count=0; best=None
                if a=='ordinary':
                    second.sort(key=lambda x:x[2])
                    times=[v[2] for v in second]
                    suffix=[None]*(len(second)+1)
                    for j in range(len(second)-1,-1,-1):
                        q=second[j]; pair=(q[3],q[2],q[0])
                        suffix[j]=min(pair,suffix[j+1]) if suffix[j+1] is not None else pair
                        cost+=1
                    for p in first:
                        if p[2]<cutoff:continue
                        k=bisect.bisect_left(times,p[3]+300);cost+=1
                        count+=len(second)-k
                        if k<len(second):
                            y,z,trip=suffix[k];cand=(y,p[2],p[3],z,p[0],trip)
                            best=min(cand,best) if best is not None else cand
                else:
                    for p,q in itertools.product(first,second):
                        if p[2]<cutoff:continue
                        cost+=1
                        if q[2]<p[3]+300:continue
                        count+=1
                        cand=(q[3],p[2],p[3],q[2],p[0],q[0])
                        best=min(cand,best) if best is not None else cand
                out.append([count,list(best[:4]) if best else None])
emit({'op':'commit','results':out,'old_local_calls':len(orange) if valid and data is not None else 0,
      'old_recheck_available':orange is not None,'inner_work_counter':cost})
