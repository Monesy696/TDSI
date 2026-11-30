import base64,hashlib,json,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
PIN='b5db4bb8d37b4c9ecdfed251af891620b2ae094d4c1638467cb47593c5bc68f6'
NAME='JSON-Schema-Test-Suite-e2a68a15cd490750fd6b95e604e4054d7d978d1f/validation/tests/'
T0=[NAME+'ref.json']; T1=[NAME+'ref-legacy.json',NAME+'vocabulary.json',NAME+'nonexistent-control.json']
ARMS=('typed','ordinary','no_reinvest','cold','stale')
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def h(b):return hashlib.sha256(b).hexdigest()
def run(iso,blob):
    assert len(blob)==159256 and h(blob)==PIN
    results={}
    snap=iso.HERE/'snapshot.json'
    for arm in ARMS:
        trace=[];raw=0;wire=0
        def phase(kind,mode,targets,identity,state=None):
            nonlocal trace,raw,wire
            outcome=[]
            def cb(m):
                nonlocal raw,wire
                assert not outcome
                if m['op']!='range':
                    outcome.append(m);return
                start,n=m['offset'],m['size']
                assert type(start) is int and type(n) is int and start>=0 and n>0 and start+n<=len(blob)
                assert len(trace)<12
                allow=raw+n<=25000
                returned=blob[start:start+n] if allow else b''
                resp=dict(ok=True,data=base64.b64encode(returned).decode()) if allow else dict(ok=False,reason='raw-cap')
                raw+=len(returned);wire+=len(e(m))+len(e(resp))+2;assert wire<=50000
                trace.append(dict(phase=kind,request=m,reply=resp,raw=raw,wire=wire))
                return resp
            if state is not None:snap.write_bytes(e(state))
            iso.child(dict(phase=kind,arm=mode,targets=targets,total=len(blob),identity=identity),cb,None if state is None else snap)
            assert len(outcome)==1
            return outcome[0]
        learned=phase('fit',arm,[],PIN)['program']
        old=phase('old','typed',T0,PIN,learned)['results']
        used=dict(learned,index=None) if arm=='cold' else learned
        end=phase('new',arm,T1,'unmatched' if arm=='stale' else PIN,used)['results']
        results[arm]=dict(trace=trace,old=old,new=end,learned=learned,final_snapshot_bytes=len(e(used)))
    return dict(archive=PIN,arms=results)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('zipgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(e(run(iso,Path(sys.argv[1]).read_bytes())).decode())
