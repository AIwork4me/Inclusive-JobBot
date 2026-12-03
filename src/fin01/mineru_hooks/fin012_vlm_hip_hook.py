"""FIN01.2 R10: route MinerU's llama-cpp VLM engine to the pinned HIP build.

The mineru_llama_cpp 0.2.3 wheel distributes a Vulkan-only Windows
llama-server (ggml-vulkan.dll, no ggml-hip.dll) - confirmed by inspection.
FIN-001 v0.4.0 declares the VLM lane as official ROCm 10.2 / HIP, so the
Vulkan build may not be silently used for that lane (B04 ruling).

This hook (installed via .pth like fin012_amdgpu_hook, gated by
FIN012_VLM_HIP=1) redirects mineru's llama_server_binary() to the official
llama.cpp b9892 win-hip prebuilt, verified BIT-IDENTICAL to the MinerU-ROCm
pinned binary (sha256 aaf567c3...; see
evidence/FIN001/FIN012/R08_LLAMA_CPP_B9892_WIN_HIP_IDENTITY.json), and
prepends the directories that satisfy its hard imports:

  <repo>/.runtime/upstream/llamacpp-b9892-win-hip/extracted   (ggml-hip,
      libhipblas, libhipblaslt + impl dlls)
  <repo>/.runtime/rocm102/venv/Lib/site-packages/_rocm_sdk_core/bin
  <repo>/.runtime/rocm102/venv/Lib/site-packages/_rocm_sdk_libraries/bin
      (amdhip64_7.dll + hipblas.dll from the ROCm 10.2 user-mode wheels)

Fail-closed: if the pinned exe is missing or its sha256 changed, the hook
deactivates and MinerU falls back to its own packaged (Vulkan) binary -
which the caller must then treat as the Vulkan lane, not HIP evidence.
"""

import hashlib
import os
import pathlib

_STATUS = {"active": False, "reason": ""}

_PINNED_SHA256 = ("aaf567c3f717614370e013e3e28e0a668c9c77a00b11f6593"
                  "2c273f98f121c68")


def _log(msg: str) -> None:
    print(f"[fin012-vlm-hip] {msg}", flush=True)


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def _find_repo() -> pathlib.Path:
    """Locate the repo root from either install site (tracked source under
    src/fin01/mineru_hooks or the venv site-packages copy): walk up until a
    directory contains .runtime/upstream/llamacpp-b9892-win-hip. An explicit
    FIN012_REPO_ROOT env override wins."""
    env_root = os.environ.get("FIN012_REPO_ROOT")
    if env_root:
        p = pathlib.Path(env_root)
        if (p / ".runtime/upstream/llamacpp-b9892-win-hip").is_dir():
            return p
    here = pathlib.Path(__file__).resolve()
    for cand in [here, *here.parents]:
        if (cand / ".runtime/upstream/llamacpp-b9892-win-hip").is_dir():
            return cand
    raise FileNotFoundError(
        "repo root not locatable (no .runtime/upstream/"
        "llamacpp-b9892-win-hip upward of " + str(here) + ")")


def activate() -> None:
    if _STATUS["active"]:
        return
    try:
        repo = _find_repo()
        eng = repo / ".runtime/upstream/llamacpp-b9892-win-hip/extracted"
        exe = eng / "llama-server.exe"
        if not exe.is_file():
            raise FileNotFoundError(f"pinned HIP engine missing: {exe}")

        from mineru.kit.vlm_server import llama_cpp_server as _lcs

        bundled = _lcs.llama_server_binary()
        got = _sha256(exe)
        if got != _PINNED_SHA256:
            raise RuntimeError(
                f"pinned HIP engine sha256 changed: {got[:16]}...")

        rocm_bins = [
            repo / ".runtime/rocm102/venv/Lib/site-packages/_rocm_sdk_core/bin",
            repo / ".runtime/rocm102/venv/Lib/site-packages/_rocm_sdk_libraries/bin",
        ]
        for d in rocm_bins:
            if not d.is_dir():
                raise FileNotFoundError(f"ROCm user-mode bin missing: {d}")

        def _hip_binary():
            return exe

        _lcs.llama_server_binary = _hip_binary
        # child server resolves ggml-hip + HIP runtime through PATH
        head = ";".join([str(eng), *[str(d) for d in rocm_bins]])
        os.environ["PATH"] = head + ";" + os.environ.get("PATH", "")
        _STATUS["active"] = True
        _log(f"engine -> {exe.name} (sha256 pinned; HIP lanes on PATH)")
        _log(f"bundled Vulkan binary NOT used: {bundled}")
    except Exception as exc:  # noqa: BLE001
        _STATUS["reason"] = repr(exc)[:200]
        _log(f"HOOK FAILED (fail-closed to MinerU bundled Vulkan binary): "
             f"{_STATUS['reason']}")


if os.environ.get("FIN012_VLM_HIP") == "1":
    activate()
