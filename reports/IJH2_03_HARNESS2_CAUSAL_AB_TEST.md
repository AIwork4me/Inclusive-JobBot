# IJH2_03_HARNESS2_CAUSAL_AB_TEST

状态：【NOT_RUN (E02)】

E02 主因果矩阵（6 臂 x 48 任务）未派发。

阻塞：通宵预算内优先完成 E01 三模型筛查（预注册剪枝策略，分支级匹配块优先于单臂扩大）。
恢复条件：E01 完成后以同一管线扩容任务面板至 48（世界生成器已就绪），按 configs/ij_h2/experiment_plan.json §E02 臂定义发布新 scope。

注意： evidence/IJH2/runs/e01_S1 的 A1-vs-A2 配对为任务级首信号，不得外推为 48 任务结论。
