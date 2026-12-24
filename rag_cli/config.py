"""Zentrale Konfiguration: API-Key aus Umgebungsvariable, Modellnamen, Pfade."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Modellnamen laut Mistral-Doku (Stand Dezember 2026)
OCR_MODEL = "mistral-ocr-latest"          # OCR 4.1
EMBED_MODEL = "mistral-embed"              # 1024 Dimensionen
CHAT_MODEL = "mistral-5-flash"             # Mistral 5 Flash

# Standard-Pfade
DEFAULT_DATA_DIR = Path("data")
DEFAULT_DB_PATH = Path("chroma_db")
DEFAULT_FRAGEN_CSV = Path("fragen.csv")
DEFAULT_COLLECTION = "documents"

# Chunking-Parameter
CHUNK_SIZE = 800          # Zeichen pro Chunk
CHUNK_OVERLAP = 100       # Überlappung zwischen Chunks

# Eval-Parameter
TOP_K = 5


class ConfigError(Exception):
    """Fehler bei der Konfiguration."""


@dataclass(frozen=True)
class Settings:
    api_key: str
    data_dir: Path = DEFAULT_DATA_DIR
    db_path: Path = DEFAULT_DB_PATH
    collection_name: str = DEFAULT_COLLECTION
    ocr_model: str = OCR_MODEL
    embed_model: str = EMBED_MODEL
    chat_model: str = CHAT_MODEL
    chunk_size: int = CHUNK_SIZE
    chunk_overlap: int = CHUNK_OVERLAP
    top_k: int = TOP_K

    @classmethod
    def from_env(cls) -> "Settings":
        api_key = os.environ.get("MISTRAL_API_KEY", "")
        if not api_key:
            raise ConfigError(
                "Umgebungsvariable MISTRAL_API_KEY ist nicht gesetzt. "
                "Bitte exportiere deinen Mistral API-Key."
            )
        return cls(
            api_key=api_key,
            data_dir=Path(os.environ.get("RAG_DATA_DIR", DEFAULT_DATA_DIR)),
            db_path=Path(os.environ.get("RAG_DB_PATH", DEFAULT_DB_PATH)),
            collection_name=os.environ.get("RAG_COLLECTION", DEFAULT_COLLECTION),
        )
