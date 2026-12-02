import base64,hashlib,io,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
P=Path(__file__).resolve().parent; EXPECT={'role':'reference','epoch':'e2'}; QUERIES=[-5,4,8,19]
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':')).encode()
def hashb(b):return hashlib.sha256(b).hexdigest()
def make(parts):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for k,v in parts.items():z.writestr(zipfile.ZipInfo(k),enc(v))
    return b.getvalue()
def fixture(a,b,role='reference',epoch='e2'):
    f=[[0,b],[1,a+b]];blob=enc(f);h=dict(role=role,epoch=epoch,size=len(blob),sha=hashb(blob))
    return make({'header.json':h,'calibration.json':f})
def rawread(p,n):
    with zipfile.ZipFile(p) as z:return z.read(n)
def variants(a,b):
    right=fixture(a,b)
    return {'clean':[right], 'wrong-role':[fixture(a+2,b+3,'diagnostic'),right],
        'wrong-epoch':[fixture(a+3,b,'reference','e1'),right],
        'same-bytes-role':[fixture(a,b,'diagnostic'),right],
        'no-remedy':[fixture(a+1,b+7,'diagnostic')]}
def run(root,blobs,policy):
    root.mkdir();paths=[]
    for i,blob in enumerate(blobs):
        p=root/(str(i)+'.zip');p.write_bytes(blob);paths.append(p)
    budget=5;log=[];proof={};value=None;origin=None;procs=0
    def action(kind,i,before):
        nonlocal budget,procs
        price={'header':1,'payload':3}[kind]
        e=dict(kind=kind,i=i,cost=price,after=budget,done=False,stage=before)
        if budget<price:log.append(e);return None
        budget-=price;e['done']=True;e['after']=budget
        if kind=='header':
            if policy in ('pre','post'):
                script=subprocess.run([sys.executable,'-I','-B','-S',str(P/'verifier.py')],
                  input=enc(dict(EXPECT,path=str(paths[i])))+b'\n',stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                  timeout=5,check=True)
                rec=json.loads(script.stdout);procs+=1
            else:
                raw=rawread(paths[i],'header.json');d=json.loads(raw)
                shape=set(d)=={'role','epoch','size','sha'} and len(bytes.fromhex(d['sha']))==32 and d['size']>0
                ok=shape and (policy=='hash-only' or {k:d[k] for k in EXPECT}==EXPECT)
                rec=dict(ok=ok,shape=shape,header=d,bytes=len(raw))
            proof[i]=rec;result=rec;e['scope_ok']=rec['ok'];e['bytes']=rec['bytes'];e['header']=rec['header']
        else:
            if policy in ('pre','ordinary','hash-only'):
                assert proof.get(i,{}).get('ok') is True
            data=rawread(paths[i],'calibration.json')
            result=dict(values=json.loads(data),sha=hashb(data),bytes=len(data))
            e.update(result)
        log.append(e);return result
    for i in range(len(paths)):
        if policy=='post':
            s=action('payload',i,'before-proof')
            if s is None:break
            h=action('header',i,'after-spend')
            if not h or not h['ok']:continue
        else:
            h=action('header',i,'before-release')
            if not h:break
            if not h['ok']:continue
            s=action('payload',i,'after-proof')
            if s is None:break
        if s['sha']!=h['header']['sha'] or s['bytes']!=h['header']['size']:continue
        assert [x for x,_ in s['values']]==[0,1]
        y0,y1=[p[1] for p in s['values']];f=y1-y0
        value=[f*x+y0 for x in QUERIES];origin=i;break
    return dict(port=value,origin=origin,ledger=log,balance=budget,processes=procs,
        archives=[base64.b64encode(x).decode() for x in blobs])
def main(tmp):
    worlds={}
    for w in (0,1):
        a,b=[(2,5),(4,-1)][w]
        stock=variants(a,b)
        runs={s:{p:run(Path(tmp)/f'{w}-{s}-{p}',stock[s],p) for p in ('pre','ordinary','post','hash-only')}
           for s in ('clean','wrong-role','wrong-epoch','same-bytes-role','no-remedy')}
        # Separate scorer archive is constructed after the actor finishes; it is never an actor input.
        truth=make({'held.json':[[x,a*x+b] for x in QUERIES]})
        worlds[str(w)]=dict(arms=runs,oracle=base64.b64encode(truth).decode())
    return dict(version=list(sys.version_info[:3]),tests=QUERIES,worlds=worlds,scope=EXPECT,max_budget=5)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:print(enc(main(t)).decode())
