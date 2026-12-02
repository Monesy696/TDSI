# MAVEN-P02: changing declaration order switches the joint native graph
Executed 2026-12-01 UTC in Dot Linux cloud, frozen 735210a1f51219ccb13682388663dd3c135b3f4d, main 42a7717dc8f18a3ee9dc82605b317c7cbe73fd93. [Preregistered pairing](P02-REGISTRATION.md). Maven 3.9.11 (3e54c93a704957b63ee3494413a2b544fd3d825b), built-in Resolver 1.9.24, Debian OpenJDK 21.0.13.1, original 16 POM digests pinned by P01. Task is official offline native dependency collection, not stock CLI dependency goals, deployed classpath, or class loading.

Same root name/version, packages, scope, exclusions, released POMs, resolver and Java settings; only root dependency order switched. Used separate fresh file-based caches per order. Two paired observations change, exactly the two prespecified one-side exclusions, in opposite directions:

| Where HttpCore is excluded in the authored root | httpmime first | fluent-hc first |
|---|---:|---:|
| Neither branch | Present | Present |
| Only fluent-hc | Present | Absent |
| Only httpmime | Absent | Present |
| Both | Absent | Absent |

All four branch-only controls unchanged. In every joint pair, the retained shared HttpClient subtree changes to the first-declared branch; branch-only resolution still shows standalone availability from either branch when unexcluded. Native graph and independent XML serialization audit confirm the distinction. Therefore order is causal within this exact embedded engine and scope. It is not safe to grant joint presence based only on an independently viable route: evidence must track the shared intermediate selected in the joint context. A deterministic ordinary rule could explain these observations; this is no claim of new learned capability or special TDSI advantage. No generalized synthesis trial; P01 remains failed and unpromoted. Do not fudge an uncovered joint case by reading a rendered path list as evidence.

Independent replay actually called the same official native engine for all 16 cases again from a detached worktree with a different clean local cache. The 15,608 B logs agree byte-for-byte, SHA-256 77cdf585df65fb672a768bd10674aea10755d791c3cc07f6ff3fad74a586f87f. Walls 6.504 and 6.745s, child JVM heap limited 384 MiB, independent Python audit 0.027s. Package and compiler acquisition reused pins, free from Maven Central; no direct network from the resolver. [Raw](p02/results/primary.json.xz.b64), [audit](p02/results/audit.json), [checksums](p02/results/sha256.txt). To reproduce from p02: `timeout 90s python trial.py PINNED_ASSET_DIR NONEXISTENT_RUN_DIR >primary.json; python audit.py primary.json`. Full Maven CLI parity remains not run (prior plugin bootstrap failed DNS). One distinct command-level parity test using locally verified assets may clarify scope; no need to keep increasing samples here.
