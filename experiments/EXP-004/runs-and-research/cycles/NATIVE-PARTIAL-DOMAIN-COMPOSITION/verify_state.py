"""Post-run supplemental accounting check; not part of the frozen estimator."""
from hashlib import sha256
import json
import sys
def check(d):
    n=0
    for arms in d.values():
        for r in arms.values():
            tr=[t[-1] for t in r['receipt_log'] if t[0]==0]
            x=[t[-1] for t in r['receipt_log'] if t[:2]==[2,'new-outer']]
            states=[{'epoch':1,'node':r['old_node'],'trace':tr},
                    {'outer':x[0]} if x and x[0] else None,r['new_node']]
            for s,b,h in zip(states,r['state_io'],r['state_sha']):
                if s is None:
                    assert b==0 and h is None
                else:
                    raw=json.dumps(s,sort_keys=True,separators=(',',':')).encode()
                    assert len(raw)==b and sha256(raw).hexdigest()==h
                    n+=1
    return n
with open(sys.argv[1]) as f:
    print(check(json.load(f)), 'persisted state objects verified')
