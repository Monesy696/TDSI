import base64,hashlib,importlib.util,json,sys,zlib
from pathlib import Path
from jsonschema import Draft202012Validator
f=Path(__file__).resolve().parent.parent/"p01"/"trial.py"
s=importlib.util.spec_from_file_location("frozen_native_inputs",f)
p=s.loader.create_module(s)
if p is None:
    p=importlib.util.module_from_spec(s)
s.loader.exec_module(p)

def tally(pred,truth):
    assert len(pred)==len(truth) and all(x is None or type(x) is bool for x in pred)
    return dict(correct=sum(x is y for x,y in zip(pred,truth)),
                wrong=sum(x is not None and x is not y for x,y in zip(pred,truth)),
                refused=sum(x is None for x in pred))
def output(schema,terms):
    return [not list(Draft202012Validator(schema).iter_errors(term)) for term in terms]
def check(doc):
    assert doc["cap"]==2181 and set(doc["worlds"])=={"0","1"}
    new={}
    for k,arms in doc["worlds"].items():
        nt=output({"type":"array","minItems":2*int(k),"uniqueItems":True},p.TERM)
        ot=output(p.OLD,p.OTERM)
        assert len(arms)==10
        new[k]={}
        for name,a in arms.items():
            assert a["old_before"]==ot and a["two_completed_children"]
            t=0;seen={};receipts=[];denied=[]
            for row in a["events"]:
                label=row["event"];q=row["quote"];raw=row["packet"]
                if raw is None:
                    assert t+q>doc["cap"] and not row["bytes"]
                    denied.append(label)
                else:
                    actual=base64.b64decode(raw,validate=True)
                    assert q+t<=doc["cap"] and len(actual)==row["bytes"]<=q
                    t+=len(actual)
                    seen.setdefault(label,[]).append(actual)
                    if label=="native-observation":
                        x=json.loads(actual);receipts.append(x)
                        assert output({"type":"array","minItems":2*int(k),"uniqueItems":True},[x["x"]])[0] is x["y"]
                assert row["total"]==t
            assert t==a["total"] and len(receipts)==a["native_calls"] and receipts==a["observed"]
            checkpoint=seen.get("checkpoint-read",[b""])[0]
            checkpoint_write=seen.get("checkpoint-write",[b""])[0]
            if checkpoint:
                assert checkpoint==checkpoint_write
            restored=seen.get("client-old-repeat",[checkpoint])[0]
            if name.startswith("zlib-") and restored:
                restored=zlib.decompress(restored)
            if name.startswith("digest-"):
                restored=b""
            authority=json.loads(seen["auth-v1"][0])
            assert a["old_loaded"] is bool(restored)
            if restored:
                assert hashlib.sha256(restored).hexdigest()==authority["old"]
            native=seen.get("authorized-whole-new-schema",[b""])[0]
            assert a["new_loaded"] is bool(native)
            if native:
                assert hashlib.sha256(native).hexdigest()==authority["new"]
            o,n=tally(a["old_after"],ot),tally(a["new"],nt)
            new[k][name]=dict(total_bytes=t,pre_new=a["pre_new"],old=o,new=n,
               checkpoint_written=len(checkpoint_write),checkpoint_read=len(checkpoint),
               old_reread=len(seen.get("client-old-repeat",[b""])[0]),denied=denied,observations=len(receipts))
    return new
print(json.dumps(check(json.loads(Path(sys.argv[1]).read_bytes())),sort_keys=True,indent=2))
