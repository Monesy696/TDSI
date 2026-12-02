"""Independent parsers plus recursive SQL resolution; no dependencies on experiment or learner files."""
import hashlib,io,json,pathlib,re,sqlite3,sys,xml.sax
from xml.sax.handler import ContentHandler
results,source=map(pathlib.Path,sys.argv[1:3]); raw=results.read_bytes(); got=json.loads(raw)
pin_dir=pathlib.Path(__file__).parent
class SAX(ContentHandler):
    def __init__(self):
        self.stack=[];self.fallback={};self.vals={};self.buf='';self.active=None
    def startElement(self,name,a):
        self.stack.append(name)
        if tuple(self.stack[-2:])==('parentLocales','parentLocale') and not a.get('component'):
            for l in a['locales'].split():self.fallback[l]=a['parent']
        if self.stack==['ldml','localeDisplayNames','territories','territory'] and re.fullmatch('[A-Z]{2}',a['type']) and not a.get('alt'):
            self.active=a['type'];self.buf=''
    def characters(self,chars):
        if self.active is not None:self.buf+=chars
    def endElement(self,name):
        if self.active is not None and name=='territory':
            if self.buf!='↑↑↑':self.vals[self.active]=self.buf
            self.active=None
        assert name==self.stack.pop()
def process(tag):
    values={};explicit=None
    for row in (pin_dir/'pins.sha256').read_text().splitlines():
        digest,path=row.split()
        if not path.startswith(tag+'/'):continue
        b=(source/path).read_bytes();assert hashlib.sha256(b).hexdigest()==digest
        x=SAX();xml.sax.parse(io.BytesIO(b),x)
        l=pathlib.Path(path).stem
        if l=='supplementalData':explicit=x.fallback
        else:values[l]=x.vals
    assert explicit is not None
    par={l:explicit.get(l,l.partition('_')[0] if '_' in l else 'root' if l!='root' else None) for l in values}
    return dict(sorted(par.items())),values
def resolve(p,values,qs,blocked=frozenset()):
    d=sqlite3.connect(':memory:')
    d.executescript('''create table edge(l text primary key,p text);
    create table literal(l text,k text,v text,blocked integer,PRIMARY KEY(l,k));
    create table q(l text,k text,PRIMARY KEY(l,k));''')
    d.executemany('insert into edge values (?,?)',p.items())
    d.executemany('insert into literal values (?,?,?,?)',[(l,k,v,0) for l,m in values.items() for k,v in m.items() if (l,k) not in blocked])
    d.executemany('insert into literal values (?,?,NULL,1)',sorted(blocked))
    d.executemany('insert into q values (?,?)',qs)
    stmt='''with recursive reach(l,k,c,steps) as (
      select l,k,l,0 from q union all
      select reach.l,k,p,steps+1 from reach join edge on reach.c=edge.l where p is not null
      ), ranked as (
      select reach.l,reach.k,c,v,blocked,steps,
      row_number() over(partition by reach.l,reach.k order by steps) as ix
      from reach join literal on reach.c=literal.l and reach.k=literal.k
      )
      select q.l,q.k,case when v='∅∅∅' then null else v end,c,blocked
      from q left join ranked on q.l=ranked.l and q.k=ranked.k and ix=1 order by q.l,q.k'''
    out={(l,k):(None if locked else [v,c]) for l,k,v,c,locked in d.execute(stmt)}
    seen={}
    for l,k,n in d.execute('''with recursive trail(l,k,c,steps) as (
        select l,k,l,0 from q union all
        select trail.l,trail.k,p,steps+1 from trail join edge on trail.c=edge.l
        where p is not null and not exists(select 1 from literal where literal.l=c and literal.k=trail.k))
        select l,k,c from trail order by l,k,steps'''):
        seen.setdefault((l,k),[]).append(n)
    d.close()
    return out,seen
p,old=process('44'); pp,new=process('46');assert p==pp
qs=[(l,k) for l in p for k in sorted(old['en'])]
a,paths=resolve(p,old,qs); b,_=resolve(p,new,qs)
change=[(l,k) for l,k in qs if old[l].get(k)!=new[l].get(k)]
pivotal=[]
for l,k in qs:
    n0=a[l,k][1];n1=b[l,k][1]
    if n0 is None or n1 is None or a[l,k][0]==b[l,k][0] or b[l,k][0] is None:continue
    if n1 in paths[l,k][:-1] and k not in old[n1] and old[n0].get(k)==new[n0].get(k):
        pivotal.append(dict(query=[l,k],old=a[l,k],current=b[l,k],change=[n1,k]))
expected=dict(keys=len(old['en']),queries=len(qs),max_path=max(map(len,paths.values())),changed=[list(c) for c in change],pivotal=pivotal,
    official_changes=sum(a[q]!=b[q] for q in qs))
assert got['elig']==expected
report=[]
if got['status']=='executed':
    assert qs==[tuple(q) for q in got['cases']]
    assert got['expected44']==[a[q] for q in qs] and got['expected46']==[b[q] for q in qs]
    assert got['withheld']==list(min(tuple(c['change']) for c in pivotal))
    hole={tuple(got['withheld'])}
    withheld,_=resolve(p,new,qs,hole)
    enc=lambda o:json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
    size=lambda o:len(enc(o))+1
    ct=set(change)
    for r in got['rows']:
        do=r['arm'];fault=r['fault']; rows=r['events']; out=r['pred']
        assert len(rows)==len(change) and len(rows)<=64
        available=withheld if fault else b
        for ((q,ack),(l,k)) in zip(rows,change,strict=True):
            assert q=={'query':[l,k]}
            assert ack==({'version':'46','status':'not_available'} if fault and (l,k) in hole else {'version':'46','status':'ok','value':new[l].get(k)})
        affected=[(l,k) for l,k in qs if (a[l,k][1],k) in ct] if do=='winner' else [(l,k) for l,k in qs if {(n,k) for n in paths[l,k]}&ct]
        assert r['affected']==[list(x) for x in affected]
        aset=set(affected)
        assert out==[available[q] if q in aset else a[q] for q in qs]
        agree=[y==b[q] for y,q in zip(out,qs,strict=True)]
        metric=dict(exact=sum(agree),wrong=sum(y is not None and not v for y,v in zip(out,agree)),refuse=out.count(None))
        assert r['score']==metric
        assert r['reply_bytes']==sum(size(z) for _,z in rows)<=8192
        assert r['query_bytes']==sum(size(m) for m,_ in rows)
        report.append(dict(arm=do,fault=fault,score=metric,affected=len(aset),checked=r['checked'],read_count=len(rows),
          witness_changes_wrong=sum(out[qs.index(tuple(v['query']))] not in (None,b[tuple(v['query'])]) for v in pivotal)))
    assert len(report)==5
else:
    assert got['status']=='ineligible-no-pivotal-example' and not pivotal and not got['rows']
print(json.dumps(dict(status='PASS',sha256=hashlib.sha256(raw).hexdigest(),elig=expected,rows=report),indent=2))
