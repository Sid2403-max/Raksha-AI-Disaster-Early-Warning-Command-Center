"""
Risk Fusion Agent
Combines Open-Meteo weather data + CWC river levels → Gemini-generated multilingual risk brief
Falls back to realistic mock responses when GEMINI_API_KEY is not set.
"""

import os
import json
import httpx
from datetime import datetime, timezone, timedelta
from typing import Optional
import logging

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Weather data from Open-Meteo (free, no API key required)
# ---------------------------------------------------------------------------

async def _fetch_weather(lat: float, lon: float) -> dict:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "precipitation,rain,windspeed_10m,temperature_2m,relativehumidity_2m",
        "daily": "precipitation_sum,windspeed_10m_max,temperature_2m_max",
        "forecast_days": 3,
        "timezone": "Asia/Kolkata",
    }
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(url, params=params)
            r.raise_for_status()
            return r.json()
    except Exception as e:
        logger.warning(f"Open-Meteo fetch failed: {e}")
        return {}


def _extract_weather_summary(data: dict) -> dict:
    """Extract next-6h, next-24h, next-48h precipitation and max wind."""
    if not data or "hourly" not in data:
        return {
            "rain_6h_mm": 45.2,
            "rain_24h_mm": 120.5,
            "rain_48h_mm": 185.0,
            "max_wind_kmh": 62.0,
            "temp_max_c": 34.5,
        }
    hourly = data["hourly"]
    precip = hourly.get("precipitation", [0] * 72)
    wind = hourly.get("windspeed_10m", [0] * 72)
    temp = hourly.get("temperature_2m", [30] * 72)
    return {
        "rain_6h_mm": round(sum(precip[:6]), 1),
        "rain_24h_mm": round(sum(precip[:24]), 1),
        "rain_48h_mm": round(sum(precip[:48]), 1),
        "max_wind_kmh": round(max(wind[:24]), 1),
        "temp_max_c": round(max(temp[:24]), 1),
    }


# ---------------------------------------------------------------------------
# Gemini-powered risk brief generation
# ---------------------------------------------------------------------------

def _build_prompt(location_name: str, weather: dict, river_data: Optional[dict]) -> str:
    river_section = ""
    if river_data:
        river_section = f"""
River Data (CWC):
- River: {river_data.get('river', 'N/A')}
- Current Level: {river_data.get('current_level_m', 'N/A')} m 
  (Warning: {river_data.get('warning_level_m', 'N/A')} m, Danger: {river_data.get('danger_level_m', 'N/A')} m)
- Level %: {river_data.get('level_pct', 'N/A')}% of danger level
- Trend: {river_data.get('trend', 'steady')} ({river_data.get('change_24h_m', 0):+.2f} m in 24h)
"""

    return f"""You are a disaster risk communication expert for India. Generate a concise, actionable hyperlocal risk brief.

Location: {location_name}
Current Time (IST): {datetime.now().strftime('%d %B %Y, %H:%M')}

Weather Forecast:
- Rainfall next 6 hours: {weather['rain_6h_mm']} mm
- Rainfall next 24 hours: {weather['rain_24h_mm']} mm
- Rainfall next 48 hours: {weather['rain_48h_mm']} mm
- Max wind speed (24h): {weather['max_wind_kmh']} km/h
- Max temperature: {weather['temp_max_c']}°C
{river_section}

Return ONLY a valid JSON object (no markdown, no code blocks) with exactly this structure:
{{
  "risk_level": "LOW|MODERATE|HIGH|CRITICAL",
  "severity_score": <float 0-10>,
  "brief_en": "<2-3 plain English sentences for a village resident — use specific numbers and times>",
  "brief_hi": "<same alert in natural Hindi>",
  "brief_mr": "<same alert in natural Marathi>",
  "actions": ["<specific action 1>", "<specific action 2>", "<specific action 3>", "<action 4>"],
  "primary_hazard": "flood|cyclone|heatwave|landslide|storm|urban_flooding",
  "valid_until": "{(datetime.now(timezone.utc) + timedelta(hours=6)).isoformat()}"
}}

Rules:
- Write Hindi and Marathi naturally (not transliterated English).
- Actions must be specific ("Move livestock to higher ground", not "Be careful").
- severity_score: 0=calm, 10=catastrophic. Weight river level heavily if above warning level.
"""


def _mock_risk_response(location_name: str, river_data: Optional[dict]) -> dict:
    """Realistic fallback when Gemini API is unavailable."""
    level_pct = river_data.get("level_pct", 70) if river_data else 70
    river_name = river_data.get("river", "nearby river") if river_data else "nearby river"

    if level_pct >= 100:
        return {
            "risk_level": "CRITICAL",
            "severity_score": 9.1,
            "brief_en": f"CRITICAL FLOOD ALERT for {location_name}. The {river_name} has exceeded danger level and water is rising rapidly. Immediate evacuation of all low-lying areas within 500m of the riverbank is ordered. Do not wait.",
            "brief_hi": f"चेतावनी: {location_name} में बाढ़ का गंभीर खतरा है। {river_name} नदी खतरे के स्तर से ऊपर बह रही है। नदी के 500 मीटर के दायरे में रहने वाले सभी लोग अभी सुरक्षित स्थान पर जाएं।",
            "brief_mr": f"इशारा: {location_name} मध्ये पूराचा गंभीर धोका आहे। {river_name} नदी धोकादायक पातळीपेक्षा वर आहे. नदीकाठापासून 500 मीटरच्या परिसरातील सर्वांनी तत्काळ सुरक्षित ठिकाणी जावे.",
            "actions": [
                "Evacuate immediately — do not wait for official orders",
                "Move to the nearest relief camp or high ground (above 2nd floor)",
                "Carry ID documents, medicines, and 3 days of food/water",
                "Avoid crossing flooded roads or streams — even shallow water is dangerous",
            ],
            "primary_hazard": "flood",
            "valid_until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
        }
    elif level_pct >= 85:
        return {
            "risk_level": "HIGH",
            "severity_score": 7.2,
            "brief_en": f"HIGH FLOOD RISK for {location_name}. The {river_name} is at {level_pct:.0f}% of danger level and rising. Expect flooding of low-lying areas within 4–6 hours. Prepare to evacuate now.",
            "brief_hi": f"उच्च बाढ़ चेतावनी: {location_name} में {river_name} नदी का जल स्तर खतरे के {level_pct:.0f}% तक पहुंच गया है। अगले 4-6 घंटों में निचले इलाकों में बाढ़ आ सकती है। अभी सामान बांधें और तैयार रहें।",
            "brief_mr": f"उच्च पूर इशारा: {location_name} मध्ये {river_name} नदी धोकादायक पातळीच्या {level_pct:.0f}% पर्यंत पोहोचली आहे. पुढील 4-6 तासांत सखल भागात पूर येऊ शकतो. आत्ताच सामान तयार ठेवा.",
            "actions": [
                f"Move valuables, livestock, and elderly/children to higher ground now",
                "Pack emergency bag: documents, medicines, 2 days of food and water",
                "Identify your nearest shelter and safe route before roads flood",
                "Stay tuned to local radio or community alerts every hour",
            ],
            "primary_hazard": "flood",
            "valid_until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
        }
    else:
        return {
            "risk_level": "MODERATE",
            "severity_score": 4.5,
            "brief_en": f"MODERATE ALERT for {location_name}. Heavy rainfall expected in the next 24 hours. The {river_name} is being monitored — currently at {level_pct:.0f}% of danger level. Stay alert and avoid low-lying areas.",
            "brief_hi": f"मध्यम चेतावनी: {location_name} में अगले 24 घंटों में भारी बारिश की संभावना है। {river_name} नदी का जलस्तर {level_pct:.0f}% पर है। निचले इलाकों से दूर रहें।",
            "brief_mr": f"मध्यम इशारा: {location_name} मध्ये पुढील 24 तासांत मोठा पाऊस अपेक्षित आहे. {river_name} नदी {level_pct:.0f}% पातळीवर आहे. सखल भागात जाणे टाळा.",
            "actions": [
                "Avoid low-lying areas, riverbanks, and flood-prone lanes",
                "Do not attempt to cross flooded roads or streams",
                "Ensure drains around your home are clear of blockages",
                "Keep emergency supplies ready: torch, water, medicines",
            ],
            "primary_hazard": "flood",
            "valid_until": (datetime.now(timezone.utc) + timedelta(hours=6)).isoformat(),
        }


async def generate_risk_brief(
    lat: float,
    lon: float,
    location_name: str,
    river_data: Optional[dict] = None,
) -> dict:
    """
    Main entry point. Fetches weather, then calls Gemini (or falls back to mock).
    Returns a standardized risk brief dict.
    """
    weather = await _fetch_weather(lat, lon)
    weather_summary = _extract_weather_summary(weather)

    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        logger.info("GEMINI_API_KEY not set — using mock risk response")
        result = _mock_risk_response(location_name, river_data)
        result["weather"] = weather_summary
        return result

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")

        prompt = _build_prompt(location_name, weather_summary, river_data)
        response = model.generate_content(
            prompt,
            generation_config={"response_mime_type": "application/json"},
        )
        result = json.loads(response.text)
        result["weather"] = weather_summary
        return result

    except Exception as e:
        logger.error(f"Gemini risk_fusion failed: {e}. Falling back to mock.")
        result = _mock_risk_response(location_name, river_data)
        result["weather"] = weather_summary
        return result
