from mercadona_tracker import storage


def row(sha, fecha="2024-01-04 10:15"):
    r = {c: 0.0 for c in storage.COLUMNS}
    r.update(fecha=fecha, factura="x", tienda="t", total=1.0, consistente=True, archivo="a.pdf", sha256=sha)
    return r


def test_add_rows_dedupes(tmp_path):
    csv = tmp_path / "t.csv"
    assert storage.add_rows(csv, [row("a"), row("a"), row("b")]) == (2, 1)
    assert storage.add_rows(csv, [row("a"), row("c")]) == (1, 1)
    assert len(storage.load_csv(csv)) == 3


def test_state_roundtrip(tmp_path):
    p = tmp_path / "s.json"
    assert storage.load_state(p) == set()
    storage.save_state(p, {"<1@x>", "<2@x>"})
    assert storage.load_state(p) == {"<1@x>", "<2@x>"}
