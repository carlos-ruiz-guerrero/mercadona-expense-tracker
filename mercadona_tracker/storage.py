"""Persistencia local: CSV de tickets y estado de correos ya procesados."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .config import RATES

COLUMNS = [
    "fecha", "factura", "tienda", "total",
    *[f"{kind}_{rate}" for rate in (*RATES, "otros") for kind in ("base", "cuota")],
    "consistente", "archivo", "sha256",
]


def load_csv(path: Path) -> pd.DataFrame:
    path = Path(path)
    if not path.exists():
        return pd.DataFrame(columns=COLUMNS)
    return pd.read_csv(path, dtype={"factura": str, "sha256": str})


def save_csv(df: pd.DataFrame, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def add_rows(path: Path, rows: list[dict]) -> tuple[int, int]:
    """Añade filas nuevas sin duplicar (clave: sha256 del PDF). Devuelve (nuevas, duplicadas)."""
    df = load_csv(path)
    known = set(df["sha256"].dropna())
    new: list[dict] = []
    for row in rows:
        if row["sha256"] in known:
            continue
        known.add(row["sha256"])
        new.append(row)
    if new:
        new_df = pd.DataFrame(new).reindex(columns=COLUMNS)
        df = new_df if df.empty else pd.concat([df, new_df], ignore_index=True)
        df = df.sort_values("fecha").reset_index(drop=True)
        save_csv(df, path)
    return len(new), len(rows) - len(new)


def load_state(path: Path) -> set[str]:
    path = Path(path)
    if not path.exists():
        return set()
    return set(json.loads(path.read_text(encoding="utf-8")))


def save_state(path: Path, ids: set[str]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sorted(ids), indent=0), encoding="utf-8")
