import time
import uuid
from typing import Optional
from datetime import datetime, timedelta
from cache.base import CacheInterface
from models import RateLimitRequest, RateLimitResult
from config import config

class SlidingWindowRateLimiter:
    def __init__(self, cache: CacheInterface):
        self.cache = cache
    
    def _get_key(self, user_id: str, action_type: str) -> str:
        return f"rate_limit:{user_id}:{action_type}"
    
    async def is_allowed(
        self, 
        user_id: str, 
        action_type: str = "default",
        window_seconds: Optional[int] = None,
        max_requests: Optional[int] = None
    ) -> RateLimitResult:
        window_seconds = window_seconds or config.RATE_LIMIT_WINDOW_SECONDS
        max_requests = max_requests or config.RATE_LIMIT_MAX_REQUESTS
        
        key = self._get_key(user_id, action_type)
        now = time.time()
        window_start = now - window_seconds
        
        await self.cache.zremrangebyscore(key, 0, window_start)
        
        current_count = await self.cache.zcard(key)
        
        allowed = current_count < max_requests
        
        if allowed:
            request_id = str(uuid.uuid4())
            await self.cache.zadd(key, now, request_id)
            await self.cache.expire(key, window_seconds + 60)
            current_count += 1
        
        reset_time = datetime.utcnow() + timedelta(seconds=window_seconds)
        
        return RateLimitResult(
            allowed=allowed,
            current_count=current_count,
            max_requests=max_requests,
            window_seconds=window_seconds,
            reset_time=reset_time
        )
    
    async def get_current_usage(
        self, 
        user_id: str, 
        action_type: str = "default",
        window_seconds: Optional[int] = None
    ) -> int:
        window_seconds = window_seconds or config.RATE_LIMIT_WINDOW_SECONDS
        key = self._get_key(user_id, action_type)
        now = time.time()
        window_start = now - window_seconds
        
        await self.cache.zremrangebyscore(key, 0, window_start)
        return await self.cache.zcard(key)
    
    async def reset_user_limit(self, user_id: str, action_type: str = "default") -> bool:
        key = self._get_key(user_id, action_type)
        return await self.cache.delete(key)
    
    async def get_request_timestamps(
        self, 
        user_id: str, 
        action_type: str = "default",
        window_seconds: Optional[int] = None
    ) -> list:
        window_seconds = window_seconds or config.RATE_LIMIT_WINDOW_SECONDS
        key = self._get_key(user_id, action_type)
        now = time.time()
        window_start = now - window_seconds
        
        await self.cache.zremrangebyscore(key, 0, window_start)
        
        results = await self.cache.zrange(key, 0, -1, withscores=True)
        
        timestamps = []
        for i in range(0, len(results), 2):
            if i + 1 < len(results):
                timestamps.append(results[i + 1])
        
        return sorted(timestamps)
