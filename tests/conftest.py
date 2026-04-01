"""Shared test fixtures for .als editor tests."""

from pathlib import Path

import pytest
from lxml import etree

from src.als_editor.parser import als_read

FIXTURES_DIR = Path(__file__).parent / "fixtures"
REAL_ALS_PATH = FIXTURES_DIR / "real_project.als"


@pytest.fixture
def real_als_tree() -> etree._ElementTree:
    """Load the real Ableton .als project fixture."""
    if not REAL_ALS_PATH.exists():
        pytest.skip("No real .als fixture at tests/fixtures/real_project.als")
    return als_read(REAL_ALS_PATH)
