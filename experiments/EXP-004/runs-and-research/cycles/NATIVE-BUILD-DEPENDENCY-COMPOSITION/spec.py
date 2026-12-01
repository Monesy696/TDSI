import json
POINTS=(17,31,67)
LEAF=("gmp","zlib","libzstd")
PHASE={"initial":("zlib",2),"switched":("libzstd",3),"wrong-version":("zlib",1)}
ARMS=("scoped-dag","ordinary-pkgconf","root-only-stale","first-dfs","public-only")
def wire(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
