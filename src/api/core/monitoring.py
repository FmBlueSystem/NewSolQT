"""
Monitoring and Metrics Collection
Tracks API performance and system health
"""

import time
import asyncio
from typing import Dict, Any, List
from collections import deque, defaultdict
from datetime import datetime, timedelta
import logging
import psutil
import numpy as np

from fastapi import FastAPI, Request
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from fastapi.responses import Response

logger = logging.getLogger(__name__)

# Prometheus metrics
request_count = Counter(
    'hamms_api_requests_total',
    'Total number of API requests',
    ['method', 'endpoint', 'status']
)

request_duration = Histogram(
    'hamms_api_request_duration_seconds',
    'Request duration in seconds',
    ['method', 'endpoint'],
    buckets=[0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
)

active_requests = Gauge(
    'hamms_api_active_requests',
    'Number of active requests'
)

cache_hits = Counter(
    'hamms_api_cache_hits_total',
    'Total number of cache hits'
)

cache_misses = Counter(
    'hamms_api_cache_misses_total',
    'Total number of cache misses'
)

analysis_duration = Histogram(
    'hamms_analysis_duration_seconds',
    'Track analysis duration',
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0]
)

error_count = Counter(
    'hamms_api_errors_total',
    'Total number of API errors',
    ['error_type']
)

# System metrics
cpu_usage = Gauge('hamms_api_cpu_usage_percent', 'CPU usage percentage')
memory_usage = Gauge('hamms_api_memory_usage_mb', 'Memory usage in MB')
redis_connections = Gauge('hamms_api_redis_connections', 'Active Redis connections')


class PerformanceMonitor:
    """
    Monitors API performance and collects metrics
    """
    
    def __init__(self, window_size: int = 1000):
        self.window_size = window_size
        self.request_times: deque = deque(maxlen=window_size)
        self.endpoint_times: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.error_counts: Dict[str, int] = defaultdict(int)
        self.start_time = time.time()
        
        # Start background monitoring
        self._monitoring_task = None
    
    def start_monitoring(self):
        """Start background monitoring task"""
        async def monitor():
            while True:
                try:
                    # Update system metrics
                    cpu_usage.set(psutil.cpu_percent())
                    memory_usage.set(psutil.Process().memory_info().rss / 1024 / 1024)
                    
                    # Log metrics periodically
                    if int(time.time()) % 60 == 0:  # Every minute
                        await self._log_metrics()
                    
                    await asyncio.sleep(5)  # Update every 5 seconds
                    
                except Exception as e:
                    logger.error(f"Monitoring error: {e}")
                    await asyncio.sleep(10)
        
        self._monitoring_task = asyncio.create_task(monitor())
    
    def record_request(self, method: str, endpoint: str, status: int, duration: float):
        """Record request metrics"""
        # Update Prometheus metrics
        request_count.labels(method=method, endpoint=endpoint, status=status).inc()
        request_duration.labels(method=method, endpoint=endpoint).observe(duration)
        
        # Update internal metrics
        self.request_times.append(duration)
        self.endpoint_times[endpoint].append(duration)
        
        if status >= 400:
            error_type = f"{status}_error"
            error_count.labels(error_type=error_type).inc()
            self.error_counts[error_type] += 1
    
    def get_percentiles(self, times: List[float]) -> Dict[str, float]:
        """Calculate percentiles for a list of times"""
        if not times:
            return {"p50": 0, "p95": 0, "p99": 0}
        
        sorted_times = sorted(times)
        return {
            "p50": sorted_times[int(len(sorted_times) * 0.5)],
            "p95": sorted_times[int(len(sorted_times) * 0.95)],
            "p99": sorted_times[int(len(sorted_times) * 0.99)]
        }
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get current performance metrics"""
        uptime = time.time() - self.start_time
        
        # Calculate request rate
        total_requests = len(self.request_times)
        requests_per_second = total_requests / uptime if uptime > 0 else 0
        
        # Calculate latency percentiles
        if self.request_times:
            percentiles = self.get_percentiles(list(self.request_times))
            avg_latency = np.mean(list(self.request_times)) * 1000  # Convert to ms
        else:
            percentiles = {"p50": 0, "p95": 0, "p99": 0}
            avg_latency = 0
        
        # Calculate error rate
        total_errors = sum(self.error_counts.values())
        error_rate = total_errors / total_requests if total_requests > 0 else 0
        
        return {
            "uptime_seconds": uptime,
            "total_requests": total_requests,
            "requests_per_second": requests_per_second,
            "average_latency_ms": avg_latency,
            "p50_latency_ms": percentiles["p50"] * 1000,
            "p95_latency_ms": percentiles["p95"] * 1000,
            "p99_latency_ms": percentiles["p99"] * 1000,
            "error_rate": error_rate,
            "error_counts": dict(self.error_counts),
            "cpu_usage_percent": psutil.cpu_percent(),
            "memory_usage_mb": psutil.Process().memory_info().rss / 1024 / 1024
        }
    
    async def _log_metrics(self):
        """Log metrics periodically"""
        metrics = self.get_metrics()
        logger.info(f"Performance metrics: {metrics}")


# Global monitor instance
monitor = PerformanceMonitor()


def setup_monitoring(app: FastAPI):
    """Setup monitoring for the FastAPI application"""
    
    @app.middleware("http")
    async def monitor_requests(request: Request, call_next):
        """Middleware to monitor all requests"""
        start_time = time.time()
        
        # Track active requests
        active_requests.inc()
        
        try:
            # Process request
            response = await call_next(request)
            
            # Record metrics
            duration = time.time() - start_time
            monitor.record_request(
                method=request.method,
                endpoint=request.url.path,
                status=response.status_code,
                duration=duration
            )
            
            # Add performance headers
            response.headers["X-Response-Time"] = f"{duration * 1000:.2f}ms"
            
            return response
            
        except Exception as e:
            # Record error
            duration = time.time() - start_time
            monitor.record_request(
                method=request.method,
                endpoint=request.url.path,
                status=500,
                duration=duration
            )
            raise
            
        finally:
            active_requests.dec()
    
    @app.on_event("startup")
    async def startup_monitoring():
        """Start monitoring on application startup"""
        logger.info("Starting performance monitoring...")
        monitor.start_monitoring()
    
    @app.get("/metrics", include_in_schema=False)
    async def metrics_endpoint():
        """Prometheus metrics endpoint"""
        return Response(
            content=generate_latest(),
            media_type=CONTENT_TYPE_LATEST
        )


async def track_request_metrics() -> Dict[str, Any]:
    """Get current request metrics"""
    return monitor.get_metrics()


class HealthChecker:
    """
    Health checking for various system components
    """
    
    @staticmethod
    async def check_redis() -> Dict[str, Any]:
        """Check Redis health"""
        from src.api.core.redis_client import redis_manager
        
        try:
            start = time.time()
            await redis_manager.client.ping()
            latency = (time.time() - start) * 1000
            
            stats = await redis_manager.get_stats()
            
            return {
                "status": "healthy",
                "latency_ms": latency,
                "connected_clients": stats.get("connected_clients", 0),
                "used_memory": stats.get("used_memory_human", "unknown"),
                "ops_per_sec": stats.get("instantaneous_ops_per_sec", 0)
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    @staticmethod
    async def check_database() -> Dict[str, Any]:
        """Check database health"""
        from src.hamms_analyzer import HAMMSAnalyzer
        
        try:
            start = time.time()
            analyzer = HAMMSAnalyzer()
            
            # Test query
            cursor = analyzer.conn.execute("SELECT COUNT(*) FROM tracks")
            count = cursor.fetchone()[0]
            
            latency = (time.time() - start) * 1000
            
            return {
                "status": "healthy",
                "latency_ms": latency,
                "track_count": count
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    @staticmethod
    async def check_system() -> Dict[str, Any]:
        """Check system resources"""
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage('/')
            
            return {
                "status": "healthy" if cpu_percent < 90 and memory.percent < 90 else "degraded",
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3)
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e)
            }
    
    @classmethod
    async def check_all(cls) -> Dict[str, Any]:
        """Check all system components"""
        redis_health = await cls.check_redis()
        db_health = await cls.check_database()
        system_health = await cls.check_system()
        
        # Determine overall health
        statuses = [
            redis_health.get("status"),
            db_health.get("status"),
            system_health.get("status")
        ]
        
        if all(s == "healthy" for s in statuses):
            overall_status = "healthy"
        elif any(s == "unhealthy" for s in statuses):
            overall_status = "unhealthy"
        else:
            overall_status = "degraded"
        
        return {
            "status": overall_status,
            "timestamp": datetime.utcnow().isoformat(),
            "components": {
                "redis": redis_health,
                "database": db_health,
                "system": system_health
            }
        }