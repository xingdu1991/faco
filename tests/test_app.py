from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("page", [
    "Global Overview", "Frontier Lab Intelligence", "Infrastructure Growth",
    "Compute Forecast", "Training Compute", "Asset Resolution", "About & Methodology",
])
def test_page_smoke(page):
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not app.exception
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
    assert not app.error
