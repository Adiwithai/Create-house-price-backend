# n8n Automation Layer

Architecture: React (Vercel) → FastAPI (Render) → n8n (automation).
Predictions never depend on n8n: the backend emits events fire-and-forget
(background thread, 5s timeout, 3 attempts, failures only logged).

## Enable event emission (Render env vars)
- `N8N_WEBHOOK_URL` — production webhook URL of workflow 01
  (e.g. `https://<instance>.app.n8n.cloud/webhook/house-price-prediction`)
- `N8N_WEBHOOK_SECRET` — optional shared secret; events are signed with
  HMAC-SHA256 in the `X-Signature: sha256=...` header. Verify it in n8n
  before trusting an event. Never commit these values to GitHub.

## Event payload
`event_id, event_type=prediction.completed, occurred_at, features{7},
predicted_price, currency, price_per_sq_ft, source`

## Workflows (import via n8n → Workflows → Import from File)
1. `01-prediction-event-processing.json` — webhook → validation → Postgres log
2. `02-api-health-monitor.json` — every 15 min health check → alert branch
3. `03-daily-analytics.json` — daily aggregate query → digest

## Database (PostgreSQL, e.g. Neon/Supabase free tier)
```sql
CREATE TABLE prediction_events (
  event_id uuid PRIMARY KEY,
  occurred_at timestamptz NOT NULL,
  features jsonb NOT NULL,
  predicted_price numeric NOT NULL,
  currency text NOT NULL DEFAULT 'USD',
  price_per_sq_ft numeric,
  price_band text
);
```
Store DB credentials only in n8n's credential store. Weekly analytics and
PDF reports build on the same table (schedule + aggregate + report node);
GitHub/deployment notifications use n8n's GitHub trigger or Vercel/Render
webhooks into a fourth workflow once accounts are connected.

## Self-hosted n8n (free, full API included)
Deploy `automation/render-n8n.yaml` as a Render Blueprint (or Web Service
from Docker image `docker.io/n8nio/n8n:latest`), then set `WEBHOOK_URL` to
the service URL. Create the owner account on first visit, then
Settings → n8n API → Create an API key for Muse. Note: Render free tier
sleeps when idle and its disk is ephemeral — workflows/credentials can be
lost on redeploy unless a persistent disk or external Postgres
(`DB_TYPE=postgresdb` + `DB_POSTGRESDB_*`) is configured. For the team
demo this is acceptable; for production use a paid disk or Neon Postgres.
