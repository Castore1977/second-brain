# Guida all'Installazione — Second Brain

Questa guida descrive come installare e configurare **Second Brain** su **Linux** (piattaforma principale), **macOS** e **Windows**, collegandolo al tuo server LLM locale (`llama-server` / `ollama`) e a **Obsidian**.

---

## 1. Requisiti di Sistema

- **Python 3.11+**
- **Server LLM locale compatibile OpenAI** (`llama-server` di `llama.cpp` oppure `ollama`)
- **Obsidian** *(opzionale, consigliato per navigare il grafo delle note in `Processed/`)*

---

## 2. Installazione su Linux (Consigliata)

```bash
git clone https://github.com/Castore1977/second-brain.git
cd second-brain
./install.sh
```

Lo script `./install.sh`:
1. Crea l'ambiente virtuale `.venv` (usando `uv` se disponibile, altrimenti `python3 -m venv`).
2. Installa tutte le dipendenze da `requirements.txt`.
3. Crea le cartelle di lavoro `Raw/Archive`, `Processed/`, `data/` e `static/`.

---

## 3. Installazione su Windows (PowerShell)

```powershell
git clone https://github.com/Castore1977/second-brain.git
cd second-brain
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Avvio su Windows:
```powershell
.venv\Scripts\uvicorn.exe src.app:app --host 127.0.0.1 --port 8765
```

---

## 4. Configurazione LLM Locale

Second Brain utilizza variabili d'ambiente opzionali (vedi `.env.example`):

| Variabile | Default | Descrizione |
| :--- | :--- | :--- |
| `LLAMA_BASE_URL` | `http://127.0.0.1:8080` | URL del server `llama-server` (o `http://127.0.0.1:11434` per Ollama) |
| `LLAMA_MODEL` | `Qwen3.6-35B-A3B` | Nome del modello servito dal server locale |
| `LLAMA_START_SCRIPT` | *(vuoto)* | Percorso opzionale a uno script locale per avviare automaticamente `llama-server` |
| `BRAIN_HOST` | `127.0.0.1` | Host della Web UI (`0.0.0.0` con `--lan`) |
| `BRAIN_PORT` | `8765` | Porta della Web UI |

Esempio con `llama-server`:
```bash
llama-server -m /percorso/modello.gguf --host 127.0.0.1 --port 8080 --ctx-size 16384 --n-gpu-layers 99
```

---

## 5. Disinstallazione

Per rimuovere l'ambiente virtuale e le cache lasciando intatte le tue note e il database:
```bash
./uninstall.sh
```
