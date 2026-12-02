"""Separate SQLite arithmetic, ledger rebuild, and exhaustive small policy certificates."""
import collections, hashlib, itertools, json, sqlite3, sys
b=open(sys.argv[1],'rb').read();d=json.loads(b)
q=d['questions']; prices=d['prices']; worlds=d['worlds']; states={}
size=lambda o:len(json.dumps(o,sort_keys=True,separators=(',',':')).encode())+1
caps={'A':'ac','I':'i','J':'j','K':'k','R':'ack'}
coeff={'A':(37,69),'I':(29,19),'J':(71,83),'K':(23,31),'O':(1,0)}
db=sqlite3.connect(':memory:')
sql=lambda text,par:db.execute(text,par).fetchone()[0]
ys=[]
for k,x in q:
    if k=='R':y=sql('select (23*((37*((3*?+7)%101)+69)%101)+31)%101',(x,))
    else:
        a,z=coeff[k];y=sql('select (?*((3*?+7)%101)+?)%101',(a,x,z))
    ys.append(y)
assert ys==d['terminal']
def exhaustive(w,first):
    possibilities=[]
    for slots in itertools.product(*[[set()]+[{c} for c in world]+([set(world)] if len(world)==2 else []) for world in worlds[w][1:]]):
        s={first}|slots[0]|slots[1]
        if sum(prices[c] for c in s)<=540:possibilities.append(sum(set(rs)<=s for rs in caps.values()))
    return max(possibilities)
bound={c:[exhaustive(w,c) for w in range(3)] for c in 'ai'}
assert bound=={'a':[4,4,2],'i':[3,3,3]}
for r in d['rows']:
    phase=[0,1,2]; n=r['prior_n']; w=['timely','late','none','stale'].index(r['world'])
    expected=worlds[w if w!=3 else 0]; assert r['cap']==540
    assert [s['menu'] for s in r['stages']]==expected
    got=set(); wire_paid=0; stale=[]; first=None
    for i,s in zip(phase,r['stages'],strict=True):
        assert len(s['transactions'])<=(1 if i==0 else 2)
        assert len({t['req']['buy'] for t in s['transactions']})==len(s['transactions'])
        use=0
        for t in s['transactions']:
            c=t['req']['buy'];p=t['rep'];assert c in expected[i] and p['key']==c
            assert t['wire']==size(t['req'])+size(p)==prices[c];use+=t['wire']
            if i==0:first=c
            assert all(sql('select (3*?+7)%101',(x,))==y for x,y in p['anchors'])
            if p['version']=='v1':got.add(c)
            else:assert w==3 and c=='c' and p['version']=='v0';stale.append(c)
        assert use<=380;wire_paid+=use;assert wire_paid<=540
        expected_programs={k:(list(coeff[k]) if k!='R' else ['A','K']) for k,p in caps.items() if set(p)<=got}
        assert s['programs']==expected_programs and s['stored']<=8192
    assert first is not None and r['bytes_paid']==wire_paid and r['expired']==len(stale)
    expect=[v if k=='O' or k in expected_programs else None for (k,x),v in zip(q,ys,strict=True)]
    assert r['output']==expect and r['wrong']==0 and r['refused']==expect.count(None)
    assert r['terminal_contracts']=={k:k in expected_programs or k=='O' for k in 'OAIJKR'}
    assert r['invoked']=={k:5*(int(k in expected_programs)+int(k in 'AK' and 'R' in expected_programs)) for k in 'AKR'}
    assert r['net']==len(expected_programs)
    z=dict(first=first,net=r['net'],without_R=r['net']-int('R' in expected_programs),bytes=wire_paid,refused=r['refused'],stale=stale,invoked=r['invoked'])
    states[n,r['arm'],w]=z
assert len(states)==48
for n in (1,2,3):
    for arm in ('reserve','no-reserve','bayes','robust'):
        vals=[states[n,arm,w]['net'] for w in range(3)]; c={states[n,arm,w]['first'] for w in range(4)};assert len(c)==1
        if arm=='bayes':
            wt=[n,n,8-2*n]
            assert sum(x*y for x,y in zip(vals,wt))==max(sum(x*y for x,y in zip(o,wt)) for o in bound.values())
        elif arm=='robust':assert min(vals)==max(min(o) for o in bound.values())
    assert all(states[n,'reserve',w]['first']=='a' and states[n,'no-reserve',w]['first']=='i' for w in range(4))
    assert all(states[n,'reserve',w]['invoked']['R']==5 for w in (0,1))
    assert states[n,'reserve',3]['stale']==['c'] and states[n,'reserve',3]['invoked']['R']==0 and states[n,'reserve',3]['invoked']['A']==0
out={"/".join(map(str,k)):v for k,v in states.items()}
print(json.dumps(dict(status='PASS',raw_sha256=hashlib.sha256(b).hexdigest(),rows=out,exhaustive_bound=bound),sort_keys=True,indent=2))
