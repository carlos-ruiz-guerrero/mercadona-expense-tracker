"""Genera datos SINTÉTICOS (ficticios) para el dashboard de ejemplo.

Uso:  python scripts/generate_sample_data.py
Salida: data/sample/tickets_sample.csv
Los importes se calculan en céntimos enteros para que base + cuota == bruto exacto.
"""
from __future__ import annotations

import hashlib
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mercadona_tracker.storage import COLUMNS  # noqa: E402

RATES_USED = (4, 10, 21)
STORES = [
    "C/ EJEMPLO 1, 00001 CIUDAD UNO",
    "AV. DEMO 22, 00002 CIUDAD DOS",
    "PZA. MUESTRA 3, 00003 CIUDAD TRES",
]


def build(seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows, counter = [], 0
    for idx, month in enumerate(pd.date_range("2024-01-01", "2026-06-01", freq="MS")):
        drift = 1.003 ** idx  # subida suave de precios
        for _ in range(int(rng.integers(3, 8))):
            counter += 1
            when = datetime(month.year, month.month, int(rng.integers(1, 29)),
                            int(rng.integers(9, 21)), int(rng.integers(0, 60)))
            cents = max(300, int(rng.lognormal(np.log(1450), 0.8) * drift))
            shares = rng.dirichlet([3.0, 2.0, 4.0])
            g4, g10 = int(cents * shares[0]), int(cents * shares[1])
            gross = {4: g4, 10: g10, 21: cents - g4 - g10}
            row = {c: 0.0 for c in COLUMNS}
            for rate, g in gross.items():
                base = round(g / (1 + rate / 100))
                row[f"base_{rate}"], row[f"cuota_{rate}"] = base / 100, (g - base) / 100
            row.update(
                fecha=when.strftime("%Y-%m-%d %H:%M"),
                factura=f"9999-001-{counter:06d}",
                tienda=STORES[counter % len(STORES)],
                total=cents / 100,
                consistente=True,
                archivo=f"sample_{counter:04d}.pdf",
                sha256=hashlib.sha256(f"sample-{counter}".encode()).hexdigest(),
            )
            rows.append(row)
    return pd.DataFrame(rows, columns=COLUMNS).sort_values("fecha")


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "sample" / "tickets_sample.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    df = build()
    df.to_csv(out, index=False)
    print(f"{len(df)} tickets sintéticos -> {out}")
