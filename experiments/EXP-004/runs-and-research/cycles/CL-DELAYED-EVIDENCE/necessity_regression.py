"""Fixed planning-path engineering regressions to run before the frozen D1 replay."""
from fractions import Fraction
from policy_kernel import Work,candidate,necessary_increment,ordinary
import json

def item(x,dates,k="witness",depends=False,fee=1):
    return {"vector":x,"stages":dates,"kind":k,"dependent":depends,"price":fee}

def test():
    # A is available, but cannot identify anything when the complementary interface never opens.
    offers={"a":item(8,[1]),"i":item(4,[1]),"b":item(9,[2],depends=True),
            "c":item(10,[3],depends=True),"clutter":item(16,[3]),
            "refresh":item(0,[3],k="refresh",fee=2)}
    goal=[(1,True),(2,True),(4,False)]
    work=Work(24000)
    trials={"no_complement":[(Fraction(1),[[],["a","i"],[],[]],True)],
            "both":[(Fraction(1),[[],["a","i"],["b"],["c"]],True)]}
    out={}
    for name,pred in trials.items():
        decision,notes,_=candidate(offers,goal,pred,1,["a","i"],True,(),(),1,4,2,1,work)
        out[name]=[decision,notes]
    assert out["no_complement"][0]=="i" and not out["no_complement"][1]["reserved"]
    assert out["both"][0]=="a" and out["both"][1]["reserved"]
    assert necessary_increment(offers,goal,(),("a","i"),True,work)==0
    assert necessary_increment(offers,goal,(),("a","b","c"),True,work)==2
    assert necessary_increment(offers,goal,(),("refresh","clutter"),False,work)==0
    assert necessary_increment(offers,goal,(),("refresh",),False,work)==1
    pred=[(Fraction(1),[[],[],[],["refresh","clutter"]],False)]
    d,notes,_=candidate(offers,goal,pred,3,["refresh","clutter"],False,(),(),3,3,3,0,work)
    assert d=="refresh" and not notes["reserved"]
    out["revoked_scope"]=[d,notes]
    ordinary_move,details=ordinary(offers,goal,trials["both"],1,["a","i"],True,(),(),1,4,2,Work(24000))
    assert ordinary_move=="a" and details["depth"]==3
    out["ordinary_deferred_positive"]=[ordinary_move,details]
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=="__main__":
    test()
