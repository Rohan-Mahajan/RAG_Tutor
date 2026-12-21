"""Rate limiting and usage tracking for LLM calls.

Implements token bucket algorithm for rate limiting.
Tracks token usage against daily budgets.
"""
from __future__ import annotations

import asyncio
import logging
import os
import time
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)


class RateLimiter:
    """Rate limiter for LLM API calls."""
    
    _instance: RateLimiter | None = None
    _lock = asyncio.Lock()
    
    def __new__(cls) -> RateLimiter:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
            
        # Rate limits from environment (requests per minute, tokens per minute)
        self.gemini_rpm = int(os.environ.get("GEMINI_RPM", "60"))  # Default conservative
        self.gemini_tpm = int(os.environ.get("GEMINI_TPM", "30000"))  # Default 30k TPM
        
        # Token bucket state
        self.request_tokens = self.gemini_rpm  # Start full
        self.token_tokens = self.gemini_tpm  # Start full
        self.last_refill = time.time()
        
        # Usage tracking
        self.daily_input_tokens: dict[str, int] = {}  # provider -> count
        self.daily_output_tokens: dict[str, int] = {}  # provider -> count
        self.total_requests = 0
        
        # Daily budget per user (from environment)
        self.daily_budget_per_user = int(os.environ.get("DAILY_TOKEN_BUDGET_PER_USER", "50000"))
        
        self._initialized = True
        logger.info(f"Rate limiter initialized: {self.gemini_rpm} RPM, {self.gemini_tpm} TPM")
    
    async def acquire(self, provider: str, estimated_input_tokens: int, estimated_output_tokens: int) -> bool:
        """Acquire permission to make an LLM call.
        
        Args:
            provider: 'gemini' or 'groq'
            estimated_input_tokens: Estimated input tokens
            estimated_output_tokens: Estimated output tokens
            
        Returns:
            True if allowed, False if should wait/retry
        """
        async with self._lock:
            # Check daily budget (simplified - per system, not per user)
            # TODO: Implement per-user tracking
            total_today = sum(self.daily_input_tokens.values()) + sum(self.daily_output_tokens.values())
            if total_today + estimated_input_tokens + estimated_output_tokens > self.daily_budget_per_user:
                logger.warning(f"Daily budget exceeded: {total_today} used, {estimated_input_tokens + estimated_output_tokens} requested")
                return False
            
            # Refill buckets based on elapsed time
            now = time.time()
            elapsed = now - self.last_refill
            if elapsed > 60:  # More than a minute since last refill
                # Refill at rate of RPM/60 per second
                refill_requests = int(elapsed * self.gemini_rpm / 60)
                refill_tokens = int(elapsed * self.gemini_tpm / 60)
                
                self.request_tokens = min(self.gemini_rpm, self.request_tokens + refill_requests)
                self.token_tokens = min(self.gemini_tpm, self.token_tokens + refill_tokens)
                self.last_refill = now
            
            # Check if we have enough tokens
            if self.request_tokens < 1:
                logger.debug(f"Rate limited: request tokens {self.request_tokens}")
                return False
            
            if self.token_tokens < estimated_input_tokens + estimated_output_tokens:
                logger.debug(f"Token limited: token tokens {self.token_tokens}, needed {estimated_input_tokens + estimated_output_tokens}")
                return False
            
            # Consume tokens
            self.request_tokens -= 1
            self.token_tokens -= (estimated_input_tokens + estimated_output_tokens)
            self.total_requests += 1
            
            # Track daily usage
            self.daily_input_tokens[provider] = self.daily_input_tokens.get(provider, 0) + estimated_input_tokens
            self.daily_output_tokens[provider] = self.daily_output_tokens.get(provider, 0) + estimated_output_tokens
            
            logger.debug(f"Allowed {provider} call: requests={self.request_tokens}, tokens={self.token_tokens}")
            return True
    
    async def wait_for_capacity(
        self,
        provider: str,
        estimated_input_tokens: int,
        estimated_output_tokens: int,
        max_wait_seconds: int = 300
    ) -> bool:
        """Wait until there's capacity for an LLM call.
        
        Returns:
            True if capacity became available, False if timeout
        """
        start = time.time()
        while time.time() - start < max_wait_seconds:
            if await self.acquire(provider, estimated_input_tokens, estimated_output_tokens):
                return True
            
            # Wait before retrying
            await asyncio.sleep(1)
        
        logger.warning(f"Timeout waiting for {provider} capacity")
        return False
    
    def log_usage(self, model: str, input_tokens: int, output_tokens: int) -> None:
        """Log actual token usage after a call.
        
        This is called after the actual API call returns with the real token counts.
        """
        provider = "gemini" if "gemini" in model.lower() else "groq"
        
        # Update daily usage with actual counts (adjusting for any estimation error)
        current_input = self.daily_input_tokens.get(provider, 0)
        current_output = self.daily_output_tokens.get(provider, 0)
        
        # We can't easily adjust the token bucket since we already consumed estimated tokens,
        # but we can track actual usage for reporting
        self.daily_input_tokens[provider] = current_input + max(0, input_tokens - current_input)
        self.daily_output_tokens[provider] = current_output + max(0, output_tokens - current_output)
        
        logger.debug(f"Logged usage: {provider} {input_tokens} in, {output_tokens} out")
    
    def get_tokens_used(self) -> dict[str, Any]:
        """Get total tokens used today."""
        return {
            "total_requests": self.total_requests,
            "daily_input_tokens": dict(self.daily_input_tokens),
            "daily_output_tokens": dict(self.daily_output_tokens),
            "total_tokens": sum(self.daily_input_tokens.values()) + sum(self.daily_output_tokens.values()),
            "bucket_state": {
                "request_tokens": self.request_tokens,
                "token_tokens": self.token_tokens,
                "last_refill": self.last_refill,
            }
        }
    
    def reset_daily_counts(self) -> None:
        """Reset daily counts (called at midnight Pacific time)."""
        logger.info("Resetting daily token counts")
        self.daily_input_tokens.clear()
        self.daily_output_tokens.clear()
        self.total_requests = 0
        
        # Also refill buckets
        self.request_tokens = self.gemini_rpm
        self.token_tokens = self.gemini_tpm
        self.last_refill = time.time()


def get_limiter() -> RateLimiter:
    """Get the global rate limiter instance."""
    return RateLimiter()