import json
from itertools import product

def run_input(msg):
    print(json.dumps(msg),flush=True)
    return json.loads(input())
def key(x):
    c=(x>>4)&1
    return 9*c+x.bit_count()-c
def distance(x):
    a,b=[i for i in range(9) if (x>>i)&1]
    return (a//3-b//3)**2+(a%3-b%3)**2
def orbit(x):
    pts=[(i//3-1,i%3-1) for i in range(9) if x>>i&1]
    return min(sum(1<<((a*i+1)*3+b*j+1) for i,j in (pts if not swap else [p[::-1] for p in pts]))
               for a,b,swap in product((-1,1),(-1,1),(False,True)))
req=json.loads(input())
mode=req['mode']
old=None if mode=='cold' else json.load(open('/snapshot.json'))['program']
rows=[]
for x in req['menu']:
    y=run_input({'op':'probe','x':x})
    if not y['ok']:
        raise ValueError('unexpected denied query')
    rows.append((x,y['bit']))
old_calls=[]
tested=0
program=None
if mode=='residual':
    residual={}
    for x,v in rows:
        base=old[key(x)]
        old_calls.append([x,base])
        residual[distance(x)]=v^base
    program={'kind':'residual','patch':residual}
elif mode=='exact':
    classes=[1,2,4,5,8]
    versions=[]
    for bits in product((0,1),repeat=5):
        tested+=1
        candidate=dict(zip(classes,bits))
        if all(candidate[distance(x)]==y for x,y in rows):
            versions.append(candidate)
    if len(versions)==1:
        program={'kind':'absolute','patch':versions[0]}
elif mode=='orbit':
    observed={orbit(x):y for x,y in rows}
    required={orbit(x) for x in range(512) if key(x)==2}
    tested=512
    if observed.keys()==required:
        program={'kind':'orbit','patch':observed}
print(json.dumps({'op':'commit','program':program,'old_calls':old_calls,'hypotheses_or_masks':tested}),flush=True)
