import json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
def roles(d):
    ns=d['dialect'].removesuffix('/schema')+'/vocab/'
    names={'core','applicator','validation'}
    voc=d['vocabulary']
    if voc.get(ns+'core') is not True or any(req is True and k not in {ns+n for n in names} for k,req in voc.items()):return None
    return ['applicator' in [k.removeprefix(ns) for k in voc],'validation' in [k.removeprefix(ns) for k in voc]]
def val(schema,x,app,validation):
    if type(schema) is bool:return schema
    assert not (set(schema)-{'properties','type','minimum','$schema'})
    numeric=type(x) in (int,float)
    if validation:
        if 'type' in schema and not (schema['type']=='number' and numeric):return False
        if 'minimum' in schema and numeric and x<schema['minimum']:return False
    if app and isinstance(x,dict):
        return all(k not in x or val(s,x[k],app,validation) for k,s in schema.get('properties',{}).items())
    return True
if r['phase']=='fit':
    m=json.load(open('/snapshot.json'));arm=r['arm']
    entries={} if r['identity']!=r['expected'] or arm=='no_reinvest' else r['data']
    opt={k:roles(v) for k,v in entries.items()} if arm=='typed' else entries
    send(dict(op='commit',model=dict(prior=m,arm=arm,entries=opt)))
else:
    p=json.load(open('/snapshot.json'));arm=p['arm'];new={}
    for c in r['cases']:
        ident=c['schema']['$schema'];m=p['entries'].get(ident)
        if arm=='ordinary' and m is not None:m=roles(m)
        if arm=='unsafe' and not c.get('control'):m=[True,True]
        new[c['id']]=[None if m is None else val(c['schema'],v,*m) for v in c['data']]
    old={}
    for k,v in p['prior'].items():
        old[k]=[type(a) is list and (v['mode']=='legacy' or len(a)<=2) for a in r['old']]
    send(dict(op='results',new=new,old=old))
