import time
from collections import defaultdict
from typing import Dict, List
from app.config import settings

class InMemoryRateLimiter:
    """Sliding-window rate limiter per client IP address."""
    
    def __init__(self, requests_per_minute: int = None):
        self.limit = requests_per_minute or settings.RATE_LIMIT_PER_MINUTE
        self.window_seconds = 60
        self.requests: Dict[str, List[float]] = defaultdict(list)
        self.blocked_count = 0

    def is_allowed(self, client_ip: str) -> bool:
        now = time.time()
        client_history = self.requests[client_ip]
        
        # Filter out timestamps outside the sliding window
        valid_timestamps = [ts for ts in client_history if now - ts < self.window_seconds]
        self.requests[client_ip] = valid_timestamps
        
        if len(valid_timestamps) >= self.limit:
            self.blocked_count += 1
            return False
            
        self.requests[client_ip].append(now)
        return True

    def get_blocked_count(self) -> int:
        return self.blocked_count

rate_limiter = InMemoryRateLimiter()
