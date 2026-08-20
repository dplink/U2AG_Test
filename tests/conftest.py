import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import pytest

@pytest.fixture
def seed():
    return 20260818