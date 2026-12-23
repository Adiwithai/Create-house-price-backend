import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app.main import app  # noqa: E402

SAMPLE = {
    "OverallQual": 7,
    "GrLivArea": 1710,
    "GarageCars": 2,
    "TotalBsmtSF": 856,
    "FullBath": 2,
    "TotRmsAbvGrd": 8,
    "YearBuilt": 2003,
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:  # runs lifespan -> loads model
        yield test_client


@pytest.fixture()
def sample():
    return dict(SAMPLE)
