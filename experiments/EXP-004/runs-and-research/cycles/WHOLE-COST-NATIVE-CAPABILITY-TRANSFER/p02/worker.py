"""Fresh native worker. No fixture, terminal labels or P01 import."""
import hashlib,json,struct,sys,zlib
from jsonschema import Draft202012Validator

def frame():
    size=struct.unpack(">I",sys.stdin.buffer.read(4))[0]
    body=sys.stdin.buffer.read(size)
    assert len(body)==size
    return body

ctl=json.loads(frame())
stored=frame()
new=frame()
auth=ctl["auth"]
assert ctl["epoch"]==auth["epoch"] and auth["role"]=="validator"
def obtain(raw,key):
    if not raw or hashlib.sha256(raw).hexdigest()!=auth.get(key):
        return None
    schema=json.loads(raw)
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)
if ctl["codec"]=="zlib" and stored:
    stored=zlib.decompress(stored)
if ctl["codec"]=="digest":
    stored=b""
old_v=obtain(stored,"old")
new_v=obtain(new,"new")
def apply(v,items):
    return [v.is_valid(x) if v is not None else None for x in items]
print(json.dumps(dict(old=apply(old_v,ctl["old_inputs"]),new=apply(new_v,ctl["new_inputs"]),
                      old_loaded=old_v is not None,new_loaded=new_v is not None),sort_keys=True,separators=(",",":")))
