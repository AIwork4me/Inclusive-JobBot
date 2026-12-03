"""FIN01.2 R10: swap mineru_llama_cpp's Vulkan bin for the pinned b9892 HIP
engine set (tracked, verifiable, reversible).

The VLM parse path uses the in-process binding
``mineru_llama_cpp._mineru_llama_cpp`` whose hard imports are
ggml-base.dll, ggml.dll, llama-common.dll, llama.dll, mtmd.dll - all
present in the official b9892 win-hip asset with the same names. The asset
additionally provides ggml-hip.dll + libhipblas/libhipblaslt; its remaining
hard imports (amdhip64_7.dll, hipblas.dll) resolve from the ROCm 10.2
user-mode wheels via the PATH stitching done by fin012_vlm_hip_hook
(FIN012_VLM_HIP=1).

Rollback: --remove restores the original Vulkan bundle from
bin.vulkan-orig/ (kept beside bin/; never deleted by this tool).

Verification performed by --verify: the five pyd-import names exist in
bin/, ggml-hip.dll exists, and no Vulkan engine dll remains in bin/.
Post-swap runtime verification (loaded modules + real inference) belongs
to the R10 integration runner, not the installer.
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import shutil

REPO = pathlib.Path(__file__).resolve().parents[2]
ENG = REPO / ".runtime/upstream/llamacpp-b9892-win-hip/extracted"
SP = REPO / ".runtime/mineru/venv/Lib/site-packages/mineru_llama_cpp"
BIN = SP / "bin"
BACKUP = SP / "bin.vulkan-orig"

# exactly what the pyd imports + the HIP backend + math libs + rpc
COPY_SET = [
    "ggml.dll", "ggml-base.dll", "ggml-hip.dll", "ggml-rpc.dll",
    "libhipblas.dll", "libhipblaslt.dll", "libomp140.x86_64.dll",
    "llama.dll", "llama-common.dll", "mtmd.dll",
    "llama-server.exe", "llama-server-impl.dll",
    *[p.name for p in ENG.glob("ggml-cpu-*.dll")],
]
PYD_IMPORTS = ["ggml.dll", "ggml-base.dll", "llama-common.dll",
               "llama.dll", "mtmd.dll"]


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def install() -> int:
    assert ENG.is_dir(), ENG
    if not BACKUP.exists():
        assert BIN.is_dir(), BIN
        BIN.rename(BACKUP)
        print(f"backed up Vulkan bundle -> {BACKUP.name}")
    BIN.mkdir(exist_ok=True)
    manifest = {}
    for name in COPY_SET:
        src = ENG / name
        assert src.is_file(), f"missing in HIP asset: {name}"
        dst = BIN / name
        shutil.copyfile(src, dst)
        manifest[name] = sha(dst)
    (BIN / "fin012_hip_source.json").write_text(
        '{"engine": "official llama.cpp b9892 win-hip prebuilt", '
        '"llama_server_sha256": "aaf567c3f717614370e013e3e28e0a668c'
        '9c77a00b11f65932c273f98f121c68",\n'
        ' "provenance": "evidence/FIN001/FIN012/R08_LLAMA_CPP_B9892_WIN_H'
        'IP_IDENTITY.json"}\n', encoding="utf-8")
    ok = verify()
    print("installed", len(manifest), "files;",
          "verification:", "PASS" if ok else "FAIL")
    return 0 if ok else 2


def verify() -> bool:
    if not BIN.is_dir():
        return False
    missing = [n for n in PYD_IMPORTS if not (BIN / n).is_file()]
    if missing:
        print("missing pyd imports:", missing)
        return False
    if not (BIN / "ggml-hip.dll").is_file():
        print("missing ggml-hip.dll")
        return False
    vulkan = list(BIN.glob("ggml-vulkan*.dll"))
    if vulkan:
        print("vulkan dlls still present:", [v.name for v in vulkan])
        return False
    return True


def remove() -> int:
    if BACKUP.exists():
        if BIN.exists():
            shutil.rmtree(BIN)
        BACKUP.rename(BIN)
        print("restored original Vulkan bundle")
    else:
        print("no backup found; nothing to restore")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--remove", action="store_true")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    if args.remove:
        return remove()
    if args.verify:
        return 0 if verify() else 2
    return install()


if __name__ == "__main__":
    raise SystemExit(main())
