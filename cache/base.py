from abc import ABC, abstractmethod
from typing import Any, Optional, List, Dict
from datetime import datetime

class CacheInterface(ABC):
    
    @abstractmethod
    async def get(self, key: str) -> Optional[Any]:
        pass
    
    @abstractmethod
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        pass
    
    @abstractmethod
    async def delete(self, key: str) -> bool:
        pass
    
    @abstractmethod
    async def exists(self, key: str) -> bool:
        pass
    
    @abstractmethod
    async def zadd(self, key: str, score: float, member: str) -> int:
        pass
    
    @abstractmethod
    async def zremrangebyscore(self, key: str, min_score: float, max_score: float) -> int:
        pass
    
    @abstractmethod
    async def zcard(self, key: str) -> int:
        pass
    
    @abstractmethod
    async def zrange(self, key: str, start: int = 0, end: int = -1, withscores: bool = False) -> List:
        pass
    
    @abstractmethod
    async def expire(self, key: str, seconds: int) -> bool:
        pass
    
    @abstractmethod
    async def pipeline(self):
        pass
    
    @abstractmethod
    async def close(self) -> None:
        pass
