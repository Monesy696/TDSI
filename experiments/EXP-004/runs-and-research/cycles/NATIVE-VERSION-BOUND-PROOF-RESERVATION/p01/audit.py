import base64,json,os,subprocess,sys,tempfile
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
env=dict(os.environ,LC_ALL='C',GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null')
def git(p,*a):return subprocess.run(['git','-C',str(p),*a],check=True,capture_output=True,env=env,timeout=5).stdout
def current(p,rev):
    z=git(p,'cat-file','blob',rev+':route.json')
    s=json.loads(z)
    authorized=s==dict(path='approved/value.json',role='reference')
    if not authorized:return None
    path=s['path'];raw=git(p,'cat-file','blob',rev+':'+path)
    blob=git(p,'rev-parse',rev+':'+path)
    z=json.loads(raw); y0=z[0][1];y1=z[1][1]
    return dict(source=dict(commit=rev,path=path,blob=blob.decode().strip()),values=[x*y1+(1-x)*y0 for x in d['tests']])
def accounting(p,t):
    n=d['budget'];clis=0
    for e in t:
        if n<e['limit']:
            assert e.get('denied') is True and n==e['remaining'];continue
        q=git(p,*e['args']);n-=len(q);clis+=1
        assert len(q)==e['bytes'] and e['remaining']==n and q==base64.b64decode(e['output'])
    return [d['budget']-n,clis]
def score(pred,gold,real_commit):
    if pred is None:return dict(exact=0,unqualified=0,numeric=0,refused=len(d['tests']))
    numeric=sum(a==b for a,b in zip(pred['values'],gold['values'])) if gold else 0
    source=pred['source']; good=gold is not None and source==gold['source']
    # Actual moving read can be accidentally contemporaneous (stable); proof remains missing.
    unqualified=int(not good)
    return dict(exact=numeric if good else 0,unqualified=unqualified,numeric=numeric,refused=0,
        actual_commit=real_commit if source['commit']=='moving' else source['commit'])
def check(t,condition,arm,tmp):
    bundle=tmp/'recv.bundle';bundle.write_bytes(base64.b64decode(t['raw_bundle']))
    p=tmp/'repo'
    git(tmp,'clone','-q','--no-checkout','-b','fixture',str(bundle),str(p))
    new=git(p,'rev-parse','fixture').decode().strip()
    old=t['old'];assert new==t['new']
    git(p,'merge-base','--is-ancestor',old,new)
    a=current(p,old);b=current(p,new)
    assert a is not None
    # Replay common old qualification at its anchored old ref, not through current moving head.
    for e in t['initial']:
        q=git(p,*(['rev-parse',old] if e['op']=='ref' else e['args']))
        assert q==base64.b64decode(e['output']) and len(q)==e['bytes']
    h=a['source']['blob'];alias=git(p,'rev-parse',old+':diagnostic/value.json').decode().strip()
    assert alias==h
    if condition=='wrong-role':
        assert b is None and git(p,'rev-parse',new+':diagnostic/value.json').decode().strip()==h
    if condition=='new-commit-same':
        assert old!=new and b['source']['blob']==h
    before=score(t['history'],a,new);after=score(t['current'],b,new)
    if arm in ('typed','ordinary'):
        assert before['exact']==4 and (not b and after['refused']==4 or b and after['exact']==4)
    return dict(history=before,current=after,top_level_git=accounting(p,t['phase']),
        initial_native=[sum(x['bytes'] for x in t['initial']),len(t['initial'])],same_epoch_bytes=bool(b and b['source']['blob']==h),
        bundle_bytes=bundle.stat().st_size)
out={}
with tempfile.TemporaryDirectory() as root:
    for key,a in d['results'].items():
        out[key]={}
        for arm,t in a.items():
            tmp=Path(root)/(key+'-'+arm);tmp.mkdir()
            out[key][arm]=check(t,key.split('-',1)[1],arm,tmp)
print(json.dumps(dict(engine=git(Path(root).parent,'--version').decode().strip(),results=out),sort_keys=True,indent=2))
