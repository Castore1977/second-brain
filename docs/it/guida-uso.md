# Guida all'Uso — Second Brain

Questa guida illustra il flusso di lavoro quotidiano con **Second Brain**: cattura contenuti, elaborazione AI, revisione tag, chat RAG e integrazione con Obsidian.

---

## 1. Avvio

### Locale (solo questo PC)
```bash
./start-brain.sh
```
Apri **http://127.0.0.1:8765**.

### Rete Wi-Fi domestica (Smartphone + PC)
```bash
./start-brain.sh --lan
```
Lo script mostra l'indirizzo IP locale del PC per accedere alla Web UI dal browser dello smartphone.

---

## 2. Flusso di Lavoro

1. **Cattura (`Quick Add` o cartella `Raw/`):**
   - Incolla un URL (articolo web o video YouTube) o del testo rapido direttamente nella barra **Quick Add** della Web UI.
   - Oppure copia file PDF, `.txt`, `.md` nella cartella `Raw/` e clicca **Elabora Cartella Raw Ora**.
2. **Elaborazione e Tassonomia (`data/taxonomy.json`):**
   - L'LLM locale estrae i concetti chiave, genera un riassunto strutturato e propone i tag attingendo da `data/taxonomy.json`.
   - I file elaborati da `Raw/` vengono archiviati in `Raw/Archive/` e le note finali vengono salvate come Markdown in `Processed/`.
   - Se un tag non rientra nella tassonomia, la nota appare nella coda **Revisione Tag** per conferma rapida.
3. **Chat RAG sulle Note:**
   - Usa la barra di chat nella Web UI per fare domande: Second Brain interroga l'indice full-text **SQLite FTS5** (`data/brain.db`) e genera risposte citando le note originali.
4. **Apertura in Obsidian:**
   - Apri la cartella `Processed/` come Vault in Obsidian (oppure clicca il pulsante **Apri Obsidian** nella Web UI).

---

## 3. Backup e Ripristino

Tutto il tuo patrimonio di conoscenza risiede in due sole posizioni:
- **`Processed/`** — tutte le note Markdown Obsidian
- **`data/brain.db`** e **`data/taxonomy.json`** — database SQLite FTS5 e tassonomia tag

Per fare backup, ferma Second Brain e copia `Processed/` e `data/`.
