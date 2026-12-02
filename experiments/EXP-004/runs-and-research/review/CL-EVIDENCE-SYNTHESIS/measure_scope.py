"""Read-only accounting eligibility and a bounded ordinary-child control."""
import json
from pathlib import Path
import resource
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"W00"/"gate"))
import run as iso

BENIGN=r'''
import json, resource, subprocess, sys
json.loads(sys.stdin.readline())
use='''+repr('''
import json, resource, time
payload=bytearray(8*1024*1024)
for i in range(0,len(payload),4096): payload[i]=1
start=time.process_time_ns()
while time.process_time_ns()-start<120_000_000: pass
print(json.dumps(dict(cpu_ns=time.process_time_ns()-start, rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
''')+r'''
jobs=[subprocess.Popen([sys.executable,"-IS","-c",use],stdout=subprocess.PIPE,text=True) for _ in range(2)]
records=[]
for p in jobs:
    v,_=p.communicate(timeout=2)
    assert p.returncode==0
    records.append(json.loads(v))
print(json.dumps({"helpers":records}),flush=True)
'''

def main():
    paths=[Path("/sys/fs/cgroup")/s for s in ("cpu.stat","memory.peak","cgroup.subtree_control")]
    env=dict(cgroup=(Path("/proc/self/cgroup").read_text().splitlines()),
             mounted=any(" /sys/fs/cgroup " in a for a in Path("/proc/self/mountinfo").read_text().splitlines()),
             files={p.name:p.exists() for p in paths})
    worker=[]
    with tempfile.TemporaryDirectory() as d:
        iso.HERE=Path(d)
        (iso.HERE/"learner.py").write_text(BENIGN)
        before=resource.getrusage(resource.RUSAGE_CHILDREN)
        start=time.monotonic()
        iso.child({},worker.append)
        wall=time.monotonic()-start
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
    assert len(worker)==1 and len(worker[0]["helpers"])==2
    assert all(h["cpu_ns"]>=120_000_000 for h in worker[0]["helpers"])
    print(json.dumps(dict(eligibility=env,worker=worker[0],
                    parent_reaped_cpu_delta_s=(after.ru_utime-before.ru_utime)+(after.ru_stime-before.ru_stime),
                    wall_s=wall,group_accounting_verified=False),indent=2,sort_keys=True))

if __name__=="__main__":main()
