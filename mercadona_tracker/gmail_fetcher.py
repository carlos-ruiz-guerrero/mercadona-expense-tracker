"""Descarga de PDFs adjuntos por IMAP.

Seguridad: la carpeta se abre en modo SOLO LECTURA y se usa BODY.PEEK, de modo que
no se marca ningún correo como leído ni se modifica nada en el buzón.
"""
from __future__ import annotations

import email
import imaplib
import re
from dataclasses import dataclass
from datetime import date
from email.header import decode_header, make_header
from typing import Iterator

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def imap_date(d: date) -> str:
    """Fecha en formato IMAP (01-Jan-2024). No usa strftime: '%b' depende del idioma del sistema."""
    return f"{d.day:02d}-{MONTHS[d.month - 1]}-{d.year}"


@dataclass
class Mail:
    message_id: str
    attachments: list[tuple[str, bytes]]  # (nombre, contenido) solo PDFs


def _decode(value: str | None) -> str:
    return str(make_header(decode_header(value))) if value else ""


def _all_mail_folder(imap: imaplib.IMAP4_SSL) -> str:
    """Carpeta 'Todos los mensajes' de Gmail (su nombre cambia según el idioma)."""
    _, data = imap.list()
    for raw in data or []:
        line = raw.decode(errors="replace") if isinstance(raw, bytes) else str(raw)
        if "\\All" in line:
            match = re.search(r'"([^"]+)"\s*$', line)
            if match:
                return f'"{match.group(1)}"'
    return "INBOX"


def fetch_mails(
    user: str,
    password: str,
    sender: str,
    since: date,
    skip_ids: set[str] | frozenset[str] = frozenset(),
) -> Iterator[Mail]:
    imap = imaplib.IMAP4_SSL("imap.gmail.com")
    try:
        imap.login(user, password)
        imap.select(_all_mail_folder(imap), readonly=True)
        _, data = imap.uid("SEARCH", None, "FROM", f'"{sender}"', "SINCE", imap_date(since))
        for uid in data[0].split():
            _, head = imap.uid("FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (MESSAGE-ID)])")
            header = email.message_from_bytes(head[0][1])
            message_id = (header.get("Message-ID") or f"uid-{uid.decode()}").strip()
            if message_id in skip_ids:
                continue
            _, body = imap.uid("FETCH", uid, "(BODY.PEEK[])")
            msg = email.message_from_bytes(body[0][1])
            attachments = []
            for part in msg.walk():
                name = _decode(part.get_filename())
                if name.lower().endswith(".pdf"):
                    payload = part.get_payload(decode=True)
                    if payload:
                        attachments.append((name, payload))
            yield Mail(message_id=message_id, attachments=attachments)
    finally:
        try:
            imap.logout()
        except Exception:
            pass
