"""Identify wire conventions in a supplied finite family using native receipts."""
import math
def norm_candidates(v):
 return {"l1":sum(map(abs,v)),"l2":math.sqrt(sum(x*x for x in v)),"linf":max(map(abs,v))}
def code_candidates(v):
 n,d=v.as_integer_ratio();e2=n.bit_length()-(d.bit_length()-1)
 return {"raw":[v,0],"split":[math.ldexp(v,-e2),e2],"rational":[n,d]}
def fit(receipts):
 x=list(map(float.fromhex,receipts[0]["request"]));n=float.fromhex(receipts[0]["reply"])
 norms=[k for k,y in norm_candidates(x).items() if y==n]
 codes=set(code_candidates(.5))
 for row in receipts[1:]:
  x=float.fromhex(row["request"]);reply=[float.fromhex(row["reply"][0]),row["reply"][1]]
  codes&={k for k,y in code_candidates(x).items() if y==reply}
 assert len(norms)==len(codes)==1
 return norms[0],codes.pop()
