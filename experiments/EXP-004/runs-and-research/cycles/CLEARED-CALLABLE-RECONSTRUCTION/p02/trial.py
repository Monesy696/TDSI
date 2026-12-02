import importlib.util,base64, hashlib,json,lzma,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent
S=P.parents[1]/'EXTERNAL-TYPED-DISCOVERY'
spec=importlib.util.spec_from_file_location("scan_p02_runner",S/"p02"/"run.py")
scan=importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)
Q=scan.p1
ARM=('erased','restore','ordinary','cold','cold_two','stale')
ANCHOR='jump around right twice'
ORDER='walk around right'
COUNT='look around right'
def suite(iso,src):
    tr,te=[scan.data(src,k,h) for k,h in zip(('train','test'),scan.PINS)]
    assert len(te)==4476 and not set(tr)&set(te)
    target=[q for q in sorted(te) if q not in (ANCHOR,ORDER,COUNT) and 'turn around right' not in q]
    archive=lzma.decompress(base64.b64decode((S/'p02/results/primary.json.xz.b64').read_bytes()))
    assert Q.sha(archive)=='28151ce2c320e6810d33b25b57758df4705a2a15bc3808fbf3c5af901538d782'
    original=next(z['commit']['program'] for z in json.loads(archive)['rows'] if z['arm']=='aligned')
    file=iso.HERE/'current.json'
    def assess(snapshot,items):
        file.write_bytes(Q.enc(snapshot)); out=[]; work=0
        for i in range(0,len(items),400):
            row=[]
            iso.child(dict(phase='check',arm='check',items=items[i:i+400]),lambda m:row.append(m),file)
            assert len(row)==1 and row[0]['op']=='predictions' and len(row[0]['out'])==len(items[i:i+400])
            out+=row[0]['out'];work+=row[0]['calls']
        return out,work
    ([trace],_)=assess(original,[ANCHOR])
    turn=original['atoms']['turn right'][0];times=original['unary']['twice']
    assert trace.count(turn)%times==0
    anchor=dict(count=trace.count(turn)//times,scope=scan.SCOPE)
    retained=dict(original,**{k:{q:v for q,v in original[k].items() if 'around' not in q} for k in ('direction','atoms')})
    file.unlink(); rows=[]
    for arm in ARM:
        ledger=[]; fit=[]; snap=dict(retained,anchor=(None if arm.startswith('cold') else dict(anchor,scope='obsolete') if arm=='stale' else anchor))
        fitted=retained
        if arm!='erased':
            file.write_bytes(Q.enc(snap))
            def callback(m):
                assert not fit
                if m['op']=='commit':
                    fit.append(m);return
                q=m['in']; allow=['order','count'] if arm=='cold_two' else ['order']
                assert m['op']=='query' and len(ledger)<len(allow) and q==allow[len(ledger)]
                fact=dict(first_turn=te[ORDER][0]==turn) if q=='order' else dict(turns=te[COUNT].count(turn))
                resp=dict(ok=True,out=fact); cost=len(Q.enc(resp))+1
                ledger.append(dict(request=m,reply=resp,wire_bytes=cost))
                assert sum(z['wire_bytes'] for z in ledger)<=512
                return resp
            iso.child(dict(phase='fit',arm=arm,scope=scan.SCOPE),callback,file)
            assert len(fit)==1;fitted=fit[0]['program']
        pred,work=assess(fitted,target)
        old,ow=assess(fitted,scan.OLD)
        rows.append(dict(arm=arm,ledger=ledger,fit=fit,snapshot_sha=Q.sha(Q.enc(snap)),snapshot_bytes=len(Q.enc(snap)),
                         pred=pred,old=old,calls=work+ow))
    return dict(anchor=anchor,anchor_trace=trace,old=scan.OLD,target=target,rows=rows,retained=retained)
if __name__=='__main__':
    sys.path.insert(0,str(Q.GATE));iso=types.ModuleType('cartscan');iso.__file__=str(Q.GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as td:
        iso.HERE=Path(td)
        prefix=(S/'p01/learner.py').read_text().split("if r['phase']=='atoms':")[0]
        (iso.HERE/'learner.py').write_text(prefix+(P/'restore.py').read_text())
        print(Q.enc(suite(iso,Path(sys.argv[1]))).decode())
