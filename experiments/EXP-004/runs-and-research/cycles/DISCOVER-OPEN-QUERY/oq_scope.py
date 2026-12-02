"""Finite opaque single-neighborhood observation service for OQ2 development."""
from collections import defaultdict
from hashlib import sha256
import json

from oq_gate import opaque, split

def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",",":")).encode()

def signature(x):
    return sha256(canon(x)).hexdigest()

class Broker:
    """One request at a time, with deterministic release and cumulative debits."""
    def __init__(self, source, cap, stage_caps):
        basic, full, token = opaque(source)
        self.ports = basic["ports"]
        self.folds = {token[e]:split(e) for e in token}
        self.active = {token[e] for e in token if self.folds[token[e]] != 2}
        self.data = defaultdict(set)
        self.types = {}
        for rows in full:
            for r,a,b in rows:
                s,t = self.ports[r]
                for entity,kind in ((a,s),(b,t)):
                    assert self.types.setdefault(entity,kind)==kind
                self.data[(r,0,a)].add(b)
                self.data[(r,1,b)].add(a)
        self.cap, self.stage_caps = cap, tuple(stage_caps)
        self.spend, self.stage = 0, 0
        self.stage_spend = [0]*len(self.stage_caps)
        self.scope = signature(dict(source=source["upstream_sha"], members=sorted(self.active)))
        self.events, self.receipts = [], {}
        self.dev = [row for row in full[0] if self.folds[row[2]]==0]

    def initial(self):
        return {"rows":self.dev,"ports":self.ports,"scope":self.scope,
                "probe_roots":sorted((x,self.types[x]) for x in self.active
                                     if self.folds[x]==1 and x in self.types),
                "price":1}

    def advance(self):
        if self.stage+1>=len(self.stage_caps):
            raise RuntimeError("final stage")
        self.stage += 1

    def buy(self, rel, rev, root, claimed_scope):
        key = (rel,rev,root)
        valid = (claimed_scope==self.scope and isinstance(rev,int) and not isinstance(rev,bool)
                 and rev in (0,1) and rel in self.ports and self.folds.get(root)==1
                 and self.types.get(root)==self.ports[rel][rev])
        if not valid:
            reason, cost = "invalid", 0
            receipt = None
        elif key in self.receipts:
            reason, cost = "replay", 0
            receipt = self.receipts[key]
        elif self.spend>=self.cap or self.stage_spend[self.stage]>=self.stage_caps[self.stage]:
            reason, cost = "budget", 0
            receipt = None
        else:
            reason, cost = "complete-in-scope", 1
            # Never disclose fold-2 neighbors or full-database degrees.
            receipt = {"ask":list(key), "scope":self.scope,
                "neighbors":sorted(self.data.get(key,set()) & self.active),
                "complete_within_scope": True}
            self.receipts[key]=receipt
        self.spend += cost
        self.stage_spend[self.stage] += cost
        event = dict(stage=self.stage, ask=list(key), claim=claimed_scope,
            charge=cost, cumulative=self.spend, reason=reason,
            receipt_sha=signature(receipt) if receipt is not None else None)
        self.events.append(event)
        return event, receipt

def verify_member(receipt, root, member, scope, expected_ask, admitted):
    if receipt is None or tuple(receipt["ask"])!=tuple(expected_ask) or receipt["ask"][-1]!=root:
        return "unknown"
    if receipt["scope"]!=scope or member not in admitted:
        return "unknown"
    if member in receipt["neighbors"]:
        return "yes-in-scope"
    return "no-in-scope" if receipt["complete_within_scope"] else "unknown"
