import base64,json,lzma,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p01'))
import run as p1
SCOPE='c4b756cbc010d75c912f16c42c8f15dc6b7e6c8f/template/around_right'
PINS=('d5d35d174d557645fc61f289424afa0d95fde21422c59a9819e2d0fcfa9d419f','fc78a5d1077dc2c206d6c42ed89fb9022867618c3f331179bafd3ec1ca699474')
LEGAL=['walk left','walk right','walk opposite left','walk opposite right','walk around left','look around left','turn around left']
OLD=['walk','run','jump','turn left','turn right','walk twice','run and look']
ARMS=('aligned','ordinary','separate','asymmetric')
def data(src,kind,digest):
    raw=(src/'template_split'/f'tasks_{kind}_template_around_right.txt').read_bytes();assert p1.sha(raw)==digest
    return {q:y.split() for q,y in (s[4:].split(' OUT: ') for s in raw.decode().splitlines())}
def prior(tr):
    raw=lzma.decompress(base64.b64decode((P.parent/'p01'/'results'/'primary.json.xz.b64').read_bytes()))
    assert p1.sha(raw)=='ab2d9cc32c433f2f622a14a7328c130a8e827b0fe36fa671e6c4fba077e35789'
    v,=[r for r in json.loads(raw)['rows'] if r['arm']=='aligned']
    before=v['trace'][-1][1]['program']
    seen={r[1]['in']:r[2]['out'] for r in v['trace'] if r[1]['op']=='query'}
    atoms={k:y for k,y in before['atoms'].items() if 'around' not in k}
    support={j:qs for j,qs in ((g[0].split()[-1] if k=='repeat' else g[0].split()[1],g) for k,g in p1.GROUPS if k!='dir')}
    retained_qs=sorted(set(atoms)|{q for qs in support.values() for q in qs})
    assert all('around right' not in q and tr[q]==seen[q] for q in retained_qs)
    return dict(atoms=atoms,unary=before['unary'],binary=before['binary'],support=retained_qs)
def suite(iso,src):
    tr,te=(data(src,k,h) for k,h in zip(('train','test'),PINS))
    assert len(te)==4476 and all('around right' in q for q in te) and not set(tr)&set(te)
    assert all('around right' not in q for q in tr)
    snap=iso.HERE/'prior.json'; old=prior(tr)
    out=[]
    for a in ARMS:
        snap.write_bytes(p1.enc(old)); ledger=0;trace=[];commit=None
        def handler(m):
            nonlocal commit,ledger
            assert commit is None
            if m['op']=='query':
                q=m['in']
                assert q==LEGAL[len(trace)] and q in tr
                y=tr[q]
                if a=='asymmetric' and q=='walk opposite right':
                    y=y[1:]+y[:1];assert y!=tr[q]
                reply=dict(ok=True,out=y);ledger+=len(p1.enc(reply))+1
                assert ledger<=4096
                trace.append([m,reply,ledger]);return reply
            assert m['op']=='commit';commit=m
        iso.child(dict(phase='fit',arm=a,scope=SCOPE,legal=LEGAL),handler,snap)
        assert len(trace)==7 and commit is not None
        snap.write_bytes(p1.enc(commit['program']))
        def score(items,oracle):
            outputs=[];calls=0
            for i in range(0,len(items),400):
                chunk=items[i:i+400];pred=None
                def callback(m):
                    nonlocal pred
                    assert pred is None and m['op']=='predictions';pred=m
                iso.child(dict(phase='check',arm=a,scope=SCOPE,items=chunk),callback,snap)
                assert len(pred['out'])==len(chunk); outputs.extend(pred['out']);calls+=pred['calls']
            refuse=outputs.count(None)
            errors=[[q,v,oracle[q]] for q,v in zip(items,outputs) if v is not None and v!=oracle[q]]
            return dict(exact=len(outputs)-refuse-len(errors),refuse=refuse,wrong=len(errors),
                        output_sha256=p1.sha(p1.enc(outputs)),errors=errors,calls=calls)
        out.append(dict(arm=a,trace=trace,commit=commit,old=score(OLD,tr),test=score(sorted(te),te)))
    return dict(scope=SCOPE,pins=PINS,old=old,rows=out)
if __name__=='__main__':
    sys.path.insert(0,str(p1.GATE));iso=types.ModuleType('scatter2');iso.__file__=str(p1.GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as td:
        iso.HERE=Path(td)
        shared=(P.parent/'p01'/'learner.py').read_text().split("if r['phase']=='atoms':")[0]
        (iso.HERE/'learner.py').write_text(shared+(P/'extension.py').read_text())
        print(p1.enc(suite(iso,Path(sys.argv[1]))).decode())
