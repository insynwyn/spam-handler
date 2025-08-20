import asyncio
from typing import Any, Optional, List, Dict, Tuple
from datetime import datetime, timedelta
from .base import CacheInterface
import json

class MemoryCache(CacheInterface):
    def __init__(self):
        self._data: Dict[str, Tuple[Any, Optional[datetime]]] = {}
        self._zsets: Dict[str, Dict[str, float]] = {}
        self._lock = asyncio.Lock()
    
    async def _cleanup_expired(self):
        now = datetime.utcnow()
        expired_keys = []
        for key, (value, expiry) in self._data.items():
            if expiry and now > expiry:
                expired_keys.append(key)
        for key in expired_keys:
            del self._data[key]
    
    async def get(self, key: str) -> Optional[Any]:
        async with self._lock:
            await self._cleanup_expired()
            if key in self._data:
                value, expiry = self._data[key]
                if expiry is None or datetime.utcnow() <= expiry:
                    return value
                else:
                    del self._data[key]
            return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        async with self._lock:
            expiry = None
            if ttl:
                expiry = datetime.utcnow() + timedelta(seconds=ttl)
            self._data[key] = (value, expiry)
            return True
    
    async def delete(self, key: str) -> bool:
        async with self._lock:
            if key in self._data:
                del self._data[key]
                return True
            if key in self._zsets:
                del self._zsets[key]
                return True
            return False
    
    async def exists(self, key: str) -> bool:
        async with self._lock:
            await self._cleanup_expired()
            return key in self._data or key in self._zsets
    
    async def zadd(self, key: str, score: float, member: str) -> int:
        async with self._lock:
            if key not in self._zsets:
                self._zsets[key] = {}
            old_exists = member in self._zsets[key]
            self._zsets[key][member] = score
            return 0 if old_exists else 1
    
    async def zremrangebyscore(self, key: str, min_score: float, max_score: float) -> int:
        async with self._lock:
            if key not in self._zsets:
                return 0
            
            to_remove = []
            for member, score in self._zsets[key].items():
                if min_score <= score <= max_score:
                    to_remove.append(member)
            
            for member in to_remove:
                del self._zsets[key][member]
            
            return len(to_remove)
    
    async def zcard(self, key: str) -> int:
        async with self._lock:
            if key not in self._zsets:
                return 0
            return len(self._zsets[key])
    
    async def zrange(self, key: str, start: int = 0, end: int = -1, withscores: bool = False) -> List:
        async with self._lock:
            if key not in self._zsets:
                return []
            
            items = sorted(self._zsets[key].items(), key=lambda x: x[1])
            
            if end == -1:
                end = len(items)
            else:
                end = min(end + 1, len(items))
            
            start = max(0, start)
            items = items[start:end]
            
            if withscores:
                result = []
                for member, score in items:
                    result.extend([member, score])
                return result
            else:
                return [member for member, score in items]
    
    async def expire(self, key: str, seconds: int) -> bool:
        async with self._lock:
            if key in self._data:
                value, _ = self._data[key]
                expiry = datetime.utcnow() + timedelta(seconds=seconds)
                self._data[key] = (value, expiry)
                return True
            return False
    
    async def pipeline(self):
        return MemoryPipeline(self)
    
    async def close(self) -> None:
        pass

class MemoryPipeline:
    def __init__(self, cache: MemoryCache):
        self.cache = cache
        self.commands = []
    
    def zadd(self, key: str, mapping: Dict[str, float]):
        for member, score in mapping.items():
            self.commands.append(('zadd', key, score, member))
        return self
    
    def zremrangebyscore(self, key: str, min_score: float, max_score: float):
        self.commands.append(('zremrangebyscore', key, min_score, max_score))
        return self
    
    async def execute(self):
        results = []
        for cmd in self.commands:
            if cmd[0] == 'zadd':
                result = await self.cache.zadd(cmd[1], cmd[2], cmd[3])
                results.append(result)
            elif cmd[0] == 'zremrangebyscore':
                result = await self.cache.zremrangebyscore(cmd[1], cmd[2], cmd[3])
                results.append(result)
        return results
