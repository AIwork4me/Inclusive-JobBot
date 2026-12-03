#!/usr/bin/env bash
set -e
cd /c/Users/Rocm/Desktop/Job/Inclusive-JobBot
export MINERU_HOME="$PWD/.runtime/mineru/home"
export MINERU_MODEL_SMALL_BACKEND=onnx
PY=.runtime/mineru/venv/Scripts/python.exe
echo "=== Layer-1 arms A B C D ==="
$PY -I scripts/fin001/w04_layer1_run.py --arms A B C D
echo "=== scoring ==="
$PY -I scripts/fin001/w04_layer1_run.py --score
echo "=== layer1 complete ==="
