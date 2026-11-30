import hashlib,json,sys,tempfile,types,unicodedata as u
from itertools import product
from pathlib import Path
P=Path(__file__).resolve().parent
G=P.parents[2]/'W00/gate'
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
VERSION='UCD-15.1.0/API-v2'
PIN="871238e37e3be0696ec2bd0891119a041b052da1a84485eda05a5438724b223e"
OLD=[('A\u030a',''),('left','right')]
PROBES=[('xA','\u030ax'),('x\u1100','\u1161x')]
WORLDS=list(product(range(2),repeat=2))
def norm(s):return u.normalize('NFC',s)
def family(y):return int(ord(y[0]) in range(0x1161,0x1176) or ord(y[0]) in range(0x11A8,0x11C3))
def corpus(f):
    source=Path(f).read_bytes()
    assert sha(source)==PIN and u.unidata_version=='15.1.0'
    rows={}; official=0
    for line in source.decode('utf-8').splitlines():
        s=line.split('#')[0].strip()
        if not s or s.startswith('@'):continue
        x,y,z,*_=s.split(';')
        s,v,z=[''.join(chr(int(w,16)) for w in a.split()) for a in (x,y,z)]
        official+=1
        for source_text in (s,z):
            assert norm(source_text)==v
            for i in range(1,len(source_text)):
                pair=(source_text[:i],source_text[i:])
                if pair not in OLD+PROBES:
                    assert rows.setdefault(pair,v)==v
    groups=[[],[],[]]
    for (x,y),v in sorted(rows.items(),key=lambda p:sha(enc(p[0]))):
        k=family(y); a=norm(x)+norm(y)
        g=k if a!=v else 2
        if len(groups[g])<(32 if g==2 else 64):groups[g].append(dict(x=x,y=y,rejoined=a,whole=v,k=k))
    assert list(map(len,groups))==[64,64,32]
    return official,len(rows),sum(groups,[])
def suite(iso,f):
    official,frame,cases=corpus(f)
    conditions=[(w,k,'normal') for w in WORLDS for k in (0,1,2)]+[((1,1),2,'stale'),((1,1),2,'out_of_model')]
    result=[]
    snapshot=iso.HERE/'snap.json'
    for w,k,fault in conditions:
        legal=OLD+PROBES[:k]
        for arm in ('factorized','ordinary','global'):
            trace=[]; commit=None
            def cb(msg):
                nonlocal commit
                if 'query' not in msg:
                    assert commit is None; commit=msg['commit']; return
                assert msg==dict(query=len(trace)) and len(trace)<len(legal)
                x,y=legal[len(trace)]
                v=norm(x+y) if not y or w[family(y)] else norm(x)+norm(y)
                ack=dict(out=v,version='obsolete' if fault=='stale' and len(trace)>=len(OLD) else VERSION)
                trace.append([msg,ack])
                assert sum(len(enc(i))+1 for _,i in trace)<=1024
                return ack
            iso.child(dict(phase='fit',arm=arm,legal=legal,version=VERSION),cb)
            assert len(trace)==len(legal) and commit is not None
            snapshot.write_bytes(enc(commit))
            pred=[]
            def score(msg):
                assert not pred
                pred.extend(msg['out'])
            xs=OLD+[(r['x'],r['y']) for r in cases]
            iso.child(dict(phase='score',xs=xs,version=VERSION),score,snapshot)
            assert len(pred)==len(xs)
            target=[c['whole'] if w[c['k']] and fault!='out_of_model' else c['rejoined'] for c in cases]
            compare=lambda gold,p:dict(exact=sum(a==b for a,b in zip(gold,p)),wrong=sum(b is not None and a!=b for a,b in zip(gold,p)),refuse=p.count(None))
            result.append(dict(world=w,fault=fault,scope=k,arm=arm,trace=trace,state=commit,out=pred,
               old=compare([norm(x+y) for x,y in OLD],pred[:2]),policy=compare(target,pred[2:]),
               normative=compare([c['whole'] for c in cases],pred[2:]),
               receipt_bytes=sum(len(enc(i))+1 for _,i in trace),query_bytes=sum(len(enc(i))+1 for i,_ in trace),snapshot_bytes=len(enc(commit))))
    return dict(fixture=PIN,official=official,frame=frame,old=OLD,probes=PROBES,cases=cases,rows=result)
if __name__=='__main__':
    sys.path.insert(0,str(G)); iso=types.ModuleType('gate_p01'); iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d); (iso.HERE/'learner.py').write_bytes((P/'learner.py').read_bytes())
        print(enc(suite(iso,sys.argv[1])).decode())
