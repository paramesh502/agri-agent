from fastapi import APIRouter, Query
from typing import Optional
from app.tools.market_tool import get_market_prices

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/prices")
async def get_prices(crop: str = Query(...), state: Optional[str] = Query(None, default="")):
    return await get_market_prices(crop, state or "")
