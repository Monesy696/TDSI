import json,sqlite3,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes())
def start(c):
    d=sqlite3.connect(':memory:',isolation_level=None)
    d.executescript('CREATE TABLE a(x PRIMARY KEY);CREATE TABLE b(y REFERENCES a(x));INSERT INTO a VALUES(1);')
    setup={
      'base':'PRAGMA foreign_keys=1;BEGIN;',
      'late':'PRAGMA foreign_keys=0;BEGIN;PRAGMA foreign_keys=1;',
      'deferred':'PRAGMA foreign_keys=1;BEGIN;PRAGMA defer_foreign_keys=1;',
      'reset':'PRAGMA foreign_keys=1;BEGIN;PRAGMA defer_foreign_keys=1;COMMIT;BEGIN;'}
    d.executescript(setup[c]);return d
def trial(c,v,fix=None):
    d=start(c);result='statement'
    try:
        if fix=='before':d.execute('INSERT INTO a VALUES (?)',(v,))
        d.execute('INSERT INTO b VALUES (?)',(v,))
        if fix=='after':d.execute('INSERT INTO a VALUES (?)',(v,))
        result='commit';d.commit();result='ok'
        if fix is not None:
            assert d.execute('SELECT y FROM b').fetchall()==[(v,)]
            assert not d.execute('PRAGMA foreign_key_check').fetchall()
    except sqlite3.IntegrityError:pass
    d.close();return result
truth=[trial(k,v) for k,v in r['tasks']]
s={}
for key,u in r['arms'].items():
    assert u['prequalified'] and [a for a,b in u['first']]==truth[:6]
    dst={}
    assert len(u['final'])==len(truth)
    for (ctx,v),(event,fix),expected in zip(r['tasks'],u['final'],truth):
        row=dst.setdefault(ctx,dict(exact=0,wrong=0,refuse=0,plan_ok=0,plan_wrong=0,plan_refuse=0,unnecessarily_early=0))
        row['refuse' if event is None else 'exact' if event==expected else 'wrong']+=1
        if v!=1:
            if fix is None:row['plan_refuse']+=1
            else:
                good=trial(ctx,v,fix)=='ok';row['plan_ok' if good else 'plan_wrong']+=1
                row['unnecessarily_early']+=int(good and fix=='before' and expected!='statement')
    wire=0
    for z in u['ledger']:
        assert z['reply']['event']==trial(z['req']['context'],123)
        c=sum(len(json.dumps(z[k],sort_keys=True,separators=(',',':')).encode())+1 for k in ('req','reply'))
        assert c==z['bytes'];wire+=c
    s[key]=dict(contexts=dst,wire=wire,probes=[z['req']['context'] for z in u['ledger']],saved_bytes=u['bytes'])
assert s['typed']==s['ordinary']
print(json.dumps(dict(host=r['engine'],audit=sqlite3.sqlite_version,arms=s),indent=2,sort_keys=True))
