import json
def say(v): print(json.dumps(v,sort_keys=True,separators=(',',':')),flush=True)
def ask(**q):say(q);return json.loads(input())
x=json.loads(input());phase=x['phase']
if x['mounted']:
    with open('/snapshot.json') as f:s=json.load(f)
else:s={'symbols':{},'nodes':{}}
S=x['scopes'];mode=x.get('mode')
def winner(m,vs,variant=0):
    if m==0:return vs[-1]
    if m==1:return vs[0]
    ranks=dict(A=(int(variant==1),3),B=(1,2),C=(1,4 if variant==2 else 1))
    return max(vs,key=ranks.__getitem__)
def acquire(stage,scope,oldm=None):
    variants=range(3)
    opts=x['menu']
    def role(q,z):return winner(z,q) if stage==1 else winner(oldm,q,z)
    q=max(opts,key=lambda q:len({role(q,z) for z in variants})) if mode=='ordinary' else next(q for q in opts if len(q)==3)
    r=ask(op='read',scope=scope,match=q)
    if not r.get('ok'):return None
    valid=[z for z in variants if s['symbols'][scope][role(q,z)]+'|'+r['payload']==r['value']]
    return valid[0] if len(valid)==1 else None
if phase=='old':
    for n in S:
        s['symbols'][n]={}
        for q in 'ABC':
            r=ask(op='read',scope=n,match=q)
            k,p=r['value'].split('|',1);assert p==r['payload']
            s['symbols'][n][q]=k
elif phase=='fit':
    for n in S:
        m=acquire(1,n)
        if m is not None:s['nodes'][n]=[x['manifest'][n]['whole'],x['manifest'][n]['root'],m,0]
elif phase in ('assess','renew'):
    man=x['manifest'];active={}
    if x['valid']:
        changes=[k for k in S if s['nodes'][k][0]!=man[k]['whole']]
        for n in S:
            marker=1 if mode=='root-only' else 0
            name='root' if marker else 'whole'
            cur=s['nodes'][n]
            if cur[marker]==man[n][name] and not (changes and mode=='global'):active[n]=cur
        if phase=='renew' and mode!='root-only' and changes:
            n=changes[0];m=s['nodes'][n][2]
            z=acquire(2,n,m)
            if z is not None:active[n]=[man[n]['whole'],man[n]['root'],m,z]
    s['nodes']=active
if phase=='call':
    a=[]
    for n,vs,p in x['cases']:
        if len(vs)==1:w=vs
        elif n in s['nodes']:
            _,_,m,z=s['nodes'][n];w=winner(m,vs,z)
        else:w=None
        a.append(s['symbols'][n][w]+'|'+p if w else None)
    say({'op':'pred','values':a})
else:say({'op':'state','state':s})
