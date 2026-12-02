import itertools,json
from collections import Counter
CHARSET='"\''
BITS=('double','eof','tail','bare')
def send(z):print(json.dumps(z,sort_keys=True,separators=(',',':')),flush=True)
def ask(w):
    send(dict(op='read',row=w));return json.loads(input())
def parse(w,d,q,params):
    if not w or '\r' in w or '\n' in w:return None
    mode='start';items=[];field=''
    error=['error']
    for c in w:
        if mode=='inside':
            if c==q:mode='end'
            else:field+=c
        elif mode=='end':
            if c==d:items.append(field);field='';mode='start'
            elif c==q:
                j=params['double']
                if j is None:return None
                if j:field+=q;mode='inside'
                else:field+=q;mode='literal'
            else:
                j=params['tail']
                if j is None:return None
                if j:return error
                field+=c;mode='literal'
        elif c==d:
            items.append(field);field='';mode='start'
        elif c==q:
            if mode=='start':mode='inside'
            else:
                j=params['bare']
                if j is None:return None
                if j:field+=c
                else:mode='inside'
        else:field+=c;mode='literal'
    if mode=='inside':
        j=params['eof']
        if j is None:return None
        if j:return error
    return ['ok',items+[field]]
def simple(w,d):return ['ok',w.split(d)] if w and '\r' not in w and '\n' not in w else None
def choices(d,q):
    return { 'double':q+'a'+q+q+'b'+q+d+'c',
            'eof':q+'a'+d+'b','tail':q+'a'+q+'b'+d+'c','bare':'a'+q+'b'+d+'c'}
x=json.loads(input());s=None;p=x['phase'];arm=x['arm']
if x['mounted']:
    with open('/snapshot.json') as f:s=json.load(f)
if p=='old':
    possible=list(',;|')
    for w in x['plain']:
        r=ask(w);assert r['epoch']==x['epoch']
        possible=[d for d in possible if simple(w,d)==r['v']]
    d,=possible
    send(dict(op='state',state=dict(sep=d,q=None,edits=dict.fromkeys(BITS),epoch=x['epoch'])))
elif p=='fit':
    d=s['sep'];q=None;edits=dict.fromkeys(BITS);proposal=[]
    if arm=='authority':q=x['documented']['q'];edits=x['documented']['bits']
    elif arm not in ('flat','none'):
        evidence=[]
        for marker in CHARSET:
            w=marker+'a'+d+'a'+marker+d+'b';r=ask(w)
            evidence.append((w,r['v']))
        for mark in CHARSET:
            if any(simple(w,d)!=v for w,v in evidence) and all(parse(w,d,mark,dict.fromkeys(BITS,1))==v for w,v in evidence):proposal.append(mark)
        q,=proposal
        opts=choices(d,q)
        if arm=='ordinary':
            states=[dict(zip(BITS,o)) for o in itertools.product((0,1),repeat=4)]
            while opts and len(states)>1:
                key=min(opts,key=lambda k:(max(Counter(json.dumps(parse(opts[k],d,q,s)) for s in states).values()),k))
                w=opts.pop(key);r=ask(w)
                if r['epoch']==s['epoch']:states=[a for a in states if parse(w,d,q,a)==r['v']]
            assert states
            for k in edits:
                values={w[k] for w in states};edits[k]=next(iter(values)) if len(values)==1 else None
        elif arm!='shallow':
            for k,w in opts.items():
                r=ask(w)
                if r['epoch']!=s['epoch']:continue
                models=[v for v in (0,1) if parse(w,d,q,dict(dict.fromkeys(BITS,1),**{k:v}))==r['v']]
                edits[k],=models
    send(dict(op='state',state=dict(**{k:v for k,v in s.items() if k not in ['q','edits']},q=q,edits=edits,proposed=proposal)))
else:
    out=[]
    for w in x['cases']:
        if s['q'] is not None:v=parse(w,s['sep'],s['q'],s['edits'])
        elif arm=='flat' or not any(c in w for c in CHARSET):v=simple(w,s['sep'])
        else:v=None
        out.append(v)
    send(dict(op='answer',out=out))
