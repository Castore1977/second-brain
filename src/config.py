import os
from pathlib import Path

BASE_DIR: Path = Path(__file__).resolve().parent.parent
RAW_DIR: Path = BASE_DIR / "Raw"
ARCHIVE_DIR: Path = RAW_DIR / "Archive"
PROCESSED_DIR: Path = BASE_DIR / "Processed"
DATA_DIR: Path = BASE_DIR / "data"
DB_PATH: Path = DATA_DIR / "brain.db"
TAXONOMY_PATH: Path = DATA_DIR / "taxonomy.json"

LLAMA_BASE_URL: str = os.getenv("LLAMA_BASE_URL", "http://127.0.0.1:8080")
LLAMA_MODEL: str = os.getenv("LLAMA_MODEL", "Qwen3.6-35B-A3B")
_start_script_env = os.getenv("LLAMA_START_SCRIPT", "").strip()
LLAMA_START_SCRIPT: Path = Path(_start_script_env) if _start_script_env else Path("/nonexistent/llama-start-script")

for p in [RAW_DIR, ARCHIVE_DIR, PROCESSED_DIR, DATA_DIR]:
    p.mkdir(parents=True, exist_ok=True)
