import itertools,json,os,subprocess,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent
G=P.parents[2]/'W00'/'gate'
groups=list('ABCD');OLD='old-01';NEW='new-01';CHANGED='new-02'
arms=('indexed','ordinary','nomap','fixed','stale','overrun')
def ser(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def git(path,*args,data=None):
    env=dict(PATH=os.environ['PATH'],HOME=str(path),GIT_CONFIG_GLOBAL='/dev/null',GIT_CONFIG_NOSYSTEM='1',LC_ALL='C')
    return subprocess.check_output(['git','-C',str(path),*args],env=env,input=data)
def rules(bits,p,changed):
    text=['*.dat tdsi-value=0']
    for g,a in zip(groups,bits):
        eff=p^int(changed and g=="D")
        text.extend([f'old/{g}/*.dat tdsi-value={a}',f'pilot/{g}/*.dat tdsi-value={a*(a^eff)}',
                     f'apply/{g}/left/*.dat tdsi-value={a^eff}',f'apply/{g}/right/*.dat tdsi-value={a^eff^1}'])
    return '\n'.join(text)+'\n'
def path(g,c,stem):
    return f'old/{g}/{stem}.dat' if c is None else f'apply/{g}/'+('right' if c else 'left')+f'/{stem}.dat'
def official(db,paths):
    raw=git(db,'check-attr','-z','--stdin','tdsi-value',data=b''.join(p.encode()+b'\0' for p in paths))
    parts=raw.split(b'\0');assert parts.pop()==b''
    assert len(parts)==3*len(paths)
    return [int(parts[i]) for i in range(2,len(parts),3)],len(raw)
def main(iso):
    worlds=[]
    oldcase=[(g,None) for g in groups];newcase=list(itertools.product(groups,(0,1)))
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for w,(bits,p) in enumerate(itertools.product(sorted(set(itertools.permutations((0,0,1,1)))),(0,1))):
            repos={}
            fixture={}
            for epoch in (NEW,CHANGED):
                db=root/f"{w}-{epoch}"; db.mkdir();git(db,'init','-q');(db/'.gitattributes').write_text(rules(bits,p,epoch==CHANGED))
                fixture[epoch]=rules(bits,p,epoch==CHANGED);repos[epoch]=db
            def stage(phase,mounted=False,epoch=NEW,cases=None,arm=None,allowed=0,snapshot=None):
                out=[]; ledger=[]
                ip=dict(phase=phase,groups=groups,old=OLD,new=epoch,arm=arm,mounted=mounted,cases=cases)
                paid=0
                def handle(r):
                    nonlocal paid
                    assert not out
                    if r['op']!='read':out.append(r);return
                    assert phase in ('old','fit') and r['row'] in groups
                    observed=0; physical=None
                    if paid>=allowed:q={'deny':'budget'}
                    else:
                        physical=path(r['row'],None,'teach') if phase=='old' else f"pilot/{r['row']}/receipt.dat"
                        real=CHANGED if arm=='stale' else epoch
                        (v,),observed=official(repos[real],[physical])
                        q=dict(v=v,epoch=OLD if phase=='old' else real);paid+=1
                    ledger.append(dict(req=r,reply=q,native_bytes=observed,wire=len(ser(r))+len(ser(q))+2,path=physical))
                    return q
                iso.child(ip,handle,snapshot)
                assert len(out)==1
                return out[0],ledger,len(ser(ip))+len(ser(out[0]))+2
            fit,old_receipts,initial_wire=stage('old',allowed=4)
            snap=iso.HERE/'state.json'; snap.write_bytes(ser(fit))
            old_pred,old_nobuf,old_wire=stage('call',True,cases=oldcase,snapshot=snap)
            assert not old_nobuf and len(old_receipts)==4
            (gold,oldbytes)=official(repos[NEW],[path(g,c,'separate-old') for g,c in oldcase])
            assert old_pred['out']==gold
            val={}
            for epoch in (NEW,CHANGED):
                paths=[path(g,c,'heldout-unseen') for g,c in (oldcase+newcase)]
                yy,b=official(repos[epoch],paths);val[epoch]=dict(paths=paths,y=yy,native_bytes=b)
            rows={}
            for arm in arms:
                source=arm!='nomap';snap.write_bytes(ser(fit))
                new,ledger,fit_wire=stage('fit',source,arm=arm,allowed=1,snapshot=snap if source else None)
                # No-reuse ablation removes old map from acquisition only. Retain independently qualified old callable.
                if not source and new['polarity'] is None:
                    new={**new,'old':fit['old'],'map':fit['map']}
                snap.write_bytes(ser(new))
                calls={}
                wires=initial_wire+old_wire+fit_wire
                for epoch in (NEW,CHANGED):
                    f,l,size=stage('call',True,epoch=epoch,cases=oldcase+newcase,snapshot=snap)
                    assert not l
                    calls[epoch]=f['out'];wires+=size
                ipc=sum(q['wire'] for q in old_receipts+ledger)+wires
                assert ipc<=2048 and sum(bool(q['native_bytes']) for q in ledger)==1
                rows[arm]=dict(model=new,receipts=ledger,calls=calls,wire=ipc,serialized=len(ser(new)))
            worlds.append(dict(fixture=fixture,old_receipts=old_receipts,old_prefit=dict(calls=old_pred['out'],native_bytes=oldbytes),terminal=val,arms=rows))
    return dict(worlds=worlds,git=subprocess.check_output(['git','--version'],text=True).strip(),caps={'observations':5,'ipc':2048},cases=oldcase+newcase)
if __name__=='__main__':
    sys.path.insert(0,str(G)); iso=types.ModuleType('attrgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(ser(main(iso)).decode())
