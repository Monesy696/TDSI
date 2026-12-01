import base64,hashlib,io,json,sys,zipfile
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
def digest(z):return hashlib.sha256(z).hexdigest()
def archive(s):return zipfile.ZipFile(io.BytesIO(base64.b64decode(s)))
report={}
for w,g in d['worlds'].items():
    with archive(g['oracle']) as z: expected=[y for x,y in json.loads(z.open('held.json').read())]
    out={}
    for label,panel in g['arms'].items():
        out[label]={}
        for policy,t in panel.items():
            specs=[];data=[]
            for b in t['archives']:
                with archive(b) as z:
                    assert set(z.namelist())=={'header.json','calibration.json'}
                    s=json.load(z.open('header.json'));raw=z.open('calibration.json').read()
                    assert digest(raw)==s['sha'] and s['size']==len(raw)
                    data.append(raw);specs.append(s)
            valid=lambda i:{k:specs[i][k] for k in d['scope']}==d['scope']
            credit=d['max_budget'];wasted=0;payload_bytes=0;headers=0;signal=set();attempted=[]
            for e in t['ledger']:
                i=e['i'];price=3 if e['kind']=='payload' else 1
                assert e['cost']==price
                if credit<price:
                    assert not e['done'] and credit==e['after'] and 'bytes' not in e
                    continue
                credit-=price;assert e['done'] and credit==e['after']
                if e['kind']=='header':
                    headers+=e['bytes'];assert e['header']==specs[i]
                    assert e['scope_ok']==(policy=='hash-only' or valid(i))
                    if e['scope_ok']:signal.add(i)
                else:
                    assert e['values']==json.loads(data[i]) and e['bytes']==len(data[i]) and e['sha']==digest(data[i])
                    if policy!='post':assert i in signal
                    if not valid(i):wasted+=1
                    attempted.append(i);payload_bytes+=e['bytes']
            assert credit==t['balance']
            i=t['origin'];pred=t['port']
            if i is not None:
                assert i in attempted and i in signal
                pairs=json.loads(data[i]);x,y=pairs[0][1],pairs[1][1]
                assert pred==[n*y+(1-n)*x for n in d['tests']]
            else:assert pred is None
            false_scope=i is not None and not valid(i)
            out[label][policy]=dict(wasted=wasted,wrong_scope=int(false_scope),
                correct=sum(a==b for a,b in zip(pred,expected)) if pred is not None else 0,
                wrong=sum(a!=b for a,b in zip(pred,expected)) if pred is not None else 0,
                refused=0 if pred is not None else len(expected),credits=d['max_budget']-credit,
                proof_bytes=headers,calibration_bytes=payload_bytes,verifier_children=t['processes'])
    report[w]=out
print(json.dumps(dict(audited_python=list(sys.version_info[:3]),worlds=report),sort_keys=True,indent=2))
