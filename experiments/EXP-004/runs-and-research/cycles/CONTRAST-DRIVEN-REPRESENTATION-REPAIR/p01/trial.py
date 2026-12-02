import csv,json,sys,tempfile,types
from pathlib import Path
P=Path(__file__).resolve().parent;G=P.parents[2]/'W00'/'gate'
sc=dict(s17=[',','"',True],s32=[';',chr(39),False])
ARMS=['indexed','ordinary','flat','none','shallow','stale','authority']
plain=['ab,cd','ab;cd','a|b']
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def cp(w,d,q,s):
    try:return ['ok',next(csv.reader([w],delimiter=d,quotechar=q,strict=s))]
    except csv.Error:return ['error']
def main(iso):
    worlds={}
    for name,(d,q,strict) in sc.items():
        old=['p'+d+'q',d+'p'+d+d+'q'+d,'s'+d+' t ']
        test=[q+'x'+d+'z'+q+d+'Y','a'+d+q+'x'+d+'y'+q+d,q+'k'+q+q+'v'+q+d,
              d+q+q+d,'k'+q+'r'+d+'o',q+'z'+d+'x',q+'a'+q+'!'+d+'z',q+'a'+q+q+'b']
        final=old+test+['','a\nb']
        vals=[cp(v,d,q,strict) for v in old+test]
        offer={}
        for m in ['"',chr(39)]:
            offer[m+'a'+d+'a'+m+d+'b']='contrast'
        offer.update({q+'a'+q+q+'b'+q+d+'c':'double',q+'a'+d+'b':'eof',q+'a'+q+'b'+d+'c':'tail','a'+q+'b'+d+'c':'bare'})
        def stage(phase,arm,snap=None,**kw):
            ip=dict(phase=phase,arm=arm,epoch=name,mounted=snap is not None,**kw)
            if phase=='fit' and arm=='authority':
                ip['documented']={'q':q,'bits':{'double':1,'eof':int(strict),'tail':int(strict),'bare':1}}
            trace=[];out=[];p=iso.HERE/'state.json'
            if snap is not None:p.write_bytes(enc(snap));assert p.stat().st_size<=4096
            def handle(z):
                if z['op']!='read':out.append(z);return
                assert not out and phase in ('old','fit')
                row=z['row'];assert row in (plain if phase=='old' else offer) and len(trace)<(3 if phase=='old' else 6)
                assert row not in [a['row'] for a,_,_ in trace]
                ep='obsolete' if arm=='stale' and offer[row]=='double' else name
                r=dict(epoch=ep,v=cp(row,d,q,strict));trace.append([z,r,len(enc(z))+len(enc(r))+2]);return r
            iso.child(ip,handle,p if snap is not None else None)
            assert len(out)==1
            return dict(input=ip,out=out[0],trace=trace,wire=len(enc(ip))+len(enc(out[0]))+2+sum(z[2] for z in trace),state_b=len(enc(snap)) if snap is not None else 0)
        i=stage('old','initial',plain=plain);s=i['out']['state'];a=stage('terminal','qual',s,cases=old)
        assert a['out']['out']==vals[:3]
        rows={}
        for arm in ARMS:
            f=stage('fit',arm,s);o=stage('terminal',arm,f['out']['state'],cases=final)
            assert sum(z['wire'] for z in (i,a,f,o))<=16384
            rows[arm]=dict(fit=f,test=o)
        worlds[name]=dict(definition=[d,q,strict],truth=vals,old=i,qual=a,rows=rows)
    return dict(version=list(sys.version_info[:3]),scopes=worlds)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('csvgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(enc(main(iso)).decode())
