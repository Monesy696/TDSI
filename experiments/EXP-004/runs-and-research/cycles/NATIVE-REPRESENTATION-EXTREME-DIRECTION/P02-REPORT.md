# DYADIC-P02 | Preserve the needed information, not necessarily the raw representation
2026-12-01 UTC, managed Debian x86_64, Python 3.12.14, zlib 1.3.2.
Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93; freeze 659b03309eb05f4930f4eb1b75cbef644a609b2b.
[Registration](p02/REGISTRATION.md) · [Raw checkpoint/decision logs](p02/results/primary.json.xz.b64) · [Exact audit](p02/results/audit.json).

For this contract, removing only positive length is sound: multiplying by a positive
scalar does not change either normalized direction or determinant sign. Opposite
rays stay distinct. The bounded file format records primitive signed coprime pairs
or a compact exact floating representative, with slot/alias framing charged.
Each checkpoint was actually written, fsynced, and opened by two fresh processes
(one legitimate and one wrong scope). Children get reference vectors and record IDs,
not the original source. Three fixed 24-source families; actual serialized cap = 192 B
including index/length metadata and format tag. We report successful correct **old
directions** and distinguish wrong signs **among answered queries** from refusals.

| Checkpoint | Repeated rays: old / 24, B | Unique rays: old / 24, B | Mixed extreme: old / 24, B |
|---|---:|---:|---:|
| Signed ray varints | 24, 82 | 20, 184 | 12, 112 |
| Ray/packed exact hybrid | 24, 82 | 20, 184 | 12, 184 |
| Ordinary exact semantic dedup + packed representative | 24, 166 | 8, 172 | 8, 172 |
| Ordinary zlib on indexed binary64 pairs | 21, 191 | 23, 191 | 19, 192 |
| Uncompressed original pairs | 8, 172 | 8, 172 | 8, 172 |
| Rounded directions only | 8, 172 | 8, 172 | 8, 172 |

Exact arms have zero wrong signs, three exact sign queries for every retained direction.
Rounded-only falsely gives four mixed extreme signs even while those old directions pass.
No arm answers a wrong-scope request. Repeated data has six separate oriented classes
after 24 inputs: both exact quotients recover every record, 82 B vs 166 B for
ordinary semantic packing. The 84-B difference is a codec choice, not an exclusive
algorithmic advantage. On the unique and mixed cohorts, plain ordinary zlib retains
**more** than either ray policy. Byte budget alone does not establish universally
preferable representation. Mixed rays reach 2,094 bits in one GCD-reduced coordinate,
with an attempted record up to 302 B, so ray-only keeps no extreme entries at all;
hybrid retains six extreme entries and loses six ordinary entries relative to it,
while zlib retains ten extreme plus nine ordinary. Do not treat identical total coverage
as identical retained capability profiles.

Each size is a real write of that many bytes and a same-length current read; the
separately metered wrong-scope diagnostic also reads the whole file before refusal.
No claim that filesystem write amplification, interpreter memory, temporary forecast
encodings, network or total work are bounded by 192 B. Uncompressed controls also
compute diagnostic pivot bits, so aggregate runtime is not a codec-speed comparison.
Young workload structure and first-fit order are fixed, not an optimized scheduler.
No held source is accessible to the cold worker except encoded checkpoint data.

Raw 84,754 B SHA256 6563376503cf7f5b9c23bf46da5a6de28f7c08e865a396f97329beabe8551c5f;
separate Decimal/Fraction audit SHA256 73822501459d027b0aa80fdbc7a50d6cccafe4d5ae2d2fac6a756d72d6e09b62.
Both byte-identical in the detached worktree. Primary/replay 1.25/1.20 s, audits
0.05/0.04 s. Reproduce from freeze `LC_ALL=C PYTHONDONTWRITEBYTECODE=1 python p02/trial.py > /tmp/ray.json`
then `python p02/audit.py /tmp/ray.json`, after applying the 512 MiB / 90 s boundaries.
First trial 18 paired cold checks (36 fresh child processes), independently repeated.
Limited development, no E5. No general superior retention; close local line.

Next: a less authored native task family. Debian really contains independently authored
GNU gettext catalogs. Preflight whether a pinned sourced catalog offers a lawful scoped
behavior interface and a held transfer problem where previous modular structure
can nominate a novel independently valid query, while simple direct header parse
(where equally authorized) and exact conventional periodic inference remain strong.
No native catalog result or learned capability asserted yet.
