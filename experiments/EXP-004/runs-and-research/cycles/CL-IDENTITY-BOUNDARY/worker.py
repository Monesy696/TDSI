# Exact F01 Engine and helpers are prepended by the version-checked controller.
import json
import hashlib
import sys

def decode(o): return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
def sha(o): return hashlib.sha256(decode(o)).hexdigest()
def send(o): print(decode(o).decode(),flush=True)

def main():
    job=json.loads(sys.stdin.readline())
    with open("/snapshot.json") as f: snap=json.load(f)
    # Retain F01 actual callable relations and verify against complete parent keys.
    e=Engine(job["parents"])
    def apply(name,row):
        options=[h for h in snap["rel"][name]["variants"] if e.index(name,h[1]) is not None]
        outputs={e.predict(row,name,h) for h in options}
        assert len(outputs)==1
        return next(iter(outputs))
    support=list(range(4))
    pairs=job["pairs"]
    def remaps(x,k):
        for i,(a,b) in enumerate(pairs):
            if (k>>i)&1 and x in (a,b): return b if x==a else a
        return x
    worlds={k:{} for k in support}
    for row in job["query"]:
        v=apply("v",row)
        for k in support: worlds[k][row[0]]=remaps(v,k)
    probes=[]
    if job["arm"] in ("active","ordinary"):
        for _ in range(2):
            scores=[]
            for subj in sorted(worlds[0]):
                if subj in probes: continue
                freq={}
                for w in support:
                    v=worlds[w][subj]
                    freq[v]=freq.get(v,0)+1
                if len(freq)>1:
                    score=max(freq.values()) if job["arm"]=="active" else sum(x*x for x in freq.values())
                    scores.append((score,sha(subj),subj))
            if not scores: break
            _,_,subj=min(scores)
            send(dict(op="query",subject=subj))
            label=json.loads(sys.stdin.readline())["label"]
            support=[w for w in support if worlds[w][subj]==label]
            probes.append(subj)
    if job["arm"]=="structural": support=[0]
    norm=None
    if len(support)==1:
        norm=dict(type="pair-normalizer/v1",world=support[0],depends=sha(snap["rel"]["v"]),probes=probes)
    if job["arm"]=="wrong":
        given=job["normalizer"]
        assert given["depends"]!=sha(snap["rel"]["v"])
        support=[]
    weather=[]
    identities=[]
    maps=[{} for _ in support]
    for row in job["end"]:
        w,v=apply("u",row),apply("v",row)
        weather.append(w)
        preds=[remaps(v,k) for k in support]
        identities.append(preds[0] if preds and len(set(preds))==1 else "refuse")
        if w is not None:
            for z,x in zip(maps,preds):
                place=z.setdefault(w,set())
                if x is not None: place.add(x)
    fork=[]
    for a in job["anchors"]:
        v=[sorted(z.get(a,set())) for z in maps]
        fork.append(v[0] if v and all(x==v[0] for x in v) else "refuse")
    send(dict(op="verdict"))
    send(dict(op="out",support=support,weather=weather,direct=identities,fork=fork,
              normalizer=norm,work=dict(e.work)))

if __name__=="__main__": main()
