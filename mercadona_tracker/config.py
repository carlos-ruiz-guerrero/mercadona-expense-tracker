"""Configuración leída de variables de entorno / archivo .env (nunca del código)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _bool(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "si", "sí"}


def _path(value: str) -> Path:
    p = Path(value)
    return p if p.is_absolute() else ROOT / p


GMAIL_USER = os.getenv("GMAIL_USER", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
MERCADONA_SENDER = os.getenv("MERCADONA_SENDER", "ticket_digital@mail.mercadona.com")
SEARCH_SINCE = os.getenv("SEARCH_SINCE", "2024-01-01")
DATA_DIR = _path(os.getenv("DATA_DIR", "data/private"))
USE_SAMPLE_DATA = _bool(os.getenv("USE_SAMPLE_DATA", "false"))

SAMPLE_CSV = ROOT / "data" / "sample" / "tickets_sample.csv"

# Tipos de IVA que se guardan en columnas propias (el resto va a "otros").
RATES = (0, 2, 4, 5, 10, 21)
# Tipos considerados "cesta básica". OJO: gasto en tipos básicos != inflación.
BASIC_RATES = (0, 2, 4)
