"""Metrics endpoints."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/metrics/system")
async def get_system_metrics():
    """Get system metrics."""
    return {
        "status": "operational",
        "message": "Metrics endpoint - coming soon"
    }