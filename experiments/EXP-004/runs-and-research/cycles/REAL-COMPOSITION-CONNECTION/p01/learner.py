import datetime,json
def println(obj):
    print(json.dumps(obj,sort_keys=True,separators=(',',':')),flush=True)
def weekday(d):
    return datetime.date.fromisoformat(d).weekday()
def cls(d):
    return 0 if weekday(d)<5 else weekday(d)
request=json.loads(input()); mode=request['arm']
if request['phase']=='learn':
    anchors={}
    for d in request['legal']:
        println({'op':'query','date':d})
        r=json.loads(input())
        assert r['ok'] and type(r['tokens']) is list and all(type(k)is str for k in r['tokens'])
        anchors[d]=r['tokens']
    if mode=='exact_date':
        model=anchors
    elif mode=='ordinary':
        model={str(i):next(val for d,val in anchors.items() if cls(d)==(0 if i<5 else i))
               for i in range(7)}
    else:
        model={str(cls(d)):v for d,v in anchors.items()}
    println({'op':'commit','stored':{'feed':request['feed'],'arm':mode,'model':model}})
else:
    old=json.load(open('/snapshot.json'))
    assert request['phase']=='apply'
    values=[]
    for date,flag in request['days']:
        bad_scope=not (old['feed']==request['feed'] and old['arm']==mode)
        k=date if mode=='exact_date' else str(weekday(date) if mode=='ordinary' else cls(date))
        refuse=bad_scope or (flag and mode!='unguarded')
        v=None if refuse else old['model'].get(k)
        values.append([date,v])
    println({'op':'predict','values':values})
