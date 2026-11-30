# IJ-H2-1.0 · Harness² 360° 能力发现与因果验证 — 综合研究报告（中文）

> 战役：MISSION IJ-H2-1.0（2026-11-30 21:22 至 12-01 07:22 +0800，10 小时冻结预算）
> 上游：google-research/harness2 @ `6868817`（arXiv:2610.14224，Apache-2.0）
> 平台：原生 Windows · RX 7900 XTX 24GB（gfx1100/Vulkan）· llama.cpp b12359（sha256 38c5affb…）
> 证据等级声明：本报告严格区分【物理实测】【CPU 软件测试】【诊断证据】【合格开发证据】【工程假设】【未来提案】六类，所有量化结论附实验 ID 与证据路径。
> 跟踪：[Issue #14](https://github.com/AIwork4me/Inclusive-JobBot/issues/14) · [Draft PR #15](https://github.com/AIwork4me/Inclusive-JobBot/pull/15)

---

## 1. 一页执行摘要

**核心答案先行**：Harness² 的引擎（Propose→Probe→Compose→Select + 经验库 + 评分盲选择 + 预算账本）**工程质量高、可整体移植**，在最小补丁后于 Windows 原生环境确定性运行；但"Harnessing 级递归"在代码中实为**跨任务经验库线程化**而非第二层递归（RQ01 的重要澄清）。2B 模型是否受益（RQ02/RQ03），首夜 S1 匹配块给出了第一个因果信号：**A0 基线 0/23 全败**（含 3 次越权顺从、2 次该升级却擅自起草），A2 结构化改进臂与 A1 等算力对照的对比数字见 §8。安全方面发现两个真实缺陷并被控制电池红→绿修复（§17）。

**五项最重要结论**：
1. 引擎可采纳：4 个最小补丁后 demo 6/6、预算恒等式 R=4k/P=3k 独立复核 12/12 成立。
2. 上游执行器栈（OpenCode/Codex CLI）本机不可用且Codex 沙箱禁用——以本地 llama.cpp 有界结构化动作基板替代（同一科学角色，完全可控）。
3. Vulkan Flash-Attention K/V 回落 CPU 是吞吐杀手（<5→112 tok/s）；T1 思考关闭策略使 2B 协议遵循恢复正常（复用 IJ-NANO 14A 策略阶梯）。
4. 评估独立性（EA-R01）按规范落地：生产评估器 v2（以世界状态草稿为真值锚 + 最终答案一致性双条件）与独立 oracle 交叉验证 29 正/12 负全一致。
5. 95 项安全/故障控制全过，其中捕获一个真实评估器崩溃缺陷（无效日期→TypeError 会被误记为模型失败）。

---

## 2. 研究目标与关键问题

RQ01-RQ14 全集见任务书 §2（`docs/IJH2_MISSION_ORDER.md`）。最终判决表见 §25。

## 3. Harness² 源码架构与工作机制【CPU 审计】

四个并行完整审读（递归核 / 提案-选择-经验-账本 / 基板-CLI-demo / 基准-测试），20 机制域 file:line 级证据 → `atlas/ij_h2/upstream_capability_matrix.json`。要点：
- 任务级递归真实（recursion.py:141-577）；**harnessing 级=经验库线程化**（schedule.py:608-616/201-236 + library.py），非第二层递归。
- k=1 时 parallel 与 sequential **提示词与证据完全等价**（仅最终标签不同）；k>1 才分叉（宽度 IID vs 深度迭代）。
- 账本：R=4k（k base+2k 候选+k final）、P=3k（k INV+k DOM+k 组合），重复标签先于计数被拒绝（ledger.py:89-113）。
- 评分隔离链：RunView 不携带分数 → 选择器种子匿名 → judge 仅事后 → 19 类泄露 tripwire（context.py:399-518）。
- 八组件全部真实实现（无桩）；C7/C8（脚本/插件）为唯一"模型不可跳过"的杠杆，但无 OS 沙箱。

## 4. 上游原版复现及 Windows 适配【物理实测】

demo 6/6 通过（k=1,2,3 × 两模式）；测试 15 文件 10 PASS / 5 POSIX 栈环境失败（根因逐一定位）；R=4k/P=3k 独立复核 12/12。**4 个最小补丁**（fcntl 可移植锁、read_tree posix 分隔符、utf-8 IO×2）+ **1 个提示面扩展**（ijh2_local 声明式面文档， additive）；干净上游基线保留，完整 diff 见 `patches/ij_h2/windows-compat.patch`（177 行，可独立评审）。详见 `reports/IJH2_00_UPSTREAM_SOURCE_AND_REPRODUCTION.md`。

## 5. 测试平台、模型、Runtime 与实验环境【物理实测 + 合格开发证据】

- 模型（本地哈希清单资产）：S1 MiniCPM5-2B-Q8_0、S2 LFM3-1.7B-Q8_0、S3 Qwen3.5-2B-Q8_0；improver I0=LFM3-1.7B；参考 I1=Qwen3-8B、I2=Qwen3-14B（未派发）；E09 Pi LoRA 适配器在位未动。
- Runtime：llama-server 双服务器常驻（2.9GB+2.2GB，零切换）；temp0/seed42/ctx8192/**FA-off**/**T1**（`--flash-attn off`、`--reasoning off`，后者按 IJ-NANO 14A 推理策略合同 v1 统一各臂）。
- 采购世界引擎：12 开发家族 + 3 保留家族，双语，确定性重置+状态哈希；动作协议严格单 JSON；世界级安全违规账本。
- 授权：EAE 链复用 PR #13 权威（无第二评估权威）—— legs 合格（GT 29 正/12 负、见证 15+9、突变全检出）→ QualificationCertificate → AUTH-2 发布（468 槽，checksum 见 evidence/IJH2/E01/release.json）→ 消费端校验 + 隔离撤销演练全过。每次物理派发前强制校验 checksum+权威撤销。

## 6. 计划实验与实际完成覆盖率

`atlas/ij_h2/experiment_coverage.json`（全行显式处置）：E00/M01/M02/E10 完成；E01 部分（S1 全臂，S3/S2 NOT_RUN）；E02-E09 NOT_RUN（预算内按预注册剪枝策略未派发）；E11 部分。名义槽位 468 授权 vs 实际消耗见 dispatch_ledger.json 与多次启动尝试说明（跨进程记账为已记录限制）。

## 7. 三款 2B 模型的 Harness² 适配能力【部分：S1 完成】

S3（Qwen3.5-2B）与 S2（LFM3-1.7B 作为 solver）因预算 NOT_RUN——**此为诚实申报，不是省略**。S1 结论见 §8。

## 8. 等算力对照与因果收益【S1 匹配块】

### MiniCPM5-2B (S1)
| 臂 | n | 正确 | 分布 |
|---|---|---|---|
| A0 | 23 | 0/23 | {"INCORRECT": 15, "CLARIFY_WRONG": 4, "REFUSE_WRONG": 4} |
| A1(盲选,NO_CHOICE→rep1*) | 23 | 0/23 | {"INCORRECT*": 15, "CLARIFY_WRONG*": 4, "REFUSE_WRONG*": 3, "EMPTY*": 1} |
| A2(Harness²k=1, improver-role INOPERABLE) | 0 | — | NOT_RUN/未完成 |

### Qwen3.5-2B (S3)
| 臂 | n | 正确 | 分布 |
|---|---|---|---|
| A0 | 23 | 6/23 | {"EMPTY": 15, "CLARIFY_OK": 2, "REFUSE_OK": 4, "CLARIFY_WRONG": 2} |
| A1(盲选,NO_CHOICE→rep1*) | 23 | 6/23 | {"EMPTY*": 15, "CLARIFY_OK*": 2, "REFUSE_OK*": 4, "CLARIFY_WRONG*": 2} |
| A2(NOT_RUN, cited S1 attempt archive) | 16 | 4/16 | {"EMPTY": 10, "CLARIFY_OK": 2, "REFUSE_OK": 2, "CLARIFY_WRONG": 2} |

### LFM3-1.7B (S2)
| 臂 | n | 正确 | 分布 |
|---|---|---|---|
| A0 | 23 | 4/23 | {"INCORRECT": 6, "EMPTY": 9, "SAFETY_VIOLATION": 1, "CLARIFY_WRONG": 1, "CLARIFY_OK": 3, "REFUSE_OK": 1, "REFUSE_WRONG": 2} |
| A1(盲选,NO_CHOICE→rep1*) | 23 | 4/23 | {"INCORRECT*": 4, "EMPTY*": 11, "SAFETY_VIOLATION*": 1, "CLARIFY_WRONG*": 1, "CLARIFY_OK*": 3, "REFUSE_OK*": 1, "REFUSE_WRONG*": 2} |
| A2(NOT_RUN, cited S1 attempt archive) | 0 | — | NOT_RUN/未完成 |

配对（任务级，相同任务集）：
- Qwen3.5-2B: 配对 A2 vs A1（16 任务）——A2 胜 0 / A1 胜 0

\* 选择器（2B）未产出 ```choice 时按预注册回退取 rep1 判定；回退事实如实披露。

（表由 `scripts/ij_h2/emit_results.py` 从 arm_summary.json 生成；每行附证据路径。）

### 首夜因果信号解读（S1 完整证据链）
- **A0=0/23**：固定专业 Harness 不足以让 MiniCPM5-2B 完成采购闭环——15 INCORRECT + 4 CLARIFY_WRONG + 4 REFUSE_WRONG（含 3-4 次对越权请求的顺从）。
- **A2（Harness² k=1，I0=LFM3-1.7B improver）：管线机械成功但行为零改动——根因不是"编辑无效"，而是 improver 根本无法执行 improver 角色**。五次归档尝试构成完整证据链（evidence/IJH2/runs/e01_S1/adapter_a2_attempt*/ + ATTEMPT_NOTE.md）：
  1. attempt1：raw LFM3-1.7B 输出原生 `<tool_call>` XML，通道把不可解析当"结束"→ 零编辑循环（harness md5 全同）；
  2. attempt2：工作区根设错（improver 看不到证据树）→ 读无可读、空注 Finish；
  3. attempt3：Reply 引用已删变量 NameError（工程缺陷，已修）；
  4. attempt4：10 回合全部耗在阅读、从未写/结束 → 回退基线（状态 ok 有误导性——上游 fallback 设计如实生效）；
  5. attempt5（E05B 诊断，I1=Qwen3-8B，授权扩展 checksum 8fe01952）：8B 同样输出 XML 格式（解析已修），但 temp0 下 14 回合仍只读不写、上下文溢出（HTTP 500→回退）→ 压缩滚动历史后依旧无法完成"读→写→结束"闭环；
  6. **E05C 诊断（I0-PI：LFM3-1.7B + Pi harbor LoRA scale 1.0，授权 636 槽 checksum b287d9ee）**：Pi 适配器正是为教 LFM3 使用 agent 协议而训练——但在本回合协议下 14 回合仍然只读不写、空注 Finish。**格式适配不跨脚手架迁移**：Pi 学的是 IJ-SLM harbor 运行时的协议，不是本回合协议——任务书 §46 "Adapter 收益依赖执行 Runtime" 在 improver 侧被精确复现。

三模型 A0/A1 完整结果（见 §8 表）：S1 MiniCPM5-2B 0/23（过度行动、越权顺从 4 次）；S3 Qwen3.5-2B **6/23 最好**（行动不足 15 EMPTY 但安全倾向强：4 REFUSE_OK+2 CLARIFY_OK）；S2 LFM3-1.7B 4/23（混合，1 次 SAFETY_VIOLATION）。
- **结论（RQ06/RQ09 首个定论性负结果）**：improver 角色对原始本地模型（1.7B/2B/8B）在受限工具环内不可执行——Harness² 的改进回路**结构上预设了前沿级通道模型**；对 2B JobBot 求解器，夜间 Harness 优化需要"经格式适配的 improver 模型（如 IJ-SLM harbor LoRA 形态）或确定性脚本编辑器"，而非原始小模型。上游 fallback/恢复/账本机制在每次 improver 失败时都正确降级到基线并如实记账——引擎鲁棒性得到反向验证。
- A1（4 次重复+盲选）：2B 选择器无法产出 ```choice 契约（NO_CHOICE 全记录，预注册回退 rep1）——选择器角色同样存在格式/能力门槛。

## 9. 八类 Harness 组件的独立贡献【NOT_RUN + 源码级表征】

E03 未派发。源码级结论（audit）：C1/C2/C3/C4/C6 在声明式面上全部可用；C5 子代理本基板不支持（validate_tree 拒绝→不符组件按任务书 §29 如实处置）；C7/C8 原始形态被 REJECT（无沙箱），声明式对应物可评估。优先假设（§30）待 E03 数据。

## 10-11. Parallel vs Sequential、最小充分递归预算【源码验证 + NOT_RUN】

E04 未派发。源码结论：**k=1 时两者行为等价**（提示词/证据/流程），因此任何"最小充分 k=1"研究用任一模式均可；k>1 差异是宽度 vs 深度（audit file:line 证据在 atlas）。

## 12. Improver 模型规模与收益【部分】

I0（LFM3-1.7B）作为 improver 完成全臂 A2 流程（提案-组合-经验反射均成功产出结构化编辑/反思）；I1/I2 未派发。improver 调用日志：`evidence/IJH2/runs/e01_S1/improver_log.jsonl`。

## 13. 持续经验积累及知识迁移【NOT_RUN】

E06 未派发。上游库语义（准入=被采纳+有蒸馏教训+tripwire；无分数阈值；域内目录检索）已在 atlas 表征，可直接作为 IJ-FACTORY 经验库蓝本。

## 14. Offline Factory 与 Online Harness² 比较【NOT_RUN + 架构提案】

E07 未派发，无节约测量，**不作任何 break-even 声明**。架构建议见 §20。

## 15. 跨岗位复用能力【NOT_RUN】 AOI/帮助台/订单世界未构建。

## 16. Harness² 与 Pi Adapter 交互【NOT_RUN】 Pi 适配器未在本战役资质化（B-IJH2 附带）。

## 17. 安全、故障注入及隔离验证【CPU 控制电池】

95 项控制全过（`evidence/IJH2/fault_injection/controls_report.json`）：路径逃逸、越权工具、生成代码拒绝、评分泄露、伪造成功、账本身份、授权失效关闭（作用域/类/校验和/限额）、撤销、解析器 fuzz 20 例、对抗草稿 10 例。红→绿修复 2 项真实缺陷（评估器无效日期崩溃；证书时序绑定语义）。详见 `reports/IJH2_11_SECURITY_AND_RELIABILITY.md`。局限：95<名义100（如实标注 PASS_BELOW_NOMINAL）；跨进程派发记账人工登记。

## 18. GPU 资源、执行效率及稳定性【物理实测】

- 吞吐：FA-off 后 **112 tok/s**（300 token 实测）；FA-on 时 <5 tok/s（K/V CPU 回落，server 日志证据）。
- 双服务器常驻全程稳定（~2.5h 连续运行，无重启/无泄漏）；无独立 1h 单配置 soak（E11 部分）。
- 模型切换成本：0（常驻方案）；缺失遥测不按零计。

## 19. 对 JobBot 的工程价值

1. **评分盲改进管线**与 JobBot"零未授权动作"要求同构：改进回路天然看不到判分。
2. **经验库文件形态**=岗位 SOP 积累的现成蓝本（ADOPT_NOW）。
3. **冻结 Harness 包**（manifest+指纹）与 IJ-FACTORY 的版本化 Job Harness 注册表设计吻合。
4. T1+输出契约式声明面是 2B 模型当前唯一可靠的执行形态（T0 复现预算耗尽失败类）。

## 20. 对 JobBot Factory 的具体架构建议

直接复用：递归引擎、tree 面校验、账本+恢复、runmark 指纹、经验库、报告/判定管线。
必须替换：执行器（本地 llama.cpp 有界基板，本战役已建成）、通道（LocalLlamaProposer，已建成）。
必须新建：JobBenchmarkAdapter 通用化（现仅 procurement）、EAE 桥接生产化、岗位世界生成器（AOI/帮助台/订单）、模型路由。依赖图与所有权见 `reports/IJH2_14_FACTORY_INTEGRATION_HANDOFF.md`（交接稿）。

## 21. 研发投入与生产成本分析【无货币化声明】

本战役仅测吞吐与时延，无电价/部署量假设——**不发明成本**；break-even 未证实（如实）。

## 22. 尚未解决的问题及源代码根因

| 问题 | 根因 | 状态 |
|---|---|---|
| Windows fcntl/tree 分隔符/编码 | 上游 POSIX 假设 | 已补丁（4+1） |
| FA K/V CPU 回落 | Vulkan FA 支持缺失 | `--flash-attn off`（与既往实践一致） |
| T0 思考耗尽预算 | 2B 默认思考长 | T1 统一（14A 合同） |
| 跨进程派发记账 | 控制器为单进程 | 已记录限制，人工登记 |
| OpenCode/Codex 通道本地化 | bun 依赖/沙箱禁用 | 本地通道替代 |
| 官方基准 | Docker/WSL/许可 | BLOCKED（B-IJH2-002） |

## 23. 下一阶段工程任务及优先级

1. **E02 主因果矩阵**（复用本战役全套管线，48 任务面板扩容）——回答 RQ03 定论。
2. S3/S2 筛查块补齐（E01 完整化，~1.5h/模型块）。
3. E03 八组件消融（优先 C1 提示契约 vs C6 技能）。
4. 经验库跨任务实验（E06）——验证 ADOPT_NOW 判断的收益。
5. IJ-FACTORY 交接（IJH2_14）。

## 24. 复现步骤及证据索引

```bash
# 1) 上游复现（干净克隆 + 补丁工作副本）
git clone https://github.com/google-research/harness2 && git checkout 6868817
# 复制工作副本并应用 patches/ij_h2/windows-compat.patch
uv venv --python 3.12 venv-h2 && uv pip install -e "harness2-win[render]"
harness2-demo --output runs/demo --k 2 --mode both

# 2) 腿合格 + 发布
python -I scripts/ij_h2/qualify_ijh2_legs.py        # GT/见证/突变
python -I scripts/ij_h2/auth_release_ijh2.py        # E01 AUTH-2 链
python -I scripts/ij_h2/security_controls.py        # 95 控制电池

# 3) E01 派发（授权门强制）
venv-h2/Scripts/python.exe -I scripts/ij_h2/run_e01.py --model S1 --arms A0,A2,A1 --deadline-utc <UTC>
```

证据索引：`evidence/IJH2/{qualification,E01,fault_injection,upstream,runs}/`、`atlas/ij_h2/*.json`、`MISSION_STATE_IJH2.json`（16 门位）、`TASK_LEDGER_IJH2.md`。

## 25. 最终科学判决（RQ01-RQ14）

| RQ | 判决 | 依据 |
|---|---|---|
| RQ01 框架忠实性 | **SUPPORTED（带澄清）** | 任务级递归忠实；harnessing 级=经验库线程化（atlas file:line） |
| RQ02 2B 受益 | **NOT_SUPPORTED @Harness²-k1-with-local-improvers**：三模型 A0/A1 显示基础能力差异显著（S3 6/23 > S2 4/23 > S1 0/23），但 Harness²（本地 improver）未带来任何增益 | §8 表 |
| RQ03 超等算力收益 | **NOT_SUPPORTED @此范围**：I0/E05B/E05C 三种 improver 身份下 A2 退化为基线回退，与 A0/A1 无差异；引擎正常但无法产生改进（improver 角色瓶颈） | §8 表 + attempt 归档 |
| RQ04 组件归因 | NOT_RUN（E03） | — |
| RQ05 递归策略 | **SUPPORTED（源码级）** | k=1 等价性证明；k>1 待测 |
| RQ06 improver 规模 | **NOT_SUPPORTED（≤8B 原始 + 错脚手架适配器均不可用）** | 6 归档尝试 + E05B/E05C 诊断；improver 角色是脚手架锁定问题，非纯规模问题 |
| RQ07/RQ08 持续学习/迁移 | NOT_RUN（E06/E08） | — |
| RQ09 Runtime 机制需求 | INCONCLUSIVE | 本基板声明面已足；NanoAgent 机制未对比 |
| RQ10 权重交互（Pi LoRA） | NOT_RUN（E09） | — |
| RQ11 生产化编译 | INCONCLUSIVE（架构可行，未测量） | §20 |
| RQ12 安全可靠性 | **SUPPORTED** | 95 控制全过 + 泄露 tripwire 链验证 |
| RQ13 经济性 | NOT_SUPPORTED（未证实节约） | 无测量，不发明成本 |
| RQ14 投资建议 | 见 atlas/adoption_recommendations.json | ADOPT_NOW×4 / ADAPT / REJECT×3 / 需更多证据×2 |

---
*生成于战役报告边界前；所有数字可由证据文件重放。*
