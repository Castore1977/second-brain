#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

VENV_DIR="${SECOND_BRAIN_VENV:-$DIR/.venv}"
VENV_PYTHON="$VENV_DIR/bin/python"
VENV_UVICORN="$VENV_DIR/bin/uvicorn"

if [ ! -f "$VENV_PYTHON" ]; then
    echo "⚙️ Prima esecuzione: creazione ambiente virtuale in $VENV_DIR..."
    python3 -m venv "$VENV_DIR"
    "$VENV_DIR/bin/pip" install --upgrade pip
    "$VENV_DIR/bin/pip" install -r "$DIR/requirements.txt"
    echo "✅ Ambiente configurato con successo!"
fi

HOST="${BRAIN_HOST:-127.0.0.1}"
PORT="${BRAIN_PORT:-8765}"

if [[ "${1:-}" == "--lan" ]]; then
    HOST="0.0.0.0"
fi

echo "=================================================="
echo "   🧠 Avvio Second Brain (Locale & Privato)       "
echo "=================================================="
echo "Cartella Progetto: $DIR"
echo "LLM Locale:        ${LLAMA_MODEL:-Qwen3.6-35B-A3B} (${LLAMA_BASE_URL:-http://127.0.0.1:8080})"
echo "Web UI Locale:     http://127.0.0.1:${PORT}"
if [[ "$HOST" == "0.0.0.0" ]]; then
    LOCAL_IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{print $7; exit}')
    echo "Accesso Smartphone (Wi-Fi): http://${LOCAL_IP:-<IP-DEL-PC>}:${PORT}"
fi
echo "=================================================="

exec "$VENV_UVICORN" src.app:app --host "$HOST" --port "$PORT"
