# CHUNK-P01: the earlier question becomes an observation policy, then a chunk
 
**Two multi-code-point units were acquired by the same trajectory.** The system reused UNI-P01's frozen operator state and its generated case fold/NFKC order question. Instead of buying more single-character transform tables, it used the question's three witness characters to choose three canonical-decomposition reads. A fourth already-registered control receipt tested whether decompositions can always be inverted. Scope-bound eligibility comes from the old verified NFC table: NFD(t)=raw and NFC(t)=t imply NFC(raw)=t; the second condition matters. No terminal values were delivered to the learner.
 
The first selected witness, ϒ, stays one code point under NFD and creates no chunk. The remaining two produce reusable rules ϒ+U+0301→ϓ and ϒ+U+0308→ϔ. A reopened worker actually applies them inside known separated fields; it reuses the original atom tables after canonical replacement and does not simply output the initial witness record. On q|ϓ|m, native NFC yields q|ϓ|m, case fold→NFKC gives q|Ύ|m, and reverse order gives q|ύ|m. The new composition changes both exact output text and the placement of a capitalization difference, and both orders really differ. These are field-scoped two-code-point chunks, **not** free text normalization, hidden segmentation of arbitrary strings, or discovery of the supplied canonical equivalence rule.
 
| Arm | New admitted chunks | New endpoints exact / wrong / refused | Old endpoints exact | Acquired observations | Exclusion U+0344 |
|---|---:|---:|---:|---:|---|
| Indexed | 2 | 6 / 0 / 0 | 22/22 | 4 | Refused |
| Exact ordinary | 2 | 6 / 0 / 0 | 22/22 | 4 | Refused |
| No reinvestment | 0 | 0 / 0 / 6 | 22/22 | 0 | Refused |
| Fixed lexical probes | 0 | 0 / 0 / 6 | 22/22 | 4 | Refused |
| Stale-probe scope | 1 | 3 / 0 / 3 | 22/22 | 4 | Refused |
| Blind inverse | 3 attempted, 1 invalid | 6 / 0 / 0 | 22/22 | 4 | Wrong |
 
All six completed new endpoints have correct outputs and correct order inequality, independently compared in ICU. Positions and repetition vary but only two independently acquired chunks are counted; scopes share the same bounded Greek family. The old 22 are validated historical cases replayed from pinned data to measure retention, **not** 22 new tasks. All models refuse e+acute, which is legal to ask but not covered by either admitted chunk. U+0344 has a legitimate NFD decomposition but is not an NFC fixed point: always inverting NFD emits an invalid NFC result. The wrong-epoch authentic value is paid but not granted, preserving the other chunk. Fixed and zero-purchase arms are controls, not the strongest method. Exact ordinary inverse bookkeeping gets the same result from the same information.
 
Indexed/ordinary each use 4 fresh actual native scalar reads (14 UTF-8 output B), 274 B acquisition IPC, 6,690/6,692 B additional broker IPC. Through both stages the corresponding metered broker totals are 124,249/124,253 B, comprising 3,375 reused prior scalar calls plus four new calls; not a cold free build. Mounted snapshot 55,924 B, including prior tables, proposals and checked extension. Mounted snapshots are tracked independently rather than counted as IPC. Native scoring, replay and host setup are separate. The full-source ordinary native Unicode routine is a reference with different access and no need to reacquire these tables; no practical exclusive efficiency claim.

## Reproduce
 
Freeze 01cb7c088e9c9571f9f4ca6eed2ed640fbf0c3a3, UTC 2026-12-01 on Linux, native CPython UCD 15.0.0 + separate libicuuc.so.76 audit; prior UNI-P01 raw SHA pinned in the loader and verified again independently. Current 41,256 B byte-exact replay, SHA-256 aeaad6141476a475953f5e1de5b58ee96110b374eac9820522279a7094e40a18. Trial/replay 0.37/0.37 s wall, audit 0.05 s. From p01: `ulimit -v 524288; export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1; timeout 90s python trial.py >primary.json; timeout 90s python audit.py primary.json`. [Frozen registration](p01/REGISTRATION.md), [raw](p01/results/primary.json.xz.b64), [independent recomputation](p01/results/audit.json), [digests](p01/results/sha256.txt). [Normative context](https://www.unicode.org/reports/tr15/#Concatenation). No E5 or general language model inference.

Next opportunity: try a genuine re-abstraction on three or more positions by learning whether relative combining-class order or a blocking relation changes the callable behavior of these acquired chunks. Keep unequal/equal class countercontrols and an equivalently informed exact ordinary implementation. Do not simply add more independent two-code-point table rows.
