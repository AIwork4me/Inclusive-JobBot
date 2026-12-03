"""Install (or remove) the FIN01.2 R10 VLM HIP hook into the MinerU venv.

Source of truth: src/fin01/mineru_hooks/fin012_vlm_hip_hook.py (tracked);
the venv copy is byte-identical; the .pth loads it at interpreter startup;
activation is gated by FIN012_VLM_HIP=1 (fail-closed to MinerU's bundled
Vulkan llama-server when the pinned HIP engine is absent or altered).

Usage:
  python scripts/fin001/install_fin012_vlm_hook.py            # install
  python scripts/fin001/install_fin012_vlm_hook.py --remove   # rollback
"""

from __future__ import annotations

import argparse
import hashlib
import pathlib
import shutil

REPO = pathlib.Path(__file__).resolve().parents[2]
SRC = REPO / "src" / "fin01" / "mineru_hooks" / "fin012_vlm_hip_hook.py"
SP = REPO / ".runtime" / "mineru" / "venv" / "Lib" / "site-packages"
DST = SP / "fin012_vlm_hip_hook.py"
PTH = SP / "fin012_vlm_hip_hook.pth"
PTH_TEXT = ("import os; os.environ.get('FIN012_VLM_HIP') == '1' and "
            "__import__('fin012_vlm_hip_hook')\n")


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--remove", action="store_true")
    args = ap.parse_args()
    if args.remove:
        for p in (DST, PTH):
            if p.exists():
                p.unlink()
                print("removed", p.name)
        return 0
    assert SRC.is_file(), SRC
    SP.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC, DST)
    PTH.write_text(PTH_TEXT, encoding="utf-8")
    assert sha(SRC) == sha(DST)
    print(f"installed {DST.name} (sha256 {sha(DST)[:16]}...) + .pth")
    print("activation: set FIN012_VLM_HIP=1 on the mineru service/parse "
          "workers; unset -> MinerU bundled Vulkan binary (fail-closed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
