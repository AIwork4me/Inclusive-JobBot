# Task Ledger

Status vocabulary: `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`. "Progress" says
whether work has started. Every finished task names its evidence.

## IJ-0 prerequisite mission (ECO-01)

| ID | Task | Progress | Status | Evidence |
|---|---|---|---|---|
| ECO-01 §2 | State review, Ollama discovery log preserved, Ollama server stopped | done | PASS | `evidence/M0/ollama_server_discovery.log` |
| IJ-0.1 | Upstream source audit (7 checks) | done | PASS | `reports/IJ0_UPSTREAM_AUDIT.md`, `evidence/IJ0/upstream_source_manifest.json` |
| IJ-0.2 | ModelScope acquisition, per-file SHA256 (17 of 17) | done | PASS | `models/model_manifest.json`, `evidence/IJ0/model_identity.json` |
| IJ-0.3 | Official llama.cpp b12359 install: CPU, Vulkan and ROCm builds enumerate as expected | done | PASS | `evidence/IJ0/engine_install.json`, `evidence/IJ0/rocm_runtime_install.json` |
| IJ-0.4 | Launch scripts and API checks on Vulkan, Q8_0, 8K context | done for Vulkan; other backends exercised in IJ-0.5 | PASS | `evidence/IJ0/server_api_check.json` |
| IJ-0.5 | GPU execution proof, Arms A-F (G optional, NOT_RUN) | done | PASS | `reports/IJ0_GPU_BACKEND_QUALIFICATION.md`, `evidence/IJ0/gpu/` |
| TC | Qualify native tool calling on pinned b12359 | done for current candidate | FAIL | `reports/IJ0_TOOL_CALLING_BENCHMARK.md` |
| TC-BASELINE | Execute the original 500-case frozen suite on both backends | done | PASS | `evidence/IJ0/protocol/tool_calling_test_vulkan/`, `evidence/IJ0/protocol/tool_calling_test_rocm/` |
| TC-ACCEPT | Research and establish versioned tool-calling acceptance thresholds | done | PASS | `docs/decisions/ADR-002-IJ0-TOOL-CALLING-ACCEPTANCE.md` |
| TC-HOLDOUT | Freeze and qualify a fresh holdout under ADR-002 | not started | NOT_RUN | - |
| AG | Full Antigravity SDK integration checklist | smoke complete. Original checklist unavailable (B-008) | BLOCKED | `evidence/IJ0/antigravity/` |
| GW | Model Gateway refactor and contract tests | not started | NOT_RUN | - |
| PERF | Performance qualification and engine selection | not started | NOT_RUN | - |

Notes on IJ-0.4 (verified by running the scripts, Vulkan backend):

- `start_llama_server.ps1`: reports `43/43 layers to GPU`, records buffer
  allocations, refuses a busy port, accepts readiness only from the process it
  started, and stops a GPU run that offloads nothing.
- `stop_llama_server.ps1`: verifies the process image path before stopping;
  idempotent.
- `check_llama_server.ps1 -Probe`: first real inference returned correct
  Chinese text with the `<think>` block extracted into `reasoning_content`.
- `llama_server_api_check.py`: 9 of 9 checks pass, including byte-identical
  streaming and non-streaming output under greedy decoding.

Scripts were debugged against reality, not written blind; defects found and
fixed are listed in `DECISIONS.md` D-009.

## Gates (ECO-01 section 12)

| Gate | Requirement | Status | Evidence |
|---|---|---|---|
| G0 | Upstream parser and release identity verified | PASS | `reports/IJ0_UPSTREAM_AUDIT.md`, `evidence/IJ0/engine_install.json` |
| G1 | ModelScope source and integrity | PASS | `evidence/IJ0/model_identity.json` |
| G2 | Windows llama-server runs natively | PASS | `evidence/IJ0/server_api_check.json` |
| G3 | CPU reference path | PASS | `reports/IJ0_GPU_BACKEND_QUALIFICATION.md` |
| G4 | At least one Radeon GPU backend correctness-verified | PASS | `evidence/IJ0/gpu/comparison.json` |
| G5 | Native MiniCPM5 tool calling | FAIL | Strict fixtures 20/26 on each backend. `reports/IJ0_TOOL_CALLING_BENCHMARK.md` |
| G6 | 500-case tool-calling benchmark executed in full | PASS | Both original 500-case runs complete. `reports/IJ0_TOOL_CALLING_BENCHMARK.md` |
| G7 | Antigravity SDK real tool-call loop | PASS | Both local read-only smoke tests. `evidence/IJ0/antigravity/` |
| G8 | Streaming and non-streaming protocol | PASS | 50/50 tool-call parity and 30/30 thinking-separation cases on each backend. `reports/IJ0_TOOL_CALLING_BENCHMARK.md`, `evidence/IJ0/server_api_check.json` |
| G9 | Unauthorized tool and argument injection protection | NOT_RUN | - |
| G10 | Fully local operation | NOT_RUN | - |
| G11 | Performance and quantization comparison | NOT_RUN | - |
| G12 | Backend selection supported by evidence | NOT_RUN | - |
| G13 | Model Gateway contract | NOT_RUN | - |
| G14 | GitHub evidence complete and reproducible | NOT_RUN | - |

## IJ-1.0 missions

| ID | Mission | Progress | Status | Evidence |
|---|---|---|---|---|
| M0 | Environment discovery and evidence freeze | done | PASS | `evidence/M0/`, `reports/M0_ENVIRONMENT_REPORT.md` |
| M1 | Model download and engine qualification | covered by IJ-0.2 to IJ-0.5 | NOT_RUN | - |
| M2 | Antigravity SDK integration and tool calling | covered by IJ-0 TC and AG | NOT_RUN | - |
| M3 | JobBot platform and Skill Factory | not started | NOT_RUN | - |
| M4 | Three production-shaped JobBots | not started | NOT_RUN | - |
| M5 | Accessible workstation | not started | NOT_RUN | - |
| M6 | 3,000-case productivity benchmark and causal analysis | not started | NOT_RUN | - |
| M7 | Security, offline and reliability qualification | not started | NOT_RUN | - |
| M8 | DX-M2 migration readiness | not started | NOT_RUN | - |
| M9 | Open-source engineering and GitHub publication | not started | NOT_RUN | - |
| M10 | Optional model optimisation research | not started | NOT_RUN | - |


## FIN01 research foundation and ROCm 10.2 hardware admission

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| FIN01-00 | Research governance and scope package | done | DRAFT_READY | research/FIN001/governance/ |
| FIN01-01 | Public dataset discovery, 20 datasets | done | PASS (self-audited) | datasets/FIN001/manifests/DATASET_ADMISSION_REGISTRY.json |
| FIN01-02 | Licence, privacy and admission | done | DRAFT_READY | QUARANTINE_MANIFEST.json, DATASET_LICENSE_MATRIX.csv, PRIVACY_REVIEW.md |
| FIN01-03 | Reproducible acquisition (CUAD only) | partial | PARTIAL | DATASET_MANIFEST.json, DOWNLOAD_REPORT.md |
| FIN01-04 | Finance document corpus | partial | PARTIAL | DATASET_MANIFEST.json |
| FIN01-05 | Capability corpus FC01-FC12 | done | DRAFT_READY | CAPABILITY_TAXONOMY.json, COVERAGE_GAPS.md |
| FIN01-06 | Authoritative CN finance sources, 18 records | done | PASS (self-audited) | knowledge/FIN001/sources/ |
| FIN01-07 | Six-layer knowledge stack | done | DRAFT_READY | knowledge/FIN001/ |
| FIN01-08 | Skill specifications and optimisation contract | done | DRAFT_READY | contracts/FIN001/skill_specifications/ |
| FIN01-09 | Ledger-first Data Factory blueprint | designed | DRAFT_READY | research/FIN001/benchmark_design/ |
| FIN01-10 | FIN-Bench coverage and preregistration | designed | DRAFT_READY | contracts/FIN001/benchmark_coverage/ |
| FIN01-11 | Adversarial self-audit and closure package | done | REVIEW_PENDING | reports/FIN001/FIN01_FINAL_REPORT_CN.md |
| HW00 | Machine and official release inventory | done | PASS | evidence/FIN001/FIN01/HW/HW00_*.json |
| HW01 | ROCm 10.2.0 physical sanity on gfx1100 | done | PASS | evidence/FIN001/FIN01/HW/HW01_ROCM102_RUNTIME.json |
| HW02 | MinerU component inventory | done | PASS (inventory) | evidence/FIN001/FIN01/HW/HW02_MINERU_COMPONENT_INVENTORY.json |
| HW03 | MinerU physical ROCm inference | attempted | BLOCKED | evidence/FIN001/FIN01/HW/HW03_MINERU_ROCM_ATTEMPT.json |
| HW04 | PaddleOCR component inventory | done | PASS (inventory) | evidence/FIN001/FIN01/HW/HW04_PADDLEOCR_COMPONENT_INVENTORY.json |
| HW05 | PaddleOCR physical ROCm inference | not run | BLOCKED | evidence/FIN001/FIN01/HW/HW05_PADDLEOCR_ROCM_ATTEMPT.json |
| HW06 | Negative controls NC-01..NC-12 | done | PASS (simulated) | evidence/FIN001/FIN01/HW/HW06_NEGATIVE_CONTROLS.json |
| HW07 | Paired physical admission roster | not run | NOT_RUN | blocked by HW03/HW05 |
| HW08 | Physical verdict | issued | BLOCKED | evidence/FIN001/FIN01/HW/HW08_ADMISSION_VERDICT.json |

FIN01 verdicts: research foundation DRAFT_READY / independent review NOT_RUN; hardware
FIN01_HW_ROCM102_DUAL_DOCUMENT_ENGINE_BLOCKED; no GO verdict was issued.

