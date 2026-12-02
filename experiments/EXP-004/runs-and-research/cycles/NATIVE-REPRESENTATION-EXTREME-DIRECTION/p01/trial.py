import ctypes as C,math
from fractions import Fraction
import numpy as np
from fixture import hv,valid,make,serial
from fit import fit,norm_candidates
DLL=C.CDLL("liblapack.so.3")
LASSQ=DLL.dlassq_
LASSQ.argtypes=[C.POINTER(C.c_int),C.POINTER(C.c_double),C.POINTER(C.c_int),C.POINTER(C.c_double),C.POINTER(C.c_double)]
LASSQ.restype=None
def lapack(v):
 n=C.c_int(len(v));inc=C.c_int(1);scale=C.c_double(1.);ss=C.c_double()
 LASSQ(C.byref(n),(C.c_double*n.value)(*v),C.byref(inc),C.byref(scale),C.byref(ss))
 return [(x/scale.value)/math.sqrt(ss.value) for x in v]
def sign(x): return (x>0)-(x<0)
def s_dir(v,policy,norm):
 if not valid(v):return None
 if policy=="raw":
  a=np.array(v)
  with np.errstate(all="ignore"):
   d=[float(x) for x in a/np.linalg.norm(a)]
  return d if all(map(math.isfinite,d)) else None
 if policy=="ordinary-fraction":
  return lapack(v)
 top=max(map(abs,v));d=[x/top for x in v]
 le=norm_candidates(d)[norm]
 return [x/le for x in d]
def packet(v):
 m,p=math.frexp(v)
 return int(math.ldexp(m,53)),p-53
def exact(a,b):
 x,y,z,w=map(packet,(*a,*b))
 c=x[0]*w[0];d=y[0]*z[0]
 ve=x[1]+w[1];ue=y[1]+z[1]
 if not c or not d:
  result=sign(c-d);delta=0
 else:
  p=min(ve,ue);result=sign((c<<(ve-p))-(d<<(ue-p)));delta=abs(ve-ue)
 # Logical encoded intermediate bytes, not Python interpreter heap or transfer.
 work=sum(len(serial(t)) for t in (x,y,z,w))
 return result,delta,work
def one(a,b,policy,norm,codec):
 u,v=[s_dir(x,policy,norm) for x in (a,b)]
 res=dict(old=[hv(x) if x is not None else None for x in (u,v)],orientation=None,work=None)
 if not valid(a) or not valid(b):return res
 if policy=="learned-lift" and codec=="split":
  s,d,w=exact(a,b);res.update(orientation=s,work=[d,w])
 elif policy=="ordinary-fraction":
  x,y,z,w=map(Fraction,(*a,*b));res["orientation"]=sign(x*w-y*z)
 elif policy=="rounded-only":
  d=u[0]*v[1]-u[1]*v[0];res["orientation"]=sign(d)
 elif policy=="raw":
  d=a[0]*b[1]-a[1]*b[0];res["orientation"]=sign(d) if math.isfinite(d) else None
 return res
def main():
 q=[3.,-4.,12.]
 receipts=[dict(request=hv(q),reply=float(np.linalg.norm(np.array(q))).hex(),native="numpy-norm")]
 for x in (0.75,-13.5):
  m,e=math.frexp(x);receipts.append(dict(request=x.hex(),reply=[m.hex(),e],native="cpython-frexp"))
 norm,codec=fit(receipts)
 assert norm in ("l1","l2","linf") and codec
 all_cases={}
 for k,vs in make().items():
  a,b=[[float.fromhex(x) for x in q] for q in vs]
  all_cases[k]=dict(vectors=vs,arms={m:one(a,b,m,norm,codec)
     for m in ("learned-lift","ordinary-fraction","rounded-only","raw")})
 return dict(receipts=receipts,native_acquisitions=len(receipts),receipt_payload_bytes=sum(len(serial(r)) for r in receipts),
             fitted=[norm,codec],cases=all_cases)
if __name__=="__main__": print(serial(main()).decode())
