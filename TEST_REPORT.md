# Test Execution Report — House Price Prediction Backend

Date: 2026-12-23
Environment: Python 3.12.3, FastAPI 0.168.4, Pydantic 2.14.4,
scikit-learn 1.6.1 (matches model training version), pytest 9.2.0

## Automated tests: 17 passed, 0 failed

Command: `python -m pytest tests -v`

```
tests/test_api.py::test_root_welcome PASSED
tests/test_api.py::test_health_model_loaded PASSED
tests/test_api.py::test_predict_valid_sample PASSED
tests/test_api.py::test_predict_varies_with_input PASSED
tests/test_api.py::test_predict_missing_field PASSED
tests/test_api.py::test_predict_invalid_type PASSED
tests/test_api.py::test_predict_out_of_range PASSED
tests/test_api.py::test_predict_negative_area PASSED
tests/test_api.py::test_predict_extra_field_rejected PASSED
tests/test_api.py::test_predict_empty_body PASSED
tests/test_api.py::test_docs_and_openapi PASSED
tests/test_api.py::test_not_found_error_shape PASSED
tests/test_api.py::test_cors_preflight_from_frontend PASSED
tests/test_predictor.py::test_model_file_exists PASSED
tests/test_predictor.py::test_predictor_loads_and_predicts PASSED
tests/test_predictor.py::test_feature_order_matches_metadata PASSED
tests/test_predictor.py::test_missing_model_file_fails_gracefully PASSED
======================== 17 passed, 1 warning in 0.74s =========================
```

Coverage by requirement: endpoint tests ✓, valid input ✓, invalid input
(missing/type/range/negative/extra/empty) ✓, model loading ✓, prediction
(sample = $201,466.72, larger house > smaller house) ✓, error handling
(consistent `{success, error}` shape, 404/422) ✓, CORS preflight ✓,
Swagger/ReDoc/OpenAPI ✓.

The 1 warning is a Starlette deprecation notice about the test client
library; it does not affect the API.

## Live server smoke test (uvicorn)

`uvicorn app.main:app --host 127.0.0.1 --port 8123`, then:

- `GET /` → welcome JSON ✓
- `GET /health` → `{"success":true,"status":"ok","model_loaded":true,
  "model_type":"LinearRegression", ... "scikit_learn_version":"1.6.1",
  "model_scikit_learn_version":"1.6.1"}` ✓
- `POST /predict` (guideline sample) →
  `{"success":true,"predicted_price":201466.72,"currency":"USD"}` ✓
- `POST /predict` (invalid: OverallQual=99, missing fields) → HTTP 422
  with per-field validation details ✓
- `GET /docs` → HTTP 200 ✓

## Model integrity

- Model was **not retrained**; `models/house_price_model.joblib` is a
  byte-identical copy of the ML project's model
  (SHA256 `3d5785d57d4d59aaa062b748c455cc2c30960e320433b6d4bc71414cb47e4f99`).
- Feature order and preprocessing unchanged; no hardcoded predictions —
  every price comes from the loaded model.
- Original ML project files were not modified.
