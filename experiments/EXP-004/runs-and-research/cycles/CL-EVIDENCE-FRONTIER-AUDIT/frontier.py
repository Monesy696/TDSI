"""Reanalyse published records and pin their archived audit implementations."""
import base64,gzip,hashlib,json,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
C=HERE.parent
LAB=C/"CL-DELAYED-EVIDENCE"
SHA=re.compile(r"^([a-f0-9]{64})  (\S+)\s*$",re.M)
CASES={
 "P0":(C/"CL-DEV-001-P0","results","run-status.txt","975842bcd46903ae8abdde456c149a332154b13e",("audit.py",)),
 "CL":(C/"CL-DEV-001-CONTINUOUS","results","run-status.txt","c6da84ea7c353f88b079f58befe9d8ec79afa16c",("audit.py","world.py")),
 "D1-R1":(LAB,"d1-r1-results","SHA256SUMS","dab873dcd043d548d1a782a08f6fd728379a4cd6",("recompute_D1.py",)),
 "D2":(LAB,"d2-results","SHA256SUMS","b22f8ff2f38f811c15e0abfb41c0d04bf1081cfb",("d2_audit.py","d2_graph.py")),
}
NATIVE={
 "DOMAIN-P01":("NATIVE-PARTIAL-DOMAIN-COMPOSITION/results",
     "07f67934288b4e8c7b3d4a7adfd35f5d6cd70ac27793434823d1b437ba4ed230",
     "dba652bfb988f02e046ce06e278a474030abd5af95c27c5fb5b11142745c770a"),
 "DOMAIN-P02":("NATIVE-PARTIAL-DOMAIN-COMPOSITION/reach/results",
     "a2308aff56d60dff2e02fc7ac311a0121c68718951833525fcc0ce1916cd4fad",
     "5e8098a716e3988797265ba75eacacd4170c5f43aafa2177564d44685110d36f"),
 "BUILD-P02":("NATIVE-BUILD-DEPENDENCY-COMPOSITION/attest/results",
     "7b7e44f8316e27240114d4c5bad7d6815d01f77f4b9049f55d382dc6e92cdff9",
     "9057dbaa76ab9aa06cbbd7a0464e46d65ab9e09786734c506bdcf03801b6a9f8"),
}
def hash_(b):
    return hashlib.sha256(b).hexdigest()
def load_data(folder,manifest,required):
    hs={f:h for h,f in SHA.findall((folder/manifest).read_text())}
    out={}
    for n in required:
        if n in ("primary.json","replay.json"):
            parts=sorted(folder.glob(n+".gz.b64*"))
            assert parts
            raw=gzip.decompress(base64.b64decode(b"".join(x.read_bytes() for x in parts)))
        else:
            raw=(folder/n).read_bytes()
        assert hash_(raw)==hs[n],(folder,n)
        out[n]=raw
    return out,hs
def source_match(root,sha,files):
    assert subprocess.run(["git","merge-base","--is-ancestor",sha,"HEAD"],cwd=root).returncode==0
    top=Path(subprocess.check_output(["git","rev-parse","--show-toplevel"],cwd=root,text=True).strip())
    ids={}
    for file in files:
        p=root/file
        ref=subprocess.check_output(["git","show",sha+":"+p.relative_to(top).as_posix()],cwd=root)
        assert p.read_bytes()==ref
        ids[file]=hash_(ref)
    return ids
def audit_main():
    repro={};raw={};evals={}
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp)
        for tag,(p,d,manifest,freeze,files) in CASES.items():
            args=("primary.json","replay.json","audit.json")
            if tag=="D1-R1":args+=("regression.json",)
            a,hs=load_data(p/d,manifest,args)
            if tag=="D2":
                ids=source_match(p,freeze,("d2_graph.py","d2_terminal.py","d2_lab.py"))
                later="234fc153a8a06f61dcb4f9f9a630a3330534a0c5"
                ids.update(source_match(p,later,("d2_audit.py",)))
            else:
                ids=source_match(p,freeze,files)
            for k in ("primary.json","replay.json"):(t/k).write_bytes(a[k])
            extra=[str(C/"CL-SHARED-OBSERVATION")] if tag=="D1-R1" else []
            calc=subprocess.check_output([sys.executable,str(p/files[0]),str(t/"primary.json"),
                                          str(t/"replay.json"),*extra],timeout=60)
            assert json.loads(calc)==json.loads(a["audit.json"]),tag
            repro[tag]=dict(hashes=hs,sha=freeze,auditor_sha256=ids,raw_length=len(a["primary.json"]),
                            independently_run_published_auditor=True,
                            auditor_first_result_commit=later if tag=="D2" else None,exact_bytes=calc==a["audit.json"])
            raw[tag]=json.loads(a["primary.json"])
            evals[tag]=json.loads(calc)
    origin,hashes=load_data(LAB/"d1-diagnostic-original","SHA256SUMS",("primary.json","replay.json","audit.json"))
    p0=evals["P0"]
    assert p0["worlds"]["wrong-candidate"]["evaluation"]["wrong"]==4
    assert p0["worlds"]["budget"]["evaluation"]["refuse"]==8
    p0f={w:{k:v[k] for k in ("evaluation","units","denied","guard")} for w,v in p0["worlds"].items()}
    cl={}
    for label,e in evals["CL"]["worlds"].items():
        cl[label]={}
        for a,R in e.items():
            e2=R["terminals"][-1]
            prev=R["terminals"][0]["usable"]
            old_lost=len(set(prev)-set(e2["usable"]))
            earned=len(set(e2["usable"])-set(prev))
            assert not any(z["lost"] for z in R["terminals"])
            assert sum(e2["goals"].values())==48
            caps=raw["CL"]["worlds"][label]["arms"][a]
            assert caps["credits"]==R["credits"]<=40
            assert R["credits"]==sum(z["validation"]+z["observations"] for z in R["ledger"])
            cl[label][a]=dict(net=earned-old_lost,old_lost=old_lost,earned=earned,
                 exact=e2["goals"].get("exact",0),wrong=e2["goals"].get("wrong",0),refused=e2["goals"].get("refuse",0),
                 old_calls=e2["old_stable_exact"]+e2["old_changed_exact"],
                 credits=R["credits"],logic=R["logic_units"],
                 verification=sum(z["validation"] for z in R["ledger"]),
                 purchased=sum(z["observations"] for z in R["ledger"]))
    delayed={}
    for q in ("D1-R1","D2"):
        totals={};per={}
        for w,aa in evals[q]["worlds"].items():
            per[w]={}
            for a,t in aa.items():
                rr=raw[q]["worlds"][w][a]["ledger"]
                cost=sum(z[4] for z in rr)
                for phase in (1,2,3):
                    assert sum(z[4] for z in rr if z[1]==phase)<=4
                assert cost<=9
                lost=t["lost_old"] if "lost_old" in t else int(t["old_correct"]!=12)
                assert t["net"]==len(t["new"])-lost
                m=dict(net=t["net"],new=len(t["new"]),old_lost=lost,wrong=t["wrong"],
                    refused=t["refused"],total_records=cost,bytes=sum(z[5] for z in rr),
                    logic=t.get("work",t.get("worker_logic")),old_binding_calls=t.get("actual_old_interface_calls",t.get("terminal_lower_calls")))
                per[w][a]=m
                totals.setdefault(a,Counter()).update(m)
        split={w:rs["candidate"]["net"]-rs["ordinary"]["net"] for w,rs in per.items()}
        delayed[q]=dict(by_world=per,totals=totals,candidate_minus_ordinary=split)
    native={}
    for k,(p,r,a) in NATIVE.items():
        d=C/p; rb=(d/"primary.json").read_bytes(); ab=(d/"audit.json").read_bytes()
        assert (hash_(rb),hash_(ab))==(r,a)
        v=json.loads(ab)
        native[k]=dict(hashes={"raw":r,"audit":a},scores=v.get("totals",v.get("scopes")))
    return dict(reproduced_audits=repro,p0=p0f,continuous=cl,delayed=delayed,native_separate=native,
                original_d1_preserved_diagnostic_only=dict(hashes=hashes,raw_length=len(origin["primary.json"])),
                do_not_pool=True)
if __name__=="__main__":
    print(json.dumps(audit_main(),sort_keys=True,separators=(",",":")))
