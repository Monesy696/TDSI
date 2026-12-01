from sys import argv,stdout
import sympy as s
from spec import F
from fixture_oracle import WORLD,OC
w,p,k=argv[1:]
p=int(p)
n,d,v,i,online,scale=WORLD[w]
x=s.Symbol("x",real=True)
if k=="range" and p==1:
    f=x**2+s.Rational(n,d)
    a=s.minimum(f,x,s.S.Reals)
    assert f.subs(x,0)==a
    result=F.pack(1,v,int(a.p),int(a.q),s.Poly(f,x).degree(),1,0,1)
elif k=="source" and p==2 and online:
    q,c,r,t=OC[i]
    raw=s.Poly((x-q)*(x-r)*(x-t),x)
    reduced=s.cancel(s.Mul((x+c)*(x-r)*(x-t),1/raw.as_expr(),evaluate=False))
    nu,de=map(lambda e:s.Poly(e,x),s.fraction(reduced))
    assert de.LC()==nu.LC()==1
    result=F.pack(2,2,-int(de.TC()),int(nu.TC()),*map(int,raw.all_coeffs()[1:]),int(de.degree()))
elif k=="scale" and p==3:
    f=s.Poly(scale[0]*x+scale[1],x)
    result=F.pack(3,2,int(f.LC()),int(f.TC()),f.degree(),1,0,0)
else:
    result=b""
stdout.buffer.write(result)
