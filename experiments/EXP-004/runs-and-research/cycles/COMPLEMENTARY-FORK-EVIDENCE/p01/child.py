import hashlib,json
r=json.loads(input())
def e(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def send(x):print(e(x).decode(),flush=True)
send(dict(op='query',slot=r['slot']))
p=json.loads(input())
assert p['slot']==r['slot']
a,b=p['interval']
first=p['start'];edge=p['edge']
assert type(first)==int and (edge is None or a<edge[0]<b and type(edge[1])==int)
parts=[[a,b,first]] if edge is None else [[a,edge[0],first],[edge[0],b,edge[1]]]
send(dict(op='commit',node={'scope':p['scope'],'id':hashlib.sha256(e(p)).hexdigest(),'parts':parts,'slot':p['slot']}))
