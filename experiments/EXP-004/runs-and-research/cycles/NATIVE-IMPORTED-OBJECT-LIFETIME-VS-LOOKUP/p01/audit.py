import base64,hashlib,importlib,json,subprocess,sys,tempfile
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
ns='tdsi_lifetime_fixture'
script="""import json,sys
x=json.loads(input());sys.path[0:0]=x['roots']
from tdsi_lifetime_fixture import leaf
from tdsi_lifetime_fixture import ROLE
assert ROLE=='approved regular release'
print(json.dumps([leaf.call(s) for s in x['arguments']]))
"""
def audit(a,scope):
    decode=lambda k:base64.b64decode(a[k])
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp);l=p/'0';r=p/'1'
        a0=l/ns;a1=r/ns;a0.mkdir(parents=True);r.mkdir()
        (a0/'leaf.py').write_bytes(decode('old_src'))
        roots=[str(l),str(r)];sys.path[0:0]=roots
        try:
            from tdsi_lifetime_fixture import leaf as old
            org=[old.call(z) for z in d['tests']]
            assert a['old_actual']==a['old_port']==org
            a1.mkdir()
            body=decode('new_src'); (a1/'leaf.py').write_bytes(body)
            if scope!='sham': (a1/'__init__.py').write_bytes(decode('init'))
            importlib.invalidate_caches()
            from tdsi_lifetime_fixture import leaf as again
            assert old is again and a['warm_same'] and a['warm_applies']==org
            proof=(a1/'__init__.py').exists() and hashlib.sha256(body).hexdigest()==a['expected']
            assert a['verify']==proof
            if proof:
                proc=subprocess.run([sys.executable,'-I','-B','-S','-c',script],
                  input=json.dumps(dict(roots=roots,arguments=d['tests'])),text=True,capture_output=True,check=True,timeout=4)
                expected=json.loads(proc.stdout)
            else:expected=[None]*len(org)
            assert len(a['log'])<=4
            assert a['processes']==sum(x[0]=='isolated-native-process' for x in a['log'])
            if not proof:assert a['processes']==0
            return dict(old=len(org),new_correct=sum(x is not None and x==y for x,y in zip(a['new_port'],expected)),
               wrong=sum(x is not None and x!=y for x,y in zip(a['new_port'],expected)),
               refused=a['new_port'].count(None),native_actions=len(a['log']),processes=a['processes'],
               source_bytes=sum(x[1]['count'] for x in a['log'] if x[0]=='byte-qualification'),
               subprocess_stdout=sum(x[1]['stdout_bytes'] for x in a['log'] if x[0]=='isolated-native-process'))
        finally:
            del sys.path[:2]
            for k in (ns+'.leaf',ns):sys.modules.pop(k,None)
print(json.dumps(dict(audit=list(sys.version_info[:3]),
  results={key:{arm:audit(a,key.split('-')[1]) for arm,a in data.items()} for key,data in d['runs'].items()}),indent=2,sort_keys=True))
