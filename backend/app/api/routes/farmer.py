from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.database import get_db
from app.models.farmer import Farmer, FarmProfile
from app.memory.farmer_memory import get_farmer_context

router = APIRouter(prefix="/farmer", tags=["farmer"])


class ProfileUpdate(BaseModel):
    session_id: str
    name: Optional[str] = None
    location: Optional[str] = None
    state: Optional[str] = None
    district: Optional[str] = None


class CropAdd(BaseModel):
    session_id: str
    crop: str
    area_acres: Optional[float] = None
    soil_type: Optional[str] = None
    irrigation_type: Optional[str] = None
    season: Optional[str] = None


@router.get("/profile/{session_id}")
async def get_profile(session_id: str, db: AsyncSession = Depends(get_db)):
    context = await get_farmer_context(session_id, db)
    return {"session_id": session_id, "profile": context}


@router.put("/profile")
async def update_profile(data: ProfileUpdate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Farmer).where(Farmer.session_id == data.session_id))
    farmer = result.scalar_one_or_none()
    if not farmer:
        farmer = Farmer(session_id=data.session_id)
        db.add(farmer)

    if data.name:
        farmer.name = data.name
    if data.location:
        farmer.location = data.location
    if data.state:
        farmer.state = data.state
    if data.district:
        farmer.district = data.district

    await db.flush()
    return {"message": "Profile updated", "session_id": data.session_id}


@router.post("/crop")
async def add_crop(data: CropAdd, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Farmer).where(Farmer.session_id == data.session_id))
    farmer = result.scalar_one_or_none()
    if not farmer:
        farmer = Farmer(session_id=data.session_id)
        db.add(farmer)
        await db.flush()

    profile = FarmProfile(
        farmer_id=farmer.id,
        crop=data.crop.lower(),
        area_acres=data.area_acres,
        soil_type=data.soil_type,
        irrigation_type=data.irrigation_type,
        season=data.season,
    )
    db.add(profile)
    return {"message": f"Crop '{data.crop}' added to profile"}
