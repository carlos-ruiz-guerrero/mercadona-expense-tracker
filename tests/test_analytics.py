import numpy as np

from mercadona_tracker import analytics, config, storage


def sample():
    return analytics.prepare(storage.load_csv(config.SAMPLE_CSV))


def test_monthly_sums_match_total():
    df = sample()
    m = analytics.monthly(df)
    assert abs(m["total"].sum() - df["total"].sum()) < 0.01
    assert m["tickets"].sum() == len(df)


def test_pct_basico_in_range():
    m = analytics.monthly(sample())
    assert m["pct_basico"].dropna().between(0, 100).all()


def test_yoy_first_year_is_nan_and_finite_after():
    m = analytics.monthly(sample())
    assert m["var_interanual"].iloc[:12].isna().all()
    assert np.isfinite(m["var_interanual"].iloc[12:]).all()


def test_kpis_and_empty():
    k = analytics.kpis(sample())
    assert k["tickets"] > 50 and k["mediana"] <= k["maximo"]
    assert analytics.kpis(sample().iloc[0:0])["tickets"] == 0
    assert analytics.monthly(sample().iloc[0:0]).empty


def test_iva_long_has_expected_types():
    long = analytics.iva_by_month(sample())
    assert set(long["tipo"]) == {"4%", "10%", "21%"}
