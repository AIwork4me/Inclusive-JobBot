# IJH2_06_SOLVER_IMPROVER_COMPARISON

状态：【PARTIAL (E05)】

I0=LFM3-1.7B improver 在 E01 A2 全臂运转成功（提案/组合/经验反射均产出）；I1=Qwen3-8B、I2=Qwen3-14B 臂未派发。
阻塞：预算顺序；14B 与 2B solver 同时常驻不可行（24GB 约束），需顺序加载准入。
恢复条件：E05 24 任务 x 3 improver 臂，顺序加载并记录切换成本。

注意：improver 调用日志：evidence/IJH2/runs/e01_S1/improver_log.jsonl。注意 2B 选择器输出 ```choice 契约失败（NO_CHOICE，诚实记录）——选择器规模/提示是 E05 必测变量。
