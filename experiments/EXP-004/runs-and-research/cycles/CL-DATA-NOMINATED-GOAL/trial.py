from pathlib import Path
from collections import Counter
import sys,bz2,hashlib,json,subprocess,unicodedata as ud,zlib,struct
P=Path("/usr/share/unicode/NormalizationTest.txt.bz2")
CAPS=(192,768)
def wire(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def norm(xs):
    return list(map(ord,ud.normalize('NFC',''.join(map(chr,xs)))))
def enc(xs):
    return struct.pack(">B",len(xs))+b"".join(struct.pack(">I",x) for x in xs)
def compact(buf):
    z=zlib.compress(buf,9)
    return min(len(buf),len(z))+1
def corpus():
    data=P.read_bytes(); raw=bz2.decompress(data)
    groups={}
    stage=None
    for line in raw.decode().splitlines():
        s=line.split('#',1)[0].strip()
        if s.startswith('@'):
            stage=s
        elif s:
            a,b,c,d,e=[tuple(int(x,16) for x in t.split()) for t in s.split(';')[:5]]
            groups.setdefault(b,[]).append((stage,a,c))
    return data,raw,groups
def main():
    source,raw,groups=corpus()
    chosen=sorted((k for k in groups if len(k)<=32 and len(groups[k][0][2])>1
              and int(sha(wire(k))[:8],16)%32==0),
              key=lambda k:sha(b"goal-dev-v1"+wire(k)))[:96]
    assert len(chosen)>=16 and ud.unidata_version=="15.1.0"
    examples=[]
    for key in chosen:
        part,v,nfd=groups[key][0]
        for name,x in (("source",v),("decomposed",nfd)):
            for i in range(1,len(x)):
                L,R=x[:i],x[i:]
                lo,ro=norm(L),norm(R)
                whole=norm(x)
                assert whole==list(key)
                before=lo+ro
                if before==whole:goal="none"
                elif len(before)>len(whole):goal="boundary-composition"
                elif Counter(before)==Counter(whole):goal="boundary-reorder"
                else:goal="other-boundary-change"
                examples.append(dict(group=sha(wire(key)),part=part,kind=name,original=x,split=i,left=lo,
                    right=ro,whole=whole,goal=goal,response_wire_bytes=[len(enc(lo)),len(enc(ro)),len(enc(whole))]))
    all_points=[x[k] for x in examples for k in ("original",)]
    native=subprocess.check_output([sys.executable,str(Path(__file__).with_name("icu_adapter.py"))],
                                   input=wire(all_points),timeout=30)
    check=json.loads(native)
    assert len(check["outputs"])==len(examples)
    for e,g in zip(examples,check["outputs"]):
        e["second_native"]=g
    # Direct compact choices are alternatives, not infeasible if exact conforming output already available.
    buf=b"".join(enc(e["whole"]) for e in examples)
    d1=b"".join(enc(e["left"])+enc(e["right"]) for e in examples)
    cap_routes={}
    for cap in CAPS:
        cap_routes[str(cap)]=dict(direct=(compact(buf)<=cap),atoms=(compact(d1)<=cap),
            direct_prefix=max(i for i in range(len(examples)+1) if compact(b"".join(
                enc(e["whole"]) for e in examples[:i]))<=cap))
    return dict(corpus_file_sha256=sha(source),corpus_unpacked_sha256=sha(raw),compressed_bytes=len(source),
        total_groups=len(groups),dev_groups=[sha(wire(k)) for k in chosen],examples=examples,
        native_stdout_bytes=len(native),native_icu=[check["unicode"],check["icu"]],
        python_unicode=ud.unidata_version,bulk_wire=[len(buf)+1,compact(buf),len(d1)+1,compact(d1)],
        fixed_descriptive_caps=cap_routes,held_policy_run=False)
if __name__=="__main__":print(wire(main()).decode())
