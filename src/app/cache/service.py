from typing import Optional, Dict, Any

from src.app.cache.redis import RedisCache
from src.app.cache.keys import make_cache_key


async def get_cached_response(
    cache_service: RedisCache,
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
    cached = await cache_service.get(cache_key)
    return cached, cached is not None


async def set_cached_response(
    cache_service: RedisCache,
    user_id: str,
    method: str,
    path: str,
    query_params: Dict[str, Any],
    value: dict,
    ttl: int,
    resource: str = "tasks"
):
    cache_key = make_cache_key(user_id, method, path, query_params)
    await cache_service.set(cache_key, value, ttl, user_id, resource)


async def invalidate_user_cache(
    cache_service: RedisCache,
    user_id: str,
    resource: str = "tasks"
):
    await cache_service.invalidate_user_cache(user_id, resource)