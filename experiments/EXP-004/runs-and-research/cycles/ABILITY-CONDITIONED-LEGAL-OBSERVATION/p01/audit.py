import base64,hashlib,io,json,sys,zipfile
from pathlib import Path
b=Path(sys.argv[2]).read_bytes(); r=json.loads(Path(sys.argv[1]).read_bytes())
assert hashlib.sha256(b).hexdigest()==r['archive']
out={}
with zipfile.ZipFile(io.BytesIO(b)) as z:
    def truth(k):
        if k not in z.namelist():return None
        p=z.read(k)
        return dict(size=len(p),sha256=hashlib.sha256(p).hexdigest())
    expect={i.filename:[i.header_offset,i.compress_size,i.file_size,i.CRC,i.compress_type,i.flag_bits] for i in z.infolist()}
    encode=lambda x:json.dumps(x,sort_keys=True,separators=(',',':')).encode()
    for name,a in r['arms'].items():
        assert a['learned']['index']==expect
        assert any(v is not None for v in a['old'].values()) and all(v==truth(k) for k,v in a['old'].items())
        raw=0; wire=0; last={}; req={}
        for x in a['trace']:
            m=x['request']; v=x['reply']; res=base64.b64decode(v['data']) if v['ok'] else b''
            off,siz=m['offset'],m['size']
            assert v['ok']==(raw+siz<=25000)
            if v['ok']:assert res==b[off:off+siz] and len(res)==siz
            raw+=len(res);wire+=len(encode(m))+len(encode(v))+2
            assert x['raw']==raw and x['wire']==wire
            s=x['phase'];last[s]=raw;req[s]=req.get(s,0)+1
        eligible={k:truth(k) for k in a['new'] if truth(k) is not None}
        assert len(eligible)==2 and all(a['new'][k] is None for k in a['new'] if k not in eligible)
        cnt=[sum(a['new'][k]==v for k,v in eligible.items()),
             sum(a['new'][k] is not None and a['new'][k]!=v for k,v in eligible.items()),
             sum(a['new'][k] is None for k in eligible)]
        assert cnt==([2,0,0] if name in ('typed','ordinary') else [0,0,2])
        out[name]=dict(raw=raw,wire=wire,raw_by_phase=last,requests=req,new=cnt,old=1,
                       index_entries=len(expect),snapshot_bytes=a['final_snapshot_bytes'])
assert out['typed']==out['ordinary']
print(json.dumps(out,sort_keys=True,indent=2))
