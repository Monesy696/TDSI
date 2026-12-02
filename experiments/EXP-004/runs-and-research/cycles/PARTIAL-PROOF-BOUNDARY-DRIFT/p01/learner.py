import collections,json,sys
from pathlib import Path
def rx():return json.loads(sys.stdin.readline())
def tx(x):print(json.dumps(x,separators=(',',':'),ensure_ascii=True),flush=True)
def path(l,par):
    while l is not None:
        yield l;l=par[l]
def evaluate(l,k,par,values,unknown=frozenset()):
    witness=[]
    for n in path(l,par):
        witness.append(n)
        if (n,k) in unknown:return None,witness
        if k not in values[n]:continue
        v=values[n][k]
        return [None if v=='∅∅∅' else v,n],witness
    return [None,None],witness
r=rx()
if r['phase']=='learn':
    p=r['par'];keys=r['keys']; vals=r['vals']
    proof={l:{k:evaluate(l,k,p,vals) for k in keys} for l in p}
    tx(dict(commit=dict(par=p,keys=keys,vals=vals,proof=proof,version=r['version'])))
elif r['phase']=='adapt':
    old=json.loads(Path('snapshot.json').read_text())
    assert old['version']==r['from'] and old['par']==r['par']
    c={tuple(x) for x in r['changed']}
    affected=set();arm=r['arm'];checks=0
    if arm=='reverse':
        rev=collections.defaultdict(list)
        for l,names in old['proof'].items():
            for k,(val,witness) in names.items():
                for n in witness:rev[n,k].append((l,k));checks+=1
        for k in sorted(c):affected.update(rev[k]);checks+=1
    else:
        for l,names in old['proof'].items():
            for k,(v,witness) in names.items():
                deps=witness if arm=='ordinary' else [v[1]] if v[1] is not None else []
                checks+=len(deps)
                if any((n,k) in c for n in deps):affected.add((l,k))
    vals=old['vals']
    unknown=set(c);reads=[]
    for n,k in sorted(c):
        tx(dict(query=[n,k]));ack=rx()
        if ack.get('version')!=r['version'] or ack.get('status')!='ok':continue
        if ack['value'] is None:vals[n].pop(k,None)
        else:vals[n][k]=ack['value']
        unknown.remove((n,k));reads.append([n,k])
    out={}
    for l,names in old['proof'].items():
        out[l]={}
        for k,(v,_w) in names.items():
            out[l][k]=evaluate(l,k,old['par'],vals,unknown)[0] if (l,k) in affected else v
    tx(dict(commit=dict(version=r['version'],out=out,checked=checks,affected=sorted(affected),receipts=reads)))
else:
    f=json.loads(Path('snapshot.json').read_text())
    assert f['version']==r['version']
    tx(dict(out=[f['out'][l][k] for l,k in r['cases']]))
