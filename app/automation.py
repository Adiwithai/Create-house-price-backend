"""Automation API used by n8n: event persistence, analytics, alerts, PDF reports.

Protected by the INTERNAL_API_SECRET env var (X-Internal-Secret header).
If the secret is unset, endpoints return 503 so nothing is exposed by default.
Storage is SQLite (AUTOMATION_DB_PATH); on Render free tier the disk is
ephemeral, so point AUTOMATION_DB_PATH at a persistent disk or swap the
store for Postgres in production.
"""
import json
import os
import sqlite3
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response

router = APIRouter(prefix="/internal", tags=["Automation"])

DB_PATH = Path(os.getenv("AUTOMATION_DB_PATH", "/tmp/automation.db"))


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS prediction_events (
            event_id TEXT PRIMARY KEY, occurred_at TEXT NOT NULL,
            features TEXT NOT NULL, predicted_price REAL NOT NULL,
            currency TEXT NOT NULL, price_per_sq_ft REAL, price_band TEXT)"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
            kind TEXT NOT NULL, message TEXT NOT NULL)"""
    )
    return conn


def _authorize(secret: str | None) -> None:
    expected = os.getenv("INTERNAL_API_SECRET", "")
    if not expected:
        raise HTTPException(503, "Automation API disabled: INTERNAL_API_SECRET not set")
    if secret != expected:
        raise HTTPException(401, "Invalid internal secret")


def record_event(event: dict) -> bool:
    """Insert idempotently; returns True if newly stored."""
    price = float(event["predicted_price"])
    band = "entry" if price < 150000 else "mid" if price < 300000 else "premium"
    with _db() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO prediction_events VALUES (?,?,?,?,?,?,?)",
            (event["event_id"], event.get("occurred_at") or datetime.now(timezone.utc).isoformat(),
             json.dumps(event["features"]), price, event.get("currency", "USD"),
             event.get("price_per_sq_ft"), band),
        )
        return cur.rowcount > 0


@router.post("/events")
async def receive_event(request: Request, x_internal_secret: str | None = Header(None)):
    _authorize(x_internal_secret)
    event = await request.json()
    if event.get("event_type") != "prediction.completed" or "event_id" not in event:
        raise HTTPException(422, "Invalid prediction event")
    stored = record_event(event)
    return {"success": True, "stored": stored, "duplicate": not stored}


@router.get("/analytics")
def analytics(days: int = 1, x_internal_secret: str | None = Header(None)):
    _authorize(x_internal_secret)
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    with _db() as conn:
        rows = conn.execute(
            "SELECT predicted_price, price_band FROM prediction_events WHERE occurred_at >= ?",
            (since,)).fetchall()
        alerts = conn.execute(
            "SELECT count(*) FROM alerts WHERE created_at >= ?", (since,)).fetchone()[0]
    prices = [r[0] for r in rows]
    return {
        "success": True, "window_days": days, "predictions": len(prices),
        "avg_price": round(statistics.mean(prices), 2) if prices else None,
        "min_price": min(prices) if prices else None,
        "max_price": max(prices) if prices else None,
        "bands": {b: sum(1 for r in rows if r[1] == b) for b in ("entry", "mid", "premium")},
        "alerts": alerts,
    }


@router.post("/alerts")
async def receive_alert(request: Request, x_internal_secret: str | None = Header(None)):
    _authorize(x_internal_secret)
    body = await request.json()
    with _db() as conn:
        conn.execute("INSERT INTO alerts (created_at, kind, message) VALUES (?,?,?)",
                     (datetime.now(timezone.utc).isoformat(),
                      str(body.get("kind", "alert")), str(body.get("message", ""))[:2000]))
    return {"success": True, "logged": True}


def _pdf(lines: list[str]) -> bytes:
    text = "\\n".join(lines)
    stream = f"BT /F1 13 Tf 56 780 Td 16 TL ({text}) Tj ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i, obj)
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objects) + 1, xref)
    return bytes(out)


@router.get("/report/{event_id}.pdf")
def report_pdf(event_id: str, x_internal_secret: str | None = Header(None)):
    _authorize(x_internal_secret)
    with _db() as conn:
        row = conn.execute(
            "SELECT occurred_at, features, predicted_price, currency, price_per_sq_ft, price_band "
            "FROM prediction_events WHERE event_id = ?", (event_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Event not found")
    occurred, features, price, currency, ppsf, band = row
    f = json.loads(features)
    lines = [
        "AI Property Intelligence Report", "",
        f"Estimated price: ${price:,.2f} {currency}  ({band} band, ${ppsf}/sq ft)",
        f"Recorded: {occurred}", "",
        f"Overall quality: {f['OverallQual']}/10",
        f"Living area: {f['GrLivArea']} sq ft   Basement: {f['TotalBsmtSF']} sq ft",
        f"Rooms: {f['TotRmsAbvGrd']}   Full bathrooms: {f['FullBath']}   Garage: {f['GarageCars']} cars",
        f"Year built: {f['YearBuilt']}", "",
        "ML estimate from 7 features; not a professional appraisal.",
    ]
    lines = [line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for line in lines]
    return Response(content=_pdf(lines), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="report-{event_id}.pdf"'})


@router.get("/status")
def status():
    """Booleans only — proves env wiring without exposing secret values."""
    return {
        "success": True,
        "internal_secret_configured": bool(os.getenv("INTERNAL_API_SECRET")),
        "n8n_webhook_url_configured": bool(os.getenv("N8N_WEBHOOK_URL")),
        "n8n_webhook_secret_configured": bool(os.getenv("N8N_WEBHOOK_SECRET")),
        "last_dispatch": __import__("app.events", fromlist=["LAST_DISPATCH"]).LAST_DISPATCH,
        "n8n_webhook_host": (os.getenv("N8N_WEBHOOK_URL", "").split("/")[2]
                             if "//" in os.getenv("N8N_WEBHOOK_URL", "") else None),
    }
