import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from spam_detector import BehavioralSpamDetector
from cache.memory_cache import MemoryCache

@pytest.mark.asyncio
async def test_spam_detector_clean_content():
    cache = MemoryCache()
    detector = BehavioralSpamDetector(cache)
    
    result = await detector.is_spam("user1", "Hello, how are you today?")
    assert result.is_spam is False
    assert result.confidence < 0.7

@pytest.mark.asyncio
async def test_spam_detector_obvious_spam():
    cache = MemoryCache()
    detector = BehavioralSpamDetector(cache)
    
    spam_content = "BUY NOW!!! LIMITED TIME OFFER!!! CLICK HERE!!! FREE MONEY!!!"
    result = await detector.is_spam("user2", spam_content)
    assert result.is_spam is True
    assert result.confidence >= 0.7
    assert len(result.reasons) > 0

@pytest.mark.asyncio
async def test_spam_detector_url_spam():
    cache = MemoryCache()
    detector = BehavioralSpamDetector(cache)
    
    spam_content = "Check out these sites: http://spam1.com http://spam2.com http://spam3.com"
    result = await detector.is_spam("user3", spam_content)
    assert "multiple_urls" in result.risk_factors

@pytest.mark.asyncio
async def test_spam_detector_caps_spam():
    cache = MemoryCache()
    detector = BehavioralSpamDetector(cache)
    
    spam_content = "THIS IS ALL CAPS AND VERY ANNOYING TO READ"
    result = await detector.is_spam("user4", spam_content)
    assert "excessive_caps" in result.risk_factors

@pytest.mark.asyncio
async def test_spam_detector_behavioral_learning():
    cache = MemoryCache()
    detector = BehavioralSpamDetector(cache)
    
    user_id = "learning_user"
    
    profile_before = await detector.get_user_stats(user_id)
    assert profile_before.spam_score == 0.0
    
    spam_content = "BUY NOW!!! URGENT!!! CLICK HERE!!!"
    await detector.is_spam(user_id, spam_content)
    
    profile_after = await detector.get_user_stats(user_id)
    assert profile_after.spam_score > 0.0
    assert profile_after.total_requests == 1

@pytest.mark.asyncio
async def test_spam_detector_profile_reset():
    cache = MemoryCache()
    detector = BehavioralSpamDetector(cache)
    
    user_id = "reset_user"
    
    await detector.is_spam(user_id, "BUY NOW!!!")
    profile_before = await detector.get_user_stats(user_id)
    assert profile_before.total_requests > 0
    
    await detector.reset_user_profile(user_id)
    profile_after = await detector.get_user_stats(user_id)
    assert profile_after.total_requests == 0
    assert profile_after.spam_score == 0.0

@pytest.mark.asyncio
async def test_spam_detector_repeated_characters():
    cache = MemoryCache()
    detector = BehavioralSpamDetector(cache)
    
    spam_content = "Hellooooooo thereeeeee!!!!!!"
    result = await detector.is_spam("user5", spam_content)
    assert "repeated_characters" in result.risk_factors

@pytest.mark.asyncio
async def test_spam_detector_content_length():
    cache = MemoryCache()
    detector = BehavioralSpamDetector(cache)
    
    short_content = "Hi"
    result_short = await detector.is_spam("user6", short_content)
    assert "too_short" in result_short.risk_factors
    
    long_content = "A" * 1500
    result_long = await detector.is_spam("user7", long_content)
    assert "too_long" in result_long.risk_factors
