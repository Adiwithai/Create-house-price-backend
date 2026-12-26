"""Fire-and-forget prediction event emitter for n8n automation.

Disabled unless N8N_WEBHOOK_URL is set. Events are sent in a background
thread with a short timeout and bounded retries; any failure is logged
and swallowed so predictions never depend on n8n being available.
"""
import hashlib
import hmac
import json
import logging
import os
import threading
import urllib.request
import uuid
from datetime import datetime, timezone

logger = logging.getLogger(__name__)
LAST_DISPATCH: dict = {}  # path -> {status, at} for diagnostics (no secrets)


def _send(url: str, secret: str, payload: dict) -> None:
    body = json.dumps(payload).encode()
    headers = {"Content-Type": "application/json", "X-Event-Id": payload["event_id"]}
    if secret:
        headers["X-Webhook-Secret"] = secret
        headers["X-Signature"] = "sha256=" + hmac.new(
            secret.encode(), body, hashlib.sha256).hexdigest()
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, data=body, headers=headers, method="POST")
            with urllib.request.urlopen(request, timeout=5) as response:
                LAST_DISPATCH[url.rsplit("/", 1)[-1]] = {
                    "http_status": response.status,
                    "at": datetime.now(timezone.utc).isoformat()}
                if response.status < 300:
                    return
                logger.warning("n8n event rejected: HTTP %s", response.status)
                return
        except Exception as exc:  # never break predictions
            LAST_DISPATCH[url.rsplit("/", 1)[-1]] = {
                "error": str(exc)[:120],
                "at": datetime.now(timezone.utc).isoformat()}
            logger.warning("n8n event attempt %d failed: %s", attempt + 1, exc)


def emit_prediction_event(features: dict, predicted_price: float, currency: str = "USD") -> None:
    url = os.getenv("N8N_WEBHOOK_URL", "").strip()
    if not url:
        return
    payload = {
        "event_id": str(uuid.uuid4()),
        "event_type": "prediction.completed",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "features": features,
        "predicted_price": predicted_price,
        "currency": currency,
        "price_per_sq_ft": round(predicted_price / features["GrLivArea"], 2)
        if features.get("GrLivArea") else None,
        "source": "house-price-api",
    }
    secret = os.getenv("N8N_WEBHOOK_SECRET", "")
    threading.Thread(target=_send, args=(url, secret, payload), daemon=True).start()
    # Trigger PDF report generation for the same event (production webhook).
    report_url = os.getenv("N8N_REPORT_WEBHOOK_URL", "").strip()
    if not report_url and "/webhook/" in url:
        report_url = url.rsplit("/", 1)[0] + "/house-price-report"
    if report_url:
        report_payload = {"event_id": payload["event_id"],
                          "event_type": "report.requested",
                          "features": features, "predicted_price": predicted_price}
        threading.Thread(target=_send, args=(report_url, secret, report_payload),
                         daemon=True).start()
    # Trigger Gmail notification workflow with the full event payload.
    email_url = os.getenv("N8N_EMAIL_WEBHOOK_URL", "").strip()
    if not email_url and "/webhook/" in url:
        email_url = url.rsplit("/", 1)[0] + "/house-price-email"
    if email_url:
        threading.Thread(target=_send, args=(email_url, secret, payload),
                         daemon=True).start()
