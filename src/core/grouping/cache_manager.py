"""
Cache management for grouping operations.

Provides in-memory and optional persistent caching for expensive
grouping operations, especially those requiring AI analysis.
"""

import json
import time
import hashlib
import logging
from typing import Any, Optional, Dict
from pathlib import Path
import pickle
import threading
from collections import OrderedDict

logger = logging.getLogger(__name__)


class CacheManager:
    """
    Manages caching for grouping operations.
    
    Supports both in-memory and disk-based caching with TTL,
    size limits, and LRU eviction.
    """
    
    def __init__(
        self,
        ttl: int = 3600,
        max_size: int = 1000,
        cache_dir: Optional[Path] = None,
        enabled: bool = True
    ):
        """
        Initialize cache manager.
        
        Args:
            ttl: Time-to-live in seconds
            max_size: Maximum number of cached items
            cache_dir: Optional directory for persistent cache
            enabled: Whether caching is enabled
        """
        self.ttl = ttl
        self.max_size = max_size
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.enabled = enabled
        
        # In-memory cache using OrderedDict for LRU
        self._cache: OrderedDict = OrderedDict()
        self._lock = threading.RLock()
        
        # Statistics
        self._stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "expired": 0
        }
        
        # Create cache directory if specified
        if self.cache_dir and self.enabled:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Cache directory: {self.cache_dir}")
    
    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve item from cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        if not self.enabled:
            return None
        
        with self._lock:
            # Check in-memory cache first
            if key in self._cache:
                entry = self._cache[key]
                
                # Check if expired
                if self._is_expired(entry):
                    del self._cache[key]
                    self._stats["expired"] += 1
                    self._stats["misses"] += 1
                    return None
                
                # Move to end (most recently used)
                self._cache.move_to_end(key)
                self._stats["hits"] += 1
                
                return entry["value"]
            
            # Try disk cache if available
            if self.cache_dir:
                disk_value = self._get_from_disk(key)
                if disk_value is not None:
                    # Add to memory cache
                    self._set_memory(key, disk_value)
                    self._stats["hits"] += 1
                    return disk_value
            
            self._stats["misses"] += 1
            return None
    
    def set(self, key: str, value: Any) -> None:
        """
        Store item in cache.
        
        Args:
            key: Cache key
            value: Value to cache
        """
        if not self.enabled:
            return
        
        with self._lock:
            # Add to memory cache
            self._set_memory(key, value)
            
            # Also save to disk if configured
            if self.cache_dir:
                self._save_to_disk(key, value)
    
    def invalidate(self, key: str) -> None:
        """
        Remove item from cache.
        
        Args:
            key: Cache key to invalidate
        """
        with self._lock:
            if key in self._cache:
                del self._cache[key]
            
            if self.cache_dir:
                cache_file = self._get_cache_file(key)
                if cache_file.exists():
                    cache_file.unlink()
    
    def clear_all(self) -> None:
        """Clear all cached items."""
        with self._lock:
            self._cache.clear()
            
            if self.cache_dir:
                for cache_file in self.cache_dir.glob("*.cache"):
                    cache_file.unlink()
            
            logger.info("Cache cleared")
    
    def clear_pattern(self, pattern: str) -> None:
        """
        Clear cached items matching pattern.
        
        Args:
            pattern: Pattern to match (supports * wildcard)
        """
        import fnmatch
        
        with self._lock:
            keys_to_remove = [
                k for k in self._cache.keys()
                if fnmatch.fnmatch(k, pattern)
            ]
            
            for key in keys_to_remove:
                del self._cache[key]
            
            if self.cache_dir:
                for cache_file in self.cache_dir.glob("*.cache"):
                    key = cache_file.stem
                    if fnmatch.fnmatch(key, pattern):
                        cache_file.unlink()
            
            logger.info(f"Cleared {len(keys_to_remove)} cache entries matching {pattern}")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary of cache statistics
        """
        with self._lock:
            total_requests = self._stats["hits"] + self._stats["misses"]
            hit_rate = (
                self._stats["hits"] / total_requests if total_requests > 0 else 0
            )
            
            return {
                **self._stats,
                "size": len(self._cache),
                "max_size": self.max_size,
                "hit_rate": hit_rate,
                "ttl": self.ttl,
                "enabled": self.enabled
            }
    
    def _set_memory(self, key: str, value: Any) -> None:
        """Store in memory cache with LRU eviction."""
        # Evict if at capacity
        if len(self._cache) >= self.max_size:
            # Remove least recently used (first item)
            evicted_key = next(iter(self._cache))
            del self._cache[evicted_key]
            self._stats["evictions"] += 1
        
        # Add new entry
        self._cache[key] = {
            "value": value,
            "timestamp": time.time()
        }
        
        # Move to end (most recently used)
        self._cache.move_to_end(key)
    
    def _is_expired(self, entry: Dict[str, Any]) -> bool:
        """Check if cache entry is expired."""
        if self.ttl <= 0:  # No expiration
            return False
        
        age = time.time() - entry["timestamp"]
        return age > self.ttl
    
    def _get_cache_file(self, key: str) -> Path:
        """Get cache file path for key."""
        # Hash the key to create filename
        key_hash = hashlib.md5(key.encode()).hexdigest()
        return self.cache_dir / f"{key_hash}.cache"
    
    def _save_to_disk(self, key: str, value: Any) -> None:
        """Save value to disk cache."""
        try:
            cache_file = self._get_cache_file(key)
            cache_data = {
                "key": key,
                "value": value,
                "timestamp": time.time()
            }
            
            with open(cache_file, "wb") as f:
                pickle.dump(cache_data, f)
                
        except Exception as e:
            logger.warning(f"Failed to save to disk cache: {e}")
    
    def _get_from_disk(self, key: str) -> Optional[Any]:
        """Load value from disk cache."""
        try:
            cache_file = self._get_cache_file(key)
            
            if not cache_file.exists():
                return None
            
            with open(cache_file, "rb") as f:
                cache_data = pickle.load(f)
            
            # Check if expired
            age = time.time() - cache_data["timestamp"]
            if self.ttl > 0 and age > self.ttl:
                cache_file.unlink()  # Remove expired file
                self._stats["expired"] += 1
                return None
            
            return cache_data["value"]
            
        except Exception as e:
            logger.warning(f"Failed to load from disk cache: {e}")
            return None
    
    def cleanup_expired(self) -> int:
        """
        Remove expired entries from cache.
        
        Returns:
            Number of entries removed
        """
        removed = 0
        
        with self._lock:
            # Clean memory cache
            expired_keys = []
            for key, entry in self._cache.items():
                if self._is_expired(entry):
                    expired_keys.append(key)
            
            for key in expired_keys:
                del self._cache[key]
                removed += 1
            
            # Clean disk cache
            if self.cache_dir:
                for cache_file in self.cache_dir.glob("*.cache"):
                    try:
                        with open(cache_file, "rb") as f:
                            cache_data = pickle.load(f)
                        
                        age = time.time() - cache_data["timestamp"]
                        if self.ttl > 0 and age > self.ttl:
                            cache_file.unlink()
                            removed += 1
                    except:
                        # Remove corrupted cache files
                        cache_file.unlink()
                        removed += 1
        
        if removed > 0:
            logger.info(f"Cleaned up {removed} expired cache entries")
        
        return removed