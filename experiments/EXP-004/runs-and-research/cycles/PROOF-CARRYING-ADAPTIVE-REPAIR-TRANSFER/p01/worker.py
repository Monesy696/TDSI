import json
r=json.loads(input())
def send(x):print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
mode=r['mode'];phase=r['phase']
p={'version':None,'rules':{}} if phase=='fit' else json.load(open('/snapshot.json'))
if p['version']!=r['version'] and mode not in ('stale','blind-old'):
    keys=r['affected'] if p['version'] is not None and mode!='refresh' else None
    send(dict(op='metadata',targets=keys));resp=json.loads(input())
    if resp['version']==r['version']:
        p['rules'].update(resp['rules']);p['version']=r['version']
if p['version']!=r['version'] and mode!='blind-old':
    send(dict(op='out',new=p,plan=None));raise SystemExit
graph=p['rules'];m=r['mtime'].copy();seen=set();out=[]
def visit(x):
    if x in seen:return
    seen.add(x)
    if x not in graph:
        assert m[x] is not None;return
    normal,after=graph[x]
    for k in normal+after:visit(k)
    effective=normal+after if mode=='flat' else normal
    if m[x] is None or any(m[k]>m[x] for k in effective):
        m[x]=r['stamp'];out.append(x)
for k in r['goals']:visit(k)
send(dict(op='out',new=p,plan=out))
