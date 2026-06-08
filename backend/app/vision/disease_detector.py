"""
Crop disease detection using Google Gemini 2.0 Flash vision — FREE tier (15 RPM).
Uses the new google.genai SDK (v2).
"""
import base64
import json
import io
from google import genai
from google.genai import types
from PIL import Image
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

DISEASE_PROMPT = """You are an expert agricultural plant pathologist.

Analyze this crop/plant image and provide a diagnosis.

Respond ONLY with valid JSON (no markdown, no code fences):
{
  "crop": "crop name",
  "disease": "disease name or Healthy",
  "healthy": true or false,
  "confidence": "High" or "Medium" or "Low",
  "description": "2-3 sentence description of what you observe",
  "treatment": "specific actionable treatment recommendation",
  "prevention": ["prevention tip 1", "prevention tip 2", "prevention tip 3"],
  "urgency": "CRITICAL" or "HIGH" or "MEDIUM" or "LOW",
  "additional_notes": "any extra advice"
}

If this is not a plant image, return: {"error": "Not a plant image"}
"""


def _get_client() -> genai.Client:
    return genai.Client(api_key=settings.gemini_api_key)


async def analyze_crop_image(image_bytes: bytes, content_type: str = "image/jpeg") -> dict:
    """Analyze crop image using Gemini 2.0 Flash (free tier, 15 RPM)."""
    try:
        client = _get_client()
        image = Image.open(io.BytesIO(image_bytes))

        response = client.models.generate_content(
            model="gemini-2.5-flash-lite",
            contents=[DISEASE_PROMPT, image],
            config=types.GenerateContentConfig(
                temperature=0.1,
                max_output_tokens=1024,
            ),
        )

        text = response.text.strip()
        # Strip markdown fences if present
        if "```" in text:
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else text
            if text.startswith("json"):
                text = text[4:]
        text = text.strip()

        result = json.loads(text)
        logger.info("disease_detected", disease=result.get("disease"), crop=result.get("crop"))
        return result

    except json.JSONDecodeError:
        logger.error("vision_json_parse_error")
        return {"error": "Could not parse disease analysis. Please try a clearer image."}
    except Exception as e:
        logger.error("vision_error", error=str(e))
        return {"error": f"Image analysis failed: {str(e)}"}
