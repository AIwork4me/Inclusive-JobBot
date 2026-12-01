# FIN01.1 最终报告 — 公共数据闭环、MinerU Agent-first AMD GPU 集成与独立保障加固

- 任务：FIN01.1（依据 FIN-001 Job Specification v0.4.0 — MinerU Agent-first Edition，PR #36 已合并，规格提交 0463d88e）
- 执行窗口：2026-12-01（单日会话）
- 证据索引：`evidence/FIN001/FIN011/FIN011_EVIDENCE_INDEX.json`（每件证据含 SHA256）
- 治理：本报告为作者自述；独立评审未指派（REVIEW_PENDING），所有数据使用授权决定均为 PENDING_REVIEW

## A. 执行裁决（分层，不合并）

| 结论域 | 裁决 | 依据 |
|---|---|---|
| C00 验证器审计 | PASS（12/12 复现，9 项修复红转绿，3 项移交后闭环） | C00_VALIDATOR_AUDIT.json |
| A00 数据权利 | 事实已按一手来源纠正；注册表 V2 = DRAFT_READY（独立数据评审 NOT_ASSIGNED） | DATASET_ADMISSION_REGISTRY_V2.json |
| A01 有效使用授权 | 门禁 PASS（fail-closed）；当前授权记录：0 条获批 | DATA_USE_AUTHORIZATION_REGISTRY.json |
| A02 数据获取 | PASS：15/15 工件物理校验（2,871,822,678 字节） | DATASET_MANIFEST_V2.json |
| A03 官方凭证标准 | PASS：9 个 XBRL 标准包 + 应用指南（magic 校验） | OFFICIAL_VOUCHER_SCHEMA_INVENTORY.json |
| A04 名册 | FROZEN：60 OCR 槽位 + 6 官方 XML 原生项，三层不混池 | FIN011_DEV_ROSTER_60.json |
| B00 主机预检 | WinML AMDGPU EP 资格 PASS；ROCm 10.2 官方驱动车道 BLOCKED（B-010） | B00_WINML_ROCM_PREFLIGHT.json |
| B01 gfx1100 金丝雀 | PASS（直注册 + 节点归属 kernel 回执 + CPU 逐位一致） | B01_AMDGPU_EP_CANARY.json |
| B02 MinerU 执行图 | PASS | B02_MINERU_EXECUTION_MAP.json |
| B03 小模型 @AMDGPU EP | PARTIAL：5/8 组件 PASS；layout/mfr/slanet 依命名根因 BLOCKED | B03_...json |
| B04 VLM @ROCm10.2/HIP | BLOCKED（无 C++ 工具链 B-005；Vulkan 替代被禁；复用配方已钉扎） | B04_...json |
| B05 流水线 | basic 档 PASS（组件路由图，零静默回退）；standard/VLM 档 BLOCKED | B05_PIPELINE_INTEGRATION.json |
| B06 Agent-native | PARTIAL→15/15 实测项 PASS（flash 档全链）；basic 档引擎项并入 B07 | B06_AGENT_NATIVE_VALIDATION.json |
| B07 60 文档准入 | 见 §J（运行完成后填入最终数字） | B07_ADMISSION_RUN.json |
| B08 A/B/C | 见 §K（检索可行性，非模型任务成功） | B08_ABC_RETRIEVAL_FEASIBILITY.json |
| 独立评审 | REVIEW_PENDING（无人可自任独立评审） | — |

未发布任何组合 GO。FIN01_HW_MINERU_AMDGPU_EP 组件级证据成立（金丝雀+3 组件+流水线）；FIN01_HW_MINERU_ROCM102_VLM_GO 不成立（B-005/B-010）；FIN01_1_PUBLIC_DATA_MINERU_AGENT_FIRST_FOUNDATION_GO 不成立（缺独立评审与 VLM 车道）。

## B. 精确 Git 状态

- 起始 HEAD：be51a312（mission/fin01-rocm102-document-admission，PR #35 head，保持不动的历史参照）
- 本次执行：单分支前向提交（本报告提交前见 `git log --oneline be51a312..HEAD`；无 force-push、无 rebase、无历史改写）
- PR 状态：#36 已合并（规格生效）；#34/#35 仍 OPEN 分层堆叠，本次工作在其 head 之上
- 规格钉扎：0463d88e（v0.4.0）

## C. 历史 FIN01 审计

§4 所列既往结果逐项按字节/磁盘复核：20 数据集=2 ADMITTED/7 RESTRICTED/11 QUARANTINED ✓；CUAD+FinQA 已下载且哈希逐一致 ✓；127,472,839 字节 ✓；510 份合同 ✓；9,200 条 QA ✓；18 官方来源 ✓；10 冒烟样例 ✓；91 项测试 ✓（本次扩至 184+）；ROCm sanity 11/11（检查项含于 HW01）✓；MinerU 学习模型 BLOCKED 与 PaddleOCR BLOCKED 历史裁决原样保留 ✓。差异一处："8 JSON Schemas" 实为 7（`contracts/FIN001/schemas/*.schema.json`），已在索引中记为差异而非改写历史。独立评审 NOT ASSIGNED 属实。

## D. A00–A05 数据闭环

- **已获取并物理验证**（本轮新增）：FATURA（断点续传 363,504,027 B）、TAT-QA（7,524,492 B，master 分支）、CORD v2 官方 HF 6 parquet（2,307,284,274 B，上游 LFS sha256 全对上=UPSTREAM_PUBLISHED）、ContractNLI（65,362,913 B；1 个含 `T:` 的 Windows 不安全成员名被拒绝解压并记录，其余 612 文件落盘）
- **权利纠正**：FinQA/TAT-QA 数据集许可=CC-BY-4.0（代码 MIT 被误作数据集许可）；Zenodo 8261508=FATURA 而非 CUAD（任务令本身误引）；OmniDocBench 仅限研究；FinanceBench/FinEval 非商业；SCID=增值税发票扫描件数据集（权利未知，维持隔离）；CFinBench 正仓=yanbinwei/CFinBench-Eval
- **缺口**：FATURA Zenodo Rights 框待可视复核（PARTIAL）；9 个非优先数据集未复审（显式 UNVERIFIED）；底层文档版权（年报/试题）发布方未声明
- **授权**：A01 门禁 fail-closed（评审独立性/工件摘要/用途/有效期六轴），已提交注册表全部 PENDING_REVIEW，加载器（C02）实测拒一切未授权使用
- **官方凭证**：财会〔2025〕9号 9 类凭证 XBRL 分类标准+实例文档入库（.runtime，XSD 含版权头不入 git）；GB/T 44554 系列与 GB/T 25500 状态记录在案

## E. B00–B02 平台与根因

- WinML 2.x AMDGPU EP：官方最低驱动 Adrenalin 24.12.1（本机 32.0.21030.2001 满足）；包 2.5.96（NuGet，应用本地化）；OS≥26100（本机 26300）
- ROCm 10.2.0 官方要求 Adrenalin 26.11.2=32.0.32029.2010（本机未满足→B-010 维持 OPEN，属机主决策）；官方支持 OS 列 25H2，本机 26H2 属"更新于列表"=官方未知
- 32.0.21030.2001 无官方 Adrenalin 命名（GPUOpen 版本表无此条，界定于 25.9.2 与 25.10.2 之间）
- 目录空行为与直注册分立实测：目录 target 创建不暴露 EP；直注册（register_execution_provider_library→add_provider_for_devices，单设备）为可执行路径
- MinerU 4.2.3 源级：唯一会话工厂 `model/runtime/onnx.py::ort_providers/create_ort_session`；win32 DML 钉扎与 ocr_det 强制 CPU；插件 EP 先例（webgpu 路径）即集成模板；doclib/find/search/read/locator 为真实存在的 4.2.3 能力

## F. B03 小模型逐件结论

| 组件 | 结论 | 细节 |
|---|---|---|
| ocr_rec / table_cls / table_unet | PASS @EP | 节点归属回执；max_err ≤6.1e-06/1.5e-08/0 |
| ocr_det / seal_det | PASS @EP（定形） | 7.4e-04/1.4e-07；但流水线内逐裁剪变尺寸触发 MIGraphX 每形状重编译（36–63 s/裁剪）→ 流水线内按上游策略显式走 CPU |
| layout | BLOCKED | EP 内原生访问违例（0xC0000005） |
| mfr | BLOCKED | MIGraphX "Shapes are not in standard layout" |
| slanet | BLOCKED | MIGraphX "PARSE_TILE: dynamic shape is not supported" |

三项 BLOCKED 均为 EP 侧（AMD 上游）限制，最小复现命令固化于证据；未做图改写（规格禁止为准入改语义）。

## G. B04 VLM

引擎 BLOCKED：本机无 C++ 工具链（B-005）；随附 mineru_llama_cpp 仅 Vulkan（被声明档位禁用，未执行）。复用源 AIwork4me/MinerU-ROCm 已钉扎：llama.cpp b9892@ee445f93、服务脚本与实测基线（windows-hip 95.46）；gfx1151/ROCm7.2.1→gfx1100/ROCm10.2 差异须实跑复核。Q8_0+mmproj 权重已获取并记摘要（B04_VLM_MODEL_MANIFEST.json）。解锁路径：机主安装 VS Build Tools（B-005）并裁决驱动（B-010）。

## H. B05 完整流水线

basic 档 PASS：managed 引擎 + 路由钩子（rec/cls/unet@EP；det/seal_det/layout/mfr/slanet 显式 CPU 且逐条记录理由）；引擎日志零 "Falling back"；GPU 物理执行证明（利用率 0.7%→62.9%，同负载 1.71×）；Bosch 4 页合同 8 秒完成（修复前 >10 分钟）。standard/advanced 档 NOT_RUN（VLM 引擎 B04 BLOCKED，Vulkan 不得替代）。

## I. B06 Agent-native 能力

15/15 实测 PASS（flash 档全链 + basic 内容读取）：本地传输（127.0.0.1:15980）、Bearer 鉴权、发现/注册/解析/搜索/页块读取/定位符解析/有界续读（ContentNextRequest 游标）/跨页/tier 身份/结构化错误/强制失效/typed gateway 往返/七元组证据绑定。doclib 以 SHA-256 绑定文档（short_id=哈希前缀）即缓存身份。类型化网关 `src/fin01/document_gateway.py`（上游映射如实记录：finance.documents.* ↔ doclib 原语）。

## J. B07 物理准入（60 文档）

冻结名册 66 项（60 OCR + 6 原生 XML）。执行方式：直调引擎、每文档独立新进程（无 doclib 队列；此前队列积压 137 任务被如实记录为运行学发现）。**最终计数：allocated 66 / attempted 66 / PASS 63 / 失败 3**，冷解析 p50=167.4s、p95=348.5s（n=63 含进程冷启动与 EP 编译）；无槽位替换、无分母收缩。失败槽如实保留：

| 槽位 | 文档 | 失败原因 |
|---|---|---|
| 16 | 合同 130806ca141.pdf（449KB 扫描件） | FAIL_TIMEOUT：720s 子进程超时反复触发，卡在不可中断的 GPU 驱动调用（早期 EP 强杀残留） |
| 19 | 合同 17.04.01 BPS NDA.pdf（255KB） | 同上 |
| 23 | 官方航空客票实例（原生 XML） | FAIL_NATIVE：校验器发现官方样例中 "duplicate fact DetailInformationOfAirTicketTuple for contextRef None" —— 对样例本身的真实发现，非校验器缺陷 |

原生 XML 5/6 PASS（含长路径修复）；图像经 image→PDF 包装后全过。三次独立新进程重复子集与 VRAM 峰值：NOT_RUN（列入 §M）。聚合证据文件在一次部分重跑中被覆盖后从逐槽 JSON 重建（模式记录在案）。

## K. B08 Agent-first A/B/C

确定性检索可行性（无 SLM 被授权，不称模型任务成功）。预登记主集合（CN 合同 500,000.00/修订 60 日、报表净利润 1,993,827.07）被 doclib 队列积压阻塞（BLOCKED_QUEUE，如实记录）；回退样本（已缓存 Bosch NDA，basic 档）实测：

| Arm | 上下文字符 | 证据召回 | 调用数 |
|---|---|---|---|
| A 全文 | 15,786 | 1.00 | 1 |
| B 仅搜索 | 632（省 25×） | **0.00** | 2 |
| C 搜索+定位符读 | 800 | 0.50 | 2 |

结论：该样本上 naive 仅搜索接口以 25× 上下文缩减换取**全部证据丢失** —— 任务书"省 token 不得丢证据"的实证；定位符有界读承担召回。n=1 英文 NDA、程序固定未调参，为 FIN04 预研而非因果结论；Arm D 留待 FIN06。

## L. C00–C04 独立保障

- C00：12/12 复现（对真实 CLI 链）；9 修复（HW-016..022 族+强化 012）；红转绿测试 13 项；v1 证据以钉扎 SHA 工作树重生成（首版 harness 写回缺陷已作废并披露）
- C01：后端感知准入契约 v2（WINML_AMDGPU_EP/ROCM102_HIP/NATIVE_CPU/REFERENCE_CPU；非模拟运行绑定回执；注册清单摘要绑定；预登记容差；15 项测试）
- C02：加载器物理校验+A01 门禁消费；篡改/缺文件/未授权用途全部拒止（实测）
- C03：对抗契约测试（非法定位符/截断无游标/远程传输/陈旧解析/错引金额）15 项
- C04：独立评审=REVIEW_PENDING（作者自审不是独立批准）；精确 head 验收包见 §B 与证据索引

## M. 遗留阻塞与风险

技术：layout/mfr/slanet EP 侧 BLOCKED（上游 MIGraphX）；EP 多会话进程崩溃→已用每组件子进程隔离；doclib blobs 落于仓库根（已 gitignore，运行目录治理留待）。许可：FATURA Rights 框可视复核；底层文档版权未声明。数据覆盖：CORD 回执图像未入槽（parquet 提取留 B07 后续）；9 数据集未复审。硬件：B-005（工具链）、B-010（驱动）均机主决策。授权：全部数据使用 PENDING_REVIEW。评审：无人独立。

## N. FIN02/03/04 交接

- 规格钉扎资产：注册表 V2 + 授权注册表 + 清单 V2 + 名册（全带摘要）；`fin01.authorization.gate_use` 为执行入口；`fin01.data_loading.authorized_dataset_paths` 为加载入口
- 文档智能：`fin01.document_gateway.DocumentGateway`（typed 契约+对抗测试）；MinerU 4.2.3 执行图（B02）+ 路由钩子（.runtime/.../fin011_amdgpu_hook.py）
- 凭证原生解析：`fin01.voucher_validation.check_instance` + 官方标准清单（含文号/URL/摘要）
- 硬件：hw_admission_v2 契约+验证器；B01 金丝雀脚本；B03 逐件隔离 runner；B04 解锁配方

## O. 复现指南

```powershell
# 校验与门禁
PYTHONPATH=src python -m fin01.cli validate            # 全契约 PASS
PYTHONPATH=src python -m fin01.cli verify-data         # 15/15 物理校验
python -m unittest discover -s tests/fin01             # 184+ OK
# C00 审计重放
python scripts/fin001/c00_validator_audit.py --phase post --out <新文件>
# 金丝雀（gfx1100）
.runtime/winml/venv/Scripts/python.exe scripts/fin001/hw/b01_amdgpu_ep_canary.py
# 小模型逐件
python scripts/fin001/hw/b03_mineru_small_models_amdgpu.py
# 流水线（需先 mineru server start 且 FIN011_AMDGPU_ROUTE=1 等环境同 B05 证据）
# B07/B08
.runtime/mineru/venv/Scripts/python.exe scripts/fin001/b07_admission_run.py
.runtime/mineru/venv/Scripts/python.exe scripts/fin001/b08_abc_feasibility.py
```

回滚：全部变更为前向提交；`.runtime/` 与 `blobs/` 均在 git 外；`git revert <commit>` 即可逐级回退；历史 FIN01 证据零改动。
