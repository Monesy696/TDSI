import base64, collections, datetime as dt, hashlib, io, json, lzma
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
INPUT = {
    'rel': ('LEARNED-RELATION-ROBUST-SUPPORT/p01','429f4697a296d3851394b6d7c3c34f155dd7c36b2f1d5aca28dd535977415167'),
    'scc': ('NATIVE-DEPENDENCY-CYCLE-EXECUTABLE-ABSTRACTION/p01','093b09e124d8d5e056c5ee1a7d2958285f37d72d74c74e8f4fc4f1b2deabfc0a'),
    'make': ('PROOF-CARRYING-ADAPTIVE-REPAIR-TRANSFER/p01','ab4695dcc7ddb052aec8a5d28478e6ee3e65a18eec4273c96b7fdd3d8984ceba'),
    'coy': ('PARTIAL-CHANGE-LOG-DORMANT-RELATION/p01','95c7eb504c8a83aec27a9eac1a0134b9629ddf1c04292cbbc527f5f46c94a664'),
    'mav1': ('TYPED-PATH-SEMANTIC-DISAMBIGUATION/p01','0f82199c10c0507bdf5b1d9c1d677abfce35a7ecfa58f509c67a06935abb3cca'),
    'mav2': ('TYPED-PATH-SEMANTIC-DISAMBIGUATION/p02','77cdf585df65fb672a768bd10674aea10755d791c3cc07f6ff3fad74a586f87f'),
    'mav3': ('TYPED-PATH-SEMANTIC-DISAMBIGUATION/p03','83579d490f756c65bd011629ba45a86e1811dec82fc184c2446eb8784d94f455'),
    'usgs1': ('UNEQUAL-VALUE-DELAYED-EXTERNAL-OBSERVATION/p01','99246000f82dfc78785c8fdae8b33ebac6cfac6f2493151bfc4e4ee4bb134311'),
    'usgs2': ('POST-SIGNAL-COMBINATORIAL-EVIDENCE-CHOICE/p01','09039872b8e5c59702cce42c5941e862bbe2a89405c4d88d93fdc60150d31420'),
}
def tally(a,b):
    assert len(a)==len(b)
    return dict(collections.Counter('refuse' if x is None else 'exact' if x==y else 'wrong' for x,y in zip(a,b)))

def rel(x):
    out={}
    for f, arms in x['arms'].items():
        for name, a in arms.items():
            gold=[]
            for i in range(x['probe_count']):
                j=i%7
                a0=[20+j,27+j]; b0=[30+j]+[36+j]*((0,2,1)[i%3]); k=[a0[0],b0[0]] if i%2 else [44+i%4,45+i%3]
                def op(s):
                    return sum(set(s)) if f=='set' else sum(s)+int(f=='hybrid' and len(s)>=4)
                gold.append(op(a0+k)-op(b0+k))
            pred=a['prediction']['out']
            out[f+'/'+name]={'disjoint':tally(pred[::2],gold[::2]),'overlap':tally(pred[1::2],gold[1::2]),'wire':sum(y['bytes'] for y in a['ledger'])}
    return out

def scc(x):
    out={}
    for graph,row in x['results'].items():
        out[graph]={}
        for name,a in row['arms'].items():
            stages=collections.Counter('refuse' if t is None else t['stage'] for t in a['terminal'])
            for t in a['terminal']:
                if t is not None and t['stage']=='ok':
                    assert not t['integrity'] and set(t['applied_before_end'])==set(row['nodes']) and all(t['rows'])
            out[graph][name]={'native':dict(stages),'wire':sum(r['bytes'] for r in a['trace'])}
    return out

def make(x):
    out={}
    for row in x['stages']:
        for k,a in row['arms'].items():
            extra=set(a['plan'] or [])-set(row['native'])
            missed=set(row['native'])-set(a['plan'] or [])
            out.setdefault(k,[]).append({'stage':row['stage'],'extra':len(extra),'missed':sorted(missed),'native':len(row['native']),'hashes_match':a['output']==row['hashes'],'refused':a['plan'] is None,'wire':sum(m['wire'] for m in a['ledger'])})
    return out

def coy(x):
    ref=x['rows']['typed']['ledger']
    body={t['reply']['epoch']:base64.b64decode(t['reply']['b64']) for t in ref if 'b64' in t['reply']}
    def offsets(b,t):
        zone=ZoneInfo.from_file(io.BytesIO(b))
        return [int(dt.datetime.fromtimestamp(i,dt.timezone.utc).astimezone(zone).utcoffset().total_seconds()) for i in t]
    prev=offsets(body['2025a'],x['terminal_utc']);new=offsets(body['2025b'],x['terminal_utc'])
    diff=[a-b for a,b in zip(new,prev)]
    old=offsets(body['2025a'],x['old_times'])
    return {k:{'offset':tally(a['final']['new'],new),'diff':tally(a['final']['difference'],diff),'old_each':[tally(a[p]['old'],old) for p in ['before','between','final']],'wire':sum(i['bytes'] for i in a['ledger'])} for k,a in x['rows'].items()}

def native_tree(t):
    return (t['artifactId']=='httpcore' and t['version']=='4.4.16' and t['scope']=='compile') or any(native_tree(a) for a in t.get('children',[]))

def mav1(x):
    gold=[native_tree(x['native'][f'terminal{i}']['tree']) for i in range(8)]
    return {k:tally(a['output']['predictions'],gold) for k,a in x['arms'].items()}

def mav2(x):
    out={}
    for r in x['rows']:
        fields=[s.split("|") for s in r["tree"]]
        present=any(f[2:]==["org.apache.httpcomponents","httpcore","jar","compile","4.4.16"] for f in fields)
        assert present==r["present"]
        out.setdefault(r["case"],{})[r["order"]]=present
    return out

def mav3(x):
    out={}
    for r in x['rows']:
        core=[s.split('|')[-1] for s in r['coords'] if s.startswith('TDSI_COORD|org.apache.httpcomponents|httpcore|jar|compile|4.4.16|')]
        assert len(core)<=1
        out[f"{r['id']}/{r['order']}"]={'found':bool(core),'resolver':r['prior'],'sha':next(iter(core),None)}
    return out

def usgs1(x):
    out={}
    for e,z in x.items():
        for r in z['cases']:
            assert r['raw']==sum(i['n'] for i in r['ledger'])<=z['discretionary_limit']
            score=sum(any(v is not None for v in outputs) for outputs in r['answers']['responses'].values())
            k=f"{e}/{r['p4']}/{r['arm']}/{r['stale']}"
            out.setdefault(k,[]).append({'slot':r['slot'],'action':r['choice'],'points':score,'source_bytes':r['raw']})
    return out

def usgs2(x):
    out={}
    for e,z in x.items():
        for r in z['rows']:
            sizes=sum(t['size'] for t in r['log'])
            assert sizes<=z['cap'] and len(r['log'])<=2 and all(z['cost'][t['key']]==t['size'] for t in r['log'])
            valid=set(r['call']['acquired'])
            assert valid=={t['key'] for t in r['log'] if t['epoch']==e} and r['call']['old']==z['old']
            reward=sum({'P':2,'M':1,'E':1,'G':4 if r['signal']=='B' else 1}[k] for k in valid)
            joint=any(y is not None for y in r['call']['data']['joint'])
            assert joint== (r['signal']=='A' and {'E','M'}<=valid)
            k=f"{e}/{r['prob']}/{r['mode']}/{r['stale']}"
            out.setdefault(k,[]).append({'slot':r['slot'],'plan':r['plan'],'points':reward+3*joint,'source_bytes':sizes,'joint':joint})
    return out

def main():
    report={}
    for name,(path,digest) in INPUT.items():
        raw=lzma.decompress(base64.b64decode((ROOT/path/'results/primary.json.xz.b64').read_bytes()))
        assert hashlib.sha256(raw).hexdigest()==digest, (name, "primary bytes do not match the frozen identity")
        report[name]={'digest':digest,'raw_bytes':len(raw),'result':globals()[name](json.loads(raw))}
    print(json.dumps(report,sort_keys=True,indent=2))
if __name__=='__main__':
    main()
