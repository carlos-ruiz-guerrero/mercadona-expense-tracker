"""CLI:  python -m mercadona_tracker {run | import-pdfs RUTA | summary [--sample]}"""
from __future__ import annotations

import argparse
import logging
from datetime import date
from pathlib import Path

from . import analytics, config, pipeline, storage


def _print_stats(stats: pipeline.Stats) -> None:
    print(f"Nuevos: {stats.nuevos} | Duplicados: {stats.duplicados} | Errores: {stats.errores}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mercadona_tracker", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="Descargar tickets de Gmail y actualizar el CSV")
    imp = sub.add_parser("import-pdfs", help="Importar PDFs de una carpeta local")
    imp.add_argument("ruta")
    summ = sub.add_parser("summary", help="Resumen por consola")
    summ.add_argument("--sample", action="store_true", help="Usar los datos sintéticos")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    if args.cmd == "run":
        if not config.GMAIL_USER or not config.GMAIL_APP_PASSWORD:
            print("Faltan GMAIL_USER / GMAIL_APP_PASSWORD (revisa tu archivo .env).")
            return 2
        since = date.fromisoformat(config.SEARCH_SINCE)
        _print_stats(pipeline.run_gmail(
            config.GMAIL_USER, config.GMAIL_APP_PASSWORD,
            config.MERCADONA_SENDER, since, config.DATA_DIR))
    elif args.cmd == "import-pdfs":
        _print_stats(pipeline.import_pdfs(Path(args.ruta), config.DATA_DIR))
    else:
        path = config.SAMPLE_CSV if args.sample else config.DATA_DIR / "tickets.csv"
        print(analytics.summary_text(analytics.prepare(storage.load_csv(path))))
    return 0
