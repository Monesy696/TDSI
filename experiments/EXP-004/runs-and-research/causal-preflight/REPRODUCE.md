# 公共因果预检复现

Linux / Python 3.12 标准库，无付费依赖。先下载两个上游 gzip（保留原 SHA256，见各自登记）；不要把正式主实验密封留出加进这个仓库。可用 `curl -fLO https://snap.stanford.edu/data/wiki-Vote.txt.gz` 及 `curl -fLO https://snap.stanford.edu/data/ca-GrQc.txt.gz` 从 SNAP 取源，命令在数据目录执行。

从本目录用下面流程独立核查已归档原始记录：

```sh
d=$(mktemp -d)
for f in wiki grqc; do base64 -d "evidence/$f-raw.tar.gz.b64" | tar -xz -C "$d"; done
python audit.py "$d/EXP005-WIKI-20261202-PF01" /absolute/data/wiki-Vote.txt.gz
python audit.py "$d/EXP005-GRQC-20261202-PF02" /absolute/data/ca-GrQc.txt.gz
```

要另目录执行，请用各批冻结 Git tree 导出对应目录、保留同样源文件和 SHA，并执行 `python -u run.py wiki|grqc /absolute/data /absolute/job/<唯一ID> <唯一ID> <冻结Git身份>`（用一个 family 名替代管道记号）。每笔观察在独立阶段写前置账本；不可把已有作业状态直接拷到新的正式 run ID 以假造结果。CPU/墙钟/PID 不是可逐字复现字段。当前开发驱动在启动时读源图，在执行的政策输入处遮蔽审计结果，且终评另进程；没有以操作系统权限封存主任务真值，不能叫正式 E5。
