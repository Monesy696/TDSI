import ctypes as c
i32=c.c_int32
U16=c.c_uint16
status=c.POINTER(i32)
icu=c.CDLL("libicuuc.so.76")
def func(n,t,args):
    f=getattr(icu,n+"_76"); f.restype=t;f.argtypes=args;return f
get=func("unorm2_getNFCInstance",c.c_void_p,[status])
boundary=func("unorm2_hasBoundaryBefore",c.c_int8,[c.c_void_p,i32])
append_f=func("unorm2_normalizeSecondAndAppend",i32,[c.c_void_p,c.POINTER(U16),i32,i32,c.POINTER(U16),i32,status])
ver=func("u_getUnicodeVersion",None,[c.POINTER(c.c_uint8)])
e=i32(0); norm=get(c.byref(e));assert norm and e.value<=0
tag=(c.c_uint8*4)();ver(tag);assert list(tag)==[16,0,0,0]
def before(ch):return bool(boundary(norm,ord(ch)))
def app(a,b):
    x=a.encode("utf-16-le");y=b.encode("utf-16-le")
    size=max(16,4*(len(x)+len(y)))
    qs=(U16*size)();c.memmove(qs,x,len(x))
    other=(U16*(len(y)//2)).from_buffer_copy(y)
    err=i32()
    n=append_f(norm,qs,len(x)//2,size,other,len(y)//2,c.byref(err))
    assert err.value<=0 and 0<=n<=size
    return bytes(qs)[:2*n].decode("utf-16-le")
