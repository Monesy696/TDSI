import base64,hashlib,importlib,io,json,sys,tempfile,zipfile
from pathlib import Path

d=json.loads(Path(sys.argv[1]).read_text())
pkg='tdsi_nsp_fixture'
def un64(s):return base64.b64decode(s)
def child(a,w):
    old,new,disk=map(un64,[a['before'],a['after'],a['disk']])
    assert [hashlib.sha256(x).hexdigest() for x in (old,new)]==a['hashes']
    def info(b):
        with zipfile.ZipFile(io.BytesIO(b)) as z:return set(z.namelist()),z.read(pkg+'/b.py')
    no,b0=info(old); yes,b1=info(new)
    assert pkg+'/' not in no
    use=(b0==b1 and pkg+'/' in yes)
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp); q=p/pkg;q.mkdir();(q/'a.py').write_bytes(disk);z=p/'test.zip';z.write_bytes(old)
        for k in tuple(sys.modules):
            if k==pkg or k.startswith(pkg+'.'):del sys.modules[k]
        sys.path[:0]=[temp,str(z)]
        try:
            # Reopen independent module loader/package, after hashing our controlled files.
            ma=__import__(pkg+'.a',fromlist=['leaf'])
            old_answers=[ma.leaf(x) for x in w]
            assert old_answers==a['old']
            assert importlib.util.find_spec(pkg+'.b') is None
            z.write_bytes(new)
            # Preserve warm negative on the independent runtime, but never execute unconfirmed bytes.
            warm=importlib.util.find_spec(pkg+'.b') is not None
            importlib.invalidate_caches()
            ready=importlib.util.find_spec(pkg+'.b') is not None
            assert ready==(pkg+'/' in yes)
            if use:
                mb=__import__(pkg+'.b',fromlist=['leaf'])
                expected=[[mb.leaf(ma.leaf(x)),ma.leaf(mb.leaf(x))] for x in w]
            else:expected=[None]*len(w)
            return expected,warm,ready
        finally:
            sys.path[:2]=[]
            for k in tuple(sys.modules):
                if k==pkg or k.startswith(pkg+'.'):del sys.modules[k]
def calc(a,w):
    expected,warm,ready=child(a,w)
    q=a['trace'];assert [op for op,result in q if result!='budget-denied']==a['paid']
    assert len(a['paid'])<=a['reservation']==7
    assert q[2]==['warm-resolution',False]
    if q[-1][1]=='budget-denied':assert len(a['paid'])==7
    p=a['new']
    assert len(p)==len(expected)==len(w)
    return dict(old=len(a['old']),new_correct=sum(x is not None and x==y for x,y in zip(p,expected)),
        wrong=sum(x is not None and x!=y for x,y in zip(p,expected)),
        refused=p.count(None),externally_available=sum(x is not None for x in expected),warm_after=warm,refreshed=ready,
        paid=a['paid'],component_ops=sum(v.get('component_ops',0) for _,v in q if isinstance(v,dict)),
        receipt_bytes=sum(v.get('bytes',0) for _,v in q if isinstance(v,dict)))
print(json.dumps(dict(audit_python=list(sys.version_info[:3]),
    runs={w:{p:calc(a,d['tests']) for p,a in v.items()} for w,v in d['runs'].items()}),sort_keys=True,indent=2))
