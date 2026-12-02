# Second Brain — 100% Local AI Knowledge Base for Obsidian

> **[Leggi in Italiano](README.it.md)** | **Platform:** Linux (Primary) & macOS / Windows | **License:** GPL-3.0-or-later

**Direct Downloads (Latest Release):**
- **[Download Complete Manual — English (PDF)](https://github.com/Castore1977/second-brain/releases/latest/download/Manual_EN.pdf)**
- **[Scarica Manuale Completo — Italiano (PDF)](https://github.com/Castore1977/second-brain/releases/latest/download/Manuale_IT.pdf)**
- **[All Release Assets (`.tar.gz`, PDFs)](https://github.com/Castore1977/second-brain/releases/latest)**

---

## What It Is

**Second Brain** is a 100% local, privacy-first personal knowledge management (PKM) pipeline and RAG Web UI built with **FastAPI, SQLite FTS5, Jinja2**, and a **local LLM (`llama-server` / Ollama)** — zero cloud tokens, zero API fees.

Drop web articles, YouTube URLs, PDFs, or quick notes into the `Raw/` inbox (or paste them directly in the Web UI), and Second Brain automatically extracts the content, summarizes it, assigns controlled tags from `data/taxonomy.json`, generates clean **Obsidian-ready Markdown notes** in `Processed/`, and lets you chat with your knowledge base citing your own notes.

### Key Highlights
- **Multi-Source Ingestion:** Extracts clean text from web pages (`trafilatura`), YouTube transcripts (`youtube-transcript-api` / `yt-dlp`), PDFs (`PyMuPDF`), and quick text notes.
- **Controlled Taxonomy & Tag Review Queue:** Prevents *tag decay* by validating LLM-proposed tags against `data/taxonomy.json` and flagging uncertain notes for 1-click human review.
- **Obsidian Native Integration:** Writes structured Markdown notes with YAML frontmatter directly into `Processed/` and includes a 1-click *Open in Obsidian* button.
- **Local RAG Chat (SQLite FTS5 + Local LLM):** Answers questions grounded strictly in your saved notes with clickable source citations.
- **Optional LAN Mode (`--lan`):** Access the Web UI from your smartphone on the same Wi-Fi network to capture links and query notes from anywhere at home.

---

## Documentation

Read directly on GitHub or download the complete **PDF Manuals** from the direct links at the top:

- **English:** [Installation Guide](docs/en/installation.md) · [User Guide](docs/en/user-guide.md)
- **Italiano:** [Guida all'Installazione](docs/it/installazione.md) · [Guida all'Uso](docs/it/guida-uso.md)

---

## Quick Start (Linux)

```bash
git clone https://github.com/Castore1977/second-brain.git
cd second-brain
./install.sh
./start-brain.sh
```
Open **http://127.0.0.1:8765** (make sure your local `llama-server` or OpenAI-compatible server is running on `LLAMA_BASE_URL`, default `http://127.0.0.1:8080`).
