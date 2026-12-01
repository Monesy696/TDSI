import base64,hashlib,json,lzma,os,subprocess,sys,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent; R=P.parents[2]; ROOT=R.parents[2]
ids=['RESID-P01','PROOF-P01','STREAM-P01','STREAM-P02','BRIDGE-P01','EQ-P01','FK-P01','MIGR-P01','NS-P01','OBJ-P01','PYPI-P01','RUST-P01']
def sha(b):return hashlib.sha256(b).hexdigest()
def dec(path):return lzma.decompress(base64.b64decode(path.read_bytes()))
def git(*args):return subprocess.run(['git',*args],cwd=ROOT,capture_output=True,check=True).stdout
def verify_freeze(folder,f):
    git('merge-base','--is-ancestor',f,'HEAD')
    changed=[]
    for path in sorted(x for x in folder.glob('*') if x.suffix in ('.py','.md')):
        rel=str(path.relative_to(ROOT))
        b=git('show',f+':'+rel)
        if b!=path.read_bytes():changed.append(path.name)
    return changed
def score(run,x):
    if run=='RESID-P01':
        p=x['metrics']
        return dict(states=[z['suffix-warm']['learned_states'] for z in p.values()],
            terminal=[dict(z['suffix-warm']['endpoints']) for z in p.values()],
            physical=[[a['real_native_scalar_calls'] for n,a in z.items() if n!='clamp'] for z in p.values()])
    if run=='PROOF-P01':
        z=x['arms']
        return {n:[a['native_development_parses'],a['correct'],a['wrong'],a['refused']] for n,a in z.items()}
    if run.startswith('STREAM-'):
        return {n:[v['native_spent'],v['dev_new_native'],v['old'],v['new'],v['fit_reason']]
          for n,v in x['arms'].items()}
    if run in ('BRIDGE-P01','EQ-P01'):
        return {n:{e:[r['correct'],r['wrong'],r['refused'],r['native' if run=='BRIDGE-P01' else 'purchases']] for e,r in a.items()}
                for n,a in x['arms'].items()}
    if run=='FK-P01':
        return {k:[v['inserts'],v['updates'],v['paid'],v['sql_calls']] for k,v in x['arms'].items()}
    if run=='MIGR-P01': return dict(arms=x['arms'],changes=x['migration_correctly_detected_delta'],common_sql=x['common_sql'])
    if run in ('NS-P01','OBJ-P01'):
        return {n:{p:[a['old'],a['new_correct'],a['wrong'],a['refused'],len(a['paid']) if 'paid' in a else a['native_actions']] for p,a in z.items()}
          for n,z in x['runs' if run=='NS-P01' else 'results'].items()}
    if run=='PYPI-P01':return dict(gate=x['gate'],proceed=x['proceed'],source_bytes=x['source_bytes'])
    if run=='RUST-P01':return dict(cohorts=x['cohorts'],proceed=x['progress'],source_bytes=x['observed_bytes'])
    raise ValueError(run)
def main():
    ledger={z['run']:z for z in json.loads((R/'EVIDENCE-LEDGER.json').read_text())['executionEvidence'] if z.get('run') in ids}
    runs=[]
    with tempfile.TemporaryDirectory() as t:
        tmp=Path(t)
        for n in ids:
            a=ledger[n]; folder=(R/a['report']).parent/n.split('-')[-1].lower()
            f=a['freeze']; res=folder/'results'
            c=verify_freeze(folder,f)
            assert c==(['audit.py'] if n=='EQ-P01' else []),(n,c)
            plain=tmp/(n+'.json'); receipts=tmp/(n+'.receipts.json')
            if n=='RUST-P01':
                rr=(res/'receipts.json').read_bytes(); raw=(res/'primary.json').read_bytes()
                receipts.write_bytes(rr); evaluated_data=rr
            else:
                raw=dec(res/'primary.json.xz.b64');evaluated_data=raw
                if n=='PYPI-P01':
                    rr=lzma.decompress(base64.b64decode(b''.join(x.read_bytes() for x in sorted(res.glob('receipts-part*')))))
                    assert sha(rr)=='3d9b8570a66077f3e3c8adf57669cd1d82bc8b779e6be1a57c594ff2c915a6af'
                    receipts.write_bytes(rr)
            assert sha(evaluated_data)==a['raw_sha256'],n
            plain.write_bytes(raw)
            env=dict(os.environ,LC_ALL='C',PYTHONHASHSEED='0',PYTHONDONTWRITEBYTECODE='1')
            interpreter=sys.executable if n=='PYPI-P01' else '/usr/bin/python3'
            args=[interpreter,str(folder/'audit.py')]
            if n in ('PYPI-P01','RUST-P01'):args.append(str(receipts))
            args.append(str(plain))
            out=subprocess.run(args,capture_output=True,check=True,timeout=12,env=env).stdout
            expected=(res/'audit.json').read_bytes()
            assert json.loads(out)==json.loads(expected),(n,sha(out),sha(expected))
            runs.append(dict(run=n,freeze=f,source_diff=c,raw=sha(evaluated_data),
                existing_audit=sha(expected),rerun_audit=sha(out),byte_identical=out==expected,metrics=score(n,json.loads(out))))
    return dict(runs=runs,matched=len(runs),all_sources_frozen_except_documented_auditor=True,external_gets=0)
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
