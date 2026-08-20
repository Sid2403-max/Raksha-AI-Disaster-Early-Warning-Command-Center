"""
Raksha AI — FastAPI Backend
Run: uvicorn main:app --reload --port 8000
"""

import os
import json
import logging
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

from agents.alert_engine import alert_engine
from agents.risk_fusion import generate_risk_brief
from agents.cv_estimator import assess_image

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent / "data"


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 Raksha AI backend starting up")
    logger.info(f"   Gemini API: {'✓ configured' if os.getenv('GEMINI_API_KEY') else '⚠ not set (using mock responses)'}")
    logger.info(f"   Zones seeded: {len(alert_engine.zones)}")
    yield
    logger.info("Raksha AI backend shutting down")


app = FastAPI(
    title="Raksha AI API",
    description="Hyperlocal Disaster Early-Warning & Response Copilot",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Static data helpers
# ---------------------------------------------------------------------------

def _load_json(filename: str) -> dict | list:
    path = DATA_DIR / filename
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _get_cwc_station(zone_id: str) -> dict | None:
    data = _load_json("mock_cwc.json")
    for station in data["stations"]:
        if station["zone_id"] == zone_id:
            return station
    return None


# ---------------------------------------------------------------------------
# REST endpoints
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "zones": len(alert_engine.zones),
        "gemini": bool(os.getenv("GEMINI_API_KEY")),
    }


@app.get("/api/zones")
async def get_zones():
    """Return all active risk zones."""
    return {"zones": alert_engine.get_zones(), "count": len(alert_engine.zones)}


@app.get("/api/zones/{zone_id}")
async def get_zone(zone_id: str):
    zone = alert_engine.get_zone(zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    return zone


@app.get("/api/shelters")
async def get_shelters(lat: float = None, lon: float = None, limit: int = 15):
    """Return shelter list. If lat/lon provided, sort by distance (Haversine)."""
    shelters = _load_json("shelters.json")

    if lat is not None and lon is not None:
        import math

        def haversine(s):
            R = 6371
            dlat = math.radians(s["lat"] - lat)
            dlon = math.radians(s["lon"] - lon)
            a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat)) * math.cos(
                math.radians(s["lat"])
            ) * math.sin(dlon / 2) ** 2
            return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

        shelters = sorted(shelters, key=haversine)
        for s in shelters:
            s["distance_km"] = round(haversine(s), 1)

    return {"shelters": shelters[:limit]}


@app.get("/api/risk/{zone_id}/refresh")
async def refresh_zone_risk(zone_id: str):
    """Re-run the Risk Fusion Agent for a zone and push WebSocket update."""
    zone = alert_engine.get_zone(zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")

    river_data = _get_cwc_station(zone_id)

    brief = await generate_risk_brief(
        lat=zone["lat"],
        lon=zone["lon"],
        location_name=f"{zone['name']}, {zone['district']}, {zone['state']}",
        river_data=river_data,
    )

    await alert_engine.refresh_zone_brief(zone_id, brief)
    return {"zone_id": zone_id, "brief": brief, "status": "updated"}


@app.post("/api/cv-assess")
async def cv_assess(
    file: UploadFile = File(...),
    lat: float = Form(default=20.5937),
    lon: float = Form(default=78.9629),
    location_hint: str = Form(default="Crowdsourced Report"),
):
    """
    Accept an uploaded photo, run Gemini Vision assessment,
    create a new crowdsourced zone, and broadcast to dashboard.
    """
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    image_bytes = await file.read()
    assessment = await assess_image(image_bytes, mime_type=file.content_type)

    # Add to live dashboard
    zone = await alert_engine.add_cv_report(
        lat=lat,
        lon=lon,
        assessment=assessment,
        location_hint=location_hint,
    )

    return {
        "assessment": assessment,
        "zone_created": zone["id"],
        "severity_label": zone["risk_level"],
    }


@app.get("/api/cwc")
async def get_cwc_data():
    """Return all CWC river gauge readings."""
    return _load_json("mock_cwc.json")


@app.get("/api/metrics")
async def get_metrics():
    """Dashboard summary metrics."""
    zones = alert_engine.get_zones()
    severities = [z["severity"] for z in zones]
    risk_counts = {"CRITICAL": 0, "HIGH": 0, "MODERATE": 0, "LOW": 0}
    for z in zones:
        risk_counts[z["risk_level"]] = risk_counts.get(z["risk_level"], 0) + 1

    official = sum(1 for z in zones if z.get("source") == "official")
    crowdsourced = sum(1 for z in zones if z.get("source") == "crowdsourced")
    states = len(set(z.get("state", "") for z in zones if z.get("state")))
    pop_at_risk = sum(z.get("population_at_risk") or 0 for z in zones)

    return {
        "active_zones": len(zones),
        "highest_severity": max(severities, default=0),
        "highest_risk_level": max(
            risk_counts, key=lambda k: {"LOW": 0, "MODERATE": 1, "HIGH": 2, "CRITICAL": 3}[k]
        ) if zones else "LOW",
        "states_monitored": states,
        "official_sources": official,
        "crowdsourced_reports": crowdsourced,
        "population_at_risk": pop_at_risk,
        "risk_breakdown": risk_counts,
    }


# ---------------------------------------------------------------------------
# WebSocket endpoint
# ---------------------------------------------------------------------------

@app.websocket("/ws/alerts")
async def websocket_alerts(websocket: WebSocket):
    await alert_engine.connect(websocket)
    try:
        while True:
            # Keep alive — client can send pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        await alert_engine.disconnect(websocket)
    except Exception as e:
        logger.warning(f"WS error: {e}")
        await alert_engine.disconnect(websocket)
