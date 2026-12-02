import sys,hashlib,importlib.util,json,os,shutil,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location("old_p01",ROOT/"trial.py")
p01=importlib.util.module_from_spec(spec);spec.loader.exec_module(p01)
CAP=80
PTS=(19,29,59)
PARENTS="fa10e126410fccac75a0c8de5d8183ca82e820840809fe660596dbb5afc30922"

def encode(data):
    return json.dumps(data,sort_keys=True,separators=(",",":")).encode()
def digest(obj):
    return hashlib.sha256(encode(obj)).digest()
def ordinary(z):
    return p01.flags(z["out"]) if z and not z["status"] else None
def run(root):
    b=(ROOT/"results/primary.json").read_bytes()
    assert hashlib.sha256(b).hexdigest()==PARENTS
    old=json.loads(b)
    accepted={digest(w["forms"]).hex():w["arms"]["scoped-dag"]["flags"] for w in old["phases"].values()
              if w["arms"]["scoped-dag"]["state"]=="ran"}
    runs={}
    for label,(codec,v) in p01.PHASE.items():
        p=root/label
        forms=p01.init(p,codec,v)
        old_flags=accepted.get(digest(forms).hex())
        old_before=p01.build(p,old_flags)
        local=Path(__file__).parent
        for f in ("report.cc","driver.cc"):shutil.copyfile(local/f,p/f)
        for f in ("report","driver"):
            p01.run_ok(["c++","-O2","-c",f+".cc","-o",f+"2.o"],p)
        p01.run_ok(["ar","rcs","libreport.a","report2.o"],p)
        (p/"pc"/"report.pc").write_text("Name: report\nDescription: laboratory GMP++ wrapper\nVersion: 1\n"
             "Requires.private: stack >= 1, gmpxx\nLibs: -lreport\n")
        scope=digest(forms)
        scopes={}
        def arm(policy):
            used=0;ledger=[]
            def call(kind,raw,action):
                nonlocal used
                if kind=="scope":
                    z=dict(status=0,out=raw.hex(),out_bytes=len(raw),err="",err_bytes=0)
                else:
                    z=action()
                width=z["out_bytes"]+1  # one status byte and successful/result payload
                fits=used+width<=CAP
                before=used
                if fits:used+=width
                ledger.append(dict(route=kind,before=before,after=used,query_result=z,wire_bytes=width,admitted=fits))
                return z if fits else None
            def ask(kind,what,flags,local=True):
                return call(kind,None,lambda:p01.q(flags,what,p,local))
            if policy=="direct":
                flags=ordinary(ask("new-native","report",["--static","--libs"]))
            elif policy=="full-review":
                q=ask("old-native","stack",["--static","--libs"])
                flags=ordinary(ask("new-native","report",["--static","--libs"])) if ordinary(q) else None
            elif policy=="scope-delta":
                q=call("scope",scope,None)
                parent=accepted.get(q["out"]) if q else None
                flags=None
                if parent:
                    z=ask("direct-root","report",["--libs"])
                    d=ask("private-root","report",["--print-requires-private"])
                    # Reuse registered parent closure only for the witnessed
                    # obligations. Last-occurrence de-dup retains shared GMP late.
                    if ordinary(z) and d and not d["status"] and set(d["out"].splitlines())=={"stack >= 1","gmpxx"}:
                        e=ask("cxx-leaf","gmpxx",["--static","--libs"],False)
                        if ordinary(e):
                            joined=ordinary(z)+parent+ordinary(e)
                            flags=list(reversed(list(dict.fromkeys(reversed(joined)))))
            else:raise ValueError(policy)
            lk=None;out=[]
            if flags:
                lk=p01.trace(["c++","driver2.o","-L.","-Wl,-Bstatic",*flags,"-Wl,-Bdynamic","-o","report-app"],p)
                if not lk["status"]:out=[p01.trace(["./report-app",str(x)],p) for x in PTS]
            return dict(spent=used,ledger=ledger,flags=flags,link=lk,outputs=out)
        for policy in ("direct","full-review","scope-delta"):scopes[policy]=arm(policy)
        runs[label]=dict(identity=scope.hex(),parent_flags=old_flags,old_before=old_before,
                         old_after=p01.build(p,old_flags),arms=scopes)
    return dict(prior_sha=PARENTS,prior_bytes=len(b),cap=CAP,runs=runs)
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as d:print(encode(run(Path(d))).decode())
