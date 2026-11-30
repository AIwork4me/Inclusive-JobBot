# IJ-NANO-48H 战役进展汇报（中文）

报告时间：2026-11-30T00:40Z（战役时钟 H+44.1 / 48h；截止 2026-11-30T04:34Z）
最终提交：`0aba98e`（本地 == 远端，已验证）；PR #11 / Issue #10。

## 一、战役状态：物理程序已全部完成并收尾

48 小时授权预算内，**所有已发布的评估授权（Scope）全部执行完毕**，
没有任何一个授权被浪费：

| 实验范围 | 计划槽位 | 已执行 | 密封状态 |
|---|---:|---:|---|
| E1 认知能力图谱 A-RQ 批（C01–C08） | 480 | 480 | 密封 `2cd631fa` |
| E1 认知能力图谱 B 批（C09–C16） | 480 | 480 | 密封 `cb4303b4` |
| E1 认知能力图谱 C 批（C17–C24） | 480 | 480 | 密封 `25ffffa9` |
| E1 认知能力图谱 D 批（C25–C32） | 480 | 480 | 密封 `b4028e38` |
| E2 适配器图谱（W1/W2/W3 × 640 案例） | 1,920 | 1,920 | 密封 `cb5e8b8a` |
| **合计物理执行** | **3,840** | **3,840** | **0 完整性问题** |

- 3,840 次物理尝试 = 3,840 条已记录试验（零传输失败、零重试、零隔离）。
- 每条试验：双路径独立评估（生产路径 + 参考路径）、内容寻址原始工件、
  离线重放校验（逐试验重放结论与记录一致）、逐次派发前的 EAE 撤销复核、
  连续金丝雀 + 持久断路器、逐试验完整遥测（实际 provider 请求、token 用量、
  延迟、finish_reason）。
- 收尾阶段（H+43.9）对全部五个密封范围做了**独立离线复核：0 问题**。

## 二、三大科学结论（开发集，均属探索性、待独立确认）

1. **协议预算敏感性（RQ2，最重大发现）**：所有 EMPTY 试验都带
   `finish_reason=length`、恰好 1024 个生成 token —— 冻结的 1024-token
   聊天预算把推理密集型任务对所有三个模型全部"杀死"（C 批 EMPTY 率
   48–94%，Qwen3.5 在 B 批达 87.5%）。这是协议层面的失败，不是能力缺失。
2. **能力异质性（RQ1）**：整体准确率 MiniCPM5-2B .4625 / LFM3-1.7B .4391 /
   Qwen3.5-2B .1750，但领先者按批次翻转（LFM3 在 B 批 .625 领先；C 批三家
   全部崩溃 ≤.0375），并存在语言交互（LFM3 中文 +9.1pp，MiniCPM 英文 +3.1pp）。
3. **适配器增益不迁移（RQ3/RQ4）**：与 W0 基线在 640 个匹配开发案例上配对：
   W1_pi −0.94pp（p=.47）、W2_opencode −1.09pp（p=.40）、W3_hermes +3.12pp
   （32/12 不一致对，McNemar p=.0037，但边际 CI 跨零——两种口径都如实报告）。
   HF 官方公布的 +10.7/+15.3/+16.0pp 增益**不迁移**到本地 Q8_0+F16-LoRA
   聊天推理下的裸认知任务（分类：LOCAL_REPRODUCTION；适配器机制本身成功
   加载并应用——306 个 LoRA 张量在 Vulkan0 上得到服务器级验证）。

## 三、质量保证与工程事件记录

- **两次真实缺陷被防线拦截并修复**（均零试验损失）：
  1. 控制器金丝雀腿注入缺陷 —— preflight 金丝雀在派发任何试验前拦截，
     断路器持久化打开，经重资格化路径恢复（记录于 `fault_recovery_1.json`）；
  2. 适配器 admission 发现 llama.cpp `--lora-scaled FNAME:SCALE` 无法解析
     Windows 绝对路径（盘符冒号）+ 单答案受限探针无法检测适配器分布偏移
     —— 改用对数概率层面的分布证据（最大 Δ 10.68 / 3.64，跨进程可复现）。
- **EAE 撤销事件（48H-B-006）**：上游演练把生产证书留在撤销态，本侧
  fail-closed 拒绝签发并通过 Issue #10 协调，上游以重资格化发布关闭
  （新证书 `84cbfa3c`），演练改为子进程隔离并加回归测试。
- **跨批次证书混淆风险**：发布校验和门（release-checksum gate）从结构上
  拒绝任何与 EAE 发布件不一致的新签发——每个 Scope 只在其发布提交的
  固定快照（`runtime/eae_pin/<rev>/`，84/125/148/171/192 文件)上可消费。

## 四、阻塞范围与恢复命令（如实报告）

- AUTH-3 确认集 960 槽：按设计 BLOCKED（保护从未为凑数而削弱）。
- E3 原生复现 1,140 + E4 跨 harness 720：阻塞于沙箱决策
  （本机无 docker/WSL，系统级安装需机主批准）+ 任务资产获取。
- E5 因子实验 480、E6 预算阶梯 1,080 + 大模型参照 320、E7 可学习性 1,440：
  阻塞于评估方未发布对应授权（检查点会自动消费）。
- 全部恢复命令见 `reports/IJNANO_48H_FINAL_REPORT.md`。

## 五、交付物索引（均已推送）

- 报告：`reports/IJNANO_48H_EXECUTIVE_RESEARCH_REPORT.md`（11 问 + 判定）、
  `IJNANO_48H_FINAL_REPORT.md`、`IJNANO_48H_EXPERIMENT_COVERAGE.md`、
  `IJNANO_48H_STABILITY_AND_RESOURCE_PROFILE.md`、
  `IJNANO_CAPABILITY_TO_RUNTIME_MAPPING.md`、
  `IJNANO_NEXT_ENGINEERING_INVESTMENT.md`、
  `IJNANO_03_SLM_COGNITIVE_CAPABILITY_ATLAS.md`、
  `IJNANO_HARNESS_ADAPTER_COGNITIVE_EFFECTS.md`、`IJNANO_48H_LIVE_STATUS.md`
- 机器可读证据：`evidence/IJNANO/N03H/`（五份逐试验 compact 记录 + 密封、
  `atlas_analysis_final.json`、`coverage.json`、适配器 admission 证据）
- 复现：`python -m benchmarks.ij_nano.n03h.campaign run --scope <SCOPE>`
  （各 Scope 自动消费其固定 EAE 快照）；分析脚本
  `scripts/ij_nano/n03h/{atlas_analysis,coverage_report,render_atlas_report,
  analyze_campaign}.py`

## 六、下一步建议

1. **推理预算 + 答案抽取运行时层**（首选）：直接攻击 38.6% 的 EMPTY 失败桶，
   C 批的近零准确率是其可回收上限。
2. JSON/计划族的结构修复辅助（INVALID ≈19%）与按语言路由模型。
3. 适配器价值保持在 harness 交互域内测量（E3/E4/E5，待沙箱与授权），
   不要为认知任务模仿适配器收益。
4. 待运行时身份冻结后，960 槽 AUTH-3 确认集是最廉价的下一层独立证据。

（本报告与仓库同步推送；每个数字都可追溯到 `evidence/IJNANO/N03H/` 下
的密封哈希记录。）
