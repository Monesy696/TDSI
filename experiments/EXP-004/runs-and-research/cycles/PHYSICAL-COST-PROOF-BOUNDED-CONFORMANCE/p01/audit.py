"""Independent truth, pair signature, horizon and physical-ledger recomputation."""
import csv,itertools,json,sys
from pathlib import Path

d=json.loads(Path(sys.argv[1]).read_text())
g=d['graph']; a=('A','D','Q')
def target(w,letter):
    literal=''.join({'A':letter,'Q':'"','D':','}[c] for c in w)
    output=[]
    for s in [literal,literal+',']:
        try:
            vals=list(csv.reader(iter((s,)),strict=True))
            assert len(vals)==1
            output.append(len(vals[0]))
        except csv.Error: output.append('E')
    return output
def output(p):
    x,y=p
    return 'E' if x=='E' or y=='E' else y-x
def at(s,w):
    for ch in w: s=g['trans'][s][ch]
    return s
access=list(d['access'].values())
n=len(g['out']); assert n==6 and {at(0,w) for w in access}==set(range(n))
signatures={tuple(g['out'][at(s,w)] for w in d['suffixes']) for s in range(n)}
assert len(signatures)==n and '' in d['suffixes']
W={x+y+z for x in access for y in ('',*a) for z in d['suffixes']}
assert W==set(d['suite']) and len(W)==len(d['suite'])
gen=lambda lo,hi: [''.join(x) for k in range(lo,hi+1) for x in itertools.product(a,repeat=k)]
term=gen(7,7);h5=gen(0,5)
mut=next(w for w in term if w not in W); assert mut==d['surprise']
native=[target(w,'z') for w in term]
assert d['external']==[[w,v] for w,v in zip(term,native)]
counts={}
for arm,v in d['dev'].items():
    if arm=='stale-guarded-W':
        assert v['status']=='epoch-rejected' and not v['rows']
    else:
        assert v['status']=='admit'
        recorded=[r[0] for r in v['rows']]
        assert len(recorded)==len(set(recorded))
        assert set(recorded)==(set(h5) if arm=='full-h5' else W)
        for w,p,o,guess in v['rows']:
            assert target(w,'a')==p and o==output(p)==guess==g['out'][at(0,w)]
    truth=list(map(output,native))
    if arm.startswith('stale-'):
        i=term.index(mut);truth[i]=1 if truth[i]=='E' else 'E'
    assert len(v['terminal_predictions'])==len(term)
    for w,p in zip(term,v['terminal_predictions']):
        assert p==(g['out'][at(0,w)] if v['status']=='admit' else None)
    counts[arm]=dict(native_development_parses=2*len(v['rows']),
        correct=sum(x==y for x,y in zip(v['terminal_predictions'],truth)),
        wrong=sum(x is not None and x!=y for x,y in zip(v['terminal_predictions'],truth)),
        refused=v['terminal_predictions'].count(None))
assert all(x is None for x in d['guards'])
assert counts['stale-blind-W']['wrong']==1 and counts['stale-guarded-W']['wrong']==0
assert counts['ordinary-W']['correct']==counts['full-h5']['correct']==len(term)
print(json.dumps(dict(arms=counts,independent_engine=list(sys.version_info[:3]),
    terminal_native_parses=2*len(term),source_bytes=53096,binary_bytes=30894944,
    reuse_graph=True,cert_comparison='conditional',suite_size=len(W),mutation=mut),indent=2,sort_keys=True))
