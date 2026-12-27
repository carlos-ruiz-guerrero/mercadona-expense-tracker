import pytest

from mercadona_tracker.pdf_parser import ParseError, parse_amount, parse_text

TICKET = """MERCADONA, S.A. A-00000000
C/ EJEMPLO 1, 00000 CIUDAD
TELÉFONO: 900000000
04/01/2024 10:15 OP: 123456
FACTURA SIMPLIFICADA: 1234-123-123456
Descripción P. Unit Importe
TOTAL (€) 21,80
TARJETA BANCARIA
IVA BASE IMPONIBLE (€) CUOTA (€)
4% 5,77 0,23
10% 12,09 1,21
21% 2,07 0,43
TOTAL 19,93 1,87
TARJ. BANCARIA: **** **** **** 0000
AUT: 000000
"""


def test_parse_amount():
    assert parse_amount("1.234,56") == 1234.56
    assert parse_amount("0,05") == 0.05


def test_parse_ticket():
    t = parse_text(TICKET)
    assert t.total == 21.80
    assert t.fecha.strftime("%Y-%m-%d %H:%M") == "2024-01-04 10:15"
    assert t.factura == "1234-123-123456"
    assert t.tienda == "C/ EJEMPLO 1, 00000 CIUDAD"
    assert t.iva == {4: (5.77, 0.23), 10: (12.09, 1.21), 21: (2.07, 0.43)}
    assert t.consistent


def test_row_has_wide_iva_columns():
    row = parse_text(TICKET).to_row()
    assert row["base_10"] == 12.09 and row["cuota_21"] == 0.43
    assert row["base_0"] == 0.0 and row["base_otros"] == 0.0


def test_inconsistent_iva_is_flagged():
    t = parse_text(TICKET.replace("TOTAL (€) 21,80", "TOTAL (€) 25,00"))
    assert not t.consistent


def test_unknown_rate_goes_to_otros():
    t = parse_text(TICKET.replace("21% 2,07 0,43", "7% 2,07 0,43"))
    assert t.to_row()["base_otros"] == 2.07


def test_missing_total_raises():
    with pytest.raises(ParseError):
        parse_text("04/01/2024 10:15 nada")
