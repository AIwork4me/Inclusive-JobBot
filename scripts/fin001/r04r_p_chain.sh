#!/usr/bin/env bash
# P1 -> P2 -> PP chain, gated on P0 success (final_status=done).
set -u
cd /c/Users/Rocm/Desktop/Job/Inclusive-JobBot
PY=.runtime/mineru/venv/Scripts/python.exe
LOG=/c/Users/Rocm/Desktop/Job/MinerU-ROCm/missions/FIN012/evidence/r04r/p_chain.log
P0JSON=evidence/FIN001/FIN012_FULL/R04R09_P_ARMS/R04R09_P0.json
echo "[chain] waiting for P0 done $(date -Is)" >> "$LOG"
while true; do
  st=$("$PY" -c "import json,sys;d=json.load(open(r'$P0JSON',encoding='utf-8'));print(d.get('final_status'))" 2>/dev/null || echo x)
  [ "$st" = "done" ] && break
  [ "$st" = "failed" ] && { echo "[chain] P0 failed; aborting chain" >> "$LOG"; exit 1; }
  sleep 30
done
echo "[chain] P0 done; starting P1 $(date -Is)" >> "$LOG"
"$PY" scripts/fin001/r04r09_p_arms.py --arm P1 >> "$LOG" 2>&1
echo "[chain] P1 rc=$? $(date -Is); starting P2 (reuse P0 home)" >> "$LOG"
"$PY" scripts/fin001/r04r09_p_arms.py --arm P2 --reuse-home .runtime/fin001/r04r_home_p0 >> "$LOG" 2>&1
echo "[chain] P2 rc=$? $(date -Is); starting PP (production)" >> "$LOG"
"$PY" scripts/fin001/r04r09_p_arms.py --arm PP >> "$LOG" 2>&1
echo "[chain] PP rc=$? $(date -Is); chain complete" >> "$LOG"
