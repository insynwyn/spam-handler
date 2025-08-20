import pytest
import asyncio
import time
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rate_limiter import SlidingWindowRateLimiter
from cache.memory_cache import MemoryCache

@pytest.mark.asyncio
async def test_rate_limiter_basic():
    cache = MemoryCache()
    rate_limiter = SlidingWindowRateLimiter(cache)
    
    user_id = "test_user"
    
    result1 = await rate_limiter.is_allowed(user_id, "test", window_seconds=60, max_requests=3)
    assert result1.allowed is True
    assert result1.current_count == 1
    
    result2 = await rate_limiter.is_allowed(user_id, "test", window_seconds=60, max_requests=3)
    assert result2.allowed is True
    assert result2.current_count == 2
    
    result3 = await rate_limiter.is_allowed(user_id, "test", window_seconds=60, max_requests=3)
    assert result3.allowed is True
    assert result3.current_count == 3
    
    result4 = await rate_limiter.is_allowed(user_id, "test", window_seconds=60, max_requests=3)
    assert result4.allowed is False
    assert result4.current_count == 3

@pytest.mark.asyncio
async def test_rate_limiter_sliding_window():
    cache = MemoryCache()
    rate_limiter = SlidingWindowRateLimiter(cache)
    
    user_id = "test_user_sliding"
    
    for i in range(3):
        result = await rate_limiter.is_allowed(user_id, "test", window_seconds=2, max_requests=3)
        assert result.allowed is True
    
    result = await rate_limiter.is_allowed(user_id, "test", window_seconds=2, max_requests=3)
    assert result.allowed is False
    
    await asyncio.sleep(2.1)
    
    result = await rate_limiter.is_allowed(user_id, "test", window_seconds=2, max_requests=3)
    assert result.allowed is True

@pytest.mark.asyncio
async def test_rate_limiter_different_actions():
    cache = MemoryCache()
    rate_limiter = SlidingWindowRateLimiter(cache)
    
    user_id = "test_user_actions"
    
    for i in range(3):
        result1 = await rate_limiter.is_allowed(user_id, "action1", window_seconds=60, max_requests=3)
        result2 = await rate_limiter.is_allowed(user_id, "action2", window_seconds=60, max_requests=3)
        assert result1.allowed is True
        assert result2.allowed is True
    
    result1 = await rate_limiter.is_allowed(user_id, "action1", window_seconds=60, max_requests=3)
    result2 = await rate_limiter.is_allowed(user_id, "action2", window_seconds=60, max_requests=3)
    assert result1.allowed is False
    assert result2.allowed is False

@pytest.mark.asyncio
async def test_get_current_usage():
    cache = MemoryCache()
    rate_limiter = SlidingWindowRateLimiter(cache)
    
    user_id = "test_user_usage"
    
    usage = await rate_limiter.get_current_usage(user_id, "test", window_seconds=60)
    assert usage == 0
    
    await rate_limiter.is_allowed(user_id, "test", window_seconds=60, max_requests=5)
    await rate_limiter.is_allowed(user_id, "test", window_seconds=60, max_requests=5)
    
    usage = await rate_limiter.get_current_usage(user_id, "test", window_seconds=60)
    assert usage == 2

@pytest.mark.asyncio
async def test_reset_user_limit():
    cache = MemoryCache()
    rate_limiter = SlidingWindowRateLimiter(cache)
    
    user_id = "test_user_reset"
    
    for i in range(3):
        await rate_limiter.is_allowed(user_id, "test", window_seconds=60, max_requests=3)
    
    usage_before = await rate_limiter.get_current_usage(user_id, "test", window_seconds=60)
    assert usage_before == 3
    
    await rate_limiter.reset_user_limit(user_id, "test")
    
    usage_after = await rate_limiter.get_current_usage(user_id, "test", window_seconds=60)
    assert usage_after == 0
