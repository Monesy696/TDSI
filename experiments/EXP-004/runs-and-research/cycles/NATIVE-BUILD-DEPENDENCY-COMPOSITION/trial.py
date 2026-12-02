import hashlib,json,os,re,shlex,shutil,subprocess,sys,tempfile
from pathlib import Path
from spec import POINTS,LEAF,PHASE,ARMS,wire

CFILES=Path(__file__).parent/"src"

def trace(args,cwd,pc=None):
    env={**os.environ,"LC_ALL":"C"}
    env.pop("PKG_CONFIG_LIBDIR",None)
    env.pop("PKG_CONFIG_SYSROOT_DIR",None)
    if pc:env["PKG_CONFIG_PATH"]=str(pc)
    else:env.pop("PKG_CONFIG_PATH",None)
    x=subprocess.run(args,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                     timeout=10,check=False)
    def scrub(b):return b.decode("utf-8","replace").replace(str(cwd),"<scope>")
    return dict(status=x.returncode,out=scrub(x.stdout),err=scrub(x.stderr),
        out_bytes=len(x.stdout),err_bytes=len(x.stderr))
def run_ok(args,p,pc=None):
    z=trace(args,p,pc)
    if z["status"]:raise RuntimeError(z)
    return z
def q(flags,m,p,local=False):
    return trace(["pkgconf",*flags,m],p,p/"pc" if local else None)
def flags(t):
    return [x for x in shlex.split(t) if re.fullmatch(r"-l[\w+.-]+|-pthread",x)]
def sha(b):return hashlib.sha256(b).hexdigest()
def persist(path,o):
    b=wire(o)
    with path.open("wb") as f:f.write(b);f.flush();os.fsync(f.fileno())
    dst=path.read_bytes(); assert dst==b
    return json.loads(dst),len(dst),sha(dst)
def init(p,lib,ver):
    p.mkdir();(p/"pc").mkdir()
    for s in ("coeff","transport","stack","driver"):
        shutil.copyfile(CFILES/(s+".c"),p/(s+".c"))
        cmd=["cc","-O2","-c",s+".c","-o",s+".o"]
        if s=="transport" and lib=="libzstd":cmd.insert(1,"-DBACKEND_ZSTD")
        run_ok(cmd,p)
        if s!="driver": run_ok(["ar","rcs","lib"+s+".a",s+".o"],p)
    nodes={"coeff":(1,"gmp"),"transport":(ver,lib+", gmp"),"stack":(1,"coeff, transport >= 2")}
    for key,(v,deps) in nodes.items():
        data=f"Name: {key}\nDescription: bounded laboratory component\nVersion: {v}\nLibs: -l{key}\nRequires.private: {deps}\n"
        (p/"pc"/(key+".pc")).write_text(data)
    return {key:dict(pc_hash=sha((p/"pc"/(key+".pc")).read_bytes()),
        archive_hash=sha((p/("lib"+key+".a")).read_bytes())) for key in nodes}

def capture(p,leaf):
    # Native independent grants restricted to actual local records and previously observed leaves.
    local={}
    for m in ("stack","coeff","transport"):
        a={n:q(opt,m,p,True) for n,opt in (
            ("ver",["--modversion"]),("deps",["--print-requires-private"]),("public",["--libs"]))}
        # pkgconf reports missing version even for plain queries on the parent.
        v=(p/"pc"/(m+".pc")).read_text().splitlines()[2].split(":",1)[1].strip()
        raw=(p/"pc"/(m+".pc")).read_text().splitlines()[-1].split(":",1)[1].strip()
        if a["deps"]["status"]:
            deps=[s.strip() for s in raw.split(",")]
        else:
            deps=a["deps"]["out"].splitlines()
        dt={}
        for line in deps:
            rx=re.fullmatch(r"([A-Za-z0-9_.+-]+)(?:\s*>=\s*([0-9]+))?",line.strip())
            if not rx:raise ValueError(line)
            dt[rx[1]]=int(rx[2] or 0)
        local[m]=dict(ver=int(v),needs=dt,flags=["-l"+m],native_grants=a,
                       file_read_bytes=(p/"pc"/(m+".pc")).stat().st_size)
    return local|leaf

def plan(g,arm):
    reachable=[]; pending=["stack"]
    while pending:
        t=pending.pop(0)
        if t in reachable:continue
        reachable.append(t)
        for d,v in g[t]["needs"].items():
            if g[d]["ver"]<v:return None
            pending.append(d)
    if arm=="first-dfs":
        out=[]
        def walk(t):
            if t in out:return
            out.append(t)
            for d in g[t]["needs"]:walk(d)
        walk("stack")
    else:
        out=[]; left=set(reachable)
        while left:
            choices=[r for r in reachable if r in left and not any(r in g[x]["needs"] for x in left)]
            if not choices:raise ValueError("cycle outside grammar")
            out.append(choices[0]);left.remove(choices[0])
    return [f for m in out for f in g[m]["flags"]]

def build(p,rs):
    if rs is None:return dict(state="refused",flags=None)
    root=["cc","driver.o","-L.","-Wl,-Bstatic",*rs,"-Wl,-Bdynamic","-o","probe"]
    lk=trace(root,p)
    if lk["status"]:return dict(state="link-failed",flags=rs,link=lk)
    exe=[trace(["./probe",str(n)],p) for n in POINTS]
    return dict(state="ran",flags=rs,link=lk,exe=exe)

def main(root):
    proc={}
    for name in LEAF:
        a=q(["--modversion"],name,root); z=q(["--static","--libs"],name,root)
        assert not (a["status"] or z["status"]) and flags(z["out"])
        proc[name]=dict(ver=0,needs={},flags=flags(z["out"]),native=[a,z])
    leaf,lb,lsha=persist(root/"leaf.json",proc)
    shutil.copyfile(CFILES/"leaf.c",root/"leaf.c")
    leaf_flags=[f for n in LEAF for f in leaf[n]["flags"]]
    def old():
        run_ok(["cc","leaf.c","-Wl,-Bstatic",*leaf_flags,"-Wl,-Bdynamic","-o","leaf"],root)
        return run_ok(["./leaf"],root)
    before=old()
    hist={};stale=None
    for name,(lib,ver) in PHASE.items():
        p=root/name
        forms=init(p,lib,ver)
        graph=capture(p,leaf)
        pub=q(["--libs"],"stack",p,True)
        nat=q(["--static","--libs"],"stack",p,True)
        safe=plan(graph,"scoped-dag")
        if stale is None:
            _,frozen_bytes,frozen_sha=persist(root/"frozen-closure.json",dict(flags=safe,
                root_pc_hash=forms["stack"]["pc_hash"]))
            stale=safe
        persisted,size,digest=persist(p/"contract.json",dict(plan=safe,metadata=forms))
        solutions={"scoped-dag":persisted["plan"],"ordinary-pkgconf":flags(nat["out"]) if not nat["status"] else None,
                   "root-only-stale":stale,"first-dfs":plan(graph,"first-dfs"),
                   "public-only":flags(pub["out"]) if not pub["status"] else None}
        hist[name]=dict(graph={k:v for k,v in graph.items() if k not in LEAF},forms=forms,native=nat,public=pub,
                        arms={a:build(p,solutions[a]) for a in ARMS},state_bytes=size,state_sha=digest)
    return dict(leaf=leaf,leaf_bytes=lb,leaf_sha=lsha,old_pre=before,old_post=old(),
                closure_bytes=frozen_bytes,closure_sha=frozen_sha,phases=hist)
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:print(wire(main(Path(d))).decode())
