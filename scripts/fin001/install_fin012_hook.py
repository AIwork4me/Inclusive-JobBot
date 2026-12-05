"""Install (or remove) the FIN01.2 AMDGPU EP routing hook into the MinerU
venv. Source of truth: src/fin01/mineru_hooks/fin012_amdgpu_hook.py
(tracked). The venv copy is byte-identical; the .pth loads it at interpreter
startup; activation is gated by FIN012_AMDGPU_ROUTE=1.

Usage:
  python scripts/fin001/install_fin012_hook.py            # install
  python scripts/fin001/install_fin012_hook.py --remove   # rollback

The FIN01.1 hook (fin011_amdgpu_hook) is left in place; both are env-gated
and mutually exclusive by env var. Prefer exporting FIN012_AMDGPU_ROUTE=1
(and unsetting FIN011_AMDGPU_ROUTE) for FIN01.2 runs.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import pathlib
import shutil
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
SRC = REPO / "src" / "fin01" / "mineru_hooks" / "fin012_amdgpu_hook.py"
SP = REPO / ".runtime" / "mineru" / "venv" / "Lib" / "site-packages"
DST = SP / "fin012_amdgpu_hook.py"
PTH = SP / "fin012_amdgpu_hook.pth"


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--remove", action="store_true",
                    help="rollback: delete the venv copy and .pth")
    args = ap.parse_args(argv)

    if args.remove:
        for p in (DST, PTH):
            if p.exists():
                p.unlink()
                print("removed", p.name)
            else:
                print("absent", p.name)
        return 0

    if not SP.exists():
        print("mineru venv site-packages not found:", SP)
        return 1
    shutil.copyfile(SRC, DST)
    PTH.write_text("import fin012_amdgpu_hook\n", encoding="utf-8")

    # FA02: deploy the frozen tuning-policy artifact next to the runtime home
    # so the hook can gate review-pending models without a repo-path coupling.
    # Source: the frozen F02 artifact in the MinerU-ROCm mission tree (env
    # FIN012_POLICY_SRC overrides).
    policy_src = pathlib.Path(os.environ.get("FIN012_POLICY_SRC") or (
        REPO.parent / "MinerU-ROCm" / "missions" / "FIN012" / "evidence"
        / "f02" / "TUNING_POLICY_DECISION.json"))
    policy_dst_dir = (REPO / ".runtime" / "mineru" / "home" / "policy")
    policy_dst = policy_dst_dir / "TUNING_POLICY_DECISION.json"
    if policy_src.exists():
        policy_dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(policy_src, policy_dst)
        pin = hashlib.sha256(policy_dst.read_bytes()).hexdigest()
        policy_dst.with_suffix(".sha256").write_text(pin, encoding="utf-8")
        print("policy artifact:", policy_dst.name, pin[:16],
              "(source", sha(policy_src)[:16] + ")")
    else:
        print("WARNING: policy artifact source not found:", policy_src)
        print("         review-pending gating will fail closed at runtime")
    print("installed:")
    print("  ", DST.name, sha(DST)[:16], "(source", sha(SRC)[:16] + ")")
    print("  ", PTH.name)
    print("byte-identical:", sha(DST) == sha(SRC))
    print("activation: set FIN012_AMDGPU_ROUTE=1 (and unset FIN011_AMDGPU_ROUTE)")
    print("cache dir:   FIN012_MIGX_CACHE_DIR (default <MINERU_HOME>/migx_cache)")
    print("policy:      FIN012_POLICY_ARTIFACT (default <MINERU_HOME>/policy/TUNING_POLICY_DECISION.json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
