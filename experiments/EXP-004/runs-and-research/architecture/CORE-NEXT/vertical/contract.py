from hashlib import sha256
import json
EPOCH="mime-lab-v1"
LIMIT=65536
SUPPORT=6
SOURCE="/usr/share/mime/globs2"
def wire(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
def sha(o):return sha256(wire(o)).hexdigest()
def fold(token):
    return int(sha(token)[:8],16)%4
