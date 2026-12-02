import itertools,json,sqlite3,sys
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes());out={}
def accepted(nodes,edges,p):
    c=sqlite3.connect(':memory:',isolation_level=None)
    c.execute('PRAGMA foreign_keys=1')
    for t in nodes:
        rr=[(j,k) for i,j,k in edges if i==t]
        c.execute('CREATE TABLE '+t+'(r INTEGER PRIMARY KEY'+''.join(', link'+j+' INTEGER' for j,k in rr)+''.join(', FOREIGN KEY(link'+j+') REFERENCES '+j+'(r)'+(' DEFERRABLE INITIALLY DEFERRED' if k else '') for j,k in rr)+')')
    c.execute('BEGIN')
    try:
        for v in p:
            size=sum(a==v for a,b,d in edges)+1
            c.execute('INSERT INTO '+v+' VALUES ('+','.join(['776']*size)+')')
        c.commit()
        assert all(c.execute('SELECT r FROM '+t).fetchone()==(776,) for t in nodes)
        z=True
    except sqlite3.IntegrityError:
        c.rollback()
        assert all(c.execute('SELECT count(*) FROM '+t).fetchone()==(0,) for t in nodes)
        z=False
    c.close();return z
for name,r in x['results'].items():
    ns=r['nodes'];es=r['edges']
    possible=[list(p) for p in itertools.permutations(ns) if accepted(ns,es,p)]
    d={};cost=lambda q:len(json.dumps(q,sort_keys=True,separators=(',',':')).encode())+1
    for k,n in r['arms'].items():
        p=n['program']['order'];natives=n['terminal'];ledger=n['trace']
        for s in ledger:
            assert s['bytes']==cost(s['req'])+cost(s['reply'])
            assert s['reply']['event']==('commit' if es[s['req']['i']][2] else 'statement')
        if k in ('typed','ordinary'):
            assert (p in possible) if possible else p is None
            if k=='typed' and possible:
                g=n['program']['bundles']
                assert [v for group in g for v in group]==p
                assert sorted(map(sorted,g))==n['program']['scc']
        elif k in ('missing','stale'):assert p is None and not n['program']['complete']
        elif k=='flat':assert p==list(ns)
        assert len(natives)==len(x['terminal_keys'])
        for z,i in zip(natives,x['terminal_keys']):
            if p is None:assert z is None
            else:
                assert (z['stage']=='ok')==(p in possible) and not z['integrity']
                assert z['rows']==([[[i]] for _ in ns] if z['stage']=='ok' else [[] for _ in ns])
        d[k]=dict(order=p,status='refuse' if p is None else 'commit' if p in possible else 'rollback',
                  receipts=len(ledger),wire=sum(s['bytes'] for s in ledger),stored=n['stored'],effort=n['program']['effort_checks'])
    assert r['arms']['typed']['program']['scc']==r['arms']['ordinary']['program']['scc']
    out[name]=dict(exhaustive_native_schedules=len(possible),tested_permutations=len(list(itertools.permutations(ns))),
                   scc=r['arms']['typed']['program']['scc'],arms=d)
print(json.dumps(dict(host=x['sqlite'],audit=sqlite3.sqlite_version,worlds=out),sort_keys=True,indent=2))
