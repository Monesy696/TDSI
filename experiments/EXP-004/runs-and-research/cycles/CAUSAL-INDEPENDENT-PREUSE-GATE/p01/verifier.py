# Independent metadata-only reader, neither calibration nor final outputs.
import json,re,sys,zipfile
req=json.loads(input())
with zipfile.ZipFile(req['path']) as z:data=z.read('header.json')
h=json.loads(data)
shape=(type(h['size']) is int and h['size']>0 and isinstance(h['sha'],str) and re.fullmatch('[0-9a-f]{64}',h['sha']) is not None)
ok=shape and h['role']==req['role'] and h['epoch']==req['epoch']
print(json.dumps(dict(ok=ok,shape=shape,header=h,bytes=len(data))))
