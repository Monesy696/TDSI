import codecs, importlib.util, sys, tempfile
from pathlib import Path

P=Path(__file__).resolve().parent
R=P.parents[2]
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj)
    return obj
old=module('proof',R/'cycles/PHYSICAL-COST-PROOF-BOUNDED-CONFORMANCE/p01/trial.py')
G=R/'W00'/'gate'
sys.path.insert(0,str(G))
gate=module('gate',G/'run.py')
worker=P/'worker.py'
A="ADQ";limit=728
def receipt(w,held=False):
    mapping=dict(zip(A,(0x79,0xf3,0x82) if held else (0x41,0xf1,0x80)))
    raw=bytes(mapping[s] for s in w)
    decoder=codecs.getincrementaldecoder('utf-8')(errors='strict')
    chunks=[raw[:1],raw[1:4],raw[4:]] if held else [raw]
    rows=[]
    for x,final in [(x,False) for x in chunks]+[(b'',True)]:
        try: rows.append([x.hex(),final,decoder.decode(x,final=final),None])
        except UnicodeDecodeError as e: rows.append([x.hex(),final,None,[e.start,e.end,e.reason]])
    lab='E' if any(r[3] for r in rows[:-1]) else ('P' if rows[-1][3] else 'O')
    return rows,lab
def standard(w):
    need=0
    for a in w:
        if need:
            if a!='Q': return 'E'
            need-=1
        elif a=='D': need=3
        elif a=='Q': return 'E'
    return 'P' if need else 'O'
def run():
    model=old.model(); assert sys.version_info[:3]==(3,12,14)
    image=Path(sys.executable).resolve().read_bytes()
    assert old.sha(image)==old.BIN and old.csv.field_size_limit()>=9
    _,_,suite=old.certificate_suite(model,6)
    newterm=old.words(6,6); oldterm=old.words(7,7)
    visit=old.words(0,4)
    arms={}
    for name,checks,policy,horizon in [
        ('full-then-attempt',old.words(0,5),'suffix',13),
        ('W-only-save',suite,'none',13),
        ('W-suffix-h5',suite,'suffix',5),
        ('W-suffix-h13',suite,'suffix',13),
        ('W-prefix-h5',suite,'prefix',5),
        ('W-prefix-h13',suite,'prefix',13),
        ('W-known-standard',suite,'source',13),
    ]:
        L=gate.Ledger(limit)
        oldlog=[]
        for w in checks:
            assert L.charge('old','recheck',2,limit)
            raw=old.read_pair(w,'a')
            oldlog.append([w,raw,old.value(raw),old.pred(model,w)])
        retained=all(o==p for _,_,o,p in oldlog)
        known={};ipc=[]
        def get(w):
            if w not in known:
                if not L.charge('new','codec-native',2,limit): return None
                known[w]=receipt(w)
            return known[w][1]
        result=[]
        def handler(msg):
            op=msg['op']; reply=None
            if op in ('member','conform') and policy=='none': reply={'deny':'only-save'}
            elif op=='blocked-depth':
                assert len(msg['word'])>horizon and set(msg['word'])<=set(A)
                reply={'deny':'derived-horizon'}
            elif op=='member':
                w=msg['word']
                assert retained and len(w)<=horizon and set(w)<=set(A)
                v=get(w);reply={'deny':'native-budget'} if v is None else {'value':v}
            elif op=='conform':
                assert retained;h=msg['graph'];reply={'witness':None}
                for w in visit:
                    v=get(w)
                    if v is None:reply={'deny':'native-budget'};break
                    if old.pred(h,w)!=v:reply={'witness':w};break
            else:
                assert op=='state' and not result;result.append(msg['state'])
            ipc.append([msg,reply])
            return reply
        term_new=[];fit_input=None;end_input=None
        if policy=='source':
            result.append(dict(graph=None,reason='authored-standard',warm=False))
            term_new=[standard(w) for w in newterm]+[None,None]
        else:
            fit_input=dict(phase='fit',alphabet=list(A),mode=policy if policy!='none' else 'suffix',warm=False,horizon=horizon)
            gate.child(fit_input,handler)
            snapshot=gate.HERE/'snapshot.json';snapshot.write_bytes(gate.encoded(result[0]))
            assert snapshot.stat().st_size<=16384
            end_input=dict(phase='eval',alphabet=list(A),tests=newterm+['Z','AAAAAAAD'])
            gate.child(end_input,lambda r:term_new.extend(r['values']),snapshot)
        assert len(term_new)==len(newterm)+2 and term_new[-2:]==[None,None]
        assert len(oldlog)*2+len(known)*2==L.spent
        arms[name]=dict(policy=policy,horizon=horizon,old=oldlog,retained=retained,events=L.events,
            acquired=known,state=result[0],ipc=ipc,fit_input=fit_input,end_input=end_input,
            old_pred=[old.pred(model,w) if retained else None for w in oldterm],new_pred=term_new)
    return dict(arms=arms,model=model,limit=limit,prior_corpus=old.PRIOR,source=old.SOURCE,binary=old.BIN,
        old_truth=[[w,old.read_pair(w,'z')] for w in oldterm],
        new_truth=[[w,*receipt(w,held=True)] for w in newterm])
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:
        gate.HERE=Path(t);(gate.HERE/'learner.py').write_bytes(worker.read_bytes())
        print(gate.encoded(run()).decode())
