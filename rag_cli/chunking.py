"""Text-Chunking mit fester Seitenzuordnung.

Jeder Chunk behält die Dateiname und Seitenzahl des originating Dokuments.
Chunks werden innerhalb einer Seite erzeugt; eine Seite wird nie mit einer
anderen Seite vermischt, damit die Seitenzuordnung korrekt bleibt.
"""

from __future__ import annotations

from .models import Chunk


def chunk_text(
    text: str,
    datei: str,
    seite: int,
    chunk_size: int = 800,
    chunk_overlap: int = 100,
    start_index: int = 0,
) -> list[Chunk]:
    """Teilt Text einer einzelnen Seite in Chunks mit fester Größenbegrenzung.

    Args:
        text: Derextrahierte Text der Seite (Markdown von Mistral OCR).
        datei: Dateiname des originating PDFs.
        seite: Seitenzahl (1-basiert).
        chunk_size: Maximale Zeichen pro Chunk.
        chunk_overlap: Überlappung in Zeichen zwischen aufeinanderfolgenden Chunks.
        start_index: Startwert für den chunk_index (für mehrseitige Dokumente).

    Returns:
        Liste von Chunks, jeder mit datei, seite und fortlaufendem chunk_index.
    """
    text = text.strip()
    if not text:
        return []

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap muss kleiner als chunk_size sein")

    chunks: list[Chunk] = []
    step = chunk_size - chunk_overlap
    idx = start_index

    for start in range(0, len(text), step):
        end = start + chunk_size
        piece = text[start:end].strip()
        if piece:
            chunks.append(
                Chunk(
                    text=piece,
                    datei=datei,
                    seite=seite,
                    chunk_index=idx,
                )
            )
            idx += 1
        if end >= len(text):
            break

    return chunks


def chunk_document(
    pages: list[tuple[int, str]],
    datei: str,
    chunk_size: int = 800,
    chunk_overlap: int = 100,
) -> list[Chunk]:
    """Chunked ein mehrseitiges Dokument seitenweise.

    Args:
        pages: Liste von (seitenzahl, text)-Tupeln. Seitenzahlen sind 1-basiert.
        datei: Dateiname des PDFs.
        chunk_size: Maximale Zeichen pro Chunk.
        chunk_overlap: Überlappung zwischen Chunks.

    Returns:
        Flache Liste aller Chunks aus allen Seiten. chunk_index ist global
        über das gesamte Dokument fortlaufend.
    """
    all_chunks: list[Chunk] = []
    global_idx = 0

    for seite, text in sorted(pages, key=lambda p: p[0]):
        page_chunks = chunk_text(
            text=text,
            datei=datei,
            seite=seite,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            start_index=global_idx,
        )
        all_chunks.extend(page_chunks)
        global_idx += len(page_chunks)

    return all_chunks
