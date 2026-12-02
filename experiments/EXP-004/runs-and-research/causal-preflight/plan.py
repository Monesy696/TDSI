from fractions import Fraction as F
from itertools import product

OPTIONS=("P","X","Y")
VALUE={"P":8,"X":9,"Y":6}   # prior in tenths; not looked up from grade
ARMS=("E0","W0","E1","W1","ADAPT")

def visible(spec,cert):
    return {x: spec["deps"][x] for x in set(spec["events"])
            if x not in spec["stale"] and all(cert[k] and k not in spec["revoke"] for k in spec["deps"][x])}

def order_station(menu):
    return next(iter(sorted(menu)),None)

def decide_buy(menu,b,f):
    # Width 3 single purchase; course limit allows no second suffix.
    q=[(0,0,"")]
    for x in sorted(menu):
        if b>=2 and f>=21: q.append((VALUE[x],2,x))
    return sorted(q,key=lambda a:(-a[0],a[1],a[2]))[0],1+len(menu)

def joint(spec,cert,b=3,f=21):
    values=[]
    visits=0
    for r in ("A","B"):
        exp=0
        for yes in (True,False):
            st={**cert,r:yes}
            menu=visible(spec,st)
            plan,n=decide_buy(menu,b,f); visits+=n
            retained=sum(st[k] and k not in spec["revoke"] for k in ("A","B"))
            p=spec["pri"][r] if yes else 10-spec["pri"][r]
            exp+=p*(plan[0]+10*retained)
        values.append((r,exp))
    return max(values,key=lambda a:(a[1],-ord(a[0]))),visits

def exact(spec,cert,b,f):
    # Exhaustive contingent plans: one audit, then separate choices for pass/fail.
    rows=[]
    for r,c0,c1 in product(("A","B"),("",)+OPTIONS,("",)+OPTIONS):
        utility=0
        for yes,act in enumerate((c0,c1)):
            state=cert.copy(); state[r]=bool(yes)
            legal = (not act or (b>=2 and f>=21 and act in set(spec["events"]) and
                     act not in spec["stale"] and all(
                         state[k] and k not in spec["revoke"] for k in spec["deps"][act])))
            if not legal: break
            bonus=10*sum(state[k] and k not in spec["revoke"] for k in ("A","B"))
            pr=spec["pri"][r] if yes else 10-spec["pri"][r]
            utility+=pr*(VALUE.get(act,0)+bonus)
        else:
            rows.append((utility,r,c0,c1))
    return sorted(rows,key=lambda a:(-a[0],a[1],bool(a[2]),a[2],bool(a[3]),a[3]))[0][:2]

def calibration(specs):
    data=[]
    for spec,b,f in product(specs,(0,1,2,3),(19,20,21)):
        st={"A":True,"B":True,"C":True}
        (route,u),visits=joint(spec,st,b,f)
        assert (u,route)==exact(spec,st,b,f)
        for yes in (True,False):
            nxt={**st,route:yes}
            menu=visible(spec,nxt)
            best,_=decide_buy(menu,b,f)
            v=[(0,0,"")]+[(VALUE[x],2,x) for x in OPTIONS if x in menu and 2<=b and 21<=f]
            assert best==min(v,key=lambda a:(-a[0],a[1],a[2]))
        data.append([spec["mode"],b,f,route,u,visits])
    return data
