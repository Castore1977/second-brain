# User Guide — Second Brain

This guide covers the daily workflow with **Second Brain**: capturing content, AI summarization, tag review, RAG chat, and Obsidian integration.

---

## 1. Launching

### Local only (this PC)
```bash
./start-brain.sh
```
Open **http://127.0.0.1:8765**.

### Local Wi-Fi (Smartphone + PC)
```bash
./start-brain.sh --lan
```
The script prints your PC's local IP address so you can open the Web UI from your phone browser.

---

## 2. Daily Workflow

1. **Capture (`Quick Add` or `Raw/` inbox):**
   - Paste a web article URL, YouTube video URL, or quick text note directly into the **Quick Add** bar.
   - Or drop PDF, `.txt`, or `.md` files into `Raw/` and click **Process Raw Folder**.
2. **AI Processing & Controlled Taxonomy (`data/taxonomy.json`):**
   - Your local LLM extracts key insights, creates a structured summary, and assigns tags guided by `data/taxonomy.json`.
   - Processed raw files move to `Raw/Archive/`, and clean Markdown notes are written to `Processed/`.
   - Any note with proposed new tags enters the **Tag Review Queue** for 1-click approval.
3. **Local RAG Chat:**
   - Ask questions in the chat panel: Second Brain searches **SQLite FTS5** (`data/brain.db`) and synthesizes answers citing your own Obsidian notes.
4. **Open in Obsidian:**
   - Open `Processed/` as an Obsidian Vault (or click the **Open in Obsidian** button in the Web UI).

---

## 3. Backup & Restore

All your personal knowledge lives in just two locations:
- **`Processed/`** — all generated Obsidian Markdown notes
- **`data/brain.db`** & **`data/taxonomy.json`** — SQLite FTS5 index and tag taxonomy

To back up, stop Second Brain and copy `Processed/` and `data/`.
