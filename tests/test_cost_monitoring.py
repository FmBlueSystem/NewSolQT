#!/usr/bin/env python3
"""
Cost Monitoring Tests for HAMMS V4

Tests cost tracking, budget enforcement, and reporting.
"""

import os
import sys
import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.hamms_v4.llm_integration import CostMonitor


class TestCostTracking(unittest.TestCase):
    """Test cost tracking functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.monitor = CostMonitor(
            cost_threshold=0.001,
            daily_limit=1.0,
            monthly_limit=10.0
        )
    
    def test_single_request_tracking(self):
        """Test tracking a single request."""
        result = self.monitor.track_request(
            provider="claude",
            model="claude-3-haiku",
            input_tokens=500,
            output_tokens=50,
            cost=0.0002,
            latency=0.3
        )
        
        self.assertTrue(result["tracked"])
        self.assertEqual(self.monitor.total_requests, 1)
        self.assertEqual(self.monitor.total_cost, 0.0002)
        self.assertEqual(self.monitor.total_tokens, 550)
    
    def test_provider_cost_breakdown(self):
        """Test cost breakdown by provider."""
        # Track requests from different providers
        self.monitor.track_request(
            provider="claude",
            model="claude-3-haiku",
            input_tokens=1000,
            output_tokens=100,
            cost=0.001,
            latency=0.5
        )
        
        self.monitor.track_request(
            provider="openai",
            model="gpt-3.5-turbo",
            input_tokens=500,
            output_tokens=50,
            cost=0.0005,
            latency=0.3
        )
        
        self.monitor.track_request(
            provider="claude",
            model="claude-3-haiku",
            input_tokens=800,
            output_tokens=80,
            cost=0.0008,
            latency=0.4
        )
        
        # Check provider breakdown
        stats = self.monitor.get_statistics()
        
        self.assertEqual(stats["provider_costs"]["claude"], 0.0018)
        self.assertEqual(stats["provider_costs"]["openai"], 0.0005)
    
    def test_model_cost_breakdown(self):
        """Test cost breakdown by model."""
        # Track different models
        models = [
            ("claude-3-haiku", 0.0002),
            ("claude-3-sonnet", 0.001),
            ("gpt-3.5-turbo", 0.0003),
            ("gpt-4", 0.005)
        ]
        
        for model, cost in models:
            self.monitor.track_request(
                provider="claude" if "claude" in model else "openai",
                model=model,
                input_tokens=100,
                output_tokens=10,
                cost=cost,
                latency=0.5
            )
        
        stats = self.monitor.get_statistics()
        
        # Verify all models tracked
        for model, cost in models:
            self.assertEqual(stats["model_costs"][model], cost)


class TestBudgetEnforcement(unittest.TestCase):
    """Test budget limit enforcement."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.monitor = CostMonitor(
            daily_limit=0.10,  # $0.10 daily limit for testing
            monthly_limit=1.0   # $1.00 monthly limit for testing
        )
    
    def test_daily_limit_warning(self):
        """Test daily limit warnings."""
        # Track requests approaching limit
        for i in range(8):
            self.monitor.track_request(
                provider="claude",
                model="test",
                input_tokens=100,
                output_tokens=10,
                cost=0.01,  # $0.01 each
                latency=0.1
            )
        
        # Check if within budget (80% of limit)
        within_budget, warnings = self.monitor.is_within_budget()
        
        self.assertTrue(within_budget)  # Still within
        self.assertGreater(len(warnings), 0)  # But has warnings
        self.assertIn("Approaching daily limit", warnings[0])
    
    def test_daily_limit_exceeded(self):
        """Test daily limit exceeded."""
        # Track requests exceeding limit
        for i in range(12):
            result = self.monitor.track_request(
                provider="claude",
                model="test",
                input_tokens=100,
                output_tokens=10,
                cost=0.01,  # $0.01 each = $0.12 total
                latency=0.1
            )
        
        # Check if within budget
        within_budget, warnings = self.monitor.is_within_budget()
        
        self.assertFalse(within_budget)  # Exceeded
        self.assertIn("Daily limit exceeded", warnings[0])
    
    def test_monthly_limit_tracking(self):
        """Test monthly limit tracking."""
        # Simulate month of usage
        daily_cost = 0.04  # $0.04 per day
        
        for day in range(25):  # 25 days
            # Simulate daily requests
            self.monitor.track_request(
                provider="openai",
                model="gpt-3.5-turbo",
                input_tokens=1000,
                output_tokens=100,
                cost=daily_cost,
                latency=0.5
            )
        
        # Check monthly total
        costs = self.monitor.get_current_costs()
        self.assertEqual(costs["this_month"], 1.0)  # $1.00 total
        
        # Should be at limit
        within_budget, warnings = self.monitor.is_within_budget()
        self.assertFalse(within_budget)
    
    def test_rate_limiting(self):
        """Test request rate tracking."""
        # Rapid requests
        for i in range(50):
            self.monitor.track_request(
                provider="claude",
                model="test",
                input_tokens=10,
                output_tokens=5,
                cost=0.0001,
                latency=0.01
            )
        
        stats = self.monitor.get_statistics()
        
        # Should track request rate
        self.assertGreater(stats["request_rate_per_minute"], 0)


class TestCostReporting(unittest.TestCase):
    """Test cost reporting functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.monitor = CostMonitor()
    
    def test_daily_report(self):
        """Test daily cost report."""
        # Add some daily costs
        today = datetime.now()
        
        for i in range(7):
            day = today - timedelta(days=i)
            day_key = day.strftime("%Y-%m-%d")
            
            # Manually set daily costs for testing
            self.monitor.daily_costs[day_key] = 0.10 * (i + 1)
        
        report = self.monitor.get_cost_report("daily")
        
        self.assertEqual(report["period"], "daily")
        self.assertEqual(len(report["data"]), 7)
        self.assertGreater(report["total"], 0)
    
    def test_weekly_report(self):
        """Test weekly cost report."""
        # Add costs for multiple weeks
        today = datetime.now()
        
        for i in range(28):  # 4 weeks
            day = today - timedelta(days=i)
            day_key = day.strftime("%Y-%m-%d")
            self.monitor.daily_costs[day_key] = 0.05
        
        report = self.monitor.get_cost_report("weekly")
        
        self.assertEqual(report["period"], "weekly")
        self.assertEqual(len(report["data"]), 4)
        self.assertAlmostEqual(report["total"], 1.4, places=2)  # 28 * 0.05
    
    def test_monthly_report(self):
        """Test monthly cost report."""
        # Add costs for multiple months
        for i in range(3):
            month = datetime.now() - timedelta(days=30 * i)
            month_key = month.strftime("%Y-%m")
            self.monitor.monthly_costs[month_key] = 10.0 * (i + 1)
        
        report = self.monitor.get_cost_report("monthly")
        
        self.assertEqual(report["period"], "monthly")
        self.assertEqual(len(report["data"]), 3)
        self.assertEqual(report["total"], 60.0)  # 10 + 20 + 30


class TestCostPersistence(unittest.TestCase):
    """Test cost data persistence."""
    
    def test_save_and_load(self):
        """Test saving and loading cost data."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persist_path = Path(tmpdir) / "costs.json"
            
            # Create monitor with persistence
            monitor1 = CostMonitor(persist_path=persist_path)
            
            # Track some requests
            monitor1.track_request(
                provider="claude",
                model="test",
                input_tokens=100,
                output_tokens=10,
                cost=0.001,
                latency=0.5
            )
            
            # Save data
            monitor1._save_data()
            
            # Create new monitor and load
            monitor2 = CostMonitor(persist_path=persist_path)
            
            # Should have loaded data
            self.assertEqual(monitor2.total_requests, 1)
            self.assertEqual(monitor2.total_cost, 0.001)
    
    def test_persistence_format(self):
        """Test persistence file format."""
        with tempfile.TemporaryDirectory() as tmpdir:
            persist_path = Path(tmpdir) / "costs.json"
            
            monitor = CostMonitor(persist_path=persist_path)
            
            # Track request
            monitor.track_request(
                provider="openai",
                model="gpt-4",
                input_tokens=500,
                output_tokens=50,
                cost=0.02,
                latency=1.0
            )
            
            # Save
            monitor._save_data()
            
            # Read file directly
            with open(persist_path, 'r') as f:
                data = json.load(f)
            
            # Verify structure
            self.assertIn("total_requests", data)
            self.assertIn("total_cost", data)
            self.assertIn("daily_costs", data)
            self.assertIn("monthly_costs", data)
            self.assertIn("provider_costs", data)
            self.assertIn("model_costs", data)
            self.assertIn("requests", data)


class TestCostOptimization(unittest.TestCase):
    """Test cost optimization features."""
    
    def test_achieving_target_cost(self):
        """Test achieving target cost per analysis."""
        monitor = CostMonitor(cost_threshold=0.001)
        
        # Simulate mixed cached/uncached requests
        for i in range(100):
            if i % 20 == 0:  # 5% uncached
                monitor.track_request(
                    provider="claude",
                    model="claude-3-haiku",
                    input_tokens=1000,
                    output_tokens=100,
                    cost=0.002,
                    latency=0.5,
                    cached=False
                )
            else:  # 95% cached
                monitor.track_request(
                    provider="claude",
                    model="claude-3-haiku",
                    input_tokens=0,
                    output_tokens=0,
                    cost=0.002,  # Would cost this
                    latency=0.01,
                    cached=True  # But cached
                )
        
        stats = monitor.get_statistics()
        
        # Average cost should be below threshold
        self.assertLess(stats["average_cost_per_request"], 0.001)
        self.assertTrue(stats["achieving_target"])
    
    def test_cache_effectiveness_tracking(self):
        """Test tracking cache effectiveness."""
        monitor = CostMonitor()
        
        # Track mix of cached and uncached
        uncached_cost = 0.0
        for i in range(20):
            monitor.track_request(
                provider="openai",
                model="gpt-3.5-turbo",
                input_tokens=200,
                output_tokens=20,
                cost=0.001,
                latency=0.3,
                cached=False
            )
            uncached_cost += 0.001
        
        cached_savings = 0.0
        for i in range(80):
            monitor.track_request(
                provider="openai",
                model="gpt-3.5-turbo",
                input_tokens=0,
                output_tokens=0,
                cost=0.001,
                latency=0.01,
                cached=True
            )
            cached_savings += 0.001
        
        stats = monitor.get_statistics()
        
        # Check cache effectiveness
        self.assertEqual(monitor.cache_savings, cached_savings)
        self.assertGreater(stats["cache_effectiveness"], 0.75)  # >75% savings


class TestAlerts(unittest.TestCase):
    """Test cost alerting system."""
    
    @patch('src.hamms_v4.llm_integration.cost_monitor.logger')
    def test_cost_alerts(self, mock_logger):
        """Test cost alert generation."""
        monitor = CostMonitor(
            daily_limit=0.01,
            enable_alerts=True
        )
        
        # Exceed limit
        monitor.track_request(
            provider="claude",
            model="test",
            input_tokens=1000,
            output_tokens=100,
            cost=0.02,  # Exceeds daily limit
            latency=0.5
        )
        
        # Should have logged error
        mock_logger.error.assert_called()
        error_call = str(mock_logger.error.call_args)
        self.assertIn("DAILY LIMIT EXCEEDED", error_call)
    
    def test_high_cost_per_request_warning(self):
        """Test warning for high cost per request."""
        monitor = CostMonitor(cost_threshold=0.001)
        
        # Track expensive requests
        for i in range(15):
            result = monitor.track_request(
                provider="openai",
                model="gpt-4",
                input_tokens=1000,
                output_tokens=100,
                cost=0.005,  # 5x threshold
                latency=1.0
            )
        
        # Should have warnings
        self.assertGreater(len(result["warnings"]), 0)
        
        # Check for high cost warning
        high_cost_warning = any(
            "High cost per request" in w 
            for w in result["warnings"]
        )
        self.assertTrue(high_cost_warning)


if __name__ == "__main__":
    unittest.main(verbosity=2)