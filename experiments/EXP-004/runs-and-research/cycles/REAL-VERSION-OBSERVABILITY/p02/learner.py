import hashlib,json
def enc(o):
    return json.dumps(o,sort_keys=True,separators=(',',':')).encode()
def hashof(o):return hashlib.sha256(enc(o)).hexdigest()
def rpc(o):
    print(enc(o).decode(),flush=True)
    return json.loads(input())
req=json.loads(input())
old=json.load(open('/snapshot.json'))
mode=req['arm']
scope=req['scope']
manifest=rpc({'op':'manifest'})
assert manifest['scope']==scope and len(manifest['digests'])==4
need=[i for i,d in enumerate(manifest['digests']) if hashof(old['parts'][i])!=d]
parts=None
reason='committed'
if mode=='blind':
    parts=[['old',i] for i in range(4)]
elif mode=='reload':
    reason='budget'
elif len(need)>1:
    reason='budget'
else:
    patch={}
    for i in need:
        ans=rpc({'op':'fragment','index':i})
        if not ans['ok']:
            reason='missing'
        elif ans['scope']!=scope or ans['index']!=i or hashof(ans['part'])!=manifest['digests'][i]:
            reason='binding'
        else:
            patch[i]=ans['part']
    if reason=='committed':
        parts=[]
        for i,p in enumerate(old['parts']):
            if i in patch: parts.append(['literal',patch[i]])
            elif mode=='ref':parts.append(['old',i])
            else: parts.append(['literal',p])
print(enc({'op':'commit','parts':parts,'reason':reason,'different':need}).decode(),flush=True)
