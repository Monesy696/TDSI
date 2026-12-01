# CSV-P01: an observed failure causes local stateful representation repair

**The old flat parser fails where quoting matters; local observation changes the representation without losing plain records.** Two authored native scopes: comma/double-quote/strict and semicolon/apostrophe/permissive. Each scope acquires its old separator from three actual legal reads on flat records, then qualifies on three distinct ordinary records including empty interior fields and whitespace. This is not an independently designed dataset or a general parser-learning claim.
 
Each learner sends both legal candidate quote-shaped contrasts for its learned separator. Only one violates its flat prediction in each scope. For example, a real comma reader returns two fields for the double-quoted comma case where flat split predicted three; the analogous apostrophe case stays flat. The semicolon scope reverses the marker finding. From the counterexample the learner identifies the newly contextual symbol and constructs a refined parser with an enclosed-span state and pending-closing state. It then makes four native experiments that separately establish local edits: doubled quote treatment, end of record while enclosed, text after a closer, and quote inside unquoted text. Strict and permissive variants get different policies for the end and trailing-data branches. The transition layout, action primitives, candidate quote glyphs, and valid query boundaries are provided; no complete dialect or outcome is supplied to opaque arms. Thus the run supports scoped refinement with primitive edits, not discovering arbitrary state topology by itself.
 
| Arm | New exact / wrong / refused, each scope | Fresh reads / scope |
|---|---|---:|
| Local repair / ordinary exact | 8 / 0 / 0 | 6 |
| Old flat split | 1 / 7 / 0 | 0 |
| Guarded old | 0 / 0 / 8 | 0 |
| Shallow quote-only repair | 3 / 0 / 5 | 2 |
| Authentic expired escape witness | 6 / 0 / 2 | 6 |
| Format options supplied | 8 / 0 / 0 | 0 |
 
Both mature same-information methods execute 16/16 total fresh calls across the two scopes, including three correct native error predictions in the strict scope; these are not blanket refusals. The six old endpoint calls remain correct. The empty record and embedded newline are outside the declared caller scope and refused, not claimed to be inherently invalid CSV. When the escape witness is authentic but expired, the reopened program refuses the two dependent cases and keeps six fresh answers, showing observable selective non-admission. The exact ordinary baseline filters all sixteen primitive edit assignments by native results, rather than using the factored property of each local probe, and obtains the same program and outcomes. No relation to a named winner menu, but this does not show independent advantage. Providing authoritative dialect parameters also solves both scopes without any fresh learning.
 
Each matched arm uses three old and six new native calls per scope. Native serialized result bytes 144/157 respectively including old; application broker IPC 1,597/1,599 B indexed and 1,599/1,601 B exact ordinary (strict/permissive). Mounted final states 99/97 B. Native independent evaluation and source setup are separate, overheads not pooled. Full-input option supplied arms are not matched on knowledge. Scope-limited oracle measurements and lineage are distinct from generic CSV/RFC support.

## Reproduction
 
Freeze f121adaec1513c88c7e59df591a8986784f38510; isolated Linux, UTC 2026-12-01. Native CPython 3.12.14; separate native CPython 3.13.5 independently recomputes old, terminal and acquisition replies and checks the old prediction failure. 15,042 B raw exactly matched detached replay, SHA-256 1a9693b6b59a18db0d996e090353ca34c7f9f626252d1b4e3704bf42a9abf09b. Primary/replay 0.95/0.80 s, audit 0.04 s, 90 s/512 MiB wrapper caps. In p01: `ulimit -v 524288; export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1; timeout 90s python trial.py >primary.json; timeout 90s /usr/bin/python3 audit.py primary.json`. [Registration](p01/REGISTRATION.md), [raw](p01/results/primary.json.xz.b64), [audit](p01/results/audit.json), [digests](p01/results/sha256.txt), [native format semantics](https://docs.python.org/3/library/csv.html#dialects-and-formatting-parameters).
 
Stop these two configured cases. Next ask whether a compact contextual state topology can itself be derived from continuation behavior rather than being supplied as a fixed set of roles. Compare a strong existing finite-state learning method and document unidentifiability, state bounds, and costly probes before making any more elaborate discovery claim.
