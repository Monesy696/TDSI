import json,sys
from pathlib import Path
def rx():return json.loads(sys.stdin.readline())
def tx(o):print(json.dumps(o,sort_keys=True,separators=(',',':')),flush=True)
r=rx();s=json.loads(Path('snapshot.json').read_text())
def o(x):a,b,m=s['O'];return (a*x+b)%m
def fun(z,x):a,b=s[z];return (a*x+b)%s['O'][2]
if r['mode']=='anchor':
    assert s['R']==['A','K']
    x=r['x'];tx(dict(x=x,r=fun('K',fun('A',o(x)))))
elif r['mode']=='rebuild':
    assert set(s) in ({'O','K','scope'},{'O','K','scope','rel'})
    m=s['O'][2];c,d=s['K'];eq=[]
    if 'rel' in s and s['rel']['scope']==s['scope']:
        h=s['rel'];eq.append([c*o(h['x'])%m,c,(h['r']-d)%m] if r['arm']=='ordinary' else [o(h['x']),1,(h['r']-d)*pow(c,-1,m)%m])
    accepted=[]
    for x in r['legal']:
        tx(dict(ask=x));ack=rx()
        if ack['scope']!=s['scope']:continue
        assert ack['x']==x
        accepted.append([x,ack['a']]);eq.append([o(x),1,ack['a']])
    a=None; determinant=0
    for j,(p,q,v) in enumerate(eq):
        for z,w,u in eq[j+1:]:
            delta=(p*w-z*q)%m
            if delta:
                a=[(v*w-u*q)*pow(delta,-1,m)%m,(p*u-z*v)*pow(delta,-1,m)%m];determinant=delta
    if a is not None:
        assert all((p*a[0]+q*a[1])%m==v for p,q,v in eq)
        s['A']=a;s['R']=['A','K']
    tx(dict(state=s,accept=accepted,cert=dict(det=determinant,equations=eq)))
else:
    out={}
    for k in ('O','K','A','R'):
        val=[]
        for x in r['xs']:
            z=o(x)
            if k=='O':val.append(z)
            elif k in ('K','A'):val.append(fun(k,z) if k in s else None)
            else:
                if 'R' not in s:val.append(None)
                else: assert s['R']==['A','K'];val.append(fun('K',fun('A',z)))
        out[k]=val
    tx(dict(out=out))
