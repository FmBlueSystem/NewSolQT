"""
Redis Client Manager for High-Performance Caching
Handles connection pooling, serialization, and cache operations
"""

import json
import pickle
import hashlib
import asyncio
from typing import Any, Optional, Union, Dict, List
from datetime import timedelta
import logging

import redis.asyncio as redis
from redis.asyncio.connection import ConnectionPool
import numpy as np

from src.api.core.config import settings

logger = logging.getLogger(__name__)


class RedisManager:
    """
    Manages Redis connections and provides caching utilities
    Optimized for <100ms response times
    """
    
    def __init__(self):
        self.client: Optional[redis.Redis] = None
        self.pool: Optional[ConnectionPool] = None
        self._initialized = False
        
    async def initialize(self):
        """Initialize Redis connection pool"""
        if self._initialized:
            return
            
        try:
            # Create connection pool
            self.pool = redis.ConnectionPool(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD,
                db=settings.REDIS_DB,
                max_connections=settings.REDIS_POOL_MAX_SIZE,
                decode_responses=False,  # We'll handle encoding ourselves
                socket_connect_timeout=5,
                socket_timeout=5,
                retry_on_timeout=True,
                health_check_interval=30
            )
            
            # Create client
            self.client = redis.Redis(connection_pool=self.pool)
            
            # Test connection
            await self.client.ping()
            
            self._initialized = True
            logger.info(f"Redis initialized: {settings.REDIS_HOST}:{settings.REDIS_PORT}")
            
        except Exception as e:
            logger.error(f"Failed to initialize Redis: {e}")
            raise
    
    async def close(self):
        """Close Redis connections"""
        if self.client:
            await self.client.close()
            await self.pool.disconnect()
            self._initialized = False
            logger.info("Redis connections closed")
    
    async def ping(self) -> bool:
        """Check Redis connectivity"""
        try:
            if not self.client:
                return False
            await self.client.ping()
            return True
        except Exception:
            return False
    
    # Cache key generation
    def generate_key(self, prefix: str, *args, **kwargs) -> str:
        """
        Generate a cache key from prefix and parameters
        Uses MD5 hash for consistent key generation
        """
        # Combine all arguments
        key_parts = [prefix]
        key_parts.extend(str(arg) for arg in args)
        key_parts.extend(f"{k}:{v}" for k, v in sorted(kwargs.items()))
        
        # Create hash for long keys
        key_string = ":".join(key_parts)
        if len(key_string) > 200:  # Redis key limit is 512MB but keep it reasonable
            key_hash = hashlib.md5(key_string.encode()).hexdigest()
            return f"{prefix}:hash:{key_hash}"
        
        return key_string
    
    # Serialization helpers
    def _serialize(self, value: Any) -> bytes:
        """Serialize value for Redis storage"""
        if isinstance(value, (str, int, float, bool)):
            return json.dumps(value).encode('utf-8')
        elif isinstance(value, np.ndarray):
            # Efficiently serialize numpy arrays
            return pickle.dumps(value.tolist())
        elif isinstance(value, (dict, list)):
            # Try JSON first, fall back to pickle for complex types
            try:
                return json.dumps(value).encode('utf-8')
            except (TypeError, ValueError):
                return pickle.dumps(value)
        else:
            return pickle.dumps(value)
    
    def _deserialize(self, value: bytes) -> Any:
        """Deserialize value from Redis"""
        if value is None:
            return None
        
        # Try JSON first
        try:
            return json.loads(value.decode('utf-8'))
        except (json.JSONDecodeError, UnicodeDecodeError):
            # Fall back to pickle
            try:
                return pickle.loads(value)
            except Exception as e:
                logger.error(f"Failed to deserialize value: {e}")
                return None
    
    # Core cache operations
    async def get(self, key: str) -> Any:
        """Get value from cache"""
        try:
            if not self.client:
                return None
            
            value = await self.client.get(key)
            return self._deserialize(value) if value else None
            
        except Exception as e:
            logger.error(f"Redis GET error for {key}: {e}")
            return None
    
    async def set(
        self, 
        key: str, 
        value: Any, 
        ttl: Optional[int] = None
    ) -> bool:
        """
        Set value in cache with optional TTL
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (default from settings)
        """
        try:
            if not self.client:
                return False
            
            serialized = self._serialize(value)
            ttl = ttl or settings.REDIS_TTL_SECONDS
            
            await self.client.setex(key, ttl, serialized)
            return True
            
        except Exception as e:
            logger.error(f"Redis SET error for {key}: {e}")
            return False
    
    async def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            if not self.client:
                return False
            
            result = await self.client.delete(key)
            return bool(result)
            
        except Exception as e:
            logger.error(f"Redis DELETE error for {key}: {e}")
            return False
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        try:
            if not self.client:
                return False
            
            return bool(await self.client.exists(key))
            
        except Exception as e:
            logger.error(f"Redis EXISTS error for {key}: {e}")
            return False
    
    # Batch operations for performance
    async def mget(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple values at once"""
        try:
            if not self.client or not keys:
                return {}
            
            values = await self.client.mget(keys)
            return {
                key: self._deserialize(value) 
                for key, value in zip(keys, values) 
                if value is not None
            }
            
        except Exception as e:
            logger.error(f"Redis MGET error: {e}")
            return {}
    
    async def mset(
        self, 
        mapping: Dict[str, Any], 
        ttl: Optional[int] = None
    ) -> bool:
        """Set multiple values at once"""
        try:
            if not self.client or not mapping:
                return False
            
            # Serialize values
            serialized_mapping = {
                key: self._serialize(value) 
                for key, value in mapping.items()
            }
            
            # Use pipeline for atomic operation with TTL
            pipe = self.client.pipeline()
            ttl = ttl or settings.REDIS_TTL_SECONDS
            
            for key, value in serialized_mapping.items():
                pipe.setex(key, ttl, value)
            
            await pipe.execute()
            return True
            
        except Exception as e:
            logger.error(f"Redis MSET error: {e}")
            return False
    
    # Cache patterns
    async def get_or_set(
        self,
        key: str,
        factory: callable,
        ttl: Optional[int] = None
    ) -> Any:
        """
        Get from cache or compute and set
        
        Args:
            key: Cache key
            factory: Async callable to compute value if not cached
            ttl: Time to live in seconds
        """
        # Try to get from cache
        value = await self.get(key)
        if value is not None:
            return value
        
        # Compute value
        if asyncio.iscoroutinefunction(factory):
            value = await factory()
        else:
            value = factory()
        
        # Cache it
        await self.set(key, value, ttl)
        
        return value
    
    async def invalidate_pattern(self, pattern: str) -> int:
        """
        Invalidate all keys matching a pattern
        
        Args:
            pattern: Redis pattern (e.g., "hamms:*")
            
        Returns:
            Number of keys deleted
        """
        try:
            if not self.client:
                return 0
            
            # Find all matching keys
            cursor = b'0'
            keys_to_delete = []
            
            while cursor:
                cursor, keys = await self.client.scan(
                    cursor=cursor,
                    match=pattern,
                    count=100
                )
                keys_to_delete.extend(keys)
                
                if cursor == b'0':
                    break
            
            # Delete in batches
            if keys_to_delete:
                deleted = await self.client.delete(*keys_to_delete)
                logger.info(f"Invalidated {deleted} keys matching {pattern}")
                return deleted
            
            return 0
            
        except Exception as e:
            logger.error(f"Redis pattern invalidation error: {e}")
            return 0
    
    # Performance monitoring
    async def get_stats(self) -> Dict[str, Any]:
        """Get Redis statistics"""
        try:
            if not self.client:
                return {}
            
            info = await self.client.info()
            
            return {
                "connected_clients": info.get("connected_clients", 0),
                "used_memory_human": info.get("used_memory_human", "0"),
                "used_memory_peak_human": info.get("used_memory_peak_human", "0"),
                "total_connections_received": info.get("total_connections_received", 0),
                "total_commands_processed": info.get("total_commands_processed", 0),
                "instantaneous_ops_per_sec": info.get("instantaneous_ops_per_sec", 0),
                "keyspace_hits": info.get("keyspace_hits", 0),
                "keyspace_misses": info.get("keyspace_misses", 0),
                "evicted_keys": info.get("evicted_keys", 0),
            }
            
        except Exception as e:
            logger.error(f"Failed to get Redis stats: {e}")
            return {}


# Singleton instance
redis_manager = RedisManager()


# Decorator for caching function results
def cache_result(
    prefix: str,
    ttl: Optional[int] = None,
    key_builder: Optional[callable] = None
):
    """
    Decorator to cache async function results
    
    Args:
        prefix: Cache key prefix
        ttl: Time to live in seconds
        key_builder: Optional function to build cache key from arguments
    """
    def decorator(func):
        async def wrapper(*args, **kwargs):
            # Build cache key
            if key_builder:
                cache_key = key_builder(prefix, *args, **kwargs)
            else:
                cache_key = redis_manager.generate_key(prefix, *args, **kwargs)
            
            # Try to get from cache
            cached = await redis_manager.get(cache_key)
            if cached is not None:
                return cached
            
            # Compute result
            result = await func(*args, **kwargs)
            
            # Cache it
            await redis_manager.set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator