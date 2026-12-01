# FIN01 最终报告（中文）— 公开数据优先的金融知识基础与 ROCm 10.2 物理准入

- 基线提交：b3ba47ca31156fd7dd0340dc9389eefc636eff06（PR #33，FIN-001 规范 v0.3.0）
- 报告时间：2026-12-01
- 撰写者：FIN01 执行代理（lead）。本报告的自我审计**不构成独立评审**。
- 独立评审：**未指派（NOT ASSIGNED）**

## A. 执行结论（分层，不合并）

| 维度 | 结论 | 说明 |
| --- | --- | --- |
| 研究基础 | DRAFT_READY / REVIEW_PENDING | G01-G11 已完成自审，G12 待独立评审；**不签发** FIN01_PUBLIC_DATA_KNOWLEDGE_FOUNDATION_GO |
| 硬件准入 | FIN01_HW_ROCM102_DUAL_DOCUMENT_ENGINE_BLOCKED | ROCm 10.2.0 运行时**物理 PASS**；MinerU 与 PaddleOCR 全部 BLOCKED |
| 独立评审 | REVIEW_PENDING | 无审查人，故无任何资格认定 |

**不得合并的结论：** 运行时 PASS 不等于文档模型 PASS；组件 PASS 不等于流水线 PASS；自审不等于独立批准。
因此**未**签发 FIN01_COMPLETE_ROCM102_DUAL_ENGINE_RESEARCH_FOUNDATION_GO。

## B. 精确 Git 状态

| 项目 | 值 |
| --- | --- |
| 初始本地 HEAD | 0592c319ab341f70bda979874697386e33ccc680（落后远端） |
| 基线/远端默认分支 HEAD | b3ba47ca31156fd7dd0340dc9389eefc636eff06 |
| 默认分支 | codex/ij0-tool-calling（不是 main） |
| PR #33 | **MERGED**，merge commit = b3ba47c，v0.3.0 已合入 |
| PR #30/#31/#32 | 均 MERGED |
| 并发写入检查 | 存在 5 个 worktree；本任务仅在独立分支提交，未触碰其他 worktree |

## C. FIN01-00 至 FIN01-11 逐项

| 任务 | 状态 | 主要交付 |
| --- | --- | --- |
| 00 治理与范围 | DRAFT_READY | FIN01_RESEARCH_SCOPE.md、依赖矩阵、授权边界、源清单 |
| 01 数据发现 | PASS（自审） | 20 个数据集，13 个许可已核实，逐项 URL 与引文 |
| 02 许可与隐私 | DRAFT_READY | 准入登记 1/8/11、许可矩阵 CSV、隔离清单、隐私评审 |
| 03 可复现获取 | PARTIAL | CUAD 18,309,308 B 且 sha256 已绑定；脚本具备幂等/断点/安全解压/去重 |
| 04 文档语料 | DRAFT_READY | 语料清单/覆盖/规范映射三件套；2 类资产（合同 510、报表问答 9,200）；9 类中 2 有、1 部分、6 缺 |
| 05 能力语料 | DRAFT_READY | FC01-FC12 分类法；FC10/FC11/FC12 无公开数据 |
| 06 权威知识 | PASS（自审） | 18 条官方来源，16 条真实抓取 |
| 07 知识工程 | DRAFT_READY | 六层栈齐备 |
| 08 技能契约 | DRAFT_READY | 18 个 provider-neutral 工具，Decimal 与“未知非零”为硬不变量 |
| 09 数据工厂蓝图 | DRAFT_READY | 账本优先、Oracle A/B、变异族、500 例结构；另交付 10 个合成的冒烟夹具并由独立 Decimal 评估器验证通过（**非** 500 例 FIN03） |
| 10 FIN-Bench 蓝图 | DRAFT_READY | L1-L5、Path A/B、2^3 K/W/H 全因子 + J、泄漏策略 |
| 11 审计与收口 | REVIEW_PENDING | 对抗性自审 + 交付清单 |

## D. 公开数据集清单

- 发现 **20**；许可已核实 **13**；无法核实 **7**。
- **ADMITTED 2**（CUAD, CC BY 4.0；FinQA, MIT，均按 sha256 固定）；**RESTRICTED 7**；**QUARANTINED 11**。
- 隔离原因包括：SCID 的 CC BY-NC-SA 4.0、OmniDocBench 的“仅研究、不得商用”、FinanceBench 的 CC BY-NC-4.0、FinEval 的 GitHub 与 HF 许可冲突。
- 实际下载字节：**127,472,839 B**，共 5 个文件（CUAD 1 个、FinQA 4 个），全部 sha256 校验通过；FATURA 因传输速率过慢转为 DEFERRED，保留断点文件。
- 关键结论：**不存在**可作为 JT01-JT08 交易级真值的公开中文数据；该真值只能来自 FIN03 合成账本工厂。

## E. 金融知识工程

实际数量：权威来源 18、指标 13（M01-M13）、本体实体 10、关系 6、规则 10、SOP 8、技能 18、Know-how 5、溯源层 6。

已核对原文的关键适用期事实：

- 《增值税法》（主席令第四十一号）自 2026-01-01 施行，暂行条例同时废止；税率维持 13/9/6/0，征收率 3%，小规模标准年 500 万元。
- 《增值税法实施条例》（国务院令第 826 号）2026-01-01 施行。
- 真正操作为**财政部 税务总局公告 2026 年第 10 号**（2026-01-30，追溯至 2026-01-01）。
- **2023 年第 19 号**未进入第 10 号公告的延续清单，故自 2026-01-01 起不再适用，尽管其自身页面仍写“执行至 2027-12-31”——已标记 REVIEW_REQUIRED。
- CAS 30 由财会〔2026〕11 号修订，但 2027-01-01 才生效；FY2026 仍用 2014 年文本。
- 贷款服务进项税不得抵扣属**临时**安排，无终止日期。
- 仅找到已入账电子发票的 MOF XBRL 分类标准，**未找到**开票侧 XSD。

未决解释一律停留 REVIEW_REQUIRED 或 NOT_ESTABLISHED；未把 AI 生成内容当作权威。

## F. 官方 ROCm 10.2 环境

| 项 | 实测值 |
| --- | --- |
| Windows | 11 Pro, build 10.0.26300 |
| CPU / RAM | Intel i7-13700K / 34,115,715,072 B |
| GPU | **AMD Radeon RX 7900 XTX**, PCI VEN_1002&DEV_744C, gfx1100, VRAM 25,753,026,560 B (23.98 GiB) |
| AMD 驱动 | 32.0.21030.2001 (2025-09-25) |
| ROCm | **Core SDK 10.2.0**，release notes 2026-11-18，Applies to Linux and Windows |
| 分发渠道 | https://stable.repo.amd.com/rocm/whl-next/（stable，非 nightly） |
| 隔离方式 | 应用本地 venv：.runtime/rocm102/venv，无系统级安装 |
| 组件版本差异 | torch 2.15.0+rocm10.2.0，torch.version.hip = 7.17.26434，rocm_sdk 10.2.0 |

**驱动差异（B-010）**：官方要求 Adrenalin 26.11.2，本机为 2025-09 驱动。该升级属机器所有者权限，未执行；
但用户态 ROCm 轮子仍成功运行（见 G/H 节与 HW01）。

## G. MinerU 物理准入

| 组件 | 后端 | GPU 执行 | 证据 | 结论 |
| --- | --- | --- | --- | --- |
| MinerU 小模型 | DirectML（官方 Windows 路径） | 否 | HW02 | **BLOCKED** |
| MinerU VLM | 项目打包 llama.cpp | 否 | HW03 | **BLOCKED** |
| MinerU 完整流水线 | 混合 | 否 | HW03 | **BLOCKED** |

源码级根因（已实测，非推断）：在约束 torch==2.15.0+rocm10.2.0 的独立 venv 中，mineru 4.2.3 **可以导入**，
torch 报告 gfx1100，但 MinerU 所声明的 ONNX Runtime 暴露的提供程序仅为 **DmlExecutionProvider 与 CPUExecutionProvider**，
**没有 ROCm 执行提供程序**；且其公开 parse API 只接受 tier，**不存在 device 或 backend 选择器**——
调用方无法请求 ROCm，后端由安装的包结构决定。因此在该环境下推理只会落在 DirectML 或 CPU 上。
按规则**未执行**模型推理，也**未**以 DirectML/CPU/远端执行冒充 ROCm 证据。

## H. PaddleOCR 物理准入

| 组件 | 后端 | GPU 执行 | 证据 | 结论 |
| --- | --- | --- | --- | --- |
| 布局/OCR 学习组件 | 仅 CPU | 否 | HW04 | **BLOCKED** |
| PaddleOCR-VL 1.6 | CPU | 否 | HW05 | **BLOCKED** |
| 完整流水线 | — | 否 | HW05 | **BLOCKED** |

根因：PaddlePaddle 3.3.1 的 5 个 win_amd64 轮子均为 CPU 构建；其 ROCm 产品面向**海光 DCU、仅 Linux**。
故**未**产生 PADDLEOCR_VLM_HIP_PASS，也未把 CPU 运行表述为 FULL_MODEL_ROCM。

## I. 配对文档准入结果

**NOT_RUN**。两个引擎均 BLOCKED，无法构建 60 例配对名册；分母、延迟、峰值显存等配对指标**全部缺失**，未以任何替代方式填补。
唯一真实 GPU 资源数据来自 HW01：峰值分配显存 91,242,496 B（预留 94,371,840 B）。

## J. 根因与回归

| 问题 | 根因 | 修复 | 回归 |
| --- | --- | --- | --- |
| HW00/HW01 泄露本地用户路径 | 收集器写入绝对路径 | 加入 redact，替换为占位符 | scan_sensitive 由 2 项降为 **0 项** |
| pwsh 不存在 / 执行策略阻断 | 本机仅 Windows PowerShell 5.1 | 脚本改为 5.1 兼容 ASCII，调用时 Bypass | 安装与采集成功 |
| $PSScriptRoot 在 param 默认值中为空 | PS 5.1 行为 | 在函数体内解析仓库根 | 正常运行 |
| AMD 索引无 wheel 包 | 索引仅提供 setuptools | 移除 wheel 依赖 | 安装成功 |
| “已加载模块”证据为空 | psapi 枚举失败 | 改用 GetModuleHandleW 探针 | 真实列出 **10** 个运行库 |
| **NC-06 未被拒绝** | 不变式引擎**完全缺失**摘要校验 | 新增 FIN01-HW-015（PASS 必须绑定合法 input_digest；学习型模型必须绑定 model_artifact_sha256；拒绝退化占位摘要） | 反例测试转绿，12/12 控制通过 |
| 测试夹具使用退化摘要 | 夹具为 "a"*64 | 改为非退化十六进制 | 77 项测试全绿 |

## K. 独立保证

- 数据权利：4 个数据集具限制性许可，11 个隔离；**无**数据集被批准用于商业/训练/再分发。
- 知识溯源：E1 14 条、E2 4 条；E5 不得作为权威由引擎强制。
- Oracle 隔离：契约禁止 Oracle 导入 DFE/渲染器/候选输出；**尚未执行**验证验证器的植入测试。
- 变异测试：12 项负向控制以**模拟**敌对条件执行并通过（文件内显式标注 simulated）。
- 闸门台账：G01-G12、H01-H10 逐项状态见 docs/jobs/FIN01_EXECUTION_PLAN.md。

## L. 对 JobBot 架构的贡献

- **IJ-SLM**：FC01-FC12 分类法与公开诊断映射，构成能力护照输入面。
- **IJ-NANO**：18 个封闭类型工具契约（含失败码、恢复、验收谓词）。
- **IJ-H2**：2^3 K/W/H 全因子与 J 候选、共享强制规则集，使因果归因可复现。
- **IJEVAL**：L1-L5 分层、双 Oracle、泄漏策略、12 项负向控制。
- **JobBot Factory**：全部契约为 JSON + JSON Schema + 可执行校验器，可直接产品化。

## M. 剩余阻塞与风险

| 类别 | 内容 |
| --- | --- |
| 技术 | MinerU 无 ROCm 提供程序；PaddlePaddle 无 Radeon ROCm/Windows GPU 构建；无官方 Windows ROCm llama.cpp 构建 |
| 许可 | 7 个数据集许可不可核实；SCID 非商业；OmniDocBench 仅研究；FinEval 许可冲突 |
| 数据覆盖 | 无中文交易级会计真值；OFD/XBRL 实例缺失；FC10/FC11/FC12 无公开数据 |
| 物理 | HW07 配对名册、峰值显存、P50/P95 全部 NOT_RUN |
| 授权 | B-010 驱动升级需机器所有者；llama.cpp HIP 构建需 C++ 工具链 |
| 独立评审 | 无审查人，全部结论停留 DRAFT_READY/REVIEW_PENDING |

## N. 移交 FIN02/FIN03/FIN04

已完成可直接消费：8 份 JSON Schema、校验器 src/fin01、77 项回归测试、18 条权威来源、13 指标、
10 规则、18 技能、20 数据集准入、8 份上游仓库审计。

未完成（属后续任务）：交易级真值（FIN03）、500 例开发集（FIN03）、能力评估（FIN04）、
Harness Adapter 训练与 Harness² 优化（FIN06）、文档引擎准入（需先解除 B-011）。

## O. 复现指南

    1. python scripts\fin001\fetch_rocm_provenance.py --repo-root .
    2. powershell -NoProfile -ExecutionPolicy Bypass -File scripts\fin001\hw\collect_hw00_host.ps1 -RepoRoot .
    3. powershell -NoProfile -ExecutionPolicy Bypass -File scripts\fin001\hw\install_rocm102_windows.ps1 -RepoRoot .
    4. .runtime\rocm102\venv\Scripts\python.exe scripts\fin001\hw\run_hw01_sanity.py --repo-root .
    5. python scripts\fin001\acquire_datasets.py --root .
    6. python scripts\fin001\build_contracts.py --root . --check
    7. $env:PYTHONPATH=src; python -m fin01.cli validate --root .
    8. python -m unittest discover -s tests\fin01 -t tests\fin01

预期输出：校验 PASS（schema layer RUN，0 error）；测试 77 项 OK；HW01 verdict=PASS（11/11）。
回滚：删除 .runtime/rocm102、.runtime/mineru、.runtime/fin001 即完全撤销，无系统级残留。
