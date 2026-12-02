import collections,json,sqlite3
r=json.loads(input())
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def send(x):print(enc(x),flush=True)
def query(table):
    send(dict(op='describe',table=table))
    obj=json.loads(input())
    return obj['edges'] if obj['version']==r['version'] else []
def graph(rows):
    for a,i,b,j in rows:
        yield a,i,b,j
        yield b,j,a,i
def find(rows,start,end,alg):
    steps=sorted(set(graph(rows)))
    if alg=='ordinary':
        con=sqlite3.connect(':memory:')
        con.execute('CREATE TABLE e (a, ai, b, bi)')
        con.executemany('INSERT INTO e VALUES (?,?,?,?)',steps)
        # Node names are fixed alphabetic projection labels.
        result=con.execute("WITH RECURSIVE p(here,visited,walk,d) AS (SELECT ?,','||?||',','[]',0 UNION ALL SELECT b,visited||b||',',json_insert(walk,'$[#]',json_array(a,ai,b,bi)),d+1 FROM p JOIN e ON a=here WHERE instr(visited,','||b||',')=0 AND d<5) SELECT walk FROM p WHERE here=? ORDER BY d,walk LIMIT 1",(start,start,end)).fetchone()
        return json.loads(result[0]) if result else None
    todo=collections.deque([(start,[],{start})])
    while todo:
        here,walk,seen=todo.popleft()
        if here==end:return walk
        for a,i,b,j in steps:
            if a==here and b not in seen and len(walk)<5:todo.append((b,walk+[(a,i,b,j)],seen|{b}))
    return None
if r['phase'] in ('initial','extend'):
    p={'edges':[],'routes':{}} if r['phase']=='initial' else json.load(open('/snapshot.json'))
    for t in r['legal']:p['edges']+=query(t)
    p['routes'][r['goal']]=find(p['edges'],'playlist',r['goal'],r['arm'])
    send(dict(op='commit',model=p))
else:
    f=json.load(open('/snapshot.json')); p=f['model'];facts=f['facts'];out={}
    for dst in r['goals']:
        route=p['routes'].get(dst)
        if not route:
            out[dst]=None;continue
        want=[r[0] for r in facts['playlist']]
        if r['arm']=='ordinary':
            con=sqlite3.connect(':memory:')
            for k,rows in facts.items():
                width=len(rows[0]);fields=','.join('c'+str(i) for i in range(width));marks=','.join('?' for _ in range(width))
                con.execute(f'CREATE TABLE {k} ({fields})')
                con.executemany(f'INSERT INTO {k} VALUES ({marks})',rows)
            parts=[]
            for d,(a,i,b,j) in enumerate(route):
                parts.append(f'JOIN {b} t{d+1} ON t{d}.c{i}=t{d+1}.c{j}')
            q=f'SELECT DISTINCT t0.c0,t{len(route)}.c0 FROM playlist t0 '+ ' '.join(parts)+' ORDER BY 1,2'
            ans={k:[] for k in want}
            for a,b in con.execute(q):ans[a].append(b)
            out[dst]=[ans[k] for k in want]
        else:
            ans=[]
            cols={}
            for a,i,b,j in route:
                pool=collections.defaultdict(list)
                for record in facts[b]:pool[record[j]].append(record)
                cols[b,j]=pool
            for x in facts['playlist']:
                current=[x]
                for a,i,b,j in route:
                    current=[o for v in current for o in cols[b,j][v[i]]]
                ans.append(sorted({v[0] for v in current}))
            out[dst]=ans
    send(dict(op='values',output=out))
