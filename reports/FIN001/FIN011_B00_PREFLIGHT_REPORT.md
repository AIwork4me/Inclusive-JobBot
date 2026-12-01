# FIN01.1 B00 — Official Host and Software Preflight Report

- Mission: FIN01.1 (spec v0.4.0), workstream B00
- Collection evidence: `evidence/FIN001/FIN011/B00_WINML_ROCM_PREFLIGHT.json` (script `scripts/fin001/hw/collect_b00_preflight.py`, read-only)
- Historical baseline: `evidence/FIN001/FIN01/HW/HW00_HOST_INVENTORY.json` (preserved, unchanged)

## 1. Physical host identity (verified this run)

| Item | Value |
|---|---|
| OS | Windows 11 Pro, build 26300 (26H2) |
| CPU | i7-13700K, RAM 32 GiB |
| Physical GPU | AMD Radeon RX 7900 XTX, PCI VEN_1002&DEV_744C, REV_C8 |
| DXGI identity | vendor 0x1002, device 0x744c, dedicated VRAM 25,753,026,560 bytes; three enumerated AMD adapter LUIDs (`00011baf`, `0001e181`, `394e41b3`) — session/display topology duplicates of the same physical device |
| HIP identity | gfx1100 (verified historically in HW01, torch.version.hip 7.17.26434) |
| Driver | 32.0.21030.2001 (2025-09-25), Windows Update WHQL branch, no official Adrenalin marketing mapping |
| GPU ownership | no competing GPU processes at collection time; single-writer confirmed |

## 2. Official requirements vs host (primary-source quotes in the evidence JSON)

### 2.1 Windows ML 2.x AMDGPU Execution Provider lane

| Requirement | Official value | Host status |
|---|---|---|
| Driver | "Adrenalin Edition 24.12.1 or later" (min for AMDGPU EP) | **SATISFIED** (host predates 26.x but postdates 24.12.1 = 32.0.12033.1030); caveat: host driver is a Windows Update WHQL driver, not an AMD.com Adrenalin package |
| Windows ML package | Microsoft.Windows.AI.MachineLearning ≥ 2.5.96 (2026-10-26) | **NOT INSTALLED** system-wide (Appx shows WindowsAppRuntime 1.3–2.x only) → provision application-locally in B01 (NuGet/MSIX under `.runtime/`), no host change |
| OS build | ≥ 26100 (24H2) | **SATISFIED** (26300) |
| GPU arch | no per-gfx list published; MIGraphX predecessor required "AMD RDNA 3 or later"; gfx1100 is RDNA 3 | **COVERED INDIRECTLY**; explicit gfx1100 statement by Microsoft: UNKNOWN |
| Registration | EP Catalog (`EnsureReadyAsync`/`TryRegister`) and Direct Registration (`ort.register_execution_provider_library`) both documented | to be tested independently in B01 |

### 2.2 ROCm 10.2.0 lane

| Requirement | Official value | Host status |
|---|---|---|
| Driver | Adrenalin 26.11.2 (RN-RAD-WIN-26-11-2) = driver-store **32.0.32029.2010** (2026-11-18) | **NOT SATISFIED** — host is 32.0.21030.2001 (B-010 stays OPEN, owner: machine owner) |
| OS | "Windows 11 25H2" listed | host 26H2/build 26300 is **newer than the listed supported version** — officially UNKNOWN, disclosed |
| RX 7900 XTX support | listed (RX 7000 series, gfx1100) | SATISFIED |
| User-mode wheels | already installed in `.runtime/rocm102/venv` (torch 2.15.0+rocm10.2.0 etc., HW01 11/11 PASS preserved) | SATISFIED for user-mode sanity; official-driver gap disclosed |

### 2.3 Toolchain and packages

- C++ toolchain: `cl`, `cmake`, `ninja`, vswhere — **all absent** (B-005 remains open; required for a llama.cpp HIP build in B04).
- `.runtime/mineru/venv`: mineru==4.2.3, onnxruntime-directml==1.24.4, torch 2.15.0+rocm10.2.0 — matches the historical HW02 inventory (DirectML/CPU providers only; the B02/B03 integration point for AMDGPU EP).
- ONNX Runtime landscape (official): pip `onnxruntime` 1.32.0 ships CPU only; AMDGPU EP is **not** in any pip/NuGet `Microsoft.ML.OnnxRuntime` distribution — it comes via Windows ML 2.5.96+ (EP catalog MSIX or app-local registration) or source build. Legacy ROCm EP was removed from mainline ORT at 1.23 and is Linux-only.

## 3. Verdicts (scoped, per v0.4.0)

- **B00-WINML-EP-ELIGIBILITY: PASS** — every published host requirement for the Windows ML AMDGPU EP lane is satisfied; the package itself is missing by design (to be provisioned application-locally in B01, no system change).
- **B00-ROCM102-OFFICIAL-DRIVER: BLOCKED** (owner decision, B-010) — official 26.11.2 driver not installed; user-mode wheel evidence remains valid with the gap disclosed; no host modification performed by this mission.
- **B00-TOOLCHAIN: BLOCKED** (B-005) — no C++ toolchain; affects B04 source-pinned HIP build.
- Driver mapping resolution for B-010: the officially required Adrenalin 26.11.2 equals driver-store 32.0.32029.2010; the installed 32.0.21030.2001 has no official Adrenalin marketing name (absent from AMD's version table; bounded between 25.9.2 and 25.10.2).

No system-wide changes were made. Machine-owner authorization remains required for any driver update (AGENTS.md).
