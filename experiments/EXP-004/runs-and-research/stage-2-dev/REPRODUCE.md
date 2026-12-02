# EXP-005 开发预检复现

要求 Linux，Python 3.12（仅标准库），GNU tar/base64。无密码、外部 API 或付费依赖。从本目录运行：

```sh
d=$(mktemp -d)
for a in a0 b0 a1 b1; do
  base64 -d "evidence/raw-$a.tar.gz.b64" | tar -xz -C "$d"
done
python recalc.py "$d/a1" --repeat "$d/a1-repeat"
python recalc.py "$d/b1" --repeat "$d/b1-repeat"
python preflight.py --out "$d/new-a1"
python preflight.py --adverse --out "$d/new-b1"
python recalc.py "$d/a1" --repeat "$d/new-a1"
python recalc.py "$d/b1" --repeat "$d/new-b1"
```

原始收集分为 A0（first/recheck）和 B0（adverse/adverse-recheck），重复检查剔除运行时计时/内存波动；旧数据可复算账本，但终评有输入交集。各档案内 environment.json 提供 SHA256，用 recalc.py 自动核对。Git 历史保留 A0 启动源码与 B0 添加负控时的源码；相应本地冻结 tree 分别为 `c4c8d4fd34ff703272549db0d13ba05e65a5c49a`、`8699f7e4742d81b740ba8626c4233360ea51e2eb`。纠正版 A1/B1 树 `f6d26909ac9e280a691001aaa15e839d01771fee`；预检驱动 SHA256 `2d7397e0e1ef56297dd46890cb13e645fb759a3fd9f8e2a765b759038da6a521`。运行原始冻结命令的具体流程是：把相关 tree 用 git archive 导出到临时目录，从该目录运行，不读 PR 工作树中的未来结果。
