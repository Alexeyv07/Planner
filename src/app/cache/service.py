from typing import Optional, Dict, Any

from fastapi import Request

from src.app.cache.redis import cache
from src.app.cache.keys import make_cache_key
from src.app.core.config import settings


async def get_cached_response(
    request: Request,
    user_id: str,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    ttl: int,
    force_refresh: bool = False
) -> tuple[Optional[dict], bool]:
    if force_refresh:
        return None, False

    cache_key = make_cache_key(user_id, method, path, query_params)
    cached = await cache.get(cache_key)
    return cached, cached is not None


async def set_cached_response(
    user_id: str,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    value: dict,
    ttl: int,
    resource: str = "tasks"
):
    cache_key = make_cache_key(user_id, method, path, query_params)
    await cache.set(cache_key, value, ttl, user_id, resource)


async def invalidate_user_cache(user_id: str, resource: str = "tasks"):
    await cache.invalidate_user_cache(user_id, resource)