import os
import sys
import json
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.database import is_already_processed, save_article, update_article_tags
from src.extractors import extract_from_file, extract_from_pdf, extract_from_image
from src.llm_client import summarize_and_tag, ensure_server_running
from src.config import TAXONOMY_PATH, RAW_DIR, ARCHIVE_DIR, PROCESSED_DIR

DEFAULT_TAXONOMY = [
    "ai", "programmazione", "produttivita", "linux", "second-brain", "web", "hardware", "scienza"
]

def load_taxonomy() -> List[str]:
    """
    Legge la tassonomia da TAXONOMY_PATH (formato JSON). Se non esiste, crea la lista di default.
    """
    path = Path(TAXONOMY_PATH)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(DEFAULT_TAXONOMY, indent=2, ensure_ascii=False), encoding="utf-8")
        return DEFAULT_TAXONOMY.copy()
    
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else DEFAULT_TAXONOMY.copy()
    except Exception:
        return DEFAULT_TAXONOMY.copy()


def add_tag_to_taxonomy(tag: str) -> None:
    """
    Aggiunge un nuovo tag normalizzato alla tassonomia se non è già presente.
    """
    taxonomy = load_taxonomy()
    normalized_tag = tag.strip().lower()
    if normalized_tag and normalized_tag not in taxonomy:
        taxonomy.append(normalized_tag)
        Path(TAXONOMY_PATH).write_text(json.dumps(taxonomy, indent=2, ensure_ascii=False), encoding="utf-8")


def sanitize_filename(title: str) -> str:
    cleaned = re.sub(r'[\\/*?:"<>|]', "", title)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:80] if cleaned else "nota_senza_titolo"


def write_obsidian_note(title: str, summary: str, tags: List[str], source_path: str) -> Path:
    """
    Salva un file .md in PROCESSED_DIR con frontmatter YAML.
    """
    processed_dir = Path(PROCESSED_DIR)
    processed_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    clean_name = sanitize_filename(title)
    file_path = processed_dir / f"{clean_name}.md"

    tags_formatted = "\n".join([f"  - {t}" for t in tags])

    note_content = (
        "---\n"
        f"title: \"{title}\"\n"
        f"source: \"{source_path}\"\n"
        f"processed_at: \"{timestamp}\"\n"
        "tags:\n"
        f"{tags_formatted}\n"
        "---\n\n"
        f"# {title}\n\n"
        f"**Fonte:** {source_path}\n\n"
        "## Sintesi\n\n"
        f"{summary}\n"
    )

    file_path.write_text(note_content, encoding="utf-8")
    return file_path


def delete_obsidian_note(title: str, source_path: str = "") -> bool:
    """
    Rimuove il file markdown della nota da PROCESSED_DIR.
    """
    processed_dir = Path(PROCESSED_DIR)
    if not processed_dir.exists():
        return False

    clean_name = sanitize_filename(title)
    file_path = processed_dir / f"{clean_name}.md"
    if file_path.exists():
        file_path.unlink()
        return True

    # Se non corrisponde direttamente per sanitize_filename, cerca tra i file .md
    for f in processed_dir.glob("*.md"):
        try:
            content = f.read_text(encoding="utf-8")
            if f'title: "{title}"' in content or (source_path and f'source: "{source_path}"' in content):
                f.unlink()
                return True
        except Exception:
            pass

    return False


def process_raw_item(item: Dict) -> Optional[Dict]:
    """
    Elabora un singolo elemento grezzo: verifica duplicati, genera summary/tag,
    salva nel DB e crea la nota Obsidian.
    """
    source = item.get("source", "unknown")
    if is_already_processed(source):
        return None

    title = item.get("title", "Senza Titolo")
    text = item.get("text", "")
    if not text.strip():
        return None

    taxonomy = load_taxonomy()
    llm_res = summarize_and_tag(title, text, taxonomy)
    summary = llm_res.get("summary", "")
    tags = llm_res.get("tags", [])
    confidence = llm_res.get("confidence", 0.0)

    # Aggiorna la tassonomia con eventuali nuovi tag
    for t in tags:
        add_tag_to_taxonomy(t)

    status = "needs_tag_review" if confidence < 0.75 else "processed"
    source_type = "url" if "://" in source else "file"
    if "youtube.com" in source or "youtu.be" in source:
        source_type = "youtube"
    elif source.lower().endswith(".pdf"):
        source_type = "pdf"
    elif any(source.lower().endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".webp"]):
        source_type = "image"

    art_id = save_article(
        source_type=source_type,
        source_path=source,
        title=title,
        summary=summary,
        tags=tags,
        status=status
    )

    write_obsidian_note(title, summary, tags, source)

    return {
        "id": art_id,
        "title": title,
        "summary": summary,
        "tags": tags,
        "source": source,
        "status": status,
        "confidence": confidence
    }


def process_all_raw(interactive_cli: bool = False) -> List[Dict]:
    """
    Scansiona RAW_DIR, estrae contenuti, elabora ogni item,
    sposta i file in ARCHIVE_DIR e restituisce gli articoli processati.
    """
    raw_dir = Path(RAW_DIR)
    archive_dir = Path(ARCHIVE_DIR)
    archive_dir.mkdir(parents=True, exist_ok=True)

    processed_articles = []

    for file_path in raw_dir.iterdir():
        if file_path.is_dir() or file_path.name.startswith("."):
            continue

        try:
            ext = file_path.suffix.lower()
            if ext == ".pdf":
                items = [extract_from_pdf(file_path)]
            elif ext in [".png", ".jpg", ".jpeg", ".webp"]:
                items = [extract_from_image(file_path)]
            else:
                items = extract_from_file(file_path)

            file_processed_any = False
            for item in items:
                result = process_raw_item(item)
                if result:
                    file_processed_any = True
                    if interactive_cli and result["status"] == "needs_tag_review":
                        print(f"\n[!] Tag incerti per: '{result['title']}' (confidenza: {result['confidence']:.2f})")
                        print(f"    Tag proposti: {', '.join(result['tags'])}")
                        user_input = input("    Inserisci i tag separati da virgola (o premi Invio per confermare): ").strip()
                        if user_input:
                            new_tags = [t.strip().lower() for t in user_input.split(",") if t.strip()]
                            for t in new_tags:
                                add_tag_to_taxonomy(t)
                            result["tags"] = new_tags
                        update_article_tags(result["id"], result["tags"], status="processed")
                        write_obsidian_note(result["title"], result["summary"], result["tags"], result["source"])
                        result["status"] = "processed"
                    processed_articles.append(result)

            # Sposta il file in ARCHIVE_DIR solo se almeno un elemento è stato processato
            # o se tutti gli elementi risultano già salvati nel database
            already_done = items and all(is_already_processed(it.get("source", "")) for it in items if it.get("source"))
            if file_processed_any or already_done:
                dest = archive_dir / file_path.name
                if dest.exists():
                    dest = archive_dir / f"{file_path.stem}_{int(datetime.now().timestamp())}{file_path.suffix}"
                file_path.rename(dest)
            else:
                print(f"[!] Nessun contenuto utile estratto da {file_path.name}. Il file rimane in Raw/")

        except Exception as e:
            print(f"Errore nel processare {file_path}: {e}")

    return processed_articles


if __name__ == "__main__":
    from src.database import init_db
    init_db()
    ensure_server_running()
    results = process_all_raw(interactive_cli=True)
    print(f"\nElaborazione completata: {len(results)} elementi processati.")


