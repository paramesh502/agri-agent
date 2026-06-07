"""
Crop disease detection using Google Gemini 1.5 Flash vision — FREE tier.
Free quota: 1500 requests/day, 15 RPM.
"""
import base64
import json
import google.generativeai as genai
from PIL import Image
import io
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

DISEASE_PROMPT = """You are an expert agricultural plant pathologist.

Analyze this crop/plant image and provide a diagnosis.

Respond ONLY with valid JSON in this exact format (no markdown, no explanation):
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


def _get_gemini_model():
    genai.configure(api_key=settings.gemini_api_key)
    return genai.GenerativeModel("gemini-2.0-flash")


async def analyze_crop_image(image_bytes: bytes, content_type: str = "image/jpeg") -> dict:
    """Analyze crop image using Gemini 1.5 Flash (free tier)."""
    try:
        image = Image.open(io.BytesIO(image_bytes))
        model = _get_gemini_model()

        response = model.generate_content(
            [DISEASE_PROMPT, image],
            generation_config=genai.types.GenerationConfig(
                temperature=0.1,
                max_output_tokens=1024,
            ),
        )

        text = response.text.strip()
        # Strip markdown fences if present
        if text.startswith("```"):
            text = text.split("```")[1]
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
