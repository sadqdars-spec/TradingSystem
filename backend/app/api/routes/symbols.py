"""Symbol management endpoints."""
from fastapi import APIRouter

router = APIRouter()


@router.get("/symbols")
async def list_symbols():
    """List all monitored symbols."""
    return {
        "symbols": ["BTCUSDT", "ETHUSDT"],
        "message": "Symbols endpoint - coming soon"
    }