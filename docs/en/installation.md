# Installation Guide — Second Brain

This guide explains how to install and configure **Second Brain** on **Linux** (primary platform), **macOS**, and **Windows**, connecting it to your local LLM server (`llama-server` / `ollama`) and **Obsidian**.

---

## 1. System Requirements

- **Python 3.11+**
- **An OpenAI-compatible local LLM server** (`llama-server` from `llama.cpp`, or `ollama`)
- **Obsidian** *(optional, recommended to browse your generated Markdown vault in `Processed/`)*

---

## 2. Linux Setup (Recommended)

```bash
git clone https://github.com/Castore1977/second-brain.git
cd second-brain
./install.sh
```

The `./install.sh` script will:
1. Create `.venv` (using `uv` if installed, otherwise `python3 -m venv`).
2. Install all dependencies from `requirements.txt`.
3. Create `Raw/Archive`, `Processed/`, `data/`, and `static/` folders.

---

## 3. Windows Setup (PowerShell)

```powershell
git clone https://github.com/Castore1977/second-brain.git
cd second-brain
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Start on Windows:
```powershell
.venv\Scripts\uvicorn.exe src.app:app --host 127.0.0.1 --port 8765
```

---

## 4. Local LLM Configuration

Second Brain supports optional environment variables (see `.env.example`):

| Variable | Default | Description |
| :--- | :--- | :--- |
| `LLAMA_BASE_URL` | `http://127.0.0.1:8080` | URL of your `llama-server` (or `http://127.0.0.1:11434` for Ollama) |
| `LLAMA_MODEL` | `Qwen3.6-35B-A3B` | Model name served by your local LLM server |
| `LLAMA_START_SCRIPT` | *(empty)* | Optional path to a custom script to auto-start `llama-server` |
| `BRAIN_HOST` | `127.0.0.1` | Web UI bind host (`0.0.0.0` with `--lan`) |
| `BRAIN_PORT` | `8765` | Web UI port |

Example with `llama-server`:
```bash
llama-server -m /path/to/model.gguf --host 127.0.0.1 --port 8080 --ctx-size 16384 --n-gpu-layers 99
```

---

## 5. Uninstalling

To remove the virtual environment and caches while keeping your notes and database untouched:
```bash
./uninstall.sh
```
