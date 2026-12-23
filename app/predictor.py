"""Loads the trained 7-feature model once and serves predictions.

The saved pipeline already contains median imputation, standard scaling and
the log-target inverse transform, so predict() returns US dollars directly.
Feature order and preprocessing are exactly as trained - do not change.
"""
import json
import logging
import math
from pathlib import Path

import joblib
import pandas as pd
import sklearn

logger = logging.getLogger(__name__)

# Training-time feature order (guideline data contract). Do not reorder.
FEATURES = [
    "OverallQual",
    "GrLivArea",
    "GarageCars",
    "TotalBsmtSF",
    "FullBath",
    "TotRmsAbvGrd",
    "YearBuilt",
]


class ModelNotLoadedError(RuntimeError):
    """Raised when a prediction is requested before the model is loaded."""


class HousePricePredictor:
    def __init__(self, model_path: Path, metadata_path: Path | None = None):
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path) if metadata_path else None
        self.model = None
        self.metadata: dict = {}
        self.load_error: str | None = None

    def load(self) -> bool:
        """Load model + metadata. Returns True on success."""
        try:
            if self.metadata_path and self.metadata_path.exists():
                self.metadata = json.loads(self.metadata_path.read_text())
                meta_features = self.metadata.get("features")
                if meta_features and meta_features != FEATURES:
                    raise ValueError(
                        f"Metadata feature order {meta_features} does not match "
                        f"the API contract {FEATURES}"
                    )
                trained_version = self.metadata.get("scikit_learn_version")
                if trained_version and trained_version != sklearn.__version__:
                    logger.warning(
                        "scikit-learn version mismatch: model trained with %s, "
                        "runtime is %s. Pin scikit-learn==%s in requirements.",
                        trained_version, sklearn.__version__, trained_version,
                    )
            if not self.model_path.exists():
                raise FileNotFoundError(f"Model file not found: {self.model_path}")
            self.model = joblib.load(self.model_path)
            self.load_error = None
            logger.info("Model loaded from %s", self.model_path)
            return True
        except Exception as exc:  # keep API up so /health can report the problem
            self.model = None
            self.load_error = f"{type(exc).__name__}: {exc}"
            logger.exception("Failed to load model")
            return False

    @property
    def is_loaded(self) -> bool:
        return self.model is not None

    @property
    def model_type(self) -> str | None:
        return self.metadata.get("best_api_model")

    def predict(self, features: dict) -> float:
        """Predict price in USD from a dict with the 7 contract features."""
        if not self.is_loaded:
            raise ModelNotLoadedError(
                "Model is not loaded. Check /health and the server logs."
            )
        row = pd.DataFrame([{name: features[name] for name in FEATURES}])[FEATURES]
        price = float(self.model.predict(row)[0])
        if not math.isfinite(price) or price <= 0:
            raise ValueError(f"Model returned an invalid price: {price}")
        return round(price, 2)
