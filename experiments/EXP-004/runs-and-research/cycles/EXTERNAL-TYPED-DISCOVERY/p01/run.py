import hashlib,json,shutil,sys,tempfile,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
GATE=HERE.parents[2]/'W00'/'gate'
SCOPE='c4b756cbc010d75c912f16c42c8f15dc6b7e6c8f/add_prim_split/jump'
TRAIN='e3c78485692e028eed4205e1b8b3fd0e785ef2c12d45b5b89204dadf5b239e23'
TEST='8147ae2651422c701162e174d9d66158daa57858a26b30317ac61797118ac7a5'
ATOMS=['walk','look','run','jump']+['turn '+q for q in ('left','right','opposite left','opposite right','around left','around right')]
GROUPS=[['dir',[v+' '+q for v in ('walk','look')]] for q in ('left','right','opposite left','opposite right','around left','around right')]
GROUPS += [['repeat',['walk twice']],['repeat',['look thrice']],['order',['walk and look']],['order',['walk after look']]]
REQUESTS=ATOMS+[q for _,qs in GROUPS for q in qs]
ARMS=('aligned','ordinary','literal','no_jump')
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def load(base,typ,h):
    raw=(base/'add_prim_split'/f'tasks_{typ}_addprim_jump.txt').read_bytes()
    assert sha(raw)==h
    out={}
    for line in raw.decode().splitlines():
        q,y=line[4:].split(' OUT: ')
        v=y.split()
        assert q not in out or out[q]==v
        out[q]=v
    return out
def run(iso,src):
    tr=load(src,'train',TRAIN);te=load(src,'test',TEST)
    assert len(te)==7706 and not set(te)&set(tr) and len(REQUESTS)==len(set(REQUESTS))==26
    old=sorted((q for q in tr if q not in REQUESTS and 'jump' not in q.split()),key=lambda s:sha(s.encode()))[:128]
    rows=[]
    for arm in ARMS:
        trace=[];seen=set();spent=0
        def stage(kind,prompt,allowed,previous=None):
            nonlocal spent
            final=None
            def handle(m):
                nonlocal final,spent
                assert final is None
                if m['op']=='query':
                    x=m['in']; assert x in allowed and x not in seen and len(seen)<26
                    seen.add(x)
                    ok=not(arm=='no_jump' and x=='jump')
                    res=dict(ok=ok,out=tr[x] if ok else None)
                    spent+=len(enc(res))+1;assert spent<=8192
                    trace.append([kind,m,res,spent]);return res
                assert m['op']=='commit'
                final=m;trace.append([kind,m,None,spent])
            iso.child(dict(phase=kind,arm=arm,scope=SCOPE,**prompt),handle,previous)
            assert final is not None
            return final
        first=stage('atoms',dict(items=ATOMS),ATOMS)
        snapshot=iso.HERE/'snapshot.json'
        s0=enc(first);snapshot.write_bytes(s0)
        stage2=stage('operators',dict(groups=GROUPS),REQUESTS[len(ATOMS):],snapshot)
        s1=enc(stage2['program']);snapshot.write_bytes(s1)
        def score(items,oracle,scope):
            full=[]; calls=0
            for i in range(0,len(items),400):
                chunk=items[i:i+400]; response=None
                def handle(m):
                    nonlocal response
                    assert response is None and m['op']=='predictions'
                    response=m
                iso.child(dict(phase='eval',arm=arm,scope=scope,items=chunk),handle,snapshot)
                assert response is not None and len(response['out'])==len(chunk)
                calls+=response['calls']; full.extend(response['out'])
            errors=[];equal=wrong=refuse=0
            for q,v in zip(items,full):
                t=oracle[q]
                if v is None:refuse+=1
                elif v==t:equal+=1
                else:wrong+=1;errors.append([q,v,t])
            return dict(pass_n=equal,refuse=refuse,wrong=wrong,errors=errors,
                        predicted_sha256=sha(enc(full)),execution_calls=calls)
        targets=sorted(te)
        rows.append(dict(arm=arm,trace=trace,snapshot_bytes=[len(s0),len(s1)],program_sha256=sha(s1),
          old=score(old,tr,SCOPE),jump=score(targets,te,SCOPE),
          unknown=score(['dance twice'],{'dance twice':[]},SCOPE),
          stale=score([targets[0]],te,'stale')))
    return dict(scope=SCOPE,source_sha256=[TRAIN,TEST],original_dedup_train=len(tr),
                official_test=len(te),rows=rows)
if __name__=='__main__':
    sys.path.insert(0,str(GATE))
    iso=types.ModuleType('scan_iso');iso.__file__=str(GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d);shutil.copyfile(HERE/'learner.py',iso.HERE/'learner.py')
        print(enc(run(iso,Path(sys.argv[1]))).decode())
