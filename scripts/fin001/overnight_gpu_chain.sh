#!/usr/bin/env bash
# Overnight GPU chain — fires after attempt 3 completes:
#   doclib ensure -> W04 corpus parse -> W03 execution map -> FIN-001 demo
set -e
cd /c/Users/Rocm/Desktop/Job/Inclusive-JobBot
export MINERU_HOME="$PWD/.runtime/mineru/home"
export MINERU_MODEL_SMALL_BACKEND=onnx
PY=.runtime/mineru/venv/Scripts/python.exe
echo "=== [1/4] doclib service ensure ==="
$PY -I scripts/fin001/f09_server_ctl.py ensure
echo "=== [2/4] W04 corpus parse (71 docs, basic tier) ==="
$PY -I scripts/fin001/w04_layer1_run.py --parse-only
echo "=== [3/4] W03 execution map FINAL ==="
$PY -I scripts/fin001/w03_execution_map_final.py
echo "=== [4/4] FIN-001 agent demo ==="
$PY -I scripts/fin001/fin001_agent_demo.py
echo "=== chain complete ==="
