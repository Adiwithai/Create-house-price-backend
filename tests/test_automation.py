import os
os.environ["INTERNAL_API_SECRET"] = "test-secret"
os.environ["AUTOMATION_DB_PATH"] = "/tmp/test-automation.db"
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
H = {"X-Internal-Secret": "test-secret"}
EVENT = {"event_id": "evt-1", "event_type": "prediction.completed",
         "occurred_at": "2026-12-24T06:00:00+00:00",
         "features": {"OverallQual":7,"GrLivArea":2000,"GarageCars":2,"TotalBsmtSF":1000,
                      "FullBath":2,"TotRmsAbvGrd":7,"YearBuilt":2005},
         "predicted_price": 229789.97, "currency": "USD", "price_per_sq_ft": 114.89}

def test_requires_secret():
    assert client.get("/internal/analytics").status_code == 401

def test_event_idempotent_and_analytics_and_pdf():
    r1 = client.post("/internal/events", json=EVENT, headers=H)
    r2 = client.post("/internal/events", json=EVENT, headers=H)
    assert r1.json()["stored"] in (True, False)
    assert r2.json()["duplicate"] is True
    a = client.get("/internal/analytics?days=3650", headers=H).json()
    assert a["predictions"] >= 1 and a["bands"]["mid"] >= 1
    pdf = client.get("/internal/report/evt-1.pdf", headers=H)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
