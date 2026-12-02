import codecs,csv,itertools,json,sys
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
modes={'e0':'utf8','e1':'utf-8-sig'}
def run(w,mode,held):
    f=bytes.fromhex
    alpha={'B':f('efbbbf'),'Q':b'"','D':b',','A':b'z' if held else b'a',
           'T':f('f2828282' if held else 'f1808080'),'V':f('f28282' if held else 'f18080')}
    b=b''.join(alpha[t] for t in w)
    try: s=b.decode(mode,errors='strict')
    except UnicodeDecodeError: return 'BYTE',None
    p=[]
    for val in (s,s+','):
        try: rows=list(csv.reader(iter([val]),strict=True));assert len(rows)==1;p.append(len(rows[0]))
        except csv.Error:p.append('E')
    return ('E' if 'E' in p else p[1]-p[0]),s
def go(g,w):
    k=0
    for c in w:k=g['trans'][k][c]
    return g['out'][k]
def from_rule(w,b,utf=True):
    if 'V' in w and utf and go(d['graphs']['utf'],'DQQ')!='O':return 'BYTE'
    assert 'T' not in w or go(d['graphs']['utf'],'DQQQ')=='O'
    s=''
    for i,t in enumerate(w):
        if t in 'ADQ': s+=t
        elif t!='B' or b[i>0]:s+='A'
    return go(d['graphs']['csv'],s)
def check(w,r,mode,held):
    y,s=run(w,mode,held)
    assert r['cost']==len(r['chunks'])+len(r['csv'])
    assert y==r['value']
    if s is not None:assert s==''.join(t for _,t in r['chunks'])
    else:assert any(isinstance(t,list) for _,t in r['chunks'])
    return y
assert len(d['terms'])==len(set(d['terms']))==16
all_h=[list(p) for p in itertools.product(range(2),repeat=2)]
targets={e:[check(w,d['truth'][e][w],c,True) for w in d['terms']] for e,c in modes.items()}
results={}
for arm,epochs in d['runs'].items():
    out={}
    for e,z in epochs.items():
        state=z['snapshot'];s=all_h
        for i,(w,r) in enumerate(z['requests']):
            assert w not in d['terms']
            assert check(w,r,modes[e],False)==r['value']
            s=[b for b in s if from_rule(w,b)==r['value']]
            assert state['asks'][i]==[w,r['value'],s]
        if z['requests']:assert state['states']==s
        s=all_h if state['epoch']!=e and arm!='blind-stale' else state['states']
        for w,a in zip(d['terms'],z['pred']):
            ps={from_rule(w,b,arm!='no-validity') for b in s}
            assert a==(next(iter(ps)) if len(ps)==1 else None)
        g=z['pred'][len(d['terms']):]
        assert g==[None]*len(d['guards'])
        p=z['pred'][:len(d['terms'])];y=targets[e]
        out[e]=dict(correct=sum(a==b for a,b in zip(p,y)),wrong=sum(a is not None and a!=b for a,b in zip(p,y)),
            refused=p.count(None),witnesses=[w for w,r in z['requests']],native=sum(r['cost'] for w,r in z['requests']),
            application_bytes=z['app_bytes']+z.get('reopen_bytes',0),snapshot_bytes=z['snapshot_bytes'],states=s)
    results[arm]=out
diff=[w for w,x,y in zip(d['terms'],targets['e0'],targets['e1']) if x!=y]
assert diff
assert run('BQ',modes['e0'],False)[1] and run('BQ',modes['e1'],False)[1]
print(json.dumps(dict(arms=results,changed_legal_cases=diff,independent_python=list(sys.version_info[:3]),
    terminal_primary_native=sum(r['cost'] for z in d['truth'].values() for r in z.values())),sort_keys=True,indent=2))
