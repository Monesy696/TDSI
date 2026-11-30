"""Independent rescore; no imports from learner or runner."""
import collections, hashlib, json, pathlib, sys, unicodedata
load=lambda p:pathlib.Path(p).read_bytes()
b=load(sys.argv[1]); a=json.loads(b); fixture=load(sys.argv[2]); assert hashlib.sha256(fixture).hexdigest()==a['fixture']
cp=lambda s:''.join(map(chr,[int(i,16) for i in s.split()]))
nfc=lambda s:unicodedata.normalize('NFC',s)
pairs={}; official=0
for l in fixture.decode().splitlines():
    l=l.partition('#')[0]
    if ';' in l and not l.lstrip().startswith('@'):
        s,v,z=map(cp,l.split(';')[:3]); official+=1
        for entry in [z,s]:
            for i in range(1,len(entry)):
                k=(entry[:i],entry[i:])
                if list(k) not in a['old']+a['probes']:
                    assert pairs.setdefault(k,v)==v
assert (official,len(pairs))==(a['official'],a['frame'])
def classify(y):
    return int(y[0] in ''.join(map(chr,[*range(4449,4470),*range(4520,4547)])))
# independent SHA API and complete selection frame reconstruction
rank=lambda t:hashlib.new('sha256',json.dumps(list(t),separators=(',',':')).encode()).hexdigest()
all_groups=collections.defaultdict(list)
for x,y in sorted(pairs,key=rank):
    c=nfc(x)+nfc(y); v=pairs[x,y]; k=classify(y)
    all_groups[k if c!=v else 2].append(dict(x=x,y=y,rejoined=c,whole=v,k=k))
assert a['cases']==all_groups[0][:64]+all_groups[1][:64]+all_groups[2][:32]
measure=lambda gold,pred:dict(exact=sum(x==y for x,y in zip(gold,pred)),wrong=sum(y not in (x,None) for x,y in zip(gold,pred)),refuse=pred.count(None))
groups=collections.defaultdict(collections.Counter); tie={}
for r in a['rows']:
    w=r['world']; fault=r['fault']; arm=r['arm']; scope=r['scope']
    old=[nfc(x+y) for x,y in a['old']]
    labels=[x['whole'] if fault!='out_of_model' and w[x['k']] else x['rejoined'] for x in a['cases']]
    assert len(r['out'])==len(labels)+2
    assert measure(old,r['out'][:2])==r['old']==dict(exact=2,wrong=0,refuse=0)
    assert measure(labels,r['out'][2:])==r['policy']
    assert measure([x['whole'] for x in a['cases']],r['out'][2:])==r['normative']
    classworlds={(0,0),(1,0),(0,1),(1,1)}
    bytes_count=lambda o:len(json.dumps(o,separators=(',',':'),sort_keys=True).encode())+1
    for i,((x,y),(q,z)) in enumerate(zip(a['old']+a['probes'][:scope],r['trace'],strict=True)):
        assert q=={'query':i}
        k=classify(y) if y else 0
        ends=[nfc(x)+nfc(y),nfc(x+y)]
        assert z==dict(out=ends[w[k]],version='obsolete' if fault=='stale' and i>=2 else 'UCD-15.1.0/API-v2')
        if z['version']!='obsolete':classworlds={s for s in classworlds if ends[s[k]]==z['out']}
    assert sum(bytes_count(z) for _,z in r['trace'])==r['receipt_bytes']<=1024
    assert sum(bytes_count(q) for q,_ in r['trace'])==r['query_bytes']
    assert bytes_count(r['state'])-1==r['snapshot_bytes']
    if arm!='global':
        for x,p in zip(a['cases'],r['out'][2:],strict=True):
            values={(x['rejoined'],x['whole'])[w[x['k']]] for w in classworlds}
            assert p==(next(iter(values)) if len(values)==1 else None)
        key=(tuple(w),scope,fault)
        if key in tie:assert tie[key]==r['out']
        else:tie[key]=r['out']
    g=groups[f'{fault}/{scope}/{arm}'];g.update(r['policy']);g.update({k+'_norm':v for k,v in r['normative'].items()})
    g.update({k:r[k] for k in ('query_bytes','receipt_bytes','snapshot_bytes')})
assert len(a['rows'])==42 and len(tie)==14
print(json.dumps(dict(independent_rescore='PASS',primary_sha256=hashlib.sha256(b).hexdigest(),paired_exact_ties=len(tie),
    row_counts=[len(all_groups[i]) for i in range(3)],groups=groups),sort_keys=True,indent=2))
