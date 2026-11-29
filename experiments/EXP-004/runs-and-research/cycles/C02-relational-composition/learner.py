"""Process only sees extensional public observations and typed edges."""
import itertools
import json
import sys
import hashlib
import os
import socket

def send(msg, response=False):
    print(json.dumps(msg, separators=(",", ":")), flush=True)
    if response:
        return json.loads(sys.stdin.readline())

def pay(kind, n=1):
    if not send({"op":"debit","kind":kind,"n":n}, True)["ok"]:
        raise StopIteration

def main():
    packet = json.loads(sys.stdin.readline())
    mode = packet["mode"]
    if mode == "probe":
        result = {}
        for p in packet["paths"]:
            try:
                with open(p,"rb"): pass
                result[p]=0
            except OSError as e:
                result[p]=e.errno
        try:
            with open("/snapshot.json","ab"): pass
            result["write"]=0
        except OSError as e:
            result["write"]=e.errno
        try:
            socket.socket()
            result["socket"]=0
        except OSError as e:
            result["socket"]=e.errno
        send({"op":"probe","result":result})
        return
    graph = packet["graph"]
    observations = packet["obs"]
    cache = {}
    material = {}
    library = []
    if mode in ("indexed","demand"):
        with open("/snapshot.json","rb") as handle:
            raw = handle.read()
        pay("load_bytes",len(raw))
        snap = json.loads(raw)
        library = [tuple(row["path"]) for row in snap]
        send({"op":"identity","sha":hashlib.sha256(raw).hexdigest()})
    paths = list(itertools.product(("a","b"),("c","d")))
    pay("grammar",len(paths))
    def join(path, x):
        pay("edge_lookup")
        out=set()
        for y in graph[path[0]][x]:
            pay("edge_lookup")
            for z in graph[path[1]][y]:
                pay("edge_visit")
                out.add(z)
        return out
    if mode == "indexed":
        for path in library:
            material[path]={}
            for x in range(len(graph["a"])):
                out=join(path,x)
                pay("make_view",1+len(out))
                material[path][x]=out
    def get(path,x):
        pay("lookup")
        if path in material:
            return material[path][x]
        if (path,x) not in cache:
            out=join(path,x)
            pay("cache_write",1+len(out))
            cache[path,x]=out
        return cache[path,x]
    def apply(expr,x):
        out=get(expr[0],x)
        if len(expr)==2:
            rhs=get(expr[1],x)
            pay("intersection",1+min(len(out),len(rhs)))
            out=out & rhs
        return out
    all_programs = [(p,) for p in paths]
    if mode not in ("teacher","interactive"):
        all_programs += list(itertools.combinations(paths,2))
    pay("enumerate",len(all_programs))
    viable=[]
    for expr in all_programs:
        pay("candidate")
        if all(apply(expr,x)==set(labels) for x,labels in observations):
            viable.append(expr)
    if mode in ("teacher","interactive"):
        for expr in viable:
            if send({"op":"query","expr":expr},True)["accepted"]:
                return
    elif len(viable)==1:
        expr=viable[0]
        # Materialize the actual executable response on the requested domain,
        # without seeing complete test labels.
        outputs=[]
        for x in range(len(graph["a"])):
            row=sorted(apply(expr,x))
            pay("output",1+len(row))
            outputs.append(row)
        send({"op":"submit","expr":expr,"rows":outputs})
        return
    send({"op":"abstain","n_viable":len(viable)})

try:
    main()
except StopIteration:
    pass
