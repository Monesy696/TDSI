"""Only native ray encoding/decoding, no source collection or ID lookup."""
import math,struct,zlib
from fractions import Fraction
def packed(a,b):return struct.pack(">dd",a,b)
def gcd_ray(v,method="frexp"):
 if method=="fraction":
  a,b=map(Fraction,v);p=math.lcm(a.denominator,b.denominator)
  x,y=int(a*p),int(b*p)
 else:
  a,b=[math.frexp(z) for z in v]
  e=min(a[1],b[1]);x=int(math.ldexp(a[0],53))<<(a[1]-e);y=int(math.ldexp(b[0],53))<<(b[1]-e)
 g=math.gcd(x,y);return (x//g,y//g)
def unsigned(n):
 b=[]
 while n>127:b.append(128|(n&127));n>>=7
 return bytes([*b,n])
def write_int(n):return unsigned(n*2 if n>=0 else -2*n-1)
def read_int(src,from_):
 j=from_;n=k=0
 while True:
  b=src[j];j+=1;n|=(b&127)<<k;k+=7
  if b<128:return (n//2 if n%2==0 else -(n//2)-1),j
def row(v,key,mode):
 a,b=v
 p=packed(a,b)
 if mode=="rounded":
  s=max(abs(a),abs(b));x,y=a/s,b/s;n=math.hypot(x,y)
  return b"R"+packed(x/n,y/n)
 raw=b"R"+p
 if mode in ("ray-only","ray-hybrid"):
  q=b"Q"+b"".join(map(write_int,key))
  return q if mode=="ray-only" or len(q)<=len(raw) else raw
 return raw
def assemble(domain,records,slots,compression):
 inner=bytes([domain,len(records),len(slots)])
 for r in records:
  inner+=struct.pack(">H",len(r))+r
 inner+=bytes(x for pair in slots for x in pair)
 return (b"Z"+zlib.compress(inner,9)) if compression else b"P"+inner
def decode(blob,expected):
 inner=zlib.decompress(blob[1:]) if blob[:1]==b"Z" else blob[1:]
 domain,n,m=inner[:3]
 if expected!=domain:return None
 ptr=3;keys=[]
 for _ in range(n):
  length=struct.unpack_from(">H",inner,ptr)[0];ptr+=2
  r=inner[ptr:ptr+length];ptr+=length
  if r[0]==82:keys.append(gcd_ray(struct.unpack(">dd",r[1:]),"fraction"))
  else:
   x,j=read_int(r,1);y,k=read_int(r,j);assert len(r)==k
   keys.append((x,y))
 assert len(inner)==ptr+m*2
 return {inner[i]:keys[inner[i+1]] for i in range(ptr,len(inner),2)}
def answer(q,source):
 if source is None:return None
 x,y=source;p=max(abs(x),abs(y));u,v=x/p,y/p;n=math.hypot(u,v)
 checks=[]
 for z in q:
  a,b=gcd_ray(z,"fraction");d=x*b-y*a;checks.append((d>0)-(d<0))
 return dict(direction=[(u/n).hex(),(v/n).hex()],sign=checks)
