import base64,collections,importlib.util,json,lzma,sys,tempfile,types
from pathlib import Path
from zoneinfo import ZoneInfo
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('w10_fork',P.parent/'p01'/'run.py')
infra=importlib.util.module_from_spec(spec);spec.loader.exec_module(infra)
e,h=infra.e,infra.h
TASKS={'difference':[[1,[['N',1],['X',-1]]],[-1,[['J',1],['X',-1]]]],
       'sum':[[1,[['N',1],['X',-1]]],[1,[['J',1],['X',-1]]]],
       'mixed':[[1,[['N',1],['X',-1]]],[-1,[['J',1],['O',-1]]]],
       'new_york':[[1,[['N',1]]]]}
ARMS=('typed','exact','ancestor','unsafe')
def plan(expr,arm,nodes):
    leaves=[(k,s*c) for s,branch in expr for k,c in branch]
    if arm=='ancestor':return leaves
    if arm=='exact':
        the=dict.fromkeys(nodes,0)
        for k in the:the[k]=sum(s*sum(c*int(t==k) for t,c in branch) for s,branch in expr)
    else:
        coeff=collections.defaultdict(int); first={}
        for k,c in leaves:
            key=nodes[k]['scope'][1] if arm=='unsafe' else nodes[k]['id']
            first.setdefault(key,k); coeff[key]+=c
        the={first[k]:n for k,n in coeff.items()}
    return sorted((k,c) for k,c in the.items() if c)
def prior():
    raw=lzma.decompress(base64.b64decode((P.parent/'p01/results/primary.json.xz.b64').read_bytes()))
    assert h(raw)=='bd8bee3d9e02f4e85acb7bb96680e8a141e1687cde091a3892af753869cd2cd5'
    x=json.loads(raw); rr=x['arms']['fork']
    nodes={k:rr[i]['envelope']['node'] for k,i in [('N',0),('O',2),('X',3)]}
    assert nodes['N']['id']==rr[3]['active']['right'] and nodes['X']['id']==rr[3]['active']['left']
    assert rr[3]['source_total']==516
    return nodes,x['probes']
def run(iso,d,source,export):
    zroot=d/'compiled';zroot.mkdir();infra.compile_zones(source,zroot)
    nodes,probes=prior()
    jp=zroot/'2025b/zones/Asia/Tokyo'
    with jp.open('rb') as f:z=ZoneInfo.from_file(f)
    ev=[(t,x,y) for t,x,y in infra.zedges(jp,1978) if infra.LO<t<infra.HI]
    assert len(ev)<=1
    packet=dict(slot='tokyo',scope=['2025b','Asia/Tokyo',infra.LO,infra.HI],interval=[infra.LO,infra.HI],
                start=infra.yoff(z,infra.LO),edge=[ev[0][0],ev[0][2]] if ev else None)
    req=dict(op='query',slot='tokyo')
    cost=infra.bytes_of(req)+infra.bytes_of(packet);assert cost<=768
    (d/'learner.py').write_bytes((P.parent/'p01/child.py').read_bytes())
    local=[]
    def teach(m):
        if m==req and not local:return packet
        assert m['op']=='commit' and not local
        local.append(m['node'])
    iso.child(dict(slot='tokyo'),teach)
    assert len(local)==1 and local[0]['id']==h(e(packet))
    nodes['J']=local[0]
    if export:
        export.mkdir()
        for k,n in nodes.items():
            v,zone,_,_=n['scope'];(export/k).write_bytes((zroot/v/'zones'/zone).read_bytes())
    (d/'learner.py').write_bytes((P/'evaluate.py').read_bytes())
    rows={}
    for a in ARMS:
        pl={k:plan(x,a,nodes) for k,x in TASKS.items()}
        kept=dict(nodes);tomb=set(); xnode=nodes['X']; results=[]
        for phase in ('all','revoked','alias'):
            event=None
            if phase=='revoked':
                tomb.add(kept.pop('X')['id']); event={'op':'revoke','id':xnode['id']}
            elif phase=='alias':
                event={'op':'deliver','delivery_id':'new_number_same_origin','node':xnode}
                assert event['node']['id'] in tomb
            snapshot=d/'active.json';snapshot.write_bytes(e(kept))
            response=[]
            iso.child(dict(plans=pl,probes=probes),lambda x:response.append(x),snapshot)
            assert len(response)==1 and response[0]['readable']==sorted(kept)
            results.append(dict(phase=phase,event=event,event_bytes=0 if event is None else infra.bytes_of(event),
                                retained_bytes=snapshot.stat().st_size,hash=h(snapshot.read_bytes()),**response[0]))
        rows[a]=dict(plans=pl,results=results)
    return dict(probes=probes,prior_source_bytes=516,new_source=dict(request=req,response=packet,bytes=cost),nodes=nodes,expressions=TASKS,arms=rows)
if __name__=='__main__':
    sys.path.insert(0,str(infra.G));iso=types.ModuleType('w10diamond');iso.__file__=str(infra.G/'run.py')
    exec(compile(Path(iso.__file__).read_text(),iso.__file__,'exec'),iso.__dict__)
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);iso.HERE=d
        print(e(run(iso,d,Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else None)).decode())
