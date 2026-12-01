from pathlib import Path
import sys,json,subprocess,tempfile,zlib,struct,hashlib
from spec import cases,labels,jy,wire,KINDS,ARMS,CAP,RELEASE
ROOT=Path(__file__).resolve().parent
sys.path.append(str(ROOT.parent/"routing"))
sys.path.append(str(ROOT.parent))
from routing_import import acquire

def receipt(zone,lo,hi,epoch=RELEASE):
    data=acquire(zone,lo,hi)
    raw=bytes.fromhex(data["packet"])
    pkt=min((b"\0"+raw,b"\1"+zlib.compress(raw,9)),key=lambda x:(len(x),x))
    return dict(zone=zone,bounds=[lo,hi],epoch=epoch,packet=pkt.hex(),cost=len(pkt),
                native_bytes=data["prices"][0])
def child(action,**kw):
    out=subprocess.check_output([sys.executable,str(ROOT/"worker.py"),action],
                                 input=wire(kw),timeout=5)
    return json.loads(out)
def policy(k,a,p):
    n=len(a)
    if not n:return []
    cost=lambda i,j:p[f"{i}:{j}"]
    if k=="ordinary-exact":
        s=[(0,[])]+[(10**9,[]) for _ in a]
        for j in range(1,n+1):
            s[j]=min((s[i][0]+cost(i,j-1),s[i][1]+[[i,j-1]]) for i in range(j))
        return s[-1][1]
    if k=="bulk":return [[0,n-1]]
    c=[];i=0
    for j in range(1,n):
        if a[j][0]-a[j-1][1]>86400:c.append([i,j-1]);i=j
    c.append([i,n-1])
    return min([c,[[0,n-1]]],key=lambda r:(sum(cost(i,j) for i,j in r),r))
def run(d):
    r={}
    assert Path("/usr/share/zoneinfo/tzdata.zi").read_text().splitlines()[0]=="# version "+RELEASE
    for key,(rg,a,b) in cases().items():
        p=d/(key+".json"); kw=dict(file=str(p))
        A=receipt(a,jy(2013),jy(2021))
        assert A["cost"]<=CAP
        ch=child("compile",**kw,frame=A); kw["sha"]=ch["sha"]
        old=[labels(2017,rg,"single")[0]]
        prior=child("project",**kw,A=old)
        ws={}
        for kind in KINDS:
            yrs=(2014,2016,2018,2020) if kind=="sparse" else (2019,)
            w,x=map(list,zip(*(labels(y,rg,kind) for y in yrs)))
            now=child("project",**kw,A=w)
            uv=now["utc"]; q={}
            for i,(l,_) in enumerate(uv):
                for j in range(i,len(uv)):
                    q[f"{i}:{j}"]=receipt(b,l,uv[j][1],"old-fixture" if kind=="old-version" else RELEASE)
            prices={k:v["cost"] for k,v in q.items()}
            bill=(1+2*len(q)) if q else 0
            packed=b"\1"+b"".join(struct.pack(">H",z) for z in prices.values()) if q else b""
            assert len(packed)==bill
            paths={}
            for arm in ARMS:
                used=A["cost"]; quotes=used+bill<=CAP
                if quotes:used+=bill
                plan=policy(arm,uv,prices) if quotes else []
                acquisition=[];receipts=[]
                for ix,(i,j) in enumerate(plan):
                    code=f"{i}:{j}"; row=q[code]; fee=row["cost"]
                    permitted=used+fee<=CAP
                    hidden=kind=="partial" and ix==len(plan)-1
                    before=used
                    if permitted:used+=fee
                    if permitted and not hidden:receipts.append(row)
                    acquisition.append([code,before,fee,used,permitted,hidden])
                answer=child("join",**kw,A=w,B=x,receipts=receipts,unsafe=arm=="skip-checks")
                paths[arm]=dict(plan=plan,acquisition=acquisition,result=answer,charged=used,
                                  quotes_delivered=quotes)
            ws[kind]=dict(A=w,B=x,projection=now,quotes_hex=packed.hex(),provider=q,
                           arms=paths,provider_calls=len(q))
        after=child("project",**kw,A=old)
        r[key]=dict(pair=[a,b],A_receipt=A,checkpoint=ch,old_windows=old,
                    old_before=prior,old_after=after,worlds=ws)
    return dict(release=RELEASE,cap=CAP,runs=r)
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:print(wire(run(Path(d))).decode())
