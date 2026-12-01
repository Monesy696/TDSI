# GEO-P01 | An observed coordinate relation becomes a native compatibility sampler
2026-12-01 UTC, managed Debian Linux x86_64, system Python 3.13.5, GDAL 3.10.3.
Freeze d7561791bf78bea6b5539fb523b2da8bba3baa1c; main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93.
[Registration](p01/REGISTRATION.md) · [Raw](p01/results/primary.json.xz.b64) · [CLI audit](p01/results/audit.json).

Four separate controlled GTiff files contain unique raster values, two rotated maps,
Area and Point tags, and native 16×16 tiling. File bytes 8,586 for Area and 8,614
for Point. Each path spends three authorized landmarks to fit the old pixel-to-world
relation. It uses that relation in a *new* composing operation, along with bounded
[GDAL half-pixel semantics](https://gdal.org/en/stable/development/rfc/rfc33_gtiff_pixelispoint.html):
find a designated world coordinate where the unchanged and shifted old mappings
produce different real pixel readings, then buy one native compatibility value and
require that only one mapping matches. Terminal calls only execute the fitted
inverse and native row/column sample, not an oracle replay. Held coordinates span
several tiles and include profile-disagreeing and invariant values.

| Arm | Authority calls (cap 4) | Old exact / 4 | Point new exact / wrong / refuse | Area new exact / wrong / refuse |
|---|---:|---:|---:|---:|
| Retained relation + active receipt | 4 | 4 | 12 / 0 / 0 | 12 / 0 / 0 |
| Exact ordinary profile discrimination | 4 | 4 | 12 / 0 / 0 | 12 / 0 / 0 |
| Native direct authorized geotransform | 4 | 4 | 12 / 0 / 0 | 12 / 0 / 0 |
| Stale numerical copy without evidence | 3 | 4 | 4 / 8 / 0 | 12 / 0 / 0 |
| Refit arbitrary affine with one landmark | 4 | 4 | 0 / 0 / 12 | 0 / 0 / 12 |
| No purchase | 3 | 4 | 0 / 0 / 12 | 0 / 0 / 12 |

Scores per file. Point changed maps produced eight truly different answers under the CLI,
so the positive transfer is not just re-labeling; Area exact stale matches do **not**
establish a new capability. Diagnostic and wrong-asset controls refused in every arm.
The equally informed ordinary profile policy intentionally uses equivalent exact
model elimination; no evidence of a unique TDSI advantage. Full native metadata
also costs one authority call when available and needs two fewer local pixel reads.
Active transferred 257 or 268 B serialized receipts; native metadata 283–288 B.
The cap meters 3+1 *API observations*, not byte or CPU cost; active used 18 local
pixel reads, direct used 16, in addition to authority work. Tile layout is native
but GDAL internal I/O, storage/maintenance, and network range transfer are not charged
or inferred from receipt serialization. Driver is trusted and can access authoring files;
the relation selector only uses the scoped callbacks and does not infer unseen tag or
truth directly. Stage 0 outputs are scored later; no external confirmation.

Primary/replay raw 18,214 B identical SHA256 acd4bdb05c5ec9aea6fbb95d11fcd3ddfc5cd8b55acc0e798026bab454ce1928,
audit identical SHA256 c07b74c8731f523d970fb925197e9fe00f7f028a6d9565631f1457d9e65a7ae0.
Runtimes 0.17/0.16 s driver, 6.52/6.68 s separate CLI audit. Both replay worktrees use
same GDAL library but different callable paths: Python fitted inverse + row/column reads,
versus geolocated `gdallocationinfo` on freshly authored exact SHA-matching files.
Reproduce from freeze with `/usr/bin/python3 p01/run.py > /tmp/g1.json` then
`/usr/bin/python3 p01/audit.py /tmp/g1.json` with GDAL 3.10.3 and `LC_ALL=C`.

One sharp remaining falsifier: bound the prospective harm of making the new model
callable from a single distinguishing receipt if the real authorized georeference
comes from a different native route. E.g., a legitimate versioned worldfile/PAM
sidecar changes the map in a way that can alias an earlier probe. Establish real
distinctive evidence by CLI first, then preregister an independent guard and an
equally informed ordinary source-aware comparator. If a natural plausible case
cannot be identified, move to an independent task rather than adding artificial passes.
