import json
import logging
import re
from pathlib import Path
from typing import Any

import fitz
import trafilatura
import youtube_transcript_api

logger = logging.getLogger(__name__)

def extract_from_url(url: str) -> dict[str, str]:
    """
    Extracts title and text content from a given URL using trafilatura.
    """
    html_content = trafilatura.fetch_url(url)
    if not html_content:
        return {"title": "", "text": "", "source": url}

    extracted_text = trafilatura.extract(html_content) or ""
    metadata = trafilatura.extract_metadata(html_content)
    title = metadata.title if metadata and metadata.title else ""
    if not title:
        title = url.split("//")[-1].split("/")[0]

    return {
        "title": title.strip(),
        "text": extracted_text.strip(),
        "source": url,
    }


def _extract_youtube_video_id(url: str) -> str | None:
    """
    Extracts YouTube video ID from standard, short, mobile or embed URLs.
    """
    patterns = [
        r"(?:v=|\/v\/|youtu\.be\/|\/embed\/|\/shorts\/|\/live\/)([a-zA-Z0-9_-]{11})",
        r"(?:https?:\/\/)?(?:www\.|m\.)?youtube\.com\/watch\?.*v=([a-zA-Z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def _get_youtube_metadata(url: str, video_id: str) -> tuple[str, str]:
    """
    Recupera titolo reale e descrizione del video tramite yt-dlp senza scaricare il video.
    """
    title = f"Video YouTube ({video_id})"
    description = ""
    try:
        import yt_dlp
        ydl_opts = {
            "skip_download": True,
            "quiet": True,
            "no_warnings": True,
            "extract_flat": True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if info:
                title = info.get("title") or title
                description = (info.get("description") or "").strip()
    except Exception as e:
        logger.warning(f"Errore yt-dlp per {url}: {e}")
    return title, description


def extract_from_youtube(url: str) -> dict[str, str]:
    """
    Extracts transcript and metadata from a YouTube video.
    Supports both youtube-transcript-api v1.x and legacy v0.x.
    Falls back to video description if transcripts are unavailable or disabled.
    """
    video_id = _extract_youtube_video_id(url)
    if not video_id:
        return {"title": "", "text": "", "source": url}

    title, description = _get_youtube_metadata(url, video_id)
    text = ""

    # 1. Tentativo con youtube_transcript_api
    try:
        api = youtube_transcript_api.YouTubeTranscriptApi()
        if hasattr(api, "list"):
            # v1.x API
            transcript_list = api.list(video_id)
            t = None
            try:
                t = transcript_list.find_manually_created_transcript(["it", "en"])
            except Exception:
                try:
                    t = transcript_list.find_transcript(["it", "en"])
                except Exception:
                    t = next(iter(transcript_list), None)
            if t:
                snippets = t.fetch()
                text = " ".join(
                    getattr(s, "text", s.get("text", "") if isinstance(s, dict) else "")
                    for s in snippets
                )
        elif hasattr(youtube_transcript_api.YouTubeTranscriptApi, "get_transcript"):
            # v0.x legacy API
            transcript_list = youtube_transcript_api.YouTubeTranscriptApi.get_transcript(
                video_id, languages=["it", "en"]
            )
            text = " ".join([item["text"] for item in transcript_list])
    except Exception as e:
        logger.warning(f"Trascrizione non disponibile per video {video_id}: {e}")

    # 2. Fallback su descrizione se la trascrizione è assente
    if not text.strip() and description:
        text = f"[Trascrizione non disponibile - Descrizione video]\n\n{description}"

    return {
        "title": title.strip(),
        "text": text.strip(),
        "source": url,
    }


def extract_from_pdf(path: Path) -> dict[str, str]:
    """
    Extracts text content from a PDF file using PyMuPDF.
    """
    doc = fitz.open(path)
    text_parts = []
    for page in doc:
        text_parts.append(page.get_text())
    doc.close()

    full_text = "\n".join(text_parts)
    title = path.stem.replace("_", " ")

    return {
        "title": title,
        "text": full_text.strip(),
        "source": str(path),
    }


def extract_from_image(path: Path) -> dict[str, str]:
    """
    Extracts text and visual concepts from an image/screenshot using Qwen3.6 Vision.
    """
    from src.llm_client import describe_image
    description = describe_image(path)
    title = f"Immagine: {path.stem.replace('_', ' ')}"
    return {
        "title": title,
        "text": description.strip(),
        "source": str(path),
    }



def extract_from_file(path: Path) -> list[dict[str, str]]:
    """
    Extracts content from .txt or .md files, including any URLs found within.
    """
    if path.suffix.lower() not in [".txt", ".md"]:
        raise ValueError(f"Unsupported file format: {path.suffix}")

    content = path.read_text(encoding="utf-8")
    url_pattern = re.compile(r"https?://[^\s]+")
    urls = url_pattern.findall(content)

    results = []
    for url in urls:
        domain = url.split("/")[2] if "://" in url else ""
        if "youtube.com" in domain or "youtu.be" in domain:
            results.append(extract_from_youtube(url))
        else:
            results.append(extract_from_url(url))

    # Add raw text if there's significant non-URL content
    cleaned_content = url_pattern.sub("", content).strip()
    if cleaned_content:
        results.append({
            "title": path.stem,
            "text": cleaned_content,
            "source": str(path),
        })

    return results
