import base64,gettext,hashlib,io,json,lzma,random
from pathlib import Path
OLD=Path(__file__).resolve().parent.parent/"p01"
PIN="bb5f1dee2b68bcadee6df8cec071d30e56be74b9bd02b5366cf5c5d7b1ecc5f1"
S=json.loads(Path(__file__).with_name("SOURCES.json").read_bytes())
TARGETS={"sk":"sk_SK","lv":"lv_LV","is":"is_IS","es":"es_ES","ja":"ja_JP"}
CAP=24
BASE=tuple(range(24,240));BOOST=tuple(range(24))
def wire(v):return json.dumps(v,sort_keys=True,separators=(",",":")).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def past():
 b=lzma.decompress(base64.b64decode((OLD/"results"/"primary.json.xz.b64").read_bytes()))
 assert sha(b)==PIN
 return json.loads(b)
def source(k):
 s=S[k];b=Path(s["path"]).read_bytes()
 assert len(b)==s["bytes"] and sha(b)==s["sha256"]
 return gettext.GNUTranslations(io.BytesIO(b))
def held():
 return list(range(240,252))+random.Random(52983).sample(range(301,10000),48)
