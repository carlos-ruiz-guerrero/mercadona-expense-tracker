"""Analítica de gasto: KPIs, series mensuales, IVA y cesta básica."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import BASIC_RATES, RATES

_ALL = (*RATES, "otros")
_NUMERIC = ["total", *[f"{k}_{r}" for r in _ALL for k in ("base", "cuota")]]


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Tipos correctos + columnas derivadas (bruto por tipo de IVA, gasto básico)."""
    df = df.copy()
    for col in _NUMERIC:
        df[col] = pd.to_numeric(df.get(col, 0.0), errors="coerce").fillna(0.0)
    df["fecha"] = pd.to_datetime(df["fecha"])
    for r in _ALL:
        df[f"bruto_{r}"] = df[f"base_{r}"] + df[f"cuota_{r}"]
    df["gasto_basico"] = sum(df[f"bruto_{r}"] for r in BASIC_RATES)
    df["iva_total"] = sum(df[f"cuota_{r}"] for r in _ALL)
    return df.sort_values("fecha").reset_index(drop=True)


def kpis(df: pd.DataFrame) -> dict:
    if df.empty:
        return dict(total=0.0, tickets=0, medio=0.0, mediana=0.0, maximo=0.0, pct_basico=0.0, iva=0.0)
    total = float(df["total"].sum())
    return dict(
        total=total,
        tickets=int(len(df)),
        medio=float(df["total"].mean()),
        mediana=float(df["total"].median()),
        maximo=float(df["total"].max()),
        pct_basico=float(df["gasto_basico"].sum() / total * 100) if total else 0.0,
        iva=float(df["iva_total"].sum()),
    )


def monthly(df: pd.DataFrame) -> pd.DataFrame:
    cols = ["mes", "total", "tickets", "gasto_basico", "iva", "ticket_medio",
            "pct_basico", "media_movil_3m", "var_interanual"]
    if df.empty:
        return pd.DataFrame(columns=cols)
    d = df.assign(mes=df["fecha"].dt.to_period("M").dt.to_timestamp())
    g = d.groupby("mes").agg(
        total=("total", "sum"),
        tickets=("total", "size"),
        gasto_basico=("gasto_basico", "sum"),
        iva=("iva_total", "sum"),
    )
    g = g.reindex(pd.date_range(g.index.min(), g.index.max(), freq="MS"), fill_value=0.0)
    g.index.name = "mes"
    g["ticket_medio"] = g["total"] / g["tickets"].replace(0, np.nan)
    g["pct_basico"] = g["gasto_basico"] / g["total"].replace(0, np.nan) * 100
    g["media_movil_3m"] = g["total"].rolling(3, min_periods=1).mean()
    prev = g["total"].shift(12).replace(0, np.nan)
    g["var_interanual"] = ((g["total"] / prev - 1) * 100).replace([np.inf, -np.inf], np.nan)
    return g.reset_index()


def iva_by_month(df: pd.DataFrame) -> pd.DataFrame:
    """Gasto (IVA incluido) por mes y tipo de IVA, en formato largo para graficar."""
    if df.empty:
        return pd.DataFrame(columns=["mes", "tipo", "gasto"])
    d = df.assign(mes=df["fecha"].dt.to_period("M").dt.to_timestamp())
    wide = d.groupby("mes")[[f"bruto_{r}" for r in _ALL]].sum()
    wide.columns = [f"{c.removeprefix('bruto_')}%" if c != "bruto_otros" else "otros" for c in wide.columns]
    wide = wide.loc[:, (wide != 0).any()]
    return wide.reset_index().melt(id_vars="mes", var_name="tipo", value_name="gasto")


def summary_text(df: pd.DataFrame) -> str:
    k = kpis(df)
    if not k["tickets"]:
        return "Sin tickets."
    first, last = df["fecha"].min().date(), df["fecha"].max().date()
    return (
        f"Periodo: {first} -> {last}\n"
        f"Tickets: {k['tickets']}\n"
        f"Gasto total: {k['total']:,.2f} EUR\n"
        f"Ticket medio: {k['medio']:,.2f} EUR (mediana {k['mediana']:,.2f})\n"
        f"IVA soportado: {k['iva']:,.2f} EUR\n"
        f"Gasto en tipos básicos {BASIC_RATES}%: {k['pct_basico']:.1f}% del total\n"
        "Nota: gasto básico != inflación (haría falta precio por producto)."
    )
