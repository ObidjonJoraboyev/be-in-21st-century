import time
from collections import defaultdict
import bot.config as config

class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # In-memory store: user_id -> list of timestamps
        self.user_requests = defaultdict(list)

    def is_allowed(self, user_id: int) -> bool:
        """Check if user is allowed to send a message based on sliding window limits."""
        current_time = time.time()
        user_timestamps = self.user_requests[user_id]
        
        # Remove timestamps that are outside the current window
        expired_limit = current_time - self.window_seconds
        self.user_requests[user_id] = [t for t in user_timestamps if t > expired_limit]
        
        # Check if the number of requests is within limit
        if len(self.user_requests[user_id]) < self.max_requests:
            self.user_requests[user_id].append(current_time)
            return True
        
        return False

# Export default global rate limiter instance
rate_limiter = SlidingWindowRateLimiter(
    max_requests=config.RATE_LIMIT_MAX_REQUESTS,
    window_seconds=config.RATE_LIMIT_WINDOW_SECONDS
)
