import math,random
CAP=192
MODES=("ray-only","ray-hybrid","ordinary-semantic","ordinary-zlib","plain","rounded")
def corpus(domain):
 if domain==0:
  rays=((3,5),(11,17),(-3,-5),(9,-4),(-8,13),(21,34))
  return [tuple(math.ldexp(float(v),e) for v in row) for e in (-320,-40,25,600) for row in rays]
 rng=random.Random(4018)
 seq=[(float(1700+2*i),float(rng.randrange(4000,4200))) for i in range(24)]
 if domain==1:return seq
 for i in range(0,24,2):
  seq[i]=(math.ldexp((-.76 if i%4 else .85),1022-i),math.ldexp(float((i+11)*(-1 if i%8 else 1)),-1074))
 return seq
def refs(i):
 return [(1.,0.),(1.,float((i%6)+1)),(-.5,2.)]
