#!/usr/bin/env bash
# Installer for Second Brain (Linux / macOS)
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==> Creating virtual environment (.venv) and installing dependencies..."
if command -v uv >/dev/null 2>&1; then
    uv venv .venv --python 3.11 || uv venv .venv
    uv pip install --python .venv/bin/python -r requirements.txt
else
    python3 -m venv .venv
    .venv/bin/pip install --upgrade pip
    .venv/bin/pip install -r requirements.txt
fi

mkdir -p Raw/Archive Processed data static
chmod +x "$SCRIPT_DIR/start-brain.sh" "$SCRIPT_DIR/uninstall.sh" 2>/dev/null || true

echo ""
echo "Second Brain installed successfully!"
echo "Start the Web UI with:"
echo "  ./start-brain.sh"
echo "or expose on your local Wi-Fi network:"
echo "  ./start-brain.sh --lan"
