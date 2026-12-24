"""Wrapper um die Mistral Python SDK für OCR, Embeddings und Chat."""

from __future__ import annotations

import base64
from pathlib import Path

from .config import Settings


class MistralService:
    """Zentrale Anlaufstelle für alle Mistral API-Aufrufe."""

    def __init__(self, settings: Settings):
        from mistralai.client import Mistral

        self._settings = settings
        self._client = Mistral(api_key=settings.api_key)

    # ------------------------------------------------------------------
    # OCR
    # ------------------------------------------------------------------
    def ocr_pdf(self, pdf_path: Path) -> list[tuple[int, str]]:
        """Führt OCR auf einem PDF durch und liefert (seitenzahl, markdown) pro Seite.

        Returns:
            Liste von (seite, text)-Tupeln, seiten 1-basiert.
        """
        # PDF als Base64-Data-URL kodieren
        with open(pdf_path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        data_url = f"data:application/pdf;base64,{encoded}"

        result = self._client.ocr.process(
            model=self._settings.ocr_model,
            document={
                "type": "document_url",
                "document_url": data_url,
                "document_name": pdf_path.name,
            },
        )

        pages: list[tuple[int, str]] = []
        for i, page in enumerate(result.pages, start=1):
            pages.append((i, page.markdown))
        return pages

    # ------------------------------------------------------------------
    # Embeddings
    # ------------------------------------------------------------------
    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Erzeugt Embeddings für eine Liste von Texten."""
        if not texts:
            return []
        result = self._client.embeddings.create(
            model=self._settings.embed_model,
            inputs=texts,
        )
        return [e.embedding for e in result.data]

    # ------------------------------------------------------------------
    # Chat
    # ------------------------------------------------------------------
    def chat(self, messages: list[dict]) -> tuple[str, int, int]:
        """Führt einen Chat-Completion Aufruf aus.

        Returns:
            Tuple von (antwort_text, prompt_tokens, completion_tokens).
        """
        result = self._client.chat.complete(
            model=self._settings.chat_model,
            messages=messages,
        )
        choice = result.choices[0]
        content = choice.message.content
        if isinstance(content, list):
            content = "".join(
                c.text for c in content if hasattr(c, "text")
            )
        usage = result.usage
        return (
            content or "",
            usage.prompt_tokens if usage else 0,
            usage.completion_tokens if usage else 0,
        )

    def close(self) -> None:
        self._client.__exit__(None, None, None)

    def __enter__(self) -> "MistralService":
        return self

    def __exit__(self, *args) -> None:
        self.close()
