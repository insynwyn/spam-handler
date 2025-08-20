import re
import time
from typing import Dict, List, Optional
from datetime import datetime, timedelta
from cache.base import CacheInterface
from models import SpamCheckRequest, SpamCheckResult, UserBehaviorProfile
from config import config

class BehavioralSpamDetector:
    def __init__(self, cache: CacheInterface):
        self.cache = cache
        self.spam_patterns = [
            r'\b(?:buy now|click here|limited time|act fast|urgent|free money)\b',
            r'\b(?:viagra|cialis|pharmacy|pills)\b',
            r'\b(?:lottery|winner|congratulations|prize)\b',
            r'(?:http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+)',
        ]
        self.compiled_patterns = [re.compile(pattern, re.IGNORECASE) for pattern in self.spam_patterns]
    
    def _get_profile_key(self, user_id: str) -> str:
        return f"user_profile:{user_id}"
    
    def _get_content_key(self, user_id: str) -> str:
        return f"user_content:{user_id}"
    
    async def _get_user_profile(self, user_id: str) -> UserBehaviorProfile:
        key = self._get_profile_key(user_id)
        profile_data = await self.cache.get(key)
        
        if profile_data:
            return UserBehaviorProfile(**profile_data)
        else:
            return UserBehaviorProfile(user_id=user_id)
    
    async def _save_user_profile(self, profile: UserBehaviorProfile) -> None:
        key = self._get_profile_key(profile.user_id)
        await self.cache.set(key, profile.dict(), ttl=86400 * 30)
    
    async def _analyze_content_patterns(self, content: str) -> Dict[str, float]:
        risk_factors = {}
        
        content_lower = content.lower()
        
        spam_pattern_matches = 0
        for pattern in self.compiled_patterns:
            if pattern.search(content):
                spam_pattern_matches += 1
        
        if spam_pattern_matches > 0:
            risk_factors["spam_keywords"] = min(spam_pattern_matches * 0.3, 1.0)
        
        if len(re.findall(r'[A-Z]', content)) / max(len(content), 1) > 0.5:
            risk_factors["excessive_caps"] = 0.4
        
        exclamation_count = content.count('!')
        if exclamation_count > 3:
            risk_factors["excessive_exclamation"] = min(exclamation_count * 0.1, 0.5)
        
        url_count = len(re.findall(r'http[s]?://', content))
        if url_count > 2:
            risk_factors["multiple_urls"] = min(url_count * 0.2, 0.6)
        
        repeated_chars = len(re.findall(r'(.)\1{3,}', content))
        if repeated_chars > 0:
            risk_factors["repeated_characters"] = min(repeated_chars * 0.15, 0.4)
        
        if len(content) < 10:
            risk_factors["too_short"] = 0.2
        elif len(content) > 1000:
            risk_factors["too_long"] = 0.3
        
        return risk_factors
    
    async def _analyze_behavioral_patterns(self, user_id: str, profile: UserBehaviorProfile) -> Dict[str, float]:
        risk_factors = {}
        
        content_key = self._get_content_key(user_id)
        now = time.time()
        
        recent_requests = await self.cache.zrange(
            content_key, 0, -1, withscores=True
        )
        
        recent_count = 0
        for i in range(1, len(recent_requests), 2):
            if i < len(recent_requests) and now - recent_requests[i] < 300:
                recent_count += 1
        
        if recent_count > 10:
            risk_factors["high_frequency"] = min(recent_count * 0.05, 0.8)
        
        if profile.spam_score > 0.5:
            risk_factors["historical_spam"] = profile.spam_score * 0.6
        
        if profile.total_requests > 0:
            spam_ratio = profile.spam_score
            if spam_ratio > 0.3:
                risk_factors["spam_history"] = spam_ratio * 0.5
        
        if profile.last_activity:
            time_since_last = (datetime.utcnow() - profile.last_activity).total_seconds()
            if time_since_last < 60:
                risk_factors["rapid_succession"] = 0.4
        
        return risk_factors
    
    async def is_spam(
        self, 
        user_id: str, 
        content: str, 
        metadata: Optional[Dict] = None
    ) -> SpamCheckResult:
        metadata = metadata or {}
        
        profile = await self._get_user_profile(user_id)
        
        content_risks = await self._analyze_content_patterns(content)
        behavioral_risks = await self._analyze_behavioral_patterns(user_id, profile)
        
        all_risk_factors = {**content_risks, **behavioral_risks}
        
        total_risk = sum(all_risk_factors.values())
        confidence = min(total_risk, 1.0)
        
        is_spam = confidence >= config.SPAM_DETECTION_THRESHOLD
        
        reasons = []
        if is_spam:
            if "spam_keywords" in all_risk_factors:
                reasons.append("Contains spam keywords")
            if "excessive_caps" in all_risk_factors:
                reasons.append("Excessive capital letters")
            if "high_frequency" in all_risk_factors:
                reasons.append("High frequency posting")
            if "historical_spam" in all_risk_factors:
                reasons.append("Historical spam behavior")
            if "multiple_urls" in all_risk_factors:
                reasons.append("Multiple URLs detected")
        
        profile.total_requests += 1
        profile.last_activity = datetime.utcnow()
        
        if is_spam:
            profile.spam_score = min(profile.spam_score + 0.1, 1.0)
        else:
            profile.spam_score = max(profile.spam_score - 0.02, 0.0)
        
        await self._save_user_profile(profile)
        
        content_key = self._get_content_key(user_id)
        request_id = profile.generate_request_id()
        await self.cache.zadd(content_key, time.time(), request_id)
        await self.cache.expire(content_key, 3600)
        
        return SpamCheckResult(
            is_spam=is_spam,
            confidence=confidence,
            reasons=reasons,
            risk_factors=all_risk_factors
        )
    
    async def get_user_stats(self, user_id: str) -> UserBehaviorProfile:
        return await self._get_user_profile(user_id)
    
    async def reset_user_profile(self, user_id: str) -> bool:
        profile_key = self._get_profile_key(user_id)
        content_key = self._get_content_key(user_id)
        
        deleted_profile = await self.cache.delete(profile_key)
        deleted_content = await self.cache.delete(content_key)
        
        return deleted_profile or deleted_content
