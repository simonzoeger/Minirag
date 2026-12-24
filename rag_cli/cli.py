"""CLI-Einstiegspunkt: rag-cli mit den Unterbefehlen ingest, ask, eval."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import ConfigError, Settings


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rag-cli",
        description="Mini-RAG CLI: PDF-Ingestion, Asked und Evaluation mit Mistral APIs.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ingest
    p_ingest = sub.add_parser("ingest", help="PDFs aus data/ indexieren")
    p_ingest.add_argument(
        "--data-dir", type=Path, default=None,
        help="Verzeichnis mit PDFs (Standard: data/)",
    )
    p_ingest.add_argument(
        "--db-path", type=Path, default=None,
        help="ChromaDB-Persistenzpfad (Standard: chroma_db/)",
    )

    # ask
    p_ask = sub.add_parser("ask", help="Frage an das dokumentbasierte System stellen")
    p_ask.add_argument("frage", help="Die Frage als Text")
    p_ask.add_argument(
        "--db-path", type=Path, default=None,
        help="ChromaDB-Persistenzpfad (Standard: chroma_db/)",
    )
    p_ask.add_argument(
        "--top-k", type=int, default=None,
        help="Anzahl der zu suchenden Chunks (Standard: 5)",
    )

    # eval
    p_eval = sub.add_parser("eval", help="fragen.csv evaluieren")
    p_eval.add_argument(
        "--fragen", type=Path, default=Path("fragen.csv"),
        help="Pfad zur fragen.csv (Standard: fragen.csv)",
    )
    p_eval.add_argument(
        "--output", type=Path, default=Path("eval_ergebnisse.csv"),
        help="Ausgabedatei für Ergebnisse (Standard: eval_ergebnisse.csv)",
    )
    p_eval.add_argument(
        "--db-path", type=Path, default=None,
        help="ChromaDB-Persistenzpfad (Standard: chroma_db/)",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        settings = Settings.from_env()
    except ConfigError as e:
        print(f"Konfigurationsfehler: {e}", file=sys.stderr)
        return 2

    # CLI-Argumente überlagern Env-Defaults
    if getattr(args, "data_dir", None):
        settings = Settings(**{**settings.__dict__, "data_dir": args.data_dir})
    if getattr(args, "db_path", None):
        settings = Settings(**{**settings.__dict__, "db_path": args.db_path})
    if getattr(args, "top_k", None):
        settings = Settings(**{**settings.__dict__, "top_k": args.top_k})

    if args.command == "ingest":
        from .ingest import run_ingest
        return run_ingest(settings)
    elif args.command == "ask":
        from .ask import run_ask
        return run_ask(settings, args.frage)
    elif args.command == "eval":
        from .eval import run_eval
        return run_eval(settings, args.fragen, args.output)

    parser.error(f"Unbekannter Befehl: {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
