"""Persistent farmer profile memory using PostgreSQL."""
import re
from typing import Any
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.farmer import Farmer, FarmProfile, Conversation
from app.core.logging import get_logger

logger = get_logger(__name__)

CROP_PATTERNS = re.compile(
    r"\b(tomatoes?|potatoes?|rice|wheat|cotton|maize|corn|onions?|chillis?|peppers?|"
    r"mangoes?|bananas?|sugarcane|soybeans?|groundnuts?|mustard|sunflower|turmeric|ginger)\b",
    re.IGNORECASE,
)
AREA_PATTERN = re.compile(r"(\d+(?:\.\d+)?)\s*(?:acre|acres|hectare|hectares|bigha)", re.IGNORECASE)
LOCATION_PATTERN = re.compile(r"\b(?:in|from|at|near)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", re.IGNORECASE)


async def get_or_create_farmer(session_id: str, db: AsyncSession) -> Farmer:
    result = await db.execute(select(Farmer).where(Farmer.session_id == session_id))
    farmer = result.scalar_one_or_none()
    if not farmer:
        farmer = Farmer(session_id=session_id)
        db.add(farmer)
        await db.flush()
    return farmer


async def extract_and_save_profile(
    session_id: str, message: str, db: AsyncSession
) -> dict[str, Any]:
    """Parse user message for farm details and persist them."""
    farmer = await get_or_create_farmer(session_id, db)
    extracted = {}

    crop_matches = CROP_PATTERNS.findall(message)
    for crop in set(c.lower() for c in crop_matches):
        existing = await db.execute(
            select(FarmProfile).where(
                FarmProfile.farmer_id == farmer.id,
                FarmProfile.crop == crop,
            )
        )
        if not existing.scalar_one_or_none():
            profile = FarmProfile(farmer_id=farmer.id, crop=crop)
            area_match = AREA_PATTERN.search(message)
            if area_match:
                profile.area_acres = float(area_match.group(1))
                extracted["area_acres"] = profile.area_acres
            db.add(profile)
            extracted["crops_added"] = extracted.get("crops_added", []) + [crop]

    loc_match = LOCATION_PATTERN.search(message)
    if loc_match and not farmer.location:
        farmer.location = loc_match.group(1)
        extracted["location"] = farmer.location

    if extracted:
        logger.info("profile_extracted", session_id=session_id, data=extracted)

    return extracted


async def get_farmer_context(session_id: str, db: AsyncSession) -> dict[str, Any]:
    """Load full farmer profile for injection into agent context."""
    result = await db.execute(select(Farmer).where(Farmer.session_id == session_id))
    farmer = result.scalar_one_or_none()
    if not farmer:
        return {}

    profiles_result = await db.execute(
        select(FarmProfile).where(FarmProfile.farmer_id == farmer.id)
    )
    profiles = profiles_result.scalars().all()

    return {
        "farmer_name": farmer.name,
        "location": farmer.location,
        "state": farmer.state,
        "crops": [
            {
                "crop": p.crop,
                "area_acres": p.area_acres,
                "soil_type": p.soil_type,
                "irrigation": p.irrigation_type,
            }
            for p in profiles
        ],
    }


async def save_message(
    session_id: str, role: str, content: str, db: AsyncSession, tool_calls: list = None
) -> None:
    farmer = await get_or_create_farmer(session_id, db)
    msg = Conversation(
        farmer_id=farmer.id,
        role=role,
        content=content,
        tool_calls=tool_calls or [],
    )
    db.add(msg)


async def get_conversation_history(
    session_id: str, db: AsyncSession, limit: int = 20
) -> list[dict]:
    result = await db.execute(select(Farmer).where(Farmer.session_id == session_id))
    farmer = result.scalar_one_or_none()
    if not farmer:
        return []

    msgs_result = await db.execute(
        select(Conversation)
        .where(Conversation.farmer_id == farmer.id)
        .order_by(Conversation.created_at.desc())
        .limit(limit)
    )
    msgs = list(reversed(msgs_result.scalars().all()))
    return [{"role": m.role, "content": m.content} for m in msgs]
