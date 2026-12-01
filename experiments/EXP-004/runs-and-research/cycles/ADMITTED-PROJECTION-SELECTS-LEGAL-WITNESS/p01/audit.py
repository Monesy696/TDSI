"""Independent adjudicator: use Git index only, verify identifiability via enumerated relation tables."""
import itertools,json,os,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
x=json.loads(Path(sys.argv[1]).read_bytes())
assert len(x['worlds'])==12
names='ABCD'
lookup={g:i for i,g in enumerate(names)}
summary={}
table=lambda b,p:tuple(k^p^c for k in b for c in [0,1])
def run(db,argv,stdin=None):
    env={**os.environ,'GIT_CONFIG_GLOBAL':'/dev/null','GIT_CONFIG_NOSYSTEM':'1','LC_ALL':'C','HOME':str(db)}
    return subprocess.check_output(['git','-C',str(db),*argv],input=stdin,env=env)
def query(db,paths):
    raw=run(db,['check-attr','--cached','--stdin','-z','tdsi-value'],b'\0'.join(p.encode() for p in paths)+b'\0')
    cells=raw[:-1].split(b'\0')
    assert [p.decode() for p in cells[::3]]==paths and all(t==b'tdsi-value' for t in cells[1::3])
    return tuple(int(t) for t in cells[2::3]),len(raw)
def grade(ob,gold):
    return Counter('no' if a is None else 'right' if a==b else 'wrong' for a,b in zip(ob,gold))
universe=[(bits,p) for bits in itertools.product((0,1),repeat=4) if sum(bits)==2 for p in [0,1]]
identities=set()
calls=0
with tempfile.TemporaryDirectory() as t:
    for i,w in enumerate(x['worlds']):
        native={};repos={}
        for version,f in w['fixture'].items():
            db=Path(t)/f'{i}-{version}';db.mkdir();run(db,['init','-q'])
            (db/'.gitattributes').write_text(f);run(db,['add','.gitattributes']);(db/'.gitattributes').unlink()
            repos[version]=db
            z=w['terminal'][version]
            native[version],cost=query(db,z['paths']);calls+=1
            assert native[version]==tuple(z['y']) and cost==z['native_bytes']
        a=native['new-01'];d=native['new-02'];old=a[:4]
        assert a[:4]==d[:4]
        assert [j for j,(b,c) in enumerate(zip(a,d)) if b!=c]==[10,11]
        p=a[4]^old[0];assert a[4:]==table(old,p)
        identities.add((old,p))
        oo,_=query(repos['new-01'],[f'old/{g}/separate-old.dat' for g in names]);calls+=1
        assert oo==old==tuple(w['old_prefit']['calls'])
        for o in w['old_receipts']:
            ((v,),raw)=query(repos['new-01'],[o['path']]);calls+=1
            assert o['reply']=={'epoch':'old-01','v':v} and raw==o['native_bytes']
        assert len(w['old_receipts'])==4
        for k,s in w['arms'].items():
            o=s['receipts'][0];row=lookup[o['req']['row']];scope=o['reply']['epoch'];v=o['reply']['v']
            ((pilot,),b)=query(repos[scope],[o['path']]);calls+=1
            assert pilot==v and b==o['native_bytes']
            if k=='overrun':assert len(s['receipts'])==2 and s['receipts'][1]['reply']=={'deny':'budget'} and s['receipts'][1]['native_bytes']==0
            else:assert len(s['receipts'])==1
            possibilities={table(bits,pol) for bits,pol in universe if (k=='nomap' or bits==old) and (scope!='new-01' or bits[row]*(bits[row]^pol)==v)}
            pred=s['calls']['new-01'];fresh=grade(pred[4:],a[4:]);retired=s['calls']['new-02']
            assert len(pred)==len(retired)==12 and tuple(pred[:4])==tuple(retired[:4])==old and retired[4:]==[None]*8
            ok=k in ('indexed','ordinary','overrun') or k=='fixed' and old[0]==1
            assert (len(possibilities)==1)==ok and (fresh['right']==8)==ok and fresh['wrong']==0
            assert s['wire']<=x['caps']['ipc']
            z=summary.setdefault(k,Counter())
            z.update(fresh)
            z.update(new_scoped=int(ok),old_calls=8,paid_pilot=1,denied_attempts=len(s['receipts'])-1,obsolete_received=int(scope!='new-01'),
                     broker_ipc=s['wire'],pilot_native_bytes=b,old_train_native_bytes=sum(r['native_bytes'] for r in w['old_receipts']),
                     search_checks=s['model']['checks'],stored_final=s['serialized'],refused_after_drift=8)
            z.setdefault('wrong',0);z.setdefault('no',0);z.setdefault('right',0)
assert len(identities)==12
print(json.dumps({'native_audit_commands':calls,'per_arm':summary,'worlds':len(identities)},sort_keys=True,indent=2))
