import sys
import time
from pathlib import Path

# Add project root to sys.path so we can import modules correctly
sys.path.append(str(Path(__file__).resolve().parent.parent))

import pytest
from bot.rate_limiter import SlidingWindowRateLimiter
import bot.persona as persona
import bot.config as config

def test_rate_limiter():
    """Verify that the sliding window rate limiter blocks spam correctly."""
    # Initialize a rate limiter allowing 2 requests every 1 second
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=1)
    
    user_id = 9999
    
    # 1. First request -> Allowed
    assert limiter.is_allowed(user_id) is True
    
    # 2. Second request -> Allowed
    assert limiter.is_allowed(user_id) is True
    
    # 3. Third request within same window -> Blocked
    assert limiter.is_allowed(user_id) is False
    
    # 4. Wait for window to expire
    time.sleep(1.1)
    
    # 5. Fourth request after window expired -> Allowed
    assert limiter.is_allowed(user_id) is True

def test_affiliate_injection():
    """Check that affiliate links are correctly appended based on text keywords."""
    config.STATIC_CONFIG["affiliate_links"] = {
        "notion": "https://notion.grsm.io/test",
        "hosting": "https://hostinger.com/test"
    }
    
    sample_text_1 = "Bu yerda Notion dasturi haqida gapiramiz."
    processed_1 = persona.inject_affiliates(sample_text_1)
    assert "https://notion.grsm.io/test" in processed_1
    assert "https://hostinger.com/test" not in processed_1
    
    sample_text_2 = "Hosting va domenlarni qanday olish kerak?"
    processed_2 = persona.inject_affiliates(sample_text_2)
    assert "https://hostinger.com/test" in processed_2
    
    sample_text_no_matches = "Bugun startaplar haqida gaplashamiz."
    processed_no_matches = persona.inject_affiliates(sample_text_no_matches)
    assert "🔗" not in processed_no_matches

def test_disclaimer_injection():
    """Verify that standard disclaimers are correctly formatted and appended."""
    config.STATIC_CONFIG["disclaimer_text"] = "Yuridik yoki moliyaviy maslahat hisoblanmaydi."
    
    sample_text = "Foydali maslahatlar."
    processed = persona.inject_disclaimer(sample_text)
    assert "Yuridik yoki moliyaviy maslahat hisoblanmaydi." in processed
    assert "⚠️" in processed
