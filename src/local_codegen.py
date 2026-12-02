import sys
import re
import httpx
from pathlib import Path

from src.config import LLAMA_BASE_URL

LLAMA_URL = f"{LLAMA_BASE_URL}/completion"

def generate_code_with_local_llm(task_description: str, filename: str) -> str:
    print(f"=== Richiesta generazione per {filename} a Qwen3.6-35B-A3B (bypass thinking attivo) ===")
    
    prompt = (
        "<|im_start|>system\n"
        "Sei un ingegnere software Python senior esperto in codice pulito, modulare e performante. "
        "Scrivi codice Python 3.12+ completo, pronto all'uso, senza placeholder e senza commenti superflui.\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        f"File da implementare: {filename}\nRequisiti:\n{task_description}\n"
        "Fornisci il codice Python completo.\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>\n</think>\n"
        "```python\n"
    )

    payload = {
        "model": "Qwen3.6-35B-A3B",
        "prompt": prompt,
        "n_predict": 2048,
        "temperature": 0.2,
        "stop": ["<|im_end|>", "```\n\n"]
    }

    with httpx.Client(timeout=600.0) as client:
        resp = client.post(LLAMA_URL, json=payload)
        resp.raise_for_status()
        data = resp.json()
        raw_code = data.get("content", "")

    # Se finisce con ``` ripuliamo
    code = raw_code.split("```")[0].strip()
    # Se per caso c'era ancora ```python all'inizio
    if code.startswith("```python"):
        code = code[9:].strip()

    out_path = Path("src") / filename
    out_path.write_text(code + "\n", encoding="utf-8")
    print(f"File scritto con successo: {out_path} ({len(code)} caratteri, {data.get('tokens_predicted')} token)")
    return code

if __name__ == "__main__":
    task_desc = sys.argv[1]
    fname = sys.argv[2]
    generate_code_with_local_llm(task_desc, fname)

