"""Redis client for caching and streaming."""
import json
from typing import Optional, Any
import redis.asyncio as redis
from app.config import settings
from app.utils.structured_logging import get_logger

logger = get_logger(__name__)

# Global Redis client
redis_client: Optional[redis.Redis] = None


async def init_redis():
    """Initialize Redis connection."""
    global redis_client
    redis_client = redis.from_url(
        settings.redis_url,
        encoding="utf-8",
        decode_responses=True
    )
    await redis_client.ping()
    logger.info("Redis connected successfully")


async def close_redis():
    """Close Redis connection."""
    if redis_client:
        await redis_client.close()
        logger.info("Redis connection closed")


async def get_redis() -> redis.Redis:
    """Get Redis client."""
    if redis_client is None:
        await init_redis()
    return redis_client


async def cache_set(key: str, value: Any, ttl: int = 3600):
    """Set cache value."""
    client = await get_redis()
    await client.setex(key, ttl, json.dumps(value))


async def cache_get(key: str) -> Optional[Any]:
    """Get cache value."""
    client = await get_redis()
    value = await client.get(key)
    return json.loads(value) if value else None