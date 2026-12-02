import datetime,json
def println(x):
    print(json.dumps(x,sort_keys=True,separators=(',',':')),flush=True)
r=json.loads(input())
old=json.load(open('/snapshot.json'))
arm=r['arm']
daykey=lambda d: datetime.date.fromisoformat(d).weekday()
def ref(d):
    w=daykey(d)
    return old['model'].get(str(w if w>=5 else 0))
packet=None
if arm not in ('blind','dated'):
    println({'op':'read','range':r['range']})
    packet=json.loads(input())
    if packet.get('scope')!=r['scope'] or packet.get('range')!=r['range'] or not packet.get('ok'):
        packet=None
choices=[]
for day in r['dates']:
    x=None
    if arm=='blind':
        x=['ref',day] if ref(day) is not None else None
    elif packet is not None:
        weekday=daykey(day)
        valid={}
        for token,lo,hi,mask in packet['regular']:
            if lo<=day<=hi and mask[weekday]:
                valid[token]=True
        for token,date,value in packet['exceptions']:
            if date==day:valid[token]=(value==1)
        ids=sorted(t for t,v in valid.items() if v)
        if arm=='ref' and ref(day)==ids:
            x=['ref',day]
        else:
            x=['literal',ids]
    choices.append([day,x])
println({'op':'commit','choices':choices})
