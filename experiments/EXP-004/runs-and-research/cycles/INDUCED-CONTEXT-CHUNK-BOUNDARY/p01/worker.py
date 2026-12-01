import json
def send(z):print(json.dumps(z,sort_keys=True,separators=(',',':')),flush=True)
x=json.loads(input())
with open('/snapshot.json') as f:s=json.load(f)
T=s['tables'];phase=x['phase'];arm=x['arm']
def fold(z):
    try:return ''.join(T['k2'][c] for c in z)
    except KeyError:return None
def seq(t,b,z):
    a=T[t].get(z)
    return None if a is None or len(a)!=1 else T[b].get(a)
if phase=='fit':
    edges=[];decisions=[]
    if arm!='none':
        if arm=='fixed': seeds=x['alphabet'][:3]
        else: seeds=next(g['examples'] for g in s['proposals'] if g['pair']==['k2','k3'])[:3]
        for q in list(seeds)+[x['control']]:
            send(dict(op='nfd',arg=q))
            p=json.loads(input());a=p['decomp'];why='yes'
            if p['epoch']!=s['epoch']:why='stale'
            elif len(a)!=2:why='not-pair'
            elif arm!='blind' and T['k1'].get(q)!=q:why='not-fixed-point'
            if why=='yes':edges.append([a,q])
            decisions.append([q,why])
    state=dict(epoch=s['epoch'],edges=edges,decisions=decisions)
    send(dict(op='model',state=state))
elif phase=='terminal':
    z=s['model'];idx={}
    valid=z['epoch']==x['epoch']
    pairs={a:b for a,b in z['edges']} if valid else {}
    for a,b in pairs.items():idx.setdefault(a[0],{})[a[1]]=b
    def canon(a):
        if len(a)==1:return T['k1'].get(a)
        if len(a)!=2:return None
        if arm=='ordinary':return pairs.get(a)
        return idx.get(a[0],{}).get(a[1])
    def compat(a):
        c=canon(a);return T['k3'].get(c)
    result=[]
    for row in x['cases']:
        cols=row['f'];shape=row['type']
        if shape=='old':
            i,j=row['pair'];ys=[seq(i,j,c) for c in cols];zs=[seq(j,i,c) for c in cols]
            if None in ys+zs:prediction=None
            else:
                l,h='|'.join(ys),'|'.join(zs);prediction=[l,h,l!=h]
        else:
            can=[canon(c) for c in cols]
            if None in can:prediction=None
            elif shape=='exclude':prediction=['|'.join(can)]
            else:
                fa=[fold(c) for c in cols];ca=[compat(c) for c in cols]
                ls=[compat(q) if q is not None else None for q in fa]
                rs=[fold(q) if q is not None else None for q in ca]
                if None in ls+rs:prediction=None
                else:
                    l,h='|'.join(ls),'|'.join(rs);prediction=['|'.join(can),l,h,l!=h]
        result.append(prediction)
    send(dict(op='out',values=result))
