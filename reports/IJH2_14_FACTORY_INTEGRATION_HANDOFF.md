# IJH2-14 · IJ-FACTORY 交接稿（不可变交接资产）

本稿为 IJ-FACTORY-1.0 的交接入口。**不创建第二套竞争实现**；一切以本稿为准与 PR #9/#11/#13 及既有 IJ-FACTORY 分支对齐。

## 直接复用（上游已验证组件）
| 组件 | 上游位置 | 状态 |
|---|---|---|
| 递归引擎（propose-probe-compose-select） | core/recursion.py, selection.py | 本战役 Windows 验证运行（E01 A2 全 ok） |
| 可编辑面校验 | core/tree.py | 已验证；+ijh2_local 声明式面（补丁） |
| 账本+预算恒等式+恢复 | core/ledger.py, schedule.py | R=4k/P=3k 复核 12/12；resume 指纹机制在 E01 实战生效（partial→自动重跑） |
| 经验库 | core/library.py | ADOPT_NOW（域内目录检索，准入=采纳+蒸馏+tripwire） |
| 评分隔离链 | spec.py/judge.py/context.py tripwires | 与 JobBot 零未授权动作目标同构 |
| Windows 补丁 | patches/ij_h2/windows-compat.patch | 5 处，可评审，上游基线干净 |

## 必须替换（本战役已建成替代品）
- 执行器：OpenCode/Codex CLI → **IJH2 有界结构化动作基板**（benchmarks/ij_h2/solver.py + adapter.py；每槽派发前授权门）
- improver 通道：claude_cli/opencode → **LocalLlamaProposer**（benchmarks/ij_h2/improver_channel.py，工作区文件工具白名单）

## 必须新建（依赖顺序）
1. JobBenchmarkAdapter 通用化（procurement→AOI/帮助台/订单世界生成器；M02 世界引擎为模板）
2. EAE 桥生产化（scripts/ij_h2 的 qualify+release 链 → 常驻服务；PR #13 权威复用）
3. 冻结 Job Harness 包（manifest+指纹+模型能力护照；任务书 §40 字段清单已预注册）
4. 模型路由（2B 执行 / 8B+ 夜间优化 / 确定性脚本直通）
5. 经验库推广验证（E06 设计已预注册于 configs/ij_h2/experiment_plan.json）

## 所有权
- EAE/评估权威：IJEVAL PR #13（唯一权威，本战役仅发新 scope，未另立）
- IJ-NANO 14A 推理策略合同：T1/T2 阶梯复用依据（docs/IJNANO_14A_REASONING_POLICY_CONTRACT.md）
- 本战役产物：branch mission/ij-h2-1.0-harness2-360-jobbot-validation（Issue #14 / PR #15）
