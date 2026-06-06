"""
Crop disease detection using Claude's vision API (multimodal).
Primary: Claude claude-sonnet-4-6 vision
Fallback: Fine-tuned EfficientNet on PlantVillage (if model file exists)
"""
import base64
import json
from pathlib import Path
from typing import Any
import httpx
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

DISEASE_PROMPT = """You are an expert agricultural plant pathologist.

Analyze this crop/plant image and provide:
1. Crop type (if identifiable)
2. Disease name (if any disease is present)
3. Confidence level (High/Medium/Low)
4. Disease description (2-3 sentences)
5. Recommended treatment (specific, actionable)
6. Preventive measures (2-3 bullet points)
7. Urgency level: CRITICAL / HIGH / MEDIUM / LOW

Respond ONLY with valid JSON in this exact format:
{
  "crop": "tomato",
  "disease": "Early Blight",
  "healthy": false,
  "confidence": "High",
  "description": "...",
  "treatment": "...",
  "prevention": ["...", "..."],
  "urgency": "HIGH",
  "additional_notes": "..."
}

If the image is not a plant/crop, set "error": "Not a plant image" in the JSON.
"""


async def analyze_crop_image(image_bytes: bytes, content_type: str = "image/jpeg") -> dict[str, Any]:
    """Use Claude's vision to detect crop disease."""
    b64_image = base64.standard_b64encode(image_bytes).decode("utf-8")

    headers = {
        "x-api-key": settings.anthropic_api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }

    payload = {
        "model": "claude-sonnet-4-6",
        "max_tokens": 1024,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": content_type,
                            "data": b64_image,
                        },
                    },
                    {"type": "text", "text": DISEASE_PROMPT},
                ],
            }
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

        text = data["content"][0]["text"].strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        result = json.loads(text.strip())
        logger.info("disease_detected", disease=result.get("disease"), crop=result.get("crop"))
        return result

    except json.JSONDecodeError:
        logger.error("vision_json_parse_error")
        return {"error": "Could not parse disease analysis. Please try a clearer image."}
    except httpx.HTTPStatusError as e:
        logger.error("vision_api_error", status=e.response.status_code)
        return {"error": "Vision analysis service error. Please try again."}
    except Exception as e:
        logger.error("vision_error", error=str(e))
        return {"error": "Image analysis failed. Please try again."}
