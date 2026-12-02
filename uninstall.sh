#!/usr/bin/env bash
# Clean uninstaller for Second Brain (preserves your Processed notes, Raw inbox, and data/brain.db)
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "==> Removing Python virtual environment and caches..."
rm -rf "$SCRIPT_DIR/.venv" "$SCRIPT_DIR/.pytest_cache" "$HOME/.local/share/second-brain/venv"
find "$SCRIPT_DIR" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

echo ""
echo "Second Brain virtual environment removed."
echo "Note: Your notes in Processed/, Raw/, and data/brain.db were preserved."
