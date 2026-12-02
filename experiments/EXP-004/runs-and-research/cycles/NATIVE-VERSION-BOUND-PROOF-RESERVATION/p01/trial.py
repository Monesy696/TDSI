import base64,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
Q=[-3,4,10,17];CAP=256
env=dict(os.environ,GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL='/dev/null',GIT_AUTHOR_DATE='2025-04-01T12:00:00+0000',GIT_COMMITTER_DATE='2025-04-01T12:00:00+0000',LC_ALL='C')
def js(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def cmd(p,*a):
    return subprocess.run(['git','-C',str(p),*a],check=True,capture_output=True,timeout=5,env=env).stdout
def build(p,w,kind):
    p.mkdir()
    cmd(p,'init','-q','--object-format=sha1','-b','fixture')
    cmd(p,'config','user.name','Fixture');cmd(p,'config','user.email','fixture@example.invalid')
    def save(x,v):
        f=p/x;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(v)
    def cal(a,b):return js([[0,b],[1,a+b]]).ljust(32)
    src='approved/value.json';diag='diagnostic/value.json'
    olddata=cal(2+w,5-w); newdata=cal(7+w,-3)
    save(src,olddata);save(diag,olddata)
    save('route.json',js(dict(role='reference',path=src)))
    cmd(p,'add','.');cmd(p,'commit','-qm','old')
    old=cmd(p,'rev-parse','fixture').decode().strip()
    if kind!='stable':
        if kind=='new-data':save(src,newdata)
        elif kind=='wrong-role':save('route.json',js(dict(role='diagnostic',path=diag)))
        else:save('release.txt',b'legitimate new marker; artifact bytes unchanged\n')
        cmd(p,'add','.');cmd(p,'commit','-qm','new')
    new=cmd(p,'rev-parse','fixture').decode().strip()
    return old,new
class Ledger:
    def __init__(self,root):self.root=root;self.left=CAP;self.trace=[]
    def f(self,kind,limit,*a):
        e=dict(op=kind,args=a,limit=limit,remaining=self.left)
        if self.left<limit:self.trace.append(e|{'denied':True});return None
        v=cmd(self.root,*a);assert len(v)<=limit
        self.left-=len(v);self.trace.append(e|{'bytes':len(v),'remaining':self.left,
                     'output':base64.b64encode(v).decode()})
        return v
def qx(L,c):
    route=L.f('route',64,'show',c+':route.json')
    if route is None:return
    s=json.loads(route)
    if s!={'role':'reference','path':'approved/value.json'}:return
    b=L.f('blob-id',41,'rev-parse',c+':'+s['path'])
    if b is None:return
    return dict(commit=c,path=s['path'],blob=b.decode().strip())
def take(L,proof,mode):
    if not proof:return None
    b=L.f('data',32,*(('show',proof['commit']+':'+proof['path']) if mode=='ordinary' else ('cat-file','blob',proof['blob'])))
    if b is None:return None
    a,c=json.loads(b);s,t=a[1],c[1]
    return dict(source=proof,values=[s+(t-s)*x for x in Q])
def run(root,kind,w,arm):
    p=root/'git';bundle=root/'fixture.bundle';root.mkdir();old,new=build(p,w,kind)
    # Fall back to old branch state to qualify before the actual fast-forward (generated commits stay present).
    cmd(p,'update-ref','refs/heads/fixture',old,new)
    init=Ledger(p)
    phase1=init.f('ref',41,'rev-parse','fixture').decode().strip()
    token=qx(init,phase1)
    assert token and phase1==old
    cmd(p,'merge-base','--is-ancestor',old,new)
    cmd(p,'update-ref','refs/heads/fixture',new,old)
    t=Ledger(p)
    if arm in ('typed','ordinary','pin-only'):hist=take(t,token,arm)
    elif arm=='moving':
        read=t.f('moving-data',32,'show','fixture:approved/value.json')
        a,b=json.loads(read);hist=dict(source=dict(commit='moving',path='approved/value.json',blob=None),
           values=[a[1]+(b[1]-a[1])*x for x in Q])
    else:hist=None
    if arm=='pin-only':current=None
    else:
        q=t.f('ref',41,'rev-parse','fixture')
        if q:
            c=q.decode().strip();p2=token if c==old else qx(t,c)
            if p2 and hist and hist['source']['blob']==p2['blob']:
                current=dict(source=p2,values=hist['values'])
            else:current=take(t,p2,arm)
        else:current=None
    # Export actual immutable objects for native independent replay.
    cmd(p,'-c','pack.threads=1','bundle','create',str(bundle),'refs/heads/fixture')
    return dict(old=old,new=new,initial=init.trace,phase=t.trace,history=hist,current=current,
                raw_bundle=base64.b64encode(bundle.read_bytes()).decode())
def main(tmp):
    root=Path(tmp)
    return dict(git=cmd(root,'--version').decode().strip(),budget=CAP,tests=Q,
         results={f'{w}-{kind}':{arm:run(root/f'{w}-{kind}-{arm}',kind,w,arm)
         for arm in ('typed','ordinary','current-only','moving','pin-only')}
         for w in (0,1) for kind in ('stable','new-data','wrong-role','new-commit-same')})
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:print(js(main(t)).decode())
