from typing import Optional

from fastapi import Request

from src.app.cache.redis import cache
from src.app.core.config import settings


async def get_cached_response(
        request: Request,
        cache_key: str,
        ttl: int,
        force_refresh: bool = False
) -> tuple[Optional[dict], bool]:
    if force_refresh:
        return None, False

    cached = await cache.get(cache_key)
    return cached, cached is not None


async def set_cached_response(cache_key: str, value: dict, ttl: int):
    await cache.set(cache_key, value, ttl)
