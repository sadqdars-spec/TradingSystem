"""Health check endpoints."""
from fastapi import APIRouter, HTTPException
from datetime import datetime
from app.config import settings

router = APIRouter()


@router.get("/health")
async def health_check():
    """Basic health check."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "environment": settings.environment,
    }


@router.get("/health/detailed")
async def detailed_health():
    """Detailed health check with component status."""
    from app.core.redis_client import get_redis
    
    components = {
        "api": "healthy",
        "redis": "unknown",
        "database": "unknown",
    }
    
    # Check Redis
    try:
        redis_client = await get_redis()
        await redis_client.ping()
        components["redis"] = "healthy"
    except Exception as e:
        components["redis"] = f"unhealthy: {str(e)}"
    
    # Check Database
    try:
        from app.core.database import engine
        async with engine.connect() as conn:
            await conn.execute("SELECT 1")
        components["database"] = "healthy"
    except Exception as e:
        components["database"] = f"unhealthy: {str(e)}"
    
    overall_healthy = all(
        status == "healthy" for status in components.values()
    )
    
    return {
        "status": "healthy" if overall_healthy else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "components": components,
    }