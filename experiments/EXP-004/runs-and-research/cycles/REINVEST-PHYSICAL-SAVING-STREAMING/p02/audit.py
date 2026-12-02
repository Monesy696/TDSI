import codecs,csv,itertools,json,sys
from pathlib import Path

d=json.loads(Path(sys.argv[1]).read_text())
def js(x): return len(json.dumps(x,sort_keys=True,separators=(',',':')).encode())+1
def inputs(k): return map(''.join,itertools.product('ADQ',repeat=k))
def get(csvrow):
    x,y=csvrow
    return 'E' if x=='E' or y=='E' else y-x
def csvpair(w,letter):
    text=''.join(dict(A=letter,D=',',Q='"')[c] for c in w)
    out=[]
    for s in [text,text+',']:
        try:
            rows=list(csv.reader([s],strict=True));assert len(rows)==1;out.append(len(rows[0]))
        except csv.Error:out.append('E')
    return out
def run_codec(w,new):
    symbols=dict(zip('ADQ',(121,243,130) if new else (65,241,128)))
    payload=bytes(map(symbols.get,w))
    decoder=codecs.getincrementaldecoder('utf_8')('strict')
    chunks=[payload[:2],payload[2:3],payload[3:5],payload[5:]] if new else [payload]
    receipts=[]
    for i,x in enumerate(chunks+[b'']):
        flag=i==len(chunks)
        try: receipts.append([x.hex(),flag,decoder.decode(x,flag),None])
        except UnicodeDecodeError as e: receipts.append([x.hex(),flag,None,[e.start,e.end,e.reason]])
    any_error=any(r[-1] is not None for r in receipts[:-1])
    return receipts,'E' if any_error else 'P' if receipts[-1][-1] else 'O'
def go(g,w):
    j=0
    for k in w: j=g['trans'][j][k]
    return g['out'][j]
def classify(pred,truth):
    assert len(pred)==len(truth)
    return [sum(x==y for x,y in zip(pred,truth)),sum(x is not None and x!=y for x,y in zip(pred,truth)),pred.count(None)]
olds=list(inputs(7));new=list(inputs(6))
oz={w:csvpair(w,'z') for w in olds}
assert d['old_truth']==[[w,v] for w,v in oz.items()]
ny={w:run_codec(w,True)[1] for w in new}
assert [(w,y) for w,raw,y in d['new_truth']]==list(ny.items())
result={}
for name,a in d['arms'].items():
    acq=a['acquired']; cap=d['limit']; spent=0
    counts={'old':0,'new':0};denied=0
    for event in a['events']:
        allowed=spent+2<=cap; spent+=2 if allowed else 0
        assert event['requested']==2 and event['charged']==(2 if allowed else 0)
        assert event['allowed']==allowed and event['after']==spent
        if allowed: counts[event['task']]+=1
        else:denied+=1
    assert counts['old']==len(a['old']) and counts['new']==len(acq) and a['retained']
    for w,p,y,expected in a['old']:
        assert p==csvpair(w,'a') and y==get(p)==expected==go(d['model'],w)
    for w,(raw,y) in acq.items(): assert (raw,y)==run_codec(w,False)
    over=[]
    for request,response in a['ipc']:
        if request['op']=='blocked-depth':
            assert response=={'deny':'derived-horizon'} and len(request['word'])>a['horizon']
            assert request['word'] not in acq
            over.append(request['word'])
        if request['op']=='conform' and 'witness' in response:
            assert set(response)=={'witness'}
            for w in itertools.chain.from_iterable(inputs(k) for k in range(5)):
                assert w in acq
                if go(request['graph'],w)!=acq[w][1]:
                    assert response['witness']==w;break
            else: assert response['witness'] is None
        if request['op']=='member' and 'value' in response:
            assert response['value']==acq[request['word']][1]
    assert a['new_pred'][-2:]==[None,None]
    assert all(len(k)<=a['horizon'] for k in acq)
    for w,h,p in d['new_truth']:
        assert len(h)==4 and h[-1][:2]==['',True]
        assert p==('E' if any(row[-1] is not None for row in h[:-1]) else 'P' if h[-1][-1] else 'O')
    g=a['state']['graph']
    if g:
        assert a['new_pred'][:-2]==[go(g,w) for w in new]
    assert a['old_pred']==[go(d['model'],w) for w in olds]
    old=classify(a['old_pred'],list(map(get,oz.values())))
    new_score=classify(a['new_pred'][:-2],list(ny.values()))
    new_unseen=classify([p for p,w in zip(a['new_pred'],new) if w not in acq],[y for w,y in ny.items() if w not in acq])
    wire=sum(js(req)+(js(res) if res is not None else 0) for req,res in a['ipc'])
    if a['fit_input'] is not None:
        wire+=js(a['fit_input'])+js(a['end_input'])+js(dict(op='prediction',values=a['new_pred']))
    result[name]=dict(old=old,new=new_score,unseen_new_shapes=new_unseen,state_count=len(g['out']) if g else None,
        dev_old_native=2*counts['old'],dev_new_native=2*counts['new'],native_spent=spent,remaining=cap-spent,
        denied_budget=denied,fit_reason=a['state']['reason'],ipc_bytes=wire,
        overlap_shapes=len(set(new)&set(acq)),net_growth=int(old==[2187,0,0] and new_score==[729,0,0]),
        max_paid_word=max(map(len,acq),default=0),blocked_depth=over,horizon=a['horizon'])
assert result['full-then-attempt']['denied_budget']==1
assert result['W-only-save']['fit_reason']=='only-save'
print(json.dumps(dict(arms=result,independent=list(sys.version_info[:3]),
    main_terminal_native_calls=2*len(olds)+4*len(new),audit_terminal_native_calls=2*len(olds)+5*len(new)),sort_keys=True,indent=2))
