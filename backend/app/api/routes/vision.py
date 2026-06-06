from fastapi import APIRouter, UploadFile, File, HTTPException
from app.vision.disease_detector import analyze_crop_image

router = APIRouter(prefix="/vision", tags=["vision"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_SIZE_MB = 10


@router.post("/analyze")
async def analyze_image(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, and WebP images are supported.")

    contents = await file.read()
    if len(contents) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"Image too large. Max {MAX_SIZE_MB}MB.")

    result = await analyze_crop_image(contents, file.content_type)

    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    return result
