import base64,hashlib,json,lzma,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent
G=P.parents[2]/'W00/gate'
sys.path.insert(0,str(P.parent))
from run import stream, parse, iso, PINS
PIN='eabf2e0d99bf3c124824b7e1327add4e5a517817d19250caec34da0d1d993b07'
V=PINS['bal082023.dat.gz']; B=1600; S=4
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def size(x):return len(enc(x))+1
def sha(x):return hashlib.sha256(x).hexdigest()
def read():
    b=lzma.decompress(base64.b64decode((P.parent/'results/primary.json.xz.b64').read_bytes()))
    assert sha(b)==PIN;return json.loads(b)
def trial(dev,src):
    g=read()
    data=[[p['cycle'],{q['valid']:q['forecast'] for q in p['targets']}] for p in g['cycles']]
    jobs=['|'.join((o['old'],o['new'],o['valid'])) for o in g['revisions']]
    actual=[(v['wind_error_after']>v['wind_error_before'])-(v['wind_error_after']<v['wind_error_before']) for v in g['revisions']]
    times=sorted({v['valid'] for v in g['revisions'] if v['a'][2]!=v['b'][2]})
    frames={k:[] for k in times}
    for raw,row in stream(src,'bal082023.dat.gz'):
        if row[:2]==['AL','08'] and row[4:6]==['BEST','0'] and row[3] in ('','0','00'):
            k=iso(parse(row[2]))
            if k in frames:frames[k].append(raw)
    assert all(frames.values())
    replies={k:dict(key=k,v=V,payload=b''.join(v).decode('ascii')) for k,v in frames.items()}
    quotes={k:size({'buy':k})+size(y) for k,y in replies.items()}
    early=[]
    def forbidden(m):
        early.append(m)
        if len(early)==1:
            assert m=={'buy':times[0]}
            return {'status':'too_early'}
        assert m=={'denied':True} and len(early)==2
    dev.child(dict(mode='probe',key=times[0]),forbidden)
    assert len(early)==2
    snap=dev.HERE/'snapshot.json'
    def one(req,state=None):
        msg=[]
        if state is not None:snap.write_bytes(enc(state))
        dev.child(req,lambda m:msg.append(m),snap if state is not None else None)
        assert len(msg)==1;return msg[0]
    old=[(data[0][0],t) for t in sorted(data[0][1])[:4]]
    boot=dict(mode='boot',data=data[:6],v=V); adapt=dict(mode='adapt',data=data[6:],v=V)
    old_state=one(boot)['save']
    state=one(adapt,old_state)['save']
    assert set(jobs)<=state['prog'].keys() and not state['proof']
    ledger=[]
    for a in ('gain','ordinary','fixed','blind','unsafe','stale'):
        phase=dict(mode='evidence',arm=a,v=V,prices=quotes,budget=B,slots=S)
        records=[];saved=None;checks=None
        def handle(m):
            nonlocal saved,checks
            if 'save' in m:saved=m['save'];checks=m['checks'];return
            k=m['buy']; assert k in replies and len(records)<S and not any(k==q['request']['buy'] for q in records)
            r=replies[k] if a!='stale' or records else dict(replies[k],v='0'*64)
            w=size(m)+size(r); assert w==quotes[k] and w+sum(t['wire'] for t in records)<=B
            records.append(dict(request=m,reply=r,wire=w,payload_bytes=len(r['payload'].encode('ascii'))))
            return r
        snap.write_bytes(enc(state))
        dev.child(phase,handle,snap)
        assert saved is not None
        o=one(dict(mode='terminal',tasks=jobs,old=old,v=V),saved)
        flags=[x==y for x,y in zip(o['out'],actual,strict=True)]
        res=dict(exact=sum(flags),wrong=sum(x is not None and not ok for x,ok in zip(o['out'],flags)),refuse=o['out'].count(None),
                 old=sum(v==dict(data)[a][t] for v,(a,t) in zip(o['old'],old,strict=True)),
                 dependent_correct=sum(c and row['a'][2]!=row['b'][2] for c,row in zip(flags,g['revisions'])))
        ledger.append(dict(arm=a,receipts=records,outputs=o,score=res,after_keys=sorted(saved['proof']),proposals=checks,
                           state_sha256=sha(enc(saved)),state_bytes=len(enc(saved)),common_evidence_menu_bytes=size(phase)))
    return dict(primary_pin=PIN,best_pin=V,budget=B,slots=S,old=old,tasks=jobs,truth=actual,quotes=quotes,early=early,
        nominal_frozen_common_bytes=g['cycles'] and sum(p['raw_bytes'] for p in g['cycles']),
        common_prep_bytes=size(boot)+size(adapt),prior_bytes=len(enc(old_state)),updated_bytes=len(enc(state)),ledger=ledger)
if __name__=='__main__':
    sys.path.insert(0,str(G));i=types.ModuleType('gate');i.__file__=str(G/'run.py')
    exec(compile(Path(i.__file__).read_text(),i.__file__,'exec'),i.__dict__)
    with tempfile.TemporaryDirectory() as z:
        i.HERE=Path(z);(i.HERE/'learner.py').write_bytes((P/'learner.py').read_bytes())
        print(enc(trial(i,Path(sys.argv[1]))).decode())
