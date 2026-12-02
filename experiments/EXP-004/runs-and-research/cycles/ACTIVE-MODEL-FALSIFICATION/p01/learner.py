import itertools,json,sys
from decimal import Decimal,Context
from pathlib import Path
def rx():return json.loads(sys.stdin.readline())
def tx(o):print(json.dumps(o,separators=(',',':')),flush=True)
def canon(x):
    if x==0:return '0'
    return str(Context(512).normalize(x))
def ctx(p=9,r='half_up',lo=-383,hi=384):
    return Context(prec=p,rounding='ROUND_'+r.upper(),Emin=lo,Emax=hi,traps=[])
C=ctx()
def predicts(row):
    a,b,c,p,r,lo,hi=row
    a,b,c=map(Decimal,(a,b,c))
    t=ctx(p,r,lo,hi)
    h=Context(512)
    return canon(t.add(t.multiply(a,b),c)),canon(t.plus(h.add(h.multiply(a,b),c)))
def grid(s):
    for a,b,d in itertools.product(('1.00000001','1.00000002'),('1','2','1.00000001','1.00000002'),range(4)):
        a=Decimal(a)*s; z=-C.multiply(a,Decimal(b))+s*d
        if z*s<0:yield [str(a),b,str(z),9,'half_up',-383,384]
def construct(s):
    a=Decimal('1.00000001')*s; b=abs(a); c=-C.multiply(a,b)
    return [str(a),str(b),str(c),9,'half_up',-383,384]
r=rx()
if r['phase']=='boot':
    receipts=[]
    for op,a,b in [('mul','1.25','2'),('add','2.5','0.25')]:
        tx(dict(op=op,a=a,b=b))
        ack=rx()
        fn=C.multiply if op=='mul' else C.add
        assert ack==dict(v=r['version'],out=canon(fn(Decimal(a),Decimal(b))))
        receipts.append([op,a,b,ack])
    tx(dict(commit=dict(version=r['version'],receipts=receipts)))
elif r['phase']=='fit':
    boot=json.loads(Path('snapshot.json').read_text())
    assert boot['version']==r['version'] and [v[0] for v in boot['receipts']]==['mul','add']
    modes={}; scanned=0
    for s in (1,-1):
        options=[construct(s)] if r['arm']=='construct' else grid(s)
        for row in options:
            y=predicts(row);scanned+=1
            if y[0]!=y[1] or r['arm']=='fixed':break
        tx(dict(op='composite',row=row))
        ack=rx()
        same=[i for i,k in enumerate(y) if k==ack['out']]
        modes[str(Decimal(row[2])<0)]=same[0] if len(same)==1 and ack['v']==r['version'] else None
    tx(dict(commit=dict(version=r['version'],boot=boot,modes=modes,inspected=scanned)))
else:
    d=json.loads(Path('snapshot.json').read_text())
    assert d['version']==r['version']
    result=[]
    for row in r['rows']:
        vals=predicts(row)
        k=d['modes'][str(Decimal(row[2])<0)]
        result.append(vals[k] if k is not None else vals[0] if vals[0]==vals[1] else None)
    tx(dict(out=result,old=[canon(C.multiply(Decimal('0.75'),Decimal('4'))),canon(C.add(Decimal('1.125'),Decimal('0.125')))]))
