# IJH2-00 · Harness² 上游源码审计与 Windows 复现报告

上游版本：`google-research/harness2 @ 6868817518876de8fd170c6a8354daca273b6191`（论文 arXiv:2610.14224）
复现环境：原生 Windows，Python 3.12.16 venv，AMD Radeon RX 7900 XTX（gfx1100，Vulkan）
证据：`evidence/IJH2/upstream/`，补丁：`patches/ij_h2/windows-compat.patch`（对干净克隆的完整 diff）

## 1. 结论速览

| 项目 | 结果 |
|---|---|
| 源码机制审计（20 个机制域） | PASS — 4 个并行完整审读，file:line 证据入 atlas |
| 确定性 demo（parallel/sequential × k=1,2,3） | 打补丁后 PASS（6/6），补丁前 0/2 复现 W1 缺陷 |
| 上游测试（15 个文件） | 10 PASS / 5 FAIL（全部 POSIX 运行栈环境类，无补丁回归） |
| 预算恒等式 R=4k、P=3k | 独立验证 12/12 单元成立（含上游自身 assert_identity） |
| 官方基准（JobBench/LAB/WorkBuddy） | 本机 BLOCKED（Docker/WSL/POSIX 运行栈/许可证），如实记录不绕过 |
| Windows 适配 | 4 个最小补丁 + 2 个运行时旗标后可用；干净上游基线保留 |

## 2. 机制审计要点（RQ01/RQ05/RQ12 相关）

1. **任务级递归真实存在**：Propose→Probe→Compose→Select（recursion.py:141-311、354-460、463-577；selection.py）。
2. **"Harnessing 级递归"在代码中并非第二层递归**：它实现为跨任务的经验库传递（schedule.py:608-616 采纳写入、201-236 恢复重放、library.py 域内目录检索）。论文叙述与代码机制存在表述差异——对 RQ01 的直接回答：任务级忠实实现；harnessing 级=经验库线程化。
3. **并行 vs 顺序（RQ05）**：并行 = 2k 个 iid 候选 + k 个独立组合；顺序 = k 轮深度迭代、历史累积。**k=1 时二者提示词与证据完全等价**（除最终标签/run_id 与退化 similarity 字段）——即最小充分 k 的研究中 k=1 平行与顺序无行为差异。
4. **预算恒等式**：R=4k（k base + 2k 候选 + k final）、P=3k（k INV + k DOM + k 组合），ledger.py:26-34 定义、:89-113 强制（先查重复标签再查计数）。重试永不增加 rollout 计数；两模式同跑时 base 共享 → 实际执行 9k 而非 8k（审计发现，写入报告）。
5. **评分隔离（RQ12）**：RunView "Never carries a score"（spec.py:178）；选择器按种子匿名洗牌、只见交付物；judge 仅在选择提交后调用，None 永不缓存为零；19 类判分词泄露 tripwire。
6. **八组件全部真实存在**（无桩）：C1-C8 在两种 substrate 上均有强制的文件面约束与校验（tree.py validate）。上游对 C7 脚本/C8 插件无 OS 级隔离，Codex 执行器显式关闭沙箱（codex.py:166-167），文档披露过一次 rubric 下载事件（EXPERIMENTS.md:95-98）。

## 3. Windows 适配（最小补丁集）

| # | 位置 | 缺陷 | 修复 |
|---|---|---|---|
| W1 | schedule.py:311 | `import fcntl`（首次写 summary 即崩溃） | msvcrt/fcntl 可移植锁 |
| W2 | tree.py:140 | read_tree 键保留 OS 分隔符，反斜杠键静默失配（技能/脚本引用全失效） | `as_posix()` |
| W3 | proposer.py | subprocess/read_text 默认编码（cp1252 乱码） | 显式 utf-8 |
| W4 | runmark.py:119,127 | 标记文件默认编码读写 | 显式 utf-8 |

环境缺陷（非上游缺陷）：git autocrlf 破坏 vendored LF 夹具 → 上游 provenance 哈希按设计拦下 19 处（恢复 LF 后全过）；llama.cpp Vulkan **Flash-Attention K/V 回落 CPU** 导致解码 <5 tok/s（`--flash-attn off` 后实测 **112 tok/s**）；默认推理思考耗尽生成预算复现 14A A1 EMPTY 失败类（统一 T1 `--reasoning off`）。

未修（如实记录）：POSIX 运行栈测试 5 个文件（shebang 直执行、bash runner、SystemRoot 白名单）；官方基准的 killpg/Docker/.venv/bin 依赖。本地研究基板不依赖该栈。

## 4. 官方基准可行性（区别 A/B/C/D）

A. 上游确定性复现：**完成**（demo 6/6）。
B. 模型回灌的本地通道执行：**完成**（IJH2 本地基板，见 IJH2_02）。
C. 官方基准复现：**BLOCKED** — WorkBuddy 需 Docker（另有腾讯自定义许可含欧盟地域限制条款）、LAB 需 Pandoc/Poppler+POSIX venv 路径、JobBench 数据集可下载但其 Codex 执行器沙箱禁用违反本机安全规则。恢复条件见 BLOCKERS_IJH2.md B-IJH2-002。
D. JobBot 迁移研究：**进行中**（E01）。

## 5. 对 JobBot 的直接启示

- 引擎（递归+选择+账本+恢复）值得**整体移植**：设计上"评分不进优化回路"与 JobBot 的零未授权动作要求同构。
- k=1 已足够作为首夜优化档（平行=顺序）；更宽 k 的边际收益留待 E04。
- 经验库文件形态与 JobBot 岗位 SOP 积累天然同构，可直接采纳（ADOPT_NOW，见 atlas/ij_h2/adoption_recommendations.json）。
