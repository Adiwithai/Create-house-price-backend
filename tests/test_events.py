import os
from unittest.mock import patch
from app.events import emit_prediction_event

FEATURES = {"OverallQual":7,"GrLivArea":2000,"GarageCars":2,"TotalBsmtSF":1000,
            "FullBath":2,"TotRmsAbvGrd":7,"YearBuilt":2005}

def test_disabled_without_url(monkeypatch):
    monkeypatch.delenv("N8N_WEBHOOK_URL", raising=False)
    with patch("app.events.threading.Thread") as thread:
        emit_prediction_event(FEATURES, 229789.97)
    thread.assert_not_called()

def test_emits_when_configured(monkeypatch):
    monkeypatch.setenv("N8N_WEBHOOK_URL", "https://example.app.n8n.cloud/webhook/prediction")
    with patch("app.events.threading.Thread") as thread:
        emit_prediction_event(FEATURES, 229789.97)
    assert thread.call_count == 3

def test_sends_webhook_secret_header():
    import json as _json
    from unittest.mock import MagicMock, patch as _patch
    from app.events import _send
    captured = {}
    def fake_urlopen(request, timeout=0):
        captured.update(dict(request.header_items()))
        m = MagicMock(); m.status = 200
        m.__enter__ = lambda s: m; m.__exit__ = lambda s, *a: False
        return m
    with _patch("app.events.urllib.request.urlopen", fake_urlopen):
        _send("https://example.app.n8n.cloud/webhook/house-price-prediction",
              "s3cret", {"event_id": "e1"})
    assert captured.get("X-webhook-secret") == "s3cret"
    assert captured.get("X-signature", "").startswith("sha256=")

def test_report_webhook_triggered(monkeypatch):
    import app.events as ev
    sent = []
    monkeypatch.setenv("N8N_WEBHOOK_URL", "https://x.app.n8n.cloud/webhook/house-price-prediction")
    monkeypatch.setenv("N8N_WEBHOOK_SECRET", "s")
    monkeypatch.setattr(ev, "_send", lambda url, secret, payload: sent.append((url, payload)))
    import threading
    orig = threading.Thread
    class SyncThread(orig):
        def start(self): self.run()
    monkeypatch.setattr(ev.threading, "Thread", SyncThread)
    ev.emit_prediction_event({"GrLivArea": 2000}, 229789.97)
    urls = [u for u, _ in sent]
    assert urls[0].endswith("/house-price-prediction")
    assert urls[1].endswith("/house-price-report")
    assert sent[0][1]["event_id"] == sent[1][1]["event_id"]
