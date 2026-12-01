# DYADIC-P01 | Correct unit directions are not enough for exact orientation
2026-12-01 UTC, Debian x86_64, CPython 3.12.14, NumPy 2.3.5, system LAPACK.
Main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93; freeze 5e7d09a3b73aac2d4d5ca8f0414b5c5464788e9d.
[Registration](p01/REGISTRATION.md) · [Raw](p01/results/primary.json.xz.b64) · [Independent audit](p01/results/audit.json).

The small native fit consumes a NumPy norm observation and two CPython `frexp`
observations; it identifies L2 scaling and the mantissa/exponent convention in
the supplied grammar. New executable orientation uses both original coordinates
as exact dyadic pairs, evaluating determinant sign without float products.
A separate endpoint preserves the rounded normal direction. All learned and
rounded-only old outputs are literally identical. Nevertheless, removing the
exact components breaks 15 held orientation calls. There are eight genuinely
lost minor components and seven cancellation cases; the eighth cancellation
case has true exact determinant zero. The initial externally suggested witness
was independently reproduced in this environment, and is not itself a held case.

| Arm | Old finite direction correct / 97 | New exact sign (nonzero / 39) | New exact zero / 7 | New wrong / refused on valid |
|---|---:|---:|---:|---:|
| Native-fitted exact-component lift | 97 | 39 | 7 | 0 / 0 |
| Ordinary native LASSQ + exact Fraction | 97 | 39 | 7 | 0 / 0 |
| Same direction, discard exact components | 97 | 24 | 7 | 15 / 0 |
| Raw NumPy-normalize and floating determinant | 45 | 16 | 6 | 15 / 9 |

Invalid orientation inputs refuse exactly 5/5 in every arm. Independently
sampled valid vectors paired with invalid ones are still in the old individual
denominator. Raw old has 34 wrong plus 18 refusals; correct old refusals 5/5.
Held nonzero sign exactness is defined for **already represented binary64**,
not hidden pre-rounded real values. This result specifically demonstrates that the
old rounded representation can lose information necessary for the new contract.
A different exact ordinary representation fully explains the gain; it ties.
The two fitted conventions came from a supplied finite library, not free-form
invention of exact geometric arithmetic or general machine intelligence.

Three native acquisitions, 326 serialized receipt B (not physical transfer).
The exact-component representation stored four tuples per comparison, 79–98
serialized B, and max observed alignment 4 bits in this selected fixture.
That is not a general bound on alignment, integer allocation, total bytes, memory
or advantage against packed 32-byte raw vectors. Absolute magnitudes are not
scored. Determinant truth recovers a common dyadic integer grid from IEEE bits;
old truth uses 180-digit Decimal sqrt from the actual inputs. Ordinary LP64
LAPACK DLASSQ is genuinely called on old vector contracts, documented by
[Netlib](https://www.netlib.org/lapack/explore-html/d8/d76/group__lassq_gae8f40b0a34771b4f2d9c863de3af7be5.html).
No imported primary solver in the auditor. Primary/replay driver 0.08/0.08 s,
audit 0.03/0.03 s. Matched raw 35,162 B SHA256
1a42fbf63e14c9b998049d7236422fcff0424df3d9c6e021ea0d7fdb03bcf9d7, audit SHA256
9e5e715af3f2cd3e1563b30a54ff9f366ebcc7cdc1cc48a136efcc72a74a8197, both byte-identical.
From the freeze, `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 LC_ALL=C python p01/trial.py > /tmp/dyadic.json`
then `python p01/audit.py /tmp/dyadic.json`; 90 s / 512 MiB limits as preregistered.
Limited development E2 only.

Remaining meaningful question: can deleting *only* the positive-scale degree of
freedom preserve both exact orientation and the valid rounded endpoint while
making reuse cheaper under a real bounded serialized state? Exact normalized
integer or rational directions are ordinary-known alternatives. Test ratio
canonicalization across true duplicate scaling, opposing rays and legitimate rare
mixed extremes that can inflate key size, same storage/use constraints versus
packed originals and ordinary exact canonicalization. If adequate cost separation
cannot be derived, move to an independent family.
