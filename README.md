# Mini-RAG CLI

Ein minimales Retrieval-Augmented Generation (RAG) System als Python-CLI.
Nutzt Mistral OCR für PDF-Extraktion, Mistral Embed für Vektorembeddings,
ChromaDB für lokale Speicherung und Mistral 5 Flash für die Antwortgenerierung.

## Modellnamen (Stand Dezember 2026, laut Mistral-Doku)

| Zweck | Modell | API-Name |
|-------|--------|----------|
| OCR | OCR 4.1 | `mistral-ocr-latest` |
| Embedding | Mistral Embed | `mistral-embed` (1024 dim) |
| Chat | Mistral 5 Flash | `mistral-5-flash` |

## Installation

```bash
pip install -r requirements.txt
# oder
pip install -e .
```

## Konfiguration

Setze deinen Mistral API-Key als Umgebungsvariable:

```bash
export MISTRAL_API_KEY="dein_api_key_hier"
```

Optionale Umgebungsvariablen:

| Variable | Standard | Beschreibung |
|----------|----------|--------------|
| `RAG_DATA_DIR` | `data/` | Verzeichnis mit PDFs |
| `RAG_DB_PATH` | `chroma_db/` | ChromaDB Persistenzpfad |
| `RAG_COLLECTION` | `documents` | ChromaDB Collection-Name |

## Verwendung

### 1. Ingest: PDFs indexieren

Lege PDFs in `data/` ab und führe aus:

```bash
python -m rag_cli ingest
# oder nach pip install -e .
rag-cli ingest
```

Der Befehl:
1. Führt OCR auf jeder PDF Seite für Seite durch (`mistral-ocr-latest`)
2. Teilt den Text in Chunks (800 Zeichen, 100 Überlappung)
3. Erzeugt Embeddings (`mistral-embed`)
4. Speichert Chunks + Metadaten (Datei, Seite) in ChromaDB

Jeder Chunk behält Dateiname und Seitenzahl als Metadaten.

### 2. Ask: Frage stellen

```bash
python -m rag_cli ask "Was steht in Seite 3 über Müller?"
# oder
rag-cli ask "Was steht in Seite 3 über Müller?"
```

Der Befehl:
1. Embeddet die Frage
2. Sucht die Top-5 ähnlichsten Chunks in ChromaDB
3. Sendet Chunks + Frage an `mistral-5-flash`
4. Die Antwort nennt immer Datei und Seite als Quelle
5. Steht nichts im Dokument, antwortet das System: „Nicht gefunden"

### 3. Eval: Fragen-CSV evaluieren

Erstelle `fragen.csv` mit den Spalten `frage,antwort,datei,seite`:

```csv
frage,antwort,datei,seite
"Was ist die Rückgaberegel?","14 Tage","handlerbuch.pdf",3
"Wer ist der Geschäftsführer?","Max Mustermann","firma.pdf",1
```

Führe die Evaluation aus:

```bash
python -m rag_cli eval
# oder mit eigenen Pfaden:
rag-cli eval --fragen meine_fragen.csv --output ergebnisse.csv
```

Der Befehl gibt aus:
- Pro Frage: Status (Treffer/Fehler), erwartete vs. generierte Antwort, Zeit, Kosten
- Zusammenfassung: Trefferquote, Gesamtzeit, Gesamtkosten
- Detaillierte CSV: `eval_ergebnisse.csv` (oder `--output`)

## Architektur

```
rag_cli/
├── cli.py            # argparse CLI (ingest, ask, eval)
├── config.py         # Settings, Modellnamen, Env-Variablen
├── models.py         # Datenklassen: Chunk, RetrievedChunk, QAPair, EvalResult
├── chunking.py       # Text-Chunking mit Seitenzuordnung
├── retriever.py      # Retriever-Interface (ABC) + ChromaRetriever
├── mistral_client.py # Wrapper für Mistral SDK (OCR, Embed, Chat)
├── ingest.py         # ingest-Befehl
├── ask.py            # ask-Befehl
└── eval.py           # eval-Befehl
```

### Austauschbares Retriever-Interface

Das `Retriever`-Interface (`retriever.py`) ist eine Abstract Base Class.
Später kann ein bildbasierter Retriever hinzugefügt werden, ohne den Rest
der Pipeline zu ändern:

```python
class MeinBildRetriever(Retriever):
    def add(self, chunks, embeddings): ...
    def search(self, query_embedding, top_k=5): ...
    def count(self): ...
```

## Tests

```bash
python -m unittest discover tests -v
# oder
pytest tests/ -v
```

Getestet werden:
- Chunking-Logik (Chunk-Größe, Überlappung, leere Texte)
- Seitenzuordnung (jeder Chunk behält korrekte Datei + Seite)
- Global fortlaufende Chunk-Indizes über mehrseitige Dokumente

## Beispiel: fragen.csv

```csv
frage,antwort,datei,seite
"Wie lange ist die Kündigungsfrist?","3 Monate","vertrag.pdf",5
"Was kostet das Premium-Abo?","29 Euro monatlich","preisliste.pdf",2
"Gibt es eine Geld-zurück-Garantie?","Nicht gefunden","agb.pdf",10
```

## Test-PDF generieren

Ein Beispiel-PDF kann mit folgendem Skript erzeugt werden:

```bash
pip install reportlab
python scripts/create_test_pdf.py
```

Das erstellt `data/test_handbuch.pdf` mit 4 Seiten Beispielinhalt.

## Hinweis zu den Kosten

Die Preis-Schätzungen in `eval.py` sind grobe Richtwerte (Stand Dezember 2026):
- `mistral-5-flash`: ~0.15 EUR / 1M Input-Tokens, ~0.50 EUR / 1M Output-Tokens
- `mistral-embed`: ~0.10 EUR / 1M Tokens

Bitte prüfe die aktuellen Preise in der [Mistral Preisliste](https://mistral.ai/pricing).
