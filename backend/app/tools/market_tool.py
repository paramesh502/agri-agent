"""Market price tool using data.gov.in Agmarknet API."""
import httpx
from typing import Any
from statistics import mean
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()

# data.gov.in resource ID for Agmarknet daily arrivals and prices
AGMARKNET_RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"


async def get_market_prices(crop: str, state: str = "") -> dict[str, Any]:
    """Fetch mandi prices for a crop from data.gov.in Agmarknet dataset."""
    params: dict[str, Any] = {
        "api-key": settings.data_gov_api_key,
        "format": "json",
        "filters[Commodity]": crop.title(),
        "limit": 50,
    }
    if state:
        params["filters[State]"] = state.title()

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE_ID}",
                params=params,
            )
            resp.raise_for_status()
            data = resp.json()

        records = data.get("records", [])
        if not records:
            return {
                "crop": crop,
                "message": f"No price data found for {crop}. Try a different crop name or state.",
            }

        prices = []
        for r in records:
            try:
                prices.append({
                    "market": r.get("Market", ""),
                    "district": r.get("District", ""),
                    "state": r.get("State", ""),
                    "variety": r.get("Variety", ""),
                    "min_price": float(r.get("Min Price", 0)),
                    "max_price": float(r.get("Max Price", 0)),
                    "modal_price": float(r.get("Modal Price", 0)),
                    "date": r.get("Arrival Date", ""),
                })
            except (ValueError, TypeError):
                continue

        modal_prices = [p["modal_price"] for p in prices if p["modal_price"] > 0]
        return {
            "crop": crop,
            "state_filter": state or "All India",
            "records_count": len(prices),
            "avg_modal_price_per_quintal": round(mean(modal_prices), 2) if modal_prices else 0,
            "min_observed": min(modal_prices) if modal_prices else 0,
            "max_observed": max(modal_prices) if modal_prices else 0,
            "top_markets": prices[:10],
        }

    except httpx.HTTPStatusError as e:
        logger.error("market_api_error", status=e.response.status_code)
        return {"error": "Market data service error. Please try again."}
    except Exception as e:
        logger.error("market_tool_error", error=str(e))
        return {"error": "Market data unavailable. Please try again."}
