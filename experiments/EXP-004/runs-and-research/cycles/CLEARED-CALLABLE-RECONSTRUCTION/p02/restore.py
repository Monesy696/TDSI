if r['phase']=='fit':
    x=json.load(open('/snapshot.json'))
    arc=x.pop('anchor')
    scope=r['scope']
    count=arc['count'] if arc and arc['scope']==scope else None
    first=ask('order')['first_turn']
    if mode=='cold_two':
        count=ask('count')['turns']
    if mode in ('ordinary','cold','cold_two'):
        options=[(k,i) for k in range(2,6) for i in (False,True)
                 if (count is None or k==count) and first==i]
    else:
        options=[(count,first)] if count in range(2,6) else []
    if len(options)==1:
        k,i=options[0]; x['direction']['around right']=[int(i),int(not i)]*k
    println(dict(op='commit',program=x,options=options))
elif r['phase']=='check':
    x=json.load(open('/snapshot.json'));work=[0]
    println(dict(op='predictions',out=[evalq(q,x,work) for q in r['items']],calls=work[0]))
