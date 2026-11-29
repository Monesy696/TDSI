# 项目包与 Git 历史

交付的 `TDSI-Core-v0.1.0.zip` 包含可直接运行的 `TDSI-Core/` 目录、
`TDSI-Core-v0.1.0.bundle` 和开场说明。目录内有源码、研究记录、全部正式数据和开发试跑。
归档不包含虚构的旧版历史，也不包含完整逐字聊天；思想演进是依据可见对话的整理。

直接运行时，解压后进入 `TDSI-Core/`，照 README 的三个命令操作即可。

如果需要完整 Git 历史，在 bundle 所在目录执行：

```bash
git clone TDSI-Core-v0.1.0.bundle TDSI-Core-with-history
cd TDSI-Core-with-history
git log --oneline
```

这会得到实际提交记录和版本标签。bundle 是离线仓库文件，不是 GitHub 网络地址。
正式实验的精确代码提交在 `results/EXP-001-2026-11-29/manifest.json` 中，修复和
研究文档的后续提交可以分别检查。

本轮没有成功创建公共 GitHub 仓库。连接器没有创建仓库操作，网页入口需要登录；
因此没有可交付的公开仓库URL。后续建立远端后，可将现有历史推送过去，无需重新实现。
提出者已授权公开，不需要重新询问是否公开；只需具备可用的目标仓库和认证。

重新开始研究时，读取 CURRENT_STATE、AGENTS 和当前实验方案。若新对话无法读取
当前工作区，附上同一个最新项目包或可访问的远端仓库，避免依赖隐含聊天记忆。
