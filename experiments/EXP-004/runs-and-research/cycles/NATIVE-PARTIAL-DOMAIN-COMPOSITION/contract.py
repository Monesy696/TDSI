import json
from struct import Struct
FRAME=Struct(">8i")
CAP=160
IDS=("complete-a","complete-b","missing-bridge","old-bridge-version")
ARMS=("reinvest","ordinary-exact","reuse-only","full-review","erase-domain")
OLD=("-7","-5","-4","-3/2","0","1","3","5","7","8")
NEW=("-6","-2","-1/2","0","1","3/2","2","3","9/2","7","9","19/2")
def wire(o):
    return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
