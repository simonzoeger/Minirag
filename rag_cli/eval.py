"""eval-Befehl: fragen.csv durcharbeiten und Trefferquote, Kosten, Zeit als CSV ausgeben."""

from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

from .config import Settings
from .mistral_client import MistralService
from .models import EvalResult, QAPair
from .retriever import ChromaRetriever
from .ask import PROMPT_TEMPLATE, _format_context

# Grobe Preis-Schätzung (EUR pro 1M Tokens) – Stand Dezember 2026, bitte prüfen.
# Mistral 5 Flash: sehr günstig, Mistral Embed: günstig.
PRICE_CHAT_INPUT = 0.15    # EUR / 1M Input-Tokens (mistral-5-flash)
PRICE_CHAT_OUTPUT = 0.50   # EUR / 1M Output-Tokens
PRICE_EMBED = 0.10         # EUR / 1M Tokens (mistral-embed)


def _load_fragen(csv_path: Path) -> list[QAPair]:
    pairs: list[QAPair] = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"frage", "antwort", "datei", "seite"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(
                f"fragen.csv muss die Spalten {required} enthalten. "
                f"Gefunden: {reader.fieldnames}"
            )
        for row in reader:
            pairs.append(
                QAPair(
                    frage=row["frage"].strip(),
                    antwort=row["antwort"].strip(),
                    datei=row["datei"].strip(),
                    seite=int(row["seite"]),
                )
            )
    return pairs


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _check_hit(generierte: str, erwartet: str, datei: str, seite: int, gef_datei: str, gef_seite: int) -> bool:
    """Prüft ob die generierte Antwort den erwarteten Inhalt und die Quelle enthält."""
    gen_norm = _normalize(generierte)
    err_norm = _normalize(erwartet)

    # Inhaltlicher Treffer: erwartete Antwort (oder ein wesentlicher Teil) muss vorkommen
    inhalt_ok = err_norm in gen_norm or gen_norm in err_norm
    if not inhalt_ok and len(err_norm) > 20:
        # Fallback: prüfe ob mindestens 60% der Wörter übereinstimmen
        err_words = set(err_norm.split())
        gen_words = set(gen_norm.split())
        overlap = len(err_words & gen_words) / max(len(err_words), 1)
        inhalt_ok = overlap >= 0.6

    # Quellen-Treffer:_datei und Seite müssen in der Antwort genannt werden
    quelle_ok = (
        _normalize(datei) in gen_norm
        and (f"seite {seite}" in gen_norm or f"seite{seite}" in gen_norm or f"s. {seite}" in gen_norm)
    )

    return inhalt_ok and quelle_ok


def run_eval(settings: Settings, csv_path: Path, output_csv: Path | None = None) -> int:
    if not csv_path.exists():
        print(f"Datei '{csv_path}' nicht gefunden.", file=sys.stderr)
        return 1

    pairs = _load_fragen(csv_path)
    if not pairs:
        print("Keine Fragen in CSV gefunden.", file=sys.stderr)
        return 1

    retriever = ChromaRetriever(
        persist_directory=str(settings.db_path),
        collection_name=settings.collection_name,
    )
    if retriever.count() == 0:
        print("Collection ist leer. Bitte zuerst 'ingest' ausführen.", file=sys.stderr)
        return 1

    results: list[EvalResult] = []
    total_zeit = 0.0
    total_kosten = 0.0
    treffer_anzahl = 0

    with MistralService(settings) as mistral:
        for i, pair in enumerate(pairs, start=1):
            print(f"\n[{i}/{len(pairs)}] Frage: {pair.frage}")
            t_start = time.perf_counter()

            # Embedding + Retrieval
            query_embedding = mistral.embed_texts([pair.frage])[0]
            embed_kosten = (len(pair.frage) / 4) * PRICE_EMBED / 1_000_000  # grobe Token-Schätzung
            results_chunks = retriever.search(query_embedding, top_k=settings.top_k)

            if not results_chunks:
                generierte = "Nicht gefunden"
                gef_datei, gef_seite = "", 0
                prompt_tokens = completion_tokens = 0
            else:
                context = _format_context(results_chunks)
                prompt = PROMPT_TEMPLATE.format(context=context, frage=pair.frage)
                generierte, prompt_tokens, completion_tokens = mistral.chat(
                    messages=[{"role": "user", "content": prompt}]
                )
                # Quelle aus erstem Chunk (falls die LLM die Quelle nicht nennt)
                gef_datei = results_chunks[0].datei
                gef_seite = results_chunks[0].seite

            zeit = time.perf_counter() - t_start

            # Kosten schätzen
            chat_kosten = (
                prompt_tokens * PRICE_CHAT_INPUT / 1_000_000
                + completion_tokens * PRICE_CHAT_OUTPUT / 1_000_000
            )
            kosten = embed_kosten + chat_kosten

            treffer = _check_hit(
                generierte, pair.antwort,
                pair.datei, pair.seite,
                gef_datei, gef_seite,
            )
            if treffer:
                treffer_anzahl += 1

            total_zeit += zeit
            total_kosten += kosten

            result = EvalResult(
                frage=pair.frage,
                erwartete_antwort=pair.antwort,
                generierte_antwort=generierte,
                erwartete_datei=pair.datei,
                erwartete_seite=pair.seite,
                gefundene_datei=gef_datei,
                gefundene_seite=gef_seite,
                treffer=treffer,
                kosten_eur=kosten,
                zeit_sek=zeit,
            )
            results.append(result)

            status = "✓ TREFFER" if treffer else "✗ FEHLER"
            print(f"  Status: {status}")
            print(f"  Erwartet: [{pair.datei}, Seite {pair.seite}] {pair.antwort[:80]}…")
            print(f"  Generiert: {generierte[:120]}…")
            print(f"  Zeit: {zeit:.2f}s | Kosten: {kosten:.5f} EUR")

    # ------------------------------------------------------------------
    # Zusammenfassung
    # ------------------------------------------------------------------
    quote = treffer_anzahl / len(pairs) * 100
    print("\n" + "=" * 60)
    print("ZUSAMMENFASSUNG")
    print("=" * 60)
    print(f"Fragen gesamt:     {len(pairs)}")
    print(f"Treffer:           {treffer_anzahl}")
    print(f"Trefferquote:      {quote:.1f} %")
    print(f"Gesamtzeit:        {total_zeit:.2f} s")
    print(f"Gesamtkosten:      {total_kosten:.5f} EUR")
    print(f"Ø Zeit/Frage:      {total_zeit / len(pairs):.2f} s")
    print(f"Ø Kosten/Frage:    {total_kosten / len(pairs):.5f} EUR")

    # CSV-Ausgabe
    out_path = output_csv or Path("eval_ergebnisse.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "frage", "erwartete_antwort", "generierte_antwort",
            "erwartete_datei", "erwartete_seite",
            "gefundene_datei", "gefundene_seite",
            "treffer", "kosten_eur", "zeit_sek",
        ])
        for r in results:
            writer.writerow([
                r.frage, r.erwartete_antwort, r.generierte_antwort,
                r.erwartete_datei, r.erwartete_seite,
                r.gefundene_datei, r.gefundene_seite,
                r.treffer, f"{r.kosten_eur:.6f}", f"{r.zeit_sek:.3f}",
            ])
        # Zusammenfassung als letzte Zeilen
        writer.writerow([])
        writer.writerow(["ZUSAMMENFASSUNG"])
        writer.writerow(["gesamt", len(pairs)])
        writer.writerow(["treffer", treffer_anzahl])
        writer.writerow(["trefferquote_prozent", f"{quote:.2f}"])
        writer.writerow(["gesamtzeit_sek", f"{total_zeit:.3f}"])
        writer.writerow(["gesamtkosten_eur", f"{total_kosten:.6f}"])

    print(f"\nDetaillierte Ergebnisse geschrieben nach: {out_path}")
    return 0
