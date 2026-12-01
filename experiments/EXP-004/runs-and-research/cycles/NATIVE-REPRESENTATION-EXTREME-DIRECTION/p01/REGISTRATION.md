# DYADIC-P01 | Same stored unit vector can have different exact orientations
Limited controlled development. Prior FFmpeg line closed. CPython smoke on the
largest normal and smallest subnormal found two valid vectors with identical rounded
unit directions and exact nonzero cross product. That exposed pair is NOT held.
Separate previously checked native LAPACK DLASSQ reference preserves a scale and sum
of squares; see [LAPACK reference](https://www.netlib.org/lapack/explore-html/d8/d76/group__lassq_gae8f40b0a34771b4f2d9c863de3af7be5.html)
and [Python 3.12 binary floating-point functions](https://docs.python.org/3.12/library/math.html).
No dependence on a model's math oracle or on 2026 live package installation.

Freeze old contract: direction with binary64 values within max component error
3e-15 of an independently computed 180-digit Decimal reference, valid finite
nonzero dimension 2 only. Fit old norm from one native NumPy response. New
contract: orientation sign of the actual represented binary64 inputs, or refuse
nonfinite, malformed and zero directions. The two new native CPython frexp
responses identify a supplied exact-component convention; at call time compose
exact scaled integer pairs without multiplying floats or recovering hidden truth.
Equal strong ordinary arm uses native LAPACK for old direction and Python exact
Fraction arithmetic on original binary64 values. Rounded-only arm keeps the same
successful old direction but deliberately drops its source representation and computes
the cross product of stored normalized vectors. Raw NumPy/native float baseline.
A loss in rounded-only is representational, not inferred to characterize every
method consuming only approximate data. Independent scorer decodes raw IEEE bits
onto a common exact integer grid, not using the tested integer/exponent assembly;
no claims about original pre-rounded real inputs.

Fixtures frozen: 8 each moderate, tiny products, huge products, genuinely lost
components and rounded cancellation, six exact collinear zeros and five invalid
pairs. Direction scored twice per pair (each vector separately). Preserve sign,
real degeneracy, wrong, refusal, and rejected inputs separately. Keep three native
observable development acquisitions, finite hypothesis library and no adaptive
holdout inspection. Record actual payload serialization, maximum exact align shift
and encoded tuple bytes; no hardware bandwidth or all algorithmic allocation claim.
Two fixed worktrees, 90 s per driver and scorer, 512 MiB process, native library
thread counts forced to one. Record failure and at most a named measurement repair;
do not enlarge the cohort based on outcomes. No external review/E5.
