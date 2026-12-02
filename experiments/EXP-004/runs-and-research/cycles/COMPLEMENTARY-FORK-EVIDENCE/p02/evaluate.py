import json
r=json.loads(input())
x=json.load(open('/snapshot.json'))
o={};calls=0
def val(ref,t):
    global calls
    calls+=1
    return next(y for a,b,y in x[ref]['parts'] if a<=t<b)
for k,items in r['plans'].items():
    active=all(ref in x for ref,c in items)
    o[k]=[sum(val(ref,t)*c for ref,c in items) if active else None for t in r['probes']]
print(json.dumps(dict(out=o,calls=calls,readable=sorted(x)),sort_keys=True),flush=True)
