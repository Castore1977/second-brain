import base64
import json
import mimetypes
import os
import re
import signal
import socket
import subprocess
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
import httpx

from src.config import LLAMA_BASE_URL, LLAMA_MODEL, LLAMA_START_SCRIPT

_server_process = None
_active_base_url: str = LLAMA_BASE_URL


def _check_llama_url(base_url: str) -> bool:
    """Verifica se a questo URL risponde effettivamente llama-server."""
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{base_url}/health")
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict) and data.get("status") in ["ok", "loading model"]:
                    return True
            resp_models = client.get(f"{base_url}/v1/models")
            if resp_models.status_code == 200 and "data" in resp_models.json():
                return True
    except Exception:
        pass
    return False


def _is_llama_ready() -> bool:
    global _active_base_url
    candidates = []
    for u in [_active_base_url, LLAMA_BASE_URL, "http://127.0.0.1:8080", "http://127.0.0.1:8081"]:
        if u not in candidates:
            candidates.append(u)
    for url in candidates:
        if _check_llama_url(url):
            _active_base_url = url
            return True
    return False


def _is_port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def ensure_server_running() -> None:
    """
    Controlla se llama-server è attivo (su 8080 o 8081).
    Se non è attivo, sceglie una porta libera, passa LLAMA_HOST e LLAMA_PORT
    allo script di avvio e attende che il server sia pronto.
    """
    global _server_process, _active_base_url
    if _is_llama_ready():
        return

    parsed = urlparse(LLAMA_BASE_URL)
    host = parsed.hostname or "127.0.0.1"
    preferred_port = parsed.port or 8080

    # Se la porta preferita è occupata da un altro servizio non-llama, usa 8081 (o 8082)
    port = preferred_port
    for candidate_port in [preferred_port, 8080, 8081, 8082]:
        if not _is_port_in_use(host, candidate_port):
            port = candidate_port
            break

    _active_base_url = f"http://{host}:{port}"
    env = os.environ.copy()
    env["LLAMA_HOST"] = host
    env["LLAMA_PORT"] = str(port)

    try:
        _server_process = subprocess.Popen(
            [str(LLAMA_START_SCRIPT)],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True
        )
    except Exception as e:
        raise RuntimeError(f"Failed to start Llama server: {e}")

    start_time = time.time()
    while time.time() - start_time < 30:
        if _is_llama_ready():
            return
        time.sleep(0.5)

    raise TimeoutError(f"Llama server did not start within the timeout period on {_active_base_url}.")



def stop_server() -> None:
    """Stops the llama-server if started by us."""
    global _server_process
    if _server_process:
        try:
            os.killpg(os.getpgid(_server_process.pid), signal.SIGTERM)
        except Exception:
            try:
                _server_process.terminate()
            except Exception:
                pass
        _server_process = None


def _call_llama(prompt: str) -> str:
    """
    Calls llama-server completion endpoint bypassing thinking for maximum speed.
    """
    ensure_server_running()
    url = f"{_active_base_url}/completion"
    formatted_prompt = (
        "<|im_start|>system\n"
        "Sei l'assistente del Second Brain. Fornisci risposte precise, strutturate e in lingua italiana.\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        f"{prompt}\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>\n</think>\n"
    )

    payload = {
        "model": LLAMA_MODEL,
        "prompt": formatted_prompt,
        "temperature": 0.2,
        "n_predict": 1024,
        "stop": ["<|im_end|>"]
    }

    with httpx.Client(timeout=180.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return data.get("content", "").strip()



def summarize_and_tag(title: str, text: str, existing_tags: list[str]) -> dict[str, Any]:
    """
    Summarizes text and assigns tags based on existing tags.
    """
    existing_tags_str = ", ".join(existing_tags)
    
    prompt = f"""
    Analyze the following content:
    Title: {title}
    Text: {text}

    Task 1: Summarize the key points in Italian using structured Markdown.
    Task 2: Assign 2 to 5 relevant tags. Prioritize tags from this existing list: [{existing_tags_str}].
    Task 3: Provide a confidence score (0.0 to 1.0) indicating how well the content fits the existing tags. 
    If confidence < 0.75, it means the tags need revision.

    Return ONLY a valid JSON object with the following structure:
    {{
        "summary": "string",
        "tags": ["tag1", "tag2", ...],
        "confidence": float
    }}
    """

    response_text = _call_llama(prompt)
    
    # Extract JSON from response, handling potential markdown code blocks
    try:
        # Try to find JSON block
        start = response_text.find('{')
        end = response_text.rfind('}') + 1
        if start != -1 and end != 0:
            json_str = response_text[start:end]
        else:
            json_str = response_text
            
        result = json.loads(json_str)
        
        # Validate structure
        if not isinstance(result.get('summary'), str):
            raise ValueError("Missing or invalid 'summary'")
        if not isinstance(result.get('tags'), list):
            raise ValueError("Missing or invalid 'tags'")
        if not isinstance(result.get('confidence'), (int, float)):
            raise ValueError("Missing or invalid 'confidence'")
            
        return {
            "summary": result['summary'],
            "tags": result['tags'],
            "confidence": float(result['confidence'])
        }
        
    except (json.JSONDecodeError, ValueError, KeyError) as e:
        # Fallback if JSON parsing fails
        return {
            "summary": f"Error parsing summary: {e}",
            "tags": existing_tags[:2] if existing_tags else ["general"],
            "confidence": 0.0
        }


def answer_question_with_context(query: str, contexts: list[dict]) -> str:
    """
    Answers a user's question using provided context fragments.
    """
    if not contexts:
        return "Non ho trovato informazioni sufficienti per rispondere alla tua domanda."

    # Format contexts
    context_str = "\n".join([
        f"[[{ctx['title']}]]: {ctx['content']}" 
        for ctx in contexts
    ])

    prompt = f"""
    Based on the following context snippets, answer the user's question.
    You must cite the source titles using double brackets [[Title]] in your answer.
    
    Context:
    {context_str}
    
    Question: {query}
    
    Answer:
    """

    response = _call_llama(prompt)
    return response.strip()


def describe_image(image_path: Path) -> str:
    """
    Uses Qwen3.6-35B-A3B multimodal Vision (mmproj) to extract text and describe an image/screenshot.
    """
    ensure_server_running()
    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type:
        mime_type = "image/png"
    b64_data = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    url = f"{_active_base_url}/v1/chat/completions"

    payload = {
        "model": LLAMA_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{b64_data}"}
                    },
                    {
                        "type": "text",
                        "text": (
                            "Analizza questa immagine o screenshot in italiano. "
                            "Trascrivi fedelmente eventuale testo visibile e riassumi i concetti principali, "
                            "schemi o informazioni utili per un Second Brain."
                        )
                    }
                ]
            }
        ],
        "temperature": 0.2,
        "max_tokens": 1536
    }

    with httpx.Client(timeout=240.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        msg = resp.json()["choices"][0]["message"]
        content = msg.get("content", "") or ""
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
        return content or msg.get("reasoning_content", "")

