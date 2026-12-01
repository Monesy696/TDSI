# BYTE-P02 | A real restart removes the probe reinvestment margin
2026-12-01 UTC · Linux x86_64, CPython 3.12.14, jsonschema 4.26.0.
Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93; freeze c3e8aba32e7dd70ea725665f7296ac8a4562f063 before label execution.
[Registration](p02/REGISTRATION.md) · [Ledger and raw packets](p02/results/primary.json.xz.b64) · [Separate native replay scorer](p02/results/audit.json).

A paired accounting intervention, not fresh generalization: same P01 native
object and array contracts, common cost 1,665 B, cap 2,181 B. The initial process
exits; a new isolated Python interpreter (`-I -B`, not a filesystem sandbox)
accepts only role-scoped frames and admitted old/new artifacts. The driver hosts
the receipt learner, but the restarted worker code does not import or open the driver's fixtures. The child computes old artifact hash at restore; fresh native authority
and probe scoring both use the installed native library. No labels enter its
control frames. Costs are actually read or written packet bytes, not all system
costs; the old checkpoint is flushed and fsynced, then reopened separately.

| Arm | Whole logical bytes W0 / W1 | Native paid probes | Old exact / refused | New exact / refused |
|---|---:|---:|---:|---:|
| Plain snapshot + probe | 2,174 / 2,175 | 3 | 0 / 6 | 0 / 8 |
| Plain snapshot + direct | 2,159 | 0 | 0 / 6 | 8 / 0 |
| zlib snapshot + probe | 2,158 / 2,159 | 3 | 6 / 0 | 0 / 8 |
| zlib snapshot + direct | 2,143 | 0 | 6 / 0 | 8 / 0 |
| Digest only + probe | 1,820 / 1,821 | 4 | 0 / 6 | 8 / 0 |
| Digest only + direct | 1,777 | 0 | 0 / 6 | 8 / 0 |
| Old source re-read + probe | 2,174 / 2,175 | 3 | 6 / 0 | 0 / 8 |
| Old source re-read + direct | 2,159 | 0 | 6 / 0 | 8 / 0 |
| Drop old + probe | 1,756 / 1,757 | 4 | 0 / 6 | 8 / 0 |
| Drop old + direct | 1,713 | 0 | 0 / 6 | 8 / 0 |

All counts per world, zero wrong non-refused answers. The plain arm spends 446 B
writing but cannot afford its reopen; digest spends 32+32 B and carries no executable
model. Ordinary zlib spends 215+215 B and saves 16 B over re-reading 446 B; that
leaves 22–23 B, short of the fourth receipt's 29 B admission quote, so no restarted probe arm both preserves
old and returns the new callable. Losing old and completing new is not dual growth.
Direct authorized 48 B schema is again the strongest option: both rebuild routes
succeed, and ordinary compressed direct is the lowest measured dual-success cost
among restarted arms. This does not support a distinct TDSI advantage. An old
checkpoint could be optimally scheduled differently or encoded better; this is a
result for those frozen codecs, a one-restart lifetime, and unchanged cap.

40 completed child processes per execution, two per arm. Overall primary/replay
wall 3.37/3.27 s; cumulative user CPU 3.04/2.91 s, sys 0.34/0.36 s.
Primary child peak RSS 18,808 KiB (largest child, not sum). Each execution
used 38,594 B of stdin and 3,979 B of stdout across all children, of which
12,172 stdin B are separately tagged model artifacts, already represented in
the declared acquisition/checkpoint boundary. Do not interpret these counts as
disk traffic; CPU and IPC are not sunk-byte proxies.

Raw 75,760 B SHA256 9c0c12bb6f04f74c22d5426bddd65782f49910aafd909c828221c9a46b61fdc1.
Detached result byte-identical; separate ledger and native `iter_errors` audit
byte-identical, SHA256 2bb8133cd5b0a5a9c7a850ae7a86273e646d85d8a7a547d44e10c4e418fb0b69.
At freeze run `LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1 timeout 60s python p02/run.py /tmp/byte2.telemetry.json > /tmp/byte2.json`, then
`python p02/audit.py /tmp/byte2.json` from this cycle. Same native library and instances,
separate scorer method and worktree, no external confirmation or E5. No newly
qualified contract beyond P01; the exact old reconstruction is a measured survival
operation. Close this local cost line rather than adjusting the cap to recover a gain.
