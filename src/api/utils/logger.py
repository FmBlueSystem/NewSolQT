"""
Logging Configuration
Structured logging with proper formatting and levels
"""

import logging
import sys
from typing import Optional
from datetime import datetime
import json

from src.api.core.config import settings


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging"""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in ["name", "msg", "args", "created", "filename", "funcName",
                          "levelname", "levelno", "lineno", "module", "msecs",
                          "pathname", "process", "processName", "relativeCreated",
                          "thread", "threadName", "exc_info", "exc_text", "stack_info"]:
                log_data[key] = value
        
        return json.dumps(log_data)


def setup_logger(
    name: Optional[str] = None,
    level: Optional[str] = None,
    use_json: bool = False
) -> logging.Logger:
    """
    Setup logger with proper configuration
    
    Args:
        name: Logger name (usually __name__)
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        use_json: Use JSON formatting for structured logging
    
    Returns:
        Configured logger instance
    """
    # Get or create logger
    logger = logging.getLogger(name or "hamms_api")
    
    # Set level
    log_level = level or settings.LOGGING_LEVEL
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Remove existing handlers
    logger.handlers = []
    
    # Create console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, log_level.upper()))
    
    # Set formatter
    if use_json:
        formatter = JSONFormatter()
    else:
        formatter = logging.Formatter(
            settings.LOG_FORMAT,
            datefmt="%Y-%m-%d %H:%M:%S"
        )
    
    console_handler.setFormatter(formatter)
    
    # Add handler to logger
    logger.addHandler(console_handler)
    
    # Prevent propagation to root logger
    logger.propagate = False
    
    return logger


class RequestLogger:
    """Logger for API requests with context"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    def log_request(self, request_id: str, method: str, path: str, **kwargs):
        """Log API request"""
        self.logger.info(
            "API Request",
            extra={
                "request_id": request_id,
                "method": method,
                "path": path,
                **kwargs
            }
        )
    
    def log_response(self, request_id: str, status: int, duration_ms: float, **kwargs):
        """Log API response"""
        self.logger.info(
            "API Response",
            extra={
                "request_id": request_id,
                "status": status,
                "duration_ms": duration_ms,
                **kwargs
            }
        )
    
    def log_error(self, request_id: str, error: Exception, **kwargs):
        """Log API error"""
        self.logger.error(
            f"API Error: {str(error)}",
            exc_info=error,
            extra={
                "request_id": request_id,
                "error_type": type(error).__name__,
                **kwargs
            }
        )


class PerformanceLogger:
    """Logger for performance metrics"""
    
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    def log_analysis_time(self, track_id: str, duration_ms: float, source: str):
        """Log track analysis performance"""
        self.logger.info(
            f"Track analysis completed in {duration_ms:.2f}ms",
            extra={
                "track_id": track_id,
                "duration_ms": duration_ms,
                "source": source,
                "metric_type": "analysis"
            }
        )
    
    def log_cache_hit(self, key: str, latency_ms: float):
        """Log cache hit"""
        self.logger.debug(
            f"Cache hit: {key}",
            extra={
                "cache_key": key,
                "latency_ms": latency_ms,
                "cache_result": "hit",
                "metric_type": "cache"
            }
        )
    
    def log_cache_miss(self, key: str):
        """Log cache miss"""
        self.logger.debug(
            f"Cache miss: {key}",
            extra={
                "cache_key": key,
                "cache_result": "miss",
                "metric_type": "cache"
            }
        )
    
    def log_slow_query(self, query: str, duration_ms: float):
        """Log slow database query"""
        self.logger.warning(
            f"Slow query detected: {duration_ms:.2f}ms",
            extra={
                "query": query[:200],  # Truncate long queries
                "duration_ms": duration_ms,
                "metric_type": "database"
            }
        )