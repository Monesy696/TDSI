"""A role binding proposal, never given raw Git, target results or a terminal oracle."""
import json

def fit(case):
    # The two labeled source headers share the same value type.
    live = set(case["allowed_symbols"])
    policy = case["arm"]
    claimed = []
    if policy != "topology-abstain":
        a=case["legal_merge"]
        print(json.dumps({"op":"probe","merge":a,"version":case["version"]}),flush=True)
        witness=json.loads(input())
        if witness and witness["version"]==case["version"]:
            roles={witness["first_symbol"]}
            if policy=="witness-substitute":
                roles={next(iter(live-roles))}
            if policy=="exact-filter":
                live &= roles
            else:
                live = roles if roles<=live else set()
            if len(live)==1:
                claimed=[{"scope":case["version"],"first":next(iter(live)),"witness":witness["id"]}]
    print(json.dumps({"op":"commit","bindings":claimed},sort_keys=True),flush=True)

if __name__=="__main__":
    fit(json.loads(input()))
