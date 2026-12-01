import ctypes as c,json,sys

lib=c.CDLL("libicuuc.so.76")
i32=c.c_int32
U16=c.c_uint16
errtype=c.POINTER(i32)
get=lib.unorm2_getNFCInstance_76
get.argtypes=[errtype];get.restype=c.c_void_p
f=lib.unorm2_normalize_76
f.argtypes=[c.c_void_p,c.POINTER(U16),i32,c.POINTER(U16),i32,errtype]
f.restype=i32
ucd=(c.c_uint8*4)()
lib.u_getUnicodeVersion_76(ucd)
icuv=(c.c_uint8*4)()
lib.u_getVersion_76(icuv)
status=i32(0); nfc=get(c.byref(status))
assert nfc and status.value<=0
out=[]
for points in json.load(sys.stdin):
    q="".join(map(chr,points)).encode("utf-16-le")
    units=len(q)//2; a=(U16*units).from_buffer_copy(q)
    b=(U16*max(8,units*4))(); e=i32(0)
    n=f(nfc,a,units,b,len(b),c.byref(e))
    assert e.value<=0 and 0<=n<=len(b)
    out.append(list(map(ord,bytes(b)[:2*n].decode("utf-16-le"))))
print(json.dumps(dict(unicode=list(ucd),icu=list(icuv),outputs=out),separators=(",",":")))
