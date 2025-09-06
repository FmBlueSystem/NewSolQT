#!/usr/bin/env python3
"""
Comprehensive tests for HAMMS V4 LLM Integration

Tests Claude/OpenAI integration, caching, and cost monitoring.
"""

import os
import sys
import unittest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.hamms_v4.llm_integration import (
    ClaudeAnalyzer,
    OpenAIAnalyzer,
    CacheManager,
    CostMonitor,
    PromptTemplates
)
from src.hamms_v4.semantic import (
    SentimentAnalyzer,
    StructureAnalyzer,
    CulturalAnalyzer
)


class TestClaudeAnalyzer(unittest.TestCase):
    """Test Claude analyzer integration."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.cache_manager = CacheManager()
        self.cost_monitor = CostMonitor()
        self.analyzer = ClaudeAnalyzer(
            api_key="test_key",
            cache_manager=self.cache_manager,
            cost_monitor=self.cost_monitor
        )
    
    def test_initialization(self):
        """Test analyzer initialization."""
        self.assertIsNotNone(self.analyzer)
        self.assertEqual(self.analyzer.model, "claude-3-haiku-20240307")
    
    @patch('anthropic.Anthropic')
    def test_sentiment_analysis(self, mock_anthropic):
        """Test sentiment analysis with mocked API."""
        # Mock response
        mock_response = Mock()
        mock_response.content = [Mock(text="0.75")]
        mock_response.usage.input_tokens = 100
        mock_response.usage.output_tokens = 10
        
        mock_client = Mock()
        mock_client.messages.create.return_value = mock_response
        mock_anthropic.return_value = mock_client
        
        # Create analyzer with mocked client
        analyzer = ClaudeAnalyzer(api_key="test_key")
        analyzer.client = mock_client
        analyzer.enabled = True
        
        # Test sentiment analysis
        lyrics = "I'm so happy, dancing in the sunshine"
        metadata = {"artist": "Test", "title": "Happy Song"}
        
        sentiment = analyzer.analyze_sentiment(lyrics, metadata)
        
        self.assertEqual(sentiment, 0.75)
        mock_client.messages.create.assert_called_once()
    
    def test_sentiment_caching(self):
        """Test that sentiment results are cached."""
        # Create analyzer with cache
        analyzer = ClaudeAnalyzer(cache_manager=self.cache_manager)
        
        # Mock the API call
        with patch.object(analyzer, 'client') as mock_client:
            mock_response = Mock()
            mock_response.content = [Mock(text="0.5")]
            mock_response.usage.input_tokens = 100
            mock_response.usage.output_tokens = 10
            mock_client.messages.create.return_value = mock_response
            analyzer.enabled = True
            
            lyrics = "Test lyrics"
            metadata = {"artist": "Test"}
            
            # First call
            result1 = analyzer.analyze_sentiment(lyrics, metadata)
            
            # Second call (should use cache)
            result2 = analyzer.analyze_sentiment(lyrics, metadata)
            
            self.assertEqual(result1, result2)
            # API should only be called once due to caching
            mock_client.messages.create.assert_called_once()
    
    def test_cost_calculation(self):
        """Test cost calculation for different models."""
        # Test Haiku model cost
        cost = self.analyzer._calculate_cost(1000, 100)
        expected = (1000/1000 * 0.00025) + (100/1000 * 0.00125)
        self.assertAlmostEqual(cost, expected, places=6)
    
    def test_fallback_on_error(self):
        """Test fallback behavior when API fails."""
        analyzer = ClaudeAnalyzer()
        analyzer.enabled = False
        
        sentiment = analyzer.analyze_sentiment("Test", {})
        self.assertEqual(sentiment, 0.0)  # Should return neutral


class TestOpenAIAnalyzer(unittest.TestCase):
    """Test OpenAI analyzer integration."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.cache_manager = CacheManager()
        self.cost_monitor = CostMonitor()
        self.analyzer = OpenAIAnalyzer(
            api_key="test_key",
            cache_manager=self.cache_manager,
            cost_monitor=self.cost_monitor
        )
    
    @patch('openai.OpenAI')
    def test_structure_analysis(self, mock_openai):
        """Test structure analysis with mocked API."""
        # Mock response
        mock_response = Mock()
        mock_response.choices = [Mock(message=Mock(content="0.65"))]
        mock_response.usage.prompt_tokens = 150
        mock_response.usage.completion_tokens = 5
        
        mock_client = Mock()
        mock_client.chat.completions.create.return_value = mock_response
        mock_openai.return_value = mock_client
        
        # Create analyzer with mocked client
        analyzer = OpenAIAnalyzer(api_key="test_key")
        analyzer.client = mock_client
        analyzer.enabled = True
        
        # Test structure analysis
        lyrics = "[Verse 1]\nTest verse\n[Chorus]\nTest chorus"
        metadata = {"genre": "Pop"}
        
        complexity = analyzer.analyze_structure(lyrics, metadata)
        
        self.assertEqual(complexity, 0.65)
        mock_client.chat.completions.create.assert_called_once()
    
    def test_cultural_analysis(self):
        """Test cultural impact analysis."""
        with patch.object(self.analyzer, 'client') as mock_client:
            mock_response = Mock()
            mock_response.choices = [Mock(message=Mock(content="0.8"))]
            mock_response.usage.prompt_tokens = 100
            mock_response.usage.completion_tokens = 5
            mock_client.chat.completions.create.return_value = mock_response
            self.analyzer.enabled = True
            
            metadata = {
                "artist": "The Beatles",
                "title": "Hey Jude",
                "genre": "Rock",
                "year": 1968
            }
            
            impact = self.analyzer.analyze_cultural_context(metadata)
            
            self.assertEqual(impact, 0.8)


class TestCacheManager(unittest.TestCase):
    """Test cache manager functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.cache = CacheManager()
    
    def test_basic_cache_operations(self):
        """Test basic get/set operations."""
        # Test set and get
        self.cache.set("test_key", "test_value", ttl=60)
        value = self.cache.get("test_key")
        self.assertEqual(value, "test_value")
        
        # Test missing key
        missing = self.cache.get("missing_key")
        self.assertIsNone(missing)
    
    def test_cache_expiry(self):
        """Test cache TTL expiry."""
        import time
        
        # Set with very short TTL
        self.cache.set("expiring_key", "value", ttl=0.1)
        
        # Should exist immediately
        self.assertEqual(self.cache.get("expiring_key"), "value")
        
        # Wait for expiry
        time.sleep(0.2)
        
        # Should be expired
        self.assertIsNone(self.cache.get("expiring_key"))
    
    def test_cache_statistics(self):
        """Test cache statistics tracking."""
        # Reset stats
        self.cache.clear()
        
        # Generate some activity
        self.cache.set("key1", "value1")
        self.cache.get("key1")  # Hit
        self.cache.get("key2")  # Miss
        self.cache.get("key3")  # Miss
        self.cache.get("key1")  # Hit
        
        stats = self.cache.get_stats()
        
        self.assertEqual(stats["hits"], 2)
        self.assertEqual(stats["misses"], 2)
        self.assertEqual(stats["hit_rate"], 0.5)
    
    def test_cache_key_generation(self):
        """Test cache key generation."""
        key1 = self.cache.create_key("sentiment", artist="Test", title="Song")
        key2 = self.cache.create_key("sentiment", title="Song", artist="Test")
        
        # Should generate same key regardless of parameter order
        self.assertEqual(key1, key2)
        
        # Different prefix should generate different key
        key3 = self.cache.create_key("structure", artist="Test", title="Song")
        self.assertNotEqual(key1, key3)
    
    def test_memory_limit(self):
        """Test memory limit enforcement."""
        cache = CacheManager(max_memory_mb=1)  # Very small limit
        
        # Add large items
        large_data = "x" * 100000  # 100KB string
        
        for i in range(20):
            cache.set(f"key_{i}", large_data)
        
        # Should have evicted some items
        stats = cache.get_stats()
        self.assertGreater(stats["evictions"], 0)


class TestCostMonitor(unittest.TestCase):
    """Test cost monitoring functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.monitor = CostMonitor(
            cost_threshold=0.001,
            daily_limit=1.0,
            monthly_limit=10.0
        )
    
    def test_request_tracking(self):
        """Test tracking of API requests."""
        result = self.monitor.track_request(
            provider="claude",
            model="claude-3-haiku",
            input_tokens=1000,
            output_tokens=100,
            cost=0.0005,
            latency=0.5,
            cached=False
        )
        
        self.assertTrue(result["tracked"])
        self.assertEqual(self.monitor.total_requests, 1)
        self.assertEqual(self.monitor.total_cost, 0.0005)
    
    def test_cost_limits(self):
        """Test cost limit enforcement."""
        # Track requests near limit
        for i in range(10):
            self.monitor.track_request(
                provider="openai",
                model="gpt-4",
                input_tokens=1000,
                output_tokens=100,
                cost=0.09,  # $0.09 per request
                latency=1.0,
                cached=False
            )
        
        # Should be approaching daily limit
        within_budget, warnings = self.monitor.is_within_budget()
        self.assertTrue(within_budget)  # Not exceeded yet
        self.assertGreater(len(warnings), 0)  # But should have warnings
    
    def test_cache_savings(self):
        """Test tracking of cache savings."""
        # Track cached request
        self.monitor.track_request(
            provider="claude",
            model="claude-3-haiku",
            input_tokens=1000,
            output_tokens=100,
            cost=0.001,
            latency=0.01,
            cached=True  # Cached response
        )
        
        self.assertEqual(self.monitor.cache_savings, 0.001)
        self.assertEqual(self.monitor.total_cost, 0.0)  # No actual cost
    
    def test_statistics(self):
        """Test statistics generation."""
        # Track some requests
        for i in range(5):
            self.monitor.track_request(
                provider="claude" if i % 2 == 0 else "openai",
                model="claude-3-haiku" if i % 2 == 0 else "gpt-3.5-turbo",
                input_tokens=100 * (i + 1),
                output_tokens=10 * (i + 1),
                cost=0.001 * (i + 1),
                latency=0.1 * (i + 1),
                cached=False
            )
        
        stats = self.monitor.get_statistics()
        
        self.assertEqual(stats["total_requests"], 5)
        self.assertIn("claude", stats["provider_costs"])
        self.assertIn("openai", stats["provider_costs"])
        self.assertGreater(stats["average_cost_per_request"], 0)


class TestPromptTemplates(unittest.TestCase):
    """Test prompt template generation."""
    
    def test_sentiment_prompt(self):
        """Test sentiment analysis prompt generation."""
        lyrics = "Test lyrics here"
        metadata = {
            "artist": "Test Artist",
            "title": "Test Song",
            "genre": "Pop",
            "year": 2023
        }
        
        prompt = PromptTemplates.get_sentiment_prompt(lyrics, metadata, detailed=True)
        
        self.assertIn("Test Artist", prompt)
        self.assertIn("Test Song", prompt)
        self.assertIn("Pop", prompt)
        self.assertIn("2023", prompt)
    
    def test_prompt_optimization(self):
        """Test prompt optimization for token reduction."""
        long_prompt = "This is a very " + "long " * 200 + "prompt"
        
        optimized = PromptTemplates.optimize_prompt(long_prompt, max_tokens=50)
        
        # Should be truncated
        self.assertLess(len(optimized), len(long_prompt))
        self.assertTrue(optimized.endswith("..."))


class TestSemanticAnalyzers(unittest.TestCase):
    """Test semantic analyzer modules."""
    
    def test_sentiment_analyzer_fallback(self):
        """Test sentiment analyzer with heuristic fallback."""
        analyzer = SentimentAnalyzer(llm_analyzer=None, use_fallback=True)
        
        lyrics = "I love you so much, you make me happy"
        metadata = {"valence": 0.8, "energy": 0.7}
        
        sentiment = analyzer.analyze(lyrics, metadata)
        
        # Should be positive
        self.assertGreater(sentiment, 0.0)
    
    def test_structure_analyzer_pattern_detection(self):
        """Test structure analyzer pattern detection."""
        analyzer = StructureAnalyzer(llm_analyzer=None, use_fallback=True)
        
        lyrics = """[Verse 1]
First verse here

[Chorus]
This is the chorus

[Verse 2]
Second verse here

[Chorus]
This is the chorus

[Bridge]
This is the bridge

[Chorus]
This is the chorus"""
        
        metadata = {"genre": "Pop"}
        
        complexity = analyzer.analyze(lyrics, metadata)
        
        # Should detect moderate complexity
        self.assertGreater(complexity, 0.3)
        self.assertLess(complexity, 0.7)
    
    def test_cultural_analyzer_artist_recognition(self):
        """Test cultural analyzer artist recognition."""
        analyzer = CulturalAnalyzer(llm_analyzer=None, use_fallback=True)
        
        # Test mainstream artist
        metadata1 = {
            "artist": "The Beatles",
            "title": "Yesterday",
            "genre": "Rock",
            "year": 1965
        }
        
        impact1 = analyzer.analyze(metadata1)
        self.assertGreater(impact1, 0.7)  # Should be high
        
        # Test unknown artist
        metadata2 = {
            "artist": "Unknown Local Band",
            "title": "Demo Track",
            "genre": "Indie",
            "year": 2023
        }
        
        impact2 = analyzer.analyze(metadata2)
        self.assertLess(impact2, 0.5)  # Should be lower


class TestIntegration(unittest.TestCase):
    """Test full integration of components."""
    
    def test_full_pipeline(self):
        """Test complete analysis pipeline."""
        # Create components
        cache = CacheManager()
        monitor = CostMonitor()
        
        # Create mock LLM analyzer
        llm = Mock()
        llm.analyze_sentiment.return_value = 0.7
        llm.analyze_structure.return_value = 0.5
        llm.analyze_cultural_context.return_value = 0.6
        
        # Create semantic analyzers
        sentiment_analyzer = SentimentAnalyzer(llm_analyzer=llm)
        structure_analyzer = StructureAnalyzer(llm_analyzer=llm)
        cultural_analyzer = CulturalAnalyzer(llm_analyzer=llm)
        
        # Test data
        lyrics = "Test song lyrics"
        metadata = {
            "artist": "Test Artist",
            "title": "Test Song",
            "genre": "Pop",
            "year": 2023,
            "bpm": 120,
            "key": "C",
            "energy": 0.7,
            "valence": 0.6
        }
        
        # Run analysis
        sentiment = sentiment_analyzer.analyze(lyrics, metadata)
        structure = structure_analyzer.analyze(lyrics, metadata)
        cultural = cultural_analyzer.analyze(metadata)
        
        # Verify results
        self.assertEqual(sentiment, 0.7)
        self.assertEqual(structure, 0.5)
        self.assertEqual(cultural, 0.6)
        
        # Check that LLM was called
        llm.analyze_sentiment.assert_called_once()
        llm.analyze_structure.assert_called_once()
        llm.analyze_cultural_context.assert_called_once()


if __name__ == "__main__":
    # Run tests
    unittest.main(verbosity=2)