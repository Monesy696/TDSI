# 复现

从 GitHub 冻结提交 `cc74e2ff3c856b971c84ee7fe843d19795253ac8` 新建独立 worktree。使用 Debian x86_64、/usr/bin/python3、bubblewrap、libseccomp.so.2。不要在无用户或 PID namespace 环境降级后声称隔离通过。

```sh
export PYTHONDONTWRITEBYTECODE=1
d=experiments/EXP-004/runs-and-research/W00/gate
timeout 30s /usr/bin/python3 "$d/run.py" > /tmp/W00-GATE-001.json
```

临时路径和物理时长、RSS 不要求逐字节重现。归档校验在实验目录的 results 中。

第二批以 [报告所列冻结 SHA](W00/REPORT-002.md) 的新 worktree 运行：

```sh
d=experiments/EXP-004/runs-and-research/W00
timeout 30s /usr/bin/python3 "$d/gate/run.py" > /tmp/g02.json
# 换另一干净 worktree，重新运行并输出 /tmp/g02-replay.json
/usr/bin/python3 "$d/gate/audit.py" /tmp/g02.json /tmp/g02-replay.json
(cd "$d/mdl"; ulimit -f 400; timeout 15s node --max-old-space-size=128 driver.mjs > /tmp/s4.json)
/usr/bin/python3 "$d/mdl/audit.py" /tmp/s4.json
```

两套构念的源身份、时间日志与核验散列都在对应报告与 results 目录。历史复跑及原始 Git 证据入口见 HISTORY-AUDIT。

### C01

从 `6ba9081fcba8678c4aae3e3f3e3243641575d4bc` 的两个干净 worktree 各执行一次（环境同 GATE，bash）：

```sh
export PYTHONDONTWRITEBYTECODE=1
set -o pipefail
c=experiments/EXP-004/runs-and-research/cycles/C01-order-identifiability
timeout 20s /usr/bin/python3 "$c/controller.py" | head -c 409600 > /tmp/c01-primary.json
test "$(wc -c < /tmp/c01-primary.json)" -lt 409600
# 第二个 worktree 写 c01-replay.json，再执行：
/usr/bin/python3 "$c/audit.py" /tmp/c01-primary.json /tmp/c01-replay.json
```

凡退出非零或触及输出上限均计失败，不把残缺记录解释成正常结果；已保留首次启动失败。

## C02-A02
在冻结 `a9de49e134fb5669647e9eee4a939c29d478bb69` 的两个独立工作树分别运行 `timeout 25s python experiments/EXP-004/runs-and-research/cycles/C02-relational-composition/controller.py | gzip -n | head -c 524288`（启用 pipefail，达到上限即无效）；每个压缩流校验后最多解压 2097152 字节且拒绝等于上限。保存为 primary.json/replay.json 后运行同目录的 `python audit.py primary.json replay.json`。要求 Linux 有登记对应的 bubblewrap、libseccomp、隔离 Python；不要用取消隔离凑通过。检查历史成品时用 `base64 -d results/primary-a02.json.gz.b64 | gzip -cd > primary.json`，replay 类似，然后复算并核对结果元数据中的 SHA-256。

## C03
在冻结 `bcb6ead88ea2f19c783b08a4ea91b95336b61660` 的两个干净工作树分别运行 `timeout 40s python experiments/EXP-004/runs-and-research/cycles/C03-trust-probes/controller.py | gzip -n | head -c 524288`（启用 pipefail）。校验 gzip，撤掉压缩后写入 4 MiB 有界文件并拒绝达到上限；运行 `python audit.py primary.json replay.json`。或将归档各 `*.json.gz.b64` 用 `base64 -d | gzip -cd` 复原并对照元数据 SHA-256。需要 W00 已登记版本的隔离工具。不把重放当独立世界。

## C04
在冻结 `a9deb5094c40adc455b86fd761b12706d0e4dbc1` 的两个干净工作树分别运行 `timeout 40s python experiments/EXP-004/runs-and-research/cycles/C04-cross-code/controller.py | gzip -n | head -c 524288`（启用 pipefail）；gzip 校验后解压 4 MiB 上限并拒绝达到上限。运行目录中的 `python audit.py primary.json replay.json`。也可将 `results/*.json.gz.b64` 用 `base64 -d | gzip -cd` 复原后核 SHA-256；环境要求与 W00 隔离工具相同。两个工件逻辑字段一致，物理开销不同。

## C05-A02
从冻结 `ddaea854b7d7e0f303b826cc28aa4e319ff92276` 在两个独立工作树分别执行 `timeout 50s python experiments/EXP-004/runs-and-research/cycles/C05-two-stage/controller.py | gzip -n | head -c 524288`，启用 pipefail，验证压缩完整性，复原有界 JSON（4 MiB，达到上限拒绝）。运行目录 `python audit.py primary.json replay.json`。保留工件可用 `base64 -d | gzip -cd` 复原并对照 `results/metadata.json`。复用 W00 受限执行工具。

## C06
从冻结 `7892f0c0de18269cd2d6c7e2a281f8338b4928af` 在两个洁净工作树分别执行 `timeout 50s python experiments/EXP-004/runs-and-research/cycles/C06-evidence-reach/controller.py | gzip -n | head -c 524288`，启用 pipefail，验证压缩完整性，复原至 4 MiB 有界文件。然后在运行目录 `python audit.py primary.json replay.json`。归档 `*.json.gz.b64` 可用 `base64 -d | gzip -cd` 还原并核对事实记录的 SHA-256。需要已有 W00 隔离通道。

## C07 optics
From a checkout of the frozen revision in the C07 report, obtain archive with `curl -fsSL --max-time 20 --max-filesize 10000000 https://causalchamber.s3.eu-central-1.amazonaws.com/downloadables/lt_malus_v1.zip -o /tmp/malus.zip` and check the SHA-256 in PREREG.md. Set R to the cycle directory. Run `set -o pipefail; timeout 45s python "$R/controller.py" /tmp/malus.zip 2>primary.stderr | gzip -n | head -c 524288 >primary.json.gz`, require exit 0, empty stderr, bytes below cap and valid gzip. Repeat in an absolute-path clean detached worktree at the same SHA for replay. Decode both (size below 4 MiB) then `python "$R/audit.py" primary.json replay.json /tmp/malus.zip`. Archived raw copies use `base64 -d FILE | gzip -dc`. Check `results/SHA256SUMS`; replay physical data need not match from run to run.

## C08 gas drift
Open the author's archive from the C08 preregistration and verify SHA-256 (10,118,308 bytes). In a checkout of the frozen revision, set R to its cycle directory and run `set -o pipefail; timeout 45s python "$R/controller.py" /tmp/shift.zip 2>primary.stderr | gzip -n | head -c 524288 >primary.json.gz`. Require zero exit, empty stderr and valid gzip below the cap; repeat once in clean absolute-path detached worktree. Decode JSON (below 4 MiB) and run `python "$R/audit.py" primary.json replay.json /tmp/shift.zip`. Archived raw copies are `base64 -d FILE | gzip -dc`; audit ignores physical timing. Compare results/SHA256SUMS.

## C09 graph persistence
Check out the freeze in the C09 report. Set R to cycle directory; run `set -o pipefail; timeout 55s python "$R/controller.py" 2>primary.stderr | gzip -n | head -c 524288 > primary.json.gz`. Require zero exit, empty stderr, valid gzip under cap. Repeat in an absolute-path detached worktree for replay. Decode both JSONs under 4 MiB and run `python "$R/audit.py" primary.json replay.json`. Reports may differ on physical times. Optional descriptive breakdown: `python "$R/posthoc.py" primary.json`. Raw base64 archive files are decoded via `base64 -d FILE | gzip -dc`.

## C10 reinvestment
Use frozen revision in C10 report. Set R to the cycle directory; run `set -o pipefail; timeout 55s python "$R/controller.py" 2>primary.stderr | gzip -n | head -c 524288 >primary.json.gz`. Require zero exit, empty stderr, and gzip below the cap; repeat in clean absolute-path detached worktree. Decode JSONs under 4 MiB then `python "$R/audit.py" primary.json replay.json`. Archived raw files use `base64 -d FILE | gzip -dc`. Timing/RSS need not match.

## C11 callable DAG node
Use C11 frozen commit. Set R to cycle directory and run `set -o pipefail; timeout 65s python "$R/controller.py" 2>primary.stderr | gzip -n | head -c 524288 >primary.json.gz`. Repeat in clean absolute-path detached worktree; require exit 0, empty stderr and gzip under cap, decode JSON under 4 MiB. Run `python "$R/audit.py" primary.json replay.json`. Optional descriptive check: `python "$R/crossed.py" primary.json`. Decode archival raw with `base64 -d FILE | gzip -dc`.

- C12: [local revision](cycles/C12-local-revision/REPRODUCE.md): run fixed code on original + clean detached worktrees; versioned-call truth independently recomputed from archived records.

- C13: [usage-directed learning](cycles/C13-use-directed-growth/REPRODUCE.md), fixed online budget and independently executed typed routes; preserve all terminal opportunities and null tape.

- C14: [latent reactivation](cycles/C14-latent-reactivation/REPRODUCE.md), frozen archive evidence and adapter examples with independently executed results.

- C15: [capped archive](cycles/C15-capacity-admission/REPRODUCE.md), independent capped-snapshot, choice-table and contract-output audit.

- C16: [relation nomination](cycles/C16-relation-nomination/REPRODUCE.md), A01 failure and A02 original plus detached replay.

- C17: [recursive derived interface](cycles/C17-derived-interface/REPRODUCE.md), verifies C16 archive SHA and actual lower calls.

- C18: [scoped dependent revision](cycles/C18-dependent-revision/REPRODUCE.md), uses C17 archive and three isolated checkpoints.

- C19: [shared ledger](cycles/C19-budget-growth/REPRODUCE.md), preserves partially and fully acquired charters and invalid debits.

- C20: [incomplete authenticated scope](cycles/C20-imperfect-scope/REPRODUCE.md), preserved clean/missed paired transcripts and branch freeze.

- C21: [typed relation discovery](cycles/C21-typed-relations/REPRODUCE.md), frozen fitted orientations, full fixture and witness oracle.

- C22: [recursive typed views](cycles/C22-recursive-typed-view/REPRODUCE.md), frozen learned C21 lineage, fused and joint re-derivation, audit-only correction.

- C23: [stored disagreement query](cycles/C23-question-object/REPRODUCE.md), matched menu controls and outside-class outcome.

- C24: [real-source Chinook catalog](cycles/C24-catalog-transfer/REPRODUCE.md), license, sparse numeric projection, full source mask check.

- CL-DEV-001 P0: [paid trajectory and terminal isolation](cycles/CL-DEV-001-P0/REPRODUCE.md).

- C25: [Chinook disambiguation](cycles/C25-chinook-questions/REPRODUCE.md).

- CL-DEV-001 continuous: [same-snapshot four arms and change scopes](cycles/CL-DEV-001-CONTINUOUS/REPRODUCE.md).

- [M01 同账门控双跑及独立复算](cycles/CL-SHARED-OBSERVATION/REPRODUCE-METER.md)，不是能力确认。

- [M02 同账生长：运行、原始校验和复算](cycles/CL-SHARED-OBSERVATION/REPRODUCE-GROWTH.md)。

- [延迟证据小预检](cycles/CL-DELAYED-EVIDENCE/REPRODUCE-PRECHECK.md)，不是主比较。

- [D1-R1 主比较及必要性回归复现](cycles/CL-DELAYED-EVIDENCE/REPRODUCE-D1.md)。

- [D2 独立 Git 事件语义复验](cycles/CL-DELAYED-EVIDENCE/REPRODUCE-D2.md)。

- [L01 持久缺口门控复现](cycles/CL-LAU-WAKE/REPRODUCE-GATE.md)。

- [L02 持久缺口到真实目录能力](cycles/CL-LAU-WAKE/REPRODUCE-L02.md)。
