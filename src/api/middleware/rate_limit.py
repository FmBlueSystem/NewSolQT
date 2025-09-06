"""
Rate Limiting Middleware
Prevents API abuse and ensures fair resource usage
"""

import time
import asyncio
from typing import Dict, Optional
from collections import defaultdict, deque
import logging

from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from src.api.core.config import settings
from src.api.core.redis_client import redis_manager

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware using sliding window algorithm
    Supports both in-memory and Redis-based rate limiting
    """
    
    def __init__(
        self,
        app: ASGIApp,
        calls: int = 100,
        period: int = 60,
        use_redis: bool = True
    ):
        super().__init__(app)
        self.calls = calls
        self.period = period
        self.use_redis = use_redis and settings.CACHE_ENABLED
        
        # In-memory fallback
        self.requests: Dict[str, deque] = defaultdict(deque)
        self._cleanup_task = None
        
        # Start cleanup task for in-memory storage
        if not self.use_redis:
            self._start_cleanup_task()
    
    def _start_cleanup_task(self):
        """Start background task to clean up old entries"""
        async def cleanup():
            while True:
                await asyncio.sleep(60)  # Clean every minute
                current_time = time.time()
                for key in list(self.requests.keys()):
                    # Remove old timestamps
                    while self.requests[key] and self.requests[key][0] < current_time - self.period:
                        self.requests[key].popleft()
                    # Remove empty entries
                    if not self.requests[key]:
                        del self.requests[key]
        
        self._cleanup_task = asyncio.create_task(cleanup())
    
    async def dispatch(self, request: Request, call_next):
        """Process request with rate limiting"""
        # Skip rate limiting for health checks and metrics
        if request.url.path in ["/health", "/ready", "/metrics", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)
        
        # Skip if rate limiting is disabled
        if not settings.RATE_LIMIT_ENABLED:
            return await call_next(request)
        
        # Get client identifier (IP address or API key)
        client_id = self._get_client_id(request)
        
        # Check rate limit
        allowed = await self._check_rate_limit(client_id)
        
        if not allowed:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "Rate limit exceeded",
                    "message": f"Maximum {self.calls} requests per {self.period} seconds",
                    "retry_after": self.period
                },
                headers={
                    "X-RateLimit-Limit": str(self.calls),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(int(time.time()) + self.period),
                    "Retry-After": str(self.period)
                }
            )
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        remaining = await self._get_remaining_calls(client_id)
        response.headers["X-RateLimit-Limit"] = str(self.calls)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Reset"] = str(int(time.time()) + self.period)
        
        return response
    
    def _get_client_id(self, request: Request) -> str:
        """Get client identifier from request"""
        # Check for API key
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"api:{api_key}"
        
        # Use IP address
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            client_ip = forwarded.split(",")[0].strip()
        else:
            client_ip = request.client.host if request.client else "unknown"
        
        return f"ip:{client_ip}"
    
    async def _check_rate_limit(self, client_id: str) -> bool:
        """Check if client has exceeded rate limit"""
        current_time = time.time()
        
        if self.use_redis:
            return await self._check_redis_rate_limit(client_id, current_time)
        else:
            return self._check_memory_rate_limit(client_id, current_time)
    
    async def _check_redis_rate_limit(self, client_id: str, current_time: float) -> bool:
        """Check rate limit using Redis"""
        try:
            key = f"ratelimit:{client_id}"
            window_start = current_time - self.period
            
            # Use Redis sorted set for sliding window
            pipe = redis_manager.client.pipeline()
            
            # Remove old entries
            pipe.zremrangebyscore(key, 0, window_start)
            
            # Count current entries
            pipe.zcard(key)
            
            # Add current request
            pipe.zadd(key, {str(current_time): current_time})
            
            # Set expiry
            pipe.expire(key, self.period + 1)
            
            results = await pipe.execute()
            current_count = results[1]
            
            return current_count < self.calls
            
        except Exception as e:
            logger.error(f"Redis rate limit check failed: {e}")
            # Fall back to in-memory
            return self._check_memory_rate_limit(client_id, current_time)
    
    def _check_memory_rate_limit(self, client_id: str, current_time: float) -> bool:
        """Check rate limit using in-memory storage"""
        window_start = current_time - self.period
        
        # Clean old entries
        while self.requests[client_id] and self.requests[client_id][0] < window_start:
            self.requests[client_id].popleft()
        
        # Check limit
        if len(self.requests[client_id]) >= self.calls:
            return False
        
        # Add current request
        self.requests[client_id].append(current_time)
        return True
    
    async def _get_remaining_calls(self, client_id: str) -> int:
        """Get remaining calls for client"""
        current_time = time.time()
        
        if self.use_redis:
            try:
                key = f"ratelimit:{client_id}"
                window_start = current_time - self.period
                
                # Count entries in window
                count = await redis_manager.client.zcount(key, window_start, current_time)
                return max(0, self.calls - count)
                
            except Exception:
                pass
        
        # Fallback to in-memory
        window_start = current_time - self.period
        valid_requests = [t for t in self.requests[client_id] if t >= window_start]
        return max(0, self.calls - len(valid_requests))


class IPRateLimiter:
    """
    IP-based rate limiter for specific endpoints
    """
    
    def __init__(self, calls: int = 10, period: int = 60):
        self.calls = calls
        self.period = period
        self.requests = defaultdict(deque)
    
    async def check_limit(self, ip: str) -> bool:
        """Check if IP has exceeded rate limit"""
        current_time = time.time()
        window_start = current_time - self.period
        
        # Clean old entries
        while self.requests[ip] and self.requests[ip][0] < window_start:
            self.requests[ip].popleft()
        
        # Check limit
        if len(self.requests[ip]) >= self.calls:
            return False
        
        # Add current request
        self.requests[ip].append(current_time)
        return True


# Dependency for route-specific rate limiting
def rate_limit(calls: int = 10, period: int = 60):
    """
    Dependency for route-specific rate limiting
    
    Usage:
        @router.get("/endpoint")
        async def endpoint(rate_limited: bool = Depends(rate_limit(5, 60))):
            ...
    """
    limiter = IPRateLimiter(calls, period)
    
    async def check(request: Request):
        client_ip = request.client.host if request.client else "unknown"
        
        if not await limiter.check_limit(client_ip):
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded: {calls} requests per {period} seconds",
                headers={"Retry-After": str(period)}
            )
        
        return True
    
    return check