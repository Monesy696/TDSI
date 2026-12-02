import datetime as dt,hashlib,json,shutil,sys,tarfile,tempfile,types
from pathlib import Path
from zoneinfo import ZoneInfo
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p00'))
from check import sha, call, zedges, yoff, coff, preimage, FILES, UTC
GATE=P.parents[2]/'W00'/'gate'
VERS={'2025c':'4aa79e4effee53fc4029ffe5f6ebe97937282ebcdf386d5d2da91ce84142f957',
      '2026a':'77b541725937bb53bd92bd484c0b43bec8545e2d3431ee01f04ef8f2203ba2b7'}
CASES=[('md24','Europe/Chisinau',2024,False),('md25','Europe/Chisinau',2025,False),
       ('old21','Europe/Chisinau',2021,False),('athens','Europe/Athens',2024,False),
       ('restricted','Europe/Chisinau',2024,True)]
ARMS=['shift','exact','independent']
def encode(obj):return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()
def load(src,work):
    assert work.is_dir() and not list(work.iterdir())
    for v,digest in VERS.items():
        f=src/(v+'.tgz')
        assert sha(f.read_bytes())==digest
        d=work/v;d.mkdir()
        with tarfile.open(f) as ar:
            for name in FILES:
                rec=ar.getmember(name)
                assert rec.isfile() and rec.size<2_000_000
                (d/name).write_bytes(ar.extractfile(rec).read())
        call(['zic','-b','fat','-d',str(d/'z'),*(str(d/name) for name in FILES)])
def limits(y):
    return (int(dt.datetime(y,1,1,tzinfo=UTC).timestamp()),int(dt.datetime(y+1,1,1,tzinfo=UTC).timestamp()))
def load_nodes(d,n,y):
    out=[]
    for version in VERS:
        f=d/version/'z'/n
        with f.open('rb') as inp: z=ZoneInfo.from_file(inp)
        b,e=limits(y)
        edges=zedges(f,y)
        off=yoff(z,b)
        assert len(edges)==2 and edges[0][1]==edges[1][2]==off and edges[0][2]==edges[1][1]
        assert all(b+86400<t<e-86400 for t,a,c in edges)
        out.append((f,z,dict(offset=off,edges=edges,version=version,tzif=sha(f.read_bytes()))))
    return out
def engine(model,t):
    for at,_,v in reversed(model['edges']):
        if t>=at:return v
    return model['offset']
def terminal(y,old,latest,pair,arm):
    b,e=limits(y)
    f,z,n=latest
    fo,zo,o=old
    assert o['offset']==yoff(zo,b)
    old_pts=sorted({b,e-1,*[p for t,a,c in o['edges'] for p in (t-1,t)]})
    assert all(engine(o,t)==yoff(zo,t)==coff(fo,t) for t in old_pts)
    out=dict(old_points=len(old_pts),result='refuse',new_points=[],wall=[],assessor_truth=n)
    if pair is None:return out
    pred={**o,'edges':[(t+d,x,v) for d,(t,x,v) in zip(pair,o['edges'])]}
    if arm=='shift':
        def predict(t):return engine(o,t-pair[0])
    else:
        def predict(t):return engine(pred,t)
    utc=sorted({b,e-1,*[q for m in (n,pred,o) for t,a,c in m['edges'] for q in (t-1,t)]})
    wall=sorted({t+k for m in (n,pred,o) for t,a,c in m['edges']
                for k in (min(a,c)-1,min(a,c),(a+c)//2,max(a,c)-1,max(a,c))})
    offsets={m['offset'] for m in (n,o)}|{x for m in (n,o) for t,a,c in m['edges'] for x in (a,c)}
    pts=[];walls=[]
    for t in utc:
        p=predict(t); q=yoff(z,t)
        assert q==coff(f,t)==engine(n,t)
        pts.append([t,p,q])
    for w in wall:
        p=sorted(w-a for a in offsets if predict(w-a)==a)
        q=preimage(z,w)
        assert q==sorted(w-a for a in offsets if coff(f,w-a)==a)
        walls.append([w,p,q])
    out.update(result='pass' if all(p==q for _,p,q in pts+walls) else 'wrong',
               new_points=pts,wall=walls)
    return out
def run(iso,work):
    rows=[]
    for a in ARMS:
        spent=0
        for id,n,y,limited in CASES:
            old,new=load_nodes(work,n,y)
            node=old[2];s=node['edges'][0][0]
            snapshot=iso.HERE/'model.json'
            sbytes=encode(node)
            snapshot.write_bytes(sbytes)
            allowed=[s-3600] if limited else [s-3600,s]
            seen=set(); trace=[];commit=None;packet_cost=0
            def handle(msg):
                nonlocal spent,commit,packet_cost
                assert commit is None
                if msg['op']=='query':
                    assert set(msg)=={'op','t'}
                    t=msg['t']; ok=type(t)is int and t in allowed and t not in seen and spent<10
                    offset=yoff(new[1],t) if ok else None
                    if ok:
                        spent+=1;seen.add(t)
                    reply={'ok':ok,'offset':offset}
                    packet_cost+=len(encode(reply))+1
                    trace.append([msg,reply,spent])
                    return reply
                assert msg['op']=='commit'
                commit=msg;trace.append([msg,None,spent])
            iso.child({'arm':a,'limited':limited},handle,snapshot)
            assert commit is not None
            prog=commit['program']
            assert prog is None or len(prog)==2 and all(i in (-3600,0,3600) for i in prog)
            rows.append(dict(arm=a,case=id,year=y,zone=n,limited=limited,bootstrap=node,
                             snapshot_bytes=len(sbytes),node_sha256=sha(sbytes),receipts_bytes=packet_cost,
                             spent=len(seen),trace=trace,score=terminal(y,old,new,prog,a)))
    return {'archive_sha256':VERS,'rows':rows}
if __name__=='__main__':
    src,work=(Path(x).resolve() for x in sys.argv[1:])
    load(src,work)
    sys.path.insert(0,str(GATE))
    iso=types.ModuleType('tz1_iso')
    iso.__file__=str(GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d)
        shutil.copyfile(P/'learner.py',iso.HERE/'learner.py')
        print(encode(run(iso,work)).decode())
