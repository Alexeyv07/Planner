import hashlib
import json
import logging
from typing import Any, Optional

import redis.asyncio as aioredis

from src.app.core.config import settings
from src.app.cache.keys import make_cache_index_key


class RedisCache:

    def __init__(self):
        self.client: Optional[aioredis.Redis] = None

    async def connect(self):
        self.client = aioredis.from_url(settings.REDIS_URL)

    async def disconnect(self):
        if self.client:
            await self.client.aclose()

    def _make_key(self, user_id: str, method: str, path: str, query_params: dict) -> str:
        sorted_params = sorted(query_params.items())
        query_str = "&".join(f"{k}={v}" for k, v in sorted_params)
        query_hash = hashlib.sha256(query_str.encode()).hexdigest()[:16]

        return f"cache:{settings.APP_ENV}:{user_id}:{method}:{path}:{query_hash}"

    async def get(self, key: str) -> Optional[dict]:
        if not settings.CACHE_ENABLED or not self.client:
            return None

        try:
            cached = await self.client.get(key)
            return json.loads(cached) if cached else None
        except Exception:
            return None

    async def set(self, key: str, value: dict, ttl: int, user_id: str, resource: str = "tasks"):
        if not settings.CACHE_ENABLED or not self.client:
            return

        try:
            value_json = json.dumps(value)
            if len(value_json) > settings.CACHE_MAX_BYTES:
                return

            pipeline = self.client.pipeline()
            await pipeline.setex(key, ttl, value_json)

            index_key = make_cache_index_key(user_id, resource)
            await pipeline.sadd(index_key, key)
            await pipeline.expire(index_key, ttl)

            await pipeline.execute()
        except Exception:
            pass

    async def invalidate_user_cache(self, user_id: str, resource: str = "tasks"):
        if not self.client:
            return

        try:
            index_key = make_cache_index_key(user_id, resource)
            cache_keys = await self.client.smembers(index_key)

            if cache_keys:
                pipeline = self.client.pipeline()
                for cache_key in cache_keys:
                    await pipeline.delete(cache_key)
                await pipeline.delete(index_key)
                await pipeline.execute()
        except Exception as e:
            logger = logging.getLogger("cache")
            logger.error(f"Cache invalidation failed: {e}")


cache = RedisCache()
