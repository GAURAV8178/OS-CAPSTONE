#!/usr/bin/env bash
# Optional: create a virtual environment and install dependencies.
cd "$(dirname "$0")/.." || exit 1
python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt && echo "Setup complete. Run: python main.py"
