"""Not importing the learner, isolate driver or their fit/prediction implementation."""
from pathlib import Path
import hashlib,json,re,sys
base=Path(sys.argv[1])/'add_prim_split'
ref=json.load(open(sys.argv[2]))
enc=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
sha=lambda x:hashlib.sha256(x).hexdigest()
def read(kind,i):
    s=(base/f'tasks_{kind}_addprim_jump.txt').read_bytes()
    assert sha(s)==ref['source_sha256'][i]
    out={}
    for line in s.decode().splitlines():
        k,v=re.fullmatch(r'IN: (.+?) OUT: (.*?)\s*',line).groups()
        vals=v.split()
        assert k not in out or out[k]==vals
        out[k]=vals
    return out
train,test=read('train',0),read('test',1)
assert len(test)==7706 and set(test).isdisjoint(train)
receipt_set=set()
summary={}
for rr in ref['rows']:
    arm=rr['arm']
    known={}; requested=[]; received=0; commits={}
    for phase,m,ans,spend in rr['trace']:
        if m['op']=='query':
            q=m['in']; requested.append(q)
            assert q in train
            expected=None if arm=='no_jump' and q=='jump' else train[q]
            assert ans==dict(ok=expected is not None,out=expected)
            received+=len(enc(ans))+1
            if expected is not None:known[q]=expected
        else:
            assert m['op']=='commit' and ans is None
            commits[phase]=m
        assert spend==received<=8192
    assert len(requested)==len(set(requested))==26
    receipt_set.add(tuple(requested))
    atom=commits['atoms']['atoms']; assert atom=={q:known[q] for q in requested[:10] if q in known}
    m=commits['operators']; model=m['program']
    assert model['scope']==ref['scope'] and model['atoms']==atom
    assert rr['program_sha256']==sha(enc(model)) and rr['snapshot_bytes']==[len(enc(commits['atoms'])),len(enc(model))]
    work=0;deps=0
    if arm=='literal':
        assert known==model['lookup'] and not any(model[s] for s in ('unary','binary','direction'))
    else:
        group={}
        for q in requested[10:]:
            x=q.split()
            if x[1] not in ('twice','thrice','and','after'):
                group.setdefault(' '.join(x[1:]),[]).append(q)
        fit={}
        for k,qs in group.items():
            assert len(qs)==2 and qs[0].split()[0]!=qs[1].split()[0]
            w=[]
            for z,t in zip(*[known[q] for q in qs],strict=True):
                (i,)=[j for j,(a,b) in enumerate(zip(*[atom[q.split()[0]]+atom['turn '+q.split()[-1]] for q in qs])) if (z,t)==(a,b)]
                w.append(i)
            fit[k]=w
            work+=(2**len(w) if arm=='ordinary' else len(w));deps+=4
        assert model['direction']==fit
        assert model['unary']=={q.split()[-1]:len(known[q])//len(atom[q.split()[0]])
                                for q in requested[10:] if q.split()[-1] in ('twice','thrice')}
        for q in requested[-2:]:
            x,j,y=q.split();a,b=atom[x],atom[y]
            assert (a+b==known[q])!=(b+a==known[q])
            assert model['binary'][j]==([0,1] if a+b==known[q] else [1,0])
        work+=12;deps+=6
    assert m['fit_work']==work and m['atom_dependencies']==deps
    def evaluate(q):
        if arm=='literal':return known.get(q)
        tokens=q.split()
        join=next((j for j,t in enumerate(tokens) if t in model['binary']),None)
        if join is not None:
            segments=[evaluate(' '.join(tokens[:join])),evaluate(' '.join(tokens[join+1:]))]
            return None if any(v is None for v in segments) else sum((segments[i] for i in model['binary'][tokens[join]]),[])
        suffix=tokens.pop() if tokens[-1] in model['unary'] else None
        inner=' '.join(tokens)
        x=atom.get(inner)
        if x is None and len(tokens)>1:
            grammar=model['direction'].get(' '.join(tokens[1:]))
            a,d=atom.get(tokens[0]),atom.get('turn '+tokens[-1])
            if grammar is not None and a is not None and d is not None:
                x=sum([(a,d)[i] for i in grammar],[])
        return None if x is None else x*(model['unary'].get(suffix,1))
    old=sorted((q for q in train if q not in requested and 'jump' not in q.split()),key=lambda q:sha(q.encode()))[:128]
    for k,items,labels in [('old',old,train),('jump',sorted(test),test),('unknown',['dance twice'],{'dance twice':[]}),('stale',[min(test)],test)]:
        estimated=[None if k=='stale' else evaluate(q) for q in items];r=rr[k]
        passed=sum(v==labels[q] for q,v in zip(items,estimated));refused=estimated.count(None)
        errors=[[q,v,labels[q]] for q,v in zip(items,estimated) if v is not None and v!=labels[q]]
        assert (r['pass_n'],r['refuse'],r['wrong'],r['errors'],r['predicted_sha256'])==(passed,refused,len(errors),errors,sha(enc(estimated)))
    summary[arm]={'old':rr['old']['pass_n'],'jump':rr['jump']['pass_n'],'wrong':rr['jump']['wrong'],
                  'refuse':rr['jump']['refuse'],'receipt_bytes':received,'fit_work':work,'reloaded_atom_uses':deps,
                  'test_execution_calls':rr['jump']['execution_calls']}
assert len(receipt_set)==1 and len(summary)==4
print(json.dumps(summary,sort_keys=True,indent=2))
