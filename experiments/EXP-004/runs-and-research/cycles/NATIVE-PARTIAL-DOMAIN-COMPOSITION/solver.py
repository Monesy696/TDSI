from fractions import Fraction as Q
import sympy as s
from contract import FRAME
X=s.Symbol("x")
def produce(outer,inner,arm):
    _,_,q,c,e,f,k,degree=FRAME.unpack(outer)
    _,_,a,b,g,h,det,m=FRAME.unpack(inner)
    if degree!=1 or m!=1 or g==0 or not det or det!=a*h-b*g:
        raise ValueError("invalid scoped role")
    roots=s.roots(X**3+e*X**2+f*X+k,X)
    if len(roots)!=3 or not all(v.is_Rational for v in roots):
        raise ValueError("outside exact finite rational domain")
    if arm=="ordinary-exact":
        n,d=a*X+b,g*X+h
        rr=s.solveset((n**3+e*n*n*d+f*n*d*d+k*d**3)*d,X,domain=s.S.Reals)
        if not isinstance(rr,s.FiniteSet) or not all(r.is_Rational for r in rr):
            raise ValueError("outside exact finite rational domain")
        bad={Q(str(v)) for v in rr}
    elif arm=="erase-domain":
        bad=set()
    else:
        bad={Q(-h,g)}
        for r in map(lambda t:Q(str(t)),roots):
            if a-g*r:
                bad.add((h*r-b)/(a-g*r))
    return dict(hole=sorted(map(str,bad)),value=[a+c*g,b+c*h,a-q*g,b-q*h])
def call(node,xs):
    if node is None:return ["REFUSE"]*len(xs)
    a,b,c,d=node["value"];bad={Q(y) for y in node["hole"]}
    return ["UNDEFINED" if x in bad or not c*x+d else str((a*x+b)/(c*x+d)) for x in map(Q,xs)]
