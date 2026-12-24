"""Austauschbares Retriever-Interface.

Das Interface ermöglicht später das Hinzufügen weiterer Retriever-Typen
(z. B. bildbasiert) ohne Änderungen am Rest derPipeline.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from .models import Chunk, RetrievedChunk


class Retriever(ABC):
    """Abstraktes Interface für alle Retriever-Implementierungen."""

    @abstractmethod
    def add(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        """Fügt Chunks mit ihren Embeddings zur Collection hinzu."""
        ...

    @abstractmethod
    def search(self, query_embedding: list[float], top_k: int = 5) -> list[RetrievedChunk]:
        """Sucht die top_k ähnlichsten Chunks zum Query-Embedding."""
        ...

    @abstractmethod
    def count(self) -> int:
        """Gibt die Anzahl der gespeicherten Chunks zurück."""
        ...


class ChromaRetriever(Retriever):
    """ChromaDB-Implementierung des Retriever-Interfaces."""

    def __init__(self, persist_directory: str, collection_name: str = "documents"):
        import chromadb

        self._client = chromadb.PersistentClient(path=persist_directory)
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Chunks und Embeddings müssen gleich lang sein")
        if not chunks:
            return

        ids = [f"{c.datei}_p{c.seite}_c{c.chunk_index}" for c in chunks]
        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=[c.text for c in chunks],
            metadatas=[c.to_metadata() for c in chunks],
        )

    def search(self, query_embedding: list[float], top_k: int = 5) -> list[RetrievedChunk]:
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        if not results["ids"][0]:
            return []

        retrieved: list[RetrievedChunk] = []
        for doc, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            retrieved.append(
                RetrievedChunk(
                    text=doc,
                    datei=meta["datei"],
                    seite=meta["seite"],
                    # Chroma returned distance; für cosine ist 1-distance die similarity
                    score=1.0 - dist,
                )
            )
        return retrieved

    def count(self) -> int:
        return self._collection.count()
