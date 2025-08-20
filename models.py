from typing import Dict, Any, Optional, List
from pydantic import BaseModel
from datetime import datetime
import uuid

class SpamCheckRequest(BaseModel):
    user_id: str
    content: str
    metadata: Dict[str, Any] = {}
    timestamp: Optional[datetime] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()

class SpamCheckResult(BaseModel):
    is_spam: bool
    confidence: float
    reasons: List[str] = []
    risk_factors: Dict[str, float] = {}

class RateLimitRequest(BaseModel):
    user_id: str
    action_type: str = "default"
    window_seconds: Optional[int] = None
    max_requests: Optional[int] = None
    
class RateLimitResult(BaseModel):
    allowed: bool
    current_count: int
    max_requests: int
    window_seconds: int
    reset_time: datetime

class UserBehaviorProfile(BaseModel):
    user_id: str
    total_requests: int = 0
    spam_score: float = 0.0
    last_activity: Optional[datetime] = None
    behavior_patterns: Dict[str, Any] = {}
    
    def generate_request_id(self) -> str:
        return str(uuid.uuid4())
