import json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
if r['phase']=='fit':
    z=[]
    for k in (0,1):
        send(dict(op='calibrate',i=k));z.append(json.loads(input()))
    assert z[0]['early']==z[1]['early'] and z[0]['id']!=z[1]['id']
    send(dict(op='commit',model=dict(value='late-slot',scope='issued-in-claim-v1')))
else:
    p=json.load(open('/snapshot.json'))
    send(dict(op='claim',request=r['request']))
    q=json.loads(input())
    if q['epoch']!=p['scope']:send(dict(op='deny',reason='scope-mismatch'))
    elif q['row'] is None:send(dict(op='none'))
    else:
        i,k=q['row'];assert k==r['request']
        if r['arm']=='fixed':i=max(r['early'],default=0)+1
        send(dict(op='attach',id=i,request=k))
