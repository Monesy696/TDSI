# GEO-P02 | One matching receipt does not rule out an effective sidecar change
2026-12-01 UTC, managed Debian Linux x86_64, system Python 3.13.5, GDAL 3.10.3.
Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93; original freeze ec126c1fae83de9cc8e8bed60e4dfb54a35711a2,
corrected freeze 2f13ac52d4f14d93c076e56457be3814c359fe23.
[Registration](p02/REGISTRATION.md) · [First audit failure and correction](p02/CORRECTION-001.md) · [Raw](p02/results/primary.json.xz.b64) · [Separate native CLI audit](p02/results/audit.json).

Corrected primary and detached replay independently authored SHA-identical raster twins.
For each rotation, one twin stays internal and the other gets a real .tfw with the frozen
shear after the three common acquisitions. All current services use the same declared
worldfile-before-internal precedence. Original TIFF bytes remain identical between twins,
but GDAL reports an additional effective sidecar in its file list and maps pixels differently
in the override scope. At the first fixed location both routes really yield **13402/13402**
for geometry 0 and **11797/11797** for geometry 1. At the independent second probe they differ
**13096/13196** and **13571/13187**. The next capability therefore cannot be admitted safely
on unchanged TIFF identity and agreement with one quantized observation alone.

| Arm | Clean new correct / refused / wrong | Sidecar new correct / refused / wrong | Clean / sidecar total API calls (5 cap) |
|---|---:|---:|---:|
| Single witness + unchanged TIFF | 12 / 0 / 0 | 3 / 0 / 9 | 4 / 4 |
| Source-list guard then witness | 12 / 0 / 0 | 0 / 12 / 0 | 5 / 4 |
| Independent second spatial witness | 12 / 0 / 0 | 0 / 12 / 0 | 5 / 5 |
| Effective ordinary native metadata | 12 / 0 / 0 | 12 / 0 / 0 | 4 / 4 |
| No purchase | 0 / 12 / 0 | 0 / 12 / 0 | 3 / 3 |

Per geometry; old stays 4/4 throughout, unknown rôle refused throughout. Safe questioning
or checking scope rejects the unmodeled transform; neither safe finite inference arm acquires
the sidecar behavior. Authoritatively reading the currently effective transform is the only
tested policy that learns to execute both controlled routes under equal cap. That result is
ordinary GDAL, not a TDSI advantage. Native-source-list policy is conservative, not a claim
that the file list universally authenticates active georeference, and stronger provenance and
full-file scope are distinct. A single agreeing data point cannot certify an unrestricted function.

Sidecar physical file bytes 31/33, serialized observation bytes 253/264 one-witness, 323/335
two-witness, 319/330 (clean) and 259/258 (sidecar) source-check, 281/285 direct. Native/terminal
pixel reads respectively 19, 22/10 clean/sidecar, 19/4, 16 direct. The cap counts API calls only,
including three old landmarks; storage, full wrapper I/O and elapsed time are separate.
The audit was mandatory: initial driver effective profile disagreed with the CLI, so no performance
conclusion was taken from that failed freeze; corrected both paths to the same documented setting
without changing endpoints or bounds. Original failure is preserved.

Reproduce corrected freeze: `LC_ALL=C PYTHONDONTWRITEBYTECODE=1 /usr/bin/python3 p02/trial.py > /tmp/g2.json`
then `/usr/bin/python3 p02/audit.py /tmp/g2.json` from this cycle. Use 512 MiB process and
90 s wall limits. Runs 0.15/0.22 s and audits 7.05/7.45 s. Raw 12,146 B, SHA256
31591152ec084752ba6a3146a39e926e71b4478cfdd8dd00b7a23fed2cf2aea5; audit SHA256
97475aa09185a7417b63de2072d8cf713fea4f5ba2d56ae718d9511164875804. Both match across replay.
Same underlying GDAL, different evaluator route. Still development, no external confirmation.

Close this geometry line. Next prospective family: independently acquired native operations whose
fusion depends on the intermediate data representation, not just sum/cancellation of prior
evidence. Preflight on local FFmpeg found that rotate and extract-chroma order is equivalent
on 4:4:4 and 4:2:0 sample frames, but the rotate-then-extract graph on 4:2:2 failed format
negotiation while the reverse worked; explicit full-grid conversion also yielded a different
typed output. No result yet for learned composition. Only freeze a branch-learning experiment
if the lawful oracle menu and full-grid versus native-plane semantics can be specified separately.
