"""
Redis Cache Manager for HAMMS V4

Intelligent caching system to achieve 95% cache hit rate and 90% cost reduction.
"""

import json
import time
import pickle
import hashlib
from typing import Any, Optional, Dict, List, Tuple
from datetime import datetime, timedelta
from collections import OrderedDict
from utils.logger import setup_logger

logger = setup_logger(__name__)

try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not installed. Using in-memory cache. Install with: pip install redis")


class CacheManager:
    """
    Intelligent cache manager with Redis backend and in-memory fallback.
    Designed to achieve >95% cache hit rate for LLM responses.
    """
    
    # Cache configuration
    DEFAULT_TTL = 86400 * 7  # 7 days default TTL
    MAX_MEMORY_SIZE_MB = 512  # Max memory for in-memory cache
    TARGET_HIT_RATIO = 0.95  # Target 95% hit rate
    
    def __init__(
        self,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        redis_db: int = 0,
        redis_password: Optional[str] = None,
        ttl: int = DEFAULT_TTL,
        max_memory_mb: int = MAX_MEMORY_SIZE_MB,
        enable_stats: bool = True
    ):
        """
        Initialize cache manager.
        
        Args:
            redis_host: Redis server host
            redis_port: Redis server port
            redis_db: Redis database number
            redis_password: Redis password if required
            ttl: Default time-to-live in seconds
            max_memory_mb: Maximum memory for in-memory cache
            enable_stats: Enable hit/miss statistics tracking
        """
        self.ttl = ttl
        self.max_memory_mb = max_memory_mb
        self.enable_stats = enable_stats
        
        # Statistics tracking
        self.stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "evictions": 0,
            "errors": 0,
            "start_time": time.time()
        }
        
        # Try to connect to Redis
        self.redis_client = None
        if REDIS_AVAILABLE:
            try:
                self.redis_client = redis.Redis(
                    host=redis_host,
                    port=redis_port,
                    db=redis_db,
                    password=redis_password,
                    decode_responses=False,  # We'll handle encoding
                    socket_connect_timeout=2,
                    socket_timeout=2
                )
                # Test connection
                self.redis_client.ping()
                logger.info(f"Connected to Redis at {redis_host}:{redis_port}")
            except Exception as e:
                logger.warning(f"Failed to connect to Redis: {e}. Using in-memory cache.")
                self.redis_client = None
        
        # In-memory fallback cache (LRU)
        self.memory_cache: OrderedDict = OrderedDict()
        self.memory_size_bytes = 0
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found
        """
        # Try Redis first
        if self.redis_client:
            try:
                value = self._redis_get(key)
                if value is not None:
                    self._record_hit()
                    return value
            except Exception as e:
                logger.debug(f"Redis get error: {e}")
                self.stats["errors"] += 1
        
        # Fall back to memory cache
        if key in self.memory_cache:
            # Move to end (LRU)
            self.memory_cache.move_to_end(key)
            value, expiry = self.memory_cache[key]
            
            # Check expiry
            if expiry and time.time() > expiry:
                del self.memory_cache[key]
                self._record_miss()
                return None
            
            self._record_hit()
            return value
        
        self._record_miss()
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        Set value in cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (uses default if not specified)
            
        Returns:
            True if successful, False otherwise
        """
        ttl = ttl or self.ttl
        
        # Try Redis first
        if self.redis_client:
            try:
                success = self._redis_set(key, value, ttl)
                if success:
                    self.stats["sets"] += 1
                    return True
            except Exception as e:
                logger.debug(f"Redis set error: {e}")
                self.stats["errors"] += 1
        
        # Fall back to memory cache
        try:
            # Serialize value to estimate size
            serialized = pickle.dumps(value)
            size = len(serialized)
            
            # Evict if necessary
            while self.memory_size_bytes + size > self.max_memory_bytes and self.memory_cache:
                self._evict_lru()
            
            # Store with expiry time
            expiry = time.time() + ttl if ttl else None
            self.memory_cache[key] = (value, expiry)
            self.memory_size_bytes += size
            
            self.stats["sets"] += 1
            return True
            
        except Exception as e:
            logger.error(f"Failed to cache value: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        Delete key from cache.
        
        Args:
            key: Cache key to delete
            
        Returns:
            True if deleted, False if not found
        """
        deleted = False
        
        # Try Redis
        if self.redis_client:
            try:
                deleted = bool(self.redis_client.delete(key))
            except Exception as e:
                logger.debug(f"Redis delete error: {e}")
        
        # Also delete from memory cache
        if key in self.memory_cache:
            del self.memory_cache[key]
            deleted = True
        
        return deleted
    
    def clear(self) -> None:
        """Clear all cached data."""
        # Clear Redis
        if self.redis_client:
            try:
                self.redis_client.flushdb()
            except Exception as e:
                logger.debug(f"Redis clear error: {e}")
        
        # Clear memory cache
        self.memory_cache.clear()
        self.memory_size_bytes = 0
        
        # Reset stats
        self.stats = {
            "hits": 0,
            "misses": 0,
            "sets": 0,
            "evictions": 0,
            "errors": 0,
            "start_time": time.time()
        }
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache statistics
        """
        total_requests = self.stats["hits"] + self.stats["misses"]
        hit_rate = self.stats["hits"] / total_requests if total_requests > 0 else 0
        
        runtime = time.time() - self.stats["start_time"]
        
        return {
            "hit_rate": hit_rate,
            "total_requests": total_requests,
            "hits": self.stats["hits"],
            "misses": self.stats["misses"],
            "sets": self.stats["sets"],
            "evictions": self.stats["evictions"],
            "errors": self.stats["errors"],
            "memory_cache_size": len(self.memory_cache),
            "memory_usage_mb": self.memory_size_bytes / (1024 * 1024),
            "runtime_seconds": runtime,
            "redis_connected": self.redis_client is not None,
            "target_hit_ratio": self.TARGET_HIT_RATIO,
            "achieving_target": hit_rate >= self.TARGET_HIT_RATIO
        }
    
    def optimize_cache(self) -> Dict[str, Any]:
        """
        Analyze cache performance and provide optimization suggestions.
        
        Returns:
            Dictionary with optimization recommendations
        """
        stats = self.get_stats()
        recommendations = []
        
        # Check hit rate
        if stats["hit_rate"] < self.TARGET_HIT_RATIO:
            recommendations.append({
                "issue": "Low cache hit rate",
                "current": f"{stats['hit_rate']:.2%}",
                "target": f"{self.TARGET_HIT_RATIO:.2%}",
                "suggestion": "Consider increasing TTL or pre-warming cache"
            })
        
        # Check eviction rate
        eviction_rate = stats["evictions"] / stats["sets"] if stats["sets"] > 0 else 0
        if eviction_rate > 0.1:  # More than 10% evictions
            recommendations.append({
                "issue": "High eviction rate",
                "current": f"{eviction_rate:.2%}",
                "suggestion": "Increase cache memory limit or use Redis"
            })
        
        # Check Redis connection
        if not stats["redis_connected"] and REDIS_AVAILABLE:
            recommendations.append({
                "issue": "Redis not connected",
                "suggestion": "Connect to Redis for persistent caching"
            })
        
        # Check memory usage
        if stats["memory_usage_mb"] > self.max_memory_mb * 0.9:
            recommendations.append({
                "issue": "High memory usage",
                "current": f"{stats['memory_usage_mb']:.1f} MB",
                "limit": f"{self.max_memory_mb} MB",
                "suggestion": "Cache approaching memory limit"
            })
        
        return {
            "stats": stats,
            "recommendations": recommendations,
            "optimization_needed": len(recommendations) > 0
        }
    
    # Private helper methods
    
    def _redis_get(self, key: str) -> Optional[Any]:
        """Get value from Redis."""
        data = self.redis_client.get(f"hamms_v4:{key}")
        if data:
            return pickle.loads(data)
        return None
    
    def _redis_set(self, key: str, value: Any, ttl: int) -> bool:
        """Set value in Redis."""
        data = pickle.dumps(value)
        return self.redis_client.setex(
            f"hamms_v4:{key}",
            ttl,
            data
        )
    
    def _evict_lru(self) -> None:
        """Evict least recently used item from memory cache."""
        if self.memory_cache:
            key, (value, _) = self.memory_cache.popitem(last=False)
            self.memory_size_bytes -= len(pickle.dumps(value))
            self.stats["evictions"] += 1
    
    def _record_hit(self) -> None:
        """Record cache hit."""
        if self.enable_stats:
            self.stats["hits"] += 1
    
    def _record_miss(self) -> None:
        """Record cache miss."""
        if self.enable_stats:
            self.stats["misses"] += 1
    
    def create_key(self, prefix: str, **kwargs) -> str:
        """
        Create a standardized cache key from parameters.
        
        Args:
            prefix: Key prefix (e.g., "sentiment", "structure")
            **kwargs: Key components
            
        Returns:
            Hashed cache key
        """
        # Sort kwargs for consistent key generation
        sorted_items = sorted(kwargs.items())
        key_parts = [prefix] + [f"{k}:{v}" for k, v in sorted_items]
        key_string = "|".join(key_parts)
        
        # Hash for shorter keys
        return hashlib.sha256(key_string.encode()).hexdigest()[:32]