"""ask-Befehl: Frage stellen, top-k Chunks suchen, Antwort mit Quelle generieren."""

from __future__ import annotations

import sys

from .config import Settings
from .mistral_client import MistralService
from .retriever import ChromaRetriever

PROMPT_TEMPLATE = """Du bist ein Dokumen-Assistent. Beantworte die Frage NUR basierend auf den bereitgestellten Dokument-Chunks.

Regeln:
- Nenne in deiner Antwort immer die Datei und Seitenzahl der Quelle (Format: [datei, Seite X]).
- Wenn die Antwort nicht in den Chunks steht, antworte genau: "Nicht gefunden".
- Antworte präzise und auf Deutsch.

Dokument-Chunks:
{context}

Frage: {frage}

Antwort:"""


def _format_context(chunks) -> str:
    parts = []
    for i, c in enumerate(chunks, start=1):
        parts.append(
            f"[Chunk {i}] Quelle: {c.datei}, Seite {c.seite}\n{c.text}"
        )
    return "\n\n".join(parts)


def run_ask(settings: Settings, frage: str) -> int:
    retriever = ChromaRetriever(
        persist_directory=str(settings.db_path),
        collection_name=settings.collection_name,
    )

    count = retriever.count()
    if count == 0:
        print("Die Collection ist leer. Bitte zuerst 'ingest' ausführen.", file=sys.stderr)
        return 1

    with MistralService(settings) as mistral:
        # Query embedden
        query_embedding = mistral.embed_texts([frage])[0]

        # Top-k Chunks suchen
        results = retriever.search(query_embedding, top_k=settings.top_k)
        if not results:
            print("Nicht gefunden")
            return 0

        context = _format_context(results)
        prompt = PROMPT_TEMPLATE.format(context=context, frage=frage)

        antwort, prompt_tokens, completion_tokens = mistral.chat(
            messages=[{"role": "user", "content": prompt}]
        )

    print(antwort)
    return 0
