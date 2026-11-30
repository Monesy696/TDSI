# NHC-P00 | 官方历史证据来源通过，但未证明原公告可用时刻

2026-11-30 UTC；荔枝托管 Linux，Python 3.13.5，主线 `42a7717dc8f18a3ee9dc82605b317c7cbe73fd93`；前序研究分支 `d6462df9789533728b987c1ae0e7305eec689153`；[冻结方法和源码](P00-REGISTRATION.md) `a32655c0f9dc63ac590588c27cdee5b5e20ac00c`。这是历史研究数据门，不是天气预报、运行建议、策略实跑或 E5。

下载并按 SHA256 固定 [NHC A-deck](https://ftp.nhc.noaa.gov/atcf/archive/2023/aal082023.dat.gz) 4,905,800 B、[NHC 最终 B-deck](https://ftp.nhc.noaa.gov/atcf/archive/2023/bal082023.dat.gz) 2,723 B。保留 Franklin AL082023 预登记的 11 个半日 ATCF 名义周期和 8 个可能预报时距。实际唯一周期-有效时刻共 87 项，都找到最终匹配；整个最佳轨迹切片有 86 个整点，不能把不同名义周期在同一有效时刻的值算成独立样本。入选记录原始行总长 32,550 B，单包 2,400 到 3,150 B（原始行含半径重复与换行，位置和风速一致后再去重；不是 HTTP、Gzip 单包或真实网络费用）。8 月 30 日 00Z 缺一项，按实保留，不插值。

相邻周期同一有效时刻及同一最终真值形成 **50 个比较**，全部至少有方向坐标或风速修订。其中绝对风速误差 17 个变小、16 个相同、17 个变大。名义时间顺序与终评不同来源这一门通过；“越新必然越可信”在该有限历史切片中被实际反例否定，但并非正式泛化或因果效应。没有运行任何学习者；未将晚发资料给早期策略，不发表能力增长效果。

**时间边界：** [NHC 公告索引](https://www.nhc.noaa.gov/archive/2023/FRANKLIN.shtml) 和 [ATCF 时间字段规范](https://science.nrlmry.navy.mil/atcf/docs/pdf/NHC_OFCL_WW3.pdf#page=6) 支持区分公告发行时钟、名义 DTG 和预报有效时刻。云端直接下载预定 11 份历史公告 HTML 均返回 403，实际用公开 ATCF 文件完成更窄的来源门；源中 `OFCO` 为 0。不能证明目前的 `OFCL` 每包就是实时首次发表文本，也不能拿 A-deck 名义周期冒充真实网络可获得时刻。此门只准进行按合约重放的**事后**历史比较。正式的真实原始发行等待或下线经济还缺可核的公告快照/发行元数据。

[原始时间和配对档案](results/primary.json.xz.b64)，[SQLite 独立字段解析与复算](results/audit.json)。分离检出重复完全同字节；17,991 B SHA256 `eabf2e0d99bf3c124824b7e1327add4e5a517817d19250caec34da0d1d993b07`。主跑/重放/复算墙时 1.056/1.018/0.603 s，各60s/512MiB上限，无收费。根目录设 `D=experiments/EXP-004/runs-and-research/cycles/EXTERNALLY-ANCHORED-ARRIVAL-BYTES`；把两份原始压缩文件放进 fixture_dir，运行 `/usr/bin/python3 "$D/run.py" fixture_dir > nhc.json`，`/usr/bin/python3 "$D/audit.py" nhc.json fixture_dir`。保存固定源摘要而非复制整个官方档案。

下一步：要测真实发行期选择，先找原始公告和可验时钟；否则明确按名义周期做离线历史验证。其可证伪的独立问题是“没有事后 BEST 的情况下，能否安全承诺某次修订变好”，不是又一次让旧输入靠缓存通过相同查询。
