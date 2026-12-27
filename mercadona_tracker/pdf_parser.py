"""Parser de tickets digitales de Mercadona (PDF con texto, no escaneados)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import BinaryIO

from .config import RATES


class ParseError(ValueError):
    """El PDF no tiene el formato esperado de un ticket."""


AMOUNT = r"(\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2})"
_TOTAL = re.compile(rf"TOTAL\s*\(€\)\s*{AMOUNT}")
_DATE = re.compile(r"(\d{2}/\d{2}/\d{4})\s+(\d{2}:\d{2})")
_INVOICE = re.compile(r"FACTURA\s+SIMPLIFICADA:\s*([\d\-]+)")
_STORE = re.compile(r"A-\d{8}\s*(.*?)\s*TEL[ÉE]FONO", re.S)
_IVA_START = re.compile(r"IVA\s+BASE\s+IMPONIBLE\s*\(€\)\s*CUOTA\s*\(€\)")
_IVA_END = re.compile(r"TARJ|AUT:|SE\s+ADMITEN")
_IVA_ROW = re.compile(rf"(\d{{1,2}})%\s+{AMOUNT}\s+{AMOUNT}")


def parse_amount(text: str) -> float:
    """'1.234,56' -> 1234.56"""
    return float(text.replace(".", "").replace(",", "."))


@dataclass
class Ticket:
    fecha: datetime
    total: float
    factura: str = ""
    tienda: str = ""
    iva: dict[int, tuple[float, float]] = field(default_factory=dict)  # tipo -> (base, cuota)

    @property
    def consistent(self) -> bool:
        """base + cuota de todas las franjas debe cuadrar con el total (±0,05 €)."""
        if not self.iva:
            return False
        gross = sum(base + cuota for base, cuota in self.iva.values())
        return abs(gross - self.total) <= 0.05

    def to_row(self) -> dict:
        row: dict = {
            "fecha": self.fecha.strftime("%Y-%m-%d %H:%M"),
            "factura": self.factura,
            "tienda": self.tienda,
            "total": round(self.total, 2),
        }
        for rate in RATES:
            base, cuota = self.iva.get(rate, (0.0, 0.0))
            row[f"base_{rate}"] = round(base, 2)
            row[f"cuota_{rate}"] = round(cuota, 2)
        others = [v for r, v in self.iva.items() if r not in RATES]
        row["base_otros"] = round(sum(b for b, _ in others), 2)
        row["cuota_otros"] = round(sum(c for _, c in others), 2)
        row["consistente"] = self.consistent
        return row


def parse_text(text: str) -> Ticket:
    total = _TOTAL.search(text)
    if not total:
        raise ParseError("No se encontró la línea 'TOTAL (€)'")
    date = _DATE.search(text)
    if not date:
        raise ParseError("No se encontró la fecha y hora")
    fecha = datetime.strptime(f"{date.group(1)} {date.group(2)}", "%d/%m/%Y %H:%M")

    invoice = _INVOICE.search(text)
    store = _STORE.search(text)

    iva: dict[int, tuple[float, float]] = {}
    start = _IVA_START.search(text)
    if start:
        tail = text[start.end():]
        end = _IVA_END.search(tail)
        section = tail[: end.start()] if end else tail
        for rate, base, cuota in _IVA_ROW.findall(section):
            old_b, old_c = iva.get(int(rate), (0.0, 0.0))
            iva[int(rate)] = (old_b + parse_amount(base), old_c + parse_amount(cuota))

    return Ticket(
        fecha=fecha,
        total=parse_amount(total.group(1)),
        factura=invoice.group(1) if invoice else "",
        tienda=" ".join(store.group(1).split()) if store else "",
        iva=iva,
    )


def extract_text(source: str | BinaryIO) -> str:
    import pdfplumber

    with pdfplumber.open(source) as pdf:
        return "\n".join((page.extract_text() or "") for page in pdf.pages)


def parse_pdf(source: str | BinaryIO) -> Ticket:
    return parse_text(extract_text(source))
