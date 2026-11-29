"""Isolated learner, finite Z5 program enumeration with optional learned exact slot."""
from itertools import product
import json
import sys

def out(row):
    print(json.dumps(row,sort_keys=True),flush=True)

def charge(kind):
    out({"op":"debit","kind":kind})
    if not json.loads(sys.stdin.readline())["ok"]:
        raise StopIteration

def options():
    return [list(p) for n in (0,1,2) for p in product(("C","I","D"),repeat=n)]

def eval_public(p,x):
    for op in p:
        charge("primitive")
        x={"C":lambda:2,"I":lambda:(x+1)%5,"D":lambda:(2*x)%5}[op]()
    return x

def main():
    packet=json.loads(sys.stdin.readline())
    programs=[("primitive",p) for p in options()]
    mode=packet["mode"]
    if mode!="teacher":
        with open("/snapshot.json") as f:
            frozen=json.load(f)
        entry=frozen["program"]
        kind="named" if mode=="named-first" else "inline"
        slot=(kind,entry)
        if mode=="inline-late":
            programs.append(slot)
        elif mode!="flat":
            programs.insert(0,slot)
    signatures=set()
    for kind,p in programs:
        charge("candidate")
        if not all(eval_public(p,x)==y for x,y in packet["observations"]):
            continue
        if mode=="guard":
            sig=tuple(eval_public(p,x) for x in range(5))
            signatures.add(sig)
            if len(signatures)>=2:
                out({"op":"abstain","reason":"distinct-matches"})
                return
            if "candidate" not in locals():
                candidate=p
            continue
        out({"op":"verify" if mode=="teacher" else "submit","kind":kind,"program":p})
        if mode!="teacher" or json.loads(sys.stdin.readline())["passed"]:
            return
    if mode=="guard" and len(signatures)==1:
        out({"op":"submit","kind":"consensus","program":candidate})
    else:
        out({"op":"abstain","reason":"no-match"})

if __name__=="__main__":
    try:
        main()
    except StopIteration:
        pass
