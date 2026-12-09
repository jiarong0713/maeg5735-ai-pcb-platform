#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  echo "[1/2] Creating Python virtual environment (.venv)..."
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
fi

echo "[2/2] Launching AI Hardware Architecture & PCB Synthesis Platform..."
.venv/bin/streamlit run app.py \
  --server.address 127.0.0.1 \
  --server.port 8501 \
  --server.headless false \
  --browser.gatherUsageStats false
