import json, sys, unicodedata as u
from pathlib import Path
def rx():
    return json.loads(sys.stdin.readline())
def tx(x):
    print(json.dumps(x,separators=(',',':'),ensure_ascii=True),flush=True)
def n(s):
    return u.normalize('NFC',s)
def fam(y):
    return int(0x1161<=ord(y[0])<=0x1175 or 0x11A8<=ord(y[0])<=0x11C2)
def ops(x,y):
    return (n(x)+n(y),n(x+y))
r=rx()
if r['phase']=='fit':
    arm=r['arm']; cert=[None,None]; options=[(0,0),(0,1),(1,0),(1,1)]
    for i,(x,y) in enumerate(r['legal']):
        tx(dict(query=i))
        rep=rx()
        if rep['version']!=r['version']:
            continue
        if not y:
            assert rep['out']==n(x)
            continue
        k=fam(y); vv=ops(x,y)
        allowed=[i for i,v in enumerate(vv) if v==rep['out']]
        assert allowed
        if len(allowed)==1:
            cert[k]=allowed[0]
            if arm=='global' and None in cert: cert=[allowed[0]]*2
        options=[v for v in options if v[k] in allowed]
    tx(dict(commit=dict(arm=arm,cert=cert,options=options,version=r['version'])))
else:
    s=json.loads(Path('snapshot.json').read_text())
    assert s['version']==r['version']
    result=[]
    for x,y in r['xs']:
        if not y: result.append(n(x)); continue
        k=fam(y); v=ops(x,y)
        if s['arm']=='ordinary':
            a={v[w[k]] for w in s['options']}
            result.append(a.pop() if len(a)==1 else None)
        else:
            j=s['cert'][k]
            result.append(v[j] if j is not None else v[0] if v[0]==v[1] else None)
    tx(dict(out=result))
