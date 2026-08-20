"""
Alert Engine
Maintains active risk zones in memory, broadcasts WebSocket updates,
and seeds the dashboard with realistic demo data on startup.
"""

import json
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import List, Dict
from fastapi import WebSocket

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Demo seed data — realistic pre-loaded zones for the hackathon dashboard
# ---------------------------------------------------------------------------

_SEED_ZONES = [
    {
        "id": "zone_brahmaputra",
        "name": "Brahmaputra Valley",
        "district": "Kamrup Metropolitan",
        "state": "Assam",
        "lat": 26.1445,
        "lon": 91.7362,
        "risk_level": "CRITICAL",
        "severity": 9.1,
        "type": "flood",
        "primary_hazard": "flood",
        "source": "official",
        "river": "Brahmaputra",
        "river_level_pct": 101.5,
        "river_trend": "rising",
        "brief_en": "CRITICAL FLOOD ALERT: The Brahmaputra has exceeded danger level at 50.41 m. Immediate evacuation ordered for all areas within 1 km of the riverbank. Water rising at 0.73 m per day.",
        "brief_hi": "गंभीर बाढ़ चेतावनी: ब्रह्मपुत्र नदी 50.41 मीटर पर खतरे के निशान से ऊपर बह रही है। नदी के 1 किमी दायरे में तत्काल निकासी के आदेश जारी हैं।",
        "brief_mr": "गंभीर पूर इशारा: ब्रह्मपुत्र नदी 50.41 मीटरवर धोकादायक पातळीपेक्षा वर आहे. 1 किमी परिसरातील सर्वांना तत्काळ स्थलांतर करण्याचे आदेश आहेत.",
        "actions": [
            "Evacuate immediately — do not wait for official orders",
            "Move to Sarusajai Sports Complex or nearest relief camp",
            "Carry ID, medicines, and 3 days of food/water",
            "Avoid flooded roads — even 30 cm water can sweep away a person",
        ],
        "weather": {"rain_6h_mm": 52.3, "rain_24h_mm": 148.2, "max_wind_kmh": 45.0},
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "valid_until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
        "population_at_risk": 45000,
    },
    {
        "id": "zone_kosi",
        "name": "Kosi Basin",
        "district": "Supaul",
        "state": "Bihar",
        "lat": 25.8500,
        "lon": 87.2800,
        "risk_level": "HIGH",
        "severity": 7.2,
        "type": "flood",
        "primary_hazard": "flood",
        "source": "official",
        "river": "Kosi",
        "river_level_pct": 88.7,
        "river_trend": "rising",
        "brief_en": "HIGH FLOOD RISK: The Kosi river at Birpur is at 88.7% of danger level and rising steadily. Flooding of low-lying villages expected within 8–12 hours. Prepare to evacuate now.",
        "brief_hi": "उच्च बाढ़ चेतावनी: कोसी नदी बिरपुर में खतरे के स्तर के 88.7% पर है और जल स्तर बढ़ रहा है। 8-12 घंटों में निचले गांवों में बाढ़ आने की संभावना है। अभी तैयारी करें।",
        "brief_mr": "उच्च पूर धोका: कोसी नदी बिरपूर येथे धोकादायक पातळीच्या 88.7% वर आहे. 8-12 तासांत सखल गावांना पूर येण्याची शक्यता आहे. आत्ताच तयारी करा.",
        "actions": [
            "Move livestock and valuables to higher ground today",
            "Pack emergency bag with documents, medicines, 2 days of supplies",
            "Identify safe route to Supaul District Relief Center",
            "Tune to AIR Supaul (101.4 FM) for hourly updates",
        ],
        "weather": {"rain_6h_mm": 38.1, "rain_24h_mm": 112.4, "max_wind_kmh": 38.0},
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "valid_until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
        "population_at_risk": 28000,
    },
    {
        "id": "zone_mahanadi",
        "name": "Mahanadi Delta",
        "district": "Cuttack",
        "state": "Odisha",
        "lat": 20.4625,
        "lon": 85.8828,
        "risk_level": "HIGH",
        "severity": 6.8,
        "type": "flood",
        "primary_hazard": "flood",
        "source": "official",
        "river": "Mahanadi",
        "river_level_pct": 82.1,
        "river_trend": "steady",
        "brief_en": "HIGH ALERT: Mahanadi at Cuttack is at 82% of danger level. Heavy rainfall upstream is adding pressure. Embankment monitoring has been intensified. Low-lying delta areas should prepare.",
        "brief_hi": "उच्च चेतावनी: कटक में महानदी खतरे के स्तर के 82% पर है। ऊपरी इलाकों में भारी बारिश से दबाव बढ़ रहा है। डेल्टा के निचले इलाकों को तैयार रहना चाहिए।",
        "brief_mr": "उच्च इशारा: कटक येथे महानदी धोकादायक पातळीच्या 82% वर आहे. वरच्या भागात मोठा पाऊस पडत आहे. डेल्टाच्या सखल भागांनी तयारी ठेवावी.",
        "actions": [
            "Monitor local Doordarshan and AIR Cuttack for updates",
            "Keep boats and emergency supplies ready if living near river",
            "Avoid delta channels and low-lying coastal areas",
            "Register with local panchayat for early warning notification",
        ],
        "weather": {"rain_6h_mm": 28.7, "rain_24h_mm": 95.3, "max_wind_kmh": 55.0},
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "valid_until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
        "population_at_risk": 35000,
    },
    {
        "id": "zone_mumbai",
        "name": "Mumbai Suburban (Dharavi Cluster)",
        "district": "Mumbai Suburban",
        "state": "Maharashtra",
        "lat": 19.0414,
        "lon": 72.8506,
        "risk_level": "MODERATE",
        "severity": 5.1,
        "type": "urban_flooding",
        "primary_hazard": "urban_flooding",
        "source": "official",
        "river": "Mithi",
        "river_level_pct": 77.0,
        "river_trend": "rising",
        "brief_en": "MODERATE ALERT: IMD forecasts 80–100mm rainfall in Mumbai Suburban district in next 12 hours. Mithi river rising. Low-lying areas of Dharavi, Kurla, and Sion at risk of waterlogging.",
        "brief_hi": "मध्यम चेतावनी: IMD ने अगले 12 घंटों में मुंबई उपनगर में 80-100mm बारिश का अनुमान लगाया है। मिठी नदी का जलस्तर बढ़ रहा है। धारावी, कुर्ला और सायन के निचले इलाकों में पानी भरने का खतरा है।",
        "brief_mr": "मध्यम इशारा: IMD ने पुढील 12 तासांत मुंबई उपनगरात 80-100mm पाऊस पडण्याचा अंदाज वर्तवला आहे. धारावी, कुर्ला, सायन भागात पाणी साचण्याचा धोका आहे.",
        "actions": [
            "Avoid travelling through Dharavi and Kurla lanes during heavy rain",
            "Do not park vehicles in low-lying areas or underpasses",
            "Elderly and disabled residents move to ground floor or above",
            "Keep MCGM helpline 1916 saved for emergency assistance",
        ],
        "weather": {"rain_6h_mm": 41.2, "rain_24h_mm": 98.5, "max_wind_kmh": 32.0},
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "valid_until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
        "population_at_risk": 120000,
    },
    {
        "id": "zone_godavari",
        "name": "Godavari Delta",
        "district": "East Godavari",
        "state": "Andhra Pradesh",
        "lat": 16.9396,
        "lon": 81.7786,
        "risk_level": "MODERATE",
        "severity": 4.3,
        "type": "flood",
        "primary_hazard": "flood",
        "source": "official",
        "river": "Godavari",
        "river_level_pct": 72.5,
        "river_trend": "falling",
        "brief_en": "MODERATE WATCH: Godavari at Dowlaishwaram is at 72.5% of danger level but falling. Risk remains for low-lying delta villages due to upstream dam releases. Monitor situation hourly.",
        "brief_hi": "मध्यम निगरानी: गोदावरी नदी 72.5% पर है लेकिन जलस्तर घट रहा है। ऊपरी बांधों से पानी छोड़े जाने के कारण डेल्टा के निचले गांवों में खतरा बना हुआ है।",
        "brief_mr": "मध्यम सूचना: गोदावरी नदी 72.5% वर आहे पण पातळी कमी होत आहे. वरच्या धरणांमधून पाणी सोडल्याने डेल्टाच्या सखल गावांना अजूनही धोका आहे.",
        "actions": [
            "Do not return to evacuated areas until official clearance",
            "Avoid crossing swollen irrigation channels and drainage streams",
            "Check with local APCPDCL office before switching on electrical equipment",
            "Report any embankment breaches to district collector office",
        ],
        "weather": {"rain_6h_mm": 15.3, "rain_24h_mm": 48.7, "max_wind_kmh": 28.0},
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "valid_until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
        "population_at_risk": 18000,
    },
]


# ---------------------------------------------------------------------------
# Alert Engine class
# ---------------------------------------------------------------------------

class AlertEngine:
    def __init__(self):
        self.connections: List[WebSocket] = []
        self.zones: Dict[str, dict] = {}
        self._seed_zones()

    def _seed_zones(self):
        for zone in _SEED_ZONES:
            self.zones[zone["id"]] = zone
        logger.info(f"Alert engine seeded with {len(self.zones)} demo zones")

    # ---- WebSocket management ----

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.connections.append(websocket)
        # Send full initial state immediately
        await websocket.send_json({
            "type": "initial_state",
            "zones": list(self.zones.values()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        logger.info(f"WS client connected — {len(self.connections)} total")

    async def disconnect(self, websocket: WebSocket):
        if websocket in self.connections:
            self.connections.remove(websocket)
        logger.info(f"WS client disconnected — {len(self.connections)} remaining")

    async def broadcast(self, message: dict):
        dead = []
        for ws in self.connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            await self.disconnect(ws)

    # ---- Zone management ----

    def get_zones(self) -> List[dict]:
        return list(self.zones.values())

    def get_zone(self, zone_id: str) -> dict | None:
        return self.zones.get(zone_id)

    async def upsert_zone(self, zone: dict):
        is_new = zone["id"] not in self.zones
        self.zones[zone["id"]] = zone
        await self.broadcast({
            "type": "new_zone" if is_new else "update_zone",
            "zone": zone,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    async def add_cv_report(
        self,
        lat: float,
        lon: float,
        assessment: dict,
        location_hint: str = "Crowdsourced Location",
    ) -> dict:
        zone_id = f"zone_cv_{int(datetime.now().timestamp())}"
        risk_level = _severity_to_risk_level(assessment["severity"])
        zone = {
            "id": zone_id,
            "name": location_hint,
            "district": "Crowdsourced",
            "state": "India",
            "lat": lat,
            "lon": lon,
            "risk_level": risk_level,
            "severity": assessment["severity"],
            "type": assessment["damage_type"],
            "primary_hazard": assessment["damage_type"],
            "source": "crowdsourced",
            "river": None,
            "river_level_pct": None,
            "river_trend": None,
            "brief_en": assessment["description"],
            "brief_hi": assessment["description"],
            "brief_mr": assessment["description"],
            "actions": assessment["recommended_actions"],
            "weather": {},
            "flood_depth_estimate": assessment.get("flood_depth_estimate"),
            "infrastructure_damage": assessment.get("infrastructure_damage"),
            "evacuation_needed": assessment.get("evacuation_needed", False),
            "confidence": assessment.get("confidence", 0.8),
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "valid_until": (datetime.now(timezone.utc) + timedelta(hours=3)).isoformat(),
            "population_at_risk": None,
        }
        self.zones[zone_id] = zone
        await self.broadcast({
            "type": "new_zone",
            "zone": zone,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
        return zone

    async def refresh_zone_brief(self, zone_id: str, brief: dict):
        """Update a zone with a freshly generated risk brief."""
        if zone_id not in self.zones:
            return
        zone = self.zones[zone_id]
        zone.update({
            "risk_level": brief.get("risk_level", zone["risk_level"]),
            "severity": brief.get("severity_score", zone["severity"]),
            "brief_en": brief.get("brief_en", zone["brief_en"]),
            "brief_hi": brief.get("brief_hi", zone["brief_hi"]),
            "brief_mr": brief.get("brief_mr", zone["brief_mr"]),
            "actions": brief.get("actions", zone["actions"]),
            "weather": brief.get("weather", zone.get("weather", {})),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        })
        await self.broadcast({
            "type": "update_zone",
            "zone": zone,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })


def _severity_to_risk_level(severity: float) -> str:
    if severity >= 8.0:
        return "CRITICAL"
    if severity >= 6.0:
        return "HIGH"
    if severity >= 3.5:
        return "MODERATE"
    return "LOW"


# ---------------------------------------------------------------------------
# Singleton instance (used across the app)
# ---------------------------------------------------------------------------

alert_engine = AlertEngine()
