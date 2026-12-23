# House Price Prediction — Backend (FastAPI)

Production-ready FastAPI backend serving the trained 7-feature house price
model (`models/house_price_model.joblib`). This is the foundation for the
public House Price Prediction website; any frontend (React/Vite/Next.js)
can call it over JSON.

> Model: Linear Regression pipeline (median impute → standardize → linear,
> log1p target), 5-fold CV RMSLE 0.1565, MAE $19,841, R² 0.872.
> The Kaggle full-feature ensemble is **not** used here.
> Do not retrain or change the feature order/preprocessing in this repo.

## Project structure

```
backend/
├── app/
│   ├── main.py        # FastAPI app, endpoints, CORS, error handlers
│   ├── schemas.py     # Pydantic request/response schemas + validation
│   ├── predictor.py   # model loading + prediction (feature order lives here)
│   └── config.py      # environment-based settings
├── models/
│   ├── house_price_model.joblib   # trained model (scikit-learn 1.6.1)
│   └── model_metadata.json        # features, versions, CV metrics
├── tests/             # pytest suite (17 tests)
├── docs/API.md        # API documentation
├── requirements.txt       # production dependencies (pinned)
├── requirements-dev.txt   # + pytest/httpx for tests
├── .env.example
├── render.yaml        # Render deployment blueprint
├── Procfile           # production start command
├── Dockerfile
├── DEPLOYMENT.md
└── TEST_REPORT.md
```

## Setup (local)

Python **3.12** recommended. Versions are pinned — especially
`scikit-learn==1.6.1`, the version the model was trained with; newer
versions fail to load it.

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # optional, defaults work locally
uvicorn app.main:app --reload --port 8000
```

Then open:
- http://127.0.0.1:8000/ — welcome message
- http://127.0.0.1:8000/health — API + model status
- http://127.0.0.1:8000/docs — Swagger UI
- http://127.0.0.1:8000/redoc — ReDoc

## API

### `POST /predict`

Request (exactly these 7 fields):

```json
{
  "OverallQual": 7,
  "GrLivArea": 1710,
  "GarageCars": 2,
  "TotalBsmtSF": 856,
  "FullBath": 2,
  "TotRmsAbvGrd": 8,
  "YearBuilt": 2003
}
```

Response:

```json
{ "success": true, "predicted_price": 201466.72, "currency": "USD" }
```

Validation: `OverallQual` 1–10, `GrLivArea` 1–10000, `GarageCars` 0–5,
`TotalBsmtSF` 0–10000, `FullBath` 0–5, `TotRmsAbvGrd` 1–20,
`YearBuilt` 1800–2030. Missing/invalid/extra fields return HTTP 422:

```json
{
  "success": false,
  "error": {
    "code": "validation_error",
    "message": "Invalid input. Please check the highlighted fields.",
    "details": [{ "field": "OverallQual", "message": "Input should be less than or equal to 10" }]
  }
}
```

### Frontend integration (React example)

```js
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export async function predictPrice(house) {
  const res = await fetch(`${API_BASE_URL}/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(house),
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error?.message ?? "Prediction failed");
  return data.predicted_price; // USD
}
```

CORS allows `http://localhost:3000` and `http://localhost:5173` by default.
In production set `CORS_ORIGINS=https://your-frontend-domain` (comma-separated
for multiple origins).

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `ENVIRONMENT` | `development` | `production` when deployed |
| `PORT` | `8000` | port (Render sets this automatically) |
| `CORS_ORIGINS` | localhost:3000, localhost:5173 | allowed frontend origins |
| `MODEL_PATH` | `models/house_price_model.joblib` | model file override |
| `MODEL_METADATA_PATH` | `models/model_metadata.json` | metadata override |

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests -v
```

17 tests: endpoints, valid/invalid prediction, model loading, error shape,
CORS preflight, docs/OpenAPI. See `TEST_REPORT.md` for the latest run.

## Deployment

See `DEPLOYMENT.md` (Render blueprint included in `render.yaml`).
Production start command:

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```
