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
    thread.assert_called_once()
