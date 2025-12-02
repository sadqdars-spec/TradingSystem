"""Model training endpoints."""
from fastapi import APIRouter

router = APIRouter()


@router.post("/training/train")
async def trigger_training():
    """Trigger model training."""
    return {
        "status": "queued",
        "message": "Training endpoint - coming soon"
    }