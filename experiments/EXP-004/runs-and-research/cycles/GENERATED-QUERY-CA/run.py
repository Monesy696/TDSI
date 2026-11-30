import json,hashlib,types,sys,tempfile,shutil
from pathlib import Path

HERE=Path(__file__).resolve().parent
GATE=HERE.parents[1]/'W00'/'gate'
CASES=[
    ('life','life',(6,),9),
    ('highlife','highlife',(6,),9),
    ('scope','highlife',(6,),5),
    ('two_holes','highlife',(5,6),9),
    ('non_totalistic','directional',(6,),9)
]
ARMS=('abstract','ordinary','fixed','none')
NEIGH=(0,1,2,3,5,6,7,8)
BOARDS=[(i,threshold) for i,threshold in enumerate((48,96,128,160,192,208,224,240))]
M=7

def label(rule,mask):
    # Simulator reads the authoritatively specified B/S sets, not fitted program.
    bits=[(mask>>i)&1 for i in range(9)]
    c=bits[4]
    n=sum(bits[i] for i in NEIGH)
    if c:
        return int(n in (2,3))
    if rule == 'directional' and mask==40:
        return 1
    return int(n==3 or (rule!='life' and n==6))

def observations(rule,omit):
    masks=[(c<<4) | sum(1<<i for i in NEIGH[:n])
           for c in range(2) for n in range(9) if 9*c+n not in omit]
    if rule=='directional':
        masks.append(40)
    return [(x,label(rule,x)) for x in masks]

def step(board,predict):
    return [predict(sum(board[((r+i)%M)*M+((c+j)%M)] << ((i+1)*3+j+1)
                    for i in (-1,0,1) for j in (-1,0,1)))
            for r in range(M) for c in range(M)]

def scores(rule,program,exclude):
    if program is None:
        return {'outcome':'refuse','wrong_local':None,'wrong_boards':None,'board_hashes':[]}
    def predict(mask):
        c=mask>>4&1
        return program[9*c+mask.bit_count()-c]
    wrong = sum(predict(x)!=label(rule,x) for x in range(512) if x not in exclude)
    boards=[]
    for i,threshold in BOARDS:
        seed=[int(hashlib.sha256(f'GQCA-01/{i}/{j}'.encode()).digest()[0]<threshold)
              for j in range(M*M)]
        actual, expected=seed,seed
        hashes=[]
        for _ in range(2):
            actual=step(actual,predict)
            expected=step(expected,lambda x:label(rule,x))
            hashes.append([hashlib.sha256(bytes(actual)).hexdigest(),actual==expected])
        boards.append(hashes)
    wb=sum(not all(pair[1] for pair in board) for board in boards)
    return {'outcome':'wrong' if wrong or wb else 'pass','wrong_local':wrong,
            'wrong_boards':wb,'board_hashes':boards}

def run(iso):
    rows=[]
    for arm in ARMS:
        spent=0
        for case,rule,omit,maxpop in CASES:
            obs=observations(rule,omit)
            trace=[]
            before=spent
            commit=None
            def handle(msg):
                nonlocal spent,commit
                if commit is not None:
                    raise ValueError('post-commit action')
                if msg.get('op')=='query' and set(msg)=={'op','mask'}:
                    p=msg['mask']
                    ok=type(p) is int and 0<=p<512 and p.bit_count()<=maxpop and spent==before and spent<5
                    r={'ok':ok,'label':label(rule,p) if ok else None}
                    spent+=int(ok)
                    trace.append({'message':msg,'reply':r,'spent':spent})
                    return r
                if msg.get('op')=='commit' and set(msg)=={'op','inspected','known','reason','program'}:
                    p=msg['program']
                    if p is not None and not (type(p)is list and len(p)==18 and all(type(v)is int and v in (0,1) for v in p)):
                        raise ValueError('invalid program')
                    commit=msg
                    trace.append({'message':msg,'reply':None,'spent':spent})
                    return None
                raise ValueError('forbidden operation')
            request={'mode':arm,'observations':obs,'maxpop':maxpop,'fixed':[0,7,48]}
            iso.child(request,handle)
            if commit is None:
                raise ValueError('missing commitment')
            exclusion={x for x,_ in obs}
            exclusion.update(e['message']['mask'] for e in trace if e['reply'] and e['reply']['ok'])
            rows.append({'case':case,'request':request,'transcript':trace,'spent':spent-before,
                         'unseen_centers':512-len(exclusion),
                         'result':scores(rule,commit['program'],exclusion)})
    return rows

if __name__=='__main__':
    sys.path.insert(0,str(GATE))
    iso=types.ModuleType('gqca_iso')
    iso.__file__=str(GATE/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d)
        shutil.copyfile(HERE/'learner.py',iso.HERE/'learner.py')
        print(json.dumps(run(iso),sort_keys=True,separators=(',',':')))
