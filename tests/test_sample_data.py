import pandas as pd

from mercadona_tracker import config


def test_sample_is_consistent_and_synthetic():
    df = pd.read_csv(config.SAMPLE_CSV, dtype=str)
    num = df[[c for c in df.columns if c.startswith(("base_", "cuota_"))]].astype(float)
    gross = num.sum(axis=1)
    assert (gross - df["total"].astype(float)).abs().max() < 0.011
    assert df["factura"].str.startswith("9999-").all()
    assert df["tienda"].str.contains("EJEMPLO|DEMO|MUESTRA").all()
