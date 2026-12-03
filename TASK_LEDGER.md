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

## FIN01.1 public-data closure, MinerU Agent-first AMD GPU admission (v0.4.0)

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| C00 | Reproduce-first validator audit | done | PASS (9 repaired / 3 deferred then closed in A01/C01/C02) | evidence/FIN001/FIN011/C00_VALIDATOR_AUDIT.json |
| A00 | Dataset license correction (rights_v2) | done | DRAFT_READY (self-corrected; independent data reviewer NOT_ASSIGNED) | DATASET_ADMISSION_REGISTRY_V2.json |
| A01 | Effective data-use authorization gate | done | PASS (fail-closed; all decisions PENDING_REVIEW) | contracts/FIN001/authorization/ |
| A02 | Acquisition closure + hardened downloader | done | PASS (15/15 artifacts physically verified, 2.87 GB) | DATASET_MANIFEST_V2.json |
| A03 | Official CN voucher standards | done | PASS (9 XBRL packages + guide, magic-verified) | knowledge/FIN001/vouchers/ |
| A04 | 60-doc development roster frozen | done | FROZEN (60 OCR slots + 6 native-XML items, 3 strata) | datasets/FIN001/roster/ |
| B00 | Official host/software preflight | done | PASS (WinML EP eligible) / ROCm official-driver lane BLOCKED (B-010) | evidence/FIN001/FIN011/B00_WINML_ROCM_PREFLIGHT.json |
| B01 | gfx1100 AMDGPU EP canary (direct registration) | done | PASS (node-attributed kernel, CPU parity) | evidence/FIN001/FIN011/B01_AMDGPU_EP_CANARY.json |
| B02 | MinerU 4.2.3 execution map | done | PASS | evidence/FIN001/FIN011/B02_MINERU_EXECUTION_MAP.json |
| B03 | MinerU small models on AMDGPU EP | done | PARTIAL (5/8 PASS; layout/mfr/slanet BLOCKED on EP-side MIGraphX causes) | evidence/FIN001/FIN011/B03_MINERU_SMALL_MODELS_AMDGPU_EP.json |
| B04 | VLM on ROCm 10.2/HIP | blocked | BLOCKED (no C++ toolchain B-005; Vulkan substitute disallowed; recipe pinned from MinerU-ROCm) | evidence/FIN001/FIN011/B04_VLM_ROCM_HIP_ATTEMPT.json |
| C01 | Backend-aware admission contract v2 | done | PASS (contract + validator + tests) | contracts/FIN001/schemas/hw_admission_v2.schema.json |
| C02 | Loader authorization/verification enforcement | done | PASS | src/fin01/data_loading.py |

FIN01.1 running verdicts (no combined GO issued): AMDGPU EP lane physically proven for the
canary and 5/8 small models; VLM HIP lane BLOCKED on toolchain; all data use remains
PENDING_REVIEW (no independent reviewer assigned); historical FIN01 evidence unchanged.

## FIN01.2 MinerU four-tier full-GPU runtime closure (mission/fin01-2-mineru-four-tier-closure)

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| R00 | Continuation reconciliation (branch/remote/PR/worktrees/GPU/F09 queue checkpoint) | done | PASS (remote HEAD reconciled 6e75f683 -> 95d1d242 after scan gate) | session commit trail |
| R01 | Host prerequisites re-verified | done | BLOCKED-PRESERVED (B-005 toolchain absent; B-010 driver 32.0.21030.2001 unchanged; B-011 disclosed) | evidence/FIN001/FIN012/F00_OWNER_DECISIONS.md |
| F09-q | Managed-server backend-flip root cause + pinned onnx route | done | PASS (torch 2.15.0+rocm10.2.0 made small_backend=auto resolve to torch; PytorchPaddleOCR fp16 hipErrorInvalidDeviceFunction; config+launcher now pin small_backend=onnx, source=auto; re-fetched VLM GGUF/mmproj verified byte-identical to pinned manifest) | evidence/FIN001/FIN012/F09_SERVER_GENERATION.json |
| F09-ctl | Generation-bound server lifecycle controller (stale endpoint/lock/queue recovery, models-loaded readiness gate) | done | PASS (tracked source scripts/fin001/f09_server_ctl.py) | evidence/FIN001/FIN012/F09_SERVER_GENERATION.json |
| F09 | 8-doc basic prewarm + cache verification (B08 historical blocker) | done | PASS (8/8 cache verified via local; fresh-parse cold shapes banked, repeat docs instant) | evidence/FIN001/FIN012/F09_PREWARM_RUN.json |
| F09-abc | A/B/C retrieval feasibility on primary population | done | PASS-EXECUTED, then ROOT-CAUSE CORRECTED (0.50 was a checker artifact: frozen evidence literals contain CJK-Latin spaces that OCR strips; whitespace-normalized rerun: A=1.0 all 8 docs (parse completeness proven), B/C=0.688 (genuine snippet/bounded-window coverage loss on clause-level evidence - the preregistered trade-off, now measured honestly)) | evidence/FIN001/FIN012/F09_ABC_RUN.json |
| R02a | Strict AMDGPU EP harness acquisition + dry-run | done | PASS (radeon-ep HARNESS_READY; physical gate PASS DID 0x744C; MinerU-model adapter + assets pending) | evidence/FIN001/FIN012/R02_RADEON_EP_ASSESSMENT.json |
| R08a | VLM engine official prebuilt identity | done | PASS (b9892 win-hip asset llama-server sha256 == pinned aaf567c3...; hipBLAS bundled; gfx1100+ROCm10.2 physical smoke NOT_RUN yet) | evidence/FIN001/FIN012/R08_LLAMA_CPP_B9892_WIN_HIP_IDENTITY.json |
| R08b/R09a | HIP engine physical smoke on gfx1100 + ROCm10.2 user-mode | done | PASS (device detection ROCm0 RX 7900 XTX; DLL provenance ggml-hip@asset + amdhip64_7/amd_comgr@rocm102 wheels; real multimodal inference 2.3s/1587 prompt toks, correct synthetic-statement extraction; #26929 not reproduced; per-component attribution + VRAM NOT_MEASURED - full R09 pending) | evidence/FIN001/FIN012/R08_R09_HIP_ENGINE_PHYSICAL_SMOKE.json |
| R09 | VLM component-level GPU admission (6-canary roster + witness battery) | done | PASS (6/6 canaries incl. formula+chart fixtures; image tokens 1587-1600 in every prompt; greedy determinism 3x3; fresh-process 1.8s; DLL provenance pinned; VRAM peak 2.10 GiB; decode differential 3.63x vs -ngl 0 CPU, prompt 1.36x disclosed as non-discriminating for 1.2B; teardown clean) | evidence/FIN001/FIN012/R09_VLM_ADMISSION.json |
| R10 | MinerU VLM HIP integration (http-client route) | done | PASS (standard-tier parse of cn_invoice_syn_01 through model.vlm.server_url -> pinned b9892 win-hip llama-server; 13 MinerU-originated multimodal requests served; content check ok; tier distinction carried by executed VLM stages; config restored + teardown clean). In-process routes forensically closed: full DLL swap = pyd ABI pin (ERROR_PROC_NOT_FOUND), backend inject = DL interface guard skips ggml-hip (Vulkan0 stays); upstream ships no HIP wheel | evidence/FIN001/FIN012/R10_VLM_INTEGRATION.json, R10_INPROCESS_ABI_FORENSICS.json |

FIN01.2 running verdicts: F09 lane operational through the pinned AMDGPU-EP onnx route
(ocr_det/rec + seal_det on EP with persistent MIGraphX cache; layout CPU-explicit per F04);
R04/R05/R06 (layout AV, mfr, slanet) remain BLOCKED upstream-side; VLM physical admission
pending GPU-window smoke; no combined GO issued.


## FIN01.2-FULL production qualification campaign (mission/fin012-mineru-production-qualified-integration)

Primary lane: AIwork4me/MinerU-ROCm `mission/mineru-windows-gfx1100-rocm102-production-rc`
(governance artifacts + formal engineering live there; see its missions/FIN012/).

| ID | Task | Progress | Status | Evidence |
| --- | --- | --- | --- | --- |
| M00.1 | Repository/GitHub/asset audit (both repos, PRs, branch collisions, reusable assets) | done | PASS | MinerU-ROCm missions/FIN012/EXPERIMENT_PREREGISTRATION.md |
| M00.2 | Historical FIN01.1/FIN01.2-R classification (PHYSICAL_VERIFIED/HISTORICAL_REFERENCE/etc.) | done | PASS | MinerU-ROCm missions/FIN012/EXPERIMENT_PREREGISTRATION.md |
| M00.3 | Preregistration frozen (order verbatim + 11 governance artifacts; thresholds PROPOSED) | done | FROZEN / REVIEW_PENDING | MinerU-ROCm missions/FIN012/ |

Predecessor four-tier evidence (evidence/FIN001/FIN012/) stays immutable; new
campaign evidence lands in evidence/FIN001/FIN012_FULL/ and on the MinerU-ROCm
mission branch. No gate credit inherited from predecessor runs.

| M01.1 | Official platform preflight re-collection + live official-matrix verification | done | PASS (author-executed REVIEW_PENDING) | evidence/FIN001/FIN012_FULL/M01_PLATFORM_PREFLIGHT.json, M01_OFFICIAL_REQUIREMENTS.json |
| OV-W00.1 | Overnight readiness-matrix reconciliation (contract row closed; dataset d386947f vs evaluator 2b161d0 disambiguation) | done | PASS | evidence/FIN001/FIN012_FULL/BENCHMARK_READINESS_MATRIX.json + MinerU-ROCm missions/FIN012/W00_STATE_RECONCILIATION.json |
| OV-W00.2 | Overnight auth preflight: REAL gate_use invocation for OmniDocBench-v1.6 (order Overnight v1.0 §4 W00.2) | done | BLOCKED-VERIFIED (DENIED fail-closed x3 axes; FORMAL_BENCHMARK_BLOCKED_AUTHORIZATION; no formal-data inference tonight) | evidence/FIN001/FIN012_FULL/OVERNIGHT_AUTH_PREFLIGHT.json |
| M01.2 | ROCm 10.2 physical capability re-verification + 10-min sustained execution | done | PASS 11/11 + sustained 493k iters/822 it/s/0 errors (author-executed REVIEW_PENDING) | evidence/FIN001/FIN012_FULL/M01_ROCM102_SANITY.json, M01_PLATFORM_PREFLIGHT.json |
| M01.3 | AMDGPU EP 8-point verification | done | PASS 8/8 (catalog separately-reported; parity bitwise 0.0; restart digests identical; negative rejection structured) | evidence/FIN001/FIN012_FULL/M01_AMDGPU_EP_VERIFICATION.json |

M01 verdict: G01/G02 basis established author-executed REVIEW_PENDING. MB-010
(driver) and MB-011 (OS) remain open owner-decision/disclosure items; MB-005
impact limited to from-source builds. EP-internal MIGraphX version recorded
(7.15.2611.126), distinct from ROCm SDK MIGraphX 2.19.0.
| M02.1 | Source-level execution graph + MODEL_LOCK hard freeze | done | PASS (8 components graph-inspected: nodes/ops/dynamic dims/Loop-Tile; mfr+slanet carry Loop = structural EP-rejection correlate; denominator literal scan finds no ninth learned model) | evidence/FIN001/FIN012_FULL/M02_EXECUTION_MAP.json |
| M03.1 | VLM identity confirmation from MinerU 4.2.3 source | done | PASS (registry.py MINERU_2_5_PRO_2605_1_2B_GGUF; on-disk set exact match; hashes pinned in MinerU-ROCm MODEL_LOCK) | MinerU-ROCm missions/FIN012/MODEL_LOCK.json |
| M03.2-3.4 | VLM lane re-verification under frozen contracts (identity/device/DLL/residency + 13-scenario functional roster) | done | PASS all gates (engine+weights+mmproj sha-pinned; ROCm0 RX 7900 XTX via --list-devices; ggml-hip@asset + amdhip64@rocm102 DLL map; VRAM peak 2.25GB; image-bearing prompts 1586-1600 tok; 13/13 scenarios incl. multi-image long-context; 3x greedy determinism; boundary recorded: engine handles 6217-tok prompt at 17.9k tok/s but 1.2B model EOS-degenerates on long distractor filler) | evidence/FIN001/FIN012_FULL/M03_VLM_VERIFICATION.json |
