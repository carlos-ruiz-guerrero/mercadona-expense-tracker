from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py"


def test_app_renders_with_sample_data():
    at = AppTest.from_file(str(APP), default_timeout=90).run()
    assert not at.exception
    assert len(at.tabs) == 3
