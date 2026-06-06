from fastapi import APIRouter, Query
from app.tools.weather_tool import get_weather_data

router = APIRouter(prefix="/weather", tags=["weather"])


@router.get("/{location}")
async def get_weather(location: str):
    return await get_weather_data(location)
