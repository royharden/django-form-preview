import json
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "product_row.json"
SENTINEL = "SENTINEL_OSI44_LEAK"


@pytest.fixture
def product_row() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))
