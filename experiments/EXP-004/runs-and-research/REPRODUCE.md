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
