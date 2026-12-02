"""Native re-creation from raw frozen Make files, no learner import."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes());out=[]
script="""import hashlib,os,sys
from pathlib import Path
a,*b=sys.argv[1:]
payload=a.encode()+b''.join(Path(x).read_bytes() for x in b)
Path(a).write_bytes(hashlib.sha256(payload).hexdigest().encode())
stamp=int(os.getenv('STAMP'))
os.utime(a,(stamp,stamp))
with Path('events').open('a') as f:print(a,file=f)
"""
with tempfile.TemporaryDirectory() as t:
    p=Path(t);(p/'emit.py').write_text(script)
    for a in r['raw']:
        f=p/a;f.write_text('initial:'+a);os.utime(f,(1500000000,)*2)
    for stage,name in enumerate((None,'rawClock','rawA','rawPrep','rawClock')):
        s=r['stages'][stage];assert s['stage']==stage
        ts=1500000000+10*(stage+1)
        if name is not None:
            f=p/name;f.write_text(name+':revision:'+str(stage));os.utime(f,(ts-1,)*2)
        (p/'events').write_text('')
        (p/'Build').write_text(s['makefile'])
        subprocess.run(['make','-rR','--no-print-directory','-f','Build',*r['goals']],cwd=p,timeout=10,
                       env={**os.environ,'LC_ALL':'C','STAMP':str(ts)},capture_output=True,check=True)
        observed=(p/'events').read_text().splitlines()
        actual={k:hashlib.sha256((p/k).read_bytes()).hexdigest() for k in s['hashes']}
        assert (observed,actual)==(s['native'],s['hashes'])
        out.append(dict(stage=stage,native=observed,hashes=len(actual)))
print(json.dumps(out,indent=2,sort_keys=True))
