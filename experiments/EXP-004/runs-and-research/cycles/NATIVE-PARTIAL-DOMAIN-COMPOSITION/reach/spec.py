import json
from struct import Struct
F=Struct(">8i")
CAP=64
PRIOR_SIZE=256
PRIOR_SHA="07f67934288b4e8c7b3d4a7adfd35f5d6cd70ac27793434823d1b437ba4ed230"
IDS=("far","far-no-source","edge","edge-no-source","stale-range")
ARMS=("selective","ordinary-exact","always-buy","no-reinvest","open-edge")
X=("-3","-2","-1","-1/2","0","1/2","1","3/2","2","7/2")
OLD=("-2","-1/2","0","1","2","3","9/2","7","11")
def wire(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
