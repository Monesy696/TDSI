"""Independent authenticated scoped source extraction, SQLite scoring and feasible subset enumeration."""
import base64,collections,gzip,hashlib,itertools,json,lzma,pathlib,sqlite3,sys
P=pathlib.Path(__file__).resolve().parent
b=pathlib.Path(sys.argv[1]).read_bytes(); s=json.loads(b);src=pathlib.Path(sys.argv[2]); z=(src/'bal082023.dat.gz').read_bytes()
assert hashlib.sha256(z).hexdigest()==s['best_pin']
pre=lzma.decompress(base64.b64decode((P.parent/'results/primary.json.xz.b64').read_bytes()))
assert hashlib.sha256(pre).hexdigest()==s['primary_pin']; pre=json.loads(pre)
data={p['cycle']:{q['valid']:q['forecast'] for q in p['targets']} for p in pre['cycles']}
db=sqlite3.connect(':memory:')
stream=collections.defaultdict(list); ref={}
for line in gzip.decompress(z).splitlines(keepends=True):
    a=list(map(str.strip,line.decode('ascii').split(',')))
    if a[:2]==['AL','08'] and a[3] in ('','00','0') and a[4:6]==['BEST','0']:
        q=a[2];t=f'{q[:4]}-{q[4:6]}-{q[6:8]}T{q[8:10]}:00Z'
        stream[t].append(line)
        assert ref.setdefault(t,int(a[8]))==int(a[8])
truth=[]
for key in s['tasks']:
    a,b1,t=key.split('|')
    aa=data[a][t][2];bb=data[b1][t][2]
    q=db.execute('select sign(abs(?-?)-abs(?-?))',(bb,ref[t],aa,ref[t])).fetchone()[0]
    truth.append(q)
assert truth==s['truth'] and len(truth)==50
size=lambda x:len(json.dumps(x,sort_keys=True,separators=(',',':')).encode())+1
scores={}
fan=collections.Counter()
for key in s['tasks']:
    a,h,t=key.split('|')
    if data[a][t][2]!=data[h][t][2]:fan[t]+=1
assert set(fan)==set(s['quotes'])
for t,v in s['quotes'].items():
    p={'key':t,'payload':b''.join(stream[t]).decode('ascii'),'v':s['best_pin']}
    assert v==size({'buy':t})+size(p)
assert s['early']==[{'buy':min(fan)},{'denied':True}]
upper=max((sum(fan[t] for t in tt) for k in range(5) for tt in itertools.combinations(sorted(fan),k) if sum(s['quotes'][t] for t in tt)<=1600))
for row in s['ledger']:
    arm=row['arm']; have=set();money=0;payload=0;visited=set()
    assert len(row['receipts'])<=4
    for i,r in enumerate(row['receipts']):
        msg,ack=r['request'],r['reply'];k=msg['buy']; assert k not in visited and ack['key']==k
        visited.add(k)
        assert ack['payload'].encode('ascii')==b''.join(stream[k])
        assert r['wire']==size(msg)+size(ack) and r['payload_bytes']==len(b''.join(stream[k]))
        if ack['v']==s['best_pin']:have.add(k)
        else:assert arm=='stale' and i==0 and ack['v']=='0'*64
        money+=r['wire']; payload+=r['payload_bytes']
    assert money<=1600 and sorted(have)==row['after_keys']
    ans=[]; dependent=0
    for q,y in zip(s['tasks'],truth,strict=True):
        j1,j2,t=q.split('|'); equal=data[j1][t][2]==data[j2][t][2]
        ans.append(y if equal or t in have else -1 if arm=='unsafe' else None)
        dependent+=not equal and t in have
    assert ans==row['outputs']['out']
    assert row['outputs']['old']==[data[j][t] for j,t in s['old']]
    m=dict(exact=sum(a==b0 for a,b0 in zip(ans,truth)),wrong=sum(a is not None and a!=b0 for a,b0 in zip(ans,truth)),
           refuse=ans.count(None),dependent_correct=sum(a is not None and a==b0 and q.split('|')[2] in fan and data[q.split('|')[0]][q.split('|')[2]][2]!=data[q.split('|')[1]][q.split('|')[2]][2] for a,b0,q in zip(ans,truth,s['tasks'])),old=len(s['old']))
    assert m==row['score']
    if arm=='ordinary':assert dependent==upper
    scores[arm]=dict(**m,authorized_dependent_correct=dependent,paid_bytes=money,payload_bytes=payload,keys=len(have),purchases=len(visited))
assert scores['stale']['purchases']>scores['stale']['keys']
assert all(scores[k]['wrong']==0 for k in scores if k!='unsafe')
print(json.dumps(dict(status='PASS',sha256=hashlib.sha256(b).hexdigest(),scores=scores,optimal_disputed_cases=upper,
    distinct_eligible_valid_times=len(fan),disputed_pairs=sum(fan.values())),sort_keys=True,indent=2))
