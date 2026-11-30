import datetime as dt,json,os,subprocess,sys
from pathlib import Path
out=json.loads(Path(sys.argv[1]).read_bytes())
base=Path(sys.argv[2]).resolve()
t=out['probes']
lo=int(dt.datetime(1978,10,1,tzinfo=dt.timezone.utc).timestamp())
hi=int(dt.datetime(1979,1,1,tzinfo=dt.timezone.utc).timestamp())
wk=set(range(lo+43200,hi,604800))
def offsets(ver,slot,s):
    env={**os.environ,'TZ':':'+str(base/(ver+'-'+slot)),'LC_ALL':'C'}
    q=subprocess.check_output(['date','-d',f'@{s}','+%::z'],env=env,text=True).strip()
    h,m,z=[int(v) for v in q[1:].split(':')]
    return (-1 if q[0]=='-' else 1)*(3600*h+60*m+z)
truth={(v,k):[offsets(v,k,x) for x in t] for v in ('2025a','2025b') for k in ('left','right')}
for v in ('2025a','2025b'):
    for k in ('left','right'):
        z=subprocess.check_output(['zdump','-V','-c','1978,1979',str(base/(v+'-'+k))],text=True)
        for row in z.splitlines():
            q=row.split(' UT = ')[0].replace(str(base/(v+'-'+k)),'',1).strip()
            s=int(dt.datetime.strptime(q,'%a %b %d %H:%M:%S %Y').replace(tzinfo=dt.timezone.utc).timestamp())
            if lo<=s<hi:wk.add(s)
assert t==sorted(wk)
cur=[a-b for a,b in zip(truth['2025b','left'],truth['2025b','right'])]
def counts(p,y):
    assert len(p)==len(y)
    return [sum(v==w for v,w in zip(p,y)),sum(v is not None and v!=w for v,w in zip(p,y)),p.count(None)]
count={}
for arm,rows in out['arms'].items():
    assert len(rows)==7
    total=msg=0; ss=[]
    for i,r in enumerate(rows):
        expect={'fetch':{0,2,3},'replay':{1,5,6},'revoke':{4}}
        assert i in expect[r['event'][0]]
        jj=lambda x:len(json.dumps(x,sort_keys=True,separators=(',',':')).encode())+1
        if i in expect['fetch']:
            total+=jj(r['packet'])+jj(r['request'])
            _,key,release=r['event']
            p=r['packet'];assert p['slot']==key and p['scope'][0]==release
            assert p['start']==offsets(release,key,lo)
            if p['edge'] is not None:
                x,o=p['edge'];assert offsets(release,key,x-1)!=o==offsets(release,key,x)
        if arm!='central':msg+=jj(r['envelope'])
        assert (total,msg)==(r['source_total'],r['message_total'])
        c=counts(r['pair'],cur);d=counts(r['right'],truth['2025b','right'])
        assert d==[len(t),0,0]
        if arm!='unsafe':
            assert c==([len(t),0,0] if i==3 and arm!='no_merge' else [0,0,len(t)])
        elif i==2: assert c[1]>0
        ss.append(dict(step=i,status=r['status'],right=d,pair=c,source=total,message=msg,retained=r['retained_bytes']))
    count[arm]=ss
assert [r['source'] for r in count['fork']]==[r['source'] for r in count['central']]
assert [r['pair'] for r in count['fork']]==[r['pair'] for r in count['central']]
print(json.dumps(dict(probe_count=len(t),arms=count),indent=2,sort_keys=True))
