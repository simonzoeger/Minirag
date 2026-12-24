"""Datenklassen für Chunks und Retriever-Ergebnisse."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Chunk:
    """Ein Text-Chunk mit Herkunftsmetadaten."""

    text: str
    datei: str
    seite: int
    chunk_index: int

    def to_metadata(self) -> dict:
        return {
            "datei": self.datei,
            "seite": self.seite,
            "chunk_index": self.chunk_index,
        }


@dataclass(frozen=True)
class RetrievedChunk:
    """Ein Chunk aus der Retrieval-Suche inkl. Score."""

    text: str
    datei: str
    seite: int
    score: float


@dataclass(frozen=True)
class QAPair:
    """Frage-Antwort-Paar für die Evaluation."""

    frage: str
    antwort: str
    datei: str
    seite: int


@dataclass(frozen=True)
class EvalResult:
    """Ergebnis einer einzelnen Eval-Frage."""

    frage: str
    erwartete_antwort: str
    generierte_antwort: str
    erwartete_datei: str
    erwartete_seite: int
    gefundene_datei: str
    gefundene_seite: int
    treffer: bool
    kosten_eur: float
    zeit_sek: float
