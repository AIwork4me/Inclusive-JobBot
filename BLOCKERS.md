# Blockers

Status values: `OPEN`, `MITIGATED` (workaround in use, cause still present),
`CLOSED`. "Owner" is who can remove the cause.

## B-001 Official llama.cpp release binaries were blocked by Smart App Control

- Priority: P0 when open
- Status: CLOSED
- Owner: machine owner
- Found: 2026-11-24, IJ-0.3. Closed: 2026-11-24.

**Symptom.** `llama-server.exe` from the `b12359` release failed to start:
"blocked by your organization's Device Guard policy" / "application control
policy has blocked this file".

**Cause.** Windows Smart App Control was on and enforced
(`UsermodeCodeIntegrityPolicyEnforcementStatus = 2`). The release assets are
not Authenticode-signed.

**What the project did.** Nothing to the policy. It recorded the blocker and
continued with work that did not depend on it. No inference ran meanwhile, so
no result belongs to a different engine.

**Closure.** The machine owner turned Smart App Control off. Verified state:
`SmartAppControlState = Off`, `UsermodeCodeIntegrityPolicyEnforcementStatus = 0`,
and the official binaries report `1.0.0-dev (build 12359, commit b1b770d90)`.

**Still true for other machines.** `install_llama_cpp.ps1` detects a blocked
binary and reports it. Changing the policy remains the owner's decision.

## B-002 `modelscope.exe` launcher was blocked by the same policy

- Priority: P2
- Status: CLOSED (owner action above); scripts keep the robust call
- Found: 2026-11-24, model download

The pip-generated launcher is unsigned and was blocked. Scripts call
`python -m modelscope.cli.cli` regardless, so they do not depend on that.

## B-003 Official ROCm build ships without hipBLAS; math libraries must be added

- Priority: P0 for the ROCm/HIP arm
- Status: CLOSED (closed 2026-11-24 by IJ-0.5)
- Owner: project
- Found: 2026-11-24, IJ-0.3

**Symptom.** `runtime/llama-cpp/rocm/llama-server.exe --list-devices` prints
`Available devices: (none)` with no error at the default log level.

**Root cause.** `ggml-hip.dll` fails to load because its import `hipblas.dll`
is missing. The ROCm release zip is a complete build (56 entries: the CPU
build plus `ggml-hip.dll`, `amdhip64_7.dll`, `rocm_kpack.dll`,
`amd_comgr.dll`) but contains no hipBLAS, rocBLAS or hipBLASLt. The release
workflow states that rocBLAS and hipBLASLt resolve through `PATH`, and this
machine has no ROCm SDK. Evidence: `evidence/IJ0/rocm_pe_imports.json`.

**Fix.** The same source upstream CI uses: ROCm 10.0.0 runtime wheels
(`rocm[libraries]==10.0.0` from AMD's wheel index) installed into an isolated
virtual environment at `runtime/llama-cpp/rocm-libs`. No system install; the
library directory is added to `PATH` only for the llama-server process.
Installation script: `scripts/windows/install_rocm_runtime.ps1`.

**Observed after the fix.** With the library directories on `PATH`, the ROCm
build reports `ROCm0: AMD Radeon(TM) 8060S Graphics`.

**Closure.** Arm D (ROCm/HIP, Q8_0) and Arm F-rocm (Q4_K_M) pass: 43/43 layers on the GPU, Compute engine median 81% and 73%, and the same 30/30 task and 10/10 structured outputs as the CPU on the same weights. Evidence: `reports/IJ0_GPU_BACKEND_QUALIFICATION.md`.

## B-004 Long-running qualification exceeds one working session

- Priority: P1
- Status: OPEN
- Owner: project
- Found: 2026-11-24

The 24-hour and 168-hour soak tests and large benchmark runs need real elapsed
time. They are launched as resumable background jobs with checkpoints and are
reported with the real completed duration only.

## B-005 No C++ toolchain: upstream parser unit tests cannot be built locally

- Priority: P1
- Status: OPEN
- Owner: machine owner
- Found: 2026-11-24, IJ-0 tool-calling step

The machine has no CMake, Ninja, MSVC or Clang. That blocks two things the
change order allows: running llama.cpp's own `test-chat` at the pinned commit
(PR #24889 added MiniCPM5 cases to it), and building a debug binary to capture
raw model output before the parser sees it. Installing Visual Studio is a
system-level change the project does not make on its own.

**Workaround in use.** The fixture runner reaches the native parser through
the public API via assistant prefix continuation. It verifies that successful
replies sampled only EOS. Upstream `test-chat` can also run in GitHub-hosted
Linux CI.

## B-006 Energy per successful task cannot be measured

- Priority: P2
- Status: OPEN
- Owner: machine owner
- Found: 2026-11-24

There is no power meter and no trustworthy whole-machine power telemetry.
Energy per task stays `NOT_RUN`; GPU TDP is not used as a substitute. If the
owner has a wall-plug power meter, the measurement can be added.

## B-007 Soak tests need the machine awake for seven days

- Priority: P1 (for the 24 h and 168 h gates only)
- Status: OPEN
- Owner: machine owner
- Found: 2026-11-24

The 168-hour soak test needs real elapsed time with the machine awake and the
remote session undisturbed. Sleep and hibernation settings are the owner's to
change; the project does not touch power settings.

## B-008 The original ECO-01 SDK checklist is unavailable in the checkout

- Priority: P0 for full SDK acceptance
- Status: OPEN
- Owner: project owner (provide the change order)

The handoff references a 12-item SDK acceptance checklist. The checkout and
its Git history contain no copy. The SDK tool-loop smoke can be measured
independently. The owner requested new thresholds, which are established in
`docs/decisions/ADR-002-IJ0-TOOL-CALLING-ACCEPTANCE.md`.

## B-009 The pinned MiniCPM5 native parser fails the fixed fixtures

- Priority: P0 for native tool-calling qualification
- Status: OPEN
- Owner: project

The official llama.cpp b12359 native parser fails fixed expectations.
Observed failures cover whitespace in a typed value, incomplete structured
arguments, out-of-enum values and duplicate JSON keys. The benchmark host
validates tool proposals independently. Qualify any parser fix or alternate
engine identity as a separate run.

## B-010 The official Windows driver for ROCm 10.2.0 is newer than the installed one

- Priority: P1 for full Windows ROCm support
- Status: OPEN
- Owner: machine owner
- Found: 2026-12-01, FIN01-HW00

**Observed.** The ROCm 10.2.0 documentation requires AMD Software: Adrenalin Edition release
RN-RAD-WIN-26-11-2. This host runs driver 32.0.21030.2001 (2025-09-25).

**Why it is not fixed here.** A GPU driver update is on the AGENTS.md list of changes that need
the machine owner.

**What already works.** The user-mode ROCm 10.2.0 wheels run on this driver: 11 of 11 physical
sanity checks passed on gfx1100. So the driver gap did not block HW01. It is recorded because
AMD's compatibility matrix is the authoritative statement and a future component may require
the newer kernel driver.

**Decision needed.** Either the owner updates to Adrenalin 26.11.2 and HW01 is re-run under a
new run id, or the mission accepts the current evidence with this gap disclosed. Do not silently
treat the current driver as the officially supported configuration.

**FIN01.1 B00 refinement (2026-12-01, FIN011_B00_PREFLIGHT_REPORT.md).** The exact mapping is
now established from primary sources: Adrenalin 26.11.2 equals Windows driver-store version
32.0.32029.2010 (AMD release notes RN-RAD-WIN-26-11-2, 2026-11-18). The installed
32.0.21030.2001 is a Windows Update WHQL branch with no official Adrenalin marketing name
(absent from AMD's GPUOpen version table; bounded between 25.9.2 and 25.10.2). Separately, the
Windows ML AMDGPU EP lane only requires "Adrenalin Edition 24.12.1 or later", which this driver
satisfies — so B01 AMDGPU EP work is NOT blocked by this item; only official-ROCm-10.2-lane
claims are. ROCm 10.2.0 also lists "Windows 11 25H2" as the supported OS; this host runs 26H2
(build 26300), which is newer than the listed version — officially UNKNOWN, disclosed.

## B-011 Neither required document engine has a ROCm path on Windows

- Priority: P0 for FIN01-HW dual-engine admission
- Status: OPEN
- Owner: upstream projects, plus a project decision on scope
- Found: 2026-12-01, FIN01-HW02/HW04

**Observed.** MinerU 4.2.3 declares onnxruntime-directml for win32/AMD64 and mineru-llama-cpp for
the VLM. PaddlePaddle publishes no ROCm Radeon build and no non-CUDA Windows GPU wheel. Neither
engine can execute its learned components on gfx1100 under ROCm.

**Consequence.** FIN01_HW_ROCM102_DUAL_DOCUMENT_ENGINE_GO is not attainable by configuration. It
needs a llama.cpp HIP build for this host (requires a C++ toolchain, see B-005) and either a ROCm
ONNX Runtime provider or a PyTorch port of the small models, plus an equivalent port for
PaddleOCR, or an explicit decision to change the claimed pipeline composition.

**Not done.** No fork was created, no backend was silently substituted, and no CPU or DirectML run
was promoted to ROCm evidence.
