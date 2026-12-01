# FIN01 结果与证据索引

本文件把每一项结论绑定到具体文件与其 sha256 摘要，便于独立复核。
基线提交 b3ba47ca31156fd7dd0340dc9389eefc636eff06（PR #33，FIN-001 v0.3.0）。

## 一、结论（三项分开，不合并）

| 维度 | 结论 |
| --- | --- |
| 研究基础 | DRAFT_READY / REVIEW_PENDING，**未签发** FIN01_PUBLIC_DATA_KNOWLEDGE_FOUNDATION_GO |
| 硬件准入 | FIN01_HW_ROCM102_DUAL_DOCUMENT_ENGINE_BLOCKED |
| 独立评审 | NOT ASSIGNED，因此无任何资格认定 |

ROCm 10.2.0 运行时为**物理 PASS**（gfx1100，11/11 项），但 MinerU 与 PaddleOCR 的学习组件**均 BLOCKED**；
运行时 PASS 不等于文档模型 PASS，故不构成组合 GO。

## 二、如何复核

    python scripts\fin001\build_contracts.py --root . --check     # 契约与生成器一致
    python scripts\fin001\build_admission_registry.py --root .  # 准入登记可重建
    $env:PYTHONPATH=src; python -m fin01.cli validate --root .    # 期望 PASS，0 error
    python -m unittest discover -s tests\fin01 -t tests\fin01  # 期望 91 项 OK
    python scripts\tools\scan_sensitive.py                     # 期望 0 findings

硬件证据由以下命令产生，可在同型号机器上重跑：

    python scripts\fin001\hw\fetch_rocm_provenance.py --repo-root .
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\fin001\hw\collect_hw00_host.ps1 -RepoRoot .
    powershell -NoProfile -ExecutionPolicy Bypass -File scripts\fin001\hw\install_rocm102_windows.ps1 -RepoRoot .
    .runtime\rocm102\venv\Scripts\python.exe scripts\fin001\hw\run_hw01_sanity.py --repo-root .
    .runtime\mineru\venv\Scripts\python.exe scripts\fin001\hw\probe_mineru_rocm.py --repo-root .

## 三、证据清单

共 93 个受版本控制的证据与交付文件，合计 918754 字节。
摘要为 sha256 前 16 位；完整值见 FIN01_RELEASE_MANIFEST.json。

### 01 治理与范围

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| research/FIN001/governance/FIN01_AUTHORIZATION_BOUNDARY.json | 2178 | 7555eef2bd951c28 |
| research/FIN001/governance/FIN01_DEPENDENCY_MATRIX.json | 5062 | c769e424ac0f9d61 |
| research/FIN001/governance/FIN01_RESEARCH_SCOPE.md | 4993 | 34c35fd057093982 |

### 02 数据发现与获取

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| research/FIN001/data_discovery/DATASET_DISCOVERY.json | 20284 | 883cef4b4f97fa46 |
| research/FIN001/data_discovery/DATASET_DISCOVERY_REPORT.md | 59259 | 00248a6796e17c21 |
| research/FIN001/data_discovery/DOWNLOAD_REPORT.md | 2902 | cfd79a33858e7d18 |
| research/FIN001/data_discovery/FIN01_SOURCE_INVENTORY.json | 1441 | dca3df49dcd6d805 |
| research/FIN001/data_discovery/UPSTREAM_AUDIT_REPORT.md | 51330 | d6b4a33103695a0c |
| research/FIN001/data_discovery/UPSTREAM_REUSE_REGISTRY.json | 2367 | 9a67fdb4f5577bba |

### 03 许可与隐私

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| research/FIN001/license_review/PRIVACY_REVIEW.md | 2123 | 202e2d3d89ec213f |

### 04 数据集准入与清单

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| datasets/FIN001/corpus/CANONICAL_DOCUMENT_MAPPING.json | 3418 | f7aa5141fbb718b3 |
| datasets/FIN001/corpus/CORPUS_COVERAGE.json | 2023 | 755636b9cac9f4fb |
| datasets/FIN001/corpus/CORPUS_MANIFEST.json | 3874 | 2db44bfd5d542ffd |
| datasets/FIN001/fixtures/FIN01_SMOKE_FIXTURES.json | 13705 | 28ae766e25e21208 |
| datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY.json | 53904 | 73c6241469a9f9f9 |
| datasets/FIN001/manifests/DATASET_LICENSE_MATRIX.csv | 2768 | 765179a73048852d |
| datasets/FIN001/manifests/DATASET_LICENSE_MATRIX.json | 8672 | 7061f87d7ce4cda3 |
| datasets/FIN001/manifests/DATASET_MANIFEST.json | 6187 | 2ff2eea2221bf5dd |
| datasets/FIN001/manifests/QUARANTINE_MANIFEST.json | 6980 | 0c7f38570cc22aeb |
| datasets/FIN001/source_registry/ACQUISITION_ROSTER.json | 4070 | 6bc7bce473dd66ae |

### 05 权威知识来源

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| knowledge/FIN001/sources/FIN01_SOURCE_INVENTORY.json | 32113 | d8c764220536972d |

### 06 本体、指标与政策

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| knowledge/FIN001/ontology/FINANCE_METRIC_DICTIONARY.json | 4751 | ab789861675ee94a |
| knowledge/FIN001/ontology/FINANCE_ONTOLOGY.json | 2667 | 8543f5ac27fe0539 |

### 07 规则、SOP 与 Know-how

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| knowledge/FIN001/rules/FINANCE_RULE_REGISTRY.json | 12566 | 6ce4d2285dbd53a0 |

### 08 技能与基准契约

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| contracts/FIN001/benchmark_coverage/BENCHMARK_COVERAGE_MATRIX.json | 11639 | 9f5899b883d8986e |
| contracts/FIN001/benchmark_coverage/CAPABILITY_TAXONOMY.json | 3394 | 18ce1fafb7eca528 |
| contracts/FIN001/benchmark_coverage/EXPERIMENT_PREREGISTRATION_BLUEPRINT.json | 2898 | e60844ca964e9ee8 |
| contracts/FIN001/schemas/benchmark_coverage_matrix.schema.json | 4697 | e41ca642c8111678 |
| contracts/FIN001/schemas/dataset_admission_registry.schema.json | 8720 | 850b8bfc0535ad85 |
| contracts/FIN001/schemas/dataset_manifest.schema.json | 4882 | 89665acdd81f8f0b |
| contracts/FIN001/schemas/finance_knowledge_source.schema.json | 3799 | c4da37cb797db5f2 |
| contracts/FIN001/schemas/finance_rule_registry.schema.json | 5214 | 471d5f921b13db6b |
| contracts/FIN001/schemas/hw_admission_evidence.schema.json | 11581 | 0c2bdcb9ff4b1cfe |
| contracts/FIN001/schemas/skill_specifications.schema.json | 5083 | 9927866f17baefe1 |
| contracts/FIN001/skill_specifications/FIN01_SKILL_SPECIFICATIONS.json | 28836 | c801fdbabc45aeb1 |

### 09 硬件证据

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| evidence/FIN001/FIN01/HW/HW00_HOST_INVENTORY.json | 9063 | b133f6e55f6cda62 |
| evidence/FIN001/FIN01/HW/HW00_RELEASE_PROVENANCE.json | 18284 | 945bce920b5109a9 |
| evidence/FIN001/FIN01/HW/HW01_ROCM102_RUNTIME.json | 9046 | 140c0f7cb625e26d |
| evidence/FIN001/FIN01/HW/HW02_MINERU_COMPONENT_INVENTORY.json | 2027 | 4b95ce9e24bff302 |
| evidence/FIN001/FIN01/HW/HW03_MINERU_ROCM_ATTEMPT.json | 3659 | 9dc575beb6a14627 |
| evidence/FIN001/FIN01/HW/HW04_PADDLEOCR_COMPONENT_INVENTORY.json | 1503 | 261ff28d26bf0e02 |
| evidence/FIN001/FIN01/HW/HW05_PADDLEOCR_ROCM_ATTEMPT.json | 1072 | 78a4fdbaca5e9fb4 |
| evidence/FIN001/FIN01/HW/HW06_NEGATIVE_CONTROLS.json | 3674 | b04171439eb4f6dc |
| evidence/FIN001/FIN01/HW/HW08_ADMISSION_VERDICT.json | 11416 | 2c3791ea0ca36589 |

### 10 校验器与测试

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| src/fin01/__init__.py | 1099 | e8e715ccee91618e |
| src/fin01/__pycache__/__init__.cpython-312.pyc | 1107 | 6686d4c566a8e277 |
| src/fin01/__pycache__/cli.cpython-312.pyc | 10613 | 7874f8c331077169 |
| src/fin01/__pycache__/invariants.cpython-312.pyc | 39604 | c48f6707bf2eff89 |
| src/fin01/__pycache__/load.cpython-312.pyc | 4516 | 82b9ec300eb134ca |
| src/fin01/__pycache__/oracle_toy.cpython-312.pyc | 6914 | d4864c5abcb306e0 |
| src/fin01/cli.py | 7127 | 3b3fc2716ba91851 |
| src/fin01/invariants.py | 29560 | 08ad17e499536db9 |
| src/fin01/load.py | 3147 | c5eea426243fc06a |
| src/fin01/oracle_toy.py | 5466 | 25291ccef55c30e4 |

### 11 报告与清单

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| reports/FIN001/FIN01_FINAL_REPORT_CN.md | 11766 | dd3feff13570c368 |

### 12 脚本

| 文件 | 字节 | sha256 |
| --- | ---: | --- |
| scripts/fin001/__pycache__/acquire_datasets.cpython-312.pyc | 13419 | c4df552f1a93dc02 |
| scripts/fin001/__pycache__/build_admission_registry.cpython-312.pyc | 13097 | 524a0f376e4df2f4 |
| scripts/fin001/acquire_datasets.py | 8097 | a7f8a7e4e44c30b2 |
| scripts/fin001/build_admission_registry.py | 10312 | b2225e2ae1815151 |
| scripts/fin001/build_contracts.py | 26472 | 97a3e6ed6546d0d1 |
| scripts/fin001/build_corpus.py | 10966 | 70e5349d68c5ff26 |
| scripts/fin001/hw/attempt_mineru_rocm.ps1 | 3881 | cabebeea67773b0f |
| scripts/fin001/hw/attempt_mineru_rocm_stage2.ps1 | 2502 | 893e288081f14977 |
| scripts/fin001/hw/collect_hw00_host.ps1 | 7338 | 22277bd103c445c0 |
| scripts/fin001/hw/fetch_rocm_provenance.py | 7362 | ffb388dae75dcd47 |
| scripts/fin001/hw/install_rocm102_windows.ps1 | 4639 | d34b7a23cfcb4040 |
| scripts/fin001/hw/probe_mineru_rocm.py | 6334 | 2c2fd96469bf1146 |
| scripts/fin001/hw/run_hw01_sanity.py | 14983 | e8efda953afe1837 |

## 四、刻意未推送的内容

| 内容 | 位置 | 原因 |
| --- | --- | --- |
| 原始公开数据集（CUAD、FinQA，127,472,839 B） | .runtime/fin001/raw/ | 仓库策略禁止提交原始数据；仅提交清单、摘要与统计 |
| ROCm 10.2.0 轮子与虚拟环境 | .runtime/rocm102/ | 体积大且可重建；版本与 RECORD 摘要已记录在 HW01 证据中 |
| MinerU 虚拟环境 | .runtime/mineru/ | 同上；探针结果已入库 |
| 模型权重、缓存 | 无 | 本任务未下载模型权重 |

## 五、复审建议的优先顺序

1. datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY.json —— 20 个数据集中仅 2 个 ADMITTED，7 个许可无法核实。
2. evidence/FIN001/FIN01/HW/HW08_ADMISSION_VERDICT.json —— 五个组件的逐项结论与 probe_evidence 指针。
3. knowledge/FIN001/policy/FINANCE_REFERENCE_POLICY_PACK.json —— 适用期与未决解释（含 2023 年第 19 号公告停用一事）。
4. contracts/FIN001/schemas/ 与 src/fin01/invariants.py —— 失败关闭规则是否足够严格。
