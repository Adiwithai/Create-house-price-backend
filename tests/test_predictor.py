"""Model loading / predictor unit tests."""
import pathlib

import pytest

from app.config import settings
from app.predictor import FEATURES, HousePricePredictor, ModelNotLoadedError

SAMPLE = {
    "OverallQual": 7, "GrLivArea": 1710, "GarageCars": 2, "TotalBsmtSF": 856,
    "FullBath": 2, "TotRmsAbvGrd": 8, "YearBuilt": 2003,
}


def test_model_file_exists():
    assert settings.model_path.exists()
    assert settings.metadata_path.exists()


def test_predictor_loads_and_predicts():
    predictor = HousePricePredictor(settings.model_path, settings.metadata_path)
    assert predictor.load() is True
    assert predictor.is_loaded
    price = predictor.predict(SAMPLE)
    assert abs(price - 201466.72) < 1.0


def test_feature_order_matches_metadata():
    predictor = HousePricePredictor(settings.model_path, settings.metadata_path)
    predictor.load()
    assert predictor.metadata["features"] == FEATURES
    assert predictor.metadata["scikit_learn_version"] == "1.6.1"


def test_missing_model_file_fails_gracefully():
    predictor = HousePricePredictor(pathlib.Path("models/does_not_exist.joblib"))
    assert predictor.load() is False
    assert predictor.is_loaded is False
    with pytest.raises(ModelNotLoadedError):
        predictor.predict(SAMPLE)
