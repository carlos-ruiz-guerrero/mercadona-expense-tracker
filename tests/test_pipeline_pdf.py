import pytest

from mercadona_tracker import pipeline, storage
from tests.test_pdf_parser import TICKET

canvas = pytest.importorskip("reportlab.pdfgen.canvas")


def make_pdf(path, text):
    c = canvas.Canvas(str(path))
    y = 800
    for line in text.splitlines():
        c.drawString(40, y, line)
        y -= 14
    c.save()


def test_import_pdfs_end_to_end_and_idempotent(tmp_path):
    pdfs = tmp_path / "pdfs"
    pdfs.mkdir()
    make_pdf(pdfs / "t1.pdf", TICKET)
    make_pdf(pdfs / "t2.pdf", TICKET.replace("21,80", "21,80 ").replace("123456\n", "123457\n", 1))
    data = tmp_path / "data"
    first = pipeline.import_pdfs(pdfs, data)
    assert first.nuevos >= 1 and first.errores == 0
    second = pipeline.import_pdfs(pdfs, data)
    assert second.nuevos == 0
    df = storage.load_csv(data / "tickets.csv")
    assert df["total"].iloc[0] == 21.80 and bool(df["consistente"].iloc[0])


def test_bad_pdf_counts_as_error(tmp_path):
    pdfs = tmp_path / "p"
    pdfs.mkdir()
    (pdfs / "mal.pdf").write_bytes(b"no soy un pdf")
    assert pipeline.import_pdfs(pdfs, tmp_path / "d").errores == 1
