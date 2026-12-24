"""ingest-Befehl: PDFs aus data/ einlesen, chunken, embedden und in Chroma speichern."""

from __future__ import annotations

import sys
from pathlib import Path

from .chunking import chunk_document
from .config import Settings
from .mistral_client import MistralService
from .retriever import ChromaRetriever


def run_ingest(settings: Settings) -> int:
    data_dir: Path = settings.data_dir
    pdf_files = sorted(data_dir.glob("*.pdf"))

    if not pdf_files:
        print(f"Keine PDFs in '{data_dir}' gefunden.", file=sys.stderr)
        return 1

    print(f"Gefundene PDFs: {[p.name for p in pdf_files]}")

    retriever = ChromaRetriever(
        persist_directory=str(settings.db_path),
        collection_name=settings.collection_name,
    )

    total_chunks = 0
    with MistralService(settings) as mistral:
        for pdf_path in pdf_files:
            print(f"\n[{pdf_path.name}] OCR wird durchgeführt …")
            pages = mistral.ocr_pdf(pdf_path)
            print(f"  {len(pages)} Seiten ekstrahiert.")

            chunks = chunk_document(
                pages=pages,
                datei=pdf_path.name,
                chunk_size=settings.chunk_size,
                chunk_overlap=settings.chunk_overlap,
            )
            print(f"  {len(chunks)} Chunks erzeugt.")

            if not chunks:
                print(f"  WARNUNG: Keine Chunks für {pdf_path.name} erzeugt.")
                continue

            print(f"  Embeddings werden erstellt …")
            embeddings = mistral.embed_texts([c.text for c in chunks])

            retriever.add(chunks, embeddings)
            total_chunks += len(chunks)
            print(f"  {len(chunks)} Chunks in Chroma gespeichert.")

    print(f"\nFertig. Insgesamt {total_chunks} Chunks indexiert.")
    print(f"Collection '{settings.collection_name}' enthält nun {retriever.count()} Chunks.")
    return 0
