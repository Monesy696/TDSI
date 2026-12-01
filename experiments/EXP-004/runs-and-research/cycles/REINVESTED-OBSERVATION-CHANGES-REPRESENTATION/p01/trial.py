import base64,hashlib,json,lzma,sys,tempfile,types,zlib
from pathlib import Path
P=Path(__file__).resolve().parent; ROOT=P.parents[2];G=ROOT/'W00'/'gate'
S='e2a68a15cd490750fd6b95e604e4054d7d978d1f'
RAW='2e42bc6abdc52b516ccc50099ca35e50e58d9e63baf068d1b524f6ce936fd3b7'
PREV='0d78ea90c7b2f7275695b11b482fb31a9f6201292cce7e91f3f21985ebd476c0'
def e(a):return json.dumps(a,sort_keys=True,separators=(',',':')).encode()
def h(a):return hashlib.sha256(a).hexdigest()
def prev(k,sha):
    raw=lzma.decompress(base64.b64decode((ROOT/'cycles'/k/'p01/results/primary.json.xz.b64').read_bytes()));assert h(raw)==sha
    return json.loads(raw)
def recover(src):
    x=prev('ABILITY-CONDITIONED-LEGAL-OBSERVATION',RAW)['arms']['typed']
    path,=[k for k in x['new'] if k.endswith('/vocabulary.json')]
    off,cz,uz,crc,method,_=x['learned']['index'][path]
    records=[z for z in x['trace'] if z['phase']=='new' and z['request']['offset'] in (off,off+30)]
    assert len(records)==2 and method==8
    header,body=[base64.b64decode(z['reply']['data']) for z in records]
    assert len(header)==30 and len(body)>=cz
    b=zlib.decompress(body[-cz:],-15)
    assert len(b)==uz and zlib.crc32(b)==crc and h(b)==x['new'][path]['sha256']
    assert b==(src/'validation/tests/vocabulary.json').read_bytes()
    return b,sum(len(e(z['request']))+len(e(z['reply']))+2 for z in records),len(header)+len(body),x['trace'][-1]['raw']
def run(iso,src):
    b,wire,cost,total=recover(src);s=h(b);docs=json.loads(b)['tests'];assert len(docs)==4
    prov=prev('EXTERNAL-ADAPTIVE-CONTRACT-EXTENSION',PREV)['cases']
    prior={k:prov[k]['active']['commit']['program'] for k in ('legacy','conjoin')}
    for k,u in prior.items():assert u['mode']==k and u['old']['A']=='array'
    declarations={}
    official=[]
    for i,d in enumerate(docs):
        schema=d['schema'];uri=schema['$schema'];meta=d['externalSchemas'][uri]
        declarations[uri]=dict(dialect=meta['$schema'],vocabulary=meta['$vocabulary'])
        official.append(dict(id=str(i),schema=schema,data=[z['data'] for z in d['tests']]))
    assert len(declarations)==4 and sum(len(x['data']) for x in official)==10
    k='https://json-schema.org/draft/2020-12';bad='urn:tdsi:unsupported';unknown='urn:tdsi:unknown-required'
    declarations[bad]=dict(dialect=k+'/schema',vocabulary={k+'/vocab/core':True,unknown:True})
    controls=[dict(id='unknown-required',schema={'$schema':bad},data=[3],control=True),
              dict(id='mismatch-uri',schema={'$schema':'urn:tdsi:unlisted'},data=[3],control=True)]
    old=[[],[1,2,3],'string']
    models={}
    snap=iso.HERE/'snap'
    for a in ('typed','ordinary','no_reinvest','stale','unsafe'):
        inp=dict(phase='fit',arm=a,data={} if a in ('no_reinvest','unsafe') else declarations,identity='obsolete' if a=='stale' else s,expected=s)
        snap.write_bytes(e(prior));rec=[]
        iso.child(inp,lambda y:rec.append(y),snap)
        assert len(rec)==1 and rec[0]['op']=='commit'
        m=rec[0]['model'];snap.write_bytes(e(m));out=[]
        iso.child(dict(phase='terminal',cases=official+controls,old=old),lambda y:out.append(y),snap)
        assert len(out)==1 and out[0]['op']=='results'
        models[a]=dict(program=m,bytes=len(e(m)),prediction=out[0],fit_input_sha=h(e(inp)),fit_input_bytes=len(e(inp)))
    return dict(receipt=h(b),payload_bytes=len(b),reused_raw_for_member=cost,reused_wire_for_member=wire,
                reused_cumulative_raw=total,new_source_raw=0,profiles=declarations,models=models)
if __name__=='__main__':
    sys.path.insert(0,str(G));iso=types.ModuleType('vocabgate');iso.__file__=str(G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as t:
        iso.HERE=Path(t);(iso.HERE/'learner.py').write_bytes((P/'worker.py').read_bytes())
        print(e(run(iso,Path(sys.argv[1]))).decode())
