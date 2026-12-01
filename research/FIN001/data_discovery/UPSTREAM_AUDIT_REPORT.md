# FIN-001 — Reusable-upstream audit: MinerU and PaddleOCR on AMD ROCm / Windows

| Field | Value |
|---|---|
| Audit id | FIN01-R / upstream-audit |
| Performed | 2026-12-01, Asia/Shanghai (single session; all HTTP reads below were made in this session) |
| Auditor | agent upstream-audit (delegated by lead) |
| Target repo (read-only) | Inclusive-JobBot, branch codex/ij0-tool-calling; no file in that tree was modified |
| Output | this file only: .scratch/fin01/research/UPSTREAM_AUDIT_RAW.md |
| Sources | GitHub REST API (api.github.com), raw.githubusercontent.com, pypi.org, stable.repo.amd.com, paddlepaddle.org.cn |

## Evidence rules used in this document

- **OBSERVED** = a value returned by an HTTP response I fetched, or exact text in a file/API payload I fetched. The URL is given.
- **CLAIM** = the project's own statement about itself or about results it reports. Quoted verbatim and attributed. A claim is not verification.
- **UNVERIFIED** = could not be established from content I actually fetched; the reason is stated. No gap is filled with a plausible value.
- No benchmark was executed, no package was installed, no GPU was used. This is a documentary audit.

## 0. Repository inventory — all eight repositories exist

Every repo below returned HTTP 200 from `GET https://api.github.com/repos/OWNER/NAME`, `GET .../commits?per_page=1` and `GET .../releases/latest`. **None returned 404. None is archived, disabled or private. None reports `fork: true`.**

| # | Repository | Default branch | HEAD sha (short) | HEAD commit date (UTC) | Last push (UTC) | Latest release | License (API) | Archived | size (KB) |
|---|---|---|---|---|---|---|---|---|---|
| 1 | AIwork4me/MinerU-ROCm | main | 5057cef | 2026-08-12T08:10:05Z | 2026-08-12T08:10:05Z | v1.2.0 | Apache-2.0 | false | 8191 |
| 2 | AIwork4me/PaddleOCR-VL-ROCm | main | 1bd1f4f | 2026-07-31T17:11:02Z | 2026-07-31T17:11:03Z | v0.1.1 | MIT | false | 4923 |
| 3 | AIwork4me/omnidocbench-amd-windows | main | 8f7284c | 2026-08-06T11:42:32Z | 2026-08-18T15:45:38Z | v1.6.1 | Apache-2.0 | false | 2308 |
| 4 | AIwork4me/OmniDocBench-ROCm | main | 1abd8be | 2026-07-31T15:06:39Z | 2026-08-01T08:45:58Z | v0.3.2 | Apache-2.0 | false | 774 |
| 5 | opendatalab/MinerU | master | 097de7f | 2026-11-18T09:20:25Z | 2026-12-01T02:57:14Z | mineru-4.2.3-released | NOASSERTION (see 5) | false | 191206 |
| 6 | PaddlePaddle/PaddleOCR | main | dab3fe3 | 2026-09-16T03:30:53Z | 2026-09-16T03:31:50Z | v3.7.0 | Apache-2.0 | false | 1970859 |
| 7 | ROCm/TheRock | main | 2686051 | 2026-12-01T00:57:05Z | 2026-12-01T05:43:53Z | therock-10.2 | MIT | false | 47726 |
| 8 | ggml-org/llama.cpp | master | a1973da | 2026-12-01T05:42:44Z | 2026-12-01T05:51:20Z | v1.1.0 | MIT | false | 524157 |

Reading note: for MinerU (#5) the repository-level `pushed_at` (2026-12-01) is later than the default-branch HEAD commit date (2026-11-18), i.e. the most recent push went to a non-default branch. Both values are reported; neither is inferred.

---

## 1. AIwork4me/MinerU-ROCm

| Field | Value |
|---|---|
| URL | https://github.com/AIwork4me/MinerU-ROCm |
| API | https://api.github.com/repos/AIwork4me/MinerU-ROCm |
| Description (OBSERVED) | "MinerU on AMD ROCm/Windows-HIP — evaluation-backed port. OmniDocBench v1.6: Linux W7900 pipeline 86.48 + VLM 95.56. Windows Strix Halo: pipeline 86.59 verified + VLM llama.cpp HIP 95.46 verified." |
| Default branch | main |
| HEAD | 5057cef4756ceedd0be4d3dfe68bec4fe27c64e1 (2026-08-12T08:10:05Z), "Merge pull request #26 from AIwork4me/agent/add-readme-hero" |
| Latest release | v1.2.0 — "MinerU-ROCm v1.2.0 — all platforms verified", published 2026-07-26T13:58:02Z, prerelease=false |
| Release assets (OBSERVED) | none (empty asset list) |
| License | Apache-2.0 (SPDX from API); README badge says "Apache-2.0 (+MinerU terms)" |
| Fork flag | false — no parent/source metadata. Its own README nevertheless describes it as a port OF a third-party project. |
| Stars / open issues | 6 / 2 |
| Created | 2026-07-18T22:50:08Z |

**What the project claims (CLAIM, verbatim from README.md):**

> "Evaluation-backed AMD ROCm port of [MinerU] — records tested **MinerU 3.4 pipeline** and **MinerU2.5-Pro** VLM results across AMD gfx1100 and gfx1151 configurations and multiple inference backends. **Not** a precision-aligned port: no same-page-set / same-engine CUDA control exists, and the upstream headline may use a different engine."

> "Where benchmarked. Linux ROCm: AMD gfx1100 (RDNA3), Radeon PRO W7900 (48 GB), ROCm 7.2, bf16, one GPU per run. Windows-HIP: gfx1151, Ryzen AI MAX+ 395 / Radeon 8060S, Windows ROCm 7.2.1."

**Audit findings**

- No release artifacts are published for v1.2.0; the tag carries documentation and scripts only (OBSERVED: empty `assets`).
- The port targets **MinerU 3.4 pipeline** and **MinerU2.5-Pro VLM**, while upstream latest is **4.2.3** (B.1). Reuse in FIN-001 would be against a superseded upstream major version. The version gap is stated by the port itself, not inferred by me.
- The README itself declares the comparison is not precision-aligned and that the official anchor is "community-verified, not official support" (CLAIM).
- Its scores are self-reported. I did not run or reproduce any benchmark: those numbers are **CLAIM**, not OBSERVED.

## 2. AIwork4me/PaddleOCR-VL-ROCm

| Field | Value |
|---|---|
| URL | https://github.com/AIwork4me/PaddleOCR-VL-ROCm |
| API | https://api.github.com/repos/AIwork4me/PaddleOCR-VL-ROCm |
| Description (OBSERVED) | "Lightweight PaddleOCR-VL inference with ONNXRuntime layout and ROCm-backed OpenAI-compatible VLM serving." |
| Default branch | main |
| HEAD | 1bd1f4f53e3cc8dd51cc0577769deaef3cf28404 (2026-07-31T17:11:02Z) |
| Latest release | v0.1.1, published 2026-07-17T14:34:18Z |
| Release assets (OBSERVED) | paddleocr_vl_rocm-0.1.1-py3-none-any.whl, paddleocr_vl_rocm-0.1.1.tar.gz, SHA256SUMS.txt |
| License | MIT (SPDX from API) |
| Fork flag | false |
| Stars / open issues | 5 / 0 |

**Claims (CLAIM, verbatim):**

> "This project uses a hybrid backend; the whole pipeline does **not** run through ROCm: Image -> PP-DocLayoutV3 / ONNX Runtime DirectML -> Region crops -> PaddleOCR-VL / llama.cpp HIP -> Markdown + JSON"

> "Release status: **v0.1.1 is RELEASED**; **G3 accuracy is PASS** at **Overall 95.99**. PaddleOCR confirmed the result out of band, and the project maintainer accepted it without another full run on 2026-07-17."

> "Verified scope: One Windows 11 / Radeon 8060S machine passed verified-cache setup, DirectML layout activation, managed-server smoke inference, and existing-server smoke inference. The exact AMD driver and HIP runtime versions were not captured, so ..."

**Audit findings**

- Third-party corroboration that **PaddleOCR-VL on Windows/AMD does not run on PaddlePaddle**: layout on ONNX Runtime **DirectML**, VLM on **llama.cpp HIP** (the project says so itself).
- Verification scope is one machine and, by its own text, driver/HIP versions were not captured. That is not a reproducible qualification.
- The package is `paddleocr_vl_rocm`, not PaddlePaddle. Reuse must not be reported as "PaddleOCR on ROCm".

## 3. AIwork4me/omnidocbench-amd-windows

| Field | Value |
|---|---|
| URL | https://github.com/AIwork4me/omnidocbench-amd-windows |
| API | https://api.github.com/repos/AIwork4me/omnidocbench-amd-windows |
| Description (OBSERVED) | "One-command OmniDocBench v1.6 evaluation setup on AMD Windows (ROCm/HIP). Model-agnostic: swap any document parsing model via adapters. PaddleOCR-VL-1.6 as reference. CDM formula scoring included." |
| Default branch | main |
| HEAD | 8f7284cdb5217a6a7c4633b1215d5204511a4c20 (2026-08-06T11:42:32Z) |
| Latest release | v1.6.1, published 2026-08-06T10:16:26Z |
| Release assets (OBSERVED) | evidence-manifest.json, sbom.cdx.json, SHA256SUMS |
| License | Apache-2.0 (SPDX from API) |
| Fork flag | false |
| Stars / open issues | 2 / 2 |

**Claims (verbatim):** "What is verified today: PaddleOCR-VL-1.6 on a Radeon 8060S (gfx1151) is the validated one-command reference profile, with a full-set result labelled **validated resumed** (not clean-room)." and "**MinerU uses a documented adapter workflow** with its own human-intervention gate (Python 3.12 + ROCm torch)".

**Audit findings**
- Self-declared evidence level is "validated resumed", **not clean-room** (CLAIM). It publishes an evidence manifest; I did not validate its digests.
- It is an evaluation harness (scoring + adapters), not a parser. Usable by FIN-001 only as a measurement rig, and only if its evidence is independently checked.

## 4. AIwork4me/OmniDocBench-ROCm

| Field | Value |
|---|---|
| URL | https://github.com/AIwork4me/OmniDocBench-ROCm |
| API | https://api.github.com/repos/AIwork4me/OmniDocBench-ROCm |
| Description (OBSERVED) | null — the repository has no description |
| Default branch | main |
| HEAD | 1abd8bee5f09e59eb659028649287d2a78a8b9ab (2026-07-31T15:06:39Z) |
| Latest release | v0.3.2, published 2026-07-23T02:29:37Z |
| Release assets (OBSERVED) | omnidocbench_rocm-0.3.2-py3-none-any.whl, omnidocbench_rocm-0.3.2.tar.gz, SHA256SUMS |
| License | Apache-2.0 (SPDX from API) |
| Fork flag | false |
| Stars / open issues | 0 / 0 |

**Claims (verbatim):** "The trusted comparison of document-parsing models on AMD ROCm. Benchmarked on real AMD GPUs. Reproducible. Open." Its generated registry table labels every third-party score as `community (...)`.

**Audit findings**
- Zero stars, no description, single-maintainer; its own table marks the scores `community`, i.e. not official upstream results (CLAIM).
- Relationship to `opendatalab/OmniDocBench` (fork / vendored / tooling only): **UNVERIFIED**. The API reports `fork: false` with no parent or source, and I did not inspect the tree. Name similarity is not evidence.

## 5. opendatalab/MinerU

| Field | Value |
|---|---|
| URL | https://github.com/opendatalab/MinerU |
| API | https://api.github.com/repos/opendatalab/MinerU |
| Description (OBSERVED) | "Transforms complex documents like PDFs and Office docs into LLM-ready markdown/JSON for your Agentic workflows." |
| Default branch | master |
| HEAD | 097de7f63f54722c9b805ee1c9a14a0c5b02e078 (2026-11-18T09:20:25Z), "Merge pull request #5782 from opendatalab/dev" |
| Last push (repo) | 2026-12-01T02:57:14Z |
| Latest release | mineru-4.2.3-released, published 2026-11-16T18:13:18Z (verified in B.1) |
| Release assets (OBSERVED) | mineru-4.2.3-py3-none-any.whl, release.json |
| License (API) | spdx **NOASSERTION**, name "Other", url null |
| License (actual, OBSERVED) | LICENSE.md: "MinerU is licensed under Apache License 2.0 and is subject to the additional terms below" — additional terms: separate commercial licence above 100M MAU or USD 20M monthly revenue, and an online-service attribution obligation, with automatic termination on breach. pyproject.toml declares `license = "LicenseRef-MinerU-Open-Source-License"`. https://github.com/opendatalab/MinerU/blob/master/LICENSE.md |
| Fork flag | false |
| Stars / open issues | 84,566 / 19 |
| Created | 2024-02-29 |

**Audit findings**
- The GitHub licence detector cannot classify it (NOASSERTION). The operative licence is **Apache-2.0 + additional terms**, not plain Apache-2.0. A redistribution or port must carry LICENSE.md.
- Real, actively maintained upstream: HEAD merges a PR two weeks after the 4.2.3 release.

## 6. PaddlePaddle/PaddleOCR

| Field | Value |
|---|---|
| URL | https://github.com/PaddlePaddle/PaddleOCR |
| API | https://api.github.com/repos/PaddlePaddle/PaddleOCR |
| Description (OBSERVED) | "Turn any PDF or image document into structured data for your AI. A powerful, lightweight OCR toolkit that bridges the gap between images/PDFs and LLMs. Supports 100+ languages." |
| Default branch | main |
| HEAD | dab3fe35379033fdcb2d0e9572fac0b36c9a9ebf (2026-09-16T03:30:53Z) |
| Latest release | v3.7.0, published 2026-06-11T12:09:14Z |
| Previous releases (OBSERVED) | v3.6.0 2026-05-28; v3.5.0 2026-04-21; v3.4.1 2026-04-14; v3.4.0 2026-01-29; v3.3.3 2026-01-20; v3.3.2 2025-11-13; v3.3.1 2025-10-29; v3.3.0 2025-10-16; v3.2.0 2025-08-21; v3.1.1 2025-08-15; v3.1.0 2025-06-29 |
| Release assets (OBSERVED) | none |
| License | Apache-2.0 (SPDX from API; pyproject `license = {text = "Apache License 2.0"}`) |
| Fork flag | false |
| Stars / open issues | 93,525 / 301 |

**Audit findings**
- `main` HEAD (2026-09-16) is about three months ahead of the newest tag (v3.7.0, 2026-06-11). Docs read from `main` may describe unreleased behaviour.
- The pip package is a thin wrapper: `paddleocr` declares `paddlex[ocr-core]>=3.7.0,<3.8.0` plus PyYAML/requests/aiohttp (OBSERVED in pyproject.toml). The pipelines (PP-StructureV3, PaddleOCR-VL) live in PaddleX.

## 7. ROCm/TheRock

| Field | Value |
|---|---|
| URL | https://github.com/ROCm/TheRock |
| API | https://api.github.com/repos/ROCm/TheRock |
| Description (OBSERVED) | "The HIP Environment and ROCm Kit - A lightweight open source build system for HIP and ROCm" |
| Default branch | main |
| HEAD | 26860511aff9ee578249aabe26774ec1b2edc68a (2026-12-01T00:57:05Z) |
| Latest release | therock-10.2, published 2026-11-18T10:12:48Z; release body is the single line "therock release v10.2" |
| Release assets (OBSERVED) | none |
| License | MIT (SPDX from API) |
| Fork flag | false |
| Stars / open issues | 1,475 / 1,440 |

## 8. ggml-org/llama.cpp

| Field | Value |
|---|---|
| URL | https://github.com/ggml-org/llama.cpp |
| API | https://api.github.com/repos/ggml-org/llama.cpp |
| Description (OBSERVED) | "LLM inference in C/C++" |
| Default branch | master |
| HEAD | a1973da637517382188ae271a268cc987bc95ed0 (2026-12-01T05:42:44Z) |
| Latest release | v1.1.0, published 2026-11-26T09:16:47Z |
| Release assets (OBSERVED) | nightly-tag.txt |
| License | MIT (SPDX from API) |
| Fork flag | false |
| Stars / open issues | 136,837 / 2,718 |

**Audit finding relevant to this dossier (OBSERVED, docs/build.md):** llama.cpp documents a HIP build on Windows for gfx1100.

> "- Using `CMake` for Windows (using x64 Native Tools Command Prompt for VS, and assuming a gfx1100-compatible AMD GPU): ... cmake -S . -B build -G Ninja -DGPU_TARGETS=gfx1100 -DGGML_HIP=ON ..."

> "The above example uses `gfx1100` that corresponds to Radeon RX 7900XTX/XT/GRE."

So the VLM engine MinerU wraps can be built with HIP on Windows for gfx1100 by upstream recipe — but that is not a MinerU-supported configuration (B.5).

---

# B. MinerU — release, tiers, models, engines, platform support

## B.1 Release verification

The URL supplied in the task is **correct and exists** (OBSERVED):

| Check | Result |
|---|---|
| `GET https://api.github.com/repos/opendatalab/MinerU/releases/tags/mineru-4.2.3-released` | HTTP 200; `tag_name` = **mineru-4.2.3-released**; `name` = **MinerU 4.2.3**; `published_at` = 2026-11-16T18:13:18Z; `prerelease` = false; `draft` = false |
| `GET .../releases/latest` | same release returned — so 4.2.3 is the newest non-prerelease release at audit time |
| `html_url` | https://github.com/opendatalab/MinerU/releases/tag/mineru-4.2.3-released |
| assets | mineru-4.2.3-py3-none-any.whl, release.json |

The tag is literally `mineru-4.2.3-released`; there is no bare `4.2.3` release tag in the API response. The release notes (body) cover per-file timeouts/recovery, WebUI recovery, Doclib index fixes, a vLLM/transformers compatibility pre-check and a DocVortex bump — they contain **no platform-support or GPU-vendor change**, and no mention of ROCm, HIP or AMD (OBSERVED by full-text read of the body).

## B.2 Parsing tiers / backends

Four tiers, confirmed both by docs and by source (`mineru/types.py`: `Tier = Literal["flash", "basic", "standard", "advanced"]`):

| Tier | `effort` | What runs | Evidence |
|---|---|---|---|
| **flash** | flash | Native PDF text / native document parsing (DocVortex); "Flash OCR" for scans and images; no VLM | docs/next/tiers.md; docs/en/usage/tiers.md |
| **basic** | medium | Small models only (ONNX **or** Torch). No VLM, no Torch required if ONNX | docs/next/tiers.md; docs/en/usage/tiers.md |
| **standard** | high | Small models **+ VLM** | docs/en/usage/tiers.md |
| **advanced** | xhigh | Same models and runtime as standard, more inference compute; no separate weight download | docs/next/tiers.md; README |

Verbatim (docs/en/usage/tiers.md):

> "| `flash` | Fast previews, indexing, native documents | Native PDF text / document parsing; Flash OCR for scans and images |"

> "| `basic` | OCR, formulas, and tables | ONNX or Torch small models; no local VLM required |"

> "| `standard` | Complex layouts and high-quality parsing | Small models + VLM |"

> "| `advanced` | More demanding quality requirements | Standard models and runtime, with more inference computation |"

Also (docs/next/tiers.md, my translation): the base package already provides ONNX and llama.cpp, and **Basic does not require an extra Torch install**. Office/OFD/EPUB/HTML/MHTML/CSV/TSV are always parsed at `flash` via DocVortex. Server startup tiers are basic/standard; a `standard` server serves basic+standard+advanced (README).

There is no separate "native" tier name: "native" is the flash path (deterministic parsing), and the code path for non-PDF formats is DocVortex, which is a different implementation from the PDF inference tiers.

## B.3 Learned models per tier

Source of truth for model files: `mineru/model/registry.py` (`MINERU_4_MODELS_ONNX.paths`, OBSERVED). Bundles: `MinerU-4_models_torch`, `MinerU-4_models_onnx` (HF `opendatalab/...`, ModelScope `OpenDataLab/...`).

| Role | Model | File in bundle | Used by |
|---|---|---|---|
| Layout | **PP-DocLayoutV2** | Layout/PP-DocLayoutV2/inference.onnx (+ inference.yml) | basic, standard, advanced |
| OCR detection | **PP-OCRv6 Tiny Det** | OCR/paddleocr/ch_PP-OCRv6_tiny_det_infer.onnx | basic+ (ordinary text) |
| OCR recognition | **PP-OCRv6 Small Rec** | OCR/paddleocr/ch_PP-OCRv6_small_rec_infer.onnx | basic+ |
| Seal detection | **PP-OCRv4 mobile det** (seal) | OCR/paddleocr/seal_PP-OCRv4_det_infer.onnx | basic+ (shares Small Rec) |
| Formula (MFR) | **PP-FormulaNet plus-M** | MFR/pp_formulanet_plus_m/PP-FormulaNet_plus-M.onnx | basic, standard, advanced |
| Table structure | **SLANet Plus** | Table/slanet-plus.onnx | basic+ |
| Table structure (UNet) | **UNet** | Table/unet.onnx | basic+ |
| Table classification | **PP-LCNet x1.0 table cls** | Table/PP-LCNet_x1_0_table_cls.onnx | basic+ |
| VLM | **MinerU2.5-Pro-2605-1.2B** | HF `opendatalab/MinerU2.5-Pro-2605-1.2B`; llama.cpp uses `jinzhenj/MinerU2.5-Pro-2605-1.2B-GGUF` with `MinerU2.5-Pro-2605-1.2B-Q8_0.gguf` + `mmproj-MinerU2.5-Pro-2605-1.2B-Q8_0.gguf` | standard, advanced only |

- docs/next/model-assets.md states both bundles use the same four directories `Layout/`, `OCR/paddleocr/`, `MFR/pp_formulanet_plus_m/`, `Table/`, and that the table files are byte-identical between the Torch and ONNX bundles.
- On standard/advanced in PDF text mode, inline formula slices outside tables are read by the **VLM** (Text Recognition), with per-slice fallback to MFR on failure (docs/next/tiers.md, my translation of the Chinese text).
- **UNVERIFIED:** the weights used by the `flash` tier's "Flash OCR" for scans/images. The docs name the behaviour but no separate Flash-OCR model bundle; `docs/next/tiers.md`, `docs/next/model-assets.md`, `docs/next/config.md`, `docs/en/reference/changelog.md`, `mineru/parser/tier.py` and `mineru/filetypes.py` do not identify it. I did not read the full source tree.

## B.4 Inference engines required

| Layer | Engines | Evidence |
|---|---|---|
| Small models | **ONNX Runtime** (default) or **PyTorch** | docs/en/usage/tiers.md backends table; pyproject extras |
| ONNX runtime packages | Windows x64: `onnxruntime-directml>=1.23,<2`; others: `onnxruntime>=1.24.4,<2`; Linux x86_64 additionally `onnxruntime-ep-webgpu>=0.4.0,<1` | pyproject.toml; docs/next/onnx-device.md |
| PyTorch stack | `torch>=2.7.0,<3`, `torchvision`, `transformers>=5.10.1,<6`, `accelerate>=1.5.1`, `safetensors` | pyproject.toml `[project.optional-dependencies] torch` |
| VLM (default) | **llama.cpp**, in-process, as `mineru-llama-cpp>=0.2.1,<1` — a **base** dependency, not an extra | pyproject.toml `dependencies` |
| VLM (optional) | **vLLM** `vllm>=0.19.1,<0.31.0 ; sys_platform == 'linux'`; **LMDeploy** `lmdeploy>=0.17.0,<0.19 ; sys_platform == 'win32'`; **MLX** (Apple, explicit, `mlx-vlm>=0.7.0,<0.8.0`) | pyproject.toml; docs/en/quick_start/extension_modules.md |
| VLM (remote) | any OpenAI-compatible endpoint via `model.vlm.server_url` | docs/en/usage/model_source.md |

So: PyTorch and Transformers are **optional** (basic works without them); ONNX Runtime is required; llama.cpp is required by default; vLLM is Linux-only and LMDeploy is the Windows `full` engine.

## B.5 Windows and ROCm support — what the docs actually say

**Windows: supported (OBSERVED).**

- Quick start documents Windows PowerShell activation (`.venv\Scripts\Activate.ps1`) alongside Linux/macOS: docs/en/quick_start/index.md. The support claim itself comes from README (next bullet) and the backends table below.
- docs/en/usage/tiers.md backends table:

> "| Windows x64, base package | ONNX / DirectML or CPU when no Torch accelerator runtime is available | llama.cpp |"

- README: "**Automatic acceleration across major platforms and GPUs:** Windows and Linux gain automatic ONNX acceleration for compatible Intel, AMD, and NVIDIA GPUs, alongside existing MPS/Metal support on macOS."

- README install note: "The default installation supports CPU inference on Windows, Linux, and macOS, as well as accelerated inference on compatible Intel, AMD, NVIDIA, and Apple Silicon GPUs, including integrated graphics."

- docs/en/usage/tiers.md scope statement: "The 4.1 Windows/Linux ONNX path supports compatible Intel, AMD, and NVIDIA GPUs; legacy vendor-accelerator guides remain scoped to MinerU <4."

- **AMD on Windows is real but it is DirectML, not ROCm.** docs/next/onnx-device.md has an explicit per-vendor DirectML metacommand table in which AMD is enabled for all four model groups (layout, MFR, rec, UNet), while Intel/NVIDIA have some switches off:

> "| 厂商 | layout | MFR | rec | UNet | ... | AMD | 开 | 开 | 开 | 开 |" (my translation: vendor table, AMD = on/on/on/on)

- The Windows VLM engine is llama.cpp, and llama.cpp on Windows in MinerU's docs is a **Vulkan** path: README tier table says for `standard`/`advanced` with ONNX + llama.cpp "CPU works, **Vulkan** recommended"; docs/next/onnx-device.md describes reading the llama device via "有效 Vulkan LUID 与 DXGI 关联" (effective Vulkan LUID correlated with DXGI) on Windows.

**ROCm: not a supported backend (OBSERVED).**

- Searching the MinerU docs I fetched (README, docs/en/usage/*, docs/en/quick_start/*, docs/en/deployment/*, docs/next/tiers.md, docs/next/model-assets.md, docs/next/onnx-device.md, docs/next/cli/mineru-kit-hardware.md) found ROCm mentioned in **one** place only, `docs/next/cli/mineru-kit-hardware.md`, and only as a property of the installed Torch build:

> "Torch（包括 `small_backend=auto` 最终选择 Torch）使用经过可用性验证的加速设备结论，包括 CUDA/ROCm、MPS、XPU 等。"

  (my translation: the Torch backend uses the availability-verified accelerator device, including CUDA/ROCm, MPS, XPU. A second sentence says the Torch CUDA/ROCm build version is displayed only when that device is selected.)

  This means MinerU will *report* a ROCm device if the user's own Torch build exposes one. It is **not** an install path, not a tested configuration, and not a build variant.

- There is no ROCm equivalent of the DirectML/WebGPU execution providers: Windows gets `onnxruntime-directml`, Linux gets `onnxruntime-ep-webgpu`, and nothing else (pyproject.toml; docs/next/onnx-device.md).

- The only documented escape hatch for accelerators MinerU does not support itself is DIY, and **ROCm is not named in it**:

> README: "If you have an `npu`, `gcu`, `musa`, `mlu`, or `sdaa` accelerator, you must install a suitable torch/vllm by yourself. Otherwise, only CPU are used by default `mineru` package."

> README tier-selection table: "| Linux/Windows with other accelerator | (depends) | PyTorch / vLLM | install custom torch/vllm by yourself |"

- Docker deployment is explicitly NVIDIA-only: "The general Docker setup targets Linux with NVIDIA GPUs (WSL2 on Windows). ... Docker deployment for non-NVIDIA devices is pending an update" (docs/en/quick_start/docker_deployment.md).

**Conclusion for B.5 (evidence-based, no extrapolation):** MinerU officially supports Windows, and officially accelerates AMD GPUs on Windows through **DirectML** for the ONNX small models plus **llama.cpp (Vulkan)** for the VLM. MinerU does not ship, test or document a ROCm backend; ROCm appears only as something the user's Torch installation might expose. A ROCm-based MinerU on Windows would be an unverified, self-built configuration.

**UNVERIFIED:** any MinerU 4.2.3 measurement on ROCm hardware; and whether MinerU 4.2.3 runs against TheRock's ROCm PyTorch wheels (nothing in the docs I read mentions TheRock).

---

# C. PaddleOCR — release, PaddleOCR-VL, inference stack, ROCm/Windows

## C.1 Latest stable release

**v3.7.0**, published 2026-06-11T12:09:14Z, `prerelease=false` (OBSERVED via `GET https://api.github.com/repos/PaddlePaddle/PaddleOCR/releases?per_page=12`). Full list in section 6. `main` HEAD (2026-09-16) is ahead of it.

## C.2 Does PaddleOCR-VL exist, and what version?

Yes. It exists both as a model series and as a documented pipeline inside this repository (OBSERVED):

- README: "**SOTA Document VLM**: Featuring **PaddleOCR-VL-1.6 (0.9B)**, the industry's leading lightweight vision-language model for document parsing. It achieves 96.3% accuracy on OmniDocBench v1.6 ..."
- docs/version3.x/pipeline_usage/PaddleOCR-VL.en.md: "**On May 28, 2026, we released PaddleOCR-VL-1.6. With an accuracy of 96.3%, PaddleOCR-VL-1.6 once again set a new benchmark on OmniDocBench v1.6 ...**"
- Lineage stated in the docs: PaddleOCR-VL v1 (core model **PaddleOCR-VL-0.9B**, NaViT-style visual encoder + ERNIE-4.5-0.3B language model, 109 languages) → **PaddleOCR-VL-1.5** → **PaddleOCR-VL-1.6** (architecture consistent with 1.5).

There is no separate GitHub release tag for PaddleOCR-VL; model versions ship with the `paddleocr`/PaddleX releases (latest tag v3.7.0).

## C.3 Inference stack

PaddleOCR 3.5+ exposes one `engine` switch; the supported values are (OBSERVED, docs/version3.x/inference_deployment/local_inference/inference_engine.en.md):

| Engine category | `engine` values | Description (quote) |
|---|---|---|
| PaddlePaddle framework | `paddle`, `paddle_static`, `paddle_dynamic` | "Runs on the PaddlePaddle framework." — default when nothing is specified |
| Transformers | `transformers` | "Runs on Hugging Face Transformers." (requires `transformers>=5.10.0`) |
| ONNX Runtime | `onnxruntime` | "Runs on ONNX Runtime." |

> "If `engine` is not explicitly specified, the default behavior remains the same as before: ... PaddleOCR uses the PaddlePaddle framework for inference in most cases."

For the VL pipeline specifically, the docs add serving backends: `PaddlePaddle`, `Transformers`, and `PaddlePaddle + vLLM / SGLang / FastDeploy`, plus `MLX-VLM`/`llama.cpp` combinations on some hardware (docs/version3.x/pipeline_usage/PaddleOCR-VL.en.md support matrix). So the stack is **PaddlePaddle first**, with Transformers and ONNX Runtime as alternatives — not an ONNX-first project.

## C.4 Does PaddlePaddle have ANY ROCm or Windows-GPU support?

### C.4.1 Windows GPU = NVIDIA CUDA only (OBSERVED)

PaddleOCR's own installation guide offers exactly three GPU wheels, all CUDA (docs/version3.x/paddlepaddle_installation.en.md):

> "python -m pip install paddlepaddle-gpu==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cu118/"
> "python -m pip install paddlepaddle-gpu==3.2.0 -i https://www.paddlepaddle.org.cn/packages/stable/cu126/"

PaddlePaddle's Windows pip guide is explicit (docs/install/pip/windows-pip.md, my translation): "If your computer has no NVIDIA GPU, install the CPU version"; "If your computer has an NVIDIA GPU ... GPU compute capability above 7.5"; GPU options are `cu118`, `cu126`, `cu129` only. **No AMD, ROCm or HIP option exists on the Windows install path.**

### C.4.2 ROCm exists, but only as Hygon DCU on Linux (OBSERVED)

The only ROCm/HIP-based PaddlePaddle distribution documented is the Hygon DCU build (docs/hardware_support/dcu/install_cn.md, my translation):

> "| 芯片型号 | 海光 Z100 系列芯片，包括 Z100、Z100L |"  (chip: Hygon Z100 series)
> "| 操作系统 | Linux 操作系统，包括 CentOS、KylinV10 |"  (OS: Linux — CentOS, KylinV10)
> "python -m pip install paddlepaddle-dcu==3.0.0 -i https://www.paddlepaddle.org.cn/packages/stable/dcu/"
> "cmake .. ... -DWITH_ROCM=ON -DWITH_RCCL=ON" ... "python -m pip install -U paddlepaddle_dcu-*-linux_x86_64.whl"

So PaddlePaddle's ROCm support is a **Linux x86_64 build for Hygon DCU (Z100)**, not for AMD Radeon, and not for Windows. I found no `paddlepaddle-rocm` distribution for Radeon in any document I read.

Observed index check: `https://www.paddlepaddle.org.cn/packages/stable/rocm/` returned **HTTP 200 with a 0-byte body** (no package listing), while `https://www.paddlepaddle.org.cn/packages/stable/dcu/` and `.../cu126/` returned real PEP-503 listings. I record the empty body as observed; I am not claiming the URL is officially absent.

### C.4.3 What PaddleOCR itself says about AMD GPUs (OBSERVED)

PaddleOCR-VL has a dedicated AMD GPU tutorial (docs/version3.x/pipeline_usage/PaddleOCR-VL-AMD-GPU.en.md):

> "PaddleOCR-VL has been verified for accuracy and speed on the AMD MI300X. However, due to hardware diversity, compatibility with other AMD GPUs has not yet been confirmed. We welcome the community to test on different hardware setups and share your results."

> "Local inference on this hardware currently supports only the PaddlePaddle inference engine."

But the manual-install command it then gives is the **CPU** index:

> "python -m pip install paddlepaddle==3.2.1 -i https://www.paddlepaddle.org.cn/packages/stable/cpu/"

and GPU acceleration is delivered only through Docker images with the vLLM backend:

> "docker run ... ccr-2vdh3abv-pub.cnc.bj.baidubce.com/paddlepaddle/paddleocr-genai-vllm-server:latest-amd-gpu paddleocr genai_server --model_name PaddleOCR-VL-1.6-0.9B ... --backend vllm"

The companion `deploy/paddleocr_vl_docker/accelerators/amd-gpu/compose.yaml` passes `/dev/kfd` and `/dev/dri` into both containers and sets `HIP_VISIBLE_DEVICES` in the docs' override example — Linux ROCm device nodes, not Windows.

Support matrix (same doc): AMD GPU column = PaddlePaddle **supported**, Transformers **in progress**, PaddlePaddle+vLLM **supported**, PaddlePaddle+SGLang **in progress**.

### C.4.4 Windows + VL acceleration (OBSERVED)

> "vLLM, SGLang, and FastDeploy cannot run natively on Windows. Please use our Docker images." (PaddleOCR-VL.en.md)

Combined with C.4.1, the Windows options are: PaddlePaddle-CPU, Transformers (whatever torch backend exists — CUDA or CPU), or `onnxruntime`. None of these is a ROCm GPU path for AMD on Windows.

**Conclusion for C:** PaddleOCR-VL exists and is current at 1.6 (0.9B). The stack is PaddlePaddle-first (paddle/paddle_static/paddle_dynamic), with Transformers and ONNX Runtime as alternatives. PaddlePaddle has **no ROCm build for AMD Radeon and no Windows GPU build other than CUDA**; its only ROCm/HIP product is the Hygon DCU Linux wheel. PaddleOCR's own AMD guide is Linux-Docker + vLLM on MI300X and states other AMD GPUs are unconfirmed.

**UNVERIFIED:** whether PaddleOCR's `engine=onnxruntime` accepts a DirectML execution provider on Windows (the docs only show `onnxruntime-gpu`/CUDA as the example and list CUDA EP names); I did not test it.

---
# D. ROCm/TheRock — what it is, what it builds, Windows/gfx1100 wheels, nightly-or-not

## D.1 What it is (project's own text, OBSERVED)

> "TheRock (The HIP Environment and ROCm Kit) is the open source build and release system for HIP and ROCm, and the top-level entry point that integrates ROCm's components into a single buildable, testable, and releasable product. Since ROCm 7.14, ROCm is built and released through TheRock, which replaces the previous monolithic release process with a modular workflow ..." (README.md)

> "TheRock represents the development branch of ROCm and this page documents the progress that each AMD GPU architecture is making towards being supported in a future released version of ROCm." (SUPPORTED_GPUS.md)

> "**This project is still under active development and is not yet stable for production use.**" (SUPPORTED_GPUS.md warning)

## D.2 What it builds

OBSERVED from README.md features list:

> "- Nightly releases of ROCm and PyTorch"
> "- A CMake super-project for HIP and ROCm source builds"
> "- Support for building PyTorch and JAX with ROCm from source"
> "- Operating system support including multiple Linux distributions and native Windows"
> "- Tools for developing individual ROCm components"
> "- Comprehensive CI/CD pipelines for building, testing, and releasing supported components"

Concretely (README feature flags + docs/development/windows_support.md component table): compiler toolchain (amd-llvm, comgr, hipcc, hipify), core runtime (clr, hipInfo), debug tools, profilers, comm libs (RCCL), math libs (BLAS/RAND/SOLVER/SPARSE, hipBLASLt, hipTensor, rocWMMA), MIOpen/hipDNN, media libs — plus external builds of PyTorch/JAX wheels and ROCm SDK tarballs / Python packages.

## D.3 Windows: yes; native Windows packages: not yet

RELEASES.md "Package availability" table (OBSERVED):

| Package type | Linux | Windows |
|---|---|---|
| ROCm Python packages | Available | **Available** |
| PyTorch Python packages | Available | **Available** |
| JAX Python packages | Available | - |
| ROCm tarballs | Available | **Available** |
| Native packages | Available | Planned (issue #1987) |

docs/development/windows_support.md (OBSERVED):

> "While Windows source builds of TheRock (including PyTorch!) are working for some expert developers, this support is relatively new and is not yet mature. There are several known issues and active development areas on the Windows platform support bringup (issue #36)."

Many components are marked unsupported on Windows: rocm_smi_lib, ROCR-Runtime, rocminfo, rocprofiler-sdk, rccl, rocJPEG, hipFile and others (same table).

## D.4 Does it publish Windows wheels for gfx1100?

**Yes.** Three independent pieces of evidence:

1. SUPPORTED_GPUS.md, "ROCm on Windows / AMD Radeon - Windows": the gfx1100 row is Build Passing, Sanity Tested and Release Ready (same status as gfx1201, gfx1151, gfx1103).
2. RELEASES.md GFX target lookup table: "AMD Radeon RX 7900 XTX / 7900 XT, PRO W7900 / W7800 | gfx1100 | device-gfx1100".
3. **OBSERVED on the published index** (https://stable.repo.amd.com/rocm/whl-next/, HTTP 200, PEP-503 listing):

| URL fetched | Observation |
|---|---|
| https://stable.repo.amd.com/rocm/whl-next/ | contains amd-torch-device-gfx1100, amd-torchvision-device-gfx1100, rocm-sdk-device-gfx1100 |
| https://stable.repo.amd.com/rocm/whl-next/amd-torch-device-gfx1100/ | 96 wheels, **46 `win_amd64`**, e.g. amd_torch_device_gfx1100-2.12.0+rocm10.0.0-cp312-cp312-win_amd64.whl |
| https://stable.repo.amd.com/rocm/whl-next/rocm-sdk-device-gfx1100/ | 6 wheels, 3 `win_amd64`: rocm_sdk_device_gfx1100 10.0.0 / 10.1.0 / 10.2.0 (py3-none-win_amd64) |
| https://stable.repo.amd.com/rocm/whl-next/torch/ | 96 wheels, 46 `win_amd64`, e.g. torch-2.11.0+rocm10.0.0-cp312-cp312-win_amd64.whl |

## D.5 Nightly-only?

**No longer.** OBSERVED:

- There is a **stable** channel: https://stable.repo.amd.com/rocm/whl-next/ for Python, https://stable.repo.amd.com/rocm/core/tarball/ for tarballs, .../core/packages/ for native packages. Separate nightly / prerelease / BKC / development channels also exist (RELEASES.md channel table).
- RELEASES.md: "The `repo.amd.com` layout documented below starts with ROCm 10.1 nightly releases and **ROCm 10.0 stable releases**."
- GitHub publishes versioned releases: latest is `therock-10.2` (2026-11-18), whose body is "therock release v10.2"; the stable index carries rocm-sdk-device-gfx1100 10.0.0 / 10.1.0 / 10.2.0.

Caveats that still apply (OBSERVED):

- README feature list still leads with "Nightly releases of ROCm and PyTorch".
- RELEASES.md: "Nightly packages are built from the latest ROCm code and may be unstable."
- The installation walkthrough in RELEASES.md is written around the nightly index (--index-url https://nightly.repo.amd.com/rocm/whl-next/), with the stable index presented as the same layout on a different host.

So the correct statement is: **TheRock is the upstream ROCm build/release system; it publishes both nightly and stable channels, including Windows win_amd64 wheels for gfx1100 — but Windows support is self-declared "relatively new and not yet mature".**

---

# E. Cross-cutting findings for the hardware-admission dossier

1. **Neither upstream project has a ROCm backend.** MinerU reaches AMD GPUs on Windows through ONNX Runtime **DirectML** (small models) and **llama.cpp/Vulkan** (VLM); PaddleOCR reaches AMD GPUs only through **Linux Docker + ROCm vLLM** (PaddleOCR-VL AMD guide) or third-party rewrites. No HIP execution provider, no ROCm wheel and no ROCm CI appear in either repository's files that I read.
2. **The only Windows-AMD evidence for these two engines comes from four small community repos** (sections 1-4): all self-reported, one maintainer, 0-6 stars, and the MinerU port pins MinerU **3.4** rather than 4.2.3. Useful prior art; not qualification evidence.
3. **Licence chain matters for reuse:** MinerU is Apache-2.0 **plus additional terms** (attribution for online services; commercial licence above 100M MAU or USD 20M monthly revenue). A port that ships MinerU code must carry LICENSE.md, not plain Apache-2.0.
4. **TheRock supplies the missing ROCm layer** (Windows gfx1100 torch 2.11/2.12 +rocm10.0.0 wheels), but neither MinerU nor PaddleOCR consumes it: MinerU pins torch>=2.7,<3 with no ROCm variant logic, and PaddlePaddle has no ROCm Radeon build at all.
5. **Single biggest technical blocker, MinerU:** there is no ROCm execution path in MinerU. Its Windows GPU story is DirectML (ONNX EP) + Vulkan (llama.cpp); the ROCm-capable VLM engines it can wrap are vLLM (Linux-only per its own pyproject marker) and, on Windows, LMDeploy in the NVIDIA-only `full` extra. Putting standard/advanced (the 4.2.3 headline tier) onto gfx1100 under ROCm therefore requires a hand-built llama.cpp-HIP + torch-ROCm stack that upstream does not test — a fork, not a configuration.
6. **Single biggest technical blocker, PaddleOCR:** PaddlePaddle itself. Its ROCm build is a **Linux x86_64 Hygon DCU** product and its Windows GPU build is **CUDA-only**, so the default engine cannot use an AMD GPU on Windows at all; the accelerated PaddleOCR-VL path (vLLM on ROCm) exists only as Linux containers with /dev/kfd, and PaddleOCR states that vLLM/SGLang cannot run natively on Windows.

---

## F. Machine-readable summary

```json
{
  "audit": {
    "id": "FIN01-R/upstream-audit",
    "performed_at_local": "2026-12-01T13:52:04+08:00",
    "method": "GitHub REST API + raw.githubusercontent.com + published package indexes; documentary only, no execution",
    "output": ".scratch/fin01/research/UPSTREAM_AUDIT_RAW.md"
  },
  "repos": [
    {
      "name": "AIwork4me/MinerU-ROCm",
      "url": "https://github.com/AIwork4me/MinerU-ROCm",
      "default_branch": "main",
      "head_sha": "5057cef4756ceedd0be4d3dfe68bec4fe27c64e1",
      "latest_release": "v1.2.0",
      "license": "Apache-2.0",
      "archived": false,
      "last_push": "2026-08-12T08:10:05Z",
      "fork_flag": false,
      "size_kb": 8191,
      "release_assets": [],
      "note": "Self-described port of MinerU; targets MinerU 3.4 pipeline + MinerU2.5-Pro VLM; numbers are CLAIM"
    },
    {
      "name": "AIwork4me/PaddleOCR-VL-ROCm",
      "url": "https://github.com/AIwork4me/PaddleOCR-VL-ROCm",
      "default_branch": "main",
      "head_sha": "1bd1f4f53e3cc8dd51cc0577769deaef3cf28404",
      "latest_release": "v0.1.1",
      "license": "MIT",
      "archived": false,
      "last_push": "2026-07-31T17:11:03Z",
      "fork_flag": false,
      "size_kb": 4923,
      "release_assets": [
        "paddleocr_vl_rocm-0.1.1-py3-none-any.whl",
        "paddleocr_vl_rocm-0.1.1.tar.gz",
        "SHA256SUMS.txt"
      ],
      "note": "Hybrid: DirectML layout + llama.cpp HIP VLM; not PaddlePaddle"
    },
    {
      "name": "AIwork4me/omnidocbench-amd-windows",
      "url": "https://github.com/AIwork4me/omnidocbench-amd-windows",
      "default_branch": "main",
      "head_sha": "8f7284cdb5217a6a7c4633b1215d5204511a4c20",
      "latest_release": "v1.6.1",
      "license": "Apache-2.0",
      "archived": false,
      "last_push": "2026-08-18T15:45:38Z",
      "fork_flag": false,
      "size_kb": 2308,
      "release_assets": [
        "evidence-manifest.json",
        "sbom.cdx.json",
        "SHA256SUMS"
      ],
      "note": "Evaluation harness; self-declared 'validated resumed (not clean-room)'"
    },
    {
      "name": "AIwork4me/OmniDocBench-ROCm",
      "url": "https://github.com/AIwork4me/OmniDocBench-ROCm",
      "default_branch": "main",
      "head_sha": "1abd8bee5f09e59eb659028649287d2a78a8b9ab",
      "latest_release": "v0.3.2",
      "license": "Apache-2.0",
      "archived": false,
      "last_push": "2026-08-01T08:45:58Z",
      "fork_flag": false,
      "size_kb": 774,
      "release_assets": [
        "omnidocbench_rocm-0.3.2-py3-none-any.whl",
        "omnidocbench_rocm-0.3.2.tar.gz",
        "SHA256SUMS"
      ],
      "note": "No description; results labelled 'community'; relation to opendatalab/OmniDocBench UNVERIFIED"
    },
    {
      "name": "opendatalab/MinerU",
      "url": "https://github.com/opendatalab/MinerU",
      "default_branch": "master",
      "head_sha": "097de7f63f54722c9b805ee1c9a14a0c5b02e078",
      "latest_release": "mineru-4.2.3-released",
      "license": "LicenseRef-MinerU-Open-Source-License (Apache-2.0 + additional terms)",
      "archived": false,
      "last_push": "2026-12-01T02:57:14Z",
      "fork_flag": false,
      "size_kb": 191206,
      "release_assets": [
        "mineru-4.2.3-py3-none-any.whl",
        "release.json"
      ],
      "note": "GitHub licence detector: NOASSERTION"
    },
    {
      "name": "PaddlePaddle/PaddleOCR",
      "url": "https://github.com/PaddlePaddle/PaddleOCR",
      "default_branch": "main",
      "head_sha": "dab3fe35379033fdcb2d0e9572fac0b36c9a9ebf",
      "latest_release": "v3.7.0",
      "license": "Apache-2.0",
      "archived": false,
      "last_push": "2026-09-16T03:31:50Z",
      "fork_flag": false,
      "size_kb": 1970859,
      "release_assets": [],
      "note": "main HEAD is ~3 months ahead of v3.7.0"
    },
    {
      "name": "ROCm/TheRock",
      "url": "https://github.com/ROCm/TheRock",
      "default_branch": "main",
      "head_sha": "26860511aff9ee578249aabe26774ec1b2edc68a",
      "latest_release": "therock-10.2",
      "license": "MIT",
      "archived": false,
      "last_push": "2026-12-01T05:43:53Z",
      "fork_flag": false,
      "size_kb": 47726,
      "release_assets": [],
      "note": "Release body is one line: therock release v10.2"
    },
    {
      "name": "ggml-org/llama.cpp",
      "url": "https://github.com/ggml-org/llama.cpp",
      "default_branch": "master",
      "head_sha": "a1973da637517382188ae271a268cc987bc95ed0",
      "latest_release": "v1.1.0",
      "license": "MIT",
      "archived": false,
      "last_push": "2026-12-01T05:51:20Z",
      "fork_flag": false,
      "size_kb": 524157,
      "release_assets": [
        "nightly-tag.txt"
      ],
      "note": "Documents a Windows HIP build for GPU_TARGETS=gfx1100"
    }
  ],
  "mineru": {
    "release_verified": {
      "url": "https://github.com/opendatalab/MinerU/releases/tag/mineru-4.2.3-released",
      "tag": "mineru-4.2.3-released",
      "name": "MinerU 4.2.3",
      "published_at": "2026-11-16T18:13:18Z",
      "is_latest": true,
      "prerelease": false
    },
    "tiers": [
      "flash",
      "basic",
      "standard",
      "advanced"
    ],
    "tier_meaning": {
      "flash": "native PDF/document parsing + Flash OCR for scans; no VLM",
      "basic": "ONNX or Torch small models; no VLM; Torch not required",
      "standard": "small models + VLM",
      "advanced": "same models/runtime as standard, more compute"
    },
    "models": {
      "layout": "PP-DocLayoutV2",
      "ocr_det": "PP-OCRv6 Tiny Det",
      "ocr_rec": "PP-OCRv6 Small Rec",
      "seal_det": "PP-OCRv4 mobile det",
      "formula": "PP-FormulaNet plus-M",
      "table_structure": [
        "SLANet Plus",
        "UNet"
      ],
      "table_cls": "PP-LCNet x1.0 table cls",
      "vlm": "MinerU2.5-Pro-2605-1.2B",
      "vlm_gguf": "jinzhenj/MinerU2.5-Pro-2605-1.2B-GGUF (Q8_0 + mmproj)"
    },
    "engines": {
      "small_model_backends": [
        "onnx",
        "torch"
      ],
      "onnx_runtime_windows": "onnxruntime-directml>=1.23,<2",
      "onnx_runtime_linux_extra": "onnxruntime-ep-webgpu>=0.4.0,<1 (linux x86_64 only)",
      "torch_stack": [
        "torch>=2.7.0,<3",
        "transformers>=5.10.1,<6",
        "accelerate",
        "safetensors"
      ],
      "vlm_default": "llama.cpp (mineru-llama-cpp>=0.2.1,<1, base dependency)",
      "vlm_linux": "vllm>=0.19.1,<0.31.0 (sys_platform == linux)",
      "vlm_windows": "lmdeploy>=0.17.0,<0.19 (sys_platform == win32)",
      "vlm_apple": "mlx (explicit, mlx-vlm)",
      "vlm_remote": "OpenAI-compatible model.vlm.server_url"
    },
    "windows_supported": true,
    "windows_gpu_paths": [
      "ONNX Runtime DirectML (small models, incl. AMD)",
      "llama.cpp (VLM; Vulkan on Windows)"
    ],
    "rocm_supported": false,
    "rocm_evidence": "Only mention in docs reviewed: docs/next/cli/mineru-kit-hardware.md - the Torch backend may report a CUDA/ROCm device from the installed torch build. No ROCm install path, wheel, execution provider or CI.",
    "unverified": [
      "Flash-OCR weights identity",
      "any MinerU 4.2.3 measurement on ROCm",
      "MinerU 4.2.3 against TheRock ROCm torch wheels"
    ],
    "biggest_blocker": "No ROCm execution path in MinerU: Windows GPU = DirectML + Vulkan llama.cpp; vLLM is Linux-only and the Windows full-extra VLM engine (LMDeploy) is documented only for NVIDIA. A ROCm gfx1100 standard/advanced deployment requires a hand-built llama.cpp-HIP + torch-ROCm stack that upstream does not test."
  },
  "paddleocr": {
    "latest_stable_release": "v3.7.0",
    "latest_stable_release_published": "2026-06-11T12:09:14Z",
    "paddleocr_vl": {
      "exists": true,
      "current": "PaddleOCR-VL-1.6 (0.9B)",
      "released": "2026-05-28 (per docs)",
      "lineage": [
        "PaddleOCR-VL v1 / 0.9B",
        "PaddleOCR-VL-1.5",
        "PaddleOCR-VL-1.6"
      ],
      "omnidocbench_v16": "96.3% (claimed)"
    },
    "inference_stack": {
      "default": "PaddlePaddle",
      "engines": [
        "paddle",
        "paddle_static",
        "paddle_dynamic",
        "transformers>=5.10.0",
        "onnxruntime"
      ],
      "vl_serving_backends": [
        "PaddlePaddle",
        "Transformers",
        "vLLM",
        "SGLang",
        "FastDeploy",
        "MLX-VLM",
        "llama.cpp"
      ]
    },
    "paddlex_dependency": "paddlex[ocr-core]>=3.7.0,<3.8.0",
    "rocm_support": {
      "amd_radeon": false,
      "hygon_dcu_linux": true,
      "windows_rocm": false,
      "evidence": "docs/hardware_support/dcu/install_cn.md: Hygon Z100 series, OS = Linux (CentOS/KylinV10), paddlepaddle-dcu wheel is linux_x86_64, built with -DWITH_ROCM=ON"
    },
    "windows_gpu_support": {
      "nvidia_cuda": true,
      "amd": false,
      "wheels": [
        "cu118",
        "cu126",
        "cu129"
      ],
      "evidence": "docs/install/pip/windows-pip.md requires an NVIDIA GPU; PaddleOCR installation guide offers cu118/cu126"
    },
    "amd_gpu_notes": "PaddleOCR-VL AMD GPU tutorial: verified on MI300X only, other AMD GPUs unconfirmed; local inference only via the PaddlePaddle engine; GPU acceleration via Linux Docker (vLLM, /dev/kfd); vLLM/SGLang/FastDeploy cannot run natively on Windows",
    "unverified": [
      "PaddleOCR engine=onnxruntime with a DirectML execution provider on Windows"
    ],
    "biggest_blocker": "PaddlePaddle has no ROCm build for AMD Radeon and no non-CUDA Windows GPU build; its ROCm product is Linux x86_64 Hygon DCU. The only accelerated PaddleOCR-VL AMD path is Linux containers with ROCm vLLM, and vLLM/SGLang cannot run natively on Windows."
  },
  "therock": {
    "what": "The HIP Environment and ROCm Kit: open source build and release system for HIP and ROCm; since ROCm 7.14 ROCm is built and released through TheRock",
    "builds": [
      "ROCm components (compiler, core runtime, math/cv/ml libs, profilers)",
      "external builds: PyTorch and JAX wheels",
      "ROCm SDK tarballs",
      "ROCm Python packages"
    ],
    "windows": {
      "supported": true,
      "python_packages": true,
      "pytorch_packages": true,
      "tarballs": true,
      "native_packages": "planned (issue #1987)",
      "maturity": "self-declared relatively new and not yet mature; many components unsupported on Windows"
    },
    "gfx1100_windows": {
      "supported": true,
      "evidence": [
        "SUPPORTED_GPUS.md Windows Radeon table: gfx1100 Build Passing + Sanity Tested + Release Ready",
        "stable index: amd-torch-device-gfx1100, 46 win_amd64 wheels (e.g. 2.12.0+rocm10.0.0)",
        "stable index: rocm_sdk_device_gfx1100 10.0.0 / 10.1.0 / 10.2.0 win_amd64",
        "stable index: torch 2.11.0+rocm10.0.0 win_amd64"
      ]
    },
    "nightly_only": false,
    "channels": {
      "stable": "https://stable.repo.amd.com/rocm/whl-next/",
      "nightly": "https://nightly.repo.amd.com/rocm/whl-next/",
      "prerelease": "https://rc.repo.amd.com/rocm/whl-next/",
      "bkc": "https://bkc.repo.amd.com/rocm/whl-next/",
      "development": "https://dev.repo.amd.com/rocm/whl-next/"
    },
    "latest_github_release": "therock-10.2"
  }
}
```

_End of audit._
