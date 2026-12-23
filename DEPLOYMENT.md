# Deployment Guide — House Price Prediction Backend

Target: **Render** (blueprint in `render.yaml`). The same start command works
on Railway, Fly.io, a VPS, or Docker.

## Production start command

```bash
uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

## Option A — Render Blueprint (recommended)

1. Push this `backend/` folder to a GitHub repository (repo root can be the
   backend folder itself, or set Render's **Root Directory** to `backend`).
2. In Render: **New → Blueprint**, select the repo. Render reads
   `render.yaml` (Python 3.12.3, build `pip install -r requirements.txt`,
   health check `/health`).
3. When prompted, set **`CORS_ORIGINS`** to your frontend URL,
   e.g. `https://house-price.vercel.app` (add more origins comma-separated).
4. Deploy. Verify:
   - `https://<your-service>.onrender.com/health` → `"status": "ok"`, `"model_loaded": true`
   - `https://<your-service>.onrender.com/docs` → Swagger UI
5. Point the frontend at it: `VITE_API_BASE_URL=https://<your-service>.onrender.com`

### Manual Render setup (without blueprint)

- Runtime: Python 3, `PYTHON_VERSION=3.12.3`
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check path: `/health`
- Env vars: `ENVIRONMENT=production`, `CORS_ORIGINS=<frontend URL>`

> Free-tier note: Render free services sleep after inactivity; the first
> request after sleep can take ~30–60s. The frontend should show a loading
> state. Upgrade the plan to avoid cold starts.

## Option B — Docker

```bash
docker build -t house-price-api .
docker run -p 8000:8000 -e CORS_ORIGINS=https://your-frontend.example house-price-api
curl http://127.0.0.1:8000/health
```

## Environment variables

| Variable | Required | Notes |
|---|---|---|
| `PORT` | auto on Render | port to bind |
| `ENVIRONMENT` | set `production` | shown in `/health` |
| `CORS_ORIGINS` | **yes in production** | frontend origin(s), comma-separated. Never leave `*` with credentials. |
| `PYTHON_VERSION` | `3.12.3` | must support pinned `scikit-learn==1.6.1` |

## Critical version pin

The model was trained/saved with **scikit-learn 1.6.1** and fails to load on
newer versions. `requirements.txt` pins it — do not upgrade scikit-learn,
pandas, or numpy without retraining and re-testing the model.

## Post-deploy checklist

- [ ] `/health` returns `status: ok`, `model_loaded: true`,
      `scikit_learn_version == model_scikit_learn_version == 1.6.1`
- [ ] `/predict` with the sample input returns ≈ `201466.72`
- [ ] Frontend origin is in `CORS_ORIGINS` (no CORS errors in browser console)
- [ ] Frontend `VITE_API_BASE_URL` points to the deployed API (https)
- [ ] `/docs` loads for the team
