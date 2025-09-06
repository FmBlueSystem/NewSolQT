#!/usr/bin/env python3
"""
Load Testing for HAMMS V4 API
Uses Locust for performance benchmarking
Target: 10K requests/second with <100ms response time
"""

import json
import random
import time
from locust import HttpUser, task, between, events
from locust.stats import stats_printer, stats_history
import numpy as np


class HAMMSAPIUser(HttpUser):
    """Simulated user for HAMMS API load testing"""
    
    wait_time = between(0.1, 1.0)  # Wait between requests
    
    # Sample data for testing
    sample_tracks = [
        {
            "file_id": i,
            "metadata": {
                "title": f"Track {i}",
                "artist": f"Artist {i % 10}",
                "genre": random.choice(["House", "Techno", "Trance", "Drum & Bass"]),
                "bpm": random.randint(120, 140),
                "key": random.choice(["C", "G", "D", "A", "Am", "Em", "Dm"]),
                "energy": random.random()
            }
        }
        for i in range(1, 101)
    ]
    
    def on_start(self):
        """Initialize user session"""
        self.track_cache = []
        self.analyzed_tracks = []
    
    @task(10)
    def analyze_track(self):
        """Test track analysis endpoint"""
        track = random.choice(self.sample_tracks)
        
        with self.client.post(
            "/api/v4/analyze",
            json={
                "file_id": track["file_id"],
                "metadata": track["metadata"],
                "include_llm_enrichment": False,  # Disable for load test
                "include_structure": True,
                "include_cultural": False
            },
            catch_response=True
        ) as response:
            if response.status_code == 200:
                data = response.json()
                if "vector" in data:
                    self.analyzed_tracks.append(data)
                    response.success()
                else:
                    response.failure("Missing vector in response")
            else:
                response.failure(f"Status code: {response.status_code}")
    
    @task(5)
    def check_compatibility(self):
        """Test compatibility check endpoint"""
        if len(self.analyzed_tracks) < 2:
            # Need at least 2 analyzed tracks
            return
        
        track1, track2 = random.sample(self.analyzed_tracks, 2)
        
        with self.client.post(
            "/api/v4/compatibility",
            json={
                "track1_id": track1.get("track_id"),
                "track2_id": track2.get("track_id"),
                "track1_vector": track1.get("vector_raw"),
                "track2_vector": track2.get("vector_raw")
            },
            catch_response=True
        ) as response:
            if response.status_code == 200:
                data = response.json()
                if "compatibility_score" in data:
                    response.success()
                else:
                    response.failure("Missing compatibility_score")
            else:
                response.failure(f"Status code: {response.status_code}")
    
    @task(3)
    def search_tracks(self):
        """Test search endpoint"""
        genres = ["House", "Techno", "Trance", "Drum & Bass"]
        
        with self.client.post(
            "/api/v4/search",
            json={
                "query": random.choice(["track", "artist", "mix"]),
                "filters": {
                    "genre": random.choice(genres),
                    "bpm": random.randint(120, 140)
                },
                "limit": 20,
                "offset": 0
            },
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Status code: {response.status_code}")
    
    @task(2)
    def generate_dj_set(self):
        """Test DJ set generation endpoint"""
        with self.client.post(
            "/api/v4/dj-set",
            json={
                "duration_minutes": random.choice([30, 60, 90]),
                "energy_curve": random.choice(["ascending", "descending", "peak", "wave"]),
                "genre_filter": [random.choice(["House", "Techno", "Trance"])],
                "bpm_range": [120, 140]
            },
            catch_response=True,
            timeout=10  # Longer timeout for complex operation
        ) as response:
            if response.status_code == 200:
                data = response.json()
                if "tracks" in data and len(data["tracks"]) > 0:
                    response.success()
                else:
                    response.failure("No tracks in DJ set")
            else:
                response.failure(f"Status code: {response.status_code}")
    
    @task(1)
    def batch_analyze(self):
        """Test batch analysis endpoint"""
        batch_size = random.randint(5, 20)
        tracks = random.sample(self.sample_tracks, batch_size)
        
        with self.client.post(
            "/api/v4/batch",
            json={
                "tracks": [
                    {
                        "file_id": t["file_id"],
                        "metadata": t["metadata"],
                        "include_llm_enrichment": False
                    }
                    for t in tracks
                ],
                "parallel_processing": True,
                "max_concurrent": 10
            },
            catch_response=True,
            timeout=30  # Longer timeout for batch
        ) as response:
            if response.status_code == 200:
                data = response.json()
                if data.get("successful", 0) > 0:
                    response.success()
                else:
                    response.failure("No successful analyses in batch")
            else:
                response.failure(f"Status code: {response.status_code}")
    
    @task(15)
    def health_check(self):
        """Test health check endpoint (high frequency, should be cached)"""
        with self.client.get(
            "/health",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Health check failed: {response.status_code}")
    
    @task(1)
    def get_metrics(self):
        """Test metrics endpoint"""
        with self.client.get(
            "/api/v4/metrics",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Metrics failed: {response.status_code}")


class AdminUser(HttpUser):
    """Admin user for cache management operations"""
    
    wait_time = between(30, 60)  # Less frequent admin operations
    
    @task
    def clear_cache_pattern(self):
        """Test cache clearing"""
        patterns = ["analysis:*", "compatibility:*", "djset:*"]
        
        with self.client.delete(
            f"/api/v4/cache?pattern={random.choice(patterns)}",
            catch_response=True
        ) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"Cache clear failed: {response.status_code}")


# Custom event handlers for detailed reporting
@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Initialize test metrics"""
    print("=" * 80)
    print("HAMMS V4 API Load Test Starting")
    print(f"Target Host: {environment.host}")
    print(f"Target: 10,000 requests/second with <100ms P95 latency")
    print("=" * 80)


@events.request.add_listener
def on_request(request_type, name, response_time, response_length, exception, **kwargs):
    """Track detailed metrics"""
    if response_time > 100:  # Log slow requests
        if response_time > 1000:
            print(f"⚠️  CRITICAL: {name} took {response_time}ms")
        elif response_time > 500:
            print(f"⚠️  WARNING: {name} took {response_time}ms")


@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Generate final report"""
    print("\n" + "=" * 80)
    print("HAMMS V4 API Load Test Results")
    print("=" * 80)
    
    # Calculate statistics
    total_requests = environment.stats.total.num_requests
    total_failures = environment.stats.total.num_failures
    
    if total_requests > 0:
        failure_rate = (total_failures / total_requests) * 100
        
        print(f"\nTotal Requests: {total_requests:,}")
        print(f"Total Failures: {total_failures:,} ({failure_rate:.2f}%)")
        print(f"Average Response Time: {environment.stats.total.avg_response_time:.2f}ms")
        print(f"Median Response Time: {environment.stats.total.median_response_time:.2f}ms")
        print(f"P95 Response Time: {environment.stats.total.get_response_time_percentile(0.95):.2f}ms")
        print(f"P99 Response Time: {environment.stats.total.get_response_time_percentile(0.99):.2f}ms")
        
        # Check if targets were met
        p95 = environment.stats.total.get_response_time_percentile(0.95)
        rps = environment.stats.total.current_rps
        
        print("\n" + "=" * 80)
        print("Performance Targets:")
        print(f"✓ P95 Latency < 100ms: {'✅ PASSED' if p95 < 100 else '❌ FAILED'} ({p95:.2f}ms)")
        print(f"✓ Throughput > 10K RPS: {'✅ PASSED' if rps > 10000 else '❌ FAILED'} ({rps:.0f} RPS)")
        print(f"✓ Error Rate < 1%: {'✅ PASSED' if failure_rate < 1 else '❌ FAILED'} ({failure_rate:.2f}%)")
        print("=" * 80)


if __name__ == "__main__":
    # Run with: locust -f load_test.py --host=http://localhost:8000
    print("Run with: locust -f load_test.py --host=http://localhost:8000")
    print("Then open http://localhost:8089 to start the test")