"""Request/response schemas for the House Price Prediction API."""
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field


class HouseFeatures(BaseModel):
    """The 7 input features the trained model expects, in training order."""

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "OverallQual": 7,
                "GrLivArea": 1710,
                "GarageCars": 2,
                "TotalBsmtSF": 856,
                "FullBath": 2,
                "TotRmsAbvGrd": 8,
                "YearBuilt": 2003,
            }
        },
    )

    OverallQual: int = Field(..., ge=1, le=10,
                             description="Overall material and finish quality (1-10)")
    GrLivArea: int = Field(..., gt=0, le=10000,
                           description="Above-ground living area in square feet")
    GarageCars: int = Field(..., ge=0, le=5,
                            description="Garage capacity in number of cars")
    TotalBsmtSF: int = Field(..., ge=0, le=10000,
                             description="Total basement area in square feet")
    FullBath: int = Field(..., ge=0, le=5,
                          description="Full bathrooms above ground")
    TotRmsAbvGrd: int = Field(..., ge=1, le=20,
                              description="Total rooms above ground (excluding bathrooms)")
    YearBuilt: int = Field(..., ge=1800, le=2030,
                           description="Year the house was originally built")


class PredictionResponse(BaseModel):
    success: bool = True
    predicted_price: float = Field(..., description="Predicted sale price")
    currency: str = "USD"


class RootResponse(BaseModel):
    success: bool = True
    message: str
    version: str
    docs: str = "/docs"
    health: str = "/health"
    predict: str = "/predict"


class HealthResponse(BaseModel):
    success: bool
    status: str = Field(..., description="'ok' when the model is loaded, else 'degraded'")
    model_loaded: bool
    model_type: Optional[str] = None
    features: list[str] = []
    scikit_learn_version: Optional[str] = None
    model_scikit_learn_version: Optional[str] = None
    environment: str


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Optional[Any] = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
