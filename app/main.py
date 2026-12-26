"""House Price Prediction API (FastAPI).

Endpoints:
  GET  /        welcome message
  GET  /health  API + model status
  POST /predict house price prediction from 7 features
  GET  /docs    Swagger UI
  GET  /redoc   ReDoc
"""
import logging
from contextlib import asynccontextmanager

import sklearn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
import time as _time, uuid as _uuid, logging as _logging
_req_logger = _logging.getLogger("requests")
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import settings
from app.automation import record_event, router as automation_router
from app.events import emit_prediction_event
from app.predictor import FEATURES, HousePricePredictor, ModelNotLoadedError
from app.schemas import (
    ErrorResponse,
    HealthResponse,
    HouseFeatures,
    PredictionResponse,
    RootResponse,
)

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

predictor = HousePricePredictor(settings.model_path, settings.metadata_path)


@asynccontextmanager
async def lifespan(app: FastAPI):
    predictor.load()  # failure is reported via /health, API still starts
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Predicts house sale prices (USD) from 7 house features using a "
        "trained scikit-learn model (5-fold CV RMSLE 0.1565). "
        "Send exactly the 7 fields shown in the /predict schema."
    ),
    lifespan=lifespan,
)

@app.middleware("http")
async def request_id_middleware(request, call_next):
    rid = request.headers.get("X-Request-Id") or str(_uuid.uuid4())
    start = _time.time()
    response = await call_next(request)
    response.headers["X-Request-Id"] = rid
    _req_logger.info("%s %s %s %.0fms rid=%s", request.method, request.url.path,
                     response.status_code, (_time.time()-start)*1000, rid)
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r'https://[a-z0-9-]+\.vercel\.app',
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


def error_response(status_code: int, code: str, message: str, details=None) -> JSONResponse:
    body = ErrorResponse(error={"code": code, "message": message, "details": details})
    return JSONResponse(status_code=status_code, content=body.model_dump())


app.include_router(automation_router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [
        {"field": ".".join(str(p) for p in err["loc"] if p != "body"),
         "message": err["msg"]}
        for err in exc.errors()
    ]
    return error_response(422, "validation_error",
                          "Invalid input. Please check the highlighted fields.",
                          details)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "http_error")
    return error_response(exc.status_code, code, str(exc.detail))


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error")
    return error_response(500, "internal_error",
                          "Something went wrong on the server. Please try again later.")


@app.get("/", response_model=RootResponse, tags=["General"],
         summary="API welcome message")
async def root():
    return RootResponse(
        message="Welcome to the House Price Prediction API. "
                "POST 7 house features to /predict to get a price estimate.",
        version=settings.app_version,
    )


@app.get("/health", response_model=HealthResponse, tags=["General"],
         summary="API and model status")
async def health():
    loaded = predictor.is_loaded
    return HealthResponse(
        success=loaded,
        status="ok" if loaded else "degraded",
        model_loaded=loaded,
        model_type=predictor.model_type,
        features=FEATURES,
        scikit_learn_version=sklearn.__version__,
        model_scikit_learn_version=predictor.metadata.get("scikit_learn_version"),
        environment=settings.environment,
    )


@app.post("/predict", response_model=PredictionResponse, tags=["Prediction"],
          summary="Predict house price",
          responses={422: {"model": ErrorResponse, "description": "Invalid input"},
                     503: {"model": ErrorResponse, "description": "Model not loaded"}})
async def predict(house: HouseFeatures):
    try:
        price = predictor.predict(house.model_dump())
    except ModelNotLoadedError as exc:
        return error_response(503, "model_not_loaded", str(exc))
    except Exception:
        logger.exception("Prediction failed")
        return error_response(500, "prediction_error",
                              "Prediction failed. Please try again later.")
    emit_prediction_event(house.model_dump(), price)
    try:
        import uuid as _uuid
        from datetime import datetime as _dt, timezone as _tz
        record_event({"event_id": str(_uuid.uuid4()), "event_type": "prediction.completed",
                      "occurred_at": _dt.now(_tz.utc).isoformat(),
                      "features": house.model_dump(), "predicted_price": price,
                      "currency": "USD",
                      "price_per_sq_ft": round(price / house.GrLivArea, 2) if house.GrLivArea else None})
    except Exception:
        logger.exception("Local event store failed")
    return PredictionResponse(success=True, predicted_price=price, currency="USD")


@app.get("/ready", tags=["General"], summary="Readiness: model loaded")
def ready():
    if not predictor.is_loaded:
        return JSONResponse(status_code=503, content={
            "success": False, "ready": False,
            "error": {"code": "model_not_loaded",
                      "message": "Model is not loaded", "details": None}})
    return {"success": True, "ready": True, "model_loaded": True}
