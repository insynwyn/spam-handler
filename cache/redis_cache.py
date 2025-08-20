import redis.asyncio as redis
from typing import Any, Optional, List
from .base import CacheInterface
import json
import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import config

class RedisCache(CacheInterface):
    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url or config.REDIS_URL
        self._redis: Optional[redis.Redis] = None
    
    async def _get_redis(self) -> redis.Redis:
        if self._redis is None:
            self._redis = redis.from_url(self.redis_url, decode_responses=True)
        return self._redis
    
    async def get(self, key: str) -> Optional[Any]:
        r = await self._get_redis()
        value = await r.get(key)
        if value is None:
            return None
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        r = await self._get_redis()
        if isinstance(value, (dict, list)):
            value = json.dumps(value)
        result = await r.set(key, value, ex=ttl)
        return result is True
    
    async def delete(self, key: str) -> bool:
        r = await self._get_redis()
        result = await r.delete(key)
        return result > 0
    
    async def exists(self, key: str) -> bool:
        r = await self._get_redis()
        result = await r.exists(key)
        return result > 0
    
    async def zadd(self, key: str, score: float, member: str) -> int:
        r = await self._get_redis()
        return await r.zadd(key, {member: score})
    
    async def zremrangebyscore(self, key: str, min_score: float, max_score: float) -> int:
        r = await self._get_redis()
        return await r.zremrangebyscore(key, min_score, max_score)
    
    async def zcard(self, key: str) -> int:
        r = await self._get_redis()
        return await r.zcard(key)
    
    async def zrange(self, key: str, start: int = 0, end: int = -1, withscores: bool = False) -> List:
        r = await self._get_redis()
        return await r.zrange(key, start, end, withscores=withscores)
    
    async def expire(self, key: str, seconds: int) -> bool:
        r = await self._get_redis()
        result = await r.expire(key, seconds)
        return result is True
    
    async def pipeline(self):
        r = await self._get_redis()
        return r.pipeline()
    
    async def close(self) -> None:
        if self._redis:
            await self._redis.close()
