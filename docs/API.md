# API Documentation — House Price Prediction

Base URL (local): `http://127.0.0.1:8000`
Interactive docs: Swagger UI at `/docs`, ReDoc at `/redoc`,
OpenAPI JSON at `/openapi.json`.

## GET /
Welcome message with links to docs/health/predict.

```json
{ "success": true, "message": "Welcome to the House Price Prediction API. ...",
  "version": "1.0.0", "docs": "/docs", "health": "/health", "predict": "/predict" }
```

## GET /health
API and model status. `status` is `ok` when the model is loaded,
`degraded` otherwise (predictions then return HTTP 503).

```json
{ "success": true, "status": "ok", "model_loaded": true,
  "model_type": "LinearRegression",
  "features": ["OverallQual","GrLivArea","GarageCars","TotalBsmtSF","FullBath","TotRmsAbvGrd","YearBuilt"],
  "scikit_learn_version": "1.6.1", "model_scikit_learn_version": "1.6.1",
  "environment": "development" }
```

## POST /predict
Predict a house price from exactly 7 features.

| Field | Type | Range | Meaning |
|---|---|---|---|
| OverallQual | int | 1-10 | Overall material/finish quality |
| GrLivArea | int | 1-10000 | Above-ground living area (sq ft) |
| GarageCars | int | 0-5 | Garage capacity (cars) |
| TotalBsmtSF | int | 0-10000 | Total basement area (sq ft) |
| FullBath | int | 0-5 | Full bathrooms above ground |
| TotRmsAbvGrd | int | 1-20 | Total rooms above ground |
| YearBuilt | int | 1800-2030 | Year originally built |

Request:
```json
{ "OverallQual": 7, "GrLivArea": 1710, "GarageCars": 2, "TotalBsmtSF": 856,
  "FullBath": 2, "TotRmsAbvGrd": 8, "YearBuilt": 2003 }
```

Response `200`:
```json
{ "success": true, "predicted_price": 201466.72, "currency": "USD" }
```

Errors use one consistent shape:
```json
{ "success": false,
  "error": { "code": "validation_error", "message": "...",
             "details": [{ "field": "OverallQual", "message": "..." }] } }
```

| HTTP | code | When |
|---|---|---|
| 422 | validation_error | missing/invalid/out-of-range/extra field |
| 404 | not_found | unknown endpoint |
| 405 | method_not_allowed | wrong HTTP method |
| 503 | model_not_loaded | model failed to load (see /health) |
| 500 | prediction_error / internal_error | unexpected server error |
