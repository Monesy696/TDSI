import json,sqlite3,sys
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes());db=sqlite3.connect(':memory:')
def answer(mode,a,b,k):
    tup=lambda s:','.join('('+str(v)+')' for v in s)
    f={'bag':'SUM(y)','set':'SUM(DISTINCT y)','hybrid':'SUM(y)+(COUNT(y)>=4)'}[mode]
    return db.execute('WITH a(y) AS (VALUES '+tup(a+k)+'), b(y) AS (VALUES '+tup(b+k)+') SELECT (SELECT '+f+' FROM a)-(SELECT '+f+' FROM b)').fetchone()[0]
data=[]
for i in range(48):
    a=[20+(i%7),27+(i%7)];b=[30+(i%7)]
    if i%3:b.extend([36+(i%7)]*(2 if i%3==1 else 1))
    k=[44+(i%4),45+(i%3)] if not i%2 else [a[0],b[0]]
    data.append((a,b,k))
result={}
assert x['sqlite']==sqlite3.sqlite_version
encode=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
assert x['terminal_input_bytes']==len(encode([[a,b,set(k).isdisjoint(set(a+b))] for a,b,k in data]))
for eng,arms in x['arms'].items():
    vals=[answer(eng,a,b,k) for a,b,k in data];row={}
    for name,v in arms.items():
        assert len(v['ledger'])==2
        total=0
        for rec in v['ledger']:
            assert answer(eng,rec['request']['x'],[0],[])==rec['reply']['value']
            cost=len(encode(rec['request']))+len(encode(rec['reply']))+2;total+=cost
            assert (cost,total)==(rec['bytes'],rec['total'])
        assert len(v['prediction']['out'])==48
        cnt={}
        for idx,p in enumerate(v['prediction']['out']):
            label='disjoint' if idx%2==0 else 'overlap'
            s=cnt.setdefault(label,{'exact':0,'wrong':0,'refuse':0})
            s['refuse' if p is None else 'exact' if p==vals[idx] else 'wrong']+=1
        row[name]=dict(counts=cnt,bytes=total,probe=v['ledger'][1]['request']['x'],chosen=v['commit']['program']['type'],persistent_bytes=v['persistent_bytes'])
    if eng=='hybrid':assert row['spread']['counts']['disjoint']['wrong']>0
    else:assert sum(g['wrong'] for g in row['spread']['counts'].values())==0
    assert row['fixed']['chosen'] is None and row['spread']['counts']==row['ordinary']['counts']
    result[eng]=row
print(json.dumps(dict(sqlite=x['sqlite'],terminal=x['probe_count'],terminal_input_bytes=x['terminal_input_bytes'],results=result),indent=2,sort_keys=True))
