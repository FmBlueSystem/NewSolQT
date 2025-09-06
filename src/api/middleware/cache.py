"""
Cache Middleware
Automatic response caching for improved performance
"""

import hashlib
import json
import time
from typing import Optional, Dict, Any
import logging

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from starlette.datastructures import Headers

from src.api.core.config import settings
from src.api.core.redis_client import redis_manager

logger = logging.getLogger(__name__)


class CacheMiddleware(BaseHTTPMiddleware):
    """
    Response caching middleware
    Caches GET requests automatically based on URL and query parameters
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
        self.cache_enabled = settings.CACHE_ENABLED
        self.default_ttl = settings.CACHE_TTL_SECONDS
        
        # Paths to cache
        self.cacheable_paths = [
            "/api/v4/analyze",
            "/api/v4/compatibility",
            "/api/v4/dj-set",
            "/api/v4/search"
        ]
        
        # Paths to never cache
        self.skip_paths = [
            "/health",
            "/ready",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json"
        ]
    
    async def dispatch(self, request: Request, call_next):
        """Process request with caching"""
        # Skip caching if disabled
        if not self.cache_enabled:
            return await call_next(request)
        
        # Only cache GET requests
        if request.method != "GET":
            return await call_next(request)
        
        # Check if path should be cached
        path = request.url.path
        if path in self.skip_paths:
            return await call_next(request)
        
        should_cache = any(path.startswith(p) for p in self.cacheable_paths)
        if not should_cache:
            return await call_next(request)
        
        # Check for cache control headers
        if "no-cache" in request.headers.get("cache-control", ""):
            return await call_next(request)
        
        # Generate cache key
        cache_key = self._generate_cache_key(request)
        
        # Try to get from cache
        cached_response = await self._get_cached_response(cache_key)
        if cached_response:
            logger.debug(f"Cache hit for {cache_key}")
            return self._build_response(cached_response, from_cache=True)
        
        # Process request
        response = await call_next(request)
        
        # Cache successful responses
        if 200 <= response.status_code < 300:
            await self._cache_response(cache_key, response)
        
        return response
    
    def _generate_cache_key(self, request: Request) -> str:
        """Generate cache key from request"""
        # Include method, path, query params, and relevant headers
        key_parts = [
            request.method,
            str(request.url.path),
            str(sorted(request.query_params.items())),
            request.headers.get("accept", ""),
            request.headers.get("accept-encoding", ""),
            request.headers.get("x-api-key", "")
        ]
        
        key_string = ":".join(key_parts)
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        
        return f"response:{key_hash}"
    
    async def _get_cached_response(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get cached response from Redis"""
        try:
            cached = await redis_manager.get(cache_key)
            if cached:
                # Update cache statistics
                await self._update_cache_stats(hit=True)
                return cached
            else:
                await self._update_cache_stats(hit=False)
                return None
        except Exception as e:
            logger.error(f"Cache retrieval error: {e}")
            return None
    
    async def _cache_response(self, cache_key: str, response: Response):
        """Cache response in Redis"""
        try:
            # Read response body
            body = b""
            async for chunk in response.body_iterator:
                body += chunk
            
            # Prepare cache data
            cache_data = {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "body": body.decode("utf-8") if body else "",
                "cached_at": time.time()
            }
            
            # Determine TTL from response headers or use default
            ttl = self._get_ttl_from_headers(response.headers)
            
            # Cache in Redis
            await redis_manager.set(cache_key, cache_data, ttl)
            
            # Rebuild response with body
            response.body_iterator = self._iterate_body(body)
            
        except Exception as e:
            logger.error(f"Cache storage error: {e}")
    
    def _build_response(self, cached_data: Dict[str, Any], from_cache: bool = False) -> Response:
        """Build response from cached data"""
        response = Response(
            content=cached_data.get("body", ""),
            status_code=cached_data.get("status_code", 200),
            headers=cached_data.get("headers", {}),
            media_type=cached_data.get("headers", {}).get("content-type", "application/json")
        )
        
        if from_cache:
            # Add cache headers
            response.headers["X-Cache"] = "HIT"
            response.headers["X-Cache-Age"] = str(int(time.time() - cached_data.get("cached_at", 0)))
        else:
            response.headers["X-Cache"] = "MISS"
        
        return response
    
    def _get_ttl_from_headers(self, headers: Headers) -> int:
        """Extract TTL from cache-control headers"""
        cache_control = headers.get("cache-control", "")
        
        # Parse max-age directive
        if "max-age=" in cache_control:
            try:
                max_age = int(cache_control.split("max-age=")[1].split(",")[0])
                return min(max_age, 3600)  # Cap at 1 hour
            except (ValueError, IndexError):
                pass
        
        # Use default TTL
        return self.default_ttl
    
    async def _iterate_body(self, body: bytes):
        """Async iterator for response body"""
        yield body
    
    async def _update_cache_stats(self, hit: bool):
        """Update cache hit/miss statistics"""
        try:
            stat_key = "cache:stats:hits" if hit else "cache:stats:misses"
            await redis_manager.client.incr(stat_key)
        except Exception:
            pass  # Don't fail on stats update


class ConditionalCache:
    """
    Conditional caching based on response content
    """
    
    @staticmethod
    def should_cache(response_data: Dict[str, Any], request_path: str) -> bool:
        """Determine if response should be cached"""
        # Don't cache errors
        if "error" in response_data:
            return False
        
        # Don't cache empty results
        if not response_data:
            return False
        
        # Cache analysis results
        if "/analyze" in request_path:
            return response_data.get("confidence", 0) > 0.7
        
        # Cache compatibility results
        if "/compatibility" in request_path:
            return True
        
        # Cache DJ sets
        if "/dj-set" in request_path:
            return len(response_data.get("tracks", [])) > 5
        
        # Cache search results
        if "/search" in request_path:
            return response_data.get("total_results", 0) > 0
        
        return True
    
    @staticmethod
    def get_ttl(response_data: Dict[str, Any], request_path: str) -> int:
        """Get TTL based on response content"""
        # Longer cache for high-confidence results
        if "/analyze" in request_path:
            confidence = response_data.get("confidence", 0)
            if confidence > 0.9:
                return 3600  # 1 hour
            elif confidence > 0.8:
                return 1800  # 30 minutes
            else:
                return 300  # 5 minutes
        
        # Cache compatibility for 10 minutes
        if "/compatibility" in request_path:
            return 600
        
        # Cache DJ sets for 30 minutes
        if "/dj-set" in request_path:
            return 1800
        
        # Cache search results for 5 minutes
        if "/search" in request_path:
            return 300
        
        return settings.CACHE_TTL_SECONDS