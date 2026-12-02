import csv,json,sys
from collections import Counter
from pathlib import Path
def enc(a):return len(json.dumps(a,sort_keys=True,separators=(',',':')).encode())
def native(w,d,q,strict):
    try:return ['ok',next(csv.reader([w],delimiter=d,quotechar=q,strict=strict))]
    except csv.Error:return ['error']
shown={}
x=json.loads(Path(sys.argv[1]).read_bytes())
for s,l in x['scopes'].items():
    d,q,strict=l['definition'];old=l['old'];qual=l['qual'];r=l['rows'];z={}
    def check(y):
        n=enc(y['input'])+enc(y['out'])+2
        physical=0
        for t,reply,sz in y['trace']:
            assert sz==enc(t)+enc(reply)+2
            assert reply['v']==native(t['row'],d,q,strict)
            n+=sz;physical+=enc(reply['v'])
        assert n==y['wire']
        return physical
    assert old['out']['state']['sep']==d
    assert qual['out']['out']==[native(t,d,q,strict) for t in qual['input']['cases']]
    for n,h in r.items():
        f,t=h['fit'],h['test'];s0=f['out']['state'];inputs=t['input']['cases'];a=t['out']['out']
        assert len(inputs)==len(a)==13 and t['trace']==[]
        b=[native(v,d,q,strict) for v in inputs[:11]]
        assert b==l['truth'] and a[:3]==b[:3] and a[11:]==[None,None]
        g=Counter('refuse' if y is None else 'wrong' if y!=t0 else 'native_error_right' if t0==['error'] else 'ok_right' for y,t0 in zip(a[3:11],b[3:11]))
        physical=sum(map(check,[old,qual,f,t]));paid=len(f['trace']);wire=sum(v['wire'] for v in (old,qual,f,t))
        if n in ('indexed','ordinary','authority'):
            assert a[3:11]==b[3:11]
            assert s0['edits']=={'double':1,'eof':int(strict),'tail':int(strict),'bare':1} and s0['q']==q
            assert paid==(0 if n=='authority' else 6)
        elif n=='stale':
            assert s0['edits']['double'] is None and paid==6 and g['wrong']==0 and g['refuse']==2
        elif n=='shallow':
            assert s0['q']==q and paid==2 and g['wrong']==0 and 0<g['refuse']<8
        elif n=='flat':assert g['wrong']>0 and paid==0
        else:assert g=={'refuse':8} and paid==0
        if n not in ('none','flat','authority'):
            paired=f['trace'][:2]
            breakers=[t0['row'] for t0,reply,_ in paired if ['ok',t0['row'].split(d)]!=reply['v']]
            assert len(breakers)==1 and breakers[0][0]==q and s0['proposed']==[q]
        assert wire<=16384 and physical>0
        z[n]=dict(score=g,wire=wire,fresh_reads=paid,physical=physical,state=t['state_b'])
    assert r['indexed']['test']['out']==r['ordinary']['test']['out']
    shown[s]=z
print(json.dumps(dict(primary=x['version'],audit=list(sys.version_info[:3]),metrics=shown),sort_keys=True,indent=2))
