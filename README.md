# 🛒 Mercadona Expense Tracker

Convierte los **tickets digitales de Mercadona** (PDF adjunto en el correo) en datos analizables:
Gmail (IMAP) → extracción de importe, fecha e **IVA por tipo** → CSV → dashboard **Streamlit**.

> Proyecto personal sin relación con Mercadona. Los datos del repositorio son **sintéticos**.

## Qué hace
- Descarga los PDF por IMAP en **modo solo lectura** (`BODY.PEEK`): no marca ni modifica correos.
- Extrae total, fecha, nº de factura, tienda y base/cuota por tipo de IVA (0, 2, 4, 5, 10, 21 %).
- Valida que `Σ(base + cuota) ≈ total` y marca los tickets que no cuadran.
- Sin duplicados: hash SHA-256 del PDF + registro de correos ya procesados.
- Dashboard: gasto mensual, media móvil, distribución por ticket, gasto por tipo de IVA,
  % en tipos básicos y variación interanual.

> ⚠️ El gasto en tipos de IVA básicos (0/2/4 %) **no es inflación**: depende de lo que compras.
> Medir precios exigiría el detalle por producto.

## Estructura
```
mercadona_tracker/   config, pdf_parser, gmail_fetcher, storage, pipeline, analytics, cli
app/streamlit_app.py dashboard
scripts/             generador de datos sintéticos
data/sample/         CSV sintético (versionado)
data/private/        tus datos reales (IGNORADO por git)
tests/
```

## Inicio rápido (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
streamlit run app/streamlit_app.py      # funciona ya, con datos de ejemplo
pytest
```

## Con tus tickets reales
1. Activa la verificación en dos pasos en Google y crea una **contraseña de aplicación**.
2. `copy .env.example .env` y rellena `GMAIL_USER` y `GMAIL_APP_PASSWORD`.
3. `python -m mercadona_tracker run` (o `import-pdfs RUTA` si ya tienes los PDF).
4. `python -m mercadona_tracker summary` y `streamlit run app/streamlit_app.py`.

## Seguridad y privacidad
- Credenciales solo en `.env` (ignorado). Revoca la contraseña de aplicación si no la usas.
- `data/private/` y `*.pdf` están en `.gitignore`. Antes de cada push revisa `git status`.
- Los tickets reales incluyen tienda y nº de factura: no los publiques.

## Limitaciones / siguientes pasos
- Solo PDFs con texto (sin OCR) y formato actual del ticket.
- Posible mejora: líneas de producto para seguir precios reales.
