# BLOCK-P01: previously acquired chunks support a conditional ordering rule

**Scoped transfer, not another independent pair row.** The persistent learner reused the two actual CHUNK-P01 Greek pair edges on the same underlying UNI-P01 state. It inferred relative mark order from six genuinely read NFD results (both orientations against one pivot; numeric class unseen). Two NFC queries showed the two candidate blockers do not themselves combine with the starter in the measured scope. Two later NFC pilots, using the **first** admitted target mark, selected exactly one of three predeclared blocking models: ignore blockers, block after any preceding mark, or block on an equal-or-higher-class preceding mark. The second target mark was never used in either full pilot. Its relative class was related to the first target, which permits extending the selected behavior to the old second pair edge.

For example, U+0300 (grave) can prevent an immediately later acute from combining with ϒ. U+0323 (dot below) is lower in the observed ordering and doesn't prevent that composition. With the independently stored diaeresis chunk, the terminal experiment reproduced the corresponding contrast without observing its full triple during fitting: NFC(ϒ + grave + diaeresis) remains separate, while NFC(ϒ + diaeresis + grave) becomes ϔ + grave. Lower-class dot below gave ϔ + dot below in both raw orders. ICU separately recovered classes 230/230/230 vs 220 after fitting; the learner did not access that numeric table.

| Arm | Exact / wrong / refused on 8 new calls | Previously qualified CHUNK replay (6) | Paid native reads |
|---|---:|---:|---:|
| Indexed | 8 / 0 / 0 | 6/6 | 10 |
| Exact ordinary | 8 / 0 / 0 | 6/6 | 10 |
| Never block | 6 / 2 / 0 | 6/6 | 10 |
| Always block | 4 / 4 / 0 | 6/6 | 10 |
| No full preview | 0 / 0 / 8 | 6/6 | 8 |
| Stale bridge | 0 / 0 / 8 | 6/6 | 10 |

The primary 8 are four terminal raw arrangements of the second mark and two types of blockers, each measured both individually and in a new repeated frame. These are four arrangements of **one** scoped transferred program, not eight newly formed capabilities or independent languages. Unknown blocker and two-competing-target cases refuse in all arms. Older six calls replay both directional outputs as well as canonical form; the earlier UNI-P01 22 validations are carried by provenance, not executed again in this cycle. No full hypothesis beyond the three supplied templates was searched. A stale receipt costs observation but is denied, so the rule remains learned for the first mark and transfer to the second is unavailable. The exact ordinary implementation uses the same relation data and compares explicit ranks/input positions; outcome and observations tie. The full Unicode implementation or standard-aware solver with complete class/compose access solves directly; the measured comparison masks access to these tables. No TDSI-only or practical speed advantage.
 
Indexed/ordinary each spend six NFD plus four NFC reads for 42 UTF-8 value bytes, 2,505/2,507 additional metered IPC B; final loaded snapshot 55,782 B. Across the two prior phases and this one, cumulative counted IPC 126,754/126,760 B, of which the prior phases are reused (3,379 previous actual scalar observations; 3,389 with this batch, not reissued). Counts do not price host compilation, terminal observers, caches, or wall time as evidence. All named alternatives and refusals preserved.

## Reproduce

Freeze 782c1e7f9b071ca6614a41b7057140a330a3779b, run 2026-12-01 UTC on Linux (native CPython UCD 15.0.0; independent libicuuc.so.76 audit). [Normative context](https://www.unicode.org/reports/tr15/), [registration](p01/REGISTRATION.md), [raw](p01/results/primary.json.xz.b64), [independent recomputation](p01/results/audit.json), [digests](p01/results/sha256.txt). From p01: `ulimit -v 524288; export LC_ALL=C PYTHONHASHSEED=0 PYTHONDONTWRITEBYTECODE=1; timeout 90s python trial.py >primary.json; timeout 90s python audit.py primary.json`. 16,596 B byte exact across detached replay, SHA-256 797e9d96f36f97136960ad048eff58b4b546ab0b84c625826559d7e164222b23. Actual primary/replay .44/.35 s wall, audit .05 s. No confirmation claim.
 
Close this local Greek model. Next seek an independent native task family in which state acquired once can support an autonomous choice of a new conditional question under real resource constraints. Do not add more matched Greek marks to make numbers larger, or assume the Unicode model's rules generalize. Prefer an out-of-family condition precise enough to refuse or falsify before cross-family transfer is claimed.
