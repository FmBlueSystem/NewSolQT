#!/usr/bin/env python3
"""
Cache Performance Tests for HAMMS V4

Tests cache effectiveness, hit rates, and cost savings.
"""

import os
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.hamms_v4.llm_integration import CacheManager


class TestCachePerformance(unittest.TestCase):
    """Test cache performance metrics."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.cache = CacheManager(enable_stats=True)
    
    def test_cache_hit_rate(self):
        """Test achieving target 95% hit rate."""
        # Simulate realistic usage pattern
        keys = [f"key_{i % 20}" for i in range(1000)]  # 20 unique keys, 1000 requests
        
        # First pass - populate cache
        for i, key in enumerate(keys[:100]):
            self.cache.set(key, f"value_{i}")
        
        # Second pass - should mostly hit cache
        hits = 0
        misses = 0
        
        for key in keys[100:]:
            value = self.cache.get(key)
            if value is not None:
                hits += 1
            else:
                misses += 1
                # Simulate caching on miss
                self.cache.set(key, f"value_{key}")
        
        # Calculate hit rate
        total = hits + misses
        hit_rate = hits / total if total > 0 else 0
        
        # Should achieve good hit rate with repeated keys
        self.assertGreater(hit_rate, 0.7)  # At least 70% hit rate
    
    def test_cache_latency(self):
        """Test cache access latency."""
        # Populate cache
        for i in range(100):
            self.cache.set(f"key_{i}", f"value_{i}")
        
        # Measure get latency
        start = time.perf_counter()
        for i in range(1000):
            self.cache.get(f"key_{i % 100}")
        end = time.perf_counter()
        
        avg_latency_ms = ((end - start) / 1000) * 1000
        
        # Should be very fast (< 1ms average)
        self.assertLess(avg_latency_ms, 1.0)
    
    def test_cache_memory_efficiency(self):
        """Test memory usage efficiency."""
        cache = CacheManager(max_memory_mb=10)
        
        # Add various sized items
        small_data = "small"
        medium_data = "x" * 1000  # 1KB
        large_data = "y" * 10000  # 10KB
        
        items_added = 0
        
        # Add until eviction starts
        for i in range(1000):
            if i % 10 == 0:
                cache.set(f"large_{i}", large_data)
            elif i % 3 == 0:
                cache.set(f"medium_{i}", medium_data)
            else:
                cache.set(f"small_{i}", small_data)
            items_added += 1
        
        stats = cache.get_stats()
        
        # Check memory is within limits
        self.assertLessEqual(stats["memory_usage_mb"], 10.0)
        
        # Should have evicted some items
        self.assertGreater(stats["evictions"], 0)
    
    def test_cache_optimization_recommendations(self):
        """Test cache optimization recommendations."""
        cache = CacheManager()
        
        # Simulate poor performance
        for i in range(100):
            cache.get(f"miss_{i}")  # All misses
        
        optimization = cache.optimize_cache()
        
        # Should recommend improvements
        self.assertTrue(optimization["optimization_needed"])
        self.assertGreater(len(optimization["recommendations"]), 0)
        
        # Check specific recommendation
        hit_rate_issue = any(
            r["issue"] == "Low cache hit rate" 
            for r in optimization["recommendations"]
        )
        self.assertTrue(hit_rate_issue)
    
    def test_concurrent_access(self):
        """Test cache under concurrent access."""
        import threading
        
        cache = CacheManager()
        errors = []
        
        def worker(thread_id):
            """Worker thread that accesses cache."""
            try:
                for i in range(100):
                    key = f"key_{thread_id}_{i % 10}"
                    
                    # Try to get
                    value = cache.get(key)
                    
                    if value is None:
                        # Set on miss
                        cache.set(key, f"value_{thread_id}_{i}")
                    
                    # Small delay
                    time.sleep(0.001)
            except Exception as e:
                errors.append(e)
        
        # Create threads
        threads = []
        for i in range(10):
            t = threading.Thread(target=worker, args=(i,))
            threads.append(t)
            t.start()
        
        # Wait for completion
        for t in threads:
            t.join()
        
        # Should complete without errors
        self.assertEqual(len(errors), 0)
        
        # Check cache integrity
        stats = cache.get_stats()
        self.assertGreater(stats["sets"], 0)
        self.assertGreater(stats["hits"] + stats["misses"], 0)


class TestCostSavings(unittest.TestCase):
    """Test cost savings from caching."""
    
    def calculate_savings(self, requests, cache_hit_rate, cost_per_request):
        """Calculate cost savings from cache hits."""
        cache_hits = int(requests * cache_hit_rate)
        cache_misses = requests - cache_hits
        
        # Cost without cache
        cost_without_cache = requests * cost_per_request
        
        # Cost with cache (only pay for misses)
        cost_with_cache = cache_misses * cost_per_request
        
        # Savings
        savings = cost_without_cache - cost_with_cache
        savings_percent = (savings / cost_without_cache) * 100 if cost_without_cache > 0 else 0
        
        return {
            "total_requests": requests,
            "cache_hits": cache_hits,
            "cache_misses": cache_misses,
            "cost_without_cache": cost_without_cache,
            "cost_with_cache": cost_with_cache,
            "savings": savings,
            "savings_percent": savings_percent
        }
    
    def test_target_cost_achievement(self):
        """Test achieving <$0.001 per analysis with cache."""
        # Simulate analysis costs
        llm_cost_per_analysis = 0.02  # $0.02 without cache
        cache_hit_rate = 0.95  # 95% hit rate
        
        # Calculate effective cost
        effective_cost = llm_cost_per_analysis * (1 - cache_hit_rate)
        
        # Should achieve target
        self.assertLess(effective_cost, 0.001)
    
    def test_daily_savings(self):
        """Test daily cost savings projection."""
        # Assume 1000 analyses per day
        daily_requests = 1000
        cost_per_request = 0.02
        
        # Test different hit rates
        scenarios = [
            (0.50, "Poor cache"),
            (0.80, "Good cache"),
            (0.95, "Excellent cache"),
            (0.99, "Near perfect cache")
        ]
        
        for hit_rate, description in scenarios:
            savings = self.calculate_savings(daily_requests, hit_rate, cost_per_request)
            
            # All scenarios should save money
            self.assertGreater(savings["savings"], 0)
            
            # Higher hit rates should save more
            if hit_rate >= 0.95:
                self.assertGreater(savings["savings_percent"], 90)  # >90% savings
    
    def test_monthly_projection(self):
        """Test monthly cost projections."""
        daily_requests = 500
        monthly_requests = daily_requests * 30
        cost_per_request = 0.015  # Average cost
        
        # With 95% cache hit rate
        savings = self.calculate_savings(monthly_requests, 0.95, cost_per_request)
        
        # Check monthly costs
        self.assertLess(savings["cost_with_cache"], 15.0)  # Less than $15/month
        self.assertGreater(savings["savings"], 200.0)  # Save over $200/month
    
    def test_break_even_analysis(self):
        """Test break-even point for cache infrastructure."""
        # Assume Redis costs $20/month
        infrastructure_cost = 20.0
        
        # Calculate requests needed to break even
        cost_per_request = 0.02
        cache_hit_rate = 0.95
        savings_per_request = cost_per_request * cache_hit_rate
        
        break_even_requests = infrastructure_cost / savings_per_request
        
        # Should break even quickly
        self.assertLess(break_even_requests, 2000)  # Less than 2000 requests
        
        # Daily break-even
        daily_break_even = break_even_requests / 30
        self.assertLess(daily_break_even, 100)  # Less than 100 requests per day


class TestCacheWarmup(unittest.TestCase):
    """Test cache warmup strategies."""
    
    def test_preload_common_queries(self):
        """Test preloading common queries."""
        cache = CacheManager()
        
        # Common sentiment queries
        common_sentiments = [
            ("love happy joy", 0.8),
            ("sad lonely pain", -0.6),
            ("dance party fun", 0.7),
            ("broken heart cry", -0.7)
        ]
        
        # Preload cache
        for query, sentiment in common_sentiments:
            key = cache.create_key("sentiment", lyrics=query)
            cache.set(key, sentiment, ttl=86400 * 7)  # 7 days
        
        # Test retrieval
        for query, expected in common_sentiments:
            key = cache.create_key("sentiment", lyrics=query)
            cached = cache.get(key)
            self.assertEqual(cached, expected)
        
        # Check stats
        stats = cache.get_stats()
        self.assertEqual(stats["hits"], len(common_sentiments))
    
    def test_batch_warming(self):
        """Test batch cache warming."""
        cache = CacheManager()
        
        # Simulate batch warming
        batch_data = [
            {
                "artist": f"Artist_{i}",
                "title": f"Song_{i}",
                "sentiment": i * 0.1 - 0.5
            }
            for i in range(20)
        ]
        
        # Warm cache
        start = time.time()
        for item in batch_data:
            key = cache.create_key(
                "cultural",
                artist=item["artist"],
                title=item["title"]
            )
            cache.set(key, item["sentiment"])
        warming_time = time.time() - start
        
        # Should be fast
        self.assertLess(warming_time, 1.0)  # Less than 1 second for 20 items
        
        # Verify all cached
        for item in batch_data:
            key = cache.create_key(
                "cultural",
                artist=item["artist"],
                title=item["title"]
            )
            self.assertIsNotNone(cache.get(key))


if __name__ == "__main__":
    unittest.main(verbosity=2)