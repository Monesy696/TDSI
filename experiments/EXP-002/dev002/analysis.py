"""Summarize the frozen diagnostic, preserving per-seed and failed attempts."""
from collections import defaultdict
import hashlib
import json
from statistics import mean

def save(path,value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")

def summarize(out,attempts):
    rows = []
    baseline = {}
    for attempt in attempts:
        if attempt["status"]!="ok":
            continue
        path = out/"workers"/(attempt["name"]+".jsonl")
        records = [json.loads(line) for line in path.read_text().splitlines()]
        row = records[-1]
        assert row["event"]=="final"
        assert row["used"]==sum(row["counts"].values())<=row["cap"]
        assert row["used"]==sum(sum(r["work"].values()) for r in records if r["event"]=="task")
        rows.append(row)
        if row["cap"]==0:
            for phase,suite in row["suites"].items():
                baseline[row["seed"],row["arm"],phase] = suite
    groups = defaultdict(list)
    points = {}
    for row in rows:
        for phase,suite in row["suites"].items():
            base = baseline.get((row["seed"],row["arm"],phase))
            if base is None:
                continue
            current = {item for items in suite.values() for item in items}
            old = {item for items in base.values() for item in items}
            retained = len(current&old)
            metric = dict(seed=row["seed"],coverage=len(suite["transfer"])/20,
                          gained=len(current-old),lost=len(old-current),net=len(current)-len(old),
                          retained=retained,retention=retained/len(old) if old else None,
                          used=row["used"],left=row["left"],prefix=row["prefix"],exposed=row["exposed"],
                          cpu=row["cpu_s"],rss=row["rss_bytes"])
            metric["cost_per_net_gain"] = row["used"]/metric["net"] if metric["net"]>0 else None
            key = row["kind"],row["condition"],row["cap"],phase,row["arm"]
            groups[key].append(metric)
            points[(*key[:-1],row["seed"],row["arm"])] = metric
    curves = []
    for (kind,condition,cap,phase,arm),metrics in sorted(groups.items()):
        curves.append(dict(kind=kind,condition=condition,cap=cap,phase=phase,arm=arm,n=len(metrics),
                           **{name:mean(m[name] for m in metrics) for name in ("coverage","gained","lost","net","used","left","prefix","exposed","cpu","rss")}))
    paired = []
    for key in sorted({p[:-1] for p in points}):
        if not all((*key,a) in points for a in ("F","C-E","T-E","C-R","T-R")):
            continue
        stats = {}
        for metric in ("coverage","net","used","cpu"):
            f,ce,te,cr,tr = (points[(*key,a)][metric] for a in ("F","C-E","T-E","C-R","T-R"))
            stats[metric] = dict(CE_F=ce-f,TE_F=te-f,CR_F=cr-f,TR_F=tr-f,TE_CE=te-ce,TR_CR=tr-cr,
                                 CR_CE=cr-ce,TR_TE=tr-te,retrieval=((cr-ce)+(tr-te))/2,
                                 authorization=((te-ce)+(tr-cr))/2,interaction=(tr-cr)-(te-ce))
        paired.append(dict(key=key,contrasts=stats))
    cold = [x["coverage"] for x in curves if x["cap"]==0 and x["arm"]=="F" and x["condition"]=="static"]
    summary = dict(attempts=len(attempts),successful=len(rows),failures=[a for a in attempts if a["status"]!="ok"],
                   cold=cold[0] if cold else None,curves=curves,paired_rows=len(paired),confirmation=False)
    save(out/"summary.json",summary)
    save(out/"paired.json",paired)
    save(out/"metrics.json",[dict(key=k,metrics=v) for k,v in sorted(groups.items())])
    figure(out,curves)
    save(out/"hashes.json",{str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in sorted(out.rglob("*")) if p.is_file() and p.name not in ("hashes.json","execution.txt")})
    print(json.dumps({k:summary[k] for k in ("attempts","successful","cold","paired_rows")},sort_keys=True))

def figure(out,curves):
    palette = {"F":"#293849","C-E":"#22598a","T-E":"#8c4900","C-R":"#14746f","T-R":"#a13758"}
    panels = []
    for j,(label,measure,lo,hi) in enumerate((("Transfer coverage","coverage",0,1),("Net valid capabilities","net",-52,52))):
        x0 = 58+390*j
        x1 = x0+320
        top,bottom = 48,245
        panels.append(f'<text x="{x0}" y="25">{label}</text><path d="M{x0} {top}V{bottom}H{x1}" fill="none" stroke="#8899a7"/>')
        panels.append(f'<text x="{x0-35}" y="{top+4}">{hi:g}</text><text x="{x0-35}" y="{bottom}">{lo:g}</text>')
        for cap in (0,8000,24000,64000):
            x = x0+(x1-x0)*cap/64000
            panels.append(f'<text x="{x}" y="265" text-anchor="middle">{cap//1000}k</text>')
        for arm,color in palette.items():
            rows = sorted((r for r in curves if r["arm"]==arm and r["kind"]=="frontier" and r["condition"]=="static"),key=lambda r:r["cap"])
            coordinates = [(x0+(x1-x0)*r["cap"]/64000,bottom-(bottom-top)*(r[measure]-lo)/(hi-lo)) for r in rows]
            points = " ".join(f"{x:.2f},{y:.2f}" for x,y in coordinates)
            panels.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"/>')
            panels.extend(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="2.7" fill="{color}"/>' for x,y in coordinates)
    for i,(arm,color) in enumerate(palette.items()):
        panels.append(f'<text x="{220+i*75}" y="313" fill="{color}">{arm}</text>')
    (out/"frontier.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="820" height="330" viewBox="0 0 820 330"><rect width="820" height="330" fill="white"/><g font-family="sans-serif" font-size="13">'+''.join(panels)+'<text x="410" y="289" text-anchor="middle">Common cumulative logical budget cap</text></g></svg>\n')
