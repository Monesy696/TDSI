import sys,json
from math import isqrt,factorial
def line(n):
    v=str(5**n-1); s=2166136261
    for u in v.encode():s=((s^u)*16777619)&0xffffffff
    j=s%997+1
    while j<2 or any(j%i==0 for i in range(2,isqrt(j)+1)):j+=1
    return f"{v} {j}\n"
def recount(r):
    by={}
    for name,v in r["runs"].items():
        valid=name!="wrong-version"
        assert v["old_before"]==v["old_after"]
        assert (v["old_before"]["state"]=="ran")==valid
        if valid:
            assert [x["out"] for x in v["old_before"]["exe"]]==[line(n) for n in (17,31,67)]
        by[name]={}
        for arm,z in v["arms"].items():
            debt=0; offered=[]
            for rec in z["ledger"]:
                q=rec["query_result"]
                siz=(len(bytes.fromhex(q["out"])) if rec["route"]=="scope" else len(q["out"].encode()))+1
                assert (rec["before"],rec["wire_bytes"],rec["admitted"])==(debt,siz,debt+siz<=80)
                if rec["admitted"]:debt+=siz
                assert rec["after"]==debt
                offered.append(siz)
            assert debt<=80 and debt==z["spent"]
            want=[line(n)+str(factorial(n))+"\n" for n in (19,29,59)]
            got=[o["out"] for o in z["outputs"] if not o["status"]]
            exact=sum(a==b for a,b in zip(got,want))
            if not valid:assert not z["flags"] and not z["link"] and not got
            if arm=="direct" and valid:assert exact==3
            if got:assert exact==3
            by[name][arm]=dict(exact=exact,spent=debt,offered=offered,link=z["link"]["status"] if z["link"] else None)
    return dict(scopes=by,gate="Retain ordinary direct where it covers all admissible held jobs under cap; no reuse-only advantage seek in that cohort.")
if __name__=="__main__":
    with open(sys.argv[1]) as f:
        print(json.dumps(recount(json.load(f)),sort_keys=True,separators=(",",":")))
