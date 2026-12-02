import logging
from contextlib import asynccontextmanager
from typing import List, Dict, Any
from pathlib import Path

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from src.database import (
    init_db,
    is_already_processed,
    get_all_articles,
    get_unreviewed_articles,
    update_article_tags,
    search_articles,
    delete_article
)
from src.llm_client import ensure_server_running, stop_server, answer_question_with_context
from src.pipeline import process_all_raw, process_raw_item, delete_obsidian_note
from src.config import RAW_DIR, PROCESSED_DIR

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Inizializza database
init_db()

# Templates
BASE_DIR = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Avvio del Second Brain e verifica llama-server...")
    ensure_server_running()
    yield
    logger.info("Arresto del Second Brain...")
    stop_server()

app = FastAPI(title="Second Brain", lifespan=lifespan)

# --- Web UI ---

@app.get("/", response_class=HTMLResponse)
async def web_index(request: Request):
    """Interfaccia Web Principale"""
    needs_review = get_unreviewed_articles()
    all_notes = get_all_articles(limit=50)
    
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "needs_review": needs_review,
            "processed_notes": all_notes,
            "processed_dir": str(PROCESSED_DIR),
        }
    )

# --- Endpoints API ---

@app.post("/api/process-raw")
async def api_process_raw():
    """Elabora tutti i contenuti presenti nella cartella Raw/"""
    try:
        results = process_all_raw()
        return JSONResponse({
            "status": "success",
            "processed_count": len(results),
            "articles": results
        })
    except Exception as e:
        logger.error(f"Errore durante il processamento di Raw: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/quick-add")
async def api_quick_add(request: Request):
    """Elabora al volo un URL o del testo rapido"""
    try:
        data = await request.json()
        text_or_url = data.get("text_or_url", "").strip()
        if not text_or_url:
            raise HTTPException(status_code=400, detail="Testo o URL vuoto")

        # Se è un URL
        if text_or_url.startswith("http://") or text_or_url.startswith("https://"):
            from src.extractors import extract_from_url, extract_from_youtube
            domain = text_or_url.split("/")[2] if "://" in text_or_url else ""
            if "youtube.com" in domain or "youtu.be" in domain:
                item = extract_from_youtube(text_or_url)
            else:
                item = extract_from_url(text_or_url)
        else:
            # Testo rapido
            title = text_or_url[:40].replace("\n", " ").strip()
            item = {
                "title": f"Nota rapida: {title}",
                "text": text_or_url,
                "source": f"quick_note_{int(Path(__file__).stat().st_mtime)}"
            }

        result = process_raw_item(item)
        if not result:
            source = item.get("source", "")
            if is_already_processed(source):
                return JSONResponse({
                    "status": "already_exists",
                    "message": "Questo contenuto è già stato processato in precedenza.",
                    "article": None
                })
            raise HTTPException(
                status_code=422,
                detail="Impossibile estrarre testo o trascrizione da questa fonte."
            )

        return JSONResponse({
            "status": "success",
            "article": result
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Errore quick-add: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/chat")
async def api_chat(request: Request):
    """Chat RAG sulle note del Second Brain"""
    try:
        data = await request.json()
        query = data.get("query", "").strip()
        if not query:
            raise HTTPException(status_code=400, detail="Query mancante")

        # Cerca i frammenti più rilevanti nel DB con SQLite FTS5
        articles = search_articles(query, limit=5)
        
        contexts = []
        sources = []
        for a in articles:
            content_text = a.get("summary") or a.get("summary_snippet", "")
            contexts.append({
                "title": a["title"],
                "content": content_text
            })
            sources.append({
                "id": a["id"],
                "title": a["title"],
                "tags": a["tags"]
            })

        # Genera risposta con Qwen3.6 citando le fonti
        answer = answer_question_with_context(query, contexts)

        return JSONResponse({
            "status": "success",
            "answer": answer,
            "sources": sources
        })
    except Exception as e:
        logger.error(f"Errore chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/review-tags")
async def api_review_tags(request: Request):
    """Conferma o aggiorna i tag di un articolo marcato needs_tag_review"""
    try:
        data = await request.json()
        article_id = data.get("article_id")
        tags = data.get("tags", [])
        if not article_id:
            raise HTTPException(status_code=400, detail="Article ID mancante")

        update_article_tags(article_id, tags, status="processed")
        return JSONResponse({"status": "success"})
    except Exception as e:
        logger.error(f"Errore review tags: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/articles/{article_id}")
async def api_delete_article(article_id: int):
    """Elimina una fonte dal database e la relativa nota Obsidian"""
    try:
        article = delete_article(article_id)
        if not article:
            raise HTTPException(status_code=404, detail="Fonte o nota non trovata")

        # Rimuove il file markdown da Processed/
        note_deleted = delete_obsidian_note(article["title"], article.get("source_path", ""))

        logger.info(f"Fonte eliminata [ID: {article_id} - '{article['title']}']. Nota Obsidian rimossa: {note_deleted}")
        return JSONResponse({
            "status": "success",
            "deleted_id": article_id,
            "title": article["title"],
            "note_deleted": note_deleted
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Errore eliminazione articolo {article_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
