import json,sys,lzma,base64,os,subprocess,tempfile
from pathlib import Path
from spec import ALLOWED,ARMS,CAP,PRIOR,wire,sh,corpus
from icu import before

HERE=Path(__file__).resolve().parent
def run(tmp):
    z=(HERE.parent/"results/primary.json.xz.b64").read_bytes()
    prior=lzma.decompress(base64.b64decode(z))
    assert sh(prior)==PRIOR
    old=json.loads(prior)
    assert any(x["goal"]=="boundary-composition" for x in old["examples"])
    assert any(x["goal"]=="boundary-reorder" for x in old["examples"])
    # Actual authorized property observations retained as scope table.
    db=wire(dict(ucd="15.1.0",icu=[16,0,0,0],boundary=[int(before(chr(i))) for i in ALLOWED],source=PRIOR))
    f=tmp/"saved.json"
    with f.open("wb") as out:
        out.write(db);out.flush();os.fsync(out.fileno())
    assert f.read_bytes()==db
    out={}
    for tag,row in corpus().items():
        out[tag]=dict(fixture=row,result={})
        for arm in ARMS:
            epoch="old" if row["mode"]=="version" else "current"
            proc=subprocess.Popen([sys.executable,str(HERE/"worker.py"),arm,str(f),epoch,sh(db)],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
            journal=tmp/"journal.bin"
            log=[]
            with journal.open("wb") as j:
                for i,c in enumerate([*row["chunks"],""]):
                    stop=i==len(row["chunks"])
                    proc.stdin.write(wire(dict(chunk=c,end=stop)).decode()+"\n")
                    proc.stdin.flush()
                    data=json.loads(proc.stdout.readline())
                    chunk=data["emit"].encode()
                    j.write(chunk);j.flush();os.fsync(j.fileno())
                    log.append(data|dict(chunk=i,end=stop,committed=j.tell()))
                    if data["status"]!="ok" or stop:break
            proc.stdin.close()
            assert proc.wait(timeout=5)==0
            out[tag]["result"][arm]=dict(log=log,journal=journal.read_bytes().hex())
    return dict(prior_sha=PRIOR,authority_receipts=len(ALLOWED),boundary_positive=sum(json.loads(db)["boundary"]),
                registered_state_bytes=len(db),registered_state_sha=sh(db),cap=CAP,examples=out)
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as p:print(wire(run(Path(p))).decode())
