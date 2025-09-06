"""
Cost Monitor for HAMMS V4 LLM Integration

Real-time cost tracking and budget management for LLM API calls.
"""

import json
import time
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from collections import defaultdict, deque
from pathlib import Path
from utils.logger import setup_logger

logger = setup_logger(__name__)


class CostMonitor:
    """
    Monitor and control LLM API costs in real-time.
    Tracks usage, enforces limits, and provides cost analytics.
    """
    
    # Cost thresholds
    DEFAULT_COST_THRESHOLD = 0.001  # $0.001 per analysis target
    DEFAULT_DAILY_LIMIT = 10.0  # $10 daily limit
    DEFAULT_MONTHLY_LIMIT = 100.0  # $100 monthly limit
    
    def __init__(
        self,
        cost_threshold: float = DEFAULT_COST_THRESHOLD,
        daily_limit: float = DEFAULT_DAILY_LIMIT,
        monthly_limit: float = DEFAULT_MONTHLY_LIMIT,
        persist_path: Optional[Path] = None,
        enable_alerts: bool = True
    ):
        """
        Initialize cost monitor.
        
        Args:
            cost_threshold: Target cost per analysis
            daily_limit: Maximum daily spend
            monthly_limit: Maximum monthly spend
            persist_path: Path to persist cost data
            enable_alerts: Enable cost alerts
        """
        self.cost_threshold = cost_threshold
        self.daily_limit = daily_limit
        self.monthly_limit = monthly_limit
        self.persist_path = persist_path
        self.enable_alerts = enable_alerts
        
        # Cost tracking
        self.requests: List[Dict] = []
        self.daily_costs: defaultdict = defaultdict(float)
        self.monthly_costs: defaultdict = defaultdict(float)
        self.provider_costs: defaultdict = defaultdict(float)
        self.model_costs: defaultdict = defaultdict(float)
        
        # Rate limiting
        self.request_times: deque = deque(maxlen=100)  # Last 100 requests
        self.cost_per_minute: deque = deque(maxlen=60)  # Last 60 minutes
        
        # Statistics
        self.total_requests = 0
        self.total_cost = 0.0
        self.total_tokens = 0
        self.cache_savings = 0.0
        
        # Load persisted data if available
        if persist_path and persist_path.exists():
            self._load_data()
    
    def track_request(
        self,
        provider: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        cost: float,
        latency: float,
        cached: bool = False
    ) -> Dict[str, Any]:
        """
        Track an LLM API request.
        
        Args:
            provider: Provider name (claude, openai)
            model: Model name
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            cost: Request cost in dollars
            latency: Request latency in seconds
            cached: Whether response was from cache
            
        Returns:
            Dictionary with tracking results and any warnings
        """
        timestamp = datetime.now()
        
        # Create request record
        request = {
            "timestamp": timestamp.isoformat(),
            "provider": provider,
            "model": model,
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "total_tokens": input_tokens + output_tokens,
            "cost": cost,
            "latency": latency,
            "cached": cached
        }
        
        # Track if not cached (cached requests don't cost)
        if not cached:
            self.requests.append(request)
            self.total_requests += 1
            self.total_cost += cost
            self.total_tokens += request["total_tokens"]
            
            # Update daily/monthly costs
            day_key = timestamp.strftime("%Y-%m-%d")
            month_key = timestamp.strftime("%Y-%m")
            self.daily_costs[day_key] += cost
            self.monthly_costs[month_key] += cost
            
            # Update provider/model costs
            self.provider_costs[provider] += cost
            self.model_costs[model] += cost
            
            # Track for rate limiting
            self.request_times.append(timestamp)
            
            # Update cost per minute
            minute_key = timestamp.strftime("%Y-%m-%d %H:%M")
            if len(self.cost_per_minute) == 0 or self.cost_per_minute[-1][0] != minute_key:
                self.cost_per_minute.append((minute_key, cost))
            else:
                self.cost_per_minute[-1] = (minute_key, self.cost_per_minute[-1][1] + cost)
        else:
            # Track cache savings
            self.cache_savings += cost
        
        # Check limits and generate warnings
        warnings = self._check_limits(timestamp)
        
        # Persist data
        if self.persist_path:
            self._save_data()
        
        return {
            "tracked": True,
            "request": request,
            "warnings": warnings,
            "daily_total": self.daily_costs[timestamp.strftime("%Y-%m-%d")],
            "monthly_total": self.monthly_costs[timestamp.strftime("%Y-%m")]
        }
    
    def get_current_costs(self) -> Dict[str, float]:
        """
        Get current cost totals.
        
        Returns:
            Dictionary with current costs
        """
        now = datetime.now()
        return {
            "total": self.total_cost,
            "today": self.daily_costs[now.strftime("%Y-%m-%d")],
            "this_month": self.monthly_costs[now.strftime("%Y-%m")],
            "cache_savings": self.cache_savings,
            "effective_cost": self.total_cost - self.cache_savings
        }
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get detailed cost statistics.
        
        Returns:
            Dictionary with comprehensive statistics
        """
        if self.total_requests == 0:
            avg_cost = 0
            avg_tokens = 0
            avg_latency = 0
        else:
            avg_cost = self.total_cost / self.total_requests
            avg_tokens = self.total_tokens / self.total_requests
            
            # Calculate average latency
            latencies = [r["latency"] for r in self.requests[-100:]]  # Last 100
            avg_latency = sum(latencies) / len(latencies) if latencies else 0
        
        # Calculate cache effectiveness
        total_potential_cost = self.total_cost + self.cache_savings
        cache_rate = self.cache_savings / total_potential_cost if total_potential_cost > 0 else 0
        
        # Get request rate
        request_rate = self._get_request_rate()
        
        # Cost breakdown by provider
        provider_breakdown = dict(self.provider_costs)
        
        # Cost breakdown by model
        model_breakdown = dict(self.model_costs)
        
        return {
            "total_requests": self.total_requests,
            "total_cost": self.total_cost,
            "total_tokens": self.total_tokens,
            "cache_savings": self.cache_savings,
            "cache_effectiveness": cache_rate,
            "average_cost_per_request": avg_cost,
            "average_tokens_per_request": avg_tokens,
            "average_latency": avg_latency,
            "request_rate_per_minute": request_rate,
            "provider_costs": provider_breakdown,
            "model_costs": model_breakdown,
            "achieving_target": avg_cost <= self.cost_threshold,
            "target_cost": self.cost_threshold
        }
    
    def get_cost_report(self, period: str = "daily") -> Dict[str, Any]:
        """
        Generate cost report for specified period.
        
        Args:
            period: Report period ("daily", "weekly", "monthly")
            
        Returns:
            Dictionary with cost report
        """
        now = datetime.now()
        
        if period == "daily":
            # Last 7 days
            days = []
            for i in range(7):
                date = now - timedelta(days=i)
                day_key = date.strftime("%Y-%m-%d")
                days.append({
                    "date": day_key,
                    "cost": self.daily_costs.get(day_key, 0.0)
                })
            return {
                "period": "daily",
                "data": list(reversed(days)),
                "total": sum(d["cost"] for d in days)
            }
        
        elif period == "weekly":
            # Last 4 weeks
            weeks = []
            for i in range(4):
                week_start = now - timedelta(weeks=i)
                week_cost = 0.0
                for j in range(7):
                    date = week_start - timedelta(days=j)
                    day_key = date.strftime("%Y-%m-%d")
                    week_cost += self.daily_costs.get(day_key, 0.0)
                weeks.append({
                    "week": week_start.strftime("Week of %Y-%m-%d"),
                    "cost": week_cost
                })
            return {
                "period": "weekly",
                "data": list(reversed(weeks)),
                "total": sum(w["cost"] for w in weeks)
            }
        
        else:  # monthly
            # Last 3 months
            months = []
            for i in range(3):
                month_date = now - timedelta(days=30 * i)
                month_key = month_date.strftime("%Y-%m")
                months.append({
                    "month": month_key,
                    "cost": self.monthly_costs.get(month_key, 0.0)
                })
            return {
                "period": "monthly",
                "data": list(reversed(months)),
                "total": sum(m["cost"] for m in months)
            }
    
    def is_within_budget(self) -> Tuple[bool, List[str]]:
        """
        Check if current usage is within budget limits.
        
        Returns:
            Tuple of (within_budget, list_of_warnings)
        """
        warnings = []
        now = datetime.now()
        
        # Check daily limit
        today_cost = self.daily_costs[now.strftime("%Y-%m-%d")]
        if today_cost >= self.daily_limit:
            warnings.append(f"Daily limit exceeded: ${today_cost:.2f} >= ${self.daily_limit:.2f}")
            return False, warnings
        elif today_cost >= self.daily_limit * 0.8:
            warnings.append(f"Approaching daily limit: ${today_cost:.2f} / ${self.daily_limit:.2f}")
        
        # Check monthly limit
        month_cost = self.monthly_costs[now.strftime("%Y-%m")]
        if month_cost >= self.monthly_limit:
            warnings.append(f"Monthly limit exceeded: ${month_cost:.2f} >= ${self.monthly_limit:.2f}")
            return False, warnings
        elif month_cost >= self.monthly_limit * 0.8:
            warnings.append(f"Approaching monthly limit: ${month_cost:.2f} / ${self.monthly_limit:.2f}")
        
        return True, warnings
    
    def reset_period(self, period: str = "daily") -> None:
        """
        Reset costs for specified period.
        
        Args:
            period: Period to reset ("daily", "monthly", "all")
        """
        now = datetime.now()
        
        if period == "daily":
            day_key = now.strftime("%Y-%m-%d")
            self.daily_costs[day_key] = 0.0
            logger.info(f"Reset daily costs for {day_key}")
        
        elif period == "monthly":
            month_key = now.strftime("%Y-%m")
            self.monthly_costs[month_key] = 0.0
            logger.info(f"Reset monthly costs for {month_key}")
        
        elif period == "all":
            self.requests.clear()
            self.daily_costs.clear()
            self.monthly_costs.clear()
            self.provider_costs.clear()
            self.model_costs.clear()
            self.total_requests = 0
            self.total_cost = 0.0
            self.total_tokens = 0
            self.cache_savings = 0.0
            logger.info("Reset all cost tracking data")
    
    # Private helper methods
    
    def _check_limits(self, timestamp: datetime) -> List[str]:
        """Check spending limits and generate warnings."""
        warnings = []
        
        # Check daily limit
        day_key = timestamp.strftime("%Y-%m-%d")
        daily_cost = self.daily_costs[day_key]
        
        if daily_cost >= self.daily_limit:
            warning = f"DAILY LIMIT EXCEEDED: ${daily_cost:.2f} >= ${self.daily_limit:.2f}"
            warnings.append(warning)
            if self.enable_alerts:
                logger.error(warning)
        elif daily_cost >= self.daily_limit * 0.9:
            warning = f"Daily limit warning: ${daily_cost:.2f} approaching ${self.daily_limit:.2f}"
            warnings.append(warning)
            if self.enable_alerts:
                logger.warning(warning)
        
        # Check monthly limit
        month_key = timestamp.strftime("%Y-%m")
        monthly_cost = self.monthly_costs[month_key]
        
        if monthly_cost >= self.monthly_limit:
            warning = f"MONTHLY LIMIT EXCEEDED: ${monthly_cost:.2f} >= ${self.monthly_limit:.2f}"
            warnings.append(warning)
            if self.enable_alerts:
                logger.error(warning)
        elif monthly_cost >= self.monthly_limit * 0.9:
            warning = f"Monthly limit warning: ${monthly_cost:.2f} approaching ${self.monthly_limit:.2f}"
            warnings.append(warning)
            if self.enable_alerts:
                logger.warning(warning)
        
        # Check cost per request
        if self.total_requests > 10:  # After initial requests
            avg_cost = self.total_cost / self.total_requests
            if avg_cost > self.cost_threshold * 2:
                warning = f"High cost per request: ${avg_cost:.4f} > ${self.cost_threshold * 2:.4f}"
                warnings.append(warning)
                if self.enable_alerts:
                    logger.warning(warning)
        
        return warnings
    
    def _get_request_rate(self) -> float:
        """Calculate current request rate per minute."""
        if len(self.request_times) < 2:
            return 0.0
        
        now = datetime.now()
        recent_requests = [t for t in self.request_times if (now - t).seconds < 60]
        
        if not recent_requests:
            return 0.0
        
        return len(recent_requests)
    
    def _save_data(self) -> None:
        """Persist cost data to file."""
        if not self.persist_path:
            return
        
        try:
            data = {
                "total_requests": self.total_requests,
                "total_cost": self.total_cost,
                "total_tokens": self.total_tokens,
                "cache_savings": self.cache_savings,
                "daily_costs": dict(self.daily_costs),
                "monthly_costs": dict(self.monthly_costs),
                "provider_costs": dict(self.provider_costs),
                "model_costs": dict(self.model_costs),
                "requests": self.requests[-1000:]  # Keep last 1000 requests
            }
            
            self.persist_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.persist_path, 'w') as f:
                json.dump(data, f, indent=2)
                
        except Exception as e:
            logger.error(f"Failed to save cost data: {e}")
    
    def _load_data(self) -> None:
        """Load persisted cost data from file."""
        if not self.persist_path or not self.persist_path.exists():
            return
        
        try:
            with open(self.persist_path, 'r') as f:
                data = json.load(f)
            
            self.total_requests = data.get("total_requests", 0)
            self.total_cost = data.get("total_cost", 0.0)
            self.total_tokens = data.get("total_tokens", 0)
            self.cache_savings = data.get("cache_savings", 0.0)
            self.daily_costs = defaultdict(float, data.get("daily_costs", {}))
            self.monthly_costs = defaultdict(float, data.get("monthly_costs", {}))
            self.provider_costs = defaultdict(float, data.get("provider_costs", {}))
            self.model_costs = defaultdict(float, data.get("model_costs", {}))
            self.requests = data.get("requests", [])
            
            logger.info(f"Loaded cost data: ${self.total_cost:.2f} total from {self.total_requests} requests")
            
        except Exception as e:
            logger.error(f"Failed to load cost data: {e}")