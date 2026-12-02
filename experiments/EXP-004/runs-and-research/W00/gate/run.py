"""Pre-registered W00 isolation and cumulative-budget integration harness."""
import ctypes
import errno
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
import uuid

from evaluator import accepts, truth

HERE = Path(__file__).resolve().parent
BLIND = "blind"
TEACHER = "teacher"
INTERACTIVE = "interactive"

def encoded(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()

def sha(x):
    return hashlib.sha256(encoded(x)).hexdigest()

class Ledger:
    def __init__(self, cap):
        self.cap, self.spent, self.events = cap, 0, []

    def charge(self, task, kind, cost, local):
        prev = sum(e["charged"] for e in self.events if e["task"] == task)
        allowed = prev+cost <= local and self.spent+cost <= self.cap
        self.spent += cost if allowed else 0
        self.events.append(dict(task=task, kind=kind, requested=cost,
            charged=cost if allowed else 0, allowed=allowed, after=self.spent))
        return allowed

def filter_fd():
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes, lib.seccomp_init.restype = [ctypes.c_uint32], ctypes.c_void_p
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_export_bpf.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    ctx = lib.seccomp_init(0x7fff0000)
    if not ctx:
        raise RuntimeError("seccomp_init")
    f = tempfile.TemporaryFile()
    try:
        for name in (b"socket", b"socketpair", b"connect", b"io_uring_setup",
                     b"io_uring_enter", b"io_uring_register", b"ptrace", b"process_vm_readv"):
            nr = lib.seccomp_syscall_resolve_name(name)
            if nr < 0 or lib.seccomp_rule_add(ctx, 0x00050000 | errno.EPERM, nr, 0):
                raise RuntimeError(f"seccomp rule {name!r}")
        if lib.seccomp_export_bpf(ctx, f.fileno()):
            raise RuntimeError("seccomp_export_bpf")
        f.seek(0)
        return f
    except BaseException:
        f.close()
        raise
    finally:
        lib.seccomp_release(ctx)

def child_limits():
    resource.setrlimit(resource.RLIMIT_CPU, (2,2))
    resource.setrlimit(resource.RLIMIT_AS, (256*2**20,)*2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (2**20,)*2)

def child(inp, handle, snapshot=None):
    with filter_fd() as f:
        args = ["/usr/bin/bwrap","--unshare-user","--unshare-pid","--die-with-parent",
                "--clearenv","--ro-bind","/usr","/usr","--symlink","usr/lib","/lib",
                "--symlink","usr/lib64","/lib64","--dev","/dev","--dir","/tmp",
                "--ro-bind",str(HERE/"learner.py"),"/learner.py","--seccomp",str(f.fileno()),
                "--chdir","/"]
        if snapshot is not None:
            args.extend(["--ro-bind",str(snapshot),"/snapshot.json"])
        args.extend(["/usr/bin/python3","-IS","/learner.py"])
        with subprocess.Popen(args, stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            pass_fds=(f.fileno(),), text=True, bufsize=1, preexec_fn=child_limits) as p:
            row = lambda x: p.stdin.write(encoded(x).decode()+"\n") or p.stdin.flush()
            def send(x):
                row(x)
                p.stdin.flush()
            send(inp)
            for line in p.stdout:
                reply = handle(json.loads(line))
                if reply is not None:
                    send(reply)
            code = p.wait(timeout=3)
            error = p.stderr.read()
            if code or error:
                raise RuntimeError(f"child {code}: {error}")

def task(task_id, form, xs, mode, ledger, cap=60, illicit=False, snapshot=None):
    table = truth(form)
    inp = dict(observations=[[x,table[x]] for x in xs], mode=mode)
    if illicit:
        inp["illicit"] = True
    trace, accepted, submit, outcome = [], None, None, "abstain"
    queries = 0
    def handle(msg):
        nonlocal accepted, submit, outcome, queries
        trace.append(msg)
        op = msg["op"]
        if op == "charge":
            if msg != {"op":"charge","kind":"search","units":1}:
                raise AssertionError("unsupported charge")
            ok = ledger.charge(task_id,"search",1,cap)
            if not ok:
                outcome = "budget"
            return {"ok":ok}
        if outcome == "budget":
            raise AssertionError("learner continued past denial")
        if op == "verify":
            if mode == BLIND:
                outcome = "forbidden"
                return  # No verdict or Boolean acceptance returned.
            queries += 1
            ok = (mode != INTERACTIVE or queries <= 1) and ledger.charge(task_id,"query",3,cap)
            if not ok:
                outcome = "budget"
                return {"ok":False}
            valid = accepts(table,msg["program"])
            if valid:
                accepted = {"program":msg["program"],"traceSha":sha(trace)}
                outcome = "accepted"
            return {"ok":True,"accepted":valid}
        if op == "submit" and mode == BLIND and submit is None and outcome != "forbidden":
            submit = msg["program"]
            outcome = "submitted"
            return
        if op == "abstain":
            return
        raise AssertionError(f"unsupported {msg!r}")
    child(inp,handle,snapshot)
    return dict(id=task_id, mode=mode, public=inp, outcome=outcome,
                trace=trace, accepted=accepted, submission=submit)

def run():
    # The hidden file lives in the host directory and not in the child mount namespace.
    with tempfile.TemporaryDirectory(prefix="tdsi-host-") as dirname:
        hidden = Path(dirname)/"hidden.txt"
        hidden.write_text("UNIQUE-HOST-ANSWER-CANARY",encoding="utf8")
        access = []
        child({"mode":"probe","paths":[str(hidden),str(HERE/"evaluator.py"),"/proc/1/root"]},
              lambda message: access.append(message))
        assert len(access)==1
        assert access[0]["access"]["socket"] == errno.EPERM
        assert all(access[0]["access"][path] == errno.ENOENT for path in
                   [str(hidden),str(HERE/"evaluator.py"),"/proc/1/root"])
    primary = Ledger(350)
    forms = [[["add",4]],[["add",0],["add",4],["mul",1]]]
    left,right = [task(k, form, [0,1],TEACHER,primary) for k,form in zip(("T1","T2"),forms)]
    assert left["accepted"]["program"] == [1,4]
    assert left["accepted"] == right["accepted"] and left["trace"] == right["trace"]
    frozen = tuple(tuple(s["accepted"]["program"]) for s in [left,right])
    form = [["mul",0]]
    with tempfile.TemporaryDirectory(prefix="tdsi-snapshot-") as root:
        snapshot = Path(root, "frozen.json")
        snapshot.write_bytes(encoded(frozen))
        before = hashlib.sha256(snapshot.read_bytes()).hexdigest()
        frozen_test = []
        child({"mode":"probe","paths":["/snapshot.json"],"snapshot":True},
              lambda message: frozen_test.append(message), snapshot)
        assert frozen_test == [{"access":{"/snapshot.json":"readable","snapshot_write":errno.EROFS,"socket":errno.EPERM}}]
        legit = task("B1",form,[0,1],BLIND,primary,snapshot=snapshot)
        wrong = task("B2",form,[0],BLIND,primary,snapshot=snapshot)
        illicit = task("B3",form,[0],BLIND,primary,illicit=True,snapshot=snapshot)
        replay = task("B4",[["add",4]],[0,1],BLIND,primary,snapshot=snapshot)
        after = hashlib.sha256(snapshot.read_bytes()).hexdigest()
    assert after == before
    assert replay["trace"] == [{"op":"charge","kind":"search","units":1},{"op":"submit","program":[1,4]}]
    external_cases = (("B1",legit,form),("B2",wrong,form),("B4",replay,[["add",4]]))
    independent = [{"id":task_id,"verdict":accepts(truth(target),rec["submission"]),
                    "reserved_max_points":7} for task_id,rec,target in external_cases]
    assert [x["verdict"] for x in independent] == [True,False,True]
    assert wrong["trace"][-1]["op"] == "submit" and illicit["outcome"] == "forbidden"
    one = task("I1",form,[0],INTERACTIVE,primary)
    assert one["outcome"] == "budget" and one["accepted"] is None
    low = Ledger(2)
    bad1 = task("L1",[["add",1]],[0],TEACHER,low)
    bad2 = task("L2",[],[0],TEACHER,low)
    assert bad1["outcome"] == bad2["outcome"] == "budget" and low.spent==2
    assert low.events[-1]["charged"] == 0
    assert sum(event["charged"] for event in primary.events)==primary.spent
    return dict(format=1, access=access, rows=[left,right,legit,wrong,illicit,replay,one,bad1,bad2],
                external=independent, frozen_before=before, frozen_after=after, readonly_probe=frozen_test,
                primary_ledger=primary.events, primary_cap=primary.cap,
                low_ledger=low.events, low_cap=low.cap)

if __name__ == "__main__":
    started = time.monotonic()
    data = run()
    # Runtime observations are separate from deterministic results. Probe paths contain ephemeral temp names.
    data["physical"] = dict(elapsed_s=time.monotonic()-started,
        controller_maxrss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        child_maxrss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    print(json.dumps(data,ensure_ascii=False,indent=2))
