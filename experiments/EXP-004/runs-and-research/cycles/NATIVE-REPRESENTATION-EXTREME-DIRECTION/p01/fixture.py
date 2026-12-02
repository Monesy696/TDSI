import json,math,random
def serial(x):
 return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def hv(v):
 return [v.hex() for v in v]
def valid(v):
 return len(v)==2 and all(math.isfinite(a) for a in v) and any(a!=0 for a in v)
def make():
 out={}
 r=random.Random(34991)
 def put(group,a,b):
  out[f"{group}-{len(out)}"]=[hv(a),hv(b)]
 def sc(x,e):return math.ldexp(float(x),e)
 for n in range(8):
  a=[float(r.randrange(1,47)),float(-r.randrange(1,47))]
  b=[float(-r.randrange(1,47)),float(r.randrange(1,47))]
  put("moderate",a,b)
 for n in range(8):
  put("tiny-products",[sc(3+n,-1067),sc(-4+n,-1067)],
       [sc(2+n,-1068),sc(n+7,-1068)])
 for n in range(8):
  put("huge-products",[sc(n+15,998),sc(n+19,998)],
       [sc(n+21,999),sc(n+24,999)])
 for n in range(8):
  h=sc(n+51,1009)
  put("lost-component",[h,sc(n+2,-1074)],[h,sc(n+1,-1074)])
 for n in range(8):
  e=2.**-52;u=sc(1+n*e,0);v=sc(1+(n+1)*e,0);w=sc(1+(2*n+1)*e,0)
  f=n-4;a=[sc(u,f),sc(1.,f)];b=[sc(w,f),sc(v,f)]
  put("rounded-cancellation",a,b)
 for e in (-1059,-500,-30,0,30,970):
  a=[sc(-3,e),sc(9,e)];b=[sc(-3,e+1),sc(9,e+1)];put("exact-zero",a,b)
 for a,b in (([0.,-0.],[1.,2.]),([1.,2.],[0.,0.]),([1.,math.nan],[1.,2.]),
             ([math.inf,3.],[1.,2.]),([1.],[2.,3.])):
  put("invalid",a,b)
 return out
