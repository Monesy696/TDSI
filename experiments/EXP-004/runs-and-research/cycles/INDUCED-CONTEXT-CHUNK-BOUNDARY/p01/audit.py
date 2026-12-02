import base64,ctypes as C,ctypes.util,hashlib,json,lzma,sys
from collections import Counter
from pathlib import Path
R=Path(__file__).resolve().parents[2]
V=R/'COMPOSED-QUESTIONS-UNICODE-ORDER'/'p01'
# Reuse the independently implemented ICU binding, not the learner or controller.
prefix=(V/'audit.py').read_text().split('lib=C.CDLL',1)[1].split('\nm={',1)[0]
exec('lib=C.CDLL'+prefix)
ctx['nfd']=inst('unorm2_getNFDInstance')
log=json.loads(Path(sys.argv[1]).read_bytes())
prior=lzma.decompress(base64.b64decode((V/'results'/'primary.json.xz.b64').read_bytes()))
assert hashlib.sha256(prior).hexdigest()==log['prior']=='5c11d29195c0bc11cb9a700bf8e3e95f7a242b74ec59ec7c26a59448d8d28ce3'
base=json.loads(prior);T=base['teach']['out']['tables']
kinds=base['kinds'];metrics={}
def terminal(row):
    p='|'.join(row['f'])
    n=icu('nfc',p)
    if row['type']=='exclude':return [n]
    old=row['type']=='old'
    a,b=(kinds[t] for t in row['pair']) if old else ('fold','nfkc')
    l,h=icu(b,icu(a,p)),icu(a,icu(b,p))
    return ([] if old else [n])+[l,h,l!=h]
for arm,s in log['results'].items():
    fit,tst=s['fit'],s['terminal'];tr=fit['receipts']
    assert tst['receipts']==[] and len(tr)==(0 if arm=='none' else 4)
    ser=lambda o:json.dumps(o,sort_keys=True,separators=(',',':')).encode()
    def ipc(z):
        trace=sum(len(ser(a))+len(ser(b))+2 for a,b,_ in z['receipts'])
        assert trace==sum(c for _,_,c in z['receipts'])==z['ipc']
        assert trace+len(ser(z['input']))+len(ser(z['output']))+2==z['wire']
        return trace
    ipc(fit);ipc(tst)
    d={}
    for req,rc,sz in tr:
        t=req['arg'];z=rc['decomp']
        assert icu('nfd',t)==z
        if t=='\u0344':assert icu('nfc',z)!=t
        if rc['epoch']=='uni15' and len(z)==2 and (t==T['k1'][t] or arm=='blind'):
            d[z]=t
            assert (icu('nfc',z)==t)==(t!='\u0344')
    model=fit['output']['state'];assert dict(model['edges'])==d
    vs=tst['output']['values'];cs=tst['input']['cases'];want=list(map(terminal,cs));assert want==log['truth']
    assert len(vs)==len(cs)==30 and not tst['ipc']
    c={x:Counter() for x in ['old','new','unknown','exclude']}
    bit_changes=0
    for q,y,g in zip(cs,vs,want):
        c[q['type']]['refuse' if y is None else 'exact' if y==g else 'wrong']+=1
        if q['type']=='new' and y is not None and g[-1]:bit_changes+=1
    assert c['old']=={'exact':22} and c['unknown']=={'refuse':1}
    assert c['exclude']==({'wrong':1} if arm=='blind' else {'refuse':1})
    n=6 if arm in ('indexed','ordinary','blind') else 3 if arm=='stale' else 0
    assert c['new']['exact']==n and c['new']['wrong']==0 and c['new']['refuse']==6-n and bit_changes==n
    metrics[arm]=dict(scores=c,changed_order_exact=bit_changes,observations=len(tr),fresh_physical_bytes=sum(len(r['decomp'].encode()) for _,r,_ in tr),acquisition_ipc=fit['ipc'],full_ipc=fit['wire']+tst['wire'],edge_count=len(d),persisted_edge_bytes=len(ser(model)),mounted_bytes=tst['mounted_bytes'])
print(json.dumps(dict(audit_engine=lib._name,metrics=metrics),sort_keys=True,indent=2))
