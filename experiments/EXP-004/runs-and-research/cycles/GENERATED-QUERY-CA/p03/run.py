import json,shutil,sys,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'p02'))
from run import h,source_old,step,key
import run as previous
import types
A={13,37,67,193,262,328,352,388}
B={41,44,104,131,134,194,296,386}
WORLDS={'stable':(0,0),'merged':(1,1),'split_left':(1,0),'split_right':(0,1),'restricted':(0,1)}
ARMS=('quotient','ordinary','fixed')
def oracle(x,w):
    k=key(x)
    v=int(k in (3,6,11,12))
    return v^(WORLDS[w][0] if x in A else WORLDS[w][1] if x in B else 0)
def terminal(prior,program,w,seen):
    old_wrong=sum(prior[key(x)]!=oracle(x,'stable') for x in range(512))
    if program is None:return dict(outcome='refuse',old_wrong=old_wrong,wrong_local=None,wrong_steps=None,terminal_old_calls=0)
    calls=0
    def pred(x):
        nonlocal calls
        calls+=1
        return prior[key(x)]^(program[0] if x in A else program[1] if x in B else 0)
    wrong=[x for x in range(512) if x not in seen and pred(x)!=oracle(x,w)]
    steps=[]
    for i,t in enumerate((56,84,112,140,168,196,224,252)):
        a=b=[int(bytes.fromhex(h(f'GQCA-03/{i}/{j}'.encode()))[0]<t) for j in range(49)]
        for _ in range(2):
            a=step(a,pred)
            b=step(b,lambda x:oracle(x,w))
            steps.append(sum(u!=v for u,v in zip(a,b)))
    return dict(outcome='wrong' if old_wrong or wrong or any(steps) else 'pass',
                old_wrong=old_wrong,wrong_local=wrong,wrong_steps=steps,terminal_old_calls=calls)
def run(iso,prior,snapshot):
    rows=[]
    for arm in ARMS:
        spent=0
        for w in WORLDS:
            sent={'mode':arm,'corners_only':w=='restricted'}
            seen=set();trace=[];commit=None
            def handle(msg):
                nonlocal spent,commit
                assert commit is None
                if msg['op']=='probe':
                    assert set(msg)=={'op','x'}
                    x=msg['x']
                    ok=type(x)is int and 0<=x<512 and x not in seen and len(seen)<2 and spent<10 and (not sent['corners_only'] or (x&325).bit_count()>=2)
                    if ok:
                        seen.add(x);spent+=1
                    reply={'ok':ok,'bit':oracle(x,w) if ok else None}
                    trace.append([msg,reply,spent])
                    return reply
                assert msg['op']=='commit'
                commit=msg
                trace.append([msg,None,spent])
            iso.child(sent,handle,snapshot)
            assert commit is not None
            v=commit['program']
            assert v is None or len(v)==2 and all(type(i)is int and i in (0,1) for i in v)
            rows.append(dict(arm=arm,world=w,request=sent,spent=len(seen),trace=trace,result=terminal(prior,v,w,seen)))
    return {'prior':prior,'rows':rows}
if __name__=='__main__':
    sys.path.insert(0,str(previous.GATE))
    iso=types.ModuleType('gqca3_iso')
    iso.__file__=str(previous.GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as td:
        iso.HERE=Path(td)
        shutil.copyfile(P/'learner.py',iso.HERE/'learner.py')
        prior=source_old()
        snapshot=iso.HERE/'prior.json'
        snapshot.write_text(json.dumps({'program':prior}))
        print(json.dumps(run(iso,prior,snapshot),sort_keys=True,separators=(',',':')))
