# Second Brain — Knowledge Base AI 100% Locale per Obsidian

> **[Read in English](README.md)** | **Piattaforma:** Linux (Principale) & macOS / Windows | **Licenza:** GPL-3.0-or-later

**Download Diretti (Ultima Release):**
- **[Scarica Manuale Completo — Italiano (PDF)](https://github.com/Castore1977/second-brain/releases/latest/download/Manuale_IT.pdf)**
- **[Download Complete Manual — English (PDF)](https://github.com/Castore1977/second-brain/releases/latest/download/Manual_EN.pdf)**
- **[Tutti i file della Release (`.tar.gz`, PDF)](https://github.com/Castore1977/second-brain/releases/latest)**

---

## Cos'è Second Brain

**Second Brain** è una pipeline di gestione della conoscenza personale (PKM) e Web UI RAG **100% locale e privata**, costruita con **FastAPI, SQLite FTS5, Jinja2** e un **LLM locale (`llama-server` / Ollama)** — zero token cloud, zero costi API.

Inserisci articoli web, link YouTube, PDF o note rapide nella cartella `Raw/` (oppure incollali direttamente nella Web UI): Second Brain estrae il contenuto, lo riassume, assegna tag controllati da `data/taxonomy.json`, genera **note Markdown pronte per Obsidian** dentro `Processed/` e ti permette di chattare con la tua base di conoscenza citando le fonti.

### Punti di Forza
- **Cattura Multi-Sorgente:** Estrae testo pulito da pagine web (`trafilatura`), trascrizioni YouTube (`youtube-transcript-api` / `yt-dlp`), PDF (`PyMuPDF`) e note testuali rapide.
- **Tassonomia Controllata & Coda Revisione Tag:** Previene il *tag decay* validando i tag proposti dall'LLM rispetto a `data/taxonomy.json` e mettendo in coda le note da confermare con 1 clic.
- **Integrazione Nativa Obsidian:** Genera note Markdown con frontmatter YAML direttamente in `Processed/` e include il pulsante *Apri in Obsidian*.
- **Chat RAG Locale (SQLite FTS5 + LLM Locale):** Risponde alle domande basandosi esclusivamente sulle tue note salvate con citazione delle fonti.
- **Modalità LAN opzionale (`--lan`):** Accedi alla Web UI dallo smartphone sulla stessa rete Wi-Fi di casa.

---

## Documentazione

Puoi leggere le guide qui su GitHub oppure scaricare i **Manuali PDF completi** dai link diretti in cima alla pagina:

- **Italiano:** [Guida all'Installazione](docs/it/installazione.md) · [Guida all'Uso](docs/it/guida-uso.md)
- **English:** [Installation Guide](docs/en/installation.md) · [User Guide](docs/en/user-guide.md)

---

## Avvio Rapido (Linux)

```bash
git clone https://github.com/Castore1977/second-brain.git
cd second-brain
./install.sh
./start-brain.sh
```
Apri **http://127.0.0.1:8765** (assicurati che il tuo server LLM locale `llama-server` o compatibile OpenAI sia in esecuzione su `LLAMA_BASE_URL`, predefinito `http://127.0.0.1:8080`).
