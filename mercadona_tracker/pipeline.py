"""Orquesta: correo/carpeta -> parseo -> CSV (sin duplicados)."""
from __future__ import annotations

import hashlib
import io
import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from . import storage
from .gmail_fetcher import fetch_mails
from .pdf_parser import parse_pdf

log = logging.getLogger(__name__)


@dataclass
class Stats:
    nuevos: int = 0
    duplicados: int = 0
    errores: int = 0


def ingest_pdf(data: bytes, name: str) -> tuple[dict, "object"]:
    """Parsea un PDF y devuelve (fila CSV, ticket)."""
    ticket = parse_pdf(io.BytesIO(data))
    row = ticket.to_row()
    row["archivo"] = name
    row["sha256"] = hashlib.sha256(data).hexdigest()
    return row, ticket


def _save_pdf(data: bytes, row: dict, ticket, pdf_dir: Path) -> None:
    folder = pdf_dir / f"{ticket.fecha:%Y}" / f"{ticket.fecha:%m}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{ticket.fecha:%Y-%m-%d_%H%M}_{row['sha256'][:8]}.pdf").write_bytes(data)


def run_gmail(user: str, password: str, sender: str, since: date, data_dir: Path) -> Stats:
    data_dir = Path(data_dir)
    state_path = data_dir / "processed_ids.json"
    processed = storage.load_state(state_path)
    stats, rows, done = Stats(), [], set()

    for mail in fetch_mails(user, password, sender, since, skip_ids=processed):
        ok = True
        for name, data in mail.attachments:
            try:
                row, ticket = ingest_pdf(data, name)
                if not row["consistente"]:
                    log.warning("IVA no cuadra con el total en %s", name)
                _save_pdf(data, row, ticket, data_dir / "pdfs")
                rows.append(row)
            except Exception as exc:  # un PDF malo no debe parar el resto
                ok = False
                stats.errores += 1
                log.error("No se pudo procesar %s: %s", name, exc)
        if ok:
            done.add(mail.message_id)

    stats.nuevos, stats.duplicados = storage.add_rows(data_dir / "tickets.csv", rows)
    storage.save_state(state_path, processed | done)
    return stats


def import_pdfs(folder: Path, data_dir: Path) -> Stats:
    """Importa PDFs ya descargados (carpeta local)."""
    stats, rows = Stats(), []
    for path in sorted(Path(folder).rglob("*.pdf")):
        try:
            row, _ = ingest_pdf(path.read_bytes(), path.name)
            rows.append(row)
        except Exception as exc:
            stats.errores += 1
            log.error("No se pudo procesar %s: %s", path.name, exc)
    stats.nuevos, stats.duplicados = storage.add_rows(Path(data_dir) / "tickets.csv", rows)
    return stats
