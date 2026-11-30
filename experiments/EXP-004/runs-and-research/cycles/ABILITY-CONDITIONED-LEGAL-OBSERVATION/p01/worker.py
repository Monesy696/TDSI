import base64,hashlib,io,json,struct,zipfile,zlib
r=json.loads(input())
def send(a):print(json.dumps(a,sort_keys=True,separators=(',',':')),flush=True)
def pull(a,n):
    send(dict(op='range',offset=a,size=n))
    v=json.loads(input())
    return base64.b64decode(v['data']) if v['ok'] else None
def digest(b):return hashlib.sha256(b).hexdigest()
def toc(n):
    tail=pull(n-128,128)
    if tail is None:return None
    at=tail.rfind(b'PK\x05\x06')
    assert at>=0
    _,disk,ds,n1,n2,size,off,comment=struct.unpack_from('<4s4H2IH',tail,at)
    assert disk==ds==0 and n1==n2 and at+22+comment==128 and off+size==n-128+at
    blob=pull(off,size)
    if blob is None:return None
    if r['arm']=='ordinary':
        sparse=bytearray(n);sparse[n-128:]=tail;sparse[off:off+size]=blob
        with zipfile.ZipFile(io.BytesIO(sparse)) as z:
            return {i.filename:[i.header_offset,i.compress_size,i.file_size,i.CRC,i.compress_type,i.flag_bits] for i in z.infolist()}
    entries={};p=0
    while p<len(blob):
        sig,made,needed,flags,method,_,__,crc,csize,usize,flen,xlen,clen,disk,_,__,off=struct.unpack_from('<4s6H3I5H2I',blob,p)
        assert sig==b'PK\x01\x02' and disk==0 and method in (0,8) and flags==0
        name=blob[p+46:p+46+flen].decode('ascii');assert name not in entries
        entries[name]=[off,csize,usize,crc,method,flags]
        p+=46+flen+xlen+clen
    assert p==len(blob) and len(entries)==n2
    return entries
def get(n,e):
    if n not in e:return None
    pos,cs,us,crc,m,flags=e[n];assert 0<=us<=65536 and flags==0
    b=pull(pos,30)
    if b is None:return None
    sig,_,fl,mt,_,__,c,sz,u,nlen,xlen=struct.unpack('<4s5H3I2H',b)
    assert sig==b'PK\x03\x04' and (fl,mt,c,sz,u)==(flags,m,crc,cs,us)
    b=pull(pos+30,nlen+xlen+cs)
    if b is None:return None
    assert b[:nlen].decode('ascii')==n
    p=b[nlen+xlen:]
    if m==8:
        de=zlib.decompressobj(-15);p=de.decompress(p,us+1)
        assert de.eof and not de.unused_data
    assert len(p)==us and zlib.crc32(p)==crc
    return dict(size=us,sha256=digest(p))
if r['phase']=='fit':
    e=toc(r['total']);assert e is not None
    send(dict(op='commit',program=dict(index=e,identity=r['identity'])))
else:
    prior=json.load(open('/snapshot.json')); e=prior['index']; a=r['arm']
    if prior['identity']!=r['identity'] or a=='no_reinvest':e=None
    elif e is None:e=toc(r['total'])
    row={n:get(n,e) if e is not None else None for n in r['targets']}
    send(dict(op='output',results=row))
