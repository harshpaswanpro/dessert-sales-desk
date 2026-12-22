from pathlib import Path

import pandas as pd
import pytest

from dessertdesk.__main__ import settings

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def root():
    return ROOT


@pytest.fixture
def cfg():
    return settings(ROOT)


@pytest.fixture
def make_leads():
    """Leads on one street, given as (kind, km east of the kitchen)."""

    def build(places):
        same = {"type": "node", "lat": 17.4, "area": "Centre"}
        return pd.DataFrame([{**same, "id": i, "name": f"Place {i}", "kind": k, "lon": 78.4 + e / 106.2} for i, (k, e) in enumerate(places)])

    return build