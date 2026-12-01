import ast,base64,hashlib,importlib,io,json,re,sys,tempfile,zipfile
from pathlib import Path
N='tdsi_nsp_fixture'
words=(7,-4,13,21)
def sha(x):return hashlib.sha256(x).hexdigest()
def text(a,b):return f'def leaf(x):\n    return {a}*x + ({b})\n'.encode()
def affine(data):
    m=re.fullmatch(rb'def leaf\(x\):\n    return ([0-9]+)\*x \+ \((-?[0-9]+)\)\n',data)
    assert m and len(data)<100
    ast.parse(data);return list(map(int,m.groups()))
def archive(payload,marker=None):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        z.writestr(zipfile.ZipInfo(N+'/b.py'),payload)
        if marker:z.writestr(zipfile.ZipInfo(marker+'/'),b'')
    return b.getvalue()
def apply(ab,x):return ab[0]*x+ab[1]
def run(root,policy,w,change):
    place=root/'directory'; package=place/N;package.mkdir(parents=True)
    a=text(*( (2,3) if w==0 else (4,-3))); b=text(*((3,-1) if w==0 else (2,5)))
    other=text(9,-11)
    (package/'a.py').write_bytes(a); target=root/'base.zip';old=archive(b);target.write_bytes(old)
    marker='unrelated' if change=='sham' else N
    new=archive(other if change=='drift' else b,marker)
    for k in list(sys.modules):
        if k==N or k.startswith(N+'.'):del sys.modules[k]
    sys.path[:0]=[str(place),str(target)]
    try:
        paid=[];log=[]
        def acquire(label,fn):
            if len(paid)>=7:log.append([label,'budget-denied']);return None
            answer=fn();paid.append(label);log.append([label,answer]);return answer
        def manifest():
            with zipfile.ZipFile(target) as z:
                raw=z.read(N+'/b.py');return dict(names=z.namelist(),digest=sha(raw),bytes=len(raw),code=affine(raw),component_ops=2)
        def disk():
            m=importlib.import_module(N+'.a');z0,z1=m.leaf(0),m.leaf(1)
            return dict(code=[z1-z0,z0],component_ops=3)
        def readleaf():
            with zipfile.ZipFile(target) as z:
                x=z.read(N+'/b.py');return dict(code=affine(x),digest=sha(x),bytes=len(x),component_ops=1)
        def check():
            try:return importlib.util.find_spec(N+'.b') is not None
            except ModuleNotFoundError:return False
        A=acquire('disk-leaf',disk);B=acquire('archive-leaf',readleaf)
        # Warm an ordinary namespace search and preserve its module/cache identity.
        assert acquire('warm-resolution',check) is False
        changed=root/'replacement.zip';changed.write_bytes(new);changed.replace(target)
        auth=False;bf=None;reopened=None
        if policy!='only-save':
            if policy=='cold-lost':
                acquire('repeat-disk',disk);fresh=acquire('repeat-archive',readleaf)
                assert fresh
            M=acquire('new-manifest',manifest)
            # No executing drifted payload; target marker and exact old payload are requalified first.
            if M and M['digest']==B['digest'] and N+'/' in M['names']:
                if policy!='blind-warm':
                    assert acquire('invalidate',lambda:(importlib.invalidate_caches(),True)[1])
                def resolve():
                    try:
                        m=importlib.import_module(N+'.b')
                        k=m.leaf(0);return dict(code=[m.leaf(1)-k,k],component_ops=3)
                    except ModuleNotFoundError:return dict(missing=True,component_ops=1)
                bf=acquire('activate-native-leaf',resolve)
                auth=bool(bf and bf.get('code')==B['code'])
                if auth and policy in ('indexed','ordinary','cold-lost'):
                    def persist():
                        final=root/'composed.json'; payload=json.dumps([A['code'],B['code']]).encode()
                        final.write_bytes(payload); raw=final.read_bytes()
                        assert sha(raw)==sha(payload)
                        return dict(state=json.loads(raw),bytes_written=len(payload),bytes_reopened=len(raw))
                    reopened=acquire('persist-composition',persist)
                    auth=reopened is not None
        oldcalls=[apply(A['code'],x) for x in words]
        result=reopened['state'] if reopened else (A['code'],B['code'])
        la,lb=result
        preds=[[apply(lb,apply(la,x)),apply(la,apply(lb,x))] if auth else None for x in words]
        return dict(policy=policy,old=oldcalls,new=preds,paid=paid,trace=log,disk=base64.b64encode(a).decode(),
          before=base64.b64encode(old).decode(),after=base64.b64encode(new).decode(),hashes=[sha(old),sha(new)],reservation=7)
    finally:
        sys.path[:2]=[]
        for k in list(sys.modules):
            if k==N or k.startswith(N+'.'):del sys.modules[k]
def main(path):
    root=Path(path);d={}
    for w in (0,1):
        for s in ('arrival','sham','drift'):
            d[str(w)+'-'+s]={p:run(root/(str(w)+'-'+s+'-'+p),p,w,s) for p in ('indexed','ordinary','only-save','blind-warm','cold-lost')}
    return dict(python=list(sys.version_info[:3]),tests=words,runs=d)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:print(json.dumps(main(tmp),sort_keys=True,separators=(',',':')))
