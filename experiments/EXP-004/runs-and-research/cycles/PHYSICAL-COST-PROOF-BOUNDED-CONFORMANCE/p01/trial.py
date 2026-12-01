import base64,csv,hashlib,itertools,json,lzma,sys
from collections import deque
from pathlib import Path

P=Path(__file__).resolve().parent
R=P.parents[2]
A="ADQ"
PRIOR="8db372d60e2c55ebf1d7588864e6306aa9ed40048d98b9b96502ef2f7766e105"
SOURCE="7759d245eb2defab9b9b678c241d18686a5fa1c8b35ac2b0de831c346a4b61b0"
BIN="fa67443527ed9647f760d807e2a38f26340757123e643c4639cf273ed15d5ea7"
def sha(b): return hashlib.sha256(b).hexdigest()
def words(lo,hi):
    return [''.join(v) for n in range(lo,hi+1) for v in itertools.product(A,repeat=n)]
def model():
    raw=lzma.decompress(base64.b64decode((R/'cycles/OBSERVABLE-RESIDUAL-STATE-INDUCTION/p01/results/primary.json.xz.b64').read_bytes()))
    assert sha(raw)==PRIOR
    return json.loads(raw)['scopes']['s17']['rows']['suffix-warm']['state']['graph']
def state(h,w,s=0):
    for a in w: s=h['trans'][s][a]
    return s
def pred(h,w,s=0): return h['out'][state(h,w,s)]
def certificate_suite(h,m):
    n=len(h['out'])
    acc={0:''}; todo=deque([0])
    while todo:
        x=todo.popleft()
        for a in A:
            y=h['trans'][x][a]
            if y not in acc: acc[y]=acc[x]+a;todo.append(y)
    assert len(acc)==n and m>=n
    W={''}
    for x,y in itertools.combinations(range(n),2):
        todo=deque([(x,y,'')]); seen=set()
        while todo:
            u,v,w=todo.popleft()
            if (u,v) in seen: continue
            seen.add((u,v))
            if h['out'][u]!=h['out'][v]: W.add(w);break
            todo.extend((h['trans'][u][a],h['trans'][v][a],w+a) for a in A)
        else: raise ValueError('unseparated states')
    T={w+tail for w in acc.values() for tail in ('',*A)}
    suite=sorted({t+ex+w for t in T for ex in words(0,m-n) for w in W},key=lambda w:(len(w),w))
    return acc,sorted(W),suite
def read_pair(w,letter):
    z=w.translate(str.maketrans({'A':letter,'D':',','Q':'"'}))
    out=[]
    for line in (z,z+','):
        try: out.append(len(next(csv.reader([line],delimiter=',',quotechar='"',strict=True))))
        except csv.Error as ex:
            if str(ex) not in ('unexpected end of data','\',\' expected after \'"\''): raise
            out.append('E')
    return out
def value(pair): return 'E' if 'E' in pair else pair[1]-pair[0]
def main(src):
    h=model(); cert=Path(src).read_bytes(); build=Path(sys.executable).resolve().read_bytes()
    assert len(cert)==53096 and sha(cert)==SOURCE and len(build)==30894944 and sha(build)==BIN
    assert sys.version_info[:3]==(3,12,14) and csv.field_size_limit()>=9
    acc,W,suite=certificate_suite(h,6)
    freeze=words(7,7)
    assert max(map(len,suite))<=7
    surprise=next(w for w in freeze if w not in suite)
    def measure(pool,emulate=False):
        logs=[]
        for w in pool:
            raw=read_pair(w,'a');x=value(raw)
            if emulate and w==surprise: x=1 if x=='E' else 'E'
            logs.append([w,raw,x,pred(h,w)])
        return logs
    def use(old_epoch,actual_epoch,pool,blind=False):
        if not blind and actual_epoch!=old_epoch: return {'status':'epoch-rejected','rows':[]}
        rows=measure(pool,emulate=(actual_epoch!=old_epoch))
        return {'status':'admit' if all(r[2]==r[3] for r in rows) else 'reject','rows':rows}
    dev={
        'ordinary-W':use('s17','s17',suite),
        'full-h5':use('s17','s17',words(0,5)),
        'stale-blind-W':use('s17','changed',suite,blind=True),
        'stale-guarded-W':use('s17','changed',suite),
    }
    assert sum(2*len(x['rows']) for x in dev.values())<=1000
    # Frozen predictions do not access any holdout observation.
    calls=[pred(h,w) for w in freeze]
    for name,arm in dev.items():
        arm['terminal_predictions']=calls if arm['status']=='admit' else [None]*len(calls)
    guards=[pred(h,w) if len(w)<=7 and set(w)<=set(A) else None for w in ['Z','A'*8]]
    external=[[w,read_pair(w,'z')] for w in freeze]
    return dict(source=SOURCE,binary=BIN,prior=PRIOR,graph=h,access=acc,suffixes=W,suite=suite,surprise=surprise,dev=dev,external=external,guards=guards)

if __name__=='__main__': print(json.dumps(main(sys.argv[1]),sort_keys=True,separators=(',',':')))
