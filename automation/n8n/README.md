# House Price n8n Automation Pack

Import each JSON via n8n → Workflows → Import from File, then toggle Active.
Set workflow 03 as the Error Workflow in each other workflow's Settings.

| File | Covers |
|---|---|
| 01 Prediction Event Processing | event processing, intelligent validation, logging (executions), property report text |
| 02 API Health Monitor & Alerts | health monitoring, error detection, retry (3 tries) |
| 03 Error Handler | failure alerting for all workflows |
| 04 Daily & Weekly Analytics | scheduled digests (add Postgres for prediction aggregates) |
| 05 Property Report Generator | HTML report webhook (add an HTML-to-PDF node for PDF output) |
| 06 GitHub & Deployment Notifications | webhook receiver for GitHub/Vercel/Render events |

## Security (production)
1. Workflow 01 webhook → Authentication: Header Auth, header `X-Webhook-Secret`.
2. Backend Render env: `N8N_WEBHOOK_URL=https://manchestermalboro1.app.n8n.cloud/webhook/house-price-prediction`
   and `N8N_WEBHOOK_SECRET=<same secret>` (backend also HMAC-signs payloads).
3. Never commit secrets. Alert/digest nodes marked "add email/Slack" need
   your credential in n8n's credential store — that step cannot be imported.

## Test
POST the sample event in AUTOMATION.md to the production webhook; expect
`{"received":true,"price_band":"mid"}` and a successful execution in n8n.
