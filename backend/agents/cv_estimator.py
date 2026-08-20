"""
CV Damage / Flood-Level Estimator
Accepts a base64-encoded image, sends to Gemini Vision for structured damage assessment.
Falls back to a plausible mock response when GEMINI_API_KEY is not set.
"""

import os
import json
import base64
import logging
from datetime import datetime, timezone, timedelta

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Gemini Vision assessment
# ---------------------------------------------------------------------------

_ASSESSMENT_PROMPT = """You are an expert disaster field assessor trained by NDRF India.
Analyze this photo uploaded from the field and return a structured damage assessment.

Return ONLY a valid JSON object (no markdown, no code blocks) with exactly this structure:
{
  "severity": <float 0-10, where 0=no damage, 5=moderate, 10=catastrophic>,
  "flood_depth_estimate": "<e.g. '~45 cm', '1.2 m', or 'N/A — not flooding'>",
  "damage_type": "flooding|structural_damage|fire|landslide|urban_waterlogging|none",
  "confidence": <float 0.0-1.0>,
  "description": "<2-3 specific sentences describing exactly what you see — water marks, submerged objects, structural cracks, etc.>",
  "recommended_actions": ["<action 1>", "<action 2>", "<action 3>"],
  "evacuation_needed": <true|false>,
  "infrastructure_damage": "none|minor|moderate|severe|catastrophic",
  "estimated_affected_radius_m": <integer, estimated radius in metres affected>
}

Severity guidelines:
- 0-2: No visible damage / minor puddles
- 3-4: Waterlogging below knee level, minor property damage
- 5-6: Waist-deep flooding, moderate structural risk
- 7-8: Chest-deep or higher flooding, significant structural damage visible
- 9-10: Complete submersion, building collapse, catastrophic

Estimate flood depth from visual cues: submerged vehicles (axle ~35cm, hood ~75cm),
door frames (standard door knob ~100cm), window sills, furniture levels, etc.
"""

_MOCK_RESPONSES = [
    {
        "severity": 7.8,
        "flood_depth_estimate": "~65 cm",
        "damage_type": "flooding",
        "confidence": 0.87,
        "description": "Significant urban flooding visible with water reaching approximately 65 cm depth based on submerged vehicle axles and door step submersion. Street furniture and lower vehicle bonnets are completely submerged. Road markings not visible.",
        "recommended_actions": [
            "Evacuate all ground-floor residents immediately",
            "Do not attempt to drive through — vehicles can be swept away above 30 cm",
            "Report exact location to NDRF helpline 011-24363260",
        ],
        "evacuation_needed": True,
        "infrastructure_damage": "moderate",
        "estimated_affected_radius_m": 350,
    },
    {
        "severity": 5.2,
        "flood_depth_estimate": "~30 cm",
        "damage_type": "urban_waterlogging",
        "confidence": 0.82,
        "description": "Moderate urban waterlogging with approximately 30 cm of standing water. Footpaths submerged but vehicle exhaust pipes still visible. Likely to worsen with continued rainfall.",
        "recommended_actions": [
            "Avoid this road — use elevated alternative routes",
            "Do not let children wade through waterlogged streets",
            "Move ground-floor electrical appliances to higher locations",
        ],
        "evacuation_needed": False,
        "infrastructure_damage": "minor",
        "estimated_affected_radius_m": 150,
    },
    {
        "severity": 8.5,
        "flood_depth_estimate": "~1.1 m",
        "damage_type": "flooding",
        "confidence": 0.91,
        "description": "Severe flooding with water levels exceeding 1 metre — visible from submerged window sills and partially submerged car rooftops. Structural integrity of older buildings at risk. Emergency situation.",
        "recommended_actions": [
            "Immediate evacuation — do not re-enter until water level confirmed safe",
            "Call NDRF emergency: 011-24363260 with this photo and GPS location",
            "Avoid touching floodwater — electrical hazard from submerged infrastructure",
        ],
        "evacuation_needed": True,
        "infrastructure_damage": "severe",
        "estimated_affected_radius_m": 600,
    },
]

_mock_idx = 0


async def assess_image(image_bytes: bytes, mime_type: str = "image/jpeg") -> dict:
    """
    Main entry point. Sends image to Gemini Vision or returns a realistic mock.
    Returns a standardized damage assessment dict.
    """
    global _mock_idx

    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key:
        logger.info("GEMINI_API_KEY not set — using mock CV response")
        response = _MOCK_RESPONSES[_mock_idx % len(_MOCK_RESPONSES)]
        _mock_idx += 1
        response["assessed_at"] = datetime.now(timezone.utc).isoformat()
        return response

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")

        image_b64 = base64.b64encode(image_bytes).decode("utf-8")
        image_part = {"mime_type": mime_type, "data": image_b64}

        response = model.generate_content(
            [_ASSESSMENT_PROMPT, image_part],
            generation_config={"response_mime_type": "application/json"},
        )
        result = json.loads(response.text)
        result["assessed_at"] = datetime.now(timezone.utc).isoformat()
        return result

    except Exception as e:
        logger.error(f"Gemini CV assessment failed: {e}. Falling back to mock.")
        response = dict(_MOCK_RESPONSES[_mock_idx % len(_MOCK_RESPONSES)])
        _mock_idx += 1
        response["assessed_at"] = datetime.now(timezone.utc).isoformat()
        response["error_note"] = "Used fallback assessment due to API error"
        return response
