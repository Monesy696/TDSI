import base64,hashlib,importlib,importlib.machinery,json,subprocess,sys,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent; N='tdsi_lifetime_fixture';xs=[-7,3,12,27]
def code(a,b):return f'def call(x):\n    return {a} * x + ({b})\n'.encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def fit(v):return [v[1]-v[0],v[0]]
def run(root,w,change,policy):
    left=root/'left';right=root/'right'
    l=left/N;l.mkdir(parents=True);right.mkdir()
    oa=code(*([(2,5),(3,-2)][w])); expected=code(*([(5,-4),(7,2)][w]))
    init=b"ROLE = 'approved regular release'\n"
    actual=(code(11,13) if change=='drift' else expected)
    (l/'leaf.py').write_bytes(oa)
    paths=[str(left),str(right)];sys.path[:0]=paths
    for k in (N+'.leaf',N):sys.modules.pop(k,None)
    try:
        mod=importlib.import_module(N+'.leaf');old=mod.call
        assert sys.modules[N].__spec__.origin is None
        oq=[old(0),old(1)]
        q=right/N;q.mkdir()
        (q/'leaf.py').write_bytes(actual)
        if change!='sham':(q/'__init__.py').write_bytes(init)
        log=[]
        def buy(label,f):
            assert len(log)<4
            v=f();log.append([label,v]);return v
        buy('finder-refresh',lambda:(importlib.invalidate_caches(),True)[1])
        warm=importlib.import_module(N+'.leaf');assert warm is mod
        wh=fit([warm.call(0),warm.call(1)])
        def owner():
            m=importlib.machinery.PathFinder.find_spec(N,paths)
            if m is None or m.origin is None:return 'namespace'
            assert Path(m.origin).resolve()==q/'__init__.py'
            return 'right-regular'
        sight=buy('raw-finder-owner',owner)
        verify=False;values=None;starts=0
        if sight=='right-regular':
            def verify_members():
                a,b=(q/'__init__.py').read_bytes(),(q/'leaf.py').read_bytes()
                return dict(init=sha(a),leaf=sha(b),count=len(a)+len(b))
            rec=buy('byte-qualification',verify_members)
            verify=(rec['init'],rec['leaf'])==(sha(init),sha(expected))
            if verify and policy in ('typed','ordinary'):
                def child():
                    a=subprocess.run([sys.executable,'-I','-B','-S',str(P/'native_child.py')],
                         input=json.dumps(dict(paths=paths,x=[0,1])),text=True,capture_output=True,timeout=4,check=True)
                    v=json.loads(a.stdout);assert v['regular'] and v['origin']=='right'
                    v['stdout_bytes']=len(a.stdout.encode());return v
                fresh=buy('isolated-native-process',child);starts+=1
                values=fit(fresh['values'])
            elif verify and policy=='blind-refresh':values=wh
        return dict(known_old=oq,old_actual=[old(x) for x in xs],
            old_port=[fit(oq)[0]*x+fit(oq)[1] for x in xs],
            new_port=[values[0]*x+values[1] if values is not None else None for x in xs],
            scope=sight,warm_same=warm is mod,warm_applies=[warm.call(x) for x in xs],verify=verify,
            log=log,processes=starts,old_src=base64.b64encode(oa).decode(),
            new_src=base64.b64encode(actual).decode(),init=base64.b64encode(init).decode(),
            expected=sha(expected))
    finally:
        sys.path[:2]=[]
        for k in (N+'.leaf',N):sys.modules.pop(k,None)
def main(root):
    return dict(version=list(sys.version_info[:3]),tests=xs,
      runs={f'{w}-{c}':{p:run(Path(root)/f'{w}-{c}-{p}',w,c,p) for p in ('typed','ordinary','blind-refresh','no-fresh')}
        for w in (0,1) for c in ('arrival','sham','drift')})
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:print(json.dumps(main(tmp),sort_keys=True,separators=(',',':')))
