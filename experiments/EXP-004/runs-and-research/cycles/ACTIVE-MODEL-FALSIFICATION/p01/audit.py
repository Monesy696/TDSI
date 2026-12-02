"""Separate auditor uses the pure-Python Decimal implementation and re-parses source rows."""
import hashlib,json,pathlib,re,shlex,sys,_pydecimal as d
raw=pathlib.Path(sys.argv[1]).read_bytes()
source=pathlib.Path(sys.argv[2]).read_bytes()
obj=json.loads(raw)
assert obj['fixture']==hashlib.sha256(source).hexdigest()
size=lambda x:len(json.dumps(x,sort_keys=True,separators=(',',':')).encode())+1
menu=set()
fixed=[]; first=[]
canon=lambda x:'0' if not x else str(x.normalize(d.Context(prec=512)))
def calculate(row):
    aa,bb,cc,p,r,lo,hi=row
    t=d.Context(prec=p,rounding='ROUND_'+r.upper(),Emin=lo,Emax=hi,traps=[])
    x,y,z=[d.Decimal(v) for v in (aa,bb,cc)]
    return tuple(map(canon,(t.add(t.multiply(x,y),z),t.fma(x,y,z))))
def k(row):return tuple(d.Decimal(x) for x in row[:3])+tuple(row[3:])
for sign in (1,-1):
    initial=None; found=None; steps=0
    for x in ('1.00000001','1.00000002'):
        a=d.Decimal(x)*sign
        for y in ('1','2','1.00000001','1.00000002'):
            for delta in (0,1,2,3):
                c=d.Context(9,rounding=d.ROUND_HALF_UP).multiply(-a,d.Decimal(y))+sign*delta
                if c*sign>=0:continue
                row=[str(a),y,str(c),9,'half_up',-383,384];menu.add(k(row))
                if initial is None:initial=row
                if found is None:
                    steps+=1; x0,x1=calculate(row)
                    if x0!=x1:found=row
    fixed.append(k(initial));first.append((k(found),steps))
data={}; ctx={}
for line in source.decode('latin-1').splitlines():
    line=re.split(r'--',line,maxsplit=1)[0].strip()
    directive=re.fullmatch(r'(\w+)\s*:\s*(.+)',line)
    if directive:
        a,b=directive.groups();ctx[a.lower()]=b.lower();continue
    if not line or '->' not in line:continue
    l,r=line.split('->')
    st=shlex.split(l)
    if st[1].lower()!='fma' or len(st)!=5:continue
    p,mode,lo,hi=int(ctx['precision']),ctx['rounding'],int(ctx['minexponent']),int(ctx['maxexponent'])
    if p<2 or p>64 or lo>-200 or hi<200 or mode not in ('half_down','half_up','half_even'):continue
    try: val=list(map(d.Decimal,st[2:])); f=d.Decimal(shlex.split(r)[0])
    except d.InvalidOperation:continue
    if not f.is_finite() or any(not v.is_finite() for v in val):continue
    for v in val:
        _,digits,e=v.as_tuple()
        if len(digits)>32 or abs(e)>30:break
    else:
        row=st[2:]+[p,mode,lo,hi]; kk=k(row)
        if kk in menu:continue
        a=canon(f)
        data.setdefault(kk,(st[0],row,a))
        assert data[kk][2]==a
assert len(data)==len(obj['cases'])
for (cid,row,fused), o in zip(data.values(),obj['cases'],strict=True):
    assert (cid,row,fused)==(o['id'],o['row'],o['fused'])
    assert calculate(row)==(o['split'],fused)
def metric(p,g):
    assert len(p)==len(g)
    return dict(exact=sum(x==y for x,y in zip(p,g)),wrong=sum(x is not None and x!=y for x,y in zip(p,g)),refuse=p.count(None))
groups=[];disputed=[0,0]; buckets=0
for c in obj['cases']:
    if c['fused']!=c['split']:disputed[d.Decimal(c['row'][2])<0]+=1
for r in obj['results']:
    arm=r['arm'];w=r['world'];receipts=r['trail'];stale=r['stale'];modes={}
    assert r['old']==['3','1.25'] and len(receipts)==4
    assert [(x['op'],a) for x,a in receipts[:2]]==[('mul',{'out':'2.5','v':'decimal-p9-v1'}),('add',{'out':'2.75','v':'decimal-p9-v1'})]
    assert r['commit']['boot']['receipts']==[[x['op'],x['a'],x['b'],a] for x,a in receipts[:2]]
    assert size(r['commit']['boot'])-1==r['boot_bytes']
    for i,(x,a) in enumerate(receipts[2:]):
        kx=k(x['row']);s=(i==0); assert (d.Decimal(x['row'][2])<0)==s and kx in menu
        if arm=='ordinary': assert kx==first[i][0]
        if arm=='fixed': assert kx==fixed[i]
        g=calculate(x['row']); y=g[w=='native' or (w=='mixed' and s)]
        if arm=='construct':assert g==('0','1E-16' if s else '-1E-16')
        assert a==dict(v='obsolete' if stale else 'decimal-p9-v1',out=y)
        modes[s]=g.index(y) if g[0]!=g[1] and not stale else None
    assert r['commit']['modes']=={str(s):modes[s] for s in (True,False)}
    assert r['commit']['inspected']==(sum(x[1] for x in first) if arm=='ordinary' else 2)
    goal=[]; fused=[]; exactd=[]; gd=[]
    for o,pr in zip(obj['cases'],r['out'],strict=True):
        s=d.Decimal(o['row'][2])<0; ns,nf=o['split'],o['fused'];m=modes[s]
        assert pr==(ns if m==0 else nf if m==1 or ns==nf else None)
        goal.append(nf if w=='native' or (w=='mixed' and s) else ns); fused.append(nf)
        if nf!=ns:exactd.append(pr);gd.append(goal[-1])
    assert metric(r['out'],goal)==r['policy'] and metric(r['out'],fused)==r['normative']
    assert metric(exactd,gd)==r['disputed']
    assert r['unsafe_pool_first_fused']==(metric(fused,goal) if w=='mixed' else None)
    assert len(receipts)<=4 and sum(size(a) for _,a in receipts)==r['receipt_bytes']<=256
    assert sum(size(x) for x,_ in receipts)==r['query_bytes']
    assert size(r['commit'])-1==r['stored_bytes']
    groups.append({k:r[k] for k in ('world','arm','stale','policy','normative','disputed','unsafe_pool_first_fused','query_bytes','receipt_bytes','boot_bytes','stored_bytes')}|{'probe_predictions':r['commit']['inspected']})
assert len(groups)==10
print(json.dumps(dict(status='PASS',n=len(data),discordant_by_sign=disputed,legal_grid=len(menu),
   hash=hashlib.sha256(raw).hexdigest(),contexts=len({tuple(o['row'][3:]) for o in obj['cases']}),groups=groups),indent=2))
