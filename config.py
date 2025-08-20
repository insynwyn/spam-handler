import os
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

class Config:
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    SPAM_DETECTION_THRESHOLD: float = float(os.getenv("SPAM_DETECTION_THRESHOLD", "0.7"))
    RATE_LIMIT_WINDOW_SECONDS: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "3600"))
    RATE_LIMIT_MAX_REQUESTS: int = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "100"))
    
    @classmethod
    def get_redis_connection_params(cls) -> dict:
        url = cls.REDIS_URL
        if url.startswith("redis://"):
            return {"url": url}
        return {"host": "localhost", "port": 6379, "db": 0}

config = Config()
