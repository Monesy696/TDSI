import base64,hashlib,json,lzma,re,sys
from pathlib import Path
data=json.load(open(sys.argv[2]))
enc=lambda v:json.dumps(v,sort_keys=True,separators=(',',':')).encode()
sha=lambda x:hashlib.sha256(x).hexdigest()
src=Path(sys.argv[1])/'template_split'
def read(k,i):
    raw=(src/f'tasks_{k}_template_around_right.txt').read_bytes()
    assert sha(raw)==data['pins'][i]
    return {q:v.split() for q,v in [re.fullmatch(r'IN: (.*?) OUT: (.*)',s).groups() for s in raw.decode().splitlines()]}
tr,te=read('train',0),read('test',1); assert len(te)==4476 and not set(te)&set(tr)
p=Path(__file__).resolve().parents[1]/'p01'/'results'/'primary.json.xz.b64'
raw=lzma.decompress(base64.b64decode(p.read_bytes()))
assert sha(raw)=='ab2d9cc32c433f2f622a14a7328c130a8e827b0fe36fa671e6c4fba077e35789'
first=next(r for r in json.loads(raw)['rows'] if r['arm']=='aligned')
p1={m['in']:a['out'] for _,m,a,_ in first['trace'] if m['op']=='query'}
retained=data['old']
for q in retained['support']:assert 'around' not in q and p1[q]==tr[q]
assert all(retained['atoms'][q]==tr[q] for q in retained['atoms'])
assert set(retained['atoms'])|{'walk twice','look thrice','walk and look','walk after look'}==set(retained['support'])
legal=['walk left','walk right','walk opposite left','walk opposite right','walk around left','look around left','turn around left']
old=['walk','run','jump','turn left','turn right','walk twice','run and look']
out={}
for row in data['rows']:
    arm=row['arm'];w=8;charged=0;observed={}
    for q,(msg,ans,n) in zip(legal,row['trace'],strict=True):
        y=tr[q]
        if arm=='asymmetric' and q=='walk opposite right':y=y[1:]+y[:1]
        assert msg=={'op':'query','in':q} and ans==dict(ok=True,out=y)
        charged+=len(enc(ans))+1;assert charged==n<=4096
        observed[q]=y
    patterns={}
    for q in legal[:-1]:
        left,tail=q.split(' ',1)
        atom=retained['atoms'][left][0];turn=retained['atoms']['turn '+q.split()[-1]][0]
        y=observed[q]; v=[int(i==turn) for i in y]
        assert all(i in (atom,turn) for i in y)
        assert patterns.get(tail,v)==v
        patterns[tail]=v
        w+=(2**len(v) if arm=='ordinary' else len(v))
    s=[patterns['left']==patterns['right'],patterns['opposite left']==patterns['opposite right']]
    permit=all(s) and arm!='separate'
    atoms={**retained['atoms'],'turn around left':observed['turn around left']}
    if permit:
        patterns['around right']=patterns['around left']
        atoms['turn around right']=atoms['turn right']*(len(atoms['turn around left'])//len(atoms['turn left']))
    m=dict(atoms=atoms,direction=patterns,unary=retained['unary'],binary=retained['binary'],scope=data['scope'])
    # Frozen metric was computed after mutation of the shared atom dictionary.
    assert row['commit']==dict(op='commit',program=m,bridge=permit,fit_work=w,
                               admitted_siblings=s,prior_atoms=len(atoms))
    def eval(q):
        xs=re.split(r' (and|after) ',q,maxsplit=1)
        if len(xs)>1:
            a,b=eval(xs[0]),eval(xs[2])
            return None if a is None or b is None else sum([(a,b)[i] for i in m['binary'][xs[1]]],[])
        name,_,suffix=q.rpartition(' ')
        if suffix in m['unary']:
            child=eval(name);return None if child is None else child*m['unary'][suffix]
        if q in atoms:return atoms[q]
        a,_,remaining=q.partition(' ')
        direction=remaining.split()[-1]
        return None if remaining not in patterns else sum([(atoms[a],atoms['turn '+direction])[i] for i in patterns[remaining]],[])
    for k,qs,ref in [('old',old,tr),('test',sorted(te),te)]:
        prediction=[None if ('around right' in q and not permit) else eval(q) for q in qs]
        errors=[[q,v,ref[q]] for q,v in zip(qs,prediction) if v is not None and v!=ref[q]]
        s=row[k]
        assert (s['exact'],s['wrong'],s['refuse'],s['output_sha256'],s['errors'])==(len(qs)-prediction.count(None)-len(errors),len(errors),prediction.count(None),sha(enc(prediction)),errors)
    out[arm]=dict(bridge=permit,exact=row['test']['exact'],wrong=row['test']['wrong'],refuse=row['test']['refuse'],
                 old=row['old']['exact'],reply_bytes=charged,fit_work=w,provenance_commands=len(retained['support']))
assert len(out)==4
print(json.dumps(out,indent=2,sort_keys=True))
