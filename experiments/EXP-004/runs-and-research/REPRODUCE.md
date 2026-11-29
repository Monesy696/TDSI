# 复现

从 GitHub 冻结提交 `cc74e2ff3c856b971c84ee7fe843d19795253ac8` 新建独立 worktree。使用 Debian x86_64、/usr/bin/python3、bubblewrap、libseccomp.so.2。不要在无用户或 PID namespace 环境降级后声称隔离通过。

```sh
export PYTHONDONTWRITEBYTECODE=1
d=experiments/EXP-004/runs-and-research/W00/gate
timeout 30s /usr/bin/python3 "$d/run.py" > /tmp/W00-GATE-001.json
```

临时路径和物理时长、RSS 不要求逐字节重现。归档校验在实验目录的 results 中。
