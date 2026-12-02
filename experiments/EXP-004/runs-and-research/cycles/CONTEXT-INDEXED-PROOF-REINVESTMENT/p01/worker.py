import json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def ask(k):
    send(dict(op='observe',context=k))
    return json.loads(input())
if r['phase'] in ('learn','extend'):
    if r['phase']=='learn':p={};todo=['base']
    else:p=json.load(open('/snapshot.json'));todo=r['schedule']
    a=r['arm'];calls=0
    for k in todo:
        if r['phase']=='extend' and a in ('no_reinvest','flat'):break
        if k in p and a!='check_all':continue
        if calls==r['cap']:break
        y=ask(k);calls+=1
        if y['context']==k and y['epoch']==r['epoch']:p[k]=y['event']
    send(dict(op='commit',state=p))
else:
    p=json.load(open('/snapshot.json'));out=[]
    for k,present in r['queries']:
        c=p.get(k,p.get('base') if r['arm']=='flat' else None)
        out.append([('ok' if present else c) if c is not None else None,
                    None if present or c is None else 'before' if c=='statement' else 'after'])
    send(dict(op='results',out=out))
