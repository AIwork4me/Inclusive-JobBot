# FIN01.2 最终报告(MinerU 四层全 GPU 执行、财务证据正确性与资格收口)

状态:进行中(工程实报,非终版)。本报告只陈述已入档证据;未决项显式标注。
证据目录:evidence/FIN001/FIN012/;索引:FIN012_EVIDENCE_INDEX.json。

## A. 执行裁决(分维度,至当前)

| 维度 | 结论 |
|---|---|
| 数据授权 | 6 项 PENDING_REVIEW 全部拒绝生效(F02 引擎实测);独立审阅人未指派(F10 阻塞);历史 B07 真实数据处理无有效授权依据 → 治理例外已记录,不追溯授权 |
| 原生 XBRL | 官方 6 实例 Arelle 独立验证 0 错误;本地验证器缺陷确认并修复(红→绿);slot-23 历史判负为误报(验证器缺陷,非样本缺陷) |
| FLASH | 未单独执行(待 F06/F07 名册运行;原生格式路径已具备) |
| BASIC | 部分建立:ocr_det/ocr_rec/table_cls/unet 走 AMDGPU EP(真实管线集成证据);layout/mfr/slanet 显式 CPU(BLOCKED,F04 调查中)→ **FULL_GPU 未达成,如实标注** |
| STANDARD/ADVANCED | BLOCKED:VLM HIP 构建需 C++ 工具链(B-005,机主决策未下) |
| 文档质量 | 246 槽评估名册草案已建(未冻结;授权/Oracle 待核) |
| 性能 | F03 诚实账:cache_dir 使冷编译 488.7s→2.76s(177×)/442.4s→3.4s(130×);单文档热态 EP 10.85s vs CPU 3.96s(EP 劣势场景已披露);F08 系统性测量未开始 |
| Agent-native | F09 未开始(B08 队列根因已定位:det 每-crop 编译成本,F03 已消除) |
| 独立评审 | 未指派;全部结论为"可受独立审阅"状态,非独立资格 |

## B. 精确 Git 状态

- 分支 `mission/fin01-2-mineru-four-tier-closure`,基 = FIN01.1 头 `0d605174` + v0.4.0 规范合并(PR #36)
- 起点 HEAD `c1d578bc`(合并提交);当前最新见 git log;全部前向提交,无 force-push
- PR #34/#35 OPEN(历史保留);#36 MERGED;本分支 PR 待 F11 开立
- 本地=远端验证于每次推送后

## C. 历史证据审计(WAVE0_HISTORICAL_AUDIT.json)

- 索引哈希:12/15 复核一致;B01/B03 为"索引建立后修订"的过期哈希(原因已录,历史未改)
- B07 66/63/3 逐项复算吻合(16/19 超时、23 XBRL)
- 全部历史观察(5/8 组件、3/8 管线 EP 路由、VLM BLOCKED、15/15 接口、B08 A/B/C)确认保留

## D. F00 主机就绪(F00_*.json)

- ROCm 10.2 用户态健全性 PASS(gfx1100,CPU 对照 8.7e-07,位级可复现)
- EP MSIX 2.2611.67.0;驱动 32.0.21030.2001(B-010:官方矩阵要求 Adrenalin 26.11.2=32.0.32029.2010)
- 无 C++ 工具链(B-005);OS 26300.9974/26H2 高于矩阵所列 25H2(信息性 B-011)
- 机主决策包:F00_OWNER_DECISIONS.md(驱动/Build Tools/独立审阅人)

## E. F01 原生财务文档正确性

- Arelle(隔离 venv、离线、SHA 绑定短路径暂存):slot-23 实例 0 错误;全部 6 官方实例 0 错误
- 根因:DetailInformationOfAirTicketTuple 声明 substitutionGroup=xbrli:tuple(Tuple 无 contextRef、合法重复);旧验证器 (QName, ctxRef or "") 键误判
- 验证器重写:taxonomy 类型化、P-等价作用域重复语义、decimals=INF 合法、NaN 拒绝、unit/嵌套事实/根精确性/定位符/远程 schemaRef 拒绝/未声明概念拒绝
- 10 类见证 20 项测试 + 遗留 8 项 + fin01 全套 184 项通过;红→绿 PREFIX/POSTFIX 在档
- v1 裁决工件因解析器缺陷虚报 → 已在工件内撤回并重做 v2(严格解析)

## F. F02 保障加固

- 确认并修复全部四类缺陷:PASS 过claim(pages>0&chars>50 / len>20)、陈旧槽复活(rc 仅在无文件时检查)、子进程恒 0 退出、聚合非原子中途覆写、B07 入口无授权门
- 新引擎:六维独立裁决、不可变尝试身份、只追加账本、原子写、身份回显强制、REUSED 标注
- 实测:SMOKE1 5/5 FATURA BLOCKED_AUTHORIZATION(attempted=0);SMOKE2 合成发票 FUNCTIONAL_OUTPUT + 诚实 NOT_ESTABLISHED 质量
- 22 项引擎负向控制(伪子进程,标注非物理证据)

## G. F03–F04 小模型执行

### F03(收官,F03_FINDINGS.md)
- 病理复现:每新形状冷编译 81–88s(热态 2–9ms)
- 干预:EP 提供者选项 cache_dir → 持久 MIGraphX 内核缓存(.mxr 落盘);行为学qualify(EP 静默接受未知选项,已披露)
- 直接路由数值等价:max 2.3e-5(容差内);填充等价**否决**(max 9.9e-1,红)
- 管线集成:det+rec 真实 basic 管线走 EP,layout 显式 CPU 带因;输出对等;冷 642.76s(一次性)/热 10.85s vs CPU 3.96s
- 框级判决:/128 snap 框数 100% 保持、偏移 ≤2.92px,但 IoU0.90@90% 门 70% 不达 → 默认 /32 精确几何;snap 降为披露选通
- 交付:受版本管理 hook v2(+安装/回滚)、预热、四个实验脚本

### F04(进行中)
- slanet:图中无静态 Tile;失败真身为 Loop+Shape 动态维度机制(PARSE_TILE 为 MIGraphX 过程名)——静态特化评估对象明确
- layout:历史 AV 复现 ✓(原始 B03 探针);**判决(F04_LAYOUT_OPT_SEED_MAP.json)**:输入分布依赖(std=1 全种子崩;mild 0.45±0.1 完好)+ **ORT 图优化级别因果**(≥BASIC 崩、DISABLE_ALL 完成于同输入同种子)→ 崩溃内核为 ORT 优化后递交 MIGraphX 的子图;可用缓解=layout 走 EP 需 ORT_DISABLE_ALL(性能代价待测);上游复现器已精确化;重序列化全前缀不崩(输出缓冲布局敏感);机制假设:数据推导 GridSample(×18)坐标 OOB
- mfr/slanet:节点账目复现完成(F04_MFR_SLANET_REPRO.json)——两者 EP 节点运行时失败→**静默 100% CPU 回退**(历史"standard layout"/"PARSE_TILE"文本即回退流程中的底层 EP 错误);EP-BLOCKED 维持;DISABLE_ALL 对 layout 同样只是 CPU 回退而非缓解(F04_LAYOUT_DISABLE_ALL_ATTRIBUTION.json);"rc=0 完成≠EP 执行"的方法教训已入档;F04_ROOT_CAUSE_REPORT.md 定稿
- 运营发现:EP 异常终止(原生崩溃或强杀)后,下一会话创建可无限期挂起直至僵死进程回收

## H. F05 ROCm 10.2 VLM — BLOCKED(B-005 工具链;配方已钉;机主决策包在案)

## I. F06 四层资格 — 策略与缓存隔离已交付(tier-policy/1 + cache-isolation 12 测试);服务/SDK/矩阵 PENDING(F05 后)

## J. F07 文档评估 — 246 槽名册草案(60×4+6,授权标注,未冻结);Oracle 契约 PENDING

## K. F08 性能与可靠性 — PENDING(持久 worker 架构方向已由 F03 数据确立)

## L. F09 Agent-first — PENDING(B08 队列根因已定位=F03 已消除的编译成本;预热+三臂计划在案)

## M. F10 数据授权 — 6 项 PENDING(审阅人未指派);合成夹具技术调试策略已记录待独立确认

## N. F11 独立保障 — 索引/负向控制/红→绿在档;独立审阅未开始

## O. 剩余阻塞

技术:layout/mfr/slanet EP 侧根因与修复(F04);VLM HIP 构建(B-005)。
授权:6 数据集审阅人(F10);名册冻结前提。
硬件/驱动:B-010 官方矩阵驱动;B-011 OS 版本差(信息性)。
运行时:EP 崩溃后楔死(需进程卫生规范);多会话不稳定(FIN01.1 已知,单组件子进程策略沿用)。
评审:全部 GO 类裁决待独立审阅。

## P. FIN02/03/04 交接 — PENDING(随 F06/F07 冻结后给出精确身份)

## Q. 开发者复现指南(当前可用部分)

1. 克隆本分支;`.runtime` 布局见 HANDOFF(FIN01.1 附录)
2. Arelle venv:`python -m venv .runtime/arelle/venv` + 安装 arelle-release(镜像)
3. 验证器测试:`python -I -m unittest discover -s tests/fin01 -p "test_*.py"`(184 项)
4. fin012 套件:`python -I -m unittest discover -s tests/fin001/fin012 -p "test_*.py"`(69+ 项)
5. hook 安装:`python scripts/fin001/install_fin012_hook.py`;激活 `FIN012_AMDGPU_ROUTE=1`
6. F02 引擎:`python scripts/fin001/f02_admission_run.py --limit N`
7. 回滚:`install_fin012_hook.py --remove`
(完整 gfx1100 冷启动指南随 F11 终版交付)
