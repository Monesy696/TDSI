from datetime import datetime,timezone,timedelta
from hashlib import sha256
from pathlib import Path
import calendar,json
CAP=245
RELEASE="2026c"
TAB="77b5e45415fa684fcc42de3421a6b0f15cc9b2c137f258083850346e8f76eea8"
KINDS=("single","sparse","spring","empty","old-version","partial")
ARMS=("projected-cluster","ordinary-exact","bulk","skip-checks")
def wire(o):return json.dumps(o,sort_keys=True,separators=(",",":")).encode()
def t(d):return int(d.timestamp())
def jy(y):return t(datetime(y,1,1,tzinfo=timezone.utc))
def sunday(y,m,which):
    ds=[w[calendar.SUNDAY] for w in calendar.Calendar().monthdayscalendar(y,m)]
    return [d for d in ds if d][which]
def labels(y,region,kind):
    if kind=="spring":
        m=3;d=sunday(y,m,-1 if region=="EU" else 1);h=2
    elif region=="EU":m=10;d=sunday(y,m,-1);h=2
    else:m=11;d=sunday(y,m,0);h=1
    a=datetime(y,m,d,tzinfo=timezone.utc)
    start=a+timedelta(hours=h,minutes=15)
    day=a+timedelta(days=7 if kind=="empty" else 0)
    return [t(start),t(start)+1200],[t(day),t(day)+5*3600]
def cases():
    z=Path("/usr/share/zoneinfo/zone1970.tab").read_bytes()
    assert sha256(z).hexdigest()==TAB
    populations={"EU":[],"NA":[]}
    for line in z.decode().splitlines():
        if line.startswith("#") or not line:continue
        cc,_,key,*_=line.split()
        if int(sha256(key.encode()).hexdigest()[:8],16)%4==0 or key=="America/Chicago":continue
        region="EU" if key.startswith("Europe/") else ("NA" if key.startswith("America/") and
            set(cc.split(","))&{"CA","US"} else None)
        if region:populations[region].append(key)
    ops={}
    for region,L in populations.items():
        L=sorted(set(L),key=lambda n:sha256(("independent-held-v1:"+n).encode()).digest())[:4]
        assert len(L)==4
        for i,(a,b) in enumerate(zip(L[::2],L[1::2])):
            ops[f"{region}-{i}"]=(region,a,b)
    return ops
