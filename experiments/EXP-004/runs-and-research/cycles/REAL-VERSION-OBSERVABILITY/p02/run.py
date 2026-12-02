import datetime as dt,json,shutil,sys,tempfile,types
from pathlib import Path
from zoneinfo import ZoneInfo
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p01'))
import run as infra
sys.path.insert(0,str(P.parent/'p00'))
from check import ZIP,coff,yoff,preimage,zedges,UTC
infra.VERS=ZIP
CASES=[
 ('tehran','Asia/Tehran',1978,'2025a','2025b','ok'),
 ('tokyo','Asia/Tokyo',2025,'2025a','2025b','ok'),
 ('asuncion','America/Asuncion',2025,'2024b','2025a','ok'),
 ('missing','Asia/Tehran',1978,'2025a','2025b','missing'),
 ('stale','Asia/Tehran',1978,'2025a','2025b','stale')
]
ARMS=('ref','incremental','blind','reload')
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def h(o):return infra.sha(enc(o))
def epoch(y,m):
    return int(dt.datetime(y,m,1,tzinfo=UTC).timestamp())
def zone(work,v,n,y):
    path=work/v/'z'/n
    with path.open('rb') as f:z=ZoneInfo.from_file(f)
    pts=[epoch(y,m) for m in (1,4,7,10)]+[epoch(y+1,1)]
    edges=zedges(path,y);parts=[]
    for a,b in zip(pts,pts[1:]):
        parts.append([a,b,yoff(z,a),[[t,new] for t,_,new in edges if a<t<b]])
    return path,z,parts
def lookup(part,t):
    a,b,start,events=part
    for when,v in reversed(events):
        if t>=when:return v
    return start
def terminal(o,n,prog):
    oldpath,oz,old=o; path,nz,new=n
    def value(t,p):
        data=old[p[1]] if p[0]=='old' else p[1]
        return lookup(data,t)
    native=lambda t,parts: next(lookup(p,t) for p in parts if p[0]<=t<p[1])
    a,b=old[0][0],old[-1][1]
    cuts=lambda parts:{x for p in parts for x in [p[0],p[1],*[d[0] for d in p[3]]]}
    oldts=sorted({t+d for t in cuts(old) for d in (-1,0) if a<=t+d<b})
    assert all(native(t,old)==yoff(oz,t)==coff(oldpath,t) for t in oldts)
    result=dict(outcome='refuse',old_checks=len(oldts),utc=[],wall=[],old_calls=0)
    if prog is None:return result
    folded=[old[p[1]] if p[0]=='old' else p[1] for p in prog]
    times={t+d for t in cuts(old)|cuts(new)|cuts(folded) for d in (-1,0) if a<=t+d<b}
    refs=0
    def pred(t):
        nonlocal refs
        i=next(i for i,p in enumerate(old) if p[0]<=t<p[1])
        p=prog[i]
        refs+=int(p[0]=='old')
        return value(t,p)
    utc=[]
    for t in sorted(times):
        truth=yoff(nz,t)
        assert truth==coff(path,t)==native(t,new)
        utc.append([t,pred(t),truth])
    offs={x for p in old+new+folded for x in [p[2],*[e[1] for e in p[3]]]}
    event_wall={t+x for t in cuts(old)|cuts(new)|cuts(folded)
                if a+86400<t<b-86400 for x in offs}
    wall=[]
    for w in sorted({w+d for w in event_wall for d in (-1,0,1)}):
        p=sorted(w-k for k in offs if pred(w-k)==k)
        q=preimage(nz,w)
        assert q==sorted(w-k for k in offs if coff(path,w-k)==k)
        wall.append([w,p,q])
    result.update(outcome='pass' if all(x==y for _,x,y in utc+wall) else 'wrong',
                  utc=utc,wall=wall,old_calls=refs)
    return result
def run(iso,work):
    rows=[]
    for arm in ARMS:
        manifests=fragments=0
        for id,n,y,ov,nv,fault in CASES:
            o,new=zone(work,ov,n,y),zone(work,nv,n,y)
            scope=[n,y,nv]; oldscope=[n,y,ov]
            s={'scope':oldscope,'parts':o[2]}
            input_bytes=enc(s); snap=iso.HERE/'prior.json';snap.write_bytes(input_bytes)
            trace=[];commit=None;got_manifest=False;attempt=0
            def handler(msg):
                nonlocal manifests,fragments,got_manifest,attempt,commit
                assert commit is None
                p=msg['op']
                if p=='manifest':
                    assert not got_manifest and manifests<5
                    manifests+=1;got_manifest=True
                    reply={'scope':scope,'digests':[h(x) for x in new[2]]}
                elif p=='fragment':
                    i=msg['index']
                    assert got_manifest and type(i)is int and 0<=i<4 and not attempt and fragments<5
                    fragments+=1;attempt=1
                    if fault=='missing':
                        reply={'ok':False}
                    elif fault=='stale':
                        reply={'ok':True,'scope':oldscope,'index':i,'part':o[2][i]}
                    else:
                        reply={'ok':True,'scope':scope,'index':i,'part':new[2][i]}
                elif p=='commit':
                    assert got_manifest
                    commit=msg;reply=None
                else:raise ValueError(p)
                trace.append([msg,reply,manifests,fragments])
                return reply
            iso.child({'arm':arm,'scope':scope},handler,snap)
            assert commit is not None
            prog=commit['parts']
            assert prog is None or len(prog)==4
            rows.append(dict(arm=arm,case=id,scope=scope,bootstrap=s,new_assessment_parts=new[2],
                             bootstrap_bytes=len(input_bytes),bootstrap_sha256=h(s),trace=trace,
                             wire_bytes=sum(len(enc(a))+len(enc(b))+2 for a,b,_,_ in trace if b is not None),
                             score=terminal(o,new,prog)))
    return {'archives':ZIP,'rows':rows}
if __name__=='__main__':
    src,work=(Path(x).resolve() for x in sys.argv[1:]);infra.load(src,work)
    sys.path.insert(0,str(infra.GATE))
    iso=types.ModuleType('tz2_iso');iso.__file__=str(infra.GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d);shutil.copyfile(P/'learner.py',iso.HERE/'learner.py')
        print(enc(run(iso,work)).decode())
