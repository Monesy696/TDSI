from sys import argv,stdout
import sympy as s
from contract import FRAME
from worlds import W,O,H
x=s.Symbol("x")
def outer(model,v):
    q,c,r,t=model
    den=s.Poly((x-q)*(x-r)*(x-t),x)
    raw=s.Mul((x+c)*(x-r)*(x-t),1/den.as_expr(),evaluate=False)
    nu,de=map(lambda a:s.Poly(a,x),s.fraction(s.cancel(raw)))
    assert nu.LC()==de.LC()==1 and den.degree()==3
    return FRAME.pack(1,v,-int(de.TC()),int(nu.TC()),*map(int,den.all_coeffs()[1:]),int(de.degree()))
def inner(model,v):
    a,b,c,d=model
    nu,de=map(lambda u:s.Poly(u,x),s.fraction((a*x+b)/(c*x+d)))
    # Preserve original common scaling by deriving determinant from full coefficients.
    return FRAME.pack(2,v,a,b,c,d,int(s.Matrix([[a,b],[c,d]]).det()),int(de.degree()))
if __name__=="__main__":
    w,p,k=argv[1:]
    p=int(p); R=None
    if p in (0,1) and k=="old-outer": R=outer(O,1)
    if p in (0,1) and k=="old-inner": R=inner(H,1)
    if p>=2 and k=="new-outer": R=outer(W[w][0],2)
    if p>=3 and k=="new-inner" and W[w][1]: R=inner(*W[w][1:])
    stdout.buffer.write(R or b"")
