"""Dashboard Streamlit.  Ejecutar:  streamlit run app/streamlit_app.py"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from mercadona_tracker import analytics, config, storage  # noqa: E402

st.set_page_config(page_title="Mercadona Expense Tracker", page_icon="🛒", layout="wide")


def eur(x: float) -> str:
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def pick_source() -> tuple[Path, bool]:
    real = config.DATA_DIR / "tickets.csv"
    if config.USE_SAMPLE_DATA or not real.exists():
        return config.SAMPLE_CSV, True
    return real, False


@st.cache_data
def load(path: str, mtime: float) -> pd.DataFrame:
    return analytics.prepare(storage.load_csv(Path(path)))


path, is_sample = pick_source()
df = load(str(path), path.stat().st_mtime)

st.title("🛒 Mercadona Expense Tracker")
if is_sample:
    st.info("Mostrando **datos sintéticos de ejemplo**. Con tus tickets reales en "
            "`data/private/tickets.csv` el dashboard los usará automáticamente.")
if df.empty:
    st.warning("No hay tickets todavía.")
    st.stop()

lo, hi = df["fecha"].min().date(), df["fecha"].max().date()
picked = st.sidebar.date_input("Periodo", (lo, hi), min_value=lo, max_value=hi)
if isinstance(picked, (tuple, list)) and len(picked) == 2:
    lo, hi = picked
mask = (df["fecha"].dt.date >= lo) & (df["fecha"].dt.date <= hi)
view = df[mask]
if view.empty:
    st.warning("Sin tickets en ese periodo.")
    st.stop()

k = analytics.kpis(view)
m = analytics.monthly(view)

tab1, tab2, tab3 = st.tabs(["Resumen", "IVA y cesta básica", "Tickets"])

with tab1:
    c = st.columns(4)
    c[0].metric("Gasto total", eur(k["total"]))
    c[1].metric("Nº de tickets", k["tickets"])
    c[2].metric("Ticket medio", eur(k["medio"]))
    c[3].metric("Mediana", eur(k["mediana"]))
    fig = px.bar(m, x="mes", y="total", labels={"mes": "", "total": "€ / mes"}, title="Gasto mensual")
    fig.add_trace(go.Scatter(x=m["mes"], y=m["media_movil_3m"], name="Media móvil 3m", mode="lines"))
    st.plotly_chart(fig)
    st.plotly_chart(px.histogram(view, x="total", nbins=30,
                                 labels={"total": "Importe del ticket (€)"},
                                 title="Distribución del importe por ticket"))

with tab2:
    st.plotly_chart(px.bar(analytics.iva_by_month(view), x="mes", y="gasto", color="tipo",
                           labels={"mes": "", "gasto": "€ (IVA incl.)", "tipo": "IVA"},
                           title="Gasto por tipo de IVA"))
    st.plotly_chart(px.line(m, x="mes", y="pct_basico", markers=True,
                            labels={"mes": "", "pct_basico": "% del gasto"},
                            title=f"% del gasto en tipos básicos {config.BASIC_RATES}"))
    yoy = m.dropna(subset=["var_interanual"])[["mes", "total", "var_interanual"]]
    st.subheader("Variación interanual del gasto mensual")
    st.dataframe(yoy.assign(mes=yoy["mes"].dt.strftime("%Y-%m")), hide_index=True)
    st.caption("⚠️ El gasto en tipos básicos NO es inflación: cambia con lo que compras. "
               "Para medir precios haría falta el detalle por producto.")

with tab3:
    st.dataframe(view[["fecha", "tienda", "total", "gasto_basico", "iva_total"]]
                 .sort_values("fecha", ascending=False), hide_index=True)
