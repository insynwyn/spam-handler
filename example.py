import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from spam_detector import BehavioralSpamDetector
from rate_limiter import SlidingWindowRateLimiter
from cache.memory_cache import MemoryCache

async def main():
    cache = MemoryCache()
    
    spam_detector = BehavioralSpamDetector(cache)
    rate_limiter = SlidingWindowRateLimiter(cache)
    
    user_id = "user123"
    
    print("=== Spam Detection Examples ===")
    
    test_contents = [
        "Hello, how are you today?",
        "BUY NOW!!! LIMITED TIME OFFER!!! CLICK HERE!!!",
        "Check out this cool website: http://example.com",
        "URGENT!!! You've won the lottery! Click here to claim your prize!",
        "Thanks for the help with my project."
    ]
    
    for content in test_contents:
        result = await spam_detector.is_spam(user_id, content)
        print(f"\nContent: '{content[:50]}...'")
        print(f"Is Spam: {result.is_spam}")
        print(f"Confidence: {result.confidence:.2f}")
        print(f"Reasons: {', '.join(result.reasons) if result.reasons else 'None'}")
        print(f"Risk Factors: {result.risk_factors}")
    
    print("\n=== Rate Limiting Examples ===")
    
    for i in range(5):
        result = await rate_limiter.is_allowed(user_id, "api_call", window_seconds=60, max_requests=3)
        print(f"\nRequest {i+1}:")
        print(f"Allowed: {result.allowed}")
        print(f"Current Count: {result.current_count}/{result.max_requests}")
        print(f"Reset Time: {result.reset_time}")
        
        if not result.allowed:
            print("Rate limit exceeded!")
            break
    
    print("\n=== User Profile ===")
    profile = await spam_detector.get_user_stats(user_id)
    print(f"Total Requests: {profile.total_requests}")
    print(f"Spam Score: {profile.spam_score:.2f}")
    print(f"Last Activity: {profile.last_activity}")
    
    await cache.close()

if __name__ == "__main__":
    asyncio.run(main())
