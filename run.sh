#!/bin/bash
# One-command setup and launch for macOS / Linux.
set -e
cd "$(dirname "$0")"
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi
source .venv/bin/activate
pip install -q -r requirements.txt
echo "Running tests..."
python -m pytest -q
echo "Starting the app at http://localhost:8501 ..."
streamlit run app.py
