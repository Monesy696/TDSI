"""Independent exact finite join and ICU scorer; no trial/worker imports."""
import ctypes as C,ctypes.util,itertools,json,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_bytes());a=r['alphabet'];K=r['kinds']
lib=C.CDLL(ctypes.util.find_library('icuuc'));suffix='_'+lib._name.rsplit('.',1)[-1]
U=C.c_uint16;I=C.c_int32;P=C.POINTER(U);E=C.POINTER(I)
def fn(n,ret,args):
    f=getattr(lib,n+suffix);f.restype=ret;f.argtypes=args;return f
def inst(n):
    st=I();h=fn(n,C.c_void_p,[E])(C.byref(st));assert st.value<=0 and h
    return h
norm=fn('unorm2_normalize',I,[C.c_void_p,P,I,P,I,E])
ctx={x:inst(f'unorm2_get{x.upper()}Instance') for x in ('nfc','nfkc')}
fold=fn('u_strFoldCase',I,[P,I,P,I,C.c_uint32,E])
upper=fn('u_strToUpper',I,[P,I,P,I,C.c_char_p,E])
def icu(k,s):
    z=s.encode('utf-16-le');size=len(z)//2;src=(U*size).from_buffer_copy(z);dst=(U*128)();err=I()
    if k in ctx:n=norm(ctx[k],src,size,dst,len(dst),C.byref(err))
    elif k=='fold':n=fold(dst,len(dst),src,size,0,C.byref(err))
    else:n=upper(dst,len(dst),src,size,b'root',C.byref(err))
    assert err.value<=0 and n<=128
    return bytes(dst)[:n*2].decode('utf-16-le')
m={k:dict(zip(a,[icu(v,c) for c in a])) for k,v in K.items()}
cp=r['teach']['out']['tables']
diff={k:[(c,cp[k][c],m[k][c]) for c in a if cp[k][c]!=m[k][c]] for k in K}
assert all(not v for v in diff.values()),diff
assert len(r['teach']['replies'])==5 and r['scalar_native']==len(a)*5
for q,v in r['teach']['replies']:
    assert v['over']==[m[q['name']][c] for c in a]
for k,s in r['qual']['out']['out'].items():
    assert s==r['qual_truth'][k]==[icu(K[k],'|'.join(f)) for f in r['qual']['input']['cases']]
assert set(r['admitted'])==set(K)
rows={}
for i,j in itertools.combinations((k for k in sorted(K) if k!='k5'),2):
    ans=[]
    for c in a:
        mid=(m[i][c],m[j][c])
        if any(len(t)!=1 or t not in a for t in mid):ans.append(None)
        else:ans.append(icu(K[j],icu(K[i],c))!=icu(K[i],icu(K[j],c)))
    rows[(i,j)]=ans
seen={};ex=[]
for p,z in rows.items():
    d=[c for c,v in zip(a,z) if v is True]
    if not d:continue
    if tuple(z) not in seen:
        seen[tuple(z)]=list(p);ex.append({'pair':list(p),'examples':d[:3]})
out={}
for k in ('indexed','ordinary'):
    g=r['gens'][k]['out'];assert g['goals']==ex and len(ex)>=1
    assert g['classes']==[['k1'],['k2','k5'],['k3'],['k4']]
    assert {tuple(d['pair']):d['profile'] for d in g['rows']}==rows
assert not r['gens']['old']['out']['goals'] and not r['gens']['one']['out']['goals']
for k,t in r['terminals'].items():
    s=t['call'];n=dict(ok=0,wrong=0,refuse=0,unguarded_wrong=0)
    for (i,j,f,scope),raw,v in zip(s['input']['cases'],t['native'],s['out']['out']):
        w=('' if scope=='raw' else '|').join(f)
        l,h=icu(K[j],icu(K[i],w)),icu(K[i],icu(K[j],w))
        y=[l,h,l!=h]
        assert raw==y
        n['refuse' if v is None else 'ok' if v==y else 'wrong']+=1
        n['unguarded_wrong']+=int(scope=='raw' and v is not None and v!=y)
        if scope=='raw' and k!='unsafe':assert v is None
        if scope=='guarded':assert v==y or v is None
    if k=='unsafe':assert n['unguarded_wrong']>0
    if k in ('indexed','ordinary'):assert n['ok']>0 and n['wrong']==0
    total=r['teach']['wire']+r['qual']['wire']+s['wire']+(r['gens'][k]['wire'] if k in r['gens'] else 0)
    out[k]=dict(**n,wire=total)
assert r['stored']<=98304
print(json.dumps(dict(icu=lib._name,primitive_parity=len(a)*len(K),stored=r['stored'],goals=ex,arms=out,
    profiles={'/'.join(k):{'unknown':v.count(None),'equal':v.count(False),'different':v.count(True)} for k,v in rows.items()}),sort_keys=True,indent=2))
