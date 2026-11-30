"""Independent replay, no imports from learners, controller or their oracle."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json, sys

def split(mask):
    center=bool(mask & 16)
    n=sum(bool(mask & (1<<j)) for j in (0,1,2,3,5,6,7,8))
    return (int(center),n)

def truth(case, mask):
    c,n=split(mask)
    return int(n in (2,3) if c else n==3 or (case!='life' and n==6) or
               (case=='non_totalistic' and mask==40))

def torus(live, table):
    counts=Counter(((r+dr)%7,(s+ds)%7) for r,s in live
                   for dr,ds in product((-1,0,1),repeat=2) if dr or ds)
    return {p for p in product(range(7),repeat=2) if counts[p] in table[p in live]}

rows=json.load(open(sys.argv[1]))
assert len(rows)==20 and len({(r['case'],r['request']['mode']) for r in rows})==20
spent=Counter()
totals={}
for r in rows:
    c=r['case']; req=r['request']; arm=req['mode']; trace=r['transcript']
    assert set(req)=={'mode','observations','maxpop','fixed'}
    known={}; conflict=False
    observed=set()
    for x,v in req['observations']:
        assert v==truth(c,x) and x not in observed
        observed.add(x)
        k=split(x)
        conflict |= k in known and known[k]!=v
        known[k]=v
    allowed=[x for x in range(512) if (sum(map(int,f'{x:b}'))) <= req['maxpop']]
    possible={x for x in allowed if split(x) not in known}
    expected=(None if conflict else min(possible,default=None) if arm in ('abstract','ordinary')
              else req['fixed'][0] if arm=='fixed' and len(known)<18 else None)
    assert len(trace)==1+(expected is not None)
    if expected is not None:
        ev=trace[0]
        assert ev['message']=={'op':'query','mask':expected}
        assert ev['reply']=={'ok':True,'label':truth(c,expected)}
        if split(expected) in known:
            assert known[split(expected)]==truth(c,expected)
        known[split(expected)]=truth(c,expected)
        spent[arm]+=1
        assert spent[arm]<=5 and ev['spent']==spent[arm]
        observed.add(expected)
    cm=trace[-1]; msg=cm['message']
    assert cm['reply'] is None and msg['op']=='commit' and cm['spent']==spent[arm]
    assert msg['inspected']== (0 if conflict or arm=='none' else {'ordinary':512,'abstract':18,'fixed':3}[arm])
    assert msg['known']==len(known) and r['spent']==int(expected is not None)
    required=[known[k] for k in product(range(2),range(9))] if not conflict and len(known)==18 else None
    assert msg['program']==required and r['unseen_centers']==512-len(observed)
    got=r['result']
    assert got['outcome']==('pass' if required else 'refuse')
    if required:
        assert not any(required[a*9+b]!=truth(c,x) for x in range(512) if x not in observed for a,b in [split(x)])
        fitted=[{n for n in range(9) if required[9*k+n]} for k in range(2)]
        external=[{3} if c=='life' else {3,6}, {2,3}]
        for i,t in enumerate((48,96,128,160,192,208,224,240)):
            seed={(j//7,j%7) for j in range(49) if sha256(f'GQCA-01/{i}/{j}'.encode()).digest()[0]<t}
            estimate=check=seed
            for j in range(2):
                estimate=torus(estimate,fitted)
                check=torus(check,external)
                h=sha256(bytes(p in estimate for p in product(range(7),repeat=2))).hexdigest()
                assert [h,estimate==check]==got['board_hashes'][i][j]
                assert estimate==check
        assert (got['wrong_local'],got['wrong_boards'])==(0,0)
    else:
        assert not got['board_hashes'] and got['wrong_local'] is None and got['wrong_boards'] is None
    if arm not in totals:
        totals[arm]=Counter()
    totals[arm].update({got['outcome']:1,'buys':r['spent'],'inspected':msg['inspected'],
                       'free_label_rows':len(req['observations']),
                       'scored_unseen_centers':r['unseen_centers'] if required else 0,
                       'scored_torus_cell_steps':8*2*49 if required else 0})
print(json.dumps({'audited_rows':len(rows),'arms':totals},sort_keys=True,indent=2))
