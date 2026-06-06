"""Weather tool: current conditions + spray-window recommendation."""
import httpx
from typing import Any
from langchain.tools import tool
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


async def _fetch_weather(location: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{settings.openweather_base_url}/weather",
            params={
                "q": location,
                "appid": settings.openweather_api_key,
                "units": "metric",
            },
        )
        resp.raise_for_status()
        return resp.json()


async def _fetch_forecast(location: str) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(
            f"{settings.openweather_base_url}/forecast",
            params={
                "q": location,
                "appid": settings.openweather_api_key,
                "units": "metric",
                "cnt": 8,  # next 24 hrs (3-hr intervals)
            },
        )
        resp.raise_for_status()
        return resp.json()


def _spray_advisory(forecast_items: list) -> str:
    for item in forecast_items:
        rain = item.get("rain", {}).get("3h", 0)
        wind = item.get("wind", {}).get("speed", 0)
        humidity = item.get("main", {}).get("humidity", 0)
        if rain > 0.5:
            return "NOT_SAFE: Rain expected in the next 24 hours. Do not spray."
        if wind > 15:
            return "NOT_SAFE: High winds expected. Avoid spraying."
        if humidity > 90:
            return "CAUTION: Very high humidity. Spray early morning for best results."
    return "SAFE: Weather conditions are suitable for spraying."


async def get_weather_data(location: str) -> dict[str, Any]:
    try:
        current, forecast = await _fetch_weather(location), await _fetch_forecast(location)
        items = forecast.get("list", [])
        advisory = _spray_advisory(items)

        return {
            "location": location,
            "temperature_c": current["main"]["temp"],
            "feels_like_c": current["main"]["feels_like"],
            "humidity_pct": current["main"]["humidity"],
            "wind_speed_kmh": round(current["wind"]["speed"] * 3.6, 1),
            "description": current["weather"][0]["description"],
            "rain_1h_mm": current.get("rain", {}).get("1h", 0),
            "spray_advisory": advisory,
            "forecast_24h": [
                {
                    "time": item["dt_txt"],
                    "temp_c": item["main"]["temp"],
                    "rain_mm": item.get("rain", {}).get("3h", 0),
                    "wind_kmh": round(item["wind"]["speed"] * 3.6, 1),
                }
                for item in items[:4]
            ],
        }
    except httpx.HTTPStatusError as e:
        logger.error("weather_api_error", status=e.response.status_code, location=location)
        return {"error": f"Could not fetch weather for '{location}'. Check location name."}
    except Exception as e:
        logger.error("weather_tool_error", error=str(e))
        return {"error": "Weather service unavailable. Please try again."}
