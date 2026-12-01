"""Public ordinary finite grammar, format descriptors and deterministic independent frames."""
import hashlib,json,random
def wire(x):
 return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def stamp(x):
 return hashlib.sha256(x).hexdigest()
def chroma(fmt,w,h):
 return {"yuv444p":(w,h),"yuv420p":(w//2,h//2),"yuv422p":(w//2,h)}[fmt]
def planes(f,fmt,w,h):
 cw,ch=chroma(fmt,w,h);s=w*h;n=cw*ch
 assert len(f)==s+n*2
 return {"y":((w,h),f[:s]),"u":((cw,ch),f[s:s+n]),"v":((cw,ch),f[s+n:])}
def rotate(f,w,h,d):
 assert len(f)==w*h
 return bytes(f[(h-1-x)*w+y] if d=="clock" else f[x*w+(w-1-y)]
              for y in range(w) for x in range(h))
def generated(fmt,w,h,seed):
 r=random.Random(seed)
 n=w*h if fmt=="gray" else w*h+2*chroma(fmt,w,h)[0]*chroma(fmt,w,h)[1]
 return bytes(r.randrange(16,240) for _ in range(n))
