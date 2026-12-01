import base64,hashlib,importlib.util,json,os,resource,struct,subprocess,sys,tempfile,time,zlib
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parent
def imported():
    spec=importlib.util.spec_from_file_location("previous",ROOT.parent/"p01"/"trial.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
p=imported()
CAP=2181
MODES=("plain","zlib","digest","cold","none")
POLICIES=("probe","direct")
class Ledger:
    def __init__(self):
        self.rows=[];self.total=0
    def fits(self,n):
        return self.total+n<=CAP
    def row(self,name,quote,raw=None):
        assert (raw is None) == (not self.fits(quote))
        n=len(raw) if raw is not None else 0
        assert n<=quote
        self.total+=n
        self.rows.append(dict(event=name,quote=quote,bytes=n,total=self.total,
              packet=None if raw is None else base64.b64encode(raw).decode()))
        return raw
    def read(self,name,path):
        size=path.stat().st_size
        if not self.fits(size):
            return self.row(name,size)
        with path.open("rb") as f:
            raw=os.pread(f.fileno(),size,0)
        assert len(raw)==size
        return self.row(name,size,raw)
    def write(self,name,path,data):
        if not self.fits(len(data)):
            return self.row(name,len(data))
        with path.open("xb") as f:
            assert f.write(data)==len(data)
            f.flush();os.fsync(f.fileno())
        return self.row(name,len(data),data)
def invoke(auth,stored,new,codec,old_inputs,new_inputs,telemetry):
    ctl=p.ser(dict(auth=auth,epoch=auth["epoch"],codec=codec,old_inputs=old_inputs,new_inputs=new_inputs))
    wire=b"".join(struct.pack(">I",len(frame))+frame for frame in (ctl,stored,new))
    t=time.monotonic()
    with subprocess.Popen([sys.executable,"-I","-B",str(ROOT/"worker.py")],cwd=ROOT,
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as child:
        out,err=child.communicate(wire,timeout=15)
        assert child.returncode==0,err.decode(errors="replace")
    assert not err
    telemetry.append(dict(pid=child.pid,wall_s=time.monotonic()-t,stdin_bytes=len(wire),
                          stdout_bytes=len(out),artifact_bytes=len(stored)+len(new)))
    return json.loads(out),child.pid
def run(path,w,codec,policy,tel):
    old,new,cap=p.fixture(path,w);assert cap==CAP
    L=Ledger()
    ob=L.read("producer-old-v0",old)
    a0=path/"auth0";a0.write_bytes(p.ser(dict(epoch=0,old=p.sha(ob),role="validator")))
    auth0=json.loads(L.read("auth-v0",a0))
    initial=L.read("client-old-initial",old)
    first,pid0=invoke(auth0,initial,b"","plain",p.OTERM,[],tel)
    assert first["old_loaded"]
    if codec in ("plain","zlib","digest"):
        save=initial if codec=="plain" else zlib.compress(initial,level=9) if codec=="zlib" else hashlib.sha256(initial).digest()
        assert L.write("checkpoint-write",path/"checkpoint",save) is not None
        del save
    del ob,initial
    o=L.read("producer-old-v1",old);n=L.read("producer-new-v1",new)
    a1=path/"auth1";a1.write_bytes(p.ser(dict(epoch=1,old=p.sha(o),new=p.sha(n),role="validator")))
    auth=json.loads(L.read("auth-v1",a1));del o
    restored=b""
    if codec in ("plain","zlib","digest"):
        restored=L.read("checkpoint-read",path/"checkpoint") or b""
    if codec=="cold":
        restored=L.read("client-old-repeat",old) or b""
    before=L.total;model=None;obs=[];native_calls=0;new_schema=b""
    if policy=="direct":
        new_schema=L.read("authorized-whole-new-schema",new) or b""
    else:
        server=Draft202012Validator(json.loads(n))
        def permit(x):
            nonlocal native_calls
            quote=max(len(p.ser(dict(x=x,y=b))) for b in (True,False))
            if not L.fits(quote):
                L.row("native-observation",quote);return None
            native_calls+=1
            reply=p.ser(dict(x=x,y=server.is_valid(x)))
            with (path/"receipt").open("wb") as f:
                assert f.write(reply)==len(reply)
            with (path/"receipt").open("rb") as f:
                actual=os.pread(f.fileno(),len(reply),0)
            assert len(actual)==len(reply)
            return json.loads(L.row("native-observation",quote,actual))
        model,obs=p.learn("ordinary",permit)
    del n
    end,pid1=invoke(auth,restored,new_schema,codec,p.OTERM,p.TERM if policy=="direct" else [],tel)
    assert pid0!=pid1
    prediction=end["new"] if policy=="direct" else [None if model is None else p.predicts(model,x) for x in p.TERM]
    return dict(events=L.rows,total=L.total,pre_new=before,old_before=first["old"],old_after=end["old"],
                old_loaded=end["old_loaded"],new_loaded=end["new_loaded"],new=prediction,
                model=model,observed=obs,native_calls=native_calls,two_completed_children=True)
def main(to):
    telemetry={};result={}
    r0=resource.getrusage(resource.RUSAGE_CHILDREN)
    with tempfile.TemporaryDirectory() as t:
        for w in range(2):
            result[str(w)]={}
            for codec in MODES:
                for policy in POLICIES:
                    key=codec+"-"+policy; tel=[];telemetry[f"{w}:{key}"]=tel
                    result[str(w)][key]=run(Path(t)/f"{w}-{key}",w,codec,policy,tel)
    r=resource.getrusage(resource.RUSAGE_CHILDREN)
    to.write_text(json.dumps(dict(per_arm=telemetry,child_user_s=r.ru_utime-r0.ru_utime,
                child_sys_s=r.ru_stime-r0.ru_stime,child_peak_rss_KiB=r.ru_maxrss),sort_keys=True,indent=2)+"\n")
    print(p.ser(dict(cap=CAP,worlds=result)).decode())
if __name__=="__main__":
    main(Path(sys.argv[1]))
