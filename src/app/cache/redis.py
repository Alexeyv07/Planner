import hashlib
import json
from typing import Any, Optional

import redis.asyncio as aioredis

from src.app.core.config import settings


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

    async def set(self, key: str, value: dict, ttl: int):
        if not settings.CACHE_ENABLED or not self.client:
            return

        try:
            await self.client.setex(key, ttl, json.dumps(value))
        except Exception:
            pass


cache = RedisCache()
