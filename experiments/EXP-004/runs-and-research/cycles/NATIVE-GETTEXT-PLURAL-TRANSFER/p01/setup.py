import hashlib,gettext,io,json,random
from pathlib import Path
DEV=("fr","ru","cs","lt")
TEST={"uk":"uk_UA","pl":"pl_PL","ro":"ro_RO","sl":"sl_SI"}
SMALL=(3,5,7,11,13,17,19,23,29,31)
COST=24
SITE=json.loads(Path(__file__).with_name("SOURCES.json").read_bytes())
RANGE=(0,9999)
def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def open_mo(k):
 scope=SITE[k];raw=Path(scope["path"]).read_bytes()
 assert sha(raw)==scope["sha256"] and len(raw)==scope["bytes"]
 return gettext.GNUTranslations(io.BytesIO(raw))
def held():
 r=random.Random(21367)
 return [*SMALL,*r.sample(range(300,9999),48)]
def menu():return [n for n in range(240) if n not in SMALL]
