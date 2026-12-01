# FIN01.2 F00 — Machine-Owner Decision Package

Status: PREPARED 2026-12-02. No system change has been made. All items below
require the machine owner's explicit approval per AGENTS.md ("changes that
need the machine owner"). Engineering continues on unblocked CPU work in the
meantime; GPU/HIP paths retain their blockers.

Provenance: evidence/FIN001/FIN012/F00_HOST_READINESS.json (fresh collection,
run FIN012-F00-HW01). Predecessor: FIN011 B00 preflight + B-005/B-010.

## Current host state (verified this session)

| Item | Actual | Official requirement | State |
| --- | --- | --- | --- |
| GPU | RX 7900 XTX, gfx1100, 0x1002:0x744c, 24 GB | — | OK |
| ROCm user-mode sanity | PASS (fresh run, CPU parity 8.7e-07, bitwise repeatable) | — | OK |
| WinML AMDGPU EP | MSIX 2.2611.67.0 present | min 2.5.96 | OK |
| Driver | 32.0.21030.2001 (2025-09-25, WU WHQL) | EP min 24.12.1 / ROCm 10.2 matrix = Adrenalin 26.11.2 (32.0.32029.2010) | EP lane OK; ROCm-matrix lane GAP (B-010) |
| OS build | 26300.9974 (26H2) | ROCm 10.2 release notes list Windows 11 25H2 | NEWER than listed (recorded as informational gap B-011) |
| C++ toolchain | none (no cmake/ninja/cl/vswhere) | needed for llama.cpp HIP build | ABSENT (B-005) |
| Storage | ~336 GB free on repo drive | — | OK |

## Decision 1 — AMD Adrenalin driver update (closes B-010)

What: install AMD Software: Adrenalin Edition 26.11.2 (Windows driver-store
32.0.32029.2010, release notes RN-RAD-WIN-26-11-2, 2026-11-18).

Why: ROCm 10.2.0's compatibility matrix names this driver as the supported
Windows driver. Current WU-branch driver runs user-mode wheels and the WinML
EP, but official-matrix conformance is unestablished and kernel-driver
dependent features may fail.

Impact: display flicker during install; one reboot; ~30 min. Existing venvs
are user-mode and survive driver updates.

After approval: the project re-runs the ROCm sanity suite, the AMDGPU EP
canary, and all affected physical checks under a new run id, and re-collects
F00_HOST_READINESS + F00_ENVIRONMENT_LOCK.

If declined: the mission proceeds with the gap disclosed; any result that
depends on official driver conformance stays BLOCKED/CAVEATED.

## Decision 2 — Visual Studio 2022 Build Tools (closes B-005)

What: install VS 2022 Build Tools with the "Desktop development with C++"
workload, including CMake and Ninja components (per-user or all-users as the
owner prefers; ~8-10 GB).

Why: required to build llama.cpp with HIP for gfx1100 (F05 VLM path), the
recipe pinned in evidence/FIN001/FIN011/B04_VLM_ROCM_HIP_ATTEMPT.json
(llama.cpp b9892 @ ee445f93, MinerU2.5-Pro-2605-1.2B-Q8_0.gguf + mmproj).
No compiler also blocks upstream test binaries and debug builds.

Impact: disk usage; no reboot normally required; no security-policy change.

## Decision 3 — Independent data-use reviewer assignment (F10, no host change)

The authorization registry (contracts/FIN001/authorization/
DATA_USE_AUTHORIZATION_REGISTRY.json) holds 6 PENDING_REVIEW decisions with
reviewer identity NOT_ASSIGNED. Effective use of every real dataset is denied
until an independent reviewer approves records. The owner should nominate an
independent reviewer (identity + role) or direct a named delegate.

## Explicitly NOT requested

- No Smart App Control change (owner already set it Off, 2026-11-24).
- No Windows/BIOS update, no security-setting change, no network change.
- No system-wide ROCm SDK install (user-mode wheels in repo-local venvs are
  the established route).
- No publication of host names, user names, serials or private data.
