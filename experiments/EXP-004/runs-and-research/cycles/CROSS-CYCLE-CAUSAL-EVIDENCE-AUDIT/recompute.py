"""Archive-only claims cross-check. Inputs are pinned historical artifacts."""
import base64,collections,gzip,hashlib,json,lzma
from pathlib import Path
from decimal import Decimal
P=Path(__file__).resolve().parent.parent
M={
'GT':('REAL-COMPOSITION-CONNECTION/p03/results/primary.json.xz.b64','1829b92a7d5b93c6e3967165b97df622708b58501d40214ebfa619dfe7ff9331'),
'SCAN':('EXTERNAL-TYPED-DISCOVERY/p02/results/primary.json.xz.b64','28151ce2c320e6810d33b25b57758df4705a2a15bc3808fbf3c5af901538d782'),
'ID':('SAFE-ABSTRACTION-IDENTIFIABILITY/p01/results/primary.json.xz.b64','06a2027403abb3dfc687b11e1f63d6bba9854b40d048d882a4bbae70ad07f412'),
'FMA':('ACTIVE-MODEL-FALSIFICATION/p01/results/primary.json.xz.b64','6b321fd634fabbf8952296fe6eae55d6ed8aa2794887ce5c10ca1e5ec0f912b9'),
'D1':('CL-DELAYED-EVIDENCE/d1-r1-results/primary.json.gz.b64.part*','001d18407e95b93f61750a3380b96a87167a7967b3cc4685cc99ba9f2d567057'),
'D2':('CL-DELAYED-EVIDENCE/d2-results/primary.json.gz.b64.part*','20f70cad080c2bb0d283eef1f02d85b2b39bd4bded192cefdeb59863a317345a'),
'CLDR':('PARTIAL-PROOF-BOUNDARY-DRIFT/p01/results/primary.json','9d736975f7e185b4a485cdb3c493b0a80bfcea76bdf8c750550dba90ef2b4e67')
}
def read(key):
    path,h=M[key]
    b=b''.join(x.read_bytes() for x in sorted(P.glob(path)))
    codec=gzip if '.gz.' in path else lzma if '.xz.' in path else None
    if codec is not None:b=codec.decompress(base64.b64decode(b,validate=False))
    assert hashlib.sha256(b).hexdigest()==h,key
    return json.loads(b)
def grade(o,y):
    pair=list(zip(o,y,strict=True))
    return dict(exact=sum(a==b for a,b in pair),wrong=sum(a is not None and a!=b for a,b in pair),refused=o.count(None))
def gt():
    q=read('GT')
    z={r['request']['arm']:r for r in q['rows'] if r['scenario']=='normal'}
    def summarize(r):
        trace=r['trace'];c=r['commit']; a=c['results']
        return dict(contract_pass=a==q['truth'],cells=len(q['truth']),trace=[dict(key=t['message']['key'],ok=t['ok'],scope_match=t['scope_match'],wire=t['wire'],sha256=t['receipt_sha256']) for t in trace],
          wire=sum(x['wire'] for x in trace),requests=len(trace),local_old_calls=c['old_local_calls'],
          output_equal_to_source=a==q['truth'],output_refused=a is None)
    rows={k:summarize(v) for k,v in z.items()}
    assert rows['ref']==rows['ordinary']
    faults=collections.Counter(r['request']['arm'] for r in q['rows'] if r['scenario']!='normal' and r['commit']['results'] is None)
    return dict(normal=rows,controlled_faults_refused=faults,old_checks_from_trace=q['old_checks'],max_calls=max(len(s['trace']) for s in q['rows']))
def scan():
    t={r['arm']:r for r in read('SCAN')['rows']}
    def s(r):
        d=lambda k:{x:r[k][x] for x in ('exact','wrong','refuse','output_sha256')}
        return dict(old=d('old'),test=d('test'),reply_bytes=r['trace'][-1][2],queries=len(r['trace']))
    return dict(rows={k:s(v) for k,v in t.items()},normal_digest_equal=t['aligned']['test']['output_sha256']==t['ordinary']['test']['output_sha256'])
def arithmetic():
    q=read('FMA')
    out=[]
    disproved=[x for x,c in enumerate(q['cases']) if c['fused']!=c['split']]
    for w in ('native','split','mixed'):
        r={x['arm']:x for x in q['results'] if x['world']==w and not x['stale']}
        def goal(c):return c['fused'] if w=='native' or (w=='mixed' and Decimal(c['row'][2])<0) else c['split']
        y=[goal(c) for c in q['cases']]
        n=[c['fused'] for c in q['cases']]
        a,b=r['construct'],r['ordinary']
        assert a['trail']==b['trail'] and a['out']==b['out']
        rows={}
        for k,v in r.items():
            g=grade(v['out'],y); s=grade(v['out'],n)
            rows[k]=dict(policy=g,normative=s,disputed=grade([v['out'][i] for i in disproved],[y[i] for i in disproved]),
                query_bytes=v['query_bytes'],reply_bytes=v['receipt_bytes'],prediction_checks=v['commit']['inspected'])
        out.append(dict(world=w,arms=rows,terminal_vector_equal=True,whole_transcript_equal=True))
    stale=next(v for v in q['results'] if v['stale'])
    return dict(cases=len(q['cases']),discordant=len(disproved),rows=out,stale=grade(stale['out'],[c['fused'] for c in q['cases']]))
def unicode():
    q=read('ID'); d=collections.defaultdict(dict)
    for r in q['rows']:
        d[(tuple(r['world']),r['scope'],r['fault'])][r['arm']]=r
    main=[]; matches=0
    for (w,k,f),v in sorted(d.items()):
        a,b=v['factorized'],v['ordinary']
        truth=[c['whole'] if w[c['k']] and f!='out_of_model' else c['rejoined'] for c in q['cases']]
        assert a['out']==b['out']
        matches+=1
        main.append(dict(world=w,scope=k,fault=f,arms={arm:grade(rec['out'][2:],truth) for arm,rec in v.items()}))
    a=d[((1,1),2,'normal')]['factorized']
    b=d[((1,1),2,'out_of_model')]['factorized']
    assert a['trace']==b['trace'] and a['out']==b['out']
    return dict(rows=main,matched_complete_vectors=matches,identical_receipts_across_out_of_model=True)
def delayed(k):
    q=read(k); d={}
    for w,arms in q['worlds'].items():
        d[w]={};y=q['public'][w]['truth']
        identities=sorted({z.split(':')[1] for z in y if z.startswith('new:')},key=int)
        for n,a in arms.items():
            pr=a['terminal']['messages'][-1]['answer'];assert set(pr)==set(y)
            ids=[m for m in identities if all(pr[z]==y[z] for z in y if z.startswith('new:'+m+':'))]
            t=grade([pr[z] for z in sorted(y)],[y[z] for z in sorted(y)])
            old=sum(pr[z]==y[z] for z in y if z.startswith('old:'))
            decisions=[[stage,typ,key,samples] for _receipt,stage,typ,key,samples,_bytes,_hash in a['ledger']]
            d[w][n]=dict(ids=ids,net=len(ids)-int(old!=12),old=old,terminal=t,decisions=decisions)
    aggregate={n:dict(net=sum(a[n]['net'] for a in d.values()),old=sum(a[n]['old'] for a in d.values()),
        wrong=sum(a[n]['terminal']['wrong'] for a in d.values()),refused=sum(a[n]['terminal']['refused'] for a in d.values())) for n in next(iter(d.values()))}
    return dict(worlds=d,aggregate=aggregate)
def main():
    d1,d2=(delayed(k) for k in ('D1','D2'))
    events=[];wins=[]
    for w,A in d1['worlds'].items():
        for n,a in A.items():
            b=d2['worlds'][w][n]
            if a['decisions']!=b['decisions']:events.append([w,n])
            if a['ids']!=b['ids']:wins.append([w,n])
    c=read('CLDR')
    assert not c['rows'] and not c['elig']['pivotal']
    return dict(pins=M,gt=gt(),scan=scan(),fma=arithmetic(),unicode=unicode(),d1=d1,d2=d2,
        causal_structure_repeat=dict(paired_trajectories=sum(len(d) for d in d1['worlds'].values()),mismatching_event_choices=events,mismatching_contract_sets=wins),
        cldr=dict(status=c['status'],source_cells=c['elig']['queries'],adaptation_arms_run=len(c['rows']),included_as_zero_effect=False))
if __name__=='__main__': print(json.dumps(main(),sort_keys=True,indent=2))
