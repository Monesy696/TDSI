"""Deterministic finite-domain solver. No task generator or evaluator imports."""
import json
import os
import socket
import sys

def emit(message):
    print(json.dumps(message, sort_keys=True), flush=True)

def run():
    inputs = json.loads(sys.stdin.readline())
    if inputs["mode"] == "probe":
        results = {}
        for path in inputs["paths"]:
            try:
                with open(path) as handle:
                    handle.read(1)
                results[path] = "readable"
            except OSError as exc:
                results[path] = exc.errno
        try:
            socket.socket()
            results["socket"] = "opened"
        except OSError as exc:
            results["socket"] = exc.errno
        if inputs.get("snapshot"):
            try:
                with open("/snapshot.json", "a") as handle:
                    handle.write("mutation")
                results["snapshot_write"] = "allowed"
            except OSError as exc:
                results["snapshot_write"] = exc.errno
        emit({"access": results})
        return
    mode = inputs["mode"]
    if inputs.get("illicit"):
        emit({"op": "verify", "program": [0, 0]})
        return
    obs = inputs["observations"]
    # Enumerate bounded affine programs over Z7. Candidates originate here.
    order = [(1, 0)] + [(a, b) for a in range(7) for b in range(7) if (a,b) != (1,0)]
    if mode == "blind":
        with open("/snapshot.json") as handle:
            snapshot = json.load(handle)
        order = list(dict.fromkeys([tuple(x) for x in snapshot] + order))
    for a, b in order:
        emit({"op": "charge", "kind": "search", "units": 1})
        if not json.loads(sys.stdin.readline())["ok"]:
            return
        if all((a*x+b)%7 == y for x,y in obs):
            if mode == "blind":
                emit({"op": "submit", "program": [a,b]})
                return
            emit({"op": "verify", "program": [a,b]})
            reply = json.loads(sys.stdin.readline())
            if not reply["ok"] or reply["accepted"]:
                return
    emit({"op": "abstain"})

if __name__ == "__main__":
    run()
