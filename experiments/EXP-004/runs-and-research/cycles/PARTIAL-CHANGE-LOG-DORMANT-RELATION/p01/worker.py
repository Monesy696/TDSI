import base64,datetime as d,io,json,os
from zoneinfo import ZoneInfo
r=json.loads(input())
assert not os.path.exists('/usr/share/zoneinfo/America/Santiago')
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def ask(k):
    send(dict(op='observe',kind=k));return json.loads(input())
if r['phase']=='first':
    obs=ask('old-offset');assert obs['epoch']=='2025a' and obs['zone']=='America/Santiago'
    meta=ask('old-entry');assert meta=={'epoch':'2025a','zone':'America/Coyhaique','line':None}
    send(dict(op='commit',m=dict(old=obs['b64'],new=None,state='dormant')))
else:
    m=json.load(open('/snapshot.json'));phase=r['phase'];mode=r['arm']
    if phase=='meta':
        x=ask('new-entry')
        if x['epoch']=='2025b' and x['zone']=='America/Coyhaique' and x['line'] and x['line'].split('\t')[2]=='America/Coyhaique':
            m['state']='pending-rule'
        send(dict(op='commit',m=m))
    elif phase=='late':
        if mode=='blind':
            m['new']=m['old'];m['state']='unlicensed-surrogate'
        elif m['state']=='pending-rule' and mode!='no_wake':
            x=ask('new-offset')
            if x['epoch']=='2025b' and x['zone']=='America/Coyhaique':
                m['new']=x['b64'];m['state']='callable'
        send(dict(op='commit',m=m))
    else:
        new=m['new'];old=m['old']
        def z(b):return ZoneInfo.from_file(io.BytesIO(base64.b64decode(b)))
        def vv(y,x):return int(d.datetime.fromtimestamp(x,d.timezone.utc).astimezone(y).utcoffset().total_seconds())
        a=z(old);b=z(new) if new else None
        olds=[vv(a,t) for t in r['old']];newer=[vv(b,t) for t in r['test']] if b else [None]*len(r['test'])
        diff=[v-vv(a,t) if v is not None else None for t,v in zip(r['test'],newer)]
        send(dict(op='values',old=olds,new=newer,difference=diff,ambient_namespace='masked',foreign=None))
